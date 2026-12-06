# Data quality

Generated from DuckDB by `make docs`; do not edit manually.

The database contains **323,292 raw XML rows**, **33,072 allocations**, **138,568 contracts** and **399,421 attachment links** (386,410 unique URLs).

**Verified compressed storage:** DuckDB 152.3 → 54.0 MiB; source XML 68.4 → 7.7 MiB; Parquet 57.7 MiB. All Parquet objects passed exact two-way comparison, and restored XML/DuckDB bytes passed SHA-256 checks.

| check | status |
|---|---|
| Available XML files | PASS |
| Source/parsed row counts | PASS |
| XML control-byte recovery | WARN |
| Source year gaps | WARN |
| Translation coverage | PASS |
| Exact functional classification labels | WARN |
| Ministry labels | WARN |
| Expense-item labels | PASS |
| Allocation/contract CONTID links | INFO |
| Contract/attachment joins | PASS |
| Contract date anomalies | WARN |
| Attachment download state | INFO |
| Row totals | INFO |
| `source_empty_labels` | INFO |
| `monetary_raw_consistency` | PASS |

## Notes

- **1,211 allocation rows** have no exact group/subgroup/class/program label in the same year's `GOV_GROUP`; their codes and values remain available.
- **16 allocation rows** use ministry code `000000`, which is absent from `GOV_MIN`; no institution name is invented for them.
- Recovered XML files: 1. Only the temporary parsing copy removes forbidden control bytes; original bytes and diagnostics are preserved.
- Machine translations are not human-reviewed unless `translation.reviewed` is true. Beneficiary proper names are intentionally not translated.
- Attachment catalogue rows are not downloaded documents. Consult `v_contract_attachment.download_status` and `attachment_download` for actual retrieval state.

Run `make qc` for numeric details of every check.
