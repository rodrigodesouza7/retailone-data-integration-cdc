# Phase 5 — Bronze Layer Validation

## Status

Local bounded-ingestion acceptance: PASSED
Validation date: 2026-11-27
Recovery baseline: 124a4954376ba09d83e95f9c30b42ce3ca62c005

## Automated regression

- Total tests: 44
- Passed: 44
- Failed: 0
- Duration: 87.92 seconds
- Python: 3.14.3
- pytest: 9.2.0

## Database migration

- Target: retail_analytics
- Cluster: 7712956258277900326
- Applied migration: 001_bronze.sql
- Pending migrations: 0

## Bronze acceptance

Initial database audit:

- Persisted events: 204
- Valid events: 202
- Tombstones: 2
- Duplicate transport identities: 0
- Ingestion errors: 0
- Reconciled checkpoints: 11/11

After full regression:

- Expected events from checkpoints: 214
- Commercial topic offsets: 196
- Transaction topic offsets: 18
- Customers next offset: 22
- Transaction next offset: 18
- Repeated catch-up: PASSED

## Recovery and reliability

- Historical test required consecutive offsets; superseded by phase 8.
- Historical gap rejection test passed but contradicted the CDC contract.
- Checkpoint resume: PASSED
- Stale checkpoint rejection: PASSED
- Storage-level idempotent replay: PASSED
- CDC connector restart regression: PASSED

## Source isolation

- Active source generation: retailone_v2
- Source epoch: 8c863ead-109f-5e60-a178-b1c131dcfa17
- Stream epoch: 2bbe4a3a-4fb1-5748-adfe-67255974a87d

## Architecture guarantees

- Raw CDC evidence preservation.
- Transport-level identity and deduplication.
- Transactional event persistence and checkpoints.
- Bounded batch ingestion.
- Explicit source generation isolation.
- PostgreSQL checkpoints as the recovery reference.

## Remaining limitations

- Continuous ingestion is not implemented.
- Real process interruption between PostgreSQL and
  Kafka commits has not been independently tested.
- Comprehensive schema evolution testing remains pending.
- Analytical replay and semantic deduplication remain
  part of downstream processing.
- Production readiness and end-to-end exactly-once
  guarantees are not claimed.

## Conclusion

The local Bronze bounded-ingestion implementation
passed the automated regression and storage-level
recovery tests. The remaining limitations must be
tracked separately from the accepted local scope.
