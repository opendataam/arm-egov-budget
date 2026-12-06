# Maintenance

Python 3.10+ and the `zstd` command-line tool are required. The Makefile uses `uv` with Python 3.12 when available and otherwise creates a standard virtual environment. Install ZStandard with `brew install zstd` on macOS or `apt install zstd` on Debian/Ubuntu.

## Reproduce the core result

```bash
make install
make all
```

`make all` runs collection → initial build → missing translations → final build → verified compressed snapshot → generated documentation → execution of all three notebooks. It does **not** mass-download procurement attachments. After the snapshot step, documentation and notebooks read only compressed artifacts.

To work only from the collected local snapshot:

```bash
make build
make snapshot
make docs
make notebook
```

The database, attachment catalogue and download-state catalogue are published together only after structural quality checks pass; a failed publication restores the previous files. `make snapshot` exports and verifies Parquet, creates and verifies the `.duckdb.zst`, then removes the working DuckDB. `make clean` removes only generated working/temporary files, not compressed sources, Parquet or manifests.

## Refresh sources

```bash
make collect
make build
make snapshot
make qc
```

The collector discovers the current and archive years from the main Armenian page and probes missing years between the earliest archive and the current year. It saves response status, final URL, timestamp, byte size and SHA-256. XML is parsed strictly. If forbidden XML 1.0 control bytes are encountered, only those bytes are removed in a temporary parsing copy; any other XML syntax error stops processing. Original bytes remain untouched.

Review changes in `data/catalog/` after every refresh. In particular, check new missing years, changed row counts and `parse_status` values.

## Compressed snapshots and Parquet

`make snapshot` performs all of the following:

1. Migrates every available source XML to `.XML.zst` at level 19, verifies the decompressed bytes against the original SHA-256 and removes uncompressed XML only after all 54 files verify.
2. Exports every DuckDB table and view as Parquet with ZStandard compression and checks exact two-way `EXCEPT ALL` equality.
3. Compresses the DuckDB at level 19 and verifies its decompressed SHA-256 before deleting the working database.
4. Writes `data/parquet/manifest.json` and `data/catalog/snapshot.json`, then creates `data/release/arm_egov_budget-parquet.zip` and `arm_egov_budget-xml-zst.zip`.

Current compressed sizes are 8,066,347 bytes for source XML (from 71,701,419), about 56.6 MB for DuckDB (from 159,657,984) and about 60.5 MB for 20 Parquet objects. Release directories and temporary working copies are not versioned; `.XML.zst`, `.duckdb.zst`, `data/parquet/` and manifests are versioned.

Useful commands:

```bash
make snapshot       # idempotently rebuild and verify all compressed artifacts
make decompress     # restore data/arm_egov_budget.duckdb; refuses to overwrite an existing file
make extract-xml    # restore original .XML files alongside the preserved .zst versions
make compress-sources  # migrate only XML, with verification before deleting old copies
make clean          # remove working/temporary copies, preserving all compressed artifacts
```

Query Parquet directly without a working DuckDB:

```bash
duckdb -c "SELECT * FROM read_parquet('data/parquet/v_budget_by_group.parquet') WHERE budget_year = 2024 LIMIT 5"
```

## Translation memory

```bash
make translate
make build
make snapshot
```

The translation command uses the public Google Translate endpoint for missing strings, without credentials. Existing entries are not retranslated. Results are checkpointed in `data/translations/labels.csv`; `method` records the provider/language and `reviewed` distinguishes manual review.

For an offline manifest refresh:

```bash
PYTHONPATH=src .venv/bin/python -m arm_egov_budget translate --offline
make build
```

Put curated terminology in `data/translations/overrides.csv` with columns `hy,en,ru`. Overrides take precedence over machine output. Do not add beneficiary proper names: they are intentionally excluded from translation.

## Attachment batches

First build the core database and catalogue, or run `make decompress` if only the compressed DuckDB exists. Then select a bounded batch:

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

`scripts/generate_notebooks.py` is the shared source for all three notebooks. After intentionally changing its templates, run `make notebooks-generate && make notebook`. Notebook execution is local and read-only with respect to DuckDB. If no working database exists, each notebook decompresses the verified `.duckdb.zst` into `data/.notebook-*`, checks its SHA-256 and removes the temporary copy in the final cell. `make clean` removes leftovers after an interrupted execution.

Generated inventories, quality reports and the data dictionary come from `make docs`; edit the generator rather than those output files. Localized `database.md`, `sources.md` and this maintenance guide are maintained manually.

## Repository hygiene

Do not commit `.venv/`, working/temporary DuckDB files, uncompressed XML, raw pages/attachments, release bundles or notebook checkpoints. Do commit `.XML.zst`, `.duckdb.zst`, `data/parquet/`, source/catalog schemas, translation memory, curated overrides, scripts and documentation. No code licence has been selected; source-data and document rights remain with their publishers.
