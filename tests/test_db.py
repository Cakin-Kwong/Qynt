"""Tests for database operations.

Integration tests require Docker (TimescaleDB via testcontainers).
Run with: pytest -m integration
"""

from __future__ import annotations

from datetime import date
from unittest.mock import MagicMock

from qynt.data.db import (
    upsert_daily_bars,
    upsert_industry_mapping,
    upsert_money_flow,
    upsert_stock_info,
)


class TestUpsertFunctions:
    """Unit tests using mocked connection."""

    def test_upsert_daily_bars_empty(self) -> None:
        mock_conn = MagicMock()
        result = upsert_daily_bars(mock_conn, [])
        assert result == 0
        mock_conn.cursor.assert_not_called()

    def test_upsert_daily_bars_calls_executemany(self, sample_bars: list[dict]) -> None:
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value.__enter__ = MagicMock(return_value=mock_cursor)
        mock_conn.cursor.return_value.__exit__ = MagicMock(return_value=False)

        result = upsert_daily_bars(mock_conn, sample_bars)
        assert result == 2
        mock_cursor.executemany.assert_called_once()
        mock_conn.commit.assert_called_once()

    def test_upsert_money_flow_empty(self) -> None:
        mock_conn = MagicMock()
        result = upsert_money_flow(mock_conn, [])
        assert result == 0

    def test_upsert_stock_info_empty(self) -> None:
        mock_conn = MagicMock()
        result = upsert_stock_info(mock_conn, [])
        assert result == 0

    def test_upsert_industry_mapping_empty(self) -> None:
        mock_conn = MagicMock()
        result = upsert_industry_mapping(mock_conn, [])
        assert result == 0

    def test_upsert_stock_info_calls_executemany(self) -> None:
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value.__enter__ = MagicMock(return_value=mock_cursor)
        mock_conn.cursor.return_value.__exit__ = MagicMock(return_value=False)

        stocks = [
            {
                "symbol": "000001",
                "name": "平安银行",
                "exchange": "SZ",
                "board": "main",
                "industry": "银行",
                "list_date": date(1991, 4, 3),
                "delist_date": None,
                "is_active": True,
            }
        ]
        result = upsert_stock_info(mock_conn, stocks)
        assert result == 1
        mock_cursor.executemany.assert_called_once()
