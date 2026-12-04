# Sources

The canonical source is the Armenian [Interactive budget](https://www.e-gov.am/interactive-budget/) section of Armenia's e-government portal. The collector reads the year list from that page on every run rather than relying only on a hard-coded year list.

## Published years and gaps

The current snapshot contains nine published budgets: **2016, 2017, 2019, 2020, 2021, 2022, 2023, 2024 and 2026**. The current page is 2026, while its allocation rows have snapshot date 2025-09-12.

Unlisted year pages for 2018 and 2025 exist and point to archive URLs, but all six dataset requests return HTTP 404. These probes and all twelve missing-file records are retained in `data/catalog/pages.json` and `data/catalog/files.json`. No values are inferred for the missing years.

The Armenian pages provide the data. At collection time, `/en/interactive-budget/` returned a generic English portal page without the interactive-budget component, and `/ru/interactive-budget/` returned HTTP 404. The probes are saved under `data/raw/pages/`; they are not treated as translated datasets.

## XML datasets

Each available year has six files. Archive URLs use `/budget_archive/<year>/data/<dataset>.XML`; the current year uses `/interactive/data/<dataset>.XML`.

| dataset | contents | typed destination |
|---|---|---|
| `GOV_BUDGET.XML` | classification path, ministry, expense item, plan/change/execution and `CONTID` | `budget_allocation` |
| `GOV_CONTR.XML` | contract identifiers, counterparty, dates and monetary values | `procurement_contract` |
| `GOV_GROUP.XML` | group/subgroup/class/program Armenian labels | `dim_budget_group` |
| `GOV_CONTR_F.XML` | semicolon-separated contract and protocol file references | `contract_attachment` |
| `GOV_ITEM.XML` | expense-item codebook | `dim_expense_item` |
| `GOV_MIN.XML` | ministry/institution codebook | `dim_ministry` |

The XML follows a `DATAPACKET` structure: `METADATA/FIELDS/FIELD` defines attributes and `ROWDATA/ROW` carries records. Original field definitions are loaded into `meta_field`; every parsed row is also available as JSON in `raw_xml_row`.

## Procurement documents

The snapshot contains **399,421 attachment links and 386,410 unique resolved URLs**:

- **131,136** absolute `armeps.am` document URLs;
- **255,274** relative references resolved against the corresponding e-gov year page, matching browser behavior.

The old relative links commonly return an HTML budget page instead of a document. URL resolution is therefore not evidence of availability. `attachment_download.status` distinguishes `not_requested`, `downloaded`, `http_error`, `network_error`, `invalid_response` and other outcomes. Only a `downloaded` row with a local path, size and SHA-256 identifies a collected file.

Mass retrieval is deliberately a separate command because the full external corpus can require hundreds of gigabytes. See [maintenance](maintenance.md) for bounded, resumable batches. The core XML pipeline does not pretend that catalogued links are downloaded documents.

## Local snapshot and provenance

```text
data/raw/pages/                 source HTML and language probes
data/raw/xml/<year>/            original XML bytes
data/raw/attachments/           explicitly downloaded documents
data/catalog/collection.json    discovered/published/unavailable years
data/catalog/pages.json         page URLs, response metadata and SHA-256
data/catalog/files.json         every expected XML URL, status and parse result
data/catalog/attachments.csv    contract-attachment relationships
data/catalog/attachment_downloads.csv  persistent per-URL retrieval state
```

`data/raw/` and the working DuckDB file are excluded from git; the manifests and translation memory are suitable for version control. A rebuild verifies every available XML file against its manifest SHA-256 before parsing it.
