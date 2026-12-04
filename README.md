# Armenia e-gov interactive budget: trilingual DuckDB

**English** | [Հայերեն](README.hy.md) | [Русский](README.ru.md)

A reproducible collector, normalized [DuckDB](https://duckdb.org/) database, trilingual translation memory, documentation and executable Jupyter notebooks for the [interactive budget of the Republic of Armenia](https://www.e-gov.am/interactive-budget/).

The collected snapshot covers **nine published years**: 2016, 2017, 2019–2024 and 2026. It contains **54 XML files**, **33,072 budget allocations**, **138,568 procurement contracts** and **323,292 generic source XML rows**. The translation memory covers **2,468 unique Armenian labels** in English and Russian with no missing translations. The source section itself is Armenian; its English and Russian URLs do not expose localized datasets.

## Deliverables

- `data/arm_egov_budget.duckdb.zst` — verified ZStandard DuckDB snapshot with normalized allocations, contracts, trilingual classifications, metadata, raw rows and QC;
- `data/raw/xml/<year>/*.XML.zst` — all 54 source XML datasets, compressed at level 19 and versioned without uncompressed copies;
- `data/parquet/` — 20 tables/views as ZStandard-compressed Parquet plus `manifest.json` with schemas, row counts and SHA-256;
- `data/raw/pages/` — source HTML and language probes (not versioned);
- `data/catalog/` — collection/page/file/snapshot manifests, checksums, attachment relationships and per-URL download state;
- `data/translations/` — persistent hy/en/ru labels and manual terminology overrides;
- `docs/en/`, `docs/hy/`, `docs/ru/` — localized guides, generated inventories and executed `examples.ipynb` notebooks.

The attachment catalogue contains **399,421 links / 386,410 unique URLs**. Cataloguing is not downloading: the external corpus can require hundreds of gigabytes, and old relative e-gov links often return HTML. A separate bounded, resumable downloader records actual files, hashes and access errors.

## Compressed storage

| artifact | stored form | size |
|---|---|---:|
| 54 source XML files | `.XML.zst`, level 19 | 71,701,419 → **8,066,347 bytes** |
| DuckDB | `.duckdb.zst`, level 19 | 159,657,984 → **about 56.6 MB** |
| 20 DuckDB tables/views | Parquet with ZStandard | **about 60.5 MB** |

The versioned compressed artifacts total **about 125.1 MB**, about **46% less** than the original XML + DuckDB bytes, while also providing Parquet. Uncompressed XML and DuckDB files are not retained in the repository. Every Parquet object passed an exact two-way `EXCEPT ALL` comparison; every compressed XML and the DuckDB snapshot passed decompression SHA-256 verification. See `data/catalog/snapshot.json` and `data/parquet/manifest.json`.

`make decompress` restores a working DuckDB when required. Notebooks restore a compressed database into a temporary project directory, verify it and remove it in the final cell. Release bundles are published in [GitHub Releases](https://github.com/opendataam/arm-egov-budget/releases).

## Build

Python 3.10+ and the `zstd` command-line tool are required. `make install` uses `uv` with Python 3.12 when available.

```bash
make install
make all       # collect → build → translate → final build → snapshot → docs → notebooks
make qc        # show stored quality checks
```

The translation step calls the public Google Translate endpoint only for missing strings and checkpoints every result. Existing translations and manual overrides are reused. For an offline rebuild from the collected snapshot:

```bash
make build
make snapshot  # export/verify Parquet, compress DuckDB and remove the working copy
make docs
make notebook
```

Mass attachment retrieval is intentionally not part of `make all`. To validate or retrieve a bounded batch:

```bash
PYTHONPATH=src .venv/bin/python -m arm_egov_budget attachments --host armeps.am --limit 100
```

See [maintenance](docs/en/maintenance.md) for resume behavior, disk safeguards and old e-gov links.

## Query

```bash
make decompress  # restore the working database if only the .zst snapshot exists
duckdb data/arm_egov_budget.duckdb -readonly -c "
SELECT budget_year,
       sum(adjusted_plan_value)::DOUBLE / 1e9 AS adjusted_plan_bn,
       sum(amount_value)::DOUBLE / 1e9 AS amount_bn,
       round(100 * sum(amount_value) / nullif(sum(adjusted_plan_value), 0), 2) AS execution_pct
FROM v_budget_allocation
GROUP BY budget_year
ORDER BY budget_year"
```

Useful objects include `v_budget_allocation`, `v_budget_by_ministry`, `v_budget_by_group`, `v_procurement_contract`, `v_contract_attachment`, `raw_xml_row`, `meta_file`, `translation` and `qc_summary`. See [database documentation](docs/en/database.md) and the [data dictionary](docs/data_dictionary.md).

Parquet can be queried without restoring the database:

```bash
duckdb -c "SELECT * FROM read_parquet('data/parquet/v_budget_by_group.parquet') WHERE budget_year = 2024 LIMIT 5"
```

## Jupyter notebooks

- [English notebook](docs/en/examples.ipynb)
- [Հայերեն նոթբուք](docs/hy/examples.ipynb)
- [Русская тетрадь](docs/ru/examples.ipynb)

Each notebook contains SQL, result tables, charts, trilingual label search, procurement and attachment examples, source lineage and quality checks. Outputs are saved for direct reading on GitHub. If no working DuckDB exists, the notebook restores and verifies the `.duckdb.zst` snapshot in a temporary project directory and deletes it in the final cell.

```bash
make lab LANG=en   # or hy, ru
make notebook      # execute all three locally and save outputs
```

The shared templates live in `scripts/generate_notebooks.py`; use `make notebooks-generate && make notebook` only after intentionally changing them.

## Repository layout

```text
├── Makefile                         reproducible pipeline commands
├── pyproject.toml                   package and dependencies
├── src/arm_egov_budget/
│   ├── collect.py                   pages/year discovery → XML + manifests
│   ├── xml.py                       strict XML parsing and control-byte handling
│   ├── build.py                     atomic typed/raw DuckDB rebuild
│   ├── attachments.py               bounded resumable document downloader
│   ├── translations.py              persistent hy/en/ru translation memory
│   ├── storage.py                   verified ZStandard reads/restores and XML migration
│   ├── snapshot.py                  Parquet export, verification and release bundles
│   └── docs.py                      generated inventories, QC and data dictionary
├── sql/
│   ├── schema.sql                   tables and catalog comments
│   ├── views.sql                    trilingual and aggregate views
│   └── qc.sql                       quality checks
├── scripts/                         shared notebook generator and runner
├── data/
│   ├── catalog/                     versionable manifests and link catalogue
│   ├── translations/                labels.csv and overrides.csv
│   ├── raw/xml/                     versioned .XML.zst source datasets
│   ├── parquet/                     versioned compressed Parquet + manifest
│   └── arm_egov_budget.duckdb.zst   canonical compressed database
└── docs/
    ├── en/, hy/, ru/                localized guides and examples.ipynb
    └── data_dictionary.md           generated table/column reference
```

## Important caveats

- Monetary values are unscaled and interpreted as AMD, although the XML has no explicit unit metadata. `adjusted_plan_value = plan_value + change_value`; `amount_value` is published execution.
- The allocation snapshots are dated 2020-08-17 for budget year 2020 and 2025-09-12 for budget year 2026. They are not complete-year execution totals.
- All six dataset URLs for 2018 and 2025 return HTTP 404. No values are imputed.
- 1,211 allocation rows lack an exact same-year functional-classification label, and 16 use the unlabelled ministry code `000000`. Codes and amounts are retained without invented labels.
- 135 year-specific dictionary rows have an empty source `NAME`; all language fields remain empty and `text_id` is null rather than receiving an invented translation.
- One current `GOV_GROUP.XML` contains four forbidden `0x02` bytes. Only the temporary parsing copy removes them; original bytes and diagnostics remain available.
- Machine translations are not human-reviewed unless `translation.reviewed` is true. Official beneficiary names are deliberately not translated.

## Documentation

- [Sources](docs/en/sources.md) · [Database](docs/en/database.md) · [Data quality](docs/en/data_quality.md) · [Maintenance](docs/en/maintenance.md)
- Armenian documentation: [docs/hy](docs/hy/)
- Russian documentation: [docs/ru](docs/ru/)

Data source: Republic of Armenia e-government portal, <https://www.e-gov.am>. External procurement documents are hosted on `armeps.am`. No repository code licence has been selected; source-data and document rights remain with their publishers.
