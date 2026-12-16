# FX Intelligence

An end-to-end financial data engineering portfolio project that collects historical currency reference rates, transforms them through a Medallion architecture, stores analytical data in PostgreSQL and presents insights in an interactive dashboard.

**Status:** Local pipeline implemented and tested. Databricks notebook included; cloud execution pending.

## Architecture

![FX Intelligence architecture](docs/architecture.svg)

## Technology stack

| Technology | Purpose |
|---|---|
| Python, Requests | REST API ingestion |
| PySpark, Delta Lake | Data validation, transformation and lakehouse storage |
| Apache Airflow | Scheduled ETL and retries |
| PostgreSQL, SQL | Analytical warehouse and persistent audit trail |
| Streamlit, Pandas, Altair | Interactive analytics dashboard |
| Docker Compose | Local service deployment |
| Pytest | Transformation tests |

## How the pipeline works

1. **Extract:** Frankfurter REST API supplies historical USD reference rates for INR, EUR, GBP and JPY. Python converts JSON responses into structured records.
2. **Bronze:** Append extracted observations to Delta Lake, retaining ingestion history.
3. **Silver:** Validate dates, currency codes and positive finite rates. Deduplicate by day, base and currency; merge into the Silver Delta table.
4. **Gold:** Calculate returns relative to the previous observation, sample volatility and mean return over up to 19 preceding observations, and flag deviations exceeding three standard deviations. Recompute historical analytics.
5. **Warehouse:** Upsert Gold records into PostgreSQL using a composite primary key to prevent duplicate observations.
6. **Dashboard:** Read warehouse and audit data for market overview, currency analysis and pipeline health.
7. **Orchestration:** Airflow runs the pipeline on weekdays at 18:00 UTC (23:30 IST with default UTC configuration), with two retries, five-minute retry delay and one active DAG run at a time. Manual execution is supported.

## Incremental extraction and audit

The initial extraction requests the preceding 90 days through the current date. Later runs start seven days before the last successful watermark to capture recent corrections. Failed runs do not advance the watermark.

The audit table records run IDs, start/end timestamps, requested date range, source/valid/warehouse record counts, execution status, errors and successful watermark.

## Database design

| Table | Purpose |
|---|---|
| fx_rates | day, base, currency, rate, daily_return, volatility, anomaly; primary key (day, base, currency) |
| fx_etl_audit | Execution metadata, counts, status, errors and watermark |

## Dashboard

- **Market overview:** warehouse observations, currencies tracked, flagged movements and latest reference rates.
- **Currency analysis:** currency/date filters, rate trends with anomaly markers, daily returns, volatility, data table and CSV export.
- **Pipeline health:** run history, success counts, latest status and source/valid count chart.

## Verified local results

Observed during local testing on 16 December 2026:

| Run | Source records | Valid records | Warehouse rows processed | Status |
|---|---:|---:|---:|---|
| Initial audited run | 260 | 260 | 260 | SUCCESS |
| Incremental run | 24 | 24 | 260 | SUCCESS |
| Simulated empty API response | 0 | — | — | FAILED (intentional) |
| Recovery run | 24 | 24 | 260 | SUCCESS |

- Repeat extraction fetched **90.77% fewer records** in this test (260 to 24).
- Warehouse duplicate-key query returned zero rows.
- Warehouse retained 260 records after the simulated failure.
- Failure message and successful watermark behavior were verified.
- Two automated transformation tests passed on the initial local implementation.
- Airflow execution and all three dashboard tabs were verified locally. Individual filter interactions and CSV export have not been separately tested.

## Repository structure

    fx-intelligence/
    ├── src/
    │   ├── ingestion.py
    │   ├── transform.py
    │   ├── pipeline.py
    │   └── warehouse.py
    ├── dags/fx_dag.py
    ├── dashboard/app.py
    ├── databricks/fx_notebook.py
    ├── sql/reports.sql
    ├── tests/test_transform.py
    ├── docs/architecture.svg
    ├── Dockerfile
    ├── docker-compose.yml
    └── requirements.txt

## Run locally

Prerequisites: Git, Docker Desktop with Linux containers, internet access and sufficient memory. Windows PowerShell example:

```powershell
git clone https://github.com/Oishi2003/fx-intelligence.git
cd fx-intelligence
Copy-Item .env.example .env
```

Set a local PostgreSQL password in .env before starting. Do not commit credentials.

```powershell
docker compose up --build -d
docker compose exec airflow python -m src.pipeline
docker compose exec airflow python -m pytest -q
```

The first build and Spark execution download dependencies. The local services are:

- Dashboard: http://localhost:8501
- Airflow: http://localhost:8081 (username admin; retrieve generated password with the command below)

```powershell
docker compose exec airflow cat /opt/airflow/standalone_admin_password.txt
```

For an existing installation, code-only updates can be copied without rebuilding (pause the DAG and wait for active tasks first):

```powershell
git pull origin main
docker compose cp ./src/. airflow:/opt/fx/src/
docker compose cp ./dashboard/. dashboard:/opt/fx/dashboard/
```

These copies are temporary and will be lost when containers are recreated from older images. A fresh build incorporates the repository code.

### Verify warehouse and audit

```sql
SELECT COUNT(*) FROM fx_rates;

SELECT day, base, currency, COUNT(*)
FROM fx_rates
GROUP BY day, base, currency
HAVING COUNT(*) > 1;

SELECT run_id, status, source_record_count, watermark
FROM fx_etl_audit ORDER BY run_id;
```

## Scope and limitations

- Historical reference rates are not live trading quotes. Anomaly flags are descriptive, not predictions.
- Bronze intentionally retains repeated observations. Conflicting rates within a Silver batch resolve to the maximum rate as a simple prototype policy.
- Incremental extraction and Silver merge are implemented; Gold recomputation and warehouse upserts still process full history.
- The local Airflow standalone setup is for development, not production. Abrupt termination can leave an audit run marked RUNNING.
- Databricks notebook execution, cloud warehouse connectivity, permanent development mounts and expanded automated integration tests remain future work.
- No paid cloud service is required for the verified local workflow.
