"""Bounded analytics pipeline; source writes must be paused."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import os
import shlex
from airflow import DAG
from airflow.operators.bash import BashOperator

ROOT = Path(__file__).resolve().parents[2]
PYTHON = os.environ.get('RETAIL_PIPELINE_PYTHON', str(ROOT / '.venv/bin/python'))
command = 'cd ' + shlex.quote(str(ROOT)) + ' && ' + shlex.quote(PYTHON) + ' scripts/run_analytics.py'
with DAG('retailone_analytics_pipeline', start_date=datetime(2026,11,28,tzinfo=timezone.utc), schedule=None, catchup=False, max_active_runs=1, tags=['retailone'], description='Bounded local CDC catch-up; pause source writes before triggering') as dag:
    BashOperator(task_id='ingest_transform_reconcile', bash_command=command, retries=1, retry_delay=timedelta(minutes=2), execution_timeout=timedelta(minutes=30), do_xcom_push=False)
