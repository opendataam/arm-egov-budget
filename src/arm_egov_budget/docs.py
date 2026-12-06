import json
import logging

import duckdb

from . import config
from .storage import readable_database
from .utils import read_json

log = logging.getLogger(__name__)
PREFIXES = [("meta_", "Metadata and provenance"), ("dim_", "Trilingual dimensions"), ("raw_", "Generic source rows"),
            ("budget_", "Budget allocations"), ("procurement_", "Contracts"), ("contract_", "Attachments"),
            ("attachment_", "Attachment downloads"), ("translation", "Translations"), ("qc_", "Data quality"), ("v_", "Views")]
TEXT = {
    "en": {
        "inventory": "Source inventory", "quality": "Data quality", "generated": "Generated from DuckDB by `make docs`; do not edit manually.",
        "inventory_summary": "The catalogue contains **{available} available .XML.zst files** ({compressed:.1f} MiB compressed from {size:.1f} MiB) for **{years} published years**.",
        "inventory_unavailable": "The {unavailable_years} dataset URLs return HTTP 404 and remain in the manifest.",
        "inventory_complete": "No unavailable years were found in the probed range.",
        "inventory_headers": ["year", "dataset", "HTTP", "rows", "original, KiB", "zstd, KiB", "parse", "source"],
        "quality_summary": "The database contains **{raw:,} raw XML rows**, **{allocations:,} allocations**, **{contracts:,} contracts** and **{attachments:,} attachment links** ({urls:,} unique URLs).",
        "storage_summary": "**Verified compressed storage:** DuckDB {db_original:.1f} → {db_compressed:.1f} MiB; source XML {xml_original:.1f} → {xml_compressed:.1f} MiB; Parquet {parquet:.1f} MiB. All Parquet objects passed exact two-way comparison, and restored XML/DuckDB bytes passed SHA-256 checks.",
        "quality_headers": ["check", "status"],
        "checks": {"available_xml_files": "Available XML files", "xml_row_counts": "Source/parsed row counts", "xml_recovery": "XML control-byte recovery",
                   "source_year_gaps": "Source year gaps", "translation_coverage": "Translation coverage", "allocation_group_labels": "Exact functional classification labels",
                   "allocation_ministry_labels": "Ministry labels", "allocation_item_labels": "Expense-item labels", "allocation_contract_links": "Allocation/contract CONTID links",
                   "contract_attachment_join": "Contract/attachment joins", "contract_date_anomalies": "Contract date anomalies",
                   "attachment_downloads": "Attachment download state", "row_totals": "Row totals"},
        "caveats": [
            "**{missing_group} allocation rows** have no exact group/subgroup/class/program label in the same year's `GOV_GROUP`; their codes and values remain available.",
            "**{missing_ministry} allocation rows** use ministry code `000000`, which is absent from `GOV_MIN`; no institution name is invented for them.",
            "Recovered XML files: {recovery_files}. Only the temporary parsing copy removes forbidden control bytes; original bytes and diagnostics are preserved.",
            "Machine translations are not human-reviewed unless `translation.reviewed` is true. Beneficiary proper names are intentionally not translated.",
            "Attachment catalogue rows are not downloaded documents. Consult `v_contract_attachment.download_status` and `attachment_download` for actual retrieval state.",
        ],
    },
    "hy": {
        "inventory": "Աղբյուրների գրանցամատյան", "quality": "Տվյալների որակ", "generated": "Ստեղծվել է DuckDB-ից `make docs` հրամանով․ ձեռքով մի խմբագրեք։",
        "inventory_summary": "Գրանցամատյանը ներառում է **{available} հասանելի .XML.zst ֆայլ** ({compressed:.1f} ՄԲ սեղմված՝ սկզբնական {size:.1f} ՄԲ-ից) **{years} հրապարակված տարիների** համար։",
        "inventory_unavailable": "{unavailable_years} թվականների տվյալների URL-ները վերադարձնում են HTTP 404 և պահպանվում են գրանցամատյանում։",
        "inventory_complete": "Հետազոտված տարիներում բացակայող տվյալներ չկան։",
        "inventory_headers": ["տարի", "տվյալների խումբ", "HTTP", "տողեր", "սկզբնական, ԿԲ", "zstd, ԿԲ", "վերլուծություն", "աղբյուր"],
        "quality_summary": "Բազան ներառում է **{raw:,} սկզբնական XML տող**, **{allocations:,} բյուջետային դիրք**, **{contracts:,} պայմանագիր** և **{attachments:,} հավելվածի հղում** ({urls:,} եզակի URL)։",
        "storage_summary": "**Ստուգված սեղմված պահոց.** DuckDB՝ {db_original:.1f} → {db_compressed:.1f} ՄԲ, սկզբնական XML՝ {xml_original:.1f} → {xml_compressed:.1f} ՄԲ, Parquet՝ {parquet:.1f} ՄԲ։ Բոլոր Parquet օբյեկտները անցել են ճշգրիտ երկկողմ համեմատություն, իսկ վերականգնված XML/DuckDB բայթերը՝ SHA-256 ստուգում։",
        "quality_headers": ["ստուգում", "կարգավիճակ"],
        "checks": {"available_xml_files": "Հասանելի XML ֆայլեր", "xml_row_counts": "Սկզբնական/վերլուծված տողերի քանակ", "xml_recovery": "XML կառավարման բայթերի մաքրում",
                   "source_year_gaps": "Տարիների բացակայություն", "translation_coverage": "Թարգմանությունների լրիվություն", "allocation_group_labels": "Գործառնական դասակարգման ճշգրիտ պիտակներ",
                   "allocation_ministry_labels": "Նախարարությունների պիտակներ", "allocation_item_labels": "Ծախսային հոդվածների պիտակներ", "allocation_contract_links": "Բյուջետային տողերի և պայմանագրերի CONTID կապեր",
                   "contract_attachment_join": "Պայմանագրերի և հավելվածների կապեր", "contract_date_anomalies": "Պայմանագրերի ամսաթվերի անոմալիաներ",
                   "attachment_downloads": "Հավելվածների ներբեռնման վիճակ", "row_totals": "Տողերի ընդհանուր քանակ"},
        "caveats": [
            "**{missing_group} բյուջետային տող** չունի նույն տարվա `GOV_GROUP`-ում խմբի/ենթախմբի/դասի/ծրագրի ճշգրիտ պիտակ․ ծածկագրերն ու արժեքները պահպանված են։",
            "**{missing_ministry} բյուջետային տող** օգտագործում է `000000` նախարարության ծածկագիր, որը բացակայում է `GOV_MIN`-ից․ հաստատության անվանում չի հորինվում։",
            "XML վերականգնված ֆայլերի քանակը՝ {recovery_files}։ Կառավարման բայթերը հեռացվում են միայն վերլուծված պատճենից․ սկզբնական բայթերն ու ախտորոշումը պահպանվում են։",
            "Մեքենայական թարգմանությունները մարդու կողմից ստուգված չեն, եթե `translation.reviewed` դաշտը ճշմարիտ չէ։ Շահառուների սեփական անունները միտումնավոր չեն թարգմանվում։",
            "Հավելվածների գրանցամատյանի տողերը ներբեռնված փաստաթղթեր չեն։ Իրական վիճակի համար օգտագործեք `v_contract_attachment.download_status` և `attachment_download`։",
        ],
    },
    "ru": {
        "inventory": "Перечень источников", "quality": "Качество данных", "generated": "Создано из DuckDB командой `make docs`; не редактировать вручную.",
        "inventory_summary": "Каталог содержит **{available} доступных файлов .XML.zst** ({compressed:.1f} МиБ после сжатия; {size:.1f} МиБ исходных данных) за **{years} опубликованных лет**.",
        "inventory_unavailable": "URL наборов за {unavailable_years} годы возвращают HTTP 404 и сохранены в манифесте.",
        "inventory_complete": "В проверяемом диапазоне нет недоступных лет.",
        "inventory_headers": ["год", "набор", "HTTP", "строк", "исходный, КиБ", "zstd, КиБ", "разбор", "источник"],
        "quality_summary": "База содержит **{raw:,} исходных XML-строк**, **{allocations:,} бюджетных записей**, **{contracts:,} договоров** и **{attachments:,} ссылок на вложения** ({urls:,} уникальных URL).",
        "storage_summary": "**Проверенное сжатое хранилище:** DuckDB {db_original:.1f} → {db_compressed:.1f} МиБ; исходный XML {xml_original:.1f} → {xml_compressed:.1f} МиБ; Parquet {parquet:.1f} МиБ. Все объекты Parquet прошли точное двустороннее сравнение, а восстановленные байты XML/DuckDB — проверку SHA-256.",
        "quality_headers": ["проверка", "статус"],
        "checks": {"available_xml_files": "Доступные XML-файлы", "xml_row_counts": "Число исходных/разобранных строк", "xml_recovery": "Очистка управляющих байтов XML",
                   "source_year_gaps": "Пропуски лет", "translation_coverage": "Полнота переводов", "allocation_group_labels": "Точные названия функциональной классификации",
                   "allocation_ministry_labels": "Названия ведомств", "allocation_item_labels": "Названия статей расходов", "allocation_contract_links": "Связи CONTID бюджетных строк и договоров",
                   "contract_attachment_join": "Связи договоров и вложений", "contract_date_anomalies": "Аномалии дат договоров",
                   "attachment_downloads": "Состояние скачивания вложений", "row_totals": "Общее число строк"},
        "caveats": [
            "**{missing_group} бюджетных строк** не имеют точного названия группы/подгруппы/класса/программы в `GOV_GROUP` того же года; коды и значения сохранены.",
            "**{missing_ministry} бюджетных строк** используют код ведомства `000000`, отсутствующий в `GOV_MIN`; название учреждения для них не выдумывается.",
            "XML-файлов, потребовавших восстановления: {recovery_files}. Запрещённые управляющие байты удаляются только в разобранной копии; исходные байты и диагностика сохранены.",
            "Машинные переводы не считаются проверенными человеком, если `translation.reviewed` не равно true. Имена контрагентов намеренно не переводятся.",
            "Строки каталога вложений не означают скачанные документы. Фактическое состояние смотрите в `v_contract_attachment.download_status` и `attachment_download`.",
        ],
    },
}


def md(value) -> str:
    return "" if value is None else str(value).replace("|", "\\|").replace("\n", " ")


def row(values) -> str:
    return "| " + " | ".join(md(value) for value in values) + " |"


def year_list(years, lang: str) -> str:
    if len(years) == 1:
        return str(years[0])
    conjunction = {"en": " and ", "hy": " և ", "ru": " и "}[lang]
    return ", ".join(str(year) for year in years[:-1]) + conjunction + str(years[-1])


def write_inventory(connection) -> None:
    files = connection.execute("""
        SELECT budget_year, dataset, http_status, parsed_rows, round(size_bytes / 1024.0),
               round(compressed_size_bytes / 1024.0), parse_status, url
        FROM meta_file ORDER BY budget_year, dataset
    """).fetchall()
    available = [record for record in files if record[2] == 200]
    years = len({record[0] for record in available})
    size = sum(record[4] or 0 for record in available) / 1024
    compressed = sum(record[5] or 0 for record in available) / 1024
    unavailable = json.loads(connection.execute("SELECT unavailable_years_json FROM meta_collection").fetchone()[0])
    for lang, text in TEXT.items():
        availability = (text["inventory_unavailable"].format(unavailable_years=year_list(unavailable, lang))
                        if unavailable else text["inventory_complete"])
        summary = text["inventory_summary"].format(available=len(available), size=size, compressed=compressed, years=years)
        lines = [f"# {text['inventory']}", "", text["generated"], "", f"{summary} {availability}", "",
                 row(text["inventory_headers"]), "|" + "---|" * len(text["inventory_headers"])]
        for year, dataset, status, rows, kb, compressed_kb, parse_status, url in files:
            source = f"[{dataset}.XML]({url})" if status == 200 else dataset
            lines.append(row([year, dataset, status, rows, kb, compressed_kb, parse_status, source]))
        path = config.DOCS_DIR / lang / "inventory.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_quality(connection) -> None:
    counts = connection.execute("""
        SELECT (SELECT count(*) FROM raw_xml_row), (SELECT count(*) FROM budget_allocation),
               (SELECT count(*) FROM procurement_contract), (SELECT count(*) FROM contract_attachment),
               (SELECT count(*) FROM attachment_download)
    """).fetchone()
    checks = dict(connection.execute("SELECT check_name, status FROM qc_summary").fetchall())
    metrics = connection.execute("""
        SELECT
            (SELECT count(*) FROM budget_allocation a LEFT JOIN dim_budget_group g
                USING (budget_year, group_code, subgroup_code, class_code, program_code) WHERE g.name_hy IS NULL),
            (SELECT count(*) FROM budget_allocation a LEFT JOIN dim_ministry m USING (budget_year, ministry_code) WHERE m.name_hy IS NULL),
            (SELECT count(*) FROM meta_file WHERE parse_status = 'recovered')
    """).fetchone()
    snapshot = read_json(config.CATALOG_DIR / "snapshot.json", {})
    for lang, text in TEXT.items():
        numbers = [f"{value:,}" for value in metrics]
        if lang == "ru":
            numbers = [value.replace(",", " ") for value in numbers]
        caveat_values = dict(zip(("missing_group", "missing_ministry", "recovery_files"), numbers))
        storage = ""
        if snapshot:
            storage = text["storage_summary"].format(
                db_original=snapshot["source_database"]["size_bytes"] / 1024**2,
                db_compressed=snapshot["compressed_database"]["size_bytes"] / 1024**2,
                xml_original=snapshot["source_xml"]["original_bytes"] / 1024**2,
                xml_compressed=snapshot["source_xml"]["compressed_bytes"] / 1024**2,
                parquet=snapshot["parquet_size_bytes"] / 1024**2,
            )
        lines = [f"# {text['quality']}", "", text["generated"], "",
                 text["quality_summary"].format(raw=counts[0], allocations=counts[1], contracts=counts[2], attachments=counts[3], urls=counts[4]), "",
                 storage, "", row(text["quality_headers"]), "|---|---|"]
        for name, title in text["checks"].items():
            lines.append(row([title, checks.get(name, "")]))
        for name, status in checks.items():
            if name not in text["checks"]:
                lines.append(row([f"`{name}`", status]))
        lines.extend(["", "## Notes" if lang == "en" else "## Նշումներ" if lang == "hy" else "## Примечания", ""])
        lines.extend(f"- {value.format(**caveat_values)}" for value in text["caveats"])
        lines.extend(["", "Run `make qc` for numeric details of every check." if lang == "en" else
                      "Յուրաքանչյուր ստուգման թվային մանրամասների համար գործարկեք `make qc`։" if lang == "hy" else
                      "Для числовых подробностей каждой проверки выполните `make qc`.", ""])
        (config.DOCS_DIR / lang / "data_quality.md").write_text("\n".join(lines), encoding="utf-8")


def write_dictionary(connection) -> None:
    objects = connection.execute("""
        SELECT table_name, 'table', comment FROM duckdb_tables() WHERE schema_name = 'main'
        UNION ALL
        SELECT view_name, 'view', comment FROM duckdb_views() WHERE schema_name = 'main' AND NOT internal
        ORDER BY 1
    """).fetchall()
    columns = connection.execute("""
        SELECT table_name, column_name, data_type, comment FROM duckdb_columns()
        WHERE schema_name = 'main' ORDER BY table_name, column_index
    """).fetchall()
    by_table = {}
    for table, name, data_type, comment in columns:
        by_table.setdefault(table, []).append((name, data_type, comment))
    lines = ["# Data dictionary", "", "Generated from DuckDB catalog comments by `make docs`; do not edit manually.",
             "Localized schema overviews are in [English](en/database.md), [Armenian](hy/database.md) and [Russian](ru/database.md).", ""]
    for prefix, title in PREFIXES:
        selected = [record for record in objects if record[0].startswith(prefix)]
        if not selected:
            continue
        lines.extend([f"## {title}", ""])
        for name, kind, comment in selected:
            count = connection.execute(f'SELECT count(*) FROM "{name}"').fetchone()[0]
            lines.extend([f"### `{name}` ({kind}, {count:,} rows)", "", md(comment) or "No description.", "",
                          "| column | type | description |", "|---|---|---|"])
            for column, data_type, column_comment in by_table.get(name, []):
                lines.append(row([f"`{column}`", data_type, column_comment]))
            lines.append("")
    (config.DOCS_DIR / "data_dictionary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def generate() -> None:
    with readable_database() as path:
        connection = duckdb.connect(str(path), read_only=True)
        write_inventory(connection)
        write_quality(connection)
        write_dictionary(connection)
        connection.close()
    log.info("Generated the data dictionary, inventories and quality reports in three languages")
