from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.bash import BashOperator

PROJECT_DIR = "/opt/airflow/neuro-biometric-lakehouse"

default_args = {
    "owner": "neuro_data_eng",
    "depends_on_past": False,
    "email_on_failure": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
}

with DAG(
    dag_id="neuro_biometric_medallion_pipeline",
    default_args=default_args,
    description="Daily EEG ingestion into Snowflake Bronze followed by dbt Silver/Gold models and tests",
    schedule="@daily",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    tags=["snowflake", "dbt", "healthcare", "eeg"],
) as dag:

    ingest_bronze_eeg = BashOperator(
        task_id="ingest_physionet_eeg_to_bronze",
        bash_command=f"python {PROJECT_DIR}/scripts/01_fetch_and_ingest_eeg.py",
    )

    dbt_run_silver_gold = BashOperator(
        task_id="dbt_run_medallion_models",
        bash_command=f"cd {PROJECT_DIR}/dbt_project && dbt run --profiles-dir .",
    )

    dbt_test_data_quality = BashOperator(
        task_id="dbt_test_governance_and_quality",
        bash_command=f"cd {PROJECT_DIR}/dbt_project && dbt test --profiles-dir .",
    )

    ingest_bronze_eeg >> dbt_run_silver_gold >> dbt_test_data_quality