.PHONY: setup db-up db-down db-init test test-unit test-integration ingest lint web

setup:
	@command -v docker >/dev/null 2>&1 || { echo "Docker is required. Install: https://docs.docker.com/get-docker/"; exit 1; }
	python -m venv .venv
	.venv/bin/pip install -e ".[dev]"
	@echo "Run: source .venv/bin/activate"

db-up:
	docker compose up -d timescaledb
	@echo "Waiting for TimescaleDB to be ready..."
	@sleep 3
	@docker compose exec timescaledb pg_isready -U qynt || sleep 2

db-down:
	docker compose down

db-init: db-up
	docker compose exec -T timescaledb psql -U qynt -d qynt < qynt/data/schema.sql

test:
	pytest

test-unit:
	pytest -m "not integration"

test-integration:
	pytest -m integration

ingest:
	python -m qynt.data

lint:
	ruff check qynt/ tests/
	mypy qynt/

web:
	streamlit run qynt/web/app.py
