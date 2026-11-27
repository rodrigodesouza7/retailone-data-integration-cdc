# Gold Layer — Local Acceptance Report

## Validation date

2026-11-27

## Baseline

d5753e7ab5a61cccc211b636538d45bcf9372fdf

## Environment

- Python 3.14.3
- pytest 9.2.0
- dbt Core 1.12.7
- dbt PostgreSQL adapter 1.11.0
- PostgreSQL, Kafka and Debezium
- Docker Compose

## Automated regression

- pytest: 50 passed
- Duration: 86.26 seconds
- dbt data tests: 26 passed per execution
- Distinct automated tests: 76
- Failed tests: 0

## Gold execution

- Source tables: 10
- dbt models: 26
- Ephemeral models: 12
- Materialized tables: 14
- Dimensions: 4
- Facts: 6
- Data marts: 4
- First build: PASS=40, WARN=0, ERROR=0, SKIP=0
- Second build: PASS=40, WARN=0, ERROR=0, SKIP=0
- First model execution duration: 1.88 seconds
- Second model execution duration: 1.26 seconds

## Reconciliation

- OLTP versus Silver: 184 rows across 10 tables
- Bronze catch-up: PASS
- Silver build and replay: PASS
- Gold reconciliation: PASS
- Gross revenue: 3298.91
- Net revenue: 2711.85
- Gross receipts: 3298.91
- Completed refunds: 587.06
- Net receipts: 2711.85
- Inventory balance: 1759 units

## Limitations

- Validation covers the local synthetic dataset.
- Gold uses full table reconstruction.
- Atomic publication of the entire Gold layer is pending.
- Dimensions use Type 1 modeling.
- SCD Type 2 is not implemented.
- Gold reconciliation validates aggregate indicators.
- The current dataset covers a single calendar day.
- Bronze offset-gap handling requires correction.
- Broader recovery and schema evolution tests remain pending.
- Production readiness is not claimed.

## Conclusion

The Medallion architecture passed local functional
acceptance from PostgreSQL CDC through Kafka,
Bronze, Silver and dbt Gold analytical models.

Final reliability, security, reproducibility,
demonstration and publication checks remain pending.
