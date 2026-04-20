"""Generator output invariants."""

from __future__ import annotations

from datetime import date

from src.integration.generate_sources import (
    generate_deliveries,
    generate_inventory,
    generate_sales_orders,
)


def test_sales_orders_shape():
    df = generate_sales_orders(rows=100, seed=7, start=date(2025, 1, 1))
    assert len(df) == 100
    expected = {
        "order_id",
        "customer_id",
        "material_id",
        "order_date",
        "order_qty",
        "requested_lead_time_days",
        "net_value_usd",
        "sales_org",
        "plant_id",
    }
    assert expected.issubset(set(df.columns))
    assert (df["order_qty"] >= 1).all()
    assert df["order_id"].is_unique


def test_deliveries_reference_orders():
    orders = generate_sales_orders(rows=50, seed=1, start=date(2025, 1, 1))
    deliveries = generate_deliveries(orders, seed=1)
    assert len(deliveries) == len(orders)
    assert set(deliveries["order_id"]).issubset(set(orders["order_id"]))
    assert set(deliveries["status"]).issubset({"DELIVERED", "PARTIAL", "OPEN"})
    # OPEN deliveries have no date.
    open_rows = deliveries[deliveries["status"] == "OPEN"]
    assert open_rows["delivery_date"].isna().all()
    assert (open_rows["delivered_qty"] == 0).all()


def test_inventory_grid_is_complete():
    inv = generate_inventory(
        materials=["M0001", "M0002"],
        plants=["P10", "P20"],
        seed=42,
        start=date(2025, 1, 1),
        days=5,
    )
    # 5 days * 2 materials * 2 plants = 20 rows
    assert len(inv) == 20
    assert (inv["on_hand_qty"] >= 0).all()
