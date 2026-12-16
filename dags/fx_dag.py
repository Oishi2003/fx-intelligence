from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.bash import BashOperator

with DAG("fx_intelligence", start_date=datetime(2025,1,1), schedule="0 18 * * 1-5",
         catchup=False, max_active_runs=1, default_args={"retries":2,"retry_delay":timedelta(minutes=5)}) as dag:
    BashOperator(task_id="extract_transform_load", bash_command="cd /opt/fx && python -m src.pipeline")
