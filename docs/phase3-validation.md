# Phase 3 — Operational Database and Synthetic Data Generation

## 1. Overview

- Project: RetailOne — Retail Data Integration & CDC Platform
- Validation date: 2026-11-26
- Phase: 3
- Status: Technical validation completed
- Version control: Pending final commit

This phase establishes the operational PostgreSQL database,
implements transactional business operations, generates synthetic
retail data, and prepares the source database for Change Data
Capture (CDC).

## 2. Implemented Components

| Component                         | Status      |
| --------------------------------- | ----------- |
| Operational database schema       | Implemented |
| Commercial tables                 | Implemented |
| Database indexes                  | Implemented |
| Transactional business operations | Implemented |
| CDC publication                   | Implemented |
| Synthetic data generator          | Implemented |
| Commercial lifecycle simulation   | Implemented |
| Operational data checks           | Validated   |
| Commercial integrity checks       | Validated   |
| Concurrency and rollback tests    | Validated   |

## 3. Database Migrations

The following migrations were successfully applied to the OLTP
database:

| Version | File                    | Status  |
| ------- | ----------------------- | ------- |
| 001     | 001_create_oltp.sql     | Applied |
| 002     | 002_oltp_indexes.sql    | Applied |
| 003     | 003_oltp_operations.sql | Applied |
| 004     | 004_cdc_publication.sql | Applied |

### Migration Status

| Database  | Applied | Pending |
| --------- | ------: | ------: |
| OLTP      |       4 |       0 |
| Analytics |       0 |       0 |

The operational and analytical PostgreSQL clusters remain isolated.

## 4. Synthetic Data Generation

Generator:

    scripts/generate_retail.py

Execution command:

    python scripts/generate_retail.py --sales 30 --seed 42

Validation batch:

- Batch ID: f2e05841f9d44385
- Random seed: 42
- Generated sales: 30
- Initially completed sales: 27
- Canceled sales: 3
- Fully returned sales: 6
- Partially returned sales: 1

The seed controls pseudorandom generation but does not guarantee
identical UUIDs, timestamps, or batch identifiers across executions.

## 5. Operational Database Results

| Table               | Records |
| ------------------- | ------: |
| stores              |       2 |
| products            |      10 |
| customers           |      10 |
| sales               |      30 |
| sale_items          |      30 |
| payments            |      27 |
| returns             |       7 |
| return_items        |       7 |
| refunds             |       7 |
| inventory_movements |      54 |
| Total               |     184 |

### Final Sales Status

| Status             | Records |
| ------------------ | ------: |
| COMPLETED          |      20 |
| CANCELED           |       3 |
| PARTIALLY_RETURNED |       1 |
| RETURNED           |       6 |
| Total              |      30 |

## 6. Inventory Reconciliation

| Indicator                   | Quantity |
| --------------------------- | -------: |
| Received units              |     1800 |
| Sales delta                 |      -48 |
| Returned units              |        7 |
| Adjustment delta            |        0 |
| Final inventory balance     |     1759 |
| Negative inventory balances |        0 |

Inventory reconciliation:

    1800 - 48 + 7 = 1759

## 7. Financial Reconciliation

Currency: BRL

| Indicator                    |  Amount |
| ---------------------------- | ------: |
| Originally approved payments | 3298.91 |
| Completed refunds            |  587.06 |
| Net receipts                 | 2711.85 |

Financial reconciliation:

    3298.91 - 587.06 = 2711.85

Net receipts represent payment flows after completed refunds.
They must not be interpreted automatically as recognized revenue.

## 8. Commercial Integrity

The following checks returned zero inconsistent records:

- Sales without items.
- Canceled sales with inventory deductions.
- Duplicate inventory deductions.
- Missing or incorrect sales inventory deductions.
- Returned quantities exceeding original sold quantities.
- Return items linked to incorrect sales.
- Reserved refunds exceeding original payment amounts.
- Restocked quantities exceeding returned quantities.

Validation scripts:

    sql/checks/phase3_checks.sql
    sql/checks/phase3_integrity.sql

A total of 19 audit queries were successfully executed.

## 9. CDC Readiness

| Requirement                 | Observed result |
| --------------------------- | --------------- |
| Publication                 | retail_cdc      |
| Published commercial tables | 10              |
| WAL level                   | logical         |
| Replica identity            | DEFAULT         |
| Database connectivity       | Validated       |

The source database is prepared for logical replication.

Debezium and Kafka integration are not part of the completed
implementation in this phase.

## 10. Automated Testing

Execution command:

    RETAIL_CONNECTIVITY_INTEGRATION=1 \
    RETAIL_MIGRATION_INTEGRATION=1 \
    python -m pytest -v

### Test Results

| Category                    | Passed |
| --------------------------- | -----: |
| Connection configuration    |      8 |
| Database connectivity       |      8 |
| Migration unit tests        |     11 |
| Migration integration tests |      2 |
| Commercial lifecycle        |      1 |
| Concurrency and rollback    |      1 |
| Total                       |     31 |

Final execution result:

    31 passed in 7.38s

- Failed: 0
- Skipped: 0
- Executed test pass rate: 100%

### Integration Test Files

    tests/integration/test_database_connectivity.py
    tests/integration/test_migration_runner.py
    tests/integration/test_phase3_operations.py
    tests/integration/test_phase3_concurrency.py

## 11. Technical Environment

| Component         | Version or configuration |
| ----------------- | ------------------------ |
| Host architecture | Apple Silicon ARM64      |
| Python            | 3.14.3                   |
| pytest            | 9.2.0                    |
| Faker             | 40.63.0                  |
| psycopg           | 3.3.9                    |
| Database          | PostgreSQL               |
| Infrastructure    | Docker Compose           |
| Version control   | Git                      |

## 12. Security and Data Governance

- Synthetic commercial data.
- Separate operational and analytical databases.
- Role-based database access.
- Transactional business operations.
- Environment-based database credentials.
- Isolated integration test containers.
- No credentials included in this validation report.

## 13. Known Limitations

- The validated dataset contains only 30 sales.
- Concurrency testing covers selected scenarios.
- Automated test success does not establish complete code coverage.
- The audit does not constitute production-scale performance testing.
- Full coverage of every physical-model acceptance criterion has
  not been independently established.
- CDC event capture and downstream processing remain unimplemented.
- The analytical database has no commercial migrations applied.

## 14. Conclusion

The operational database, synthetic data generator, commercial
operations, and selected integrity and concurrency controls
were successfully validated.

The existing architecture and database isolation were preserved.

The implementation is ready for final version-control review
and progression toward CDC integration, subject to any remaining
acceptance criteria defined in the master project documentation.
