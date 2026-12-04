# Maintenance

Python 3.10+ is required. The Makefile uses `uv` with Python 3.12 when available and otherwise creates a standard virtual environment.

## Reproduce the core result

```bash
make install
make all
```

`make all` runs collection → initial build → missing translations → final build → generated documentation → execution of all three notebooks. It does **not** mass-download procurement attachments.

To work only from the collected local snapshot:

```bash
make build
make docs
make notebook
```

The build is atomic: `data/arm_egov_budget.building.duckdb` replaces the working database only after structural quality checks pass. `make clean` removes only generated working DuckDB files, not source snapshots or manifests.

## Refresh sources

```bash
make collect
make build
make qc
```

The collector discovers the current and archive years from the main Armenian page and probes missing years between the earliest archive and the current year. It saves response status, final URL, timestamp, byte size and SHA-256. XML is parsed strictly. If forbidden XML 1.0 control bytes are encountered, only those bytes are removed in a temporary parsing copy; any other XML syntax error stops processing. Original bytes remain untouched.

Review changes in `data/catalog/` after every refresh. In particular, check new missing years, changed row counts and `parse_status` values.

## Translation memory

```bash
make translate
make build
```

The translation command uses the public Google Translate endpoint for missing strings, without credentials. Existing entries are not retranslated. Results are checkpointed in `data/translations/labels.csv`; `method` records the provider/language and `reviewed` distinguishes manual review.

For an offline manifest refresh:

```bash
PYTHONPATH=src .venv/bin/python -m arm_egov_budget translate --offline
make build
```

Put curated terminology in `data/translations/overrides.csv` with columns `hy,en,ru`. Overrides take precedence over machine output. Do not add beneficiary proper names: they are intentionally excluded from translation.

## Attachment batches

First build the core database and catalogue. Then select a bounded batch:

```bash
# One external document, for connectivity validation
PYTHONPATH=src .venv/bin/python -m arm_egov_budget attachments --host armeps.am --limit 1

# Up to 100 pending external URLs
PYTHONPATH=src .venv/bin/python -m arm_egov_budget attachments --host armeps.am --limit 100

# Check old e-gov references; many will be recorded as invalid HTML responses
PYTHONPATH=src .venv/bin/python -m arm_egov_budget attachments --host www.e-gov.am --limit 100
```

Each run processes pending unique URLs in deterministic order. Files are named by the SHA-256 of their URL, written through a temporary `.part` file and checked for HTML/error responses. Successful files have content SHA-256 and byte size. State is saved in `data/catalog/attachment_downloads.csv` and updated in DuckDB. Existing files can be recognized after an interrupted run.

The downloader stops when free space approaches a 5 GiB reserve and limits individual files to 2 GiB. These safeguards do not make an attempted full mirror complete: inspect status counts and available disk before scheduling large batches.

## Notebooks and checks

```bash
make qc
make lint
make notebook
make lab LANG=en   # or hy, ru
```

`scripts/generate_notebooks.py` is the shared source for all three notebooks. After intentionally changing its templates, run `make notebooks-generate && make notebook`. Notebook execution is local and read-only with respect to DuckDB.

Generated inventories, quality reports and the data dictionary come from `make docs`; edit the generator rather than those output files. Localized `database.md`, `sources.md` and this maintenance guide are maintained manually.

## Repository hygiene

Do not commit `.venv/`, `data/raw/`, working DuckDB files or notebook checkpoints. Do commit source/catalog schemas, translation memory, curated overrides, scripts and documentation. No code licence has been selected; source-data and document rights remain with their publishers.
