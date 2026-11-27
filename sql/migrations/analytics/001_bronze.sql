CREATE TABLE bronze.events (
 stream_epoch uuid NOT NULL, source_epoch uuid NOT NULL,
 topic text NOT NULL, partition_id integer NOT NULL CHECK (partition_id >= 0),
 kafka_offset bigint NOT NULL CHECK (kafka_offset >= 0),
 key_bytes bytea, value_bytes bytea, headers jsonb NOT NULL,
 kafka_timestamp timestamptz, timestamp_type integer NOT NULL,
 ingested_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 payload_hash bytea NOT NULL CHECK (octet_length(payload_hash)=32),
 schema_hash bytea, parse_status text NOT NULL CHECK (parse_status IN ('valid','invalid','tombstone')),
 error_code text,
 PRIMARY KEY (stream_epoch,topic,partition_id,kafka_offset)
);
CREATE TABLE bronze.checkpoints (
 stream_epoch uuid NOT NULL, topic text NOT NULL, partition_id integer NOT NULL,
 next_offset bigint NOT NULL CHECK (next_offset >= 0),
 PRIMARY KEY (stream_epoch,topic,partition_id)
);
CREATE TABLE bronze.errors (
 stream_epoch uuid NOT NULL, topic text NOT NULL, partition_id integer NOT NULL,
 kafka_offset bigint NOT NULL, error_code text NOT NULL,
 observed_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
GRANT SELECT, INSERT ON bronze.events, bronze.errors TO analytics_ingest;
GRANT SELECT, INSERT, UPDATE ON bronze.checkpoints TO analytics_ingest;
GRANT SELECT ON bronze.events TO analytics_transform;
