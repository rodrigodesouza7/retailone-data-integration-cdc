CREATE TABLE silver.dimension_history (version_id uuid PRIMARY KEY, source_epoch uuid NOT NULL, stream_epoch uuid NOT NULL, entity text NOT NULL, entity_id uuid NOT NULL, valid_from timestamptz NOT NULL, valid_to timestamptz, kafka_offset bigint NOT NULL, attributes jsonb NOT NULL, CHECK(valid_to IS NULL OR valid_to>=valid_from));
CREATE UNIQUE INDEX dimension_history_current ON silver.dimension_history(stream_epoch,entity,entity_id) WHERE valid_to IS NULL;
GRANT SELECT, INSERT, UPDATE, DELETE ON silver.dimension_history TO analytics_transform;
