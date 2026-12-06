# Database

The canonical database is `data/arm_egov_budget.duckdb.zst`. A working `data/arm_egov_budget.duckdb` is only a generated, ignored copy restored when needed. The database is rebuilt atomically from compressed XML; original compressed sources are never modified. All tables and columns are listed in the [generated data dictionary](../data_dictionary.md).

## Compressed storage and Parquet

- 54 source XML files occupy **8,066,347 bytes** as `.XML.zst` instead of 71,701,419 bytes uncompressed.
- The DuckDB snapshot occupies **about 56.6 MB** as `.duckdb.zst` instead of 159,657,984 bytes uncompressed.
- All 20 tables/views are also available in `data/parquet/` with ZStandard compression, occupying **about 60.5 MB**.

Every Parquet object passed exact two-way `EXCEPT ALL` verification. XML and DuckDB snapshots were decompressed and checked against their original SHA-256 values. See `data/catalog/snapshot.json` and `data/parquet/manifest.json`.

Use `make decompress` to restore the working DuckDB, `make extract-xml` to restore original XML, or query Parquet without restoration:

```bash
duckdb -c "SELECT * FROM read_parquet('data/parquet/v_budget_by_group.parquet') WHERE budget_year = 2024 LIMIT 5"
```

## Grain and main objects

| object | one row represents |
|---|---|
| `budget_allocation` | one `GOV_BUDGET` row: a functional classification path, institution, expense item and contract group |
| `procurement_contract` | one `GOV_CONTR` contract row |
| `dim_budget_group` | one year-specific group/subgroup/class/program label |
| `dim_ministry` | one year-specific institution code and label |
| `dim_expense_item` | one year-specific expense-item code and label |
| `contract_attachment` | one contract or protocol reference split from a semicolon-separated source attribute |
| `attachment_download` | retrieval state for one unique resolved URL |
| `raw_xml_row` | one generic XML `ROW`, with all parsed attributes as JSON |
| `meta_file`, `meta_field`, `meta_page` | source URLs, checksums, original XML field definitions and page-level provenance |
| `translation` | persistent hy/en/ru translation memory, method and review flag |
| `qc_summary` | quality checks produced by every build |

Use `v_budget_allocation` for analysis with trilingual labels. `v_budget_by_ministry` and `v_budget_by_group` aggregate detailed rows without removing any published values. `v_procurement_contract` adds attachment counts, and `v_contract_attachment` exposes download state.

## Classification keys

The functional classification key has four components:

```text
group_code → subgroup_code → class_code → program_code
```

Unused lower levels are represented by `0` in `GOV_GROUP`. Labels are year-specific: do not join a code from one year to a label from another without checking it. Some detailed allocation paths have no exact label in the same-year dictionary; they remain in the database with null labels in the enriched view.

`ministry_code` and `item_code` are strings, not integers. Leading zeroes are significant. Ministry code `000000` occurs in allocations but has no source label.

Join contracts and attachments by **budget year + `contract_group_id` (`CONTID`) + `contract_number` (`CONTRACT`)**. `CONTID` alone identifies a contract group used by an allocation, not an individual contract. Contract numbers are not globally unique.

An allocation's `CONTID` is not a guaranteed foreign key: many published allocations have no matching contract rows. See the current `allocation_contract_links` count in `qc_summary`.

## Monetary values and dates

`PLAN`, `CHANGE`, `AMOUNT`, `CONTAMOUNT`, `PAYAMOUNT`, `PREAMOUNT` and `PAYPREAMOUNT` are loaded as double-precision numbers without scaling or intentional rounding, matching the website's JavaScript `Number` arithmetic. Source XML floating-point serialization can contain many fractional digits; exact attribute strings remain available in `raw_xml_row`. Aggregate floating-point results can differ in their last fractional digits with summation order. Values are interpreted as Armenian drams (AMD), but the XML files do not carry explicit unit metadata.

The website calculates the adjusted plan as:

```sql
adjusted_plan_value = plan_value + change_value
```

`amount_value` is the published executed/spent amount. `execution_pct` is a derived ratio, not a source field. Null source amounts remain null; they are not silently replaced with zero.

`budget_year` comes from the page/archive being collected. `snapshot_date` comes from each row's `DATA` attribute:

| budget year | allocation snapshot date |
|---|---|
| 2016 | 2016-12-29 |
| 2017 | 2017-12-27 |
| 2019 | 2019-12-24 |
| 2020 | 2020-08-17 |
| 2021 | 2021-12-20 |
| 2022 | 2022-12-31 |
| 2023 | 2023-12-31 |
| 2024 | 2024-12-31 |
| 2026 | 2025-09-12 |

Therefore 2020 and 2026 must not be described as complete-year execution. The `DATA` year in some classification files is 2025 even for 2023–2024; `source_data_year` preserves that metadata as published.

## Translation

Classification labels and Armenian page titles have `name_hy`/`name_en`/`name_ru` fields (or `title`/`title_en`/`title_ru` for pages). `text_id` links a label to `translation`. Machine translations are marked `google_en`, `google_ru` or both and are not represented as human-reviewed. Manual entries in `data/translations/overrides.csv` take precedence and are marked `manual_override`.

Official beneficiary names (`beneficiary_name_hy`) are proper names and are deliberately not machine-translated. The interactive section itself has only an Armenian source version; English and Russian labels in this database are generated by this project.

## Examples

Annual adjusted plan and execution, in billions of source monetary units:

```sql
SELECT budget_year,
       sum(adjusted_plan_value) / 1e9 AS adjusted_plan_bn,
       sum(amount_value) / 1e9 AS amount_bn,
       round(100 * sum(amount_value) / nullif(sum(adjusted_plan_value), 0), 2) AS execution_pct
FROM v_budget_allocation
GROUP BY budget_year
ORDER BY budget_year;
```

Top functional groups in 2024 using English labels:

```sql
SELECT group_code, group_name_en, adjusted_plan_value / 1e9 AS adjusted_plan_bn,
       amount_value / 1e9 AS amount_bn, execution_pct
FROM v_budget_by_group
WHERE budget_year = 2024
ORDER BY adjusted_plan_value DESC
LIMIT 10;
```

Trace an allocation back to its generic XML row and source file:

```sql
SELECT a.file_id, a.row_num, r.attributes_json, f.url, f.sha256
FROM budget_allocation a
JOIN raw_xml_row r USING (file_id, row_num)
JOIN meta_file f USING (file_id)
WHERE a.budget_year = 2024
LIMIT 1;
```

Search labels in all three languages:

```sql
SELECT DISTINCT name_hy, name_en, name_ru
FROM dim_budget_group
WHERE lower(name_hy) LIKE '%կրթություն%'
   OR lower(name_en) LIKE '%education%'
   OR lower(name_ru) LIKE '%образован%';
```
