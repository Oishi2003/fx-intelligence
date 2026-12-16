FROM apache/airflow:2.10.5-python3.11
USER root
RUN apt-get update && apt-get install -y --no-install-recommends default-jre-headless && apt-get clean && rm -rf /var/lib/apt/lists/*
USER airflow
WORKDIR /opt/fx
COPY requirements.txt .
RUN pip install --no-cache-dir --timeout 120 --retries 10 "apache-airflow==2.10.5" -r requirements.txt
COPY --chown=airflow:root . .
ENV PYTHONPATH=/opt/fx
