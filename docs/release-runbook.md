# Deployment and release runbook

## Existing recovered installation

Keep the existing volumes and `.env`. Create `.env.identity` from the template with the verified OLTP and analytics system identifiers and Kafka cluster ID. The pipeline checks the configured identities against live services before processing. The existing UUID derivation is unchanged. Administrative connections are used for identity checks only; ingestion and transformation retain their existing roles. This is a local trust model, not production credential isolation. Never change identities to bypass a mismatch.

## Fresh installation (candidate procedure, not independently tested)

Use a separate Docker host or VM with the documented ports free. Clone the repository, create a Python 3.14 virtual environment and install `requirements.txt`. Copy `.env.example` to `.env`; replace each of the eight password placeholders with a different 64-character lowercase hexadecimal secret. Set `RETAIL_KAFKA_CLUSTER_ID` in `.env` to a new Kafka KRaft UUID. Do not reuse existing volumes. Start the two PostgreSQL services using `docker compose up -d --wait`. Run `python scripts/provision_postgres.py --target oltp` and the equivalent analytics preflight, then repeat each with `--apply` only on a confirmed new environment. Run `python scripts/migrate.py --target oltp` and analytics to obtain their system identifiers; apply each with `--apply --expected-cluster` and the respective verified identifier. Generate the synthetic dataset with `python scripts/generate_retail.py --sales 30 --seed 42`. Start Kafka and Connect with both compose files and register the connector using `python scripts/register_cdc_connector.py`. Wait for the initial snapshot and transaction topic; inspect connector status. Create `.env.identity` with the two verified system identifiers and the configured Kafka ID. Apply all current migrations, including analytics 003. After the snapshot completes, run `python scripts/ingest_bronze.py --bootstrap`, then `python scripts/run_analytics.py`. Run the integration regression only as a separate controlled validation. The transaction topic must exist; if absent, a controlled source transaction is required before bootstrap. Never reset existing offsets to force bootstrap. Historical audit scripts contain original environment assumptions and are not fresh-install gates.

## Existing environment: v2 operation

Do not recreate volumes, reset offsets, reapply historical migrations or regenerate demo data. The active connector is generation v2. Keep source writes paused and avoid concurrent manual and Airflow runs. With the existing host Python 3.14 environment activated:

```sh
python scripts/run_analytics.py
```

The integrated runner serializes executions and runs Bronze, Silver, Gold (including Silver replay and history build), final audit and observation. It writes `.retailone-runtime/audit.json` and `runs.jsonl`. Check PASS and the observation timestamp. These are local artifacts, not versioned evidence. The advanced synthetic demonstration already appended 60 sales in the validated environment; do not repeat it just to publish a release. The historical dataset includes a multi-day demonstration and 30 date dimension rows.

## Airflow and dashboard

Use the existing Docker network and running RetailOne services. Start Airflow in a separate terminal:

```sh
bash scripts/start_airflow_docker.sh
```

Open http://localhost:8081, use local credentials, unpause and manually trigger `retailone_analytics_pipeline`. Check task `ingest_transform_reconcile` and final audit PASS. Docker ARM64 execution was validated; native macOS Airflow is not the accepted execution path. See [advanced Airflow validation](advanced-airflow-validation.md).

For an existing dashboard environment, stop its previous process normally before starting:

```sh
bash scripts/start_dashboard.sh
```

Open http://localhost:8501. If the environment is missing, Python 3.12 and the dashboard dependencies from `scripts/setup_analytics.sh` are required. The setup script also installs native Airflow, which is unnecessary for Docker operation. Validate all six pages, filters, CSV exports and Dimension History rendering. The dashboard is read-only; avoid reading during Gold rebuilds. See [dashboard](dashboard.md).

## Final checks

With the host environment activated, run non-mutating code checks:

```sh
python -m pip check
python -m pytest tests/unit -q
.venv-dashboard/bin/python -m py_compile dashboard/app.py
python scripts/audit_final.py
git diff --check
git status --short
```

The audit reads the existing data and checks selected permissions and reconciliation. For a full integration regression, `python scripts/validate_final.py` is available but creates/removes a synthetic customer and restarts Connect. It is not read-only; pause writes and Airflow first. Do not run the append demonstration as a release gate on the existing dataset. Record actual outcomes rather than copying old counts as current results.

## Backup and release

Run `python scripts/backup_databases.py` with writes and pipeline processing paused if a new backup is needed. It writes private custom-format PostgreSQL dumps under Documents, checks archive listings and records SHA-256 digests. This is not a coordinated Kafka backup or restore test. Preserve the previous CDC archive and recovery materials separately.

Review staged documentation and ensure no credentials or runtime artifacts are included. Commit and push the documentation; confirm the exact final commit has successful Unit checks in GitHub Actions and main is clean and synchronized. Complete the dashboard acceptance and record final local results. Preserve the existing v1.0.0 tag. If v2.0.0 is unused and all gates pass, create an annotated tag on the final reviewed commit and push that tag:

```sh
git tag -a v2.0.0 -m "RetailOne v2.0.0 - Final Portfolio Release"
git push origin v2.0.0
```

Create the GitHub Release from that existing tag, with the changelog and limitations. Do not move existing tags. Verify release target and publication in GitHub. This is a local portfolio release, not a production certification. See [consolidated validation](final-validation.md).
