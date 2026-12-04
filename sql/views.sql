CREATE OR REPLACE VIEW v_budget_allocation AS
SELECT
    a.budget_year,
    a.row_num,
    a.group_code,
    a.subgroup_code,
    a.class_code,
    a.program_code,
    g.name_hy AS group_name_hy,
    g.name_en AS group_name_en,
    g.name_ru AS group_name_ru,
    a.ministry_code,
    m.name_hy AS ministry_name_hy,
    m.name_en AS ministry_name_en,
    m.name_ru AS ministry_name_ru,
    a.item_code,
    i.name_hy AS item_name_hy,
    i.name_en AS item_name_en,
    i.name_ru AS item_name_ru,
    a.plan_value,
    a.change_value,
    a.plan_value + a.change_value AS adjusted_plan_value,
    a.amount_value,
    round(100 * a.amount_value / nullif(a.plan_value + a.change_value, 0), 2) AS execution_pct,
    a.contract_group_id,
    a.snapshot_date,
    a.file_id
FROM budget_allocation a
LEFT JOIN dim_budget_group g USING (budget_year, group_code, subgroup_code, class_code, program_code)
LEFT JOIN dim_ministry m USING (budget_year, ministry_code)
LEFT JOIN dim_expense_item i USING (budget_year, item_code);
COMMENT ON VIEW v_budget_allocation IS 'Allocation rows enriched with year-specific trilingual labels; monetary values retain source units and adjusted_plan_value = plan_value + change_value.';

CREATE OR REPLACE VIEW v_budget_by_ministry AS
SELECT
    budget_year,
    ministry_code,
    ministry_name_hy,
    ministry_name_en,
    ministry_name_ru,
    count(*) AS allocation_rows,
    sum(plan_value) AS plan_value,
    sum(change_value) AS change_value,
    sum(adjusted_plan_value) AS adjusted_plan_value,
    sum(amount_value) AS amount_value,
    round(100 * sum(amount_value) / nullif(sum(adjusted_plan_value), 0), 2) AS execution_pct
FROM v_budget_allocation
GROUP BY ALL;
COMMENT ON VIEW v_budget_by_ministry IS 'Annual budget totals by institution, summed from detailed allocation rows.';

CREATE OR REPLACE VIEW v_budget_by_group AS
SELECT
    a.budget_year,
    a.group_code,
    g.name_hy AS group_name_hy,
    g.name_en AS group_name_en,
    g.name_ru AS group_name_ru,
    count(*) AS allocation_rows,
    sum(a.plan_value) AS plan_value,
    sum(a.change_value) AS change_value,
    sum(a.adjusted_plan_value) AS adjusted_plan_value,
    sum(a.amount_value) AS amount_value,
    round(100 * sum(a.amount_value) / nullif(sum(a.adjusted_plan_value), 0), 2) AS execution_pct
FROM v_budget_allocation a
LEFT JOIN dim_budget_group g
    ON g.budget_year = a.budget_year AND g.group_code = a.group_code
    AND g.subgroup_code = '0' AND g.class_code = '0' AND g.program_code = '0'
GROUP BY ALL;
COMMENT ON VIEW v_budget_by_group IS 'Annual budget totals by top-level functional group.';

CREATE OR REPLACE VIEW v_procurement_contract AS
SELECT
    c.*,
    c.contract_value - c.paid_value AS unpaid_value,
    count(a.attachment_id) AS attachment_count
FROM procurement_contract c
LEFT JOIN contract_attachment a
    ON a.budget_year = c.budget_year
    AND a.contract_group_id = c.contract_group_id
    AND a.contract_number = c.contract_number
GROUP BY ALL;
COMMENT ON VIEW v_procurement_contract IS 'Published contracts with computed unpaid_value and linked attachment counts.';

CREATE OR REPLACE VIEW v_contract_attachment AS
SELECT a.*, d.host, d.status AS download_status, d.http_status, d.content_type,
       d.size_bytes, d.sha256, d.local_path, d.fetched_at, d.error
FROM contract_attachment a
LEFT JOIN attachment_download d USING (resolved_url);
COMMENT ON VIEW v_contract_attachment IS 'Attachment lineage joined to unique-URL download status; not_requested is distinct from failed or downloaded.';
