# Advanced Pipeline — Airflow Validation

Validation date: 2026-11-28
Baseline commit: 7b004aa
Environment: Local Docker / Apple Silicon
Airflow: 2.11.0
dbt Core: 1.12.7
dbt PostgreSQL adapter: 1.11.0

## Execution

- DAG: retailone_analytics_pipeline
- Task: ingest_transform_reconcile
- Run: manual__2026-11-28T18:38:38.635872+00:00
- Subprocess duration: approximately 15 seconds
- Exit code: 0
- Final local audit: PASS

## Validation results

- Bronze catch-up: PASS
- Silver build: PASS
- Silver replay: PASS
- Dimension history: PASS
- dbt: 46 successful operations
- Gold materializations: 15
- dbt data tests: 31 passed
- Warnings: 0
- Errors: 0
- Gold reconciliation: PASS
- Observability collection: PASS

## Data volumes

- Bronze events: 731
- Valid events: 724
- Tombstones: 7
- Bronze errors: 0
- Checkpoints: 11
- Silver commercial records: 506
- Sales: 90
- Date dimension: 30 rows
- Historical dimension versions: 58
- Products: 20 historical versions
- Stores: 4 historical versions
- Customers: 34 historical versions

## Business reconciliation

- Gross revenue: BRL 16865.54
- Net revenue: BRL 13919.05
- Gross receipts: BRL 16865.54
- Refunds: BRL 2946.49
- Net receipts: BRL 13919.05
- Inventory balance: 5275 units

All six reconciliation metrics passed.

## Observability

- Monitored topics: 11
- Checkpoint-to-high-watermark distance: 0
- Checkpoints within retention: 11/11
- Observed ingestion delay p50: 10.47091 seconds
- Observed ingestion delay p95: 1066.696749 seconds
- Active replication slot: retailone_cdc_v2
- Retained WAL: 263832 bytes

## Known limitations

- Local demonstration environment, not production.
- Manual orchestration with SQLite and SequentialExecutor.
- Schema compatibility validated through unit tests;
  real source DDL evolution remains unverified.
- Recovery validated through controlled exception injection.
- Physical process termination and backup restoration
  remain unverified.
- Observability is collected per execution.
- Historical ingestion delay is not end-to-end latency.
- Consumer group committed offsets require separate evidence.
- Historical dimension coverage is limited to observed CDC.
- Gold publication is not atomic across all models.
- Final Streamlit dashboard remains pending.
