# Airflow Integration Validation

## Environment

- Validation date: 2026-11-28
- Apache Airflow: 2.11.0
- Platform: Docker Linux ARM64
- Executor: SequentialExecutor
- Metadata database: SQLite
- DAG: retailone_analytics_pipeline
- Task: ingest_transform_reconcile
- Trigger: manual
- Duration: 13 seconds

## Validation Results

- DAG execution: SUCCESS
- Bronze catch-up: PASS
- Bronze events: 254
- Valid events: 247
- Tombstones: 7
- Checkpoints: 11
- Ingestion errors: 0
- Silver build: PASS
- Silver replay: PASS
- Silver records: 184
- Gold table models: 14
- dbt data tests: 26
- dbt results: PASS=40 WARN=0 ERROR=0 SKIP=0
- Gold reconciliation: PASS
- Final local audit: PASS
- Process exit code: 0

## Business Reconciliation

- Gross revenue: BRL 3298.91
- Net revenue: BRL 2711.85
- Gross receipts: BRL 3298.91
- Refunds: BRL 587.06
- Net receipts: BRL 2711.85
- Inventory balance: 1759

## Known Limitations

- Local development configuration.
- Manual execution with source writes paused.
- Single integrated orchestration task.
- Production scheduling and parallel execution not validated.
- Failure recovery through Airflow retries not validated.
- Streamlit remains a functional prototype.
- Final dashboard development is deferred.
