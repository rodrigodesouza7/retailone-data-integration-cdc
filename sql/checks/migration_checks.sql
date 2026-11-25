SELECT current_database(), current_user;
SELECT nspname, pg_get_userbyid(nspowner), nspacl FROM pg_namespace WHERE nspname='migration_meta';
SELECT version, filename, checksum, applied_at, applied_by, execution_ms FROM migration_meta.schema_migrations ORDER BY version;
