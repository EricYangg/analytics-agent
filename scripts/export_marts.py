"""Export a few dbt marts from BigQuery to Parquet files in data/marts/.

Needs GCP_PROJECT and GOOGLE_APPLICATION_CREDENTIALS (same as the dbt repo).
Customer names and emails are left out on purpose: the agent does not need them.
"""
import os
from pathlib import Path

import pyarrow.parquet as pq
from google.cloud import bigquery

OUT = Path(__file__).resolve().parent.parent / "data" / "marts"

# table name -> columns to select
TABLES = {
    "fct_orders": "*",
    "fct_order_lines": "*",
    "dim_products": "*",
    "dim_customers": "* except (email, full_name)",
    "mart_monthly_kpis": "*",
    "mart_customer_cohorts": "*",
}


def main() -> None:
    project = os.environ["GCP_PROJECT"]
    dataset = os.environ.get("DBT_DATASET", "dbt_dev")
    client = bigquery.Client(project=project)
    OUT.mkdir(parents=True, exist_ok=True)

    for table, columns in TABLES.items():
        sql = f"select {columns} from `{project}.{dataset}.{table}`"
        data = client.query(sql).to_arrow(create_bqstorage_client=False)
        pq.write_table(data, OUT / f"{table}.parquet")
        print(f"{table:24s} {data.num_rows:>7,} rows")


if __name__ == "__main__":
    main()
