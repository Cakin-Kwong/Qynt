# qynt package

Quantitative trading system for Chinese A-share markets.

## Modules

| Module | Status | Description |
|--------|--------|-------------|
| `data/` | Phase 1 | Market data pipeline (AKShare → TimescaleDB) |
| `core/` | Planned | Event engine, base classes, shared config |
| `factors/` | Planned | Factor library, Qlib integration |
| `strategy/` | Planned | Strategy plugins |
| `risk/` | Planned | Pre-trade risk checks |
| `execution/` | Planned | Broker adapters (vnpy gateways) |
| `portfolio/` | Planned | Position tracking, P&L |
| `backtest/` | Planned | Backtesting engine |
| `scheduler/` | Planned | APScheduler with China trading calendar |
| `monitor/` | Planned | Logging, metrics, dashboards |
