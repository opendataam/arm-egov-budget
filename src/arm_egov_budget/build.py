import csv
import json
import logging
import os
from datetime import datetime
from itertools import islice
from urllib.parse import urljoin, urlparse

import duckdb

from . import config
from .storage import readable_database, source_bytes
from .translations import translated, translation_map
from .utils import clean_text, read_json, stable_id
from .xml import attributes_json, parse_xml_bytes

log = logging.getLogger(__name__)


def insert(connection, table: str, records, batch_size: int = 2000) -> int:
    columns = [row[0] for row in connection.execute(f"DESCRIBE {table}").fetchall()]
    iterator = iter(records)
    total = 0
    while True:
        batch = list(islice(iterator, batch_size))
        if not batch:
            break
        values = [record.get(column) for record in batch for column in columns]
        row_placeholders = "(" + ", ".join("?" for _ in columns) + ")"
        placeholders = ", ".join(row_placeholders for _ in batch)
        connection.execute(f"INSERT INTO {table} VALUES {placeholders}", values)
        total += len(batch)
    return total


def number(value):
    return float(value) if value not in (None, "") else None


def date(value):
    return datetime.strptime(value, "%Y%m%d").date() if value not in (None, "", "0", "00000000") else None


def integer(value):
    return int(value) if value not in (None, "") else None


def required(attributes: dict, name: str) -> str:
    value = attributes.get(name)
    if value in (None, ""):
        raise ValueError(f"Missing required XML attribute {name}: {attributes}")
    return value


def dimension_record(file, row_num, attributes, kind, code_fields, translations):
    name = clean_text(required(attributes, "NAME"))
    return {
        "budget_year": file["budget_year"], **{field: required(attributes, source) for field, source in code_fields},
        "name_hy": name, "name_en": translated(translations, name, "en"), "name_ru": translated(translations, name, "ru"),
        "text_id": stable_id("translation", name) if name else None, "source_data_year": integer(attributes.get("DATA")),
        "file_id": file["file_id"], "row_num": row_num,
    }


def attachment_records(file, row_num, attributes, page_url):
    for source_field, kind in (("FILENAME", "contract"), ("FILENAMEBC", "protocol")):
        references = [value.strip() for value in attributes.get(source_field, "").split(";") if value.strip()]
        for sequence, reference in enumerate(references, 1):
            resolved = urljoin(page_url, reference)
            attachment_id = stable_id("attachment", f"{file['file_id']}|{row_num}|{kind}|{sequence}|{reference}")
            yield {
                "attachment_id": attachment_id, "budget_year": file["budget_year"], "source_row_num": row_num,
                "contract_group_id": required(attributes, "CONTID"), "contract_number": required(attributes, "CONTRACT"),
                "attachment_kind": kind, "attachment_seq": sequence, "original_reference": reference,
                "resolved_url": resolved, "file_id": file["file_id"],
            }


def read_downloads() -> dict[str, dict]:
    path = config.CATALOG_DIR / "attachment_downloads.csv"
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as stream:
        records = {}
        for record in csv.DictReader(stream):
            record = {key: value if value != "" else None for key, value in record.items()}
            record["status"] = record.get("status") or "not_requested"
            records[record["resolved_url"]] = record
        return records


def write_downloads(records, path=None) -> None:
    fields = ["resolved_url", "host", "status", "http_status", "content_type", "size_bytes", "sha256", "local_path", "fetched_at", "error"]
    path = path or config.CATALOG_DIR / "attachment_downloads.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for record in sorted(records, key=lambda value: value["resolved_url"]):
            writer.writerow({field: record.get(field) or "" for field in fields})
    temporary.replace(path)


def write_attachment_catalog(records, path=None) -> None:
    fields = ["attachment_id", "budget_year", "source_row_num", "contract_group_id", "contract_number",
              "attachment_kind", "attachment_seq", "original_reference", "resolved_url", "file_id"]
    path = path or config.CATALOG_DIR / "attachments.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    temporary.replace(path)


def publish_files(replacements) -> None:
    backups = {}
    installed = []
    try:
        for _, destination in replacements:
            backup = destination.with_name(destination.name + ".previous")
            backup.unlink(missing_ok=True)
            if destination.exists():
                os.link(destination, backup)
                backups[destination] = backup
        for source, destination in replacements:
            source.replace(destination)
            installed.append(destination)
    except Exception:
        for destination in reversed(installed):
            destination.unlink(missing_ok=True)
        for destination, backup in reversed(list(backups.items())):
            backup.replace(destination)
        for backup in backups.values():
            backup.unlink(missing_ok=True)
        raise
    for backup in backups.values():
        backup.unlink(missing_ok=True)


def load_metadata(connection, translations):
    collection = read_json(config.CATALOG_DIR / "collection.json")
    languages = [
        ("hy", "Armenian", "Հայերեն", True),
        ("en", "English", "English", collection["localized_sections"]["en"]),
        ("ru", "Russian", "Русский", collection["localized_sections"]["ru"]),
    ]
    insert(connection, "meta_language", [dict(zip(("lang", "name_en", "name_native", "source_section_available"), row)) for row in languages])
    insert(connection, "meta_collection", [{
        key: json.dumps(value, ensure_ascii=False) if key.endswith("_years_json") or key == "datasets_json" else value
        for key, value in {
            "collected_at": collection["collected_at"], "source": collection["source"], "current_year": collection["current_year"],
            "listed_archive_years_json": collection["listed_archive_years"], "probed_years_json": collection["probed_years"],
            "published_years_json": collection["published_years"], "unavailable_years_json": collection["unavailable_years"],
            "datasets_json": collection["datasets"], "n_files_available": collection["n_files_available"],
        }.items()
    }])
    pages = read_json(config.CATALOG_DIR / "pages.json", [])
    for record in pages:
        title = record.get("title")
        record["title_en"] = translated(translations, title, "en")
        record["title_ru"] = translated(translations, title, "ru")
    insert(connection, "meta_page", pages)
    files = read_json(config.CATALOG_DIR / "files.json", [])
    for record in files:
        record["parse_errors_json"] = json.dumps(record.pop("parse_errors"), ensure_ascii=False)
    insert(connection, "meta_file", files)
    return sorted((record for record in files if record["http_status"] == 200), key=lambda record: record["file_id"])


def build() -> None:
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    temporary = config.DATA_DIR / "arm_egov_budget.building.duckdb"
    staged_attachments = config.CATALOG_DIR / "attachments.csv.building"
    staged_downloads = config.CATALOG_DIR / "attachment_downloads.csv.building"
    for path in (temporary, staged_attachments, staged_downloads):
        path.unlink(missing_ok=True)
    connection = duckdb.connect(str(temporary))
    translations = translation_map()
    attachments = []
    try:
        connection.execute("PRAGMA disable_progress_bar")
        connection.execute((config.SQL_DIR / "schema.sql").read_text(encoding="utf-8"))
        files = load_metadata(connection, translations)
        if not files:
            raise RuntimeError("No source XML files are available")
        pages = {record["budget_year"]: record for record in read_json(config.CATALOG_DIR / "pages.json", []) if record["lang"] == "hy"}
        for index, file in enumerate(files, 1):
            path = config.ROOT / file["local_path"]
            parsed = parse_xml_bytes(source_bytes(file), path)
            if len(parsed.rows) != file["parsed_rows"]:
                raise ValueError(f"Row count changed for {path}")
            insert(connection, "meta_field", [{"file_id": file["file_id"], **field} for field in parsed.fields])
            insert(connection, "raw_xml_row", ({"file_id": file["file_id"], "row_num": row_num, "attributes_json": attributes_json(attributes)}
                                               for row_num, attributes in enumerate(parsed.rows, 1)))
            typed = []
            for row_num, attributes in enumerate(parsed.rows, 1):
                dataset = file["dataset"]
                if dataset == "GOV_BUDGET":
                    typed.append({
                        "budget_year": file["budget_year"], "row_num": row_num,
                        "group_code": required(attributes, "GRP"), "subgroup_code": required(attributes, "SUBGROUP"),
                        "class_code": required(attributes, "CLASS"), "program_code": required(attributes, "PROGRAM"),
                        "ministry_code": required(attributes, "MINID"), "item_code": required(attributes, "ITEM"),
                        "plan_value": number(attributes.get("PLAN")), "change_value": number(attributes.get("CHANGE")),
                        "amount_value": number(attributes.get("AMOUNT")), "contract_group_id": attributes.get("CONTID"),
                        "snapshot_date": date(attributes.get("DATA")), "file_id": file["file_id"],
                    })
                elif dataset == "GOV_CONTR":
                    typed.append({
                        "budget_year": file["budget_year"], "row_num": row_num,
                        "contract_group_id": required(attributes, "CONTID"), "contract_number": required(attributes, "CONTRACT"),
                        "reference_number": attributes.get("COMREF"), "contract_value": number(attributes.get("CONTAMOUNT")),
                        "paid_value": number(attributes.get("PAYAMOUNT")), "advance_value": number(attributes.get("PREAMOUNT")),
                        "paid_advance_value": number(attributes.get("PAYPREAMOUNT")), "start_date": date(attributes.get("CONTBEGIN")),
                        "end_date": date(attributes.get("CONTEND")), "beneficiary_name_hy": clean_text(attributes.get("BENCUST")),
                        "snapshot_date": date(attributes.get("DATA")), "file_id": file["file_id"],
                    })
                elif dataset == "GOV_GROUP":
                    typed.append(dimension_record(file, row_num, attributes, "group", [
                        ("group_code", "GROWP"), ("subgroup_code", "SUBGROUP"), ("class_code", "CLASS"), ("program_code", "PROGRAM")], translations))
                elif dataset == "GOV_MIN":
                    typed.append(dimension_record(file, row_num, attributes, "ministry", [("ministry_code", "MINID")], translations))
                elif dataset == "GOV_ITEM":
                    typed.append(dimension_record(file, row_num, attributes, "item", [("item_code", "ITEM")], translations))
                elif dataset == "GOV_CONTR_F":
                    attachments.extend(attachment_records(file, row_num, attributes, pages[file["budget_year"]]["url"]))
            table = {"GOV_BUDGET": "budget_allocation", "GOV_CONTR": "procurement_contract", "GOV_GROUP": "dim_budget_group",
                     "GOV_MIN": "dim_ministry", "GOV_ITEM": "dim_expense_item"}.get(file["dataset"])
            if table:
                insert(connection, table, typed)
            log.info("[%d/%d] parsed %s: %d rows", index, len(files), file["file_id"], len(parsed.rows))
        insert(connection, "contract_attachment", attachments)
        previous = read_downloads()
        downloads = {}
        for url in sorted({record["resolved_url"] for record in attachments}):
            record = previous.get(url, {"resolved_url": url, "host": urlparse(url).netloc, "status": "not_requested"})
            record["host"] = urlparse(url).netloc
            record["status"] = record.get("status") or "not_requested"
            downloads[url] = record
        insert(connection, "attachment_download", downloads.values())
        write_attachment_catalog(attachments, staged_attachments)
        write_downloads(downloads.values(), staged_downloads)
        insert(connection, "translation", [{"text_id": record["text_id"], "hy": hy, "en": record.get("en") or None,
                                            "ru": record.get("ru") or None, "method": record.get("method") or None,
                                            "reviewed": str(record.get("reviewed")).lower() == "true"}
                                           for hy, record in sorted(translations.items())])
        connection.execute((config.SQL_DIR / "views.sql").read_text(encoding="utf-8"))
        connection.execute((config.SQL_DIR / "qc.sql").read_text(encoding="utf-8"))
        errors = connection.execute("SELECT check_name, details FROM qc_summary WHERE status = 'ERROR'").fetchall()
        counts = dict(connection.execute("SELECT 'allocations', count(*)::VARCHAR FROM budget_allocation UNION ALL SELECT 'contracts', count(*)::VARCHAR FROM procurement_contract UNION ALL SELECT 'attachments', count(*)::VARCHAR FROM contract_attachment").fetchall())
        connection.close()
        if errors:
            raise RuntimeError(f"Database quality checks failed: {errors}")
        publish_files([(temporary, config.DUCKDB_PATH),
                       (staged_attachments, config.CATALOG_DIR / "attachments.csv"),
                       (staged_downloads, config.CATALOG_DIR / "attachment_downloads.csv")])
        log.info("Built %s: %s", config.DUCKDB_PATH, counts)
    except Exception:
        connection.close()
        for path in (temporary, staged_attachments, staged_downloads):
            path.unlink(missing_ok=True)
        raise


def print_qc() -> None:
    with readable_database() as path:
        connection = duckdb.connect(str(path), read_only=True)
        rows = connection.execute("SELECT check_name, status, details FROM qc_summary ORDER BY check_name").fetchall()
        connection.close()
    for name, status, details in rows:
        print(f"{status:5} {name:36} {details}")
    if any(status == "ERROR" for _, status, _ in rows):
        raise RuntimeError("Database has failed quality checks")
