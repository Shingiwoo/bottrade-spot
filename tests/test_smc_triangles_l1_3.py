"""L1.3 causal triangle evidence fixtures: no historical BUY or hindsight READY."""
from datetime import datetime, timedelta, timezone

import pandas as pd
import pytest

from screener_v33.smc import triangle_continuation_pattern

BULL = [
    100, 103, 109, 116, 119.9, 117, 113, 108, 104, 109, 115,
    120, 116, 112, 109, 113, 117, 119.7, 116, 115, 116, 118, 122,
]
BEAR = [240 - p for p in BULL]


def candles(closes, *, last_wick=None):
    start = datetime(2026, 10, 10, tzinfo=timezone.utc)
    rows = []
    for i, value in enumerate(closes):
        op = (closes[i - 1] + value) / 2 if i else value
        high = max(op, value) + .15
        low = min(op, value) - .15
        if last_wick is not None and i == len(closes) - 1:
            high = max(high, last_wick)
            low = min(low, last_wick)
        rows.append({
            "open": op, "high": high, "low": low, "close": value,
            "volume": 100 + i,
            "close_time": start + timedelta(minutes=15 * (i + 1)),
        })
    return pd.DataFrame(rows)


def observe(frame, pattern="ASCENDING_TRIANGLE", *, as_of=None, **kwargs):
    kwargs.setdefault("left", 1)
    kwargs.setdefault("right", 1)
    return triangle_continuation_pattern(
        frame, timeframe="15m", pattern_label=pattern,
        as_of=as_of if as_of is not None else frame["close_time"].iloc[-1],
        **kwargs,
    )


@pytest.mark.parametrize("label,series,kinds,direction,role", [
    ("ASCENDING_TRIANGLE", BULL, ["HIGH","LOW","HIGH","LOW","HIGH"], "BULLISH", "RISING_SUPPORT"),
    ("DESCENDING_TRIANGLE", BEAR, ["LOW","HIGH","LOW","HIGH","LOW"], "BEARISH", "FALLING_RESISTANCE"),
])
def test_confirmed_closed_breakout_is_evidence_only(label, series, kinds, direction, role):
    result = observe(candles(series), label)
    assert result["pattern_status"] == "CONFIRMED"
    assert result["direction"] == direction
    assert [p["kind"] for p in result["pivot_anchors"]] == kinds
    assert result["pivot_confirmation_time"] < result["confirmation_close_time"]
    assert result["source_close_time"] >= result["confirmation_close_time"]
    assert result["horizontal_level"] == result["neckline"]
    assert result["trendlines"]["converging"]["role"] == role
    assert result["geometry"]["convergence_pct"] > 0.5
    assert result["geometry"]["flat_level_divergence_pct"] <= 1.0
    assert result["decision_authority"] == "NONE"
    assert result["execution_effect"] == "NONE"
    for key in ("ready_mutation", "paper_mutation", "live_order_change"):
        assert result[key] is False


@pytest.mark.parametrize("label,series", [
    ("ASCENDING_TRIANGLE", BULL), ("DESCENDING_TRIANGLE", BEAR)
])
def test_formed_after_confirmed_last_pivot_but_before_breakout(label, series):
    frame = candles(series[:19])
    result = observe(frame, label)
    assert result["pattern_status"] == "FORMING"
    assert result["pivot_confirmation_time"] == result["source_close_time"]
    assert result["confirmation_close_time"] is None
    assert len(result["pivot_anchors"]) == 5
    assert result["causal_boundary_verified"] is True
    assert result["ready_mutation"] is False


def test_ascending_triangle_wick_above_resistance_does_not_confirm():
    result = observe(candles(BULL[:22], last_wick=140))
    assert result["pattern_status"] == "FORMING"
    assert result["confirmation_close_time"] is None


def test_descending_triangle_wick_below_support_does_not_confirm():
    result = observe(candles(BEAR[:22], last_wick=100), "DESCENDING_TRIANGLE")
    assert result["pattern_status"] == "FORMING"
    assert result["confirmation_close_time"] is None


@pytest.mark.parametrize("label,series,tail", [
    ("ASCENDING_TRIANGLE", BULL[:19], [105, 104]),
    ("DESCENDING_TRIANGLE", BEAR[:19], [135, 136]),
])
def test_closed_opposite_boundary_breach_fails_before_confirmation(label, series, tail):
    result = observe(candles(series + tail), label)
    assert result["pattern_status"] == "FAILED"
    assert result["confirmation_close_time"] is None
    assert result["failure_close_time"] is not None
    assert result["status_reason"] == "TRIANGLE_CONVERGING_BOUNDARY_BREACH_CLOSE"


@pytest.mark.parametrize("label,series,tail", [
    ("ASCENDING_TRIANGLE", BULL, [105, 104]),
    ("DESCENDING_TRIANGLE", BEAR, [135, 136]),
])
def test_previously_confirmed_pattern_can_later_fail(label, series, tail):
    result = observe(candles(series + tail), label)
    assert result["pattern_status"] == "FAILED"
    assert result["confirmation_close_time"] is not None
    assert result["failure_close_time"] > result["confirmation_close_time"]


@pytest.mark.parametrize("label,series", [
    ("ASCENDING_TRIANGLE", BULL), ("DESCENDING_TRIANGLE", BEAR)
])
def test_exact_as_of_ignores_future_tail_and_outcome(label, series):
    frame = candles(series)
    cutoff = frame["close_time"].iloc[18]
    prefix = observe(frame.iloc[:19], label, as_of=cutoff)
    with_future = observe(frame, label, as_of=cutoff)
    frame["future_tp1_first"] = True
    frame["future_profit"] = 9000
    with_outcomes = observe(frame, label, as_of=cutoff)
    assert prefix == with_future == with_outcomes
    assert prefix["pattern_status"] == "FORMING"


@pytest.mark.parametrize("label,series", [
    ("ASCENDING_TRIANGLE", BULL), ("DESCENDING_TRIANGLE", BEAR)
])
def test_unconfirmed_right_pivot_is_not_visible_yet(label, series):
    frame = candles(series)
    assert observe(frame, label, as_of=frame["close_time"].iloc[17])["pattern_status"] == "UNAVAILABLE"
    assert observe(frame, label, as_of=frame["close_time"].iloc[18])["pattern_status"] == "FORMING"


def test_two_right_closed_bars_required_before_forming():
    frame = candles(BULL)
    assert observe(frame, as_of=frame["close_time"].iloc[18], right=2)["pattern_status"] == "UNAVAILABLE"
    assert observe(frame, as_of=frame["close_time"].iloc[19], right=2)["pattern_status"] == "FORMING"


def test_sideways_flat_range_is_not_ascending_triangle():
    values = BULL.copy()
    values[14] = 104
    assert observe(candles(values))["pattern_status"] == "UNAVAILABLE"


def test_false_resistance_three_touches_not_near_horizontal():
    values = BULL.copy()
    values[17] = 128
    values[18] = 119
    assert observe(candles(values))["pattern_status"] == "UNAVAILABLE"


def test_too_little_compression_does_not_qualify():
    assert observe(candles(BULL), max_remaining_height_fraction=.30)["pattern_status"] == "UNAVAILABLE"


def test_degenerate_structure_height_rejected():
    assert observe(candles(BULL), min_initial_height_pct=30)["pattern_status"] == "UNAVAILABLE"


@pytest.mark.parametrize("label,series", [
    ("ASCENDING_TRIANGLE", BULL), ("DESCENDING_TRIANGLE", BEAR)
])
def test_insufficient_ohlcv_fails_closed(label, series):
    assert observe(candles(series[:8]), label)["pattern_status"] == "UNAVAILABLE"


def test_invalid_chronology_fails_closed():
    frame = candles(BULL)
    frame.loc[9, "close_time"] = frame.loc[8, "close_time"]
    result = observe(frame)
    assert result["pattern_status"] == "UNAVAILABLE"
    assert result["status_reason"] == "INVALID_CLOSED_BAR_CHRONOLOGY"


def test_invalid_ohlc_fails_closed():
    frame = candles(BULL)
    frame.loc[5, "low"] = 200
    result = observe(frame)
    assert result["pattern_status"] == "UNAVAILABLE"
    assert result["status_reason"] == "INVALID_CLOSED_OHLC"


def test_as_of_before_all_candles_never_makes_a_watch():
    frame = candles(BULL)
    result = observe(frame, as_of=frame["close_time"].iloc[0] - timedelta(minutes=15))
    assert result["pattern_status"] == "UNAVAILABLE"
    assert result["causal_boundary_verified"] is False
    assert result["pivot_confirmation_time"] is None


def test_label_restricted_to_selected_triangles():
    with pytest.raises(ValueError):
        observe(candles(BULL), "SYMMETRICAL_TRIANGLE")


def test_bearish_spot_evidence_cannot_authorize_short_orders():
    result = observe(candles(BEAR), "DESCENDING_TRIANGLE")
    assert result["direction"] == "BEARISH"
    assert result["decision_authority"] == "NONE"
    assert result["execution_effect"] == "NONE"
    assert result["live_order_change"] is False
