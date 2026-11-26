# Phase 4 — CDC validation

Status: implementation candidate; local acceptance pending.

Baseline observed 2026-11-26: connector/task RUNNING, logical slot retailone_cdc active, 10 topics, snapshot completed, 184 exported records and matching offset spans.

Run with writers paused. The integrated test scans retained topics from explicit offsets, reconciles current primary keys with OLTP, creates an isolated synthetic customer, stops only Connect, commits an update during downtime, resumes Connect, verifies update/delete/tombstone and reconciles again. No Kafka consumer commits. No volume or slot deletion. Historical test events remain in Kafka.

Credential reference uses EnvVarConfigProvider; historical Connect config records may contain the old literal password. Rotate the CDC password before final security acceptance; compaction alone is not proof of erasure. Docker administrators can inspect environment variables. Local PLAINTEXT only.

Pending: runtime results, full schema/type compatibility including real Decimal/UTC/TOAST fixtures, sales/item CDC and price/status scenarios, rollback, semantic identity under republication, retention and rebalance fault injection. Bronze durability, checkpoint, Silver and dbt acceptance belong to subsequent implementation. Do not claim full CC-01–17 or exactly-once. Offset span audit is historical only. The read-only scanner is not a production consumer. Strict event sequence can flag legitimate at-least-once duplicates for investigation.


## Local acceptance evidence

Validation date: 2026-11-26.

### Environment

- Platform: macOS / Apple Silicon
- Python: 3.14.3
- pytest: 9.2.0
- confluent-kafka: 2.16.2
- Apache Kafka: 4.3.2
- Kafka Connect: 4.3.1
- Debezium: 3.7.1.Final

### Test results

- Tests collected: 37
- Tests passed: 37
- Tests failed: 0
- Tests skipped: 0
- Execution time: 87.45 seconds

### CDC acceptance

- Initial snapshot: 184 records across 10 tables.
- Snapshot and current key reconciliation: PASS.
- INSERT event capture: PASS.
- UPDATE during connector downtime: PASS.
- Streaming recovery: PASS.
- DELETE event capture: PASS.
- Tombstone capture: PASS.
- Final key reconciliation: PASS.
- Connector credential reference: confirmed.

Local CDC acceptance: PASS.

### Remaining limitations

- Historical connector credential rotated successfully.
- IPv4 consumer configuration applied and validated.
- CDC regression: 6 passed in 75.18 seconds.
- No IPv6 connection warning observed after correction.
- CDC rollback exclusion and schema evolution require
  complementary validation.
- Durable Bronze ingestion and transactional checkpoints
  are outside the current audit consumer scope.
- Exactly-once delivery has not been established.
- Production scalability and high availability have not
  been validated.


### Final regression evidence

- Full regression: 37 passed in 83.84 seconds.
- CDC regression after IPv4 correction: 6 passed.
- CDC regression duration: 75.18 seconds.
- Snapshot and current key reconciliation: PASS.
- Streaming recovery: PASS.
- Git staged whitespace validation: PASS.


## Final security and acceptance evidence

Validation date: 2026-11-26.

- CDC credential rotation: PASS.
- Kafka Connect recreation: PASS.
- ConfigProvider credential reference: confirmed.
- PostgreSQL connectivity after rotation: 8/8 PASS.
- Connectivity test duration: 0.34 seconds.
- CDC integration after rotation: 1/1 PASS.
- CDC integration duration: 75.11 seconds.
- Snapshot and current key reconciliation: 10/10 PASS.
- Streaming recovery after interruption: PASS.
- Current credential scan of staged files: PASS.
- Git staged whitespace validation: PASS.

### Final status

Phase 4 local functional acceptance: APPROVED.

Historical connector credentials have been invalidated
through password rotation. Historical Kafka configuration
records may still contain the previous credential.

The CDC consumer is validated for local auditing.
Durable Bronze ingestion, transactional checkpoints,
semantic deduplication and broader contract validation
remain outside this acceptance scope.

Production readiness and exactly-once delivery
have not been established.
