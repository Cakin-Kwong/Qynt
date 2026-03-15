"""Shared test fixtures."""

from __future__ import annotations

from datetime import date

import pytest


@pytest.fixture
def sample_bars() -> list[dict]:
    """Valid daily bar records for testing."""
    return [
        {
            "symbol": "000001",
            "trade_date": date(2026, 3, 13),
            "open": 15.50,
            "high": 16.00,
            "low": 15.20,
            "close": 15.80,
            "volume": 1000000,
            "amount": 15800000.0,
            "turnover": 2.5,
            "adj_factor": 1.0,
        },
        {
            "symbol": "000001",
            "trade_date": date(2026, 3, 14),
            "open": 15.80,
            "high": 16.20,
            "low": 15.60,
            "close": 16.10,
            "volume": 1200000,
            "amount": 19320000.0,
            "turnover": 3.0,
            "adj_factor": 1.0,
        },
    ]


@pytest.fixture
def sample_stock_info() -> dict[str, str]:
    """Symbol to board mapping for validation."""
    return {
        "000001": "main",
        "300001": "chinext",
        "688001": "star",
        "830001": "bse",
    }
