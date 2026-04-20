"""Generate synthetic source-system CSVs.

Simulates three upstream systems that a data platform might integrate:

- sales_orders:  order header and line fields from a fictional ERP
- deliveries:    delivery status per order line, landing later than the order
- inventory:     product stock by plant and day

Everything is deterministic given a seed. No real data, no real customers.
"""

from __future__ import annotations

import argparse
import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd


def _daterange(start: date, days: int) -> list[date]:
    return [start + timedelta(days=i) for i in range(days)]


def generate_sales_orders(rows: int, seed: int, start: date) -> pd.DataFrame:
    rng = random.Random(seed)
    records = []
    for i in range(rows):
        order_date = start + timedelta(days=rng.randint(0, 180))
        records.append({
            "order_id": 100000 + i,
            "customer_id": f"C{rng.randint(1000, 1199):04d}",
            "material_id": f"M{rng.randint(2000, 2099):04d}",
            "order_date": order_date.isoformat(),
            "order_qty": rng.randint(1, 200),
            "requested_lead_time_days": rng.choice([3, 5, 7, 10, 14]),
            "net_value_usd": round(rng.uniform(50.0, 5000.0), 2),
            "sales_org": rng.choice(["US01", "US02", "CA01"]),
            "plant_id": rng.choice(["P10", "P20", "P30"]),
        })
    return pd.DataFrame.from_records(records)


def generate_deliveries(orders: pd.DataFrame, seed: int) -> pd.DataFrame:
    rng = random.Random(seed + 1)
    records = []
    for row in orders.itertuples(index=False):
        delivered = rng.random() > 0.15
        if delivered:
            order_date = date.fromisoformat(row.order_date)
            delivery_date = order_date + timedelta(days=rng.randint(1, 12))
            delivered_qty = row.order_qty if rng.random() > 0.1 else max(0, row.order_qty - rng.randint(1, 20))
            records.append({
                "delivery_id": 900000 + row.order_id,
                "order_id": row.order_id,
                "delivery_date": delivery_date.isoformat(),
                "delivered_qty": delivered_qty,
                "status": "DELIVERED" if delivered_qty == row.order_qty else "PARTIAL",
            })
        else:
            records.append({
                "delivery_id": 900000 + row.order_id,
                "order_id": row.order_id,
                "delivery_date": None,
                "delivered_qty": 0,
                "status": "OPEN",
            })
    return pd.DataFrame.from_records(records)


def generate_inventory(materials: list[str], plants: list[str], seed: int, start: date, days: int) -> pd.DataFrame:
    rng = random.Random(seed + 2)
    records = []
    for snapshot in _daterange(start, days):
        for mat in materials:
            for plant in plants:
                records.append({
                    "snapshot_date": snapshot.isoformat(),
                    "material_id": mat,
                    "plant_id": plant,
                    "on_hand_qty": rng.randint(0, 1500),
                })
    return pd.DataFrame.from_records(records)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, default=5000, help="Number of sales order lines")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--start", type=str, default="2025-01-01")
    parser.add_argument("--inventory-days", type=int, default=30)
    parser.add_argument("--out", type=str, default="data/generated")
    args = parser.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    start = date.fromisoformat(args.start)

    orders = generate_sales_orders(args.rows, args.seed, start)
    deliveries = generate_deliveries(orders, args.seed)

    materials = sorted(orders["material_id"].unique().tolist())
    plants = sorted(orders["plant_id"].unique().tolist())
    inventory = generate_inventory(materials, plants, args.seed, start, args.inventory_days)

    orders.to_csv(out / "sales_orders.csv", index=False)
    deliveries.to_csv(out / "deliveries.csv", index=False)
    inventory.to_csv(out / "inventory.csv", index=False)

    print(f"Wrote {len(orders):,} sales orders to {out / 'sales_orders.csv'}")
    print(f"Wrote {len(deliveries):,} deliveries to {out / 'deliveries.csv'}")
    print(f"Wrote {len(inventory):,} inventory rows to {out / 'inventory.csv'}")


if __name__ == "__main__":
    main()
