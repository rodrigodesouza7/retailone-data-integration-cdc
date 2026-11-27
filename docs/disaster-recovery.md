# RetailOne — Disaster Recovery Report

## Incident

Date: 2026-11-27

The PostgreSQL OLTP and Analytics persistent volumes
were accidentally removed during Docker cleanup.

The Kafka persistent volume and Git repository survived.

## Recovery sources

- Git baseline: 03273ff
- Original CDC archive: 224 records
- Commercial CDC events: 200
- Transaction metadata events: 24
- Reconstructed commercial records: 184

## PostgreSQL recovery

New cluster identifiers:

- OLTP: 7712956258266644518
- Analytics: 7712956258277900326

Recovery results:

- Four OLTP migrations applied.
- Ten commercial tables restored.
- 184 original records reconciled before commit.
- Eight database connectivity tests passed.
- Eight commercial integrity queries returned no violations.

## Business reconciliation

- Sales: 30
- Gross receipts: 3298.91
- Refunds: 587.06
- Net receipts: 2711.85
- Final inventory balance: 1759

## CDC recovery

The previous CDC generation was archived.

The restored PostgreSQL cluster uses a new CDC identity:

- Connector: retailone-postgres-v2
- Topic prefix: retailone_v2
- Replication slot: retailone_cdc_v2
- Publication: retail_cdc
- Connect group: retailone-connect-v2

Separate Kafka Connect internal topics prevent reuse
of offsets associated with the previous source cluster.

## Validation

- Initial snapshot offset audit: 10/10 tables.
- Snapshot keys: 184.
- Current commercial keys: 184.
- INSERT capture: PASS.
- UPDATE during connector downtime: PASS.
- DELETE capture: PASS.
- Tombstone validation: PASS.
- First regression: 37 passed in 82.25 seconds.
- Second regression: 37 passed in 82.45 seconds.

## Backup

Logical PostgreSQL dumps were generated for both databases.
Archive contents were listed and SHA-256 checksums verified.

Backups and credentials remain outside version control.

## Operational safeguards

- Preserve named persistent volumes.
- Avoid global Docker cleanup operations.
- Back up PostgreSQL before infrastructure changes.
- Never reuse CDC offsets across different source clusters.
- Preserve original CDC archives independently of Kafka retention.
- Validate database identity before applying migrations.
- Keep credentials outside version control.

## Remaining limitations

Logical recovery does not restore the original PostgreSQL
cluster identity or WAL history.

Complete RBAC re-audit and isolated dump restoration
testing remain pending.

The original CDC generation is historical.
The active generation is retailone_v2.

Durable Bronze ingestion and transactional checkpoints
remain within the scope of Phase 5.

## Status

Operational recovery: PASS.
Phase 4 local acceptance: PASS.
