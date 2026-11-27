# Silver Layer — Local Acceptance Report

## Validation date

2026-11-27

## Baseline

0290a255d1d03c9b0c28957552993376072ec60b

## Environment

- Python 3.14.3
- pytest 9.2.0
- PostgreSQL OLTP and Analytics
- Apache Kafka and Debezium
- Docker Compose

## Automated regression

- Total: 50 tests
- Passed: 50
- Failed: 0
- Skipped: 0
- Duration: 85.54 seconds

## Functional acceptance

- Silver migration 002: applied
- Analytics migrations: 2 applied, 0 pending
- Bronze catch-up: PASS
- Silver materialization: PASS
- OLTP reconciliation: 10 tables, 184 rows
- Silver replay: PASS
- Repeated Silver build: PASS
- CDC connector interruption and recovery: PASS
- Semantic republication unit test: PASS
- Semantic collision unit test: PASS
- Decimal conversion unit test: PASS
- Referential integrity unit test: PASS

## Final processing identifiers

- Build: ebe31465-5e8a-4c52-a976-6661cf5a5d1d
- Replay: 51fb1adb-5fba-4e4c-83f1-5e83b239866e

## Limitations

- Silver uses transactional full reconstruction.
- Incremental Silver processing is not implemented.
- Real semantic republication testing remains pending.
- Comprehensive schema evolution testing remains pending.
- SCD Type 2 history is not implemented.
- Bronze offset-gap handling requires alignment with
  the CDC contract before broader reliability acceptance.
- Production readiness and end-to-end exactly-once
  guarantees are not claimed.

## Conclusion

The Silver implementation passed the local functional
acceptance and automated regression. Gold modeling
and broader reliability validation remain pending.
