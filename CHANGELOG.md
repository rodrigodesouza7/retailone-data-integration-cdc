# Changelog

All entries describe local portfolio milestones, not production deployments.

## v2.0.0 — proposed release (2026-11-28 baseline)

Compared with v1.0.0 (`66d1296`):

- `7b004aa`: Dockerized Airflow 2.11.0, manual integrated analytics DAG, separate Python environments and initial Streamlit application.
- `890a95d`: CDC-observed SCD2 for products, stores and customers; temporal fact links; additive optional schema compatibility; controlled checkpoint failure injection; multi-day synthetic sales; per-run observation and audit history.
- `8418ecf`: six-page Streamlit dashboard, dark theme, canonical UUID text, filters, CSV exports, business formatting and monitoring presentation; fix for unintended Streamlit internal object display.
- `145216e`: additional ignore rules for local secrets, environments, databases and backups.
- Final documentation: consolidated validation and operational runbook; historical phase reports retained.

The release is proposed until the final acceptance checks and tag are completed. See [validation](docs/final-validation.md) and [runbook](docs/release-runbook.md).

## v1.0.0 — Local Portfolio Release

Published tag targeting `66d1296467090d8ba092e4811ca94a95fce23c63`.

- Separate PostgreSQL OLTP and analytics databases, role-based access and migrations.
- WAL CDC with Debezium and Kafka KRaft; raw Bronze events and durable checkpoints.
- Typed Silver current state, replay and OLTP reconciliation; dbt Gold with 14 tables and aggregate business reconciliation.
- Synthetic retail transactions, local integration tests and unit CI.
- Recovery tooling, deployment identity configuration and database backup tooling.

Historical evidence: 51 pytest and 26 dbt tests passed during phase 8; subsequent restart audit recorded 244 Bronze events and 184 Silver rows. See [phase 8](docs/phase8-final.md) and [recovery report](docs/disaster-recovery.md). These results do not certify v2.0.0.
