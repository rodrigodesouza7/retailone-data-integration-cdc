# RetailOne — Retail Data Integration & CDC Platform

A local data engineering portfolio project demonstrating PostgreSQL WAL-based CDC, Kafka, transactional ingestion and dimensional analytics using synthetic retail data.

```mermaid
flowchart LR
  A[PostgreSQL OLTP] -->|WAL| B[Debezium]
  B --> C[Kafka]
  C --> D[Bronze raw events and checkpoints]
  D --> E[Silver typed current state]
  E --> F[dbt Gold dimensions facts marts]
  A -. reconciliation .-> E
  A -. aggregate reconciliation .-> F
```

## Stack and scope

Python, PostgreSQL (separate OLTP and analytics clusters), Kafka KRaft, Debezium, dbt Core, Docker Compose and pytest. Bronze preserves raw messages; Silver rebuilds typed current state; Gold contains 4 dimensions, 6 facts and 4 marts. Revenue excludes separately recorded tax; receipts and refunds are independent financial measures.

## Local operation

Use Python 3.14, Docker Compose and the pinned requirements. Create a local `.env` from `.env.example` with unique credentials. Never commit it. See [architecture](docs/architecture.md), [database setup](docs/database-connectivity.md), [security](docs/postgresql-security.md), [migration strategy](docs/migration-strategy.md) and [CDC contract](docs/cdc-contract.md) before provisioning. The active recovered environment uses generation v2; cluster identifiers and stream identity are environment-specific. Deployment identity is configured in an ignored `.env.identity` file. See [installation and release runbook](docs/release-runbook.md). Fresh installation has not been independently validated.

For the existing provisioned environment, pause commercial writes and run:

```sh
python -m pip install -r requirements.txt
python scripts/validate_final.py
```

This runs the local regression, CDC catch-up, Silver build, dbt build and read-only audit. The CDC integration test creates and removes a synthetic customer and restarts Connect. It is not a read-only operation. No volume reset is required. The dbt profile uses environment references, not embedded passwords.

## Evidence

The phase 7 baseline passed 50 pytest and 26 dbt tests, twice built 14 Gold tables and reconciled 184 commercial rows. See [Gold acceptance](docs/phase7-validation.md) and [recovery report](docs/disaster-recovery.md). On 2026-11-27, phase 8 passed 51 pytest and 26 dbt tests locally. On 2026-11-28, restart audit confirmed 244 Bronze events, 11 checkpoints, zero ingestion errors, 184 Silver rows, 14 readable Gold tables and six reconciled metrics. GitHub Actions Unit checks #1 succeeded for commit `35aa511` in 34 seconds. These are historical results, not validation of subsequent changes. GitHub Actions runs unit checks only; local integration is explicit.

## Limitations

Single broker/partition per topic, bounded ingestion, full Silver and Gold rebuilds, Type 1 dimensions, no atomic publication across Gold models, no production SLA or exactly-once claim. Aggregate Gold reconciliation does not prove row-level equivalence. See [final scope](docs/phase8-final.md).
