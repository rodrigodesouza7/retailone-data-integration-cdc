# Deployment and release runbook

## Existing recovered installation

Keep the existing volumes and `.env`. Create `.env.identity` from the template with the verified OLTP and analytics system identifiers and Kafka cluster ID. The pipeline checks the configured identities against live services before processing. The existing UUID derivation is unchanged. Administrative connections are used for identity checks only; ingestion and transformation retain their existing roles. This is a local trust model, not production credential isolation. Never change identities to bypass a mismatch.

## Fresh installation (candidate procedure, not independently tested)

Use a separate Docker host or VM with the documented ports free. Clone the repository, create a Python 3.14 virtual environment and install `requirements.txt`. Copy `.env.example` to `.env`; replace each of the eight password placeholders with a different 64-character lowercase hexadecimal secret. Set `RETAIL_KAFKA_CLUSTER_ID` in `.env` to a new Kafka KRaft UUID. Do not reuse existing volumes. Start the two PostgreSQL services using `docker compose up -d --wait`. Run `python scripts/provision_postgres.py --target oltp` and the equivalent analytics preflight, then repeat each with `--apply` only on a confirmed new environment. Run `python scripts/migrate.py --target oltp` and analytics to obtain their system identifiers; apply each with `--apply --expected-cluster` and the respective verified identifier. Generate the synthetic dataset with `python scripts/generate_retail.py --sales 30 --seed 42`. Start Kafka and Connect with both compose files and register the connector using `python scripts/register_cdc_connector.py`. Wait for the initial snapshot and transaction topic; inspect connector status. Create `.env.identity` with the two verified system identifiers and the configured Kafka ID. Run `python scripts/ingest_bronze.py --bootstrap`, `python scripts/build_silver.py`, `python scripts/build_gold.py`, and `python scripts/validate_final.py` after the snapshot completes. The transaction topic must exist; if absent, a controlled source transaction is required before bootstrap. Never reset existing offsets to force bootstrap. Historical audit scripts contain original environment assumptions and are not fresh-install gates.

## Demonstration

Pause commercial writes. Run `python scripts/audit_final.py` for read-only aggregate evidence. `python scripts/validate_final.py` exercises the synthetic CDC fixture and restarts Connect; it changes test events and is not read-only. Record actual results, commit and CI status. The current dataset covers one day.

## Backup and release

Run `python scripts/backup_databases.py` with writes and pipeline processing paused. It writes custom-format PostgreSQL dumps to a new private directory under Documents, checks archive listings and records SHA-256 digests. This is not a coordinated Kafka backup or a restore test. Preserve the previous CDC archive and recovery materials separately. Release only after local regression, remote unit CI and documentation review. Independent installation and restore validation remain open until actually executed. No production SLA, exactly-once, SCD2 or continuous ingestion claim.
