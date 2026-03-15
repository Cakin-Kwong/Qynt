"""A-share data validation rules."""

from __future__ import annotations

import logging
from datetime import date
from typing import Any

from pydantic import BaseModel, model_validator

from qynt.data.config import (
    PRICE_LIMIT_BSE,
    PRICE_LIMIT_CHINEXT,
    PRICE_LIMIT_MAIN,
    PRICE_LIMIT_STAR,
    PRICE_LIMIT_TOLERANCE,
)

logger = logging.getLogger(__name__)


class DailyBar(BaseModel):
    """Validated daily bar record with A-share constraints."""

    symbol: str
    trade_date: date
    open: float
    high: float
    low: float
    close: float
    volume: int
    amount: float
    turnover: float = 0.0
    adj_factor: float = 1.0

    @model_validator(mode="after")
    def check_ohlc_consistency(self) -> "DailyBar":
        """Verify OHLC relationships: low <= open,close <= high."""
        if self.low > self.high:
            raise ValueError(f"low ({self.low}) > high ({self.high})")
        if self.open < self.low or self.open > self.high:
            raise ValueError(
                f"open ({self.open}) outside [low={self.low}, high={self.high}]"
            )
        if self.close < self.low or self.close > self.high:
            raise ValueError(
                f"close ({self.close}) outside [low={self.low}, high={self.high}]"
            )
        return self

    @model_validator(mode="after")
    def check_positive_values(self) -> "DailyBar":
        """Reject zero or negative prices."""
        for field in ("open", "high", "low", "close"):
            val = getattr(self, field)
            if val <= 0:
                raise ValueError(f"{field} must be positive, got {val}")
        if self.volume < 0:
            raise ValueError(f"volume must be non-negative, got {self.volume}")
        return self


def get_price_limit(board: str) -> float:
    """Get the daily price limit percentage for a board type."""
    limits = {
        "main": PRICE_LIMIT_MAIN,
        "chinext": PRICE_LIMIT_CHINEXT,
        "star": PRICE_LIMIT_STAR,
        "bse": PRICE_LIMIT_BSE,
    }
    return limits.get(board, PRICE_LIMIT_MAIN)


def check_price_limit(
    close: float, prev_close: float, board: str = "main"
) -> bool:
    """Check if daily price change exceeds the board's limit.

    Returns True if price is within limits, False if it exceeds.
    """
    if prev_close <= 0:
        return True  # Can't validate without a valid previous close
    limit = get_price_limit(board) + PRICE_LIMIT_TOLERANCE
    change = abs(close - prev_close) / prev_close
    return change <= limit


def validate_bars(
    bars: list[dict[str, Any]],
    stock_info: dict[str, str] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Validate a list of bar dicts.

    Args:
        bars: Raw bar records as dicts.
        stock_info: Optional mapping of symbol -> board type for price limit checks.

    Returns:
        Tuple of (valid_bars, rejected_bars).
    """
    valid = []
    rejected = []
    prev_close: dict[str, float] = {}

    for bar in bars:
        try:
            validated = DailyBar(**bar)
            symbol = validated.symbol

            # Check price limits if we have previous close and board info
            if symbol in prev_close and stock_info:
                board = stock_info.get(symbol, "main")
                if not check_price_limit(validated.close, prev_close[symbol], board):
                    logger.warning(
                        "Price limit exceeded for %s on %s: close=%.2f, prev=%.2f, board=%s",
                        symbol,
                        validated.trade_date,
                        validated.close,
                        prev_close[symbol],
                        board,
                    )
                    # Flag but don't reject — price limit hits are valid data points

            prev_close[symbol] = validated.close
            valid.append(bar)

        except Exception as exc:
            logger.warning("Rejected bar: %s — %s", bar.get("symbol", "?"), exc)
            rejected.append({**bar, "rejection_reason": str(exc)})

    logger.info("Validated %d bars: %d valid, %d rejected", len(bars), len(valid), len(rejected))
    return valid, rejected
