#!/bin/sh
set -eu
umask 077
# Preserve the existing loopback connection contract inside this container.
socat TCP4-LISTEN:5433,bind=127.0.0.1,reuseaddr,fork TCP4:postgres-oltp:5432 &
socat TCP4-LISTEN:5434,bind=127.0.0.1,reuseaddr,fork TCP4:postgres-analytics:5432 &
socat TCP4-LISTEN:9092,bind=127.0.0.1,reuseaddr,fork TCP4:kafka:9092 &
cd /workspace
/opt/pipeline-venv/bin/python - <<'PY'
import sys
sys.path.insert(0, '/workspace/src')
from retail_data.common.identity import deployment
source, kafka = deployment()
print('Existing deployment identity verified:', source, kafka)
PY
exec airflow standalone
