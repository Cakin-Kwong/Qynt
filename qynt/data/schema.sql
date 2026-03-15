-- Qynt Data Schema — TimescaleDB
-- Run: docker compose exec -T timescaledb psql -U qynt -d qynt < qynt/data/schema.sql

CREATE EXTENSION IF NOT EXISTS timescaledb;

-- Stock reference information
CREATE TABLE IF NOT EXISTS stock_info (
    symbol      VARCHAR(10) PRIMARY KEY,
    name        VARCHAR(50),
    exchange    VARCHAR(10),   -- 'SH', 'SZ', 'BJ'
    board       VARCHAR(20),   -- 'main', 'chinext', 'star', 'bse'
    industry    VARCHAR(50),
    list_date   DATE,
    delist_date DATE,
    is_active   BOOLEAN DEFAULT TRUE,
    updated_at  TIMESTAMPTZ DEFAULT NOW()
);

-- Daily OHLCV bars (hypertable)
CREATE TABLE IF NOT EXISTS daily_bars (
    symbol      VARCHAR(10) NOT NULL,
    trade_date  DATE NOT NULL,
    open        NUMERIC(10,4),
    high        NUMERIC(10,4),
    low         NUMERIC(10,4),
    close       NUMERIC(10,4),
    volume      BIGINT,
    amount      NUMERIC(18,4),
    turnover    NUMERIC(8,4),
    adj_factor  NUMERIC(10,6) DEFAULT 1.0,
    created_at  TIMESTAMPTZ DEFAULT NOW(),
    updated_at  TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (symbol, trade_date)
);

SELECT create_hypertable('daily_bars', 'trade_date',
    chunk_time_interval => INTERVAL '1 month',
    if_not_exists => TRUE
);

ALTER TABLE daily_bars SET (
    timescaledb.compress,
    timescaledb.compress_segmentby = 'symbol',
    timescaledb.compress_orderby = 'trade_date DESC'
);

SELECT add_compression_policy('daily_bars', INTERVAL '30 days',
    if_not_exists => TRUE
);

-- Money flow data (hypertable)
CREATE TABLE IF NOT EXISTS money_flow (
    symbol          VARCHAR(10) NOT NULL,
    trade_date      DATE NOT NULL,
    main_net_inflow NUMERIC(18,4),
    sm_net_inflow   NUMERIC(18,4),
    md_net_inflow   NUMERIC(18,4),
    lg_net_inflow   NUMERIC(18,4),
    xl_net_inflow   NUMERIC(18,4),
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (symbol, trade_date)
);

SELECT create_hypertable('money_flow', 'trade_date',
    chunk_time_interval => INTERVAL '1 month',
    if_not_exists => TRUE
);

-- Industry mappings (current snapshot per source)
CREATE TABLE IF NOT EXISTS industry_mapping (
    symbol         VARCHAR(10) NOT NULL,
    industry_name  VARCHAR(50) NOT NULL,
    source         VARCHAR(20) NOT NULL DEFAULT 'eastmoney',
    updated_at     TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (symbol, source)
);

-- Indexes for common query patterns
CREATE INDEX IF NOT EXISTS idx_daily_bars_symbol ON daily_bars (symbol, trade_date DESC);
CREATE INDEX IF NOT EXISTS idx_money_flow_symbol ON money_flow (symbol, trade_date DESC);
CREATE INDEX IF NOT EXISTS idx_stock_info_board ON stock_info (board);
CREATE INDEX IF NOT EXISTS idx_stock_info_industry ON stock_info (industry);
CREATE INDEX IF NOT EXISTS idx_industry_mapping_industry ON industry_mapping (industry_name);
