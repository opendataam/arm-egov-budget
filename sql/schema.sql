CREATE TABLE meta_language (
    lang VARCHAR PRIMARY KEY,
    name_en VARCHAR NOT NULL,
    name_native VARCHAR NOT NULL,
    source_section_available BOOLEAN NOT NULL
);
COMMENT ON TABLE meta_language IS 'Database languages and availability of a localized interactive-budget section at the source.';

CREATE TABLE meta_collection (
    collected_at TIMESTAMPTZ NOT NULL,
    source VARCHAR NOT NULL,
    current_year INTEGER NOT NULL,
    listed_archive_years_json JSON NOT NULL,
    probed_years_json JSON NOT NULL,
    published_years_json JSON NOT NULL,
    unavailable_years_json JSON NOT NULL,
    datasets_json JSON NOT NULL,
    n_files_available INTEGER NOT NULL
);
COMMENT ON TABLE meta_collection IS 'Collection run, dynamically discovered years and explicit gaps in source availability.';

CREATE TABLE meta_page (
    page_id VARCHAR PRIMARY KEY,
    lang VARCHAR NOT NULL,
    budget_year INTEGER,
    url VARCHAR NOT NULL,
    final_url VARCHAR NOT NULL,
    http_status INTEGER NOT NULL,
    title VARCHAR,
    title_en VARCHAR,
    title_ru VARCHAR,
    data_base_url VARCHAR,
    is_current BOOLEAN NOT NULL,
    listed_on_main BOOLEAN NOT NULL,
    recognized_section BOOLEAN NOT NULL,
    fetched_at TIMESTAMPTZ NOT NULL,
    size_bytes BIGINT NOT NULL,
    sha256 VARCHAR NOT NULL,
    local_path VARCHAR NOT NULL
);
COMMENT ON TABLE meta_page IS 'Canonical Armenian year pages plus English/Russian probes. Unlisted year probes and non-budget fallback pages are retained for audit.';

CREATE TABLE meta_file (
    file_id VARCHAR PRIMARY KEY,
    budget_year INTEGER NOT NULL,
    dataset VARCHAR NOT NULL,
    source_lang VARCHAR NOT NULL,
    url VARCHAR NOT NULL,
    http_status INTEGER NOT NULL,
    fetched_at TIMESTAMPTZ NOT NULL,
    local_path VARCHAR NOT NULL,
    size_bytes BIGINT,
    sha256 VARCHAR,
    compression VARCHAR,
    compressed_size_bytes BIGINT,
    compressed_sha256 VARCHAR,
    source_rows INTEGER,
    parsed_rows INTEGER,
    parse_status VARCHAR NOT NULL,
    parse_errors_json JSON NOT NULL
);
COMMENT ON TABLE meta_file IS 'One of six XML datasets per probed year, including unavailable files, checksums and XML recovery diagnostics.';
COMMENT ON COLUMN meta_file.compression IS 'zstd for repository-stored compressed XML; NULL for legacy uncompressed files or unavailable sources.';
COMMENT ON COLUMN meta_file.compressed_sha256 IS 'SHA-256 of the .zst file; sha256 always verifies the original XML bytes.';
COMMENT ON COLUMN meta_file.parse_status IS 'ok | recovered | not_found. Recovered files remain available byte-for-byte in data/raw.';

CREATE TABLE meta_field (
    file_id VARCHAR NOT NULL,
    field_index INTEGER NOT NULL,
    name VARCHAR,
    field_type VARCHAR,
    width VARCHAR,
    subtype VARCHAR,
    PRIMARY KEY (file_id, field_index)
);
COMMENT ON TABLE meta_field IS 'Original DATAPACKET metadata for every available XML file.';

CREATE TABLE raw_xml_row (
    file_id VARCHAR NOT NULL,
    row_num INTEGER NOT NULL,
    attributes_json JSON NOT NULL,
    PRIMARY KEY (file_id, row_num)
);
COMMENT ON TABLE raw_xml_row IS 'Generic lossless representation of parsed ROW attributes; original malformed XML bytes are retained in data/raw.';

CREATE TABLE dim_budget_group (
    budget_year INTEGER NOT NULL,
    group_code VARCHAR NOT NULL,
    subgroup_code VARCHAR NOT NULL,
    class_code VARCHAR NOT NULL,
    program_code VARCHAR NOT NULL,
    name_hy VARCHAR NOT NULL,
    name_en VARCHAR,
    name_ru VARCHAR,
    text_id VARCHAR,
    source_data_year INTEGER,
    file_id VARCHAR NOT NULL,
    row_num INTEGER NOT NULL,
    PRIMARY KEY (budget_year, group_code, subgroup_code, class_code, program_code)
);
COMMENT ON TABLE dim_budget_group IS 'Year-specific functional group/subgroup/class/program labels; zero-filled codes identify hierarchy levels.';
COMMENT ON COLUMN dim_budget_group.name_hy IS 'Original Armenian label.';

CREATE TABLE dim_ministry (
    budget_year INTEGER NOT NULL,
    ministry_code VARCHAR NOT NULL,
    name_hy VARCHAR NOT NULL,
    name_en VARCHAR,
    name_ru VARCHAR,
    text_id VARCHAR,
    source_data_year INTEGER,
    file_id VARCHAR NOT NULL,
    row_num INTEGER NOT NULL,
    PRIMARY KEY (budget_year, ministry_code)
);
COMMENT ON TABLE dim_ministry IS 'Year-specific ministry and budget institution codebook.';

CREATE TABLE dim_expense_item (
    budget_year INTEGER NOT NULL,
    item_code VARCHAR NOT NULL,
    name_hy VARCHAR NOT NULL,
    name_en VARCHAR,
    name_ru VARCHAR,
    text_id VARCHAR,
    source_data_year INTEGER,
    file_id VARCHAR NOT NULL,
    row_num INTEGER NOT NULL,
    PRIMARY KEY (budget_year, item_code)
);
COMMENT ON TABLE dim_expense_item IS 'Year-specific economic expense-item codebook.';

CREATE TABLE budget_allocation (
    budget_year INTEGER NOT NULL,
    row_num INTEGER NOT NULL,
    group_code VARCHAR NOT NULL,
    subgroup_code VARCHAR NOT NULL,
    class_code VARCHAR NOT NULL,
    program_code VARCHAR NOT NULL,
    ministry_code VARCHAR NOT NULL,
    item_code VARCHAR NOT NULL,
    plan_value DOUBLE,
    change_value DOUBLE,
    amount_value DOUBLE,
    contract_group_id VARCHAR,
    snapshot_date DATE,
    file_id VARCHAR NOT NULL,
    PRIMARY KEY (budget_year, row_num)
);
COMMENT ON TABLE budget_allocation IS 'One source GOV_BUDGET row per budget classification, institution and expense item. Values are unscaled.';
COMMENT ON COLUMN budget_allocation.plan_value IS 'Original plan value; add change_value for the adjusted plan used by the website.';
COMMENT ON COLUMN budget_allocation.amount_value IS 'Executed/spent value published in AMOUNT.';
COMMENT ON COLUMN budget_allocation.contract_group_id IS 'Source CONTID and potential link to same-year procurement_contract rows; not a contract identifier or a guaranteed foreign key.';

CREATE TABLE procurement_contract (
    budget_year INTEGER NOT NULL,
    row_num INTEGER NOT NULL,
    contract_group_id VARCHAR NOT NULL,
    contract_number VARCHAR NOT NULL,
    reference_number VARCHAR,
    contract_value DOUBLE,
    paid_value DOUBLE,
    advance_value DOUBLE,
    paid_advance_value DOUBLE,
    start_date DATE,
    end_date DATE,
    beneficiary_name_hy VARCHAR,
    snapshot_date DATE,
    file_id VARCHAR NOT NULL,
    PRIMARY KEY (budget_year, row_num)
);
COMMENT ON TABLE procurement_contract IS 'One source GOV_CONTR row per published contract; official beneficiary names are not machine-translated.';
COMMENT ON COLUMN procurement_contract.contract_number IS 'Source CONTRACT value; use together with contract_group_id and budget_year, not as a global key.';

CREATE TABLE contract_attachment (
    attachment_id VARCHAR PRIMARY KEY,
    budget_year INTEGER NOT NULL,
    source_row_num INTEGER NOT NULL,
    contract_group_id VARCHAR NOT NULL,
    contract_number VARCHAR NOT NULL,
    attachment_kind VARCHAR NOT NULL,
    attachment_seq INTEGER NOT NULL,
    original_reference VARCHAR NOT NULL,
    resolved_url VARCHAR NOT NULL,
    file_id VARCHAR NOT NULL
);
COMMENT ON TABLE contract_attachment IS 'Semicolon-separated FILENAME/FILENAMEBC references split into contract and protocol attachment rows.';
COMMENT ON COLUMN contract_attachment.resolved_url IS 'Absolute source URL or browser-style resolution against the year page. Resolution does not imply that the document exists.';

CREATE TABLE attachment_download (
    resolved_url VARCHAR PRIMARY KEY,
    host VARCHAR NOT NULL,
    status VARCHAR NOT NULL,
    http_status INTEGER,
    content_type VARCHAR,
    size_bytes BIGINT,
    sha256 VARCHAR,
    local_path VARCHAR,
    fetched_at TIMESTAMPTZ,
    error VARCHAR
);
COMMENT ON TABLE attachment_download IS 'Download state per unique resolved attachment URL. not_requested never means downloaded or available.';

CREATE TABLE translation (
    text_id VARCHAR PRIMARY KEY,
    hy VARCHAR NOT NULL,
    en VARCHAR,
    ru VARCHAR,
    method VARCHAR,
    reviewed BOOLEAN NOT NULL DEFAULT FALSE
);
COMMENT ON TABLE translation IS 'Persistent Armenian-English-Russian translation memory for classifications and page titles, excluding proper names.';

CREATE TABLE qc_summary (
    check_name VARCHAR PRIMARY KEY,
    status VARCHAR NOT NULL,
    details VARCHAR
);
COMMENT ON TABLE qc_summary IS 'Structural, completeness, translation and attachment checks produced on every build.';
