PYTHON ?= python3
DB_URL ?= postgresql+psycopg2://postgres:postgres@localhost:5432/integration_demo
CSV_DIR ?= data/generated

.PHONY: help up down generate load build validate demo clean test lint

help:
	@echo "make up        -- start local Postgres via docker compose"
	@echo "make down      -- stop and remove the container (keeps volume)"
	@echo "make generate  -- generate synthetic source CSVs"
	@echo "make load      -- load CSVs into staging.* tables"
	@echo "make build     -- apply reporting views"
	@echo "make validate  -- run the validation SQL pack"
	@echo "make demo      -- up + generate + load + build + validate"
	@echo "make test      -- pytest"
	@echo "make lint      -- ruff check"
	@echo "make clean     -- remove generated CSVs"

up:
	docker compose up -d

down:
	docker compose down

generate:
	$(PYTHON) -m src.integration.generate_sources --out $(CSV_DIR)

load:
	$(PYTHON) -m src.integration.load_to_staging --csv-dir $(CSV_DIR) --db-url "$(DB_URL)"

build:
	psql "$(subst postgresql+psycopg2,postgresql,$(DB_URL))" -f sql/staging/01_schema.sql
	psql "$(subst postgresql+psycopg2,postgresql,$(DB_URL))" -f sql/reporting/01_views.sql

validate:
	$(PYTHON) -m src.integration.validate --db-url "$(DB_URL)"

demo: up generate load build validate

test:
	$(PYTHON) -m pytest -q

lint:
	ruff check .

clean:
	rm -rf $(CSV_DIR)
