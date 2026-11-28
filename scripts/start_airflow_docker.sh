#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
cmp requirements.txt infrastructure/airflow/requirements-pipeline.txt || { echo 'Pipeline requirements changed; review Docker dependencies.'; exit 1; }
test -f .env && test -f .env.identity
export RETAIL_AIRFLOW_UID="$(id -u)" RETAIL_AIRFLOW_GID="$(id -g)"
export RETAIL_AIRFLOW_NETWORK=retailone_retail_network
docker network inspect "$RETAIL_AIRFLOW_NETWORK" >/dev/null
for service in postgres-oltp postgres-analytics kafka kafka-connect; do
  test "$(docker inspect --format '{{.State.Running}}' "retailone-${service}-1")" = true
done
mkdir -p .retailone-runtime/airflow-docker
# Separate Compose project: never recreates existing RetailOne services.
docker compose -p retailone-orchestration -f compose.airflow.yaml up --build airflow
