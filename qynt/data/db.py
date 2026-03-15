"""Database operations — plain functions over psycopg3 connection pool."""

from __future__ import annotations

import importlib.resources
import logging
from typing import Any

import psycopg
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from qynt.data.config import DB_URL

logger = logging.getLogger(__name__)

_pool: ConnectionPool | None = None


def get_pool() -> ConnectionPool:
    """Get or create the module-level connection pool."""
    global _pool  # noqa: PLW0603
    if _pool is None:
        _pool = ConnectionPool(
            conninfo=DB_URL,
            min_size=1,
            max_size=4,
            kwargs={"row_factory": dict_row},
        )
    return _pool


def close_pool() -> None:
    """Close the connection pool."""
    global _pool  # noqa: PLW0603
    if _pool is not None:
        _pool.close()
        _pool = None


def init_schema(conn: psycopg.Connection[Any]) -> None:
    """Apply the database schema from schema.sql."""
    schema_sql = importlib.resources.files("qynt.data").joinpath("schema.sql").read_text()
    conn.execute(schema_sql)
    conn.commit()
    logger.info("Schema initialized successfully")


def upsert_daily_bars(conn: psycopg.Connection[Any], bars: list[dict[str, Any]]) -> int:
    """Upsert daily bar records. Returns number of rows affected."""
    if not bars:
        return 0
    sql = """
        INSERT INTO daily_bars (symbol, trade_date, open, high, low, close,
                                volume, amount, turnover, adj_factor, updated_at)
        VALUES (%(symbol)s, %(trade_date)s, %(open)s, %(high)s, %(low)s, %(close)s,
                %(volume)s, %(amount)s, %(turnover)s, %(adj_factor)s, NOW())
        ON CONFLICT (symbol, trade_date) DO UPDATE SET
            open = EXCLUDED.open,
            high = EXCLUDED.high,
            low = EXCLUDED.low,
            close = EXCLUDED.close,
            volume = EXCLUDED.volume,
            amount = EXCLUDED.amount,
            turnover = EXCLUDED.turnover,
            adj_factor = EXCLUDED.adj_factor,
            updated_at = NOW()
    """
    with conn.cursor() as cur:
        cur.executemany(sql, bars)
    conn.commit()
    return len(bars)


def upsert_money_flow(conn: psycopg.Connection[Any], flows: list[dict[str, Any]]) -> int:
    """Upsert money flow records. Returns number of rows affected."""
    if not flows:
        return 0
    sql = """
        INSERT INTO money_flow (symbol, trade_date, main_net_inflow, sm_net_inflow,
                                md_net_inflow, lg_net_inflow, xl_net_inflow)
        VALUES (%(symbol)s, %(trade_date)s, %(main_net_inflow)s, %(sm_net_inflow)s,
                %(md_net_inflow)s, %(lg_net_inflow)s, %(xl_net_inflow)s)
        ON CONFLICT (symbol, trade_date) DO UPDATE SET
            main_net_inflow = EXCLUDED.main_net_inflow,
            sm_net_inflow = EXCLUDED.sm_net_inflow,
            md_net_inflow = EXCLUDED.md_net_inflow,
            lg_net_inflow = EXCLUDED.lg_net_inflow,
            xl_net_inflow = EXCLUDED.xl_net_inflow
    """
    with conn.cursor() as cur:
        cur.executemany(sql, flows)
    conn.commit()
    return len(flows)


def upsert_stock_info(conn: psycopg.Connection[Any], stocks: list[dict[str, Any]]) -> int:
    """Upsert stock info records. Returns number of rows affected."""
    if not stocks:
        return 0
    sql = """
        INSERT INTO stock_info (symbol, name, exchange, board, industry,
                                list_date, delist_date, is_active, updated_at)
        VALUES (%(symbol)s, %(name)s, %(exchange)s, %(board)s, %(industry)s,
                %(list_date)s, %(delist_date)s, %(is_active)s, NOW())
        ON CONFLICT (symbol) DO UPDATE SET
            name = EXCLUDED.name,
            exchange = EXCLUDED.exchange,
            board = EXCLUDED.board,
            industry = EXCLUDED.industry,
            list_date = EXCLUDED.list_date,
            delist_date = EXCLUDED.delist_date,
            is_active = EXCLUDED.is_active,
            updated_at = NOW()
    """
    with conn.cursor() as cur:
        cur.executemany(sql, stocks)
    conn.commit()
    return len(stocks)


def upsert_industry_mapping(
    conn: psycopg.Connection[Any], mappings: list[dict[str, Any]]
) -> int:
    """Upsert industry mapping records. Returns number of rows affected."""
    if not mappings:
        return 0
    sql = """
        INSERT INTO industry_mapping (symbol, industry_name, source, updated_at)
        VALUES (%(symbol)s, %(industry_name)s, %(source)s, NOW())
        ON CONFLICT (symbol, source) DO UPDATE SET
            industry_name = EXCLUDED.industry_name,
            updated_at = NOW()
    """
    with conn.cursor() as cur:
        cur.executemany(sql, mappings)
    conn.commit()
    return len(mappings)


def get_latest_trade_date(conn: psycopg.Connection[Any], symbol: str) -> str | None:
    """Get the most recent trade_date for a symbol in daily_bars."""
    row = conn.execute(
        "SELECT MAX(trade_date) AS latest FROM daily_bars WHERE symbol = %s",
        (symbol,),
    ).fetchone()
    if row and row["latest"]:
        return str(row["latest"])
    return None
