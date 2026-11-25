# Database connectivity — v0.2.0

Status: local functional validation completed.

The host Python layer reads the project `.env` without interpolation, validates the fixed local target and explicit role, and opens a psycopg connection with a five-second connection timeout. Successful context exit commits; exceptions roll back and close the connection. Do not suppress transaction errors inside the context. No pooling, automatic retries or cross-database atomicity is provided. Use operational roles for application work; admin is reserved for infrastructure.

Unit tests cover all eight credential configurations and missing values. Opt-in integration tests connect to the eight actual accounts and check identity, UTC and restricted schema access. The opt-in persistence script creates a uniquely named administrative probe, checks a constraint and rollback, checks absence in the other database, restarts each existing service sequentially, verifies the committed row and removes the probe. This causes brief downtime; run only in the local development environment. If cleanup fails, inspect migration_meta for persistence_probe_ objects before manual cleanup. Never delete volumes. The script pins the currently homologated cluster identifiers; a fresh installation requires a new reviewed baseline.

Run from repository root with the existing virtual environment. Set PYTHONPATH=src for direct imports in future scripts. No commercial tables are created. Restart persistence is not a backup/restore or crash durability test. Results recorded below.


## Phase 2 — Recorded validation (2026-11-25)

Local logs: 29 pytest cases passed in 4.13 s (19 unit, 10 integration); eight accounts connected; both committed probes survived sequential container restarts and cleanup reported PASS. Cluster identifiers remained unchanged; both histories initialized and empty. Both services healthy; loopback ports 5433/5434. Memory snapshot after restart: OLTP 19.42 MiB, Analytics 19.62 MiB, each limited to 512 MiB. No workload benchmark, crash recovery, backup/restore, CDC or production security certification. Final repository audit and commit remain pending. This dated record supersedes earlier pending statements for the specific checks reported here.
