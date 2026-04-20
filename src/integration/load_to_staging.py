"""Load generated source CSVs into the staging schema of a target warehouse.

The target defaults to a local PostgreSQL container for reproducibility. The
same pattern maps directly to Azure Synapse Dedicated SQL Pool, Snowflake, or
any cloud data warehouse: land the source data in a staging layer first, then
promote to curated reporting objects.

Usage:
    python -m src.integration.load_to_staging --csv-dir data/generated
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text


DEFAULT_DB_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql+psycopg2://postgres:postgres@localhost:5432/integration_demo",
)


STAGING_TABLES = {
    "stg_sales_orders": "sales_orders.csv",
    "stg_deliveries": "deliveries.csv",
    "stg_inventory": "inventory.csv",
}


def load_csv(csv_path: Path, engine, table: str, schema: str = "staging") -> int:
    df = pd.read_csv(csv_path)
    df.to_sql(table, engine, schema=schema, if_exists="replace", index=False, chunksize=5000)
    return len(df)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv-dir", type=str, default="data/generated")
    parser.add_argument("--db-url", type=str, default=DEFAULT_DB_URL)
    args = parser.parse_args()

    csv_dir = Path(args.csv_dir)
    engine = create_engine(args.db_url, future=True)

    with engine.begin() as conn:
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS staging;"))
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS reporting;"))

    total = 0
    for table, filename in STAGING_TABLES.items():
        path = csv_dir / filename
        if not path.exists():
            print(f"Skip: {path} not found. Run generate_sources first.")
            continue
        loaded = load_csv(path, engine, table)
        total += loaded
        print(f"Loaded {loaded:,} rows -> staging.{table}")

    print(f"Done. {total:,} rows loaded across {len(STAGING_TABLES)} staging tables.")


if __name__ == "__main__":
    main()
