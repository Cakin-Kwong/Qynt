# qynt.data — Market Data Pipeline

Batch data pipeline for Chinese A-share market data.

## Files

| File | Purpose |
|------|---------|
| `config.py` | Plain constants with env var overrides |
| `schema.sql` | TimescaleDB DDL (4 tables) |
| `db.py` | Connection pool, upsert functions |
| `fetchers.py` | AKShare API wrappers with rate limiting |
| `validators.py` | A-share validation rules (Pydantic model) |
| `pipeline.py` | Orchestrator (fetch → validate → store) |
| `__main__.py` | CLI entry point (`python -m qynt.data`) |

## Data Flow

1. Fetch stock list from AKShare
2. For each symbol: fetch daily bars → validate → upsert to DB
3. Fetch industry mappings → store
4. Log summary (success/failed counts)
