# FX Intelligence

A financial data engineering portfolio project. Initial implementation; integration tests have not yet been executed.

## Architecture
Frankfurter historical reference rates → Python → PySpark / Delta Bronze, Silver, Gold → PostgreSQL → Streamlit. Airflow schedules the local pipeline. A separate Databricks notebook uses the same transformations with managed Delta tables.

## Run locally
Requires Docker Desktop with Linux containers, internet access and sufficient memory. On Windows PowerShell:

```powershell
Copy-Item .env.example .env
docker compose up --build -d
docker compose exec airflow python -m src.pipeline
docker compose exec airflow python -m pytest -q
```

Dashboard: http://localhost:8501. Airflow: http://localhost:8081 (standalone credentials in container logs). First Spark execution downloads Delta dependencies. Change the example password before use.

## Data and limitations
Reference rates, not trading quotes. Daily returns and trailing 20-observation volatility are descriptive; anomalies are three-standard-deviation flags, not predictions. Silver merges by date/base/currency; Bronze retains raw ingestion history. Conflicting rates within a batch resolve to maximum rate as a simple deterministic prototype policy. Gold and warehouse currently recompute history; this is not fully incremental processing. Audit counts are logged to stdout; persistent audit tables are pending. Databricks execution and remote warehouse connectivity require separate setup and validation. No credentials belong in Git.

## Tests
Transformation tests cover invalid rates, duplicates and daily returns. Live API, Delta, database and Airflow integration testing is pending.
