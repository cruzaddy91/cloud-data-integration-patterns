"""Run the validation SQL pack against the warehouse and report results.

Exits non-zero if any invariant fails, so this script plugs directly into a
release pipeline or CI step.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from sqlalchemy import create_engine, text


DEFAULT_DB_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql+psycopg2://postgres:postgres@localhost:5432/integration_demo",
)


def run_checks(db_url: str, sql_dir: Path) -> int:
    engine = create_engine(db_url, future=True)
    failures = 0

    for sql_file in sorted(sql_dir.glob("*.sql")):
        text_block = sql_file.read_text(encoding="utf-8")
        statements = [s.strip() for s in text_block.split(";") if s.strip() and not s.strip().startswith("--")]
        for stmt in statements:
            # Skip pure DDL (checks are all SELECTs).
            head = stmt.split(None, 1)[0].upper() if stmt.split() else ""
            if head != "SELECT":
                continue
            with engine.connect() as conn:
                rows = conn.execute(text(stmt)).fetchall()
            check_name = _extract_check_name(stmt)
            if not rows:
                print(f"PASS  {check_name}")
                continue
            # Parity check has one row with counts and is evaluated differently.
            if check_name == "ORDER_PARITY_MISMATCH":
                source_rows, reporting_rows = rows[0][1], rows[0][2]
                if source_rows == reporting_rows:
                    print(f"PASS  {check_name}  (source={source_rows}, reporting={reporting_rows})")
                else:
                    print(f"FAIL  {check_name}  (source={source_rows}, reporting={reporting_rows})")
                    failures += 1
                continue
            # Freshness check: surfaces max snapshot_date; caller decides pass/fail.
            if check_name == "STALE_INVENTORY_SNAPSHOT":
                max_date = rows[0][1]
                print(f"INFO  {check_name}  max_snapshot_date={max_date}")
                continue
            print(f"FAIL  {check_name}  {len(rows)} violating row(s)")
            failures += 1

    return failures


def _extract_check_name(stmt: str) -> str:
    # Checks are written as: SELECT 'NAME' AS check_name, ...
    start = stmt.find("'")
    end = stmt.find("'", start + 1)
    if start == -1 or end == -1:
        return "UNKNOWN"
    return stmt[start + 1 : end]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db-url", type=str, default=DEFAULT_DB_URL)
    parser.add_argument("--sql-dir", type=str, default="sql/validation")
    args = parser.parse_args()

    failures = run_checks(args.db_url, Path(args.sql_dir))
    if failures:
        print(f"\n{failures} check(s) failed.")
        sys.exit(1)
    print("\nAll checks passed.")


if __name__ == "__main__":
    main()
