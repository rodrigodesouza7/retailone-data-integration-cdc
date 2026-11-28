FROM python:3.12-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends socat tini && apt-get clean && rm -rf /var/lib/apt/lists/*
RUN python -m venv /opt/airflow-venv && /opt/airflow-venv/bin/pip install --no-cache-dir 'apache-airflow==2.11.0' --constraint 'https://raw.githubusercontent.com/apache/airflow/constraints-2.11.0/constraints-3.12.txt' && /opt/airflow-venv/bin/pip check
COPY requirements-pipeline.txt /tmp/requirements-pipeline.txt
RUN python -m venv /opt/pipeline-venv && /opt/pipeline-venv/bin/pip install --no-cache-dir -r /tmp/requirements-pipeline.txt && /opt/pipeline-venv/bin/pip check
COPY entrypoint.sh /usr/local/bin/retailone-airflow
RUN chmod 755 /usr/local/bin/retailone-airflow
ARG RETAIL_UID
ARG RETAIL_GID

RUN set -eux; \
    if ! getent group "$RETAIL_GID" >/dev/null; then \
        groupadd -g "$RETAIL_GID" retailone; \
    fi; \
    useradd -u "$RETAIL_UID" -g "$RETAIL_GID" \
        -m -d /home/retailone -s /bin/bash retailone; \
    getent passwd "$RETAIL_UID"

ENV PATH="/opt/airflow-venv/bin:${PATH}" PYTHONUNBUFFERED=1
ENTRYPOINT ["/usr/bin/tini", "-g", "--", "/usr/local/bin/retailone-airflow"]
