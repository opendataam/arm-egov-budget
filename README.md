# Armenia e-gov interactive budget: trilingual DuckDB

**English** | [Հայերեն](README.hy.md) | [Русский](README.ru.md)

A reproducible collector, normalized [DuckDB](https://duckdb.org/) database, trilingual translation memory, documentation and executable Jupyter notebooks for the [interactive budget of the Republic of Armenia](https://www.e-gov.am/interactive-budget/).

The collected snapshot covers **nine published years**: 2016, 2017, 2019–2024 and 2026. It contains **54 XML files**, **33,072 budget allocations**, **138,568 procurement contracts** and **323,292 generic source XML rows**. The translation catalogue contains **2,468 unique Armenian labels**; **909 currently have both English and Russian translations**. The remaining **1,559** are pending after HTTP 429 responses from the public translation endpoint; `make translate` resumes from the saved memory. The source section itself is Armenian; its English and Russian URLs do not expose localized datasets.

## Deliverables

- `data/arm_egov_budget.duckdb` — normalized allocations, contracts, year-specific trilingual classifications, source metadata, raw XML rows and quality checks;
- `data/raw/pages/` and `data/raw/xml/` — original HTML and XML bytes (not versioned);
- `data/catalog/` — collection/page/file manifests, checksums, attachment relationships and per-URL download state;
- `data/translations/` — persistent hy/en/ru labels and manual terminology overrides;
- `docs/en/`, `docs/hy/`, `docs/ru/` — localized guides, generated inventories and executed `examples.ipynb` notebooks.

The attachment catalogue contains **399,421 links / 386,410 unique URLs**. Cataloguing is not downloading: the external corpus can require hundreds of gigabytes, and old relative e-gov links often return HTML. A separate bounded, resumable downloader records actual files, hashes and access errors.

## Build

Python 3.10+ is required. `make install` uses `uv` with Python 3.12 when available.

```bash
make install
make all       # collect → build → translate → final build → docs → notebooks
make qc        # show stored quality checks
```

The translation step calls the public Google Translate endpoint only for missing strings and checkpoints every result. Existing translations and manual overrides are reused. For an offline rebuild from the collected snapshot:

```bash
make build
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

## Jupyter notebooks

- [English notebook](docs/en/examples.ipynb)
- [Հայերեն նոթբուք](docs/hy/examples.ipynb)
- [Русская тетрадь](docs/ru/examples.ipynb)

Each notebook contains SQL, result tables, charts, trilingual label search, procurement and attachment examples, source lineage and quality checks. Outputs are saved for direct reading on GitHub.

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
│   └── docs.py                      generated inventories, QC and data dictionary
├── sql/
│   ├── schema.sql                   tables and catalog comments
│   ├── views.sql                    trilingual and aggregate views
│   └── qc.sql                       quality checks
├── scripts/                         shared notebook generator and runner
├── data/
│   ├── catalog/                     versionable manifests and link catalogue
│   ├── translations/                labels.csv and overrides.csv
│   ├── raw/                         collected source snapshot (not versioned)
│   └── arm_egov_budget.duckdb       working database (not versioned)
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
