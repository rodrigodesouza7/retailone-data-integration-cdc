# Migration Strategy — RetailOne

Version 0.2.0 — local functional validation completed.

## Scope and decisions

MG-001–010 approved 2026-11-25. Implements the SQL migration strategy in data-model.md v0.4.0 §31. Separate OLTP and Analytics directories and histories. No commercial migrations included. Existing RBAC provisioning remains separate and one-time.

## Execution

`python scripts/migrate.py --target oltp` (or analytics) reads status without persistent changes. `--apply --expected-cluster <system identifier>` explicitly authorizes changes to the verified cluster. Credentials are read from the existing private `.env`. The expected identifier is supplied at runtime, not embedded in source, allowing fresh installations. Never share credentials.

Files use contiguous `001_name.sql` numbering per target. SHA-256 covers original bytes. Applied files are immutable; missing, renamed or modified applied files stop execution. Empty directories are valid. History bootstrap is transactional; each migration and its history insertion share a separate transaction. Session advisory lock (723891,2) serializes cooperating runners, with 10-second acquisition timeout. Prior committed migrations survive later failures.

## Ownership and SQL contract

History schema/table owned by target admin; no non-owner ACL grants. OLTP SQL runs as oltp_owner except exact 004_cdc_publication.sql, which runs as oltp_admin. Analytics SQL runs as analytics_owner; dbt transformations remain outside this runner and use analytics_transform. SQL must explicitly qualify project objects. Only trusted reviewed repository SQL is supported. Restricted lexer accepts ordinary DDL/DML, comments and dollar-quoted function bodies; rejects transaction-control commands and escape/backslash syntax outside dollar bodies. Each statement uses the extended query protocol. This is not a security sandbox or complete PostgreSQL parser; privileged SQL and function bodies require review. Nontransactional operations are unsupported. Do not use explicit transaction commands or role changes in migrations. Schema already provisioned by RBAC must not be recreated in 001.

## Validation and limitations

Unit tests cover discovery, hashes, history mismatch and SQL restrictions. Opt-in integration tests start disposable containers sequentially, use random credentials and ephemeral loopback ports, and remove only their own containers and anonymous volumes. They test both target identities, status, bootstrap, ownership, replay, drift, rollback and lock contention. Run `RETAIL_MIGRATION_INTEGRATION=1 python -m pytest -q tests/unit/test_migrations.py tests/integration/test_migration_runner.py`. No production claim. History checks verify columns, ownership and explicit ACLs, not every constraint/default or arbitrary manual schema drift. Advisory locks only coordinate cooperating clients. No automatic down migrations. Actual project bootstrap and runner ACL checks passed; independent final audit pending. Integration test baseline is minimal, not full RBAC reproduction. Full commercial and CDC tests remain future work.


## Phase 2 — Recorded validation (2026-11-25)

Local logs: 29 pytest cases passed in 4.13 s (19 unit, 10 integration); eight accounts connected; both committed probes survived sequential container restarts and cleanup reported PASS. Cluster identifiers remained unchanged; both histories initialized and empty. Both services healthy; loopback ports 5433/5434. Memory snapshot after restart: OLTP 19.42 MiB, Analytics 19.62 MiB, each limited to 512 MiB. No workload benchmark, crash recovery, backup/restore, CDC or production security certification. Final repository audit and commit remain pending. This dated record supersedes earlier pending statements for the specific checks reported here.
