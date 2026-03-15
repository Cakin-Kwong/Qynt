"""Tests for the data pipeline orchestrator."""

from __future__ import annotations

from datetime import date
from unittest.mock import MagicMock, patch

import pandas as pd

from qynt.data.pipeline import _build_stock_info, _classify_board


class TestClassifyBoard:
    def test_main_board_sh(self) -> None:
        assert _classify_board("600519") == "main"

    def test_main_board_sz(self) -> None:
        assert _classify_board("000001") == "main"

    def test_chinext(self) -> None:
        assert _classify_board("300750") == "chinext"

    def test_star(self) -> None:
        assert _classify_board("688001") == "star"

    def test_bse(self) -> None:
        assert _classify_board("830001") == "bse"

    def test_bse_4_prefix(self) -> None:
        assert _classify_board("430047") == "bse"


class TestBuildStockInfo:
    def test_builds_records(self) -> None:
        df = pd.DataFrame({
            "code": ["000001", "600519", "300750", "688001"],
            "name": ["平安银行", "贵州茅台", "宁德时代", "中芯国际"],
        })
        records = _build_stock_info(df)
        assert len(records) == 4

        # Check exchange classification
        assert records[0]["exchange"] == "SZ"
        assert records[1]["exchange"] == "SH"
        assert records[2]["exchange"] == "SZ"

        # Check board classification
        assert records[0]["board"] == "main"
        assert records[2]["board"] == "chinext"
        assert records[3]["board"] == "star"


class TestRunIncremental:
    @patch("qynt.data.pipeline.fetch_daily_bars")
    @patch("qynt.data.pipeline.fetch_stock_list")
    @patch("qynt.data.pipeline.init_schema")
    @patch("qynt.data.pipeline.upsert_stock_info")
    @patch("qynt.data.pipeline.upsert_daily_bars")
    def test_incremental_calls_pipeline(
        self,
        mock_upsert_bars: MagicMock,
        mock_upsert_stocks: MagicMock,
        mock_init: MagicMock,
        mock_fetch_list: MagicMock,
        mock_fetch_bars: MagicMock,
    ) -> None:
        from qynt.data.pipeline import run_incremental

        mock_fetch_list.return_value = pd.DataFrame({
            "code": ["000001"],
            "name": ["平安银行"],
        })
        mock_fetch_bars.return_value = pd.DataFrame({
            "日期": ["2026-03-14"],
            "开盘": [15.80],
            "收盘": [16.10],
            "最高": [16.20],
            "最低": [15.60],
            "成交量": [1200000],
            "成交额": [19320000.0],
            "换手率": [3.0],
        })

        mock_pool = MagicMock()
        mock_conn = MagicMock()
        mock_pool.connection.return_value.__enter__ = MagicMock(return_value=mock_conn)
        mock_pool.connection.return_value.__exit__ = MagicMock(return_value=False)

        run_incremental(mock_pool, date(2026, 3, 14))

        mock_fetch_list.assert_called_once()
        mock_fetch_bars.assert_called_once()
