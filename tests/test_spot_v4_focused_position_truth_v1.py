from __future__ import annotations

from datetime import datetime, timezone

import pytest

from spot_v4_web.focused_position_truth import build_position_truth

NOW = datetime(2026, 10, 5, 1, 12, 0, tzinfo=timezone.utc)


def _position(*, entry=100.0, entry_at="2026-10-05T01:00:00Z", quantity=2.0):
    return {
        "focused_position_id": "FP-20261005-TESTUSDT-ABCDEF1234",
        "position_type": "ACTIVE_MANUAL_POSITION",
        "symbol": "TESTUSDT",
        "status": "ACTIVE",
        "actual_entry": entry,
        "entry_at": entry_at,
        "mode": "HOLD",
        "quantity": quantity,
        "user_invalidation": 90.0,
        "user_targets": [110.0, 120.0],
        "decision_authority": "NONE_CANONICAL",
        "execution_effect": "NONE",
    }


def _market(price=104.0, *, status="FRESH", observed_at="2026-10-05T01:12:00Z"):
    return {
        "source_id": "BS_MARKET_STREAM",
        "status": status,
        "observed_at": observed_at,
        "data": {"symbol": "TESTUSDT", "price": price},
    }


def _env(interval, rows, *, status="FRESH"):
    return {
        "source_id": f"BINANCE_SPOT_KLINE_CACHE_{interval.upper()}",
        "status": status,
        "data": {
            "symbol": "TESTUSDT",
            "interval": interval,
            "candles": rows,
        },
    }


def _candle(open_at, close_at, high, low):
    return {
        "open_time_ms": int(
            datetime.fromisoformat(open_at.replace("Z", "+00:00")).timestamp() * 1000
        ),
        "close_time_ms": int(
            datetime.fromisoformat(close_at.replace("Z", "+00:00")).timestamp() * 1000
        ),
        "open": 100.0,
        "high": high,
        "low": low,
        "close": 100.0,
        "volume": 1000.0,
    }


def _full_candles():
    five = [
        _candle("2026-10-05T01:00:00Z", "2026-10-05T01:04:59.999Z", 102.0, 98.0),
        _candle("2026-10-05T01:05:00Z", "2026-10-05T01:09:59.999Z", 108.0, 95.0),
        _candle("2026-10-05T01:10:00Z", "2026-10-05T01:14:59.999Z", 105.0, 100.0),
    ]
    fifteen = [
        _candle("2026-10-05T01:00:00Z", "2026-10-05T01:14:59.999Z", 108.0, 95.0),
    ]
    one_hour = [
        _candle("2026-10-05T01:00:00Z", "2026-10-05T01:59:59.999Z", 108.0, 95.0),
    ]
    return {
        "5m": _env("5m", five),
        "15m": _env("15m", fifteen),
        "1h": _env("1h", one_hour),
    }


def test_long_position_truth_exact_formulas_from_actual_manual_entry():
    truth = build_position_truth(
        _position(),
        market_price=_market(104.0),
        candles=_full_candles(),
        historical_fuel={"data": []},
        now=NOW,
    )

    assert truth["truth_status"] == "COMPLETE"
    assert truth["entry_basis"] == "ACTUAL_MANUAL_ENTRY"
    assert truth["canonical_entry_used"] is False
    assert truth["current_price"] == pytest.approx(104.0)
    assert truth["current_return_pct"] == pytest.approx(4.0)
    assert truth["highest_price_since_entry"] == pytest.approx(108.0)
    assert truth["lowest_price_since_entry"] == pytest.approx(95.0)
    assert truth["peak_price"] == pytest.approx(108.0)
    assert truth["trough_price"] == pytest.approx(95.0)
    assert truth["mfe_pct"] == pytest.approx(8.0)
    assert truth["mae_pct"] == pytest.approx(-5.0)
    assert truth["profit_giveback_pp"] == pytest.approx(4.0)
    assert truth["unrealized_pnl_quote"] == pytest.approx(8.0)
    assert truth["position_age"]["seconds"] == pytest.approx(720.0)
    assert truth["bars_since_entry"] == {"5m": 3, "15m": 1, "1h": 1}
    assert truth["extrema_coverage"]["status"] == "FULL_FROM_ENTRY"
    assert truth["extrema_coverage"]["continuous_interval"] == "5m"


def test_peak_from_candle_does_not_fake_exact_peak_timestamp():
    truth = build_position_truth(
        _position(),
        market_price=_market(104.0),
        candles=_full_candles(),
        historical_fuel={"data": []},
        now=NOW,
    )
    assert truth["peak_price"] == pytest.approx(108.0)
    assert truth["peak_at"] is None
    assert truth["peak_source"]["kind"] == "CANDLE_HIGH"
    assert truth["peak_source"]["exact_event_time"] is False
    assert truth["peak_source"]["window_open_at"] == "2026-10-05T01:05:00Z"


def test_pre_entry_candle_is_excluded_and_coverage_is_partial():
    position = _position(entry_at="2026-10-05T01:02:00Z")
    candles = {
        "5m": _env(
            "5m",
            [
                _candle(
                    "2026-10-05T01:00:00Z",
                    "2026-10-05T01:04:59.999Z",
                    200.0,
                    1.0,
                ),
                _candle(
                    "2026-10-05T01:05:00Z",
                    "2026-10-05T01:09:59.999Z",
                    110.0,
                    90.0,
                ),
                _candle(
                    "2026-10-05T01:10:00Z",
                    "2026-10-05T01:14:59.999Z",
                    106.0,
                    99.0,
                ),
            ],
        )
    }
    truth = build_position_truth(
        position,
        market_price=_market(105.0),
        candles=candles,
        historical_fuel={"data": []},
        now=NOW,
    )

    assert truth["highest_price_since_entry"] == pytest.approx(110.0)
    assert truth["lowest_price_since_entry"] == pytest.approx(90.0)
    assert truth["mfe_pct"] == pytest.approx(10.0)
    assert truth["mae_pct"] == pytest.approx(-10.0)
    assert truth["extrema_coverage"]["status"] == "PARTIAL"
    assert truth["extrema_coverage"]["entry_gap_seconds"] == pytest.approx(180.0)
    assert truth["truth_reason"] == "EXTREMA_COVERAGE_PARTIAL"


def test_stale_current_price_does_not_create_current_return():
    truth = build_position_truth(
        _position(),
        market_price=_market(
            104.0,
            status="STALE",
            observed_at="2026-10-05T01:10:00Z",
        ),
        candles=_full_candles(),
        historical_fuel={"data": []},
        now=NOW,
    )
    assert truth["current_price"] is None
    assert truth["current_return_pct"] is None
    assert truth["profit_giveback_pp"] is None
    assert truth["unrealized_pnl_quote"] is None
    assert truth["truth_status"] == "PARTIAL"
    assert truth["truth_reason"] == "CURRENT_PRICE_NOT_FRESH"


def test_fresh_fuel_sample_can_extend_observed_peak():
    fuel = {
        "data": [
            {
                "focused_position_id": "FP-20261005-TESTUSDT-ABCDEF1234",
                "observed_at": "2026-10-05T01:07:01Z",
                "market_price_observed_at": "2026-10-05T01:07:00Z",
                "market_price": {"symbol": "TESTUSDT", "price": 120.0},
                "source_status": {"market_price": "FRESH"},
            }
        ]
    }
    truth = build_position_truth(
        _position(),
        market_price=_market(110.0),
        candles=_full_candles(),
        historical_fuel=fuel,
        now=NOW,
    )
    assert truth["peak_price"] == pytest.approx(120.0)
    assert truth["peak_at"] == "2026-10-05T01:07:00Z"
    assert truth["peak_source"]["kind"] == "FUEL_MARKET_PRICE"
    assert truth["peak_source"]["exact_event_time"] is True
    assert truth["mfe_pct"] == pytest.approx(20.0)
    assert truth["profit_giveback_pp"] == pytest.approx(10.0)
    assert truth["extrema_coverage"]["fuel_samples_used"] == 1


def test_stale_fuel_sample_is_not_used_for_extrema():
    fuel = {
        "data": [
            {
                "observed_at": "2026-10-05T01:07:00Z",
                "market_price_observed_at": "2026-10-05T01:06:59Z",
                "market_price": {"price": 500.0},
                "source_status": {"market_price": "STALE"},
            }
        ]
    }
    truth = build_position_truth(
        _position(),
        market_price=_market(104.0),
        candles=_full_candles(),
        historical_fuel=fuel,
        now=NOW,
    )
    assert truth["peak_price"] == pytest.approx(108.0)
    assert truth["extrema_coverage"]["fuel_samples_used"] == 0


def test_watch_only_has_no_trade_metrics():
    position = {
        "focused_position_id": "FP-20261005-TESTUSDT-ABCDEF1234",
        "position_type": "WATCH_ONLY",
        "symbol": "TESTUSDT",
        "status": "ACTIVE",
        "actual_entry": None,
        "entry_at": None,
        "mode": None,
    }
    truth = build_position_truth(
        position,
        market_price=_market(104.0),
        candles=_full_candles(),
        historical_fuel={"data": []},
        now=NOW,
    )
    assert truth["truth_status"] == "NOT_APPLICABLE_WATCH_ONLY"
    assert truth["current_return_pct"] is None
    assert truth["mfe_pct"] is None
    assert truth["mae_pct"] is None


def test_future_entry_time_fails_closed():
    truth = build_position_truth(
        _position(entry_at="2026-10-05T01:13:00Z"),
        market_price=_market(104.0),
        candles=_full_candles(),
        historical_fuel={"data": []},
        now=NOW,
    )
    assert truth["truth_status"] == "INVALID_POSITION_TRUTH"
    assert truth["truth_reason"] == "ENTRY_AT_IN_FUTURE"
    assert truth["current_return_pct"] is None


def test_no_quantity_means_percentage_pnl_only():
    truth = build_position_truth(
        _position(quantity=None),
        market_price=_market(104.0),
        candles=_full_candles(),
        historical_fuel={"data": []},
        now=NOW,
    )
    assert truth["current_return_pct"] == pytest.approx(4.0)
    assert truth["unrealized_pnl_quote"] is None


def test_manual_entry_is_not_replaced_by_other_entry_like_fields():
    position = _position(entry=100.0)
    position["canonical_entry"] = 50.0
    position["candidate_entry_reference"] = 75.0
    truth = build_position_truth(
        position,
        market_price=_market(110.0),
        candles=_full_candles(),
        historical_fuel={"data": []},
        now=NOW,
    )
    assert truth["current_return_pct"] == pytest.approx(10.0)
    assert truth["entry_basis"] == "ACTUAL_MANUAL_ENTRY"
    assert truth["canonical_entry_used"] is False


def test_entry_and_current_only_is_explicitly_partial():
    truth = build_position_truth(
        _position(),
        market_price=_market(104.0),
        candles={},
        historical_fuel={"data": []},
        now=NOW,
    )
    assert truth["peak_price"] == pytest.approx(104.0)
    assert truth["trough_price"] == pytest.approx(100.0)
    assert truth["mfe_pct"] == pytest.approx(4.0)
    assert truth["mae_pct"] == pytest.approx(0.0)
    assert truth["extrema_coverage"]["status"] == "ENTRY_AND_CURRENT_ONLY"
    assert truth["truth_status"] == "PARTIAL"


def test_discontinuous_candles_never_claim_full_coverage():
    candles = _full_candles()
    candles["5m"] = _env(
        "5m",
        [
            _candle("2026-10-05T01:00:00Z", "2026-10-05T01:04:59.999Z", 102.0, 98.0),
            _candle("2026-10-05T01:10:00Z", "2026-10-05T01:14:59.999Z", 105.0, 99.0),
        ],
    )
    candles["15m"] = _env("15m", [])
    candles["1h"] = _env("1h", [])
    truth = build_position_truth(
        _position(),
        market_price=_market(104.0),
        candles=candles,
        historical_fuel={"data": []},
        now=NOW,
    )
    assert truth["extrema_coverage"]["intervals"]["5m"]["gaps"] == 1
    assert truth["extrema_coverage"]["status"] == "PARTIAL"
    assert truth["truth_status"] == "PARTIAL"
