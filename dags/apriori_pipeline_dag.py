# dags/apriori_pipeline_dag.py

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import os
import sys

from airflow import DAG
from airflow.operators.python import PythonOperator

# ---------------------------------------------------------------------
# Make sure we can import the "scripts" package from the project root
# ---------------------------------------------------------------------

# This file lives in: <project_root>/dags/apriori_pipeline_dag.py
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Add project root to sys.path so "import scripts.XXX" works
if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))

# Now we can import our Python pipeline steps
from scripts.clean_data import main as clean_data_main  # type: ignore
from scripts.apriori import main as apriori_main        # type: ignore
from scripts.generate_report import main as generate_report_main  # type: ignore


DEFAULT_ARGS = {
    "owner": "airflow",
    "depends_on_past": False,
    "retries": 0,
}


with DAG(
    dag_id="stationery_apriori_pipeline",
    description="Daily market basket analysis pipeline for a stationery shop",
    default_args=DEFAULT_ARGS,
    schedule_interval="@daily",   # Airflow 2.9 still supports schedule_interval
    start_date=datetime(2025, 1, 1),
    catchup=False,
    tags=["market-basket", "apriori", "stationery"],
) as dag:

    def _extract_and_clean(**context):
        """
        Run the raw → cleaned data pipeline.

        This assumes that scripts/clean_data.py uses relative paths like:
          data/raw/day1.csv  -> data/processed/cleaned_transactions.jsonl
        """
        os.chdir(PROJECT_ROOT)
        clean_data_main()

    def _apriori_mining(**context):
        """
        Run Apriori on the cleaned transactions file.
        """
        os.chdir(PROJECT_ROOT)
        apriori_main()

    def _generate_report(**context):
        """
        Generate the Markdown summary report based on the latest Apriori results.
        """
        os.chdir(PROJECT_ROOT)
        generate_report_main()

    extract_and_clean_task = PythonOperator(
        task_id="extract_and_clean",
        python_callable=_extract_and_clean,
    )

    apriori_mining_task = PythonOperator(
        task_id="apriori_mining",
        python_callable=_apriori_mining,
    )

    generate_report_task = PythonOperator(
        task_id="generate_report",
        python_callable=_generate_report,
    )

    # Define task dependencies
    extract_and_clean_task >> apriori_mining_task >> generate_report_task
