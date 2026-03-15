# Data Pipeline Architecture

## Overview

Batch data pipeline that fetches Chinese A-share market data from AKShare, validates against market rules, and stores in TimescaleDB via idempotent upserts.

```
AKShare API → Fetcher (rate-limited) → Validator (A-share rules) → DB (upsert) → TimescaleDB
```

## Usage

```bash
# Default: incremental for yesterday
python -m qynt.data

# Full historical backfill
python -m qynt.data --full

# Specific date
python -m qynt.data --date 2026-03-14

# Debug subset
python -m qynt.data --date 2026-03-14 --symbols 000001,600519 -v
```

## Database Schema

| Table | Type | Description |
|-------|------|-------------|
| `stock_info` | Regular | Stock reference data (symbol, name, exchange, board) |
| `daily_bars` | Hypertable | OHLCV + amount + turnover + adj_factor |
| `money_flow` | Hypertable | Main/small/medium/large/extra-large net inflows |
| `industry_mapping` | Regular | Symbol-to-industry mappings (per source) |

## Development Setup

```bash
make setup      # Create venv and install deps
make db-up      # Start TimescaleDB in Docker
make db-init    # Apply schema
make test       # Run all tests
make ingest     # Run pipeline (incremental)
```

## Validation Rules

- OHLC consistency: `low <= open, close <= high`
- Positive prices (open, high, low, close > 0)
- Non-negative volume
- Price limit warnings: ±10% main board, ±20% ChiNext/STAR, ±30% BSE
