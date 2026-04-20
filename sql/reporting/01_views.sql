-- Reporting views
-- Promote staging data into business-facing reporting objects.
-- These are the contracts Finance and Supply Chain would consume.

CREATE SCHEMA IF NOT EXISTS reporting;

-- Order fulfillment: one row per sales order line with delivery joined in.
CREATE OR REPLACE VIEW reporting.vw_order_fulfillment AS
SELECT
    o.order_id,
    o.customer_id,
    o.material_id,
    o.plant_id,
    o.sales_org,
    CAST(o.order_date AS DATE)                                          AS order_date,
    o.order_qty,
    o.requested_lead_time_days,
    o.net_value_usd,
    d.delivery_id,
    CAST(d.delivery_date AS DATE)                                       AS delivery_date,
    d.delivered_qty,
    d.status                                                            AS delivery_status,
    CASE
        WHEN d.status = 'DELIVERED' THEN 'SHIPPED'
        WHEN d.status = 'PARTIAL'   THEN 'PARTIAL_SHIPMENT'
        WHEN d.status = 'OPEN'      THEN 'OPEN_BACKORDER'
        ELSE 'UNKNOWN'
    END                                                                 AS fulfillment_state,
    (o.order_qty - COALESCE(d.delivered_qty, 0))                        AS shortfall_qty
FROM staging.stg_sales_orders AS o
LEFT JOIN staging.stg_deliveries AS d
       ON d.order_id = o.order_id;

-- Daily inventory rollup by material and plant.
CREATE OR REPLACE VIEW reporting.vw_inventory_daily AS
SELECT
    CAST(snapshot_date AS DATE) AS snapshot_date,
    material_id,
    plant_id,
    SUM(on_hand_qty)            AS on_hand_qty
FROM staging.stg_inventory
GROUP BY 1, 2, 3;

-- Backorder candidates: open or partial lines, ranked by shortfall.
CREATE OR REPLACE VIEW reporting.vw_backorder_candidates AS
SELECT
    order_id,
    customer_id,
    material_id,
    plant_id,
    order_date,
    order_qty,
    delivered_qty,
    shortfall_qty,
    fulfillment_state,
    requested_lead_time_days
FROM reporting.vw_order_fulfillment
WHERE fulfillment_state IN ('OPEN_BACKORDER', 'PARTIAL_SHIPMENT')
  AND shortfall_qty > 0
ORDER BY shortfall_qty DESC, order_date DESC;
