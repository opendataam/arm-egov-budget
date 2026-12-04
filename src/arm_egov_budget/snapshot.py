import hashlib
import logging
import shutil
import subprocess
import zipfile
from pathlib import Path

import duckdb

from . import config
from .storage import migrate_xml, readable_database, zstd_executable
from .utils import sha256_file, utc_now, write_json

log = logging.getLogger(__name__)


def identifier(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def objects(connection) -> list[tuple[str, str]]:
    return connection.execute("""
        SELECT table_name AS name, 'table' AS kind FROM duckdb_tables() WHERE schema_name = 'main'
        UNION ALL
        SELECT view_name, 'view' FROM duckdb_views() WHERE schema_name = 'main' AND NOT internal
        ORDER BY kind, name
    """).fetchall()


def verify_parquet(connection, name: str, path: Path) -> int:
    source = identifier(name)
    parquet = f"read_parquet({literal(str(path))})"
    left = connection.execute(f"SELECT count(*) FROM (SELECT * FROM {source} EXCEPT ALL SELECT * FROM {parquet})").fetchone()[0]
    right = connection.execute(f"SELECT count(*) FROM (SELECT * FROM {parquet} EXCEPT ALL SELECT * FROM {source})").fetchone()[0]
    if left or right:
        raise ValueError(f"Parquet content differs for {name}: {left} missing, {right} extra")
    return connection.execute(f"SELECT count(*) FROM {source}").fetchone()[0]


def export_parquet(connection, destination: Path) -> list[dict]:
    records = []
    for name, kind in objects(connection):
        path = destination / f"{name}.parquet"
        connection.execute(f"COPY (SELECT * FROM {identifier(name)}) TO {literal(str(path))} "
                           "(FORMAT PARQUET, COMPRESSION ZSTD, ROW_GROUP_SIZE 100000)")
        rows = verify_parquet(connection, name, path)
        columns = [{"name": column, "type": data_type} for column, data_type, *_ in
                   connection.execute(f"DESCRIBE {identifier(name)}").fetchall()]
        records.append({"name": name, "kind": kind, "file": path.name, "rows": rows, "columns": columns,
                        "size_bytes": path.stat().st_size, "sha256": sha256_file(path), "verified": True})
        log.info("Parquet %-32s %10d rows, %10d bytes", name, rows, path.stat().st_size)
    return records


def compress_database(source: Path, destination: Path) -> dict:
    temporary = destination.with_name(destination.name + ".tmp")
    temporary.unlink(missing_ok=True)
    with temporary.open("wb") as stream:
        subprocess.run([zstd_executable(), f"-{config.ZSTD_LEVEL}", "-q", "--stdout", str(source)], stdout=stream, check=True)
    process = subprocess.Popen([zstd_executable(), "-d", "-q", "--stdout", str(temporary)], stdout=subprocess.PIPE)
    digest = hashlib.sha256()
    for block in iter(lambda: process.stdout.read(1024 * 1024), b""):
        digest.update(block)
    if process.wait() != 0:
        raise RuntimeError("zstd failed while verifying the compressed database")
    if digest.hexdigest() != sha256_file(source):
        raise ValueError("Decompressed DuckDB does not match the source")
    temporary.replace(destination)
    return {"compression": "zstd", "level": config.ZSTD_LEVEL,
            "size_bytes": destination.stat().st_size, "sha256": sha256_file(destination)}


def replace_directory(building: Path, destination: Path) -> None:
    previous = destination.with_name(destination.name + ".previous")
    if previous.exists():
        shutil.rmtree(previous)
    if destination.exists():
        destination.replace(previous)
    try:
        building.replace(destination)
    except Exception:
        if previous.exists():
            previous.replace(destination)
        raise
    if previous.exists():
        shutil.rmtree(previous)


def package_paths(paths: list[Path], destination: Path, prefix: str) -> dict:
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(destination.name + ".tmp")
    temporary.unlink(missing_ok=True)
    with zipfile.ZipFile(temporary, "w") as archive:
        for path in paths:
            compression = zipfile.ZIP_STORED if path.suffix in (".zst", ".parquet") else zipfile.ZIP_DEFLATED
            archive.write(path, f"{prefix}/{path.relative_to(config.DATA_DIR)}", compress_type=compression)
    with zipfile.ZipFile(temporary) as archive:
        if archive.testzip() is not None or len(archive.namelist()) != len(paths):
            raise ValueError(f"ZIP validation failed for {destination}")
    temporary.replace(destination)
    return {"file": destination.name, "size_bytes": destination.stat().st_size,
            "sha256": sha256_file(destination), "files": len(paths)}


def create_snapshot() -> dict:
    xml_stats = migrate_xml()
    with readable_database() as source:
        building = config.PARQUET_DIR.with_name(config.PARQUET_DIR.name + ".building")
        if building.exists():
            shutil.rmtree(building)
        building.mkdir(parents=True)
        connection = duckdb.connect(str(source), read_only=True)
        try:
            records = export_parquet(connection, building)
        finally:
            connection.close()
        database_hash = sha256_file(source)
        source_size = source.stat().st_size
        compressed_path = config.ZSTD_PATH.with_name(config.ZSTD_PATH.name + ".building")
        compressed = compress_database(source, compressed_path)
        manifest = {
            "format_version": 2,
            "created_at": utc_now(),
            "source_database": {"file": config.DUCKDB_PATH.name, "size_bytes": source_size, "sha256": database_hash},
            "compressed_database": {"file": config.ZSTD_PATH.name, **compressed},
            "source_xml": {"compression": "zstd", "level": config.ZSTD_LEVEL, **xml_stats},
            "parquet_compression": "ZStandard",
            "parquet_size_bytes": sum(record["size_bytes"] for record in records),
            "verification": "Exact two-way EXCEPT ALL comparison for every table and view; decompressed XML and DuckDB SHA-256 verification",
            "compression_ratio": round(source_size / compressed["size_bytes"], 3),
            "objects": records,
        }
        write_json(building / "manifest.json", manifest)
        replace_directory(building, config.PARQUET_DIR)
        compressed_path.replace(config.ZSTD_PATH)
        parquet_paths = sorted(path for path in config.PARQUET_DIR.iterdir() if path.suffix == ".parquet" or path.name == "manifest.json")
        xml_paths = sorted(config.XML_DIR.rglob("*.zst"))
        for name in ("collection.json", "files.json", "pages.json"):
            xml_paths.append(config.CATALOG_DIR / name)
        packages = {
            "parquet_zip": package_paths(parquet_paths, config.PARQUET_ZIP_PATH, "data"),
            "xml_zip": package_paths(xml_paths, config.XML_ZIP_PATH, "data"),
        }
        write_json(config.CATALOG_DIR / "snapshot.json", {**manifest, "packages": packages})
        config.DUCKDB_PATH.unlink(missing_ok=True)
    log.info("Snapshot complete: %d objects; DuckDB %d -> %d bytes (%.2fx); XML %d -> %d bytes",
             len(records), source_size, compressed["size_bytes"], manifest["compression_ratio"],
             xml_stats["original_bytes"], xml_stats["compressed_bytes"])
    return manifest
