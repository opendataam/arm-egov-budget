import csv
import html
import logging
import re
import time

import duckdb

from . import config
from .http import Client
from .storage import readable_database
from .utils import clean_text, stable_id

log = logging.getLogger(__name__)
LABELS_PATH = config.TRANSLATIONS_DIR / "labels.csv"
OVERRIDES_PATH = config.TRANSLATIONS_DIR / "overrides.csv"
FIELDS = ("text_id", "hy", "en", "ru", "method", "reviewed")
ENDPOINT = "https://translate.googleapis.com/translate_a/single"


def contains_armenian(value) -> bool:
    return bool(value and re.search(r"[\u0531-\u0587]", value))


def read_csv(path) -> dict[str, dict]:
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as stream:
        return {record["hy"]: record for record in csv.DictReader(stream) if record.get("hy")}


def translation_map() -> dict[str, dict]:
    records = read_csv(LABELS_PATH)
    for source_text, override in read_csv(OVERRIDES_PATH).items():
        records[source_text] = {
            "text_id": stable_id("translation", source_text), "hy": source_text,
            "en": override.get("en"), "ru": override.get("ru"),
            "method": "manual_override", "reviewed": "true",
        }
    return records


def translated(records, source_text, lang: str):
    if source_text is None or source_text == "" or lang == "hy":
        return source_text
    record = records.get(source_text)
    return (record.get(lang) or None) if record else None


def required_texts() -> list[str]:
    with readable_database() as path:
        connection = duckdb.connect(str(path), read_only=True)
        queries = [
            "SELECT name_hy FROM dim_budget_group",
            "SELECT name_hy FROM dim_ministry",
            "SELECT name_hy FROM dim_expense_item",
            "SELECT title FROM meta_page WHERE lang = 'hy'",
        ]
        texts = set()
        for query in queries:
            texts.update(row[0] for row in connection.execute(query).fetchall())
        connection.close()
    return sorted({clean_text(text) for text in texts if contains_armenian(text)})


def write_labels(records: dict[str, dict]) -> None:
    LABELS_PATH.parent.mkdir(parents=True, exist_ok=True)
    temporary = LABELS_PATH.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        for source_text in sorted(records):
            record = records[source_text]
            writer.writerow({field: record.get(field, "") for field in FIELDS})
    temporary.replace(LABELS_PATH)


def decode_response(payload) -> str:
    return clean_text(html.unescape("".join(segment[0] for segment in payload[0] if segment and segment[0])))


def translate_one(client: Client, source_text: str, lang: str) -> str:
    for attempt in range(4):
        try:
            response = client.get(ENDPOINT, retries=1, params={"client": "gtx", "sl": "hy", "tl": lang, "dt": "t", "q": source_text})
            break
        except RuntimeError as error:
            response = getattr(error.__cause__, "response", None)
            if attempt == 3:
                raise
            if response is not None and response.status_code == 429:
                retry_after = response.headers.get("Retry-After", "")
                wait = int(retry_after) if retry_after.isdigit() else 60 * (attempt + 1)
                log.warning("Translation rate limit (HTTP 429); waiting %d seconds", wait)
            elif response is None or response.status_code >= 500:
                wait = 5 * (attempt + 1)
                log.warning("Temporary translation service failure; retrying in %d seconds", wait)
            else:
                raise
            time.sleep(wait)
    target = decode_response(response.json())
    if not target:
        raise ValueError(f"Empty {lang} translation for {source_text!r}")
    return target


def translation_state() -> tuple[dict[str, dict], list[tuple[str, str]]]:
    texts = required_texts()
    existing = read_csv(LABELS_PATH)
    overrides = read_csv(OVERRIDES_PATH)
    records = {}
    pending = []
    for source_text in texts:
        record = existing.get(source_text, {
            "text_id": stable_id("translation", source_text), "hy": source_text,
            "en": "", "ru": "", "method": "", "reviewed": "false",
        })
        record["hy"] = source_text
        record["text_id"] = stable_id("translation", source_text)
        records[source_text] = record
        for lang in ("en", "ru"):
            if not record.get(lang) and source_text not in overrides:
                pending.append((source_text, lang))
    return records, pending


def translate(offline: bool = False) -> None:
    records, pending = translation_state()
    log.info("Translation memory: %d texts, %d missing translations", len(records), len(pending))
    if offline:
        write_labels(records)
        return
    client = Client(delay=0.5)
    try:
        for index, (source_text, lang) in enumerate(pending, 1):
            target = translate_one(client, source_text, lang)
            record = records[source_text]
            record[lang] = target
            methods = {part for part in record.get("method", "").split("+") if part}
            methods.add(f"google_{lang}")
            record["method"] = "+".join(sorted(methods))
            if index % 20 == 0 or index == len(pending):
                write_labels(records)
                log.info("Translated %d/%d missing strings", index, len(pending))
    finally:
        write_labels(records)
