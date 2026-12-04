INSERT INTO qc_summary
SELECT 'available_xml_files', CASE WHEN count(*) > 0 AND count(*) = (SELECT n_files_available FROM meta_collection) THEN 'PASS' ELSE 'WARN' END,
       count(*)::VARCHAR || ' available files; ' || sum(size_bytes)::VARCHAR || ' bytes'
FROM meta_file WHERE http_status = 200;

INSERT INTO qc_summary
SELECT 'xml_row_counts', CASE WHEN count(*) = 0 THEN 'PASS' ELSE 'ERROR' END,
       count(*)::VARCHAR || ' files with source/parsed row-count differences'
FROM meta_file WHERE http_status = 200 AND source_rows <> parsed_rows;

INSERT INTO qc_summary
SELECT 'xml_recovery', CASE WHEN count(*) = 0 THEN 'PASS' ELSE 'WARN' END,
       count(*)::VARCHAR || ' files required XML recovery; original bytes and parser errors are retained'
FROM meta_file WHERE parse_status = 'recovered';

INSERT INTO qc_summary
SELECT 'source_year_gaps', CASE WHEN count(*) = 0 THEN 'PASS' ELSE 'WARN' END,
       coalesce('Unavailable probed years: ' || string_agg(value, ', ' ORDER BY value), 'No unavailable years in the probed range')
FROM meta_collection, UNNEST(from_json(unavailable_years_json, '["INTEGER"]')) t(value);

INSERT INTO qc_summary
SELECT 'translation_coverage',
       CASE WHEN missing = 0 THEN 'PASS' ELSE 'WARN' END,
       missing::VARCHAR || ' missing translations across ' || total::VARCHAR || ' dimension/page labels'
FROM (
    SELECT count(*) AS total,
           count(*) FILTER (WHERE name_en IS NULL OR name_ru IS NULL) AS missing
    FROM (
        SELECT name_en, name_ru FROM dim_budget_group
        UNION ALL SELECT name_en, name_ru FROM dim_ministry
        UNION ALL SELECT name_en, name_ru FROM dim_expense_item
        UNION ALL SELECT title_en, title_ru FROM meta_page WHERE lang = 'hy'
    )
);

INSERT INTO qc_summary
SELECT 'source_empty_labels', 'INFO',
       count(*)::VARCHAR || ' year-specific dimension rows have an empty source NAME; labels remain empty and text_id is NULL'
FROM (
    SELECT name_hy FROM dim_budget_group
    UNION ALL SELECT name_hy FROM dim_ministry
    UNION ALL SELECT name_hy FROM dim_expense_item
) WHERE name_hy = '';

INSERT INTO qc_summary
SELECT 'allocation_group_labels', CASE WHEN count(*) = 0 THEN 'PASS' ELSE 'WARN' END,
       count(*)::VARCHAR || ' allocation rows without an exact group/subgroup/class/program label'
FROM budget_allocation a
LEFT JOIN dim_budget_group g USING (budget_year, group_code, subgroup_code, class_code, program_code)
WHERE g.name_hy IS NULL;

INSERT INTO qc_summary
SELECT 'allocation_ministry_labels', CASE WHEN count(*) = 0 THEN 'PASS' ELSE 'WARN' END,
       count(*)::VARCHAR || ' allocation rows without a ministry label'
FROM budget_allocation a
LEFT JOIN dim_ministry m USING (budget_year, ministry_code)
WHERE m.name_hy IS NULL;

INSERT INTO qc_summary
SELECT 'allocation_item_labels', CASE WHEN count(*) = 0 THEN 'PASS' ELSE 'WARN' END,
       count(*)::VARCHAR || ' allocation rows without an expense-item label'
FROM budget_allocation a
LEFT JOIN dim_expense_item i USING (budget_year, item_code)
WHERE i.name_hy IS NULL;

INSERT INTO qc_summary
SELECT 'contract_attachment_join', CASE WHEN count(*) = 0 THEN 'PASS' ELSE 'WARN' END,
       count(*)::VARCHAR || ' attachment rows without a matching contract in the same year'
FROM contract_attachment a
LEFT JOIN procurement_contract c
    ON c.budget_year = a.budget_year AND c.contract_group_id = a.contract_group_id AND c.contract_number = a.contract_number
WHERE c.file_id IS NULL;

INSERT INTO qc_summary
SELECT 'attachment_downloads', 'INFO',
       count(*) FILTER (WHERE status = 'not_requested')::VARCHAR || ' not requested; ' ||
       count(*) FILTER (WHERE status = 'downloaded')::VARCHAR || ' downloaded; ' ||
       count(*) FILTER (WHERE status NOT IN ('not_requested', 'downloaded'))::VARCHAR || ' failed; ' ||
       count(*)::VARCHAR || ' unique URLs'
FROM attachment_download;

INSERT INTO qc_summary
WITH comparisons AS (
    SELECT a.file_id, a.row_num,
           a.plan_value IS DISTINCT FROM CAST(json_extract_string(r.attributes_json, '$.PLAN') AS DOUBLE) OR
           a.change_value IS DISTINCT FROM CAST(json_extract_string(r.attributes_json, '$.CHANGE') AS DOUBLE) OR
           a.amount_value IS DISTINCT FROM CAST(json_extract_string(r.attributes_json, '$.AMOUNT') AS DOUBLE) AS mismatch
    FROM budget_allocation a JOIN raw_xml_row r USING (file_id, row_num)
    UNION ALL
    SELECT c.file_id, c.row_num,
           c.contract_value IS DISTINCT FROM CAST(json_extract_string(r.attributes_json, '$.CONTAMOUNT') AS DOUBLE) OR
           c.paid_value IS DISTINCT FROM CAST(json_extract_string(r.attributes_json, '$.PAYAMOUNT') AS DOUBLE) OR
           c.advance_value IS DISTINCT FROM CAST(json_extract_string(r.attributes_json, '$.PREAMOUNT') AS DOUBLE) OR
           c.paid_advance_value IS DISTINCT FROM CAST(json_extract_string(r.attributes_json, '$.PAYPREAMOUNT') AS DOUBLE) AS mismatch
    FROM procurement_contract c JOIN raw_xml_row r USING (file_id, row_num)
)
SELECT 'monetary_raw_consistency', CASE WHEN coalesce(sum(mismatch::INTEGER), 0) = 0 THEN 'PASS' ELSE 'ERROR' END,
       coalesce(sum(mismatch::INTEGER), 0)::VARCHAR || ' rows differ from raw XML attributes cast to DOUBLE; exact strings remain in raw_xml_row'
FROM comparisons;

INSERT INTO qc_summary
SELECT 'row_totals', 'INFO',
       (SELECT count(*) FROM raw_xml_row)::VARCHAR || ' raw XML rows; ' ||
       (SELECT count(*) FROM budget_allocation)::VARCHAR || ' allocations; ' ||
       (SELECT count(*) FROM procurement_contract)::VARCHAR || ' contracts; ' ||
       (SELECT count(*) FROM contract_attachment)::VARCHAR || ' attachment links';
