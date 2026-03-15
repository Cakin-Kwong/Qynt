# Qynt — Quantitative Trading System for Chinese Markets

## Architecture Overview

```
┌──────────────────────────────────────────────────────┐
│              Scheduler / Orchestrator                 │
│      (APScheduler — China trading calendar)           │
├────────┬────────┬─────────┬─────────┬────────────────┤
│  Data  │Strategy│  Risk   │  Order  │   Portfolio    │
│ Module │ Engine │ Manager │Executor │   Tracker      │
├────────┴────────┴─────────┴─────────┴────────────────┤
│              Backtesting Engine                       │
├──────────────────────────────────────────────────────┤
│         Storage (TimescaleDB + Redis)                │
├──────────────────────────────────────────────────────┤
│         Monitoring & Logging (Grafana)               │
└──────────────────────────────────────────────────────┘
```

## Module Strategy: Build vs Reuse

| Module | Build or Reuse | Source |
|--------|---------------|--------|
| **Event Engine** | Reuse | vnpy's `EventEngine` — battle-tested pub/sub core |
| **Broker Gateway** | Reuse | vnpy gateways: CTP (futures), XTP/Pegasus (stocks) |
| **Data Ingest** | Build on top | AKShare / Tushare for historical; vnpy gateway for real-time |
| **Factor/Feature Engine** | Reuse + extend | Qlib's expression engine + custom factors |
| **Strategy Engine** | Build | Custom plugin system, following vnpy's template patterns |
| **Risk Manager** | Build | China-specific rules |
| **Backtesting** | Reuse + extend | Qlib for factor backtests, vnpy for event-driven simulation |
| **Portfolio/P&L** | Build | Custom, full control |
| **Monitoring** | Build | Grafana + structured logs |

## China Market Constraints

```
Stocks (A-share):
  - T+1 settlement — cannot sell shares bought today
  - No short selling for retail (margin accounts limited)
  - ±10% daily price limit (±20% for ChiNext/STAR)
  - Trading hours: 09:30–11:30, 13:00–15:00 (lunch break!)
  - Minimum lot: 100 shares (10 for STAR board)
  - Stamp tax: 0.05% on sells only

Futures (via CTP):
  - T+0, can short
  - Margin-based, daily settlement
  - Different hours per product (night session 21:00–02:30)
  - Price limits vary by contract

Fund/ETF:
  - Some ETFs are T+0 (e.g., cross-border, commodity, bond ETFs)
  - Good vehicle for intraday strategies without futures complexity
```

## Data Sources

| Source | Type | Cost | Best For |
|--------|------|------|----------|
| **AKShare** | REST, open-source | Free | Daily bars, fundamentals, fund flows |
| **Tushare Pro** | REST API | Free tier + paid | Broad coverage, good quality daily data |
| **East Money (EM)** | Web scraping / API | Free | Real-time quotes, sector data, money flow |
| **CTP** (via vnpy) | Real-time stream | Broker account | Futures tick data |
| **XTP/Pegasus** (via vnpy) | Real-time stream | Broker account | Stock tick/L2 data |
| **Wind/iFind** | Terminal API | Expensive | Institutional-grade (defer to later) |

## Build Phases

### Phase 1 — Data Foundation
- Install vnpy core + AKShare
- Build data pipeline: AKShare → normalize → TimescaleDB
- Schema: `daily_bars`, `tick_data`, `fundamentals`, `money_flow`
- Cover: all A-shares daily bars, sector/industry mappings

### Phase 2 — Factor Research with Qlib
- Set up Qlib with local data (bridge DB → Qlib format)
- Build factor library: momentum, mean-reversion, money flow, limit-up/down signals
- Backtest factors with Qlib's `qrun`, evaluate with IC/IR metrics

### Phase 3 — Strategy Engine (custom)
- Event-driven core (can wrap vnpy's EventEngine or build lightweight)
- Strategy plugin interface:
  ```python
  class Strategy(ABC):
      def on_init(self, context): ...
      def on_bar(self, bar: BarData): ...
      def on_tick(self, tick: TickData): ...
      def on_order(self, order: OrderData): ...
      def on_trade(self, trade: TradeData): ...
  ```
- Implement 2–3 starter strategies (sector rotation, T+0 ETF intraday, momentum)

### Phase 4 — Risk Manager (China-specific)
- T+1 enforcement: track `today_bought` positions, block sell
- Price limit filter: reject orders near ±10%/±20% limits
- Position limits, daily loss cap, kill switch
- Lunch break handling: pause strategies 11:30–13:00

### Phase 5 — Execution + Paper Trading
- Connect vnpy CTP gateway (futures) or XTP (stocks) in sandbox mode
- Order lifecycle tracking, fill reconciliation
- Paper trade 2–4 weeks with real market data

### Phase 6 — Live + Monitoring
- Scheduler with China trading hours:
  ```
  09:00  pre-market prep (fetch universe, validate data)
  09:30  activate strategies
  11:30  pause (lunch)
  13:00  resume
  14:50  pre-close logic
  15:05  reconcile, compute P&L, generate report
  18:00  EOD batch: download daily bars, update factors
  21:00  night session (futures only, if applicable)
  ```
- Grafana dashboards: P&L curve, exposure, drawdown, order log

## Project Structure

```
Qynt/
├── qynt/
│   ├── core/           # event engine, base classes, config
│   ├── data/           # ingest, normalize, store (AKShare, Tushare, vnpy feeds)
│   ├── factors/        # factor library, Qlib bridge
│   ├── strategy/       # strategy plugins
│   ├── risk/           # pre-trade checks, T+1 rules, circuit breakers
│   ├── execution/      # broker adapters (wrapping vnpy gateways)
│   ├── portfolio/      # positions, P&L, reconciliation
│   ├── backtest/       # backtesting engine
│   ├── scheduler/      # APScheduler with China trading calendar
│   └── monitor/        # logging, metrics export
├── configs/            # YAML configs (strategies, risk limits, data sources)
├── reports/            # daily reports output
├── tests/
└── pyproject.toml
```
