"""AKShare data fetchers with rate limiting and stdlib retry."""

from __future__ import annotations

import logging
import time
from typing import Any

import akshare as ak
import pandas as pd

from qynt.data.config import AKSHARE_MAX_RETRIES, AKSHARE_RATE_LIMIT, AKSHARE_RETRY_BACKOFF

logger = logging.getLogger(__name__)


def _retry_call(func: Any, *args: Any, **kwargs: Any) -> Any:
    """Call func with retry logic and rate limiting."""
    time.sleep(AKSHARE_RATE_LIMIT)
    last_exc: Exception | None = None
    for attempt in range(AKSHARE_MAX_RETRIES):
        try:
            return func(*args, **kwargs)
        except Exception as exc:
            last_exc = exc
            wait = AKSHARE_RETRY_BACKOFF ** attempt
            logger.warning(
                "Attempt %d/%d failed for %s: %s. Retrying in %.1fs",
                attempt + 1,
                AKSHARE_MAX_RETRIES,
                getattr(func, "__name__", repr(func)),
                exc,
                wait,
            )
            time.sleep(wait)
    raise last_exc  # type: ignore[misc]


def fetch_stock_list() -> pd.DataFrame:
    """Fetch the full A-share stock list.

    Returns DataFrame with columns: code, name (at minimum).
    """
    df = _retry_call(ak.stock_info_a_code_name)
    logger.info("Fetched %d stocks from A-share list", len(df))
    return df


def fetch_daily_bars(
    symbol: str,
    start_date: str,
    end_date: str,
    adjust: str = "hfq",
) -> pd.DataFrame:
    """Fetch daily OHLCV bars for a single symbol.

    Args:
        symbol: Stock code (e.g., '000001')
        start_date: Start date in YYYYMMDD format
        end_date: End date in YYYYMMDD format
        adjust: Price adjustment ('qfq'=forward, 'hfq'=backward, ''=none)

    Returns DataFrame with columns: 日期, 开盘, 收盘, 最高, 最低,
    成交量, 成交额, 振幅, 涨跌幅, 涨跌额, 换手率
    """
    df = _retry_call(
        ak.stock_zh_a_hist,
        symbol=symbol,
        period="daily",
        start_date=start_date,
        end_date=end_date,
        adjust=adjust,
    )
    logger.debug("Fetched %d bars for %s (%s to %s)", len(df), symbol, start_date, end_date)
    return df


def normalize_daily_bars(df: pd.DataFrame, symbol: str) -> list[dict[str, Any]]:
    """Convert AKShare daily bars DataFrame to list of dicts for DB upsert.

    Maps Chinese column names to English schema columns.
    """
    if df.empty:
        return []

    column_map = {
        "日期": "trade_date",
        "开盘": "open",
        "最高": "high",
        "最低": "low",
        "收盘": "close",
        "成交量": "volume",
        "成交额": "amount",
        "换手率": "turnover",
    }

    records = []
    for _, row in df.iterrows():
        record: dict[str, Any] = {"symbol": symbol}
        for cn_col, en_col in column_map.items():
            if cn_col in row.index:
                record[en_col] = row[cn_col]
        record.setdefault("turnover", 0.0)
        record.setdefault("adj_factor", 1.0)
        records.append(record)

    return records


def fetch_industry_mappings() -> pd.DataFrame:
    """Fetch industry board constituents from East Money.

    Returns DataFrame with columns: symbol, industry_name.
    """
    # Get list of all industry boards
    boards = _retry_call(ak.stock_board_industry_name_em)
    logger.info("Fetched %d industry boards", len(boards))

    all_mappings = []
    for _, board_row in boards.iterrows():
        board_name = board_row["板块名称"]
        try:
            time.sleep(AKSHARE_RATE_LIMIT)
            cons = ak.stock_board_industry_cons_em(symbol=board_name)
            for _, stock in cons.iterrows():
                all_mappings.append({
                    "symbol": stock["代码"],
                    "industry_name": board_name,
                    "source": "eastmoney",
                })
        except Exception:
            logger.warning("Failed to fetch constituents for board: %s", board_name)
            continue

    logger.info("Fetched %d industry mappings", len(all_mappings))
    return pd.DataFrame(all_mappings)


def fetch_money_flow(symbol: str) -> pd.DataFrame:
    """Fetch individual stock money flow data.

    Returns DataFrame with date and flow columns.
    """
    market = "sh" if symbol.startswith("6") else "sz"
    df = _retry_call(ak.stock_individual_fund_flow, stock=symbol, market=market)
    logger.debug("Fetched %d money flow records for %s", len(df), symbol)
    return df


def normalize_money_flow(df: pd.DataFrame, symbol: str) -> list[dict[str, Any]]:
    """Convert AKShare money flow DataFrame to list of dicts for DB upsert."""
    if df.empty:
        return []

    column_map = {
        "日期": "trade_date",
        "主力净流入-净额": "main_net_inflow",
        "小单净流入-净额": "sm_net_inflow",
        "中单净流入-净额": "md_net_inflow",
        "大单净流入-净额": "lg_net_inflow",
        "超大单净流入-净额": "xl_net_inflow",
    }

    records = []
    for _, row in df.iterrows():
        record: dict[str, Any] = {"symbol": symbol}
        for cn_col, en_col in column_map.items():
            if cn_col in row.index:
                record[en_col] = row[cn_col]
        records.append(record)

    return records
