import logging
import re
from urllib.parse import urljoin

from lxml import html

from . import config
from .http import Client
from .storage import write_compressed_bytes
from .utils import clean_text, sha256_bytes, utc_now, write_json
from .xml import parse_xml_bytes

log = logging.getLogger(__name__)


def page_details(raw: bytes) -> tuple[str | None, str | None]:
    tree = html.fromstring(raw)
    title = None
    for element in tree.xpath("//h3"):
        value = clean_text(" ".join(element.itertext()))
        if value and re.search(r"(?:19|20)\d{2}", value) and ("բյուջե" in value or "budget" in value.lower()):
            title = value
            break
    nodes = tree.xpath("//div[contains(concat(' ', normalize-space(@class), ' '), ' budget ')]/@data-url")
    return title, nodes[0] if nodes else None


def collect() -> None:
    client = Client()
    fetched_at = utc_now()
    root_response = client.get(config.SECTION_URL)
    root_raw = root_response.content
    root_path = config.PAGES_DIR / "hy" / "index.html"
    root_path.parent.mkdir(parents=True, exist_ok=True)
    root_path.write_bytes(root_raw)
    tree = html.fromstring(root_raw)
    archive_years = set()
    for href in tree.xpath("//a/@href"):
        match = re.search(r"/interactive-budget/(\d{4})/", href)
        if match:
            archive_years.add(int(match.group(1)))
    archive_years = sorted(archive_years)
    root_title, root_data_url = page_details(root_raw)
    if not root_title or not root_data_url:
        raise ValueError("The current interactive-budget section was not recognized")
    current_year = int(re.search(r"(?:19|20)\d{2}", root_title).group())
    if not archive_years:
        raise ValueError("No archive years were found")
    years = list(range(min(archive_years), current_year + 1))
    pages = []
    for year in years:
        is_current = year == current_year
        url = config.SECTION_URL if is_current else f"{config.SECTION_URL}{year}/"
        response = root_response if is_current else client.get(url)
        raw = response.content
        title, data_url = page_details(raw)
        path = config.PAGES_DIR / "hy" / f"{year}.html"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        pages.append({
            "page_id": f"hy_{year}", "lang": "hy", "budget_year": year, "url": url,
            "final_url": response.url, "http_status": response.status_code, "title": title,
            "data_base_url": urljoin(config.BASE_URL, data_url) if data_url else None,
            "is_current": is_current, "listed_on_main": is_current or year in archive_years,
            "recognized_section": bool(data_url), "fetched_at": fetched_at,
            "size_bytes": len(raw), "sha256": sha256_bytes(raw),
            "local_path": path.relative_to(config.ROOT).as_posix(),
        })
        log.info("Collected page %s (%s)", year, "listed" if pages[-1]["listed_on_main"] else "unlisted probe")
    for lang in ("en", "ru"):
        url = f"{config.BASE_URL}/{lang}/interactive-budget/"
        response = client.get(url, allow_not_found=True)
        raw = response.content
        title, data_url = page_details(raw) if response.status_code == 200 and raw else (None, None)
        path = config.PAGES_DIR / lang / "index.html"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        pages.append({
            "page_id": f"{lang}_root", "lang": lang, "budget_year": None, "url": url,
            "final_url": response.url, "http_status": response.status_code, "title": title,
            "data_base_url": None, "is_current": False, "listed_on_main": False,
            "recognized_section": bool(data_url), "fetched_at": fetched_at,
            "size_bytes": len(raw), "sha256": sha256_bytes(raw),
            "local_path": path.relative_to(config.ROOT).as_posix(),
        })
    files = []
    for page in (record for record in pages if record["lang"] == "hy"):
        year = page["budget_year"]
        for dataset in config.DATASETS:
            url = f"{page['data_base_url'].rstrip('/')}/{dataset}.XML"
            response = client.get(url, allow_not_found=True)
            file_id = f"{year}_{dataset.lower()}"
            path = config.XML_DIR / str(year) / f"{dataset}.XML.zst"
            record = {
                "file_id": file_id, "budget_year": year, "dataset": dataset,
                "source_lang": "hy", "url": url, "http_status": response.status_code,
                "fetched_at": fetched_at, "local_path": path.relative_to(config.ROOT).as_posix(),
                "size_bytes": None, "sha256": None, "source_rows": None, "parsed_rows": None,
                "compression": None, "compressed_size_bytes": None, "compressed_sha256": None,
                "parse_status": "not_found" if response.status_code == 404 else "downloaded",
                "parse_errors": [],
            }
            if response.status_code == 200:
                parsed = parse_xml_bytes(response.content, url)
                record.update({
                    "size_bytes": len(response.content), "sha256": sha256_bytes(response.content),
                    "source_rows": parsed.source_rows, "parsed_rows": len(parsed.rows),
                    "parse_status": parsed.status, "parse_errors": parsed.errors,
                    **write_compressed_bytes(response.content, path),
                })
            files.append(record)
            log.info("%s %s: HTTP %s, %s rows", year, dataset, response.status_code, record["parsed_rows"] or 0)
    published_years = sorted({record["budget_year"] for record in files if record["dataset"] == "GOV_BUDGET" and record["http_status"] == 200})
    write_json(config.CATALOG_DIR / "pages.json", pages)
    write_json(config.CATALOG_DIR / "files.json", files)
    write_json(config.CATALOG_DIR / "collection.json", {
        "collected_at": fetched_at, "source": config.SECTION_URL, "current_year": current_year,
        "listed_archive_years": archive_years, "probed_years": years, "published_years": published_years,
        "unavailable_years": sorted(set(years) - set(published_years)),
        "localized_sections": {lang: next(record["recognized_section"] for record in pages if record["page_id"] == f"{lang}_root") for lang in ("en", "ru")},
        "datasets": list(config.DATASETS), "n_files_available": sum(record["http_status"] == 200 for record in files),
        "xml_compression": "zstd", "zstd_level": config.ZSTD_LEVEL,
        "xml_original_bytes": sum(record["size_bytes"] or 0 for record in files),
        "xml_compressed_bytes": sum(record["compressed_size_bytes"] or 0 for record in files),
    })
    log.info("Collected %d available XML files for years %s", sum(record["http_status"] == 200 for record in files), published_years)
