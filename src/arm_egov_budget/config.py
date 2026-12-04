from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PAGES_DIR = RAW_DIR / "pages"
XML_DIR = RAW_DIR / "xml"
ATTACHMENTS_DIR = RAW_DIR / "attachments"
CATALOG_DIR = DATA_DIR / "catalog"
TRANSLATIONS_DIR = DATA_DIR / "translations"
SQL_DIR = ROOT / "sql"
DOCS_DIR = ROOT / "docs"
DUCKDB_PATH = DATA_DIR / "arm_egov_budget.duckdb"
ZSTD_PATH = DATA_DIR / "arm_egov_budget.duckdb.zst"
PARQUET_DIR = DATA_DIR / "parquet"
RELEASE_DIR = DATA_DIR / "release"
PARQUET_ZIP_PATH = RELEASE_DIR / "arm_egov_budget-parquet.zip"
XML_ZIP_PATH = RELEASE_DIR / "arm_egov_budget-xml-zst.zip"
ZSTD_LEVEL = 19

BASE_URL = "https://www.e-gov.am"
SECTION_URL = f"{BASE_URL}/interactive-budget/"
DATASETS = ("GOV_BUDGET", "GOV_CONTR", "GOV_GROUP", "GOV_CONTR_F", "GOV_ITEM", "GOV_MIN")
LANGS = ("hy", "en", "ru")

USER_AGENT = "arm-egov-budget-collector/0.1 (open data research; python-requests)"
HTTP_TIMEOUT = 120
HTTP_RETRIES = 4
HTTP_DELAY = 0.25
