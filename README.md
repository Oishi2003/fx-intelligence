# FX Intelligence

Financial data engineering and analytics platform. Work in progress; deployment and integration tests are pending.

## Architecture
Frankfurter API → Python ingestion → PySpark/Delta Bronze, Silver and Gold → PostgreSQL → Streamlit. Airflow schedules the pipeline. Databricks is an optional remote execution environment for the Spark transformations.

## Local setup
Install Docker Desktop with WSL2 and allocate sufficient memory (8 GB or more recommended for the full stack). Copy `.env.example` to `.env`, set a local password, then run `docker compose up --build`. See configuration and commands as implementation progresses.

## Data
Historical reference exchange rates, not live trading quotes. Never commit credentials or private financial data.
