import logging
import shutil
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path

from . import config
from .utils import read_json, sha256_bytes, sha256_file, write_json

log = logging.getLogger(__name__)


def zstd_executable() -> str:
    executable = shutil.which("zstd")
    if not executable:
        raise RuntimeError("zstd is required (for example: brew install zstd or apt install zstd)")
    return executable


def decompress_bytes(path: Path) -> bytes:
    process = subprocess.run([zstd_executable(), "-d", "-q", "--stdout", str(path)], capture_output=True, check=True)
    return process.stdout


def write_compressed_bytes(raw: bytes, destination: Path) -> dict:
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(destination.name + ".tmp")
    temporary.unlink(missing_ok=True)
    process = subprocess.run([zstd_executable(), f"-{config.ZSTD_LEVEL}", "-q", "--stdout"], input=raw, capture_output=True, check=True)
    temporary.write_bytes(process.stdout)
    if decompress_bytes(temporary) != raw:
        temporary.unlink(missing_ok=True)
        raise ValueError(f"ZStandard verification failed for {destination}")
    temporary.replace(destination)
    return {
        "compression": "zstd", "compressed_size_bytes": destination.stat().st_size,
        "compressed_sha256": sha256_file(destination),
    }


def source_bytes(file: dict) -> bytes:
    path = config.ROOT / file["local_path"]
    if file.get("compression") == "zstd":
        if path.stat().st_size != file["compressed_size_bytes"] or sha256_file(path) != file["compressed_sha256"]:
            raise ValueError(f"Compressed size or SHA-256 changed for {path}")
        raw = decompress_bytes(path)
    else:
        raw = path.read_bytes()
    if len(raw) != file["size_bytes"] or sha256_bytes(raw) != file["sha256"]:
        raise ValueError(f"Original size or SHA-256 changed for {file['file_id']}")
    return raw


def migrate_xml() -> dict:
    path = config.CATALOG_DIR / "files.json"
    files = read_json(path, [])
    remove = []
    original_bytes = 0
    compressed_bytes = 0
    for file in files:
        if file["http_status"] != 200:
            continue
        raw = source_bytes(file)
        original_bytes += len(raw)
        if file.get("compression") == "zstd":
            compressed_bytes += file["compressed_size_bytes"]
            continue
        source = config.ROOT / file["local_path"]
        destination = source.with_name(source.name + ".zst")
        file.update(write_compressed_bytes(raw, destination))
        file["local_path"] = destination.relative_to(config.ROOT).as_posix()
        compressed_bytes += file["compressed_size_bytes"]
        remove.append(source)
    if remove:
        write_json(path, files)
    collection_path = config.CATALOG_DIR / "collection.json"
    collection = read_json(collection_path, {})
    collection["xml_compression"] = "zstd"
    collection["zstd_level"] = config.ZSTD_LEVEL
    collection["xml_original_bytes"] = original_bytes
    collection["xml_compressed_bytes"] = compressed_bytes
    write_json(collection_path, collection)
    for source in remove:
        source.unlink(missing_ok=True)
    uncompressed = list(config.XML_DIR.rglob("*.XML"))
    if uncompressed:
        raise RuntimeError(f"Uncompressed XML files remain outside the migrated manifest: {uncompressed}")
    log.info("XML storage: %d -> %d bytes in ZStandard; %d uncompressed files removed", original_bytes, compressed_bytes, len(remove))
    return {
        "files": sum(file["http_status"] == 200 for file in files),
        "original_bytes": original_bytes, "compressed_bytes": compressed_bytes,
        "uncompressed_files_removed": len(remove),
    }


def restore_compressed_database(destination: Path) -> None:
    manifest = read_json(config.PARQUET_DIR / "manifest.json", {})
    compressed_info = manifest.get("compressed_database", {})
    source_info = manifest.get("source_database", {})
    if not compressed_info or not source_info:
        raise FileNotFoundError("A verified compressed DuckDB manifest is missing; run make snapshot first")
    if config.ZSTD_PATH.stat().st_size != compressed_info["size_bytes"] or sha256_file(config.ZSTD_PATH) != compressed_info["sha256"]:
        raise ValueError("Compressed DuckDB size or SHA-256 differs from the manifest")
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(destination.name + ".tmp")
    temporary.unlink(missing_ok=True)
    with temporary.open("wb") as stream:
        subprocess.run([zstd_executable(), "-d", "-q", "--stdout", str(config.ZSTD_PATH)], stdout=stream, check=True)
    if temporary.stat().st_size != source_info["size_bytes"] or sha256_file(temporary) != source_info["sha256"]:
        temporary.unlink(missing_ok=True)
        raise ValueError("Restored DuckDB does not match the snapshot manifest")
    temporary.replace(destination)


def decompress_database() -> None:
    if config.DUCKDB_PATH.exists():
        raise FileExistsError(f"Refusing to overwrite {config.DUCKDB_PATH}; run make clean first")
    if not config.ZSTD_PATH.exists():
        raise FileNotFoundError(f"Compressed database not found: {config.ZSTD_PATH}; run make snapshot first")
    restore_compressed_database(config.DUCKDB_PATH)
    log.info("Restored working DuckDB at %s", config.DUCKDB_PATH)


@contextmanager
def readable_database():
    if config.DUCKDB_PATH.exists():
        yield config.DUCKDB_PATH
        return
    if not config.ZSTD_PATH.exists():
        raise FileNotFoundError("Build the database first or provide its compressed snapshot")
    with tempfile.TemporaryDirectory(prefix=".reader-", dir=config.DATA_DIR) as directory:
        path = Path(directory) / "database.duckdb"
        restore_compressed_database(path)
        yield path


def extract_xml() -> int:
    files = read_json(config.CATALOG_DIR / "files.json", [])
    count = 0
    for file in files:
        if file["http_status"] != 200 or file.get("compression") != "zstd":
            continue
        raw = source_bytes(file)
        compressed = config.ROOT / file["local_path"]
        destination = compressed.with_suffix("")
        if destination.exists():
            raise FileExistsError(f"Refusing to overwrite {destination}")
        temporary = destination.with_name(destination.name + ".extracting")
        temporary.write_bytes(raw)
        if sha256_file(temporary) != file["sha256"]:
            temporary.unlink(missing_ok=True)
            raise ValueError(f"Extracted XML checksum mismatch for {file['file_id']}")
        temporary.replace(destination)
        count += 1
    log.info("Extracted %d XML files; compressed sources were preserved", count)
    return count
