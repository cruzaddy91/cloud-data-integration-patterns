-- Staging schema
-- Landing zone for raw source-system data before transformation.
-- Tables here mirror source shapes; no business logic.

CREATE SCHEMA IF NOT EXISTS staging;

-- Tables are loaded by src/integration/load_to_staging.py.
-- This file documents the expected shape.

-- stg_sales_orders
--   order_id                 INT
--   customer_id              TEXT
--   material_id              TEXT
--   order_date               DATE
--   order_qty                INT
--   requested_lead_time_days INT
--   net_value_usd            NUMERIC(12,2)
--   sales_org                TEXT
--   plant_id                 TEXT

-- stg_deliveries
--   delivery_id              INT
--   order_id                 INT
--   delivery_date            DATE  NULL when status = 'OPEN'
--   delivered_qty            INT
--   status                   TEXT  ('DELIVERED' | 'PARTIAL' | 'OPEN')

-- stg_inventory
--   snapshot_date            DATE
--   material_id              TEXT
--   plant_id                 TEXT
--   on_hand_qty              INT
