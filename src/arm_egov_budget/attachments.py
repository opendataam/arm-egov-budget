import hashlib
import logging
import shutil
from pathlib import Path
from urllib.parse import urlparse

import duckdb

from . import config
from .build import read_downloads, write_downloads
from .http import Client
from .utils import sha256_file, utc_now

log = logging.getLogger(__name__)
MIN_FREE_BYTES = 5 * 1024**3
MAX_FILE_BYTES = 2 * 1024**3


class InsufficientSpace(RuntimeError):
    pass


def target_path(url: str, content_type: str = "") -> Path:
    key = hashlib.sha256(url.encode()).hexdigest()
    suffix = Path(urlparse(url).path).suffix.lower()
    if not suffix or len(suffix) > 10:
        suffix = ".pdf" if "pdf" in content_type.lower() else ".bin"
    return config.ATTACHMENTS_DIR / key[:2] / f"{key}{suffix}"


def failed_record(url: str, status: str, error: str, http_status=None, content_type=None) -> dict:
    return {
        "resolved_url": url, "host": urlparse(url).netloc, "status": status,
        "http_status": http_status, "content_type": content_type, "size_bytes": None,
        "sha256": None, "local_path": None, "fetched_at": utc_now(), "error": error[:2000],
    }


def download_one(client: Client, url: str) -> dict:
    key = hashlib.sha256(url.encode()).hexdigest()
    candidates = sorted((config.ATTACHMENTS_DIR / key[:2]).glob(f"{key}.*"))
    existing = [path for path in candidates if path.is_file() and not path.name.endswith(".part") and path.stat().st_size > 0]
    if existing:
        path = existing[0]
        return {
            "resolved_url": url, "host": urlparse(url).netloc, "status": "downloaded",
            "http_status": 200, "content_type": "application/pdf" if path.suffix == ".pdf" else None,
            "size_bytes": path.stat().st_size, "sha256": sha256_file(path),
            "local_path": path.relative_to(config.ROOT).as_posix(), "fetched_at": utc_now(), "error": None,
        }
    free = shutil.disk_usage(config.DATA_DIR).free
    if free <= MIN_FREE_BYTES:
        raise InsufficientSpace("Less than 5 GiB of free disk space remains")
    try:
        response = client.get(url, allow_not_found=True, stream=True, headers={"Accept": "application/pdf,application/octet-stream;q=0.9,*/*;q=0.1"})
    except RuntimeError as error:
        return failed_record(url, "network_error", str(error))
    status = response.status_code
    content_type = response.headers.get("Content-Type", "").split(";", 1)[0]
    if status >= 400:
        response.close()
        return failed_record(url, "http_error", f"HTTP {status}", status, content_type)
    length = int(response.headers.get("Content-Length") or 0)
    if length > min(MAX_FILE_BYTES, free - MIN_FREE_BYTES):
        response.close()
        return failed_record(url, "too_large", f"Content-Length {length} exceeds the configured file or disk limit", status, content_type)
    if content_type.lower() in ("text/html", "application/xhtml+xml"):
        response.close()
        return failed_record(url, "invalid_response", "The URL returned HTML instead of a document", status, content_type)
    path = target_path(url, content_type)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".part")
    digest = hashlib.sha256()
    size = 0
    first_chunk = b""
    try:
        with temporary.open("wb") as stream:
            for chunk in response.iter_content(1024 * 1024):
                if not chunk:
                    continue
                if not first_chunk:
                    first_chunk = chunk[:1024]
                size += len(chunk)
                if size > min(MAX_FILE_BYTES, free - MIN_FREE_BYTES):
                    raise InsufficientSpace("Attachment exceeds the configured file or safe disk limit")
                stream.write(chunk)
                digest.update(chunk)
        response.close()
        if not size:
            temporary.unlink(missing_ok=True)
            return failed_record(url, "invalid_response", "Empty response", status, content_type)
        if b"<html" in first_chunk.lower() or b"<!doctype html" in first_chunk.lower():
            temporary.unlink(missing_ok=True)
            return failed_record(url, "invalid_response", "The response body is HTML", status, content_type)
        temporary.replace(path)
    except Exception:
        response.close()
        temporary.unlink(missing_ok=True)
        raise
    return {
        "resolved_url": url, "host": urlparse(url).netloc, "status": "downloaded",
        "http_status": status, "content_type": content_type, "size_bytes": size, "sha256": digest.hexdigest(),
        "local_path": path.relative_to(config.ROOT).as_posix(), "fetched_at": utc_now(), "error": None,
    }


def update_database(connection, records):
    connection.executemany("""
        UPDATE attachment_download SET status = ?, http_status = ?, content_type = ?, size_bytes = ?,
               sha256 = ?, local_path = ?, fetched_at = ?, error = ?
        WHERE resolved_url = ?
    """, [[record.get(field) for field in ("status", "http_status", "content_type", "size_bytes", "sha256", "local_path", "fetched_at", "error", "resolved_url")]
          for record in records])
    connection.execute("DELETE FROM qc_summary WHERE check_name = 'attachment_downloads'")
    connection.execute("""
        INSERT INTO qc_summary
        SELECT 'attachment_downloads', 'INFO',
               count(*) FILTER (WHERE status = 'not_requested')::VARCHAR || ' not requested; ' ||
               count(*) FILTER (WHERE status = 'downloaded')::VARCHAR || ' downloaded; ' ||
               count(*) FILTER (WHERE status NOT IN ('not_requested', 'downloaded'))::VARCHAR || ' failed; ' ||
               count(*)::VARCHAR || ' unique URLs'
        FROM attachment_download
    """)


def download_all(limit: int | None = None, host: str | None = None) -> None:
    if not config.DUCKDB_PATH.exists():
        raise FileNotFoundError("Build the database first or restore it with make decompress")
    records = read_downloads()
    if not records:
        raise FileNotFoundError("The attachment catalogue is empty; run make build")
    pending = [url for url, record in sorted(records.items()) if record.get("status") in ("", "not_requested") and (host is None or record["host"] == host)]
    if limit is not None:
        if limit < 1:
            raise ValueError("--limit must be positive")
        pending = pending[:limit]
    log.info("Attachment batch: %d URLs%s", len(pending), f" on {host}" if host else "")
    if not pending:
        return
    client = Client()
    connection = duckdb.connect(str(config.DUCKDB_PATH))
    changed = []
    try:
        for index, url in enumerate(pending, 1):
            try:
                record = download_one(client, url)
            except InsufficientSpace as error:
                log.error("Stopping attachment batch: %s", error)
                break
            records[url] = record
            changed.append(record)
            if len(changed) >= 50:
                update_database(connection, changed)
                changed.clear()
            if index % 500 == 0:
                write_downloads(records.values())
            if index % 25 == 0 or index == len(pending):
                log.info("Processed %d/%d URLs", index, len(pending))
    finally:
        if changed:
            update_database(connection, changed)
        connection.close()
        write_downloads(records.values())
    counts = {}
    for record in records.values():
        counts[record["status"]] = counts.get(record["status"], 0) + 1
    log.info("Attachment catalogue status: %s", counts)
