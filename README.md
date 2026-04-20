# cloud-data-integration-patterns

Runnable reference for source-to-target data integration: staging tables, reporting contracts, validation SQL, and reconciliation tooling. Entirely synthetic data. Runs against a local PostgreSQL container so the full pipeline is reproducible on any machine.

## Overview

This repository is a compact, end-to-end example of the pattern that shows up in nearly every real data-platform role:

1. **Source**: third-party or upstream system you do not control (ERP, CRM, partner system).
2. **Staging**: a loosely-typed landing zone inside your warehouse.
3. **Reporting**: curated contracts that Finance, Ops, or Supply Chain consume.
4. **Validation**: release-gating checks that catch drift before it reaches a dashboard.

The repo ships everything needed to run the pattern locally: a synthetic data generator, a loader, staging and reporting DDL, a validation harness, and tests.

## Why This Exists

Production integration work at a real data platform looks like the same building blocks on every engagement:

- Map source fields to a stable target schema.
- Land data in a staging layer so it is traceable and reloadable.
- Build reporting views as the contract between the platform and its consumers.
- Keep a validation pack that runs every release.

This repo is that pattern in miniature, stripped to the essentials so the shape is easy to read.

## Tech Stack

- Python 3.12, pandas, SQLAlchemy, psycopg2
- PostgreSQL 16 (via Docker Compose)
- SQL (PostgreSQL dialect; the patterns transfer cleanly to Azure Synapse Dedicated SQL Pool, Snowflake, or Redshift)
- pytest, ruff, GitHub Actions

## Quick Start

Requires Docker (for the local Postgres) and Python 3.12.

```bash
git clone https://github.com/cruzaddy91/cloud-data-integration-patterns.git
cd cloud-data-integration-patterns

python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

make demo
```

`make demo` does, in order:

1. `make up`          starts Postgres in a container
2. `make generate`    writes synthetic `sales_orders.csv`, `deliveries.csv`, `inventory.csv` to `data/generated/`
3. `make load`        loads those CSVs into `staging.*` tables
4. `make build`       applies `sql/staging/*.sql` and `sql/reporting/*.sql` (the view contracts)
5. `make validate`    runs `sql/validation/*.sql` through the Python harness and exits non-zero on any failure

Turn the stack off with `make down` when finished.

## Repository Structure

```text
cloud-data-integration-patterns/
├── README.md
├── Makefile
├── docker-compose.yml
├── requirements.txt
├── data/
│   └── generated/              (CSVs written by the generator; not committed)
├── sql/
│   ├── staging/                (landing schema DDL, no business logic)
│   ├── reporting/              (reporting views, the contract layer)
│   └── validation/             (release-gating invariants)
├── src/
│   └── integration/
│       ├── generate_sources.py (synthetic upstream data generator)
│       ├── load_to_staging.py  (CSV -> staging loader)
│       └── validate.py         (runs the validation pack, exits non-zero on failure)
└── tests/                      (pytest)
```

## The Pattern, Walk-Through

### 1. Source (`data/generated/`)

The generator writes three CSVs modeled on a typical ERP integration:

- `sales_orders.csv`: one row per order line with order-time fields.
- `deliveries.csv`: status per order line; arrives later than the order and can be OPEN, PARTIAL, or DELIVERED.
- `inventory.csv`: daily on-hand stock by material and plant.

All data is deterministic given a seed. Customers, materials, and plants are anonymized token identifiers (`C1042`, `M2017`, `P20`).

### 2. Staging (`sql/staging/`)

Staging tables mirror source shapes. No filters, no renaming, no business logic. This is the audit layer. See [`sql/staging/01_schema.sql`](sql/staging/01_schema.sql).

### 3. Reporting (`sql/reporting/`)

Three views are the stakeholder-facing contract:

- `reporting.vw_order_fulfillment`: order line joined to delivery, with a derived `fulfillment_state` and `shortfall_qty`. This is the shape Finance or Supply Chain would build a report on.
- `reporting.vw_inventory_daily`: daily on-hand by material and plant.
- `reporting.vw_backorder_candidates`: open or partial lines ranked by shortfall.

### 4. Validation (`sql/validation/` and `src/integration/validate.py`)

The harness loads every SQL file in `sql/validation/`, executes each `SELECT` check, and reports PASS or FAIL. Any FAIL returns a non-zero exit code so the same command works in a release pipeline.

Checks shipped:

- Orphan deliveries (delivery references an order that does not exist)
- Negative quantities on orders or deliveries
- `DELIVERED` rows missing a `delivery_date`
- Inventory snapshot freshness (surfaced, caller decides threshold)
- Order-count parity between source table and reporting view

## What To Look At

- [src/integration/generate_sources.py](src/integration/generate_sources.py): how deterministic synthetic data gets built.
- [sql/reporting/01_views.sql](sql/reporting/01_views.sql): the reporting contract.
- [sql/validation/01_parity_and_quality.sql](sql/validation/01_parity_and_quality.sql): what a real release gate looks like.
- [src/integration/validate.py](src/integration/validate.py): the harness that turns SQL checks into a pass/fail exit code.

## Testing

```bash
make test       # pytest: generator invariants
make lint       # ruff: style and import checks
```

## License

See [LICENSE](LICENSE). MIT.

## Author

Addy Cruz. [Portfolio](https://addycportfolio.netlify.app) · [LinkedIn](https://www.linkedin.com/in/cruzadam91)
