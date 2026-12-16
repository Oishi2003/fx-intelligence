FROM apache/airflow:2.10.5-python3.11
USER root
RUN apt-get update && apt-get install -y --no-install-recommends default-jre-headless && apt-get clean && rm -rf /var/lib/apt/lists/*
USER airflow
WORKDIR /opt/fx
COPY requirements.txt .
RUN --mount=type=bind,source=.,target=/tmp/fx-context,readonly --mount=type=cache,target=/home/airflow/.cache/pip,uid=50000,gid=0,mode=0775 if [ -f /tmp/fx-context/wheelhouse/pyspark-3.5.3.tar.gz ]; then pip install --no-index --find-links /tmp/fx-context/wheelhouse "apache-airflow==2.10.5" -r requirements.txt; else pip install --timeout 120 --retries 10 "apache-airflow==2.10.5" -r requirements.txt; fi
COPY --chown=airflow:root src/ ./src/
COPY --chown=airflow:root dashboard/ ./dashboard/
COPY --chown=airflow:root dags/ ./dags/
COPY --chown=airflow:root databricks/ ./databricks/
COPY --chown=airflow:root sql/ ./sql/
COPY --chown=airflow:root tests/ ./tests/
COPY --chown=airflow:root README.md .
ENV PYTHONPATH=/opt/fx
