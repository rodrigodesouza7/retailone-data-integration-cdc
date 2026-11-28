# RetailOne — consolidated local validation

Evidence cutoff: 2026-11-28. Reviewed source archive: `145216ef1de95307b3cec771c8b3d6d0acecce88`. This report consolidates recorded results, not a new end-to-end execution. It supersedes outdated scope statements in historical reports, without changing their dated evidence.

## Evidence and acceptance

| Check | Recorded result | Evidence |
|---|---|---|
| Phase 8 regression | 51 pytest, 26 dbt tests passed | README historical evidence; phase 8 logs |
| Initial Docker Airflow | 13 s, exit 0, 14 Gold tables, 26 dbt tests | [Airflow validation](airflow-validation.md) |
| Advanced unit tests | 43 passed | Local execution log, 2026-11-28 |
| Advanced Airflow | Approximately 15 s, exit 0, 31 dbt tests, 15 materializations | [Advanced Airflow validation](advanced-airflow-validation.md) |
| Silver replay and SCD2 | PASS | Advanced Airflow validation |
| Controlled recovery | Injected exception after DB commit before Kafka commit; subsequent catch-up and reconciliation passed | Local demonstration logs; [advanced design](advanced-validation.md) |
| Dashboard | V2 and hotfix committed; syntax check passed locally | `8418ecf`; [dashboard](dashboard.md) |
| Repository ignore rules | 10 sample paths ignored, 4 tracked templates preserved, no tracked ignored paths | Local Git output, `145216e` |
| Historical sensitive filenames | No matches in targeted filename scan | Local Git output; not a content scan |
| Archive integrity | ZIP CRC check passed, commit comment matches baseline, 157 files | Uploaded git archive |

The advanced Airflow report names `7b004aa` as baseline; the advanced changes were subsequently committed in `890a95d`. The run is evidence of the local working configuration, not a claim that the older commit contains those changes. The advanced demo wrapper's final success marker was not recorded in the supplied evidence. Independent committed consumer offsets are not established by checkpoint-to-high-watermark distance alone.

## Advanced data snapshot

| Metric | Recorded value |
|---|---:|
| Bronze events | 731 |
| Valid events | 724 |
| Tombstones | 7 |
| Ingestion errors | 0 |
| Checkpoints | 11 |
| Silver commercial rows | 506 |
| Sales | 90 |
| Date dimension rows | 30 |
| Gold table materializations | 15 |
| SCD2 versions | 58 (20 products, 4 stores, 34 customers) |
| dbt successful operations | 46 (15 materializations + 31 tests) |

The date dimension size is not the count of distinct sale dates. These are historical synthetic data counts, not permanent acceptance thresholds.

| Reconciliation metric | Recorded value |
|---|---:|
| Gross revenue | BRL 16,865.54 |
| Net revenue | BRL 13,919.05 |
| Gross receipts | BRL 16,865.54 |
| Refunds | BRL 2,946.49 |
| Net receipts | BRL 13,919.05 |
| Inventory balance | 5,275 units |

All six aggregate reconciliations passed. Revenue excludes separately recorded tax; financial receipts and refunds are independent measures. Aggregate reconciliation does not establish row-level equivalence in Gold.

## Observation

Advanced Airflow report: 11 topics, checkpoint-to-high-watermark distance zero, 11/11 checkpoints within retention, ingestion delay p50 10.47091 s and p95 1066.696749 s, active replication slot and 263832 retained WAL bytes. These are run-specific observations, not current broker state or end-to-end latency. Local JSON/JSONL audit files are not a continuous monitoring service.

## Limitations and final release gate

- Local synthetic demonstration, single broker and partition per topic, bounded ingestion, manual Airflow with SQLite and SequentialExecutor. No production SLA or exactly-once guarantee.
- SCD2 represents observed CDC history for three dimensions; pre-observation facts can have NULL history keys. Optional additive fields are accepted but not projected; live DDL evolution is unverified.
- Recovery used controlled exception injection, not physical process termination. Database dump listings and hashes were checked; independent restoration and coordinated Kafka backup are unverified.
- Silver and Gold rebuilds require source quiescence; Gold publication is not atomic across models. Trailing offset gaps can fail closed.
- Fresh installation has not been independently validated. Filename audit does not certify absence of embedded secrets.
- Final interactive dashboard acceptance after hotfix, final local unit results and remote CI for the release commit remain to be recorded. Check all six pages, filters, CSV export, canonical UUIDs and absence of internal Streamlit object output. Do not infer UI acceptance from compilation.
- Before tagging, record actual local checks, review changed files for secrets, confirm remote Unit checks for the exact release commit and clean synchronized main. CI does not run database integration, dbt or interactive UI tests. See [runbook](release-runbook.md).
