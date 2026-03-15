"""Tests for data validation rules."""

from datetime import date

import pytest

from qynt.data.validators import DailyBar, check_price_limit, validate_bars


class TestDailyBar:
    def test_valid_bar(self) -> None:
        bar = DailyBar(
            symbol="000001",
            trade_date=date(2026, 3, 14),
            open=15.50,
            high=16.00,
            low=15.20,
            close=15.80,
            volume=1000000,
            amount=15800000.0,
        )
        assert bar.symbol == "000001"
        assert bar.close == 15.80

    def test_ohlc_high_less_than_low(self) -> None:
        with pytest.raises(ValueError, match="low .* > high"):
            DailyBar(
                symbol="000001",
                trade_date=date(2026, 3, 14),
                open=15.50,
                high=14.00,
                low=16.00,
                close=15.00,
                volume=1000000,
                amount=15000000.0,
            )

    def test_open_outside_range(self) -> None:
        with pytest.raises(ValueError, match="open .* outside"):
            DailyBar(
                symbol="000001",
                trade_date=date(2026, 3, 14),
                open=17.00,
                high=16.00,
                low=15.00,
                close=15.50,
                volume=1000000,
                amount=15500000.0,
            )

    def test_close_outside_range(self) -> None:
        with pytest.raises(ValueError, match="close .* outside"):
            DailyBar(
                symbol="000001",
                trade_date=date(2026, 3, 14),
                open=15.50,
                high=16.00,
                low=15.00,
                close=17.00,
                volume=1000000,
                amount=17000000.0,
            )

    def test_negative_price(self) -> None:
        with pytest.raises(ValueError, match="must be positive"):
            DailyBar(
                symbol="000001",
                trade_date=date(2026, 3, 14),
                open=-1.0,
                high=16.00,
                low=-1.0,
                close=15.50,
                volume=1000000,
                amount=15500000.0,
            )

    def test_zero_price(self) -> None:
        with pytest.raises(ValueError, match="must be positive"):
            DailyBar(
                symbol="000001",
                trade_date=date(2026, 3, 14),
                open=0.0,
                high=16.00,
                low=0.0,
                close=15.50,
                volume=1000000,
                amount=15500000.0,
            )

    def test_negative_volume(self) -> None:
        with pytest.raises(ValueError, match="volume must be non-negative"):
            DailyBar(
                symbol="000001",
                trade_date=date(2026, 3, 14),
                open=15.50,
                high=16.00,
                low=15.00,
                close=15.50,
                volume=-100,
                amount=15500000.0,
            )

    def test_zero_volume_allowed(self) -> None:
        """Zero volume is valid (stock suspended)."""
        bar = DailyBar(
            symbol="000001",
            trade_date=date(2026, 3, 14),
            open=15.50,
            high=15.50,
            low=15.50,
            close=15.50,
            volume=0,
            amount=0.0,
        )
        assert bar.volume == 0


class TestPriceLimits:
    def test_within_main_board_limit(self) -> None:
        assert check_price_limit(close=11.0, prev_close=10.0, board="main") is True

    def test_exceeds_main_board_limit(self) -> None:
        assert check_price_limit(close=11.2, prev_close=10.0, board="main") is False

    def test_within_chinext_limit(self) -> None:
        assert check_price_limit(close=12.0, prev_close=10.0, board="chinext") is True

    def test_exceeds_chinext_limit(self) -> None:
        assert check_price_limit(close=12.2, prev_close=10.0, board="chinext") is False

    def test_within_star_limit(self) -> None:
        assert check_price_limit(close=12.0, prev_close=10.0, board="star") is True

    def test_within_bse_limit(self) -> None:
        assert check_price_limit(close=13.0, prev_close=10.0, board="bse") is True

    def test_exceeds_bse_limit(self) -> None:
        assert check_price_limit(close=13.2, prev_close=10.0, board="bse") is False

    def test_prev_close_zero(self) -> None:
        """Can't validate without previous close."""
        assert check_price_limit(close=15.0, prev_close=0.0, board="main") is True

    def test_tolerance_boundary(self) -> None:
        """10% + 0.5% tolerance = 10.5% allowed."""
        assert check_price_limit(close=11.04, prev_close=10.0, board="main") is True
        assert check_price_limit(close=11.06, prev_close=10.0, board="main") is False


class TestValidateBars:
    def test_all_valid(self, sample_bars: list[dict]) -> None:
        valid, rejected = validate_bars(sample_bars)
        assert len(valid) == 2
        assert len(rejected) == 0

    def test_rejects_bad_bar(self, sample_bars: list[dict]) -> None:
        bad_bar = {**sample_bars[0], "high": 10.0, "low": 20.0}
        valid, rejected = validate_bars([bad_bar])
        assert len(valid) == 0
        assert len(rejected) == 1
        assert "rejection_reason" in rejected[0]

    def test_mixed_valid_and_invalid(self, sample_bars: list[dict]) -> None:
        bad_bar = {**sample_bars[0], "open": -5.0}
        valid, rejected = validate_bars(sample_bars + [bad_bar])
        assert len(valid) == 2
        assert len(rejected) == 1
