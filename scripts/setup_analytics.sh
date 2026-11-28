#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
command -v python3.12 >/dev/null || { echo 'Python 3.12 necessário (instale separadamente).'; exit 1; }
test -x .venv/bin/python
python3.12 -m venv .venv-airflow
python3.12 -m venv .venv-dashboard
.venv-airflow/bin/pip install 'apache-airflow==2.11.0' --constraint 'https://raw.githubusercontent.com/apache/airflow/constraints-2.11.0/constraints-3.12.txt'
.venv-dashboard/bin/pip install 'streamlit==1.45.1' 'psycopg[binary]==3.2.9' 'python-dotenv==1.1.0'
.venv-airflow/bin/pip check
.venv-dashboard/bin/pip check
