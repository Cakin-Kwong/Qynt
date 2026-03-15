"""Tests for AKShare fetcher wrappers with mocked responses."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from qynt.data.fetchers import (
    fetch_daily_bars,
    fetch_stock_list,
    normalize_daily_bars,
    normalize_money_flow,
)


@pytest.fixture
def mock_stock_list_df() -> pd.DataFrame:
    return pd.DataFrame({
        "code": ["000001", "600519", "300750"],
        "name": ["平安银行", "贵州茅台", "宁德时代"],
    })


@pytest.fixture
def mock_daily_bars_df() -> pd.DataFrame:
    return pd.DataFrame({
        "日期": ["2026-03-13", "2026-03-14"],
        "开盘": [15.50, 15.80],
        "收盘": [15.80, 16.10],
        "最高": [16.00, 16.20],
        "最低": [15.20, 15.60],
        "成交量": [1000000, 1200000],
        "成交额": [15800000.0, 19320000.0],
        "振幅": [5.13, 3.80],
        "涨跌幅": [1.94, 1.90],
        "涨跌额": [0.30, 0.30],
        "换手率": [2.5, 3.0],
    })


@pytest.fixture
def mock_money_flow_df() -> pd.DataFrame:
    return pd.DataFrame({
        "日期": ["2026-03-13", "2026-03-14"],
        "主力净流入-净额": [5000000.0, -3000000.0],
        "小单净流入-净额": [-1000000.0, 500000.0],
        "中单净流入-净额": [-2000000.0, 1000000.0],
        "大单净流入-净额": [3000000.0, -2000000.0],
        "超大单净流入-净额": [2000000.0, -1000000.0],
    })


class TestFetchStockList:
    @patch("qynt.data.fetchers.ak.stock_info_a_code_name")
    @patch("qynt.data.fetchers.time.sleep")
    def test_returns_dataframe(
        self, mock_sleep: MagicMock, mock_ak: MagicMock, mock_stock_list_df: pd.DataFrame
    ) -> None:
        mock_ak.return_value = mock_stock_list_df
        result = fetch_stock_list()
        assert len(result) == 3
        assert "code" in result.columns
        mock_ak.assert_called_once()

    @patch("qynt.data.fetchers.ak.stock_info_a_code_name")
    @patch("qynt.data.fetchers.time.sleep")
    def test_retry_on_failure(
        self, mock_sleep: MagicMock, mock_ak: MagicMock, mock_stock_list_df: pd.DataFrame
    ) -> None:
        mock_ak.side_effect = [ConnectionError("timeout"), mock_stock_list_df]
        result = fetch_stock_list()
        assert len(result) == 3
        assert mock_ak.call_count == 2


class TestFetchDailyBars:
    @patch("qynt.data.fetchers.ak.stock_zh_a_hist")
    @patch("qynt.data.fetchers.time.sleep")
    def test_returns_dataframe(
        self, mock_sleep: MagicMock, mock_ak: MagicMock, mock_daily_bars_df: pd.DataFrame
    ) -> None:
        mock_ak.return_value = mock_daily_bars_df
        result = fetch_daily_bars("000001", "20260313", "20260314")
        assert len(result) == 2
        mock_ak.assert_called_once_with(
            symbol="000001",
            period="daily",
            start_date="20260313",
            end_date="20260314",
            adjust="hfq",
        )


class TestNormalizeDailyBars:
    def test_normalizes_columns(self, mock_daily_bars_df: pd.DataFrame) -> None:
        records = normalize_daily_bars(mock_daily_bars_df, "000001")
        assert len(records) == 2
        rec = records[0]
        assert rec["symbol"] == "000001"
        assert rec["trade_date"] == "2026-03-13"
        assert rec["open"] == 15.50
        assert rec["close"] == 15.80
        assert rec["high"] == 16.00
        assert rec["low"] == 15.20
        assert rec["volume"] == 1000000
        assert rec["turnover"] == 2.5

    def test_empty_dataframe(self) -> None:
        records = normalize_daily_bars(pd.DataFrame(), "000001")
        assert records == []


class TestNormalizeMoneyFlow:
    def test_normalizes_columns(self, mock_money_flow_df: pd.DataFrame) -> None:
        records = normalize_money_flow(mock_money_flow_df, "000001")
        assert len(records) == 2
        rec = records[0]
        assert rec["symbol"] == "000001"
        assert rec["main_net_inflow"] == 5000000.0
        assert rec["sm_net_inflow"] == -1000000.0

    def test_empty_dataframe(self) -> None:
        records = normalize_money_flow(pd.DataFrame(), "000001")
        assert records == []
