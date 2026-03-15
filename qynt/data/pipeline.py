"""Data pipeline orchestrator: fetch → validate → store."""

from __future__ import annotations

import logging
from datetime import date, timedelta
from typing import Any

from psycopg_pool import ConnectionPool

from qynt.data.config import BATCH_COMMIT_SIZE
from qynt.data.db import (
    init_schema,
    upsert_daily_bars,
    upsert_industry_mapping,
    upsert_stock_info,
)
from qynt.data.fetchers import (
    fetch_daily_bars,
    fetch_industry_mappings,
    fetch_stock_list,
    normalize_daily_bars,
)
from qynt.data.validators import validate_bars

logger = logging.getLogger(__name__)


def _classify_board(symbol: str) -> str:
    """Classify stock board based on symbol prefix."""
    if symbol.startswith("300"):
        return "chinext"
    if symbol.startswith("688"):
        return "star"
    if symbol.startswith(("8", "4")):
        return "bse"
    return "main"


def _classify_exchange(symbol: str) -> str:
    """Classify exchange based on symbol prefix."""
    if symbol.startswith("6"):
        return "SH"
    if symbol.startswith(("0", "3")):
        return "SZ"
    return "BJ"


def _build_stock_info(stocks_df: Any) -> list[dict[str, Any]]:
    """Convert stock list DataFrame to list of dicts."""
    records = []
    for _, row in stocks_df.iterrows():
        code = str(row.get("code", ""))
        records.append({
            "symbol": code,
            "name": row.get("name", ""),
            "exchange": _classify_exchange(code),
            "board": _classify_board(code),
            "industry": None,
            "list_date": None,
            "delist_date": None,
            "is_active": True,
        })
    return records


def run_full_pipeline(
    pool: ConnectionPool, symbols: list[str] | None = None
) -> None:
    """Full backfill: fetch all history for all A-share stocks."""
    with pool.connection() as conn:
        init_schema(conn)

    # Step 1: Refresh stock list
    logger.info("Step 1: Fetching stock list...")
    stocks_df = fetch_stock_list()
    stock_records = _build_stock_info(stocks_df)
    stock_info_map = {s["symbol"]: s["board"] for s in stock_records}

    with pool.connection() as conn:
        upsert_stock_info(conn, stock_records)
    logger.info("Stored %d stock records", len(stock_records))

    # Step 2: Fetch industry mappings
    logger.info("Step 2: Fetching industry mappings...")
    try:
        mappings_df = fetch_industry_mappings()
        with pool.connection() as conn:
            upsert_industry_mapping(conn, mappings_df.to_dict("records"))
        logger.info("Stored %d industry mappings", len(mappings_df))
    except Exception:
        logger.warning("Failed to fetch industry mappings, continuing...")

    # Step 3: Fetch daily bars
    target_symbols = symbols if symbols else [s["symbol"] for s in stock_records]
    logger.info("Step 3: Fetching daily bars for %d stocks...", len(target_symbols))
    end = date.today().strftime("%Y%m%d")
    _fetch_bars_for_symbols(pool, target_symbols, "19900101", end, stock_info_map)


def run_incremental(
    pool: ConnectionPool, target_date: date, symbols: list[str] | None = None
) -> None:
    """Incremental update: fetch bars for a specific date."""
    with pool.connection() as conn:
        init_schema(conn)

    # Step 1: Refresh stock list
    logger.info("Step 1: Fetching stock list...")
    stocks_df = fetch_stock_list()
    stock_records = _build_stock_info(stocks_df)
    stock_info_map = {s["symbol"]: s["board"] for s in stock_records}

    with pool.connection() as conn:
        upsert_stock_info(conn, stock_records)

    # Step 2: Fetch daily bars for target date
    date_str = target_date.strftime("%Y%m%d")
    target_symbols = symbols if symbols else [s["symbol"] for s in stock_records]
    logger.info("Step 2: Fetching daily bars for %s...", target_date)
    _fetch_bars_for_symbols(pool, target_symbols, date_str, date_str, stock_info_map)


def _last_trading_day() -> date:
    """Find the most recent trading day (skip weekends)."""
    d = date.today() - timedelta(days=1)
    while d.weekday() >= 5:  # 5=Saturday, 6=Sunday
        d -= timedelta(days=1)
    return d


def run_incremental_auto(
    pool: ConnectionPool, symbols: list[str] | None = None
) -> None:
    """Incremental from last ingested date to last trading day."""
    target = _last_trading_day()
    run_incremental(pool, target, symbols=symbols)


def _fetch_bars_for_symbols(
    pool: ConnectionPool,
    symbols: list[str],
    start_date: str,
    end_date: str,
    stock_info_map: dict[str, str],
) -> None:
    """Fetch and store daily bars for a list of symbols."""
    total = len(symbols)
    success = 0
    failed = 0

    for i, symbol in enumerate(symbols, 1):
        try:
            df = fetch_daily_bars(symbol, start_date, end_date)
            bars = normalize_daily_bars(df, symbol)
            valid, rejected = validate_bars(bars, stock_info_map)

            if valid:
                with pool.connection() as conn:
                    upsert_daily_bars(conn, valid)

            if rejected:
                logger.warning("Rejected %d bars for %s", len(rejected), symbol)

            success += 1
        except Exception as exc:
            logger.error("Failed to process %s: %s", symbol, exc)
            failed += 1

        if i % BATCH_COMMIT_SIZE == 0:
            logger.info("Progress: %d/%d (success=%d, failed=%d)", i, total, success, failed)

    logger.info(
        "Pipeline complete: %d/%d symbols processed (success=%d, failed=%d)",
        success + failed,
        total,
        success,
        failed,
    )
