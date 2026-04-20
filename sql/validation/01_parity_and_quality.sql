-- Validation queries
-- Run after a load. Any non-empty result set is a failed invariant.
-- These are the kinds of checks that gate a release in production.

-- ---------------------------------------------------------------------------
-- 1) Orphan deliveries: delivery exists with no matching order.
SELECT
    'ORPHAN_DELIVERY' AS check_name,
    d.delivery_id,
    d.order_id
FROM staging.stg_deliveries d
LEFT JOIN staging.stg_sales_orders o ON o.order_id = d.order_id
WHERE o.order_id IS NULL;

-- ---------------------------------------------------------------------------
-- 2) Negative quantities: data quality violation.
SELECT
    'NEGATIVE_ORDER_QTY' AS check_name,
    order_id,
    order_qty
FROM staging.stg_sales_orders
WHERE order_qty < 0;

SELECT
    'NEGATIVE_DELIVERED_QTY' AS check_name,
    delivery_id,
    delivered_qty
FROM staging.stg_deliveries
WHERE delivered_qty < 0;

-- ---------------------------------------------------------------------------
-- 3) Delivery without a delivery_date when status = 'DELIVERED'.
SELECT
    'DELIVERED_WITHOUT_DATE' AS check_name,
    delivery_id,
    status,
    delivery_date
FROM staging.stg_deliveries
WHERE status = 'DELIVERED' AND delivery_date IS NULL;

-- ---------------------------------------------------------------------------
-- 4) Freshness: newest inventory snapshot should be within the last N days.
-- Parameterize N via the caller.
SELECT
    'STALE_INVENTORY_SNAPSHOT' AS check_name,
    MAX(snapshot_date)         AS max_snapshot_date
FROM staging.stg_inventory;

-- ---------------------------------------------------------------------------
-- 5) Parity: order count should match between source count and reporting view.
-- When this fails, the loader dropped rows or the view filter is too tight.
SELECT
    'ORDER_PARITY_MISMATCH' AS check_name,
    (SELECT COUNT(*) FROM staging.stg_sales_orders)           AS source_rows,
    (SELECT COUNT(*) FROM reporting.vw_order_fulfillment)     AS reporting_rows;
