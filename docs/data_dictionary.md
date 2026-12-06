# Data dictionary

Generated from DuckDB catalog comments by `make docs`; do not edit manually.
Localized schema overviews are in [English](en/database.md), [Armenian](hy/database.md) and [Russian](ru/database.md).

## Metadata and provenance

### `meta_collection` (table, 1 rows)

Collection run, dynamically discovered years and explicit gaps in source availability.

| column | type | description |
|---|---|---|
| `collected_at` | TIMESTAMP WITH TIME ZONE |  |
| `source` | VARCHAR |  |
| `current_year` | INTEGER |  |
| `listed_archive_years_json` | JSON |  |
| `probed_years_json` | JSON |  |
| `published_years_json` | JSON |  |
| `unavailable_years_json` | JSON |  |
| `datasets_json` | JSON |  |
| `n_files_available` | INTEGER |  |

### `meta_field` (table, 342 rows)

Original DATAPACKET metadata for every available XML file.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `field_index` | INTEGER |  |
| `name` | VARCHAR |  |
| `field_type` | VARCHAR |  |
| `width` | VARCHAR |  |
| `subtype` | VARCHAR |  |

### `meta_file` (table, 66 rows)

One of six XML datasets per probed year, including unavailable files, checksums and XML recovery diagnostics.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `budget_year` | INTEGER |  |
| `dataset` | VARCHAR |  |
| `source_lang` | VARCHAR |  |
| `url` | VARCHAR |  |
| `http_status` | INTEGER |  |
| `fetched_at` | TIMESTAMP WITH TIME ZONE |  |
| `local_path` | VARCHAR |  |
| `size_bytes` | BIGINT |  |
| `sha256` | VARCHAR |  |
| `compression` | VARCHAR | zstd for repository-stored compressed XML; NULL for legacy uncompressed files or unavailable sources. |
| `compressed_size_bytes` | BIGINT |  |
| `compressed_sha256` | VARCHAR | SHA-256 of the .zst file; sha256 always verifies the original XML bytes. |
| `source_rows` | INTEGER |  |
| `parsed_rows` | INTEGER |  |
| `parse_status` | VARCHAR | ok \| recovered \| not_found. Recovered files remain available byte-for-byte in data/raw. |
| `parse_errors_json` | JSON |  |

### `meta_language` (table, 3 rows)

Database languages and availability of a localized interactive-budget section at the source.

| column | type | description |
|---|---|---|
| `lang` | VARCHAR |  |
| `name_en` | VARCHAR |  |
| `name_native` | VARCHAR |  |
| `source_section_available` | BOOLEAN |  |

### `meta_page` (table, 13 rows)

Canonical Armenian year pages plus English/Russian probes. Unlisted year probes and non-budget fallback pages are retained for audit.

| column | type | description |
|---|---|---|
| `page_id` | VARCHAR |  |
| `lang` | VARCHAR |  |
| `budget_year` | INTEGER |  |
| `url` | VARCHAR |  |
| `final_url` | VARCHAR |  |
| `http_status` | INTEGER |  |
| `title` | VARCHAR |  |
| `title_en` | VARCHAR |  |
| `title_ru` | VARCHAR |  |
| `data_base_url` | VARCHAR |  |
| `is_current` | BOOLEAN |  |
| `listed_on_main` | BOOLEAN |  |
| `recognized_section` | BOOLEAN |  |
| `fetched_at` | TIMESTAMP WITH TIME ZONE |  |
| `size_bytes` | BIGINT |  |
| `sha256` | VARCHAR |  |
| `local_path` | VARCHAR |  |

## Trilingual dimensions

### `dim_budget_group` (table, 9,840 rows)

Year-specific functional group/subgroup/class/program labels; zero-filled codes identify hierarchy levels.

| column | type | description |
|---|---|---|
| `budget_year` | INTEGER |  |
| `group_code` | VARCHAR |  |
| `subgroup_code` | VARCHAR |  |
| `class_code` | VARCHAR |  |
| `program_code` | VARCHAR |  |
| `name_hy` | VARCHAR | Original Armenian label. |
| `name_en` | VARCHAR |  |
| `name_ru` | VARCHAR |  |
| `text_id` | VARCHAR |  |
| `source_data_year` | INTEGER |  |
| `file_id` | VARCHAR |  |
| `row_num` | INTEGER |  |

### `dim_expense_item` (table, 1,611 rows)

Year-specific economic expense-item codebook.

| column | type | description |
|---|---|---|
| `budget_year` | INTEGER |  |
| `item_code` | VARCHAR |  |
| `name_hy` | VARCHAR |  |
| `name_en` | VARCHAR |  |
| `name_ru` | VARCHAR |  |
| `text_id` | VARCHAR |  |
| `source_data_year` | INTEGER |  |
| `file_id` | VARCHAR |  |
| `row_num` | INTEGER |  |

### `dim_ministry` (table, 1,633 rows)

Year-specific ministry and budget institution codebook.

| column | type | description |
|---|---|---|
| `budget_year` | INTEGER |  |
| `ministry_code` | VARCHAR |  |
| `name_hy` | VARCHAR |  |
| `name_en` | VARCHAR |  |
| `name_ru` | VARCHAR |  |
| `text_id` | VARCHAR |  |
| `source_data_year` | INTEGER |  |
| `file_id` | VARCHAR |  |
| `row_num` | INTEGER |  |

## Generic source rows

### `raw_xml_row` (table, 323,292 rows)

Generic lossless representation of parsed ROW attributes; original malformed XML bytes are retained in data/raw.

| column | type | description |
|---|---|---|
| `file_id` | VARCHAR |  |
| `row_num` | INTEGER |  |
| `attributes_json` | JSON |  |

## Budget allocations

### `budget_allocation` (table, 33,072 rows)

One source GOV_BUDGET row per budget classification, institution and expense item. Values are unscaled.

| column | type | description |
|---|---|---|
| `budget_year` | INTEGER |  |
| `row_num` | INTEGER |  |
| `group_code` | VARCHAR |  |
| `subgroup_code` | VARCHAR |  |
| `class_code` | VARCHAR |  |
| `program_code` | VARCHAR |  |
| `ministry_code` | VARCHAR |  |
| `item_code` | VARCHAR |  |
| `plan_value` | DOUBLE | Original plan value; add change_value for the adjusted plan used by the website. |
| `change_value` | DOUBLE |  |
| `amount_value` | DOUBLE | Executed/spent value published in AMOUNT. |
| `contract_group_id` | VARCHAR | Source CONTID and potential link to same-year procurement_contract rows; not a contract identifier or a guaranteed foreign key. |
| `snapshot_date` | DATE |  |
| `file_id` | VARCHAR |  |

## Contracts

### `procurement_contract` (table, 138,568 rows)

One source GOV_CONTR row per published contract; official beneficiary names are not machine-translated.

| column | type | description |
|---|---|---|
| `budget_year` | INTEGER |  |
| `row_num` | INTEGER |  |
| `contract_group_id` | VARCHAR |  |
| `contract_number` | VARCHAR | Source CONTRACT value; use together with contract_group_id and budget_year, not as a global key. |
| `reference_number` | VARCHAR |  |
| `contract_value` | DOUBLE |  |
| `paid_value` | DOUBLE |  |
| `advance_value` | DOUBLE |  |
| `paid_advance_value` | DOUBLE |  |
| `start_date` | DATE |  |
| `end_date` | DATE |  |
| `beneficiary_name_hy` | VARCHAR |  |
| `snapshot_date` | DATE |  |
| `file_id` | VARCHAR |  |

## Attachments

### `contract_attachment` (table, 399,421 rows)

Semicolon-separated FILENAME/FILENAMEBC references split into contract and protocol attachment rows.

| column | type | description |
|---|---|---|
| `attachment_id` | VARCHAR |  |
| `budget_year` | INTEGER |  |
| `source_row_num` | INTEGER |  |
| `contract_group_id` | VARCHAR |  |
| `contract_number` | VARCHAR |  |
| `attachment_kind` | VARCHAR |  |
| `attachment_seq` | INTEGER |  |
| `original_reference` | VARCHAR |  |
| `resolved_url` | VARCHAR | Absolute source URL or browser-style resolution against the year page. Resolution does not imply that the document exists. |
| `file_id` | VARCHAR |  |

## Attachment downloads

### `attachment_download` (table, 386,410 rows)

Download state per unique resolved attachment URL. not_requested never means downloaded or available.

| column | type | description |
|---|---|---|
| `resolved_url` | VARCHAR |  |
| `host` | VARCHAR |  |
| `status` | VARCHAR |  |
| `http_status` | INTEGER |  |
| `content_type` | VARCHAR |  |
| `size_bytes` | BIGINT |  |
| `sha256` | VARCHAR |  |
| `local_path` | VARCHAR |  |
| `fetched_at` | TIMESTAMP WITH TIME ZONE |  |
| `error` | VARCHAR |  |

## Translations

### `translation` (table, 2,468 rows)

Persistent Armenian-English-Russian translation memory for classifications and page titles, excluding proper names.

| column | type | description |
|---|---|---|
| `text_id` | VARCHAR |  |
| `hy` | VARCHAR |  |
| `en` | VARCHAR |  |
| `ru` | VARCHAR |  |
| `method` | VARCHAR |  |
| `reviewed` | BOOLEAN |  |

## Data quality

### `qc_summary` (table, 15 rows)

Structural, completeness, translation and attachment checks produced on every build.

| column | type | description |
|---|---|---|
| `check_name` | VARCHAR |  |
| `status` | VARCHAR |  |
| `details` | VARCHAR |  |

## Views

### `v_budget_allocation` (view, 33,072 rows)

Allocation rows enriched with year-specific trilingual labels; monetary values retain source units and adjusted_plan_value = plan_value + change_value.

| column | type | description |
|---|---|---|
| `budget_year` | INTEGER |  |
| `row_num` | INTEGER |  |
| `group_code` | VARCHAR |  |
| `subgroup_code` | VARCHAR |  |
| `class_code` | VARCHAR |  |
| `program_code` | VARCHAR |  |
| `group_name_hy` | VARCHAR |  |
| `group_name_en` | VARCHAR |  |
| `group_name_ru` | VARCHAR |  |
| `ministry_code` | VARCHAR |  |
| `ministry_name_hy` | VARCHAR |  |
| `ministry_name_en` | VARCHAR |  |
| `ministry_name_ru` | VARCHAR |  |
| `item_code` | VARCHAR |  |
| `item_name_hy` | VARCHAR |  |
| `item_name_en` | VARCHAR |  |
| `item_name_ru` | VARCHAR |  |
| `plan_value` | DOUBLE |  |
| `change_value` | DOUBLE |  |
| `adjusted_plan_value` | DOUBLE |  |
| `amount_value` | DOUBLE |  |
| `execution_pct` | DOUBLE |  |
| `contract_group_id` | VARCHAR |  |
| `snapshot_date` | DATE |  |
| `file_id` | VARCHAR |  |

### `v_budget_by_group` (view, 99 rows)

Annual budget totals by top-level functional group.

| column | type | description |
|---|---|---|
| `budget_year` | INTEGER |  |
| `group_code` | VARCHAR |  |
| `group_name_hy` | VARCHAR |  |
| `group_name_en` | VARCHAR |  |
| `group_name_ru` | VARCHAR |  |
| `allocation_rows` | BIGINT |  |
| `plan_value` | DOUBLE |  |
| `change_value` | DOUBLE |  |
| `adjusted_plan_value` | DOUBLE |  |
| `amount_value` | DOUBLE |  |
| `execution_pct` | DOUBLE |  |

### `v_budget_by_ministry` (view, 878 rows)

Annual budget totals by institution, summed from detailed allocation rows.

| column | type | description |
|---|---|---|
| `budget_year` | INTEGER |  |
| `ministry_code` | VARCHAR |  |
| `ministry_name_hy` | VARCHAR |  |
| `ministry_name_en` | VARCHAR |  |
| `ministry_name_ru` | VARCHAR |  |
| `allocation_rows` | BIGINT |  |
| `plan_value` | DOUBLE |  |
| `change_value` | DOUBLE |  |
| `adjusted_plan_value` | DOUBLE |  |
| `amount_value` | DOUBLE |  |
| `execution_pct` | DOUBLE |  |

### `v_contract_attachment` (view, 399,421 rows)

Attachment lineage joined to unique-URL download status; not_requested is distinct from failed or downloaded.

| column | type | description |
|---|---|---|
| `attachment_id` | VARCHAR |  |
| `budget_year` | INTEGER |  |
| `source_row_num` | INTEGER |  |
| `contract_group_id` | VARCHAR |  |
| `contract_number` | VARCHAR |  |
| `attachment_kind` | VARCHAR |  |
| `attachment_seq` | INTEGER |  |
| `original_reference` | VARCHAR |  |
| `resolved_url` | VARCHAR |  |
| `file_id` | VARCHAR |  |
| `host` | VARCHAR |  |
| `download_status` | VARCHAR |  |
| `http_status` | INTEGER |  |
| `content_type` | VARCHAR |  |
| `size_bytes` | BIGINT |  |
| `sha256` | VARCHAR |  |
| `local_path` | VARCHAR |  |
| `fetched_at` | TIMESTAMP WITH TIME ZONE |  |
| `error` | VARCHAR |  |

### `v_procurement_contract` (view, 138,568 rows)

Published contracts with computed unpaid_value and linked attachment counts.

| column | type | description |
|---|---|---|
| `budget_year` | INTEGER |  |
| `row_num` | INTEGER |  |
| `contract_group_id` | VARCHAR |  |
| `contract_number` | VARCHAR |  |
| `reference_number` | VARCHAR |  |
| `contract_value` | DOUBLE |  |
| `paid_value` | DOUBLE |  |
| `advance_value` | DOUBLE |  |
| `paid_advance_value` | DOUBLE |  |
| `start_date` | DATE |  |
| `end_date` | DATE |  |
| `beneficiary_name_hy` | VARCHAR |  |
| `snapshot_date` | DATE |  |
| `file_id` | VARCHAR |  |
| `unpaid_value` | DOUBLE |  |
| `attachment_count` | BIGINT |  |

