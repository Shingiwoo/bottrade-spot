"""L1.4 source-only causal wedge observations; synthetic fixtures, never BUY."""

from datetime import datetime, timedelta, timezone

import pandas as pd
import pytest

from screener_v33.smc import wedge_reversal_pattern


KNOTS = [
    (0, 133), (3, 150), (6, 107), (9, 139), (12, 103),
    (15, 131), (18, 100), (21, 119), (22, 137), (23, 140),
]


def path_from_knots(knots=KNOTS):
    values = []
    for (start, first), (end, last) in zip(knots, knots[1:]):
        values.extend(first + (last - first) * (i - start) / (end - start)
                      for i in range(start, end))
    return values + [knots[-1][1]]


FALL = path_from_knots()
RISE = [260 - price for price in FALL]


def candles(values, *, final_high=None, final_low=None):
    start = datetime(2026, 10, 10, tzinfo=timezone.utc)
    rows = []
    for index, close in enumerate(values):
        opening = (values[index - 1] + close) / 2 if index else close
        high = max(opening, close) + 0.15
        low = min(opening, close) - 0.15
        if index == len(values) - 1 and final_high is not None:
            high = max(high, final_high)
        if index == len(values) - 1 and final_low is not None:
            low = min(low, final_low)
        rows.append({
            "open": opening,
            "high": high,
            "low": low,
            "close": close,
            "volume": 150 + index,
            "close_time": start + timedelta(minutes=15 * (index + 1)),
        })
    return pd.DataFrame(rows)


def observe(frame, label="FALLING_WEDGE", *, as_of=None, **kwargs):
    kwargs.setdefault("left", 1)
    kwargs.setdefault("right", 1)
    return wedge_reversal_pattern(
        frame, timeframe="15m", pattern_label=label,
        as_of=as_of if as_of is not None else frame["close_time"].iloc[-1],
        **kwargs,
    )


@pytest.mark.parametrize("label, values, expected, direction", [
    ("FALLING_WEDGE", FALL, ["HIGH", "LOW"] * 3, "BULLISH"),
    ("RISING_WEDGE", RISE, ["LOW", "HIGH"] * 3, "BEARISH"),
])
def test_six_confirmed_anchors_then_causal_closed_breakout(label, values, expected, direction):
    result = observe(candles(values), label)
    assert result["pattern_label"] == label
    assert result["pattern_status"] == "CONFIRMED"
    assert result["direction"] == direction
    assert result["timeframe"] == "15m"
    assert [p["kind"] for p in result["pivot_anchors"]] == expected
    assert result["pivot_confirmation_time"] < result["confirmation_close_time"]
    assert result["confirmation_close_time"] <= result["source_close_time"]
    assert result["neckline"] is None
    assert result["geometry"]["contraction_fraction"] >= 0.20
    assert result["geometry"]["slope_ratio"] >= 1.35
    assert result["geometry"]["apex_index"] > result["pivot_anchors"][-1]["index"]
    assert result["decision_authority"] == "NONE"
    assert result["execution_effect"] == "NONE"
    assert not result["ready_mutation"]
    assert not result["paper_mutation"]
    assert not result["live_order_change"]


@pytest.mark.parametrize("label,values", [
    ("FALLING_WEDGE", FALL), ("RISING_WEDGE", RISE),
])
def test_forming_after_last_right_confirmation_not_early_ready(label, values):
    result = observe(candles(values[:20]), label)
    assert result["pattern_status"] == "FORMING"
    assert result["confirmation_close_time"] is None
    assert result["pivot_confirmation_time"] == result["source_close_time"]
    assert result["causal_boundary_verified"] is True
    assert result["invalidation"] is not None


@pytest.mark.parametrize("label,values", [
    ("FALLING_WEDGE", FALL), ("RISING_WEDGE", RISE),
])
def test_not_yet_right_confirmed_sixth_pivot_is_unavailable(label, values):
    frame = candles(values)
    assert observe(frame, label, as_of=frame["close_time"].iloc[18])["pattern_status"] == "UNAVAILABLE"
    assert observe(frame, label, as_of=frame["close_time"].iloc[19])["pattern_status"] == "FORMING"


@pytest.mark.parametrize("label,values", [
    ("FALLING_WEDGE", FALL), ("RISING_WEDGE", RISE),
])
def test_two_right_candles_required_before_forming(label, values):
    frame = candles(values)
    before = observe(frame, label, as_of=frame["close_time"].iloc[19], right=2)
    mature = observe(frame, label, as_of=frame["close_time"].iloc[20], right=2)
    assert before["pattern_status"] == "UNAVAILABLE"
    assert mature["pattern_status"] == "FORMING"


def test_falling_wedge_wick_only_upside_beyond_upper_does_not_confirm():
    values = FALL[:22]
    result = observe(candles(values, final_high=180))
    assert result["pattern_status"] == "FORMING"
    assert result["confirmation_close_time"] is None


def test_rising_wedge_wick_only_downside_beyond_lower_does_not_confirm():
    values = RISE[:22]
    result = observe(candles(values, final_low=70), "RISING_WEDGE")
    assert result["pattern_status"] == "FORMING"
    assert result["confirmation_close_time"] is None


@pytest.mark.parametrize("label,values,last_price", [
    ("FALLING_WEDGE", FALL, 92),
    ("RISING_WEDGE", RISE, 168),
])
def test_closed_opposite_boundary_fails_after_forming(label, values, last_price):
    result = observe(candles(values[:20] + [last_price]), label)
    assert result["pattern_status"] == "FAILED"
    assert result["confirmation_close_time"] is None
    assert result["failure_close_time"] is not None
    assert result["status_reason"] == "WEDGE_OPPOSITE_BOUNDARY_BREACH_CLOSE"


@pytest.mark.parametrize("label,values,last_price", [
    ("FALLING_WEDGE", FALL, 92),
    ("RISING_WEDGE", RISE, 168),
])
def test_confirmed_pattern_can_fail_from_later_closed_structural_breach(label, values, last_price):
    result = observe(candles(values + [last_price]), label)
    assert result["pattern_status"] == "FAILED"
    assert result["confirmation_close_time"] is not None
    assert result["failure_close_time"] > result["confirmation_close_time"]


@pytest.mark.parametrize("label,values", [
    ("FALLING_WEDGE", FALL), ("RISING_WEDGE", RISE),
])
def test_injected_future_bars_and_outcomes_cannot_change_as_of_result(label, values):
    frame = candles(values)
    cutoff = frame["close_time"].iloc[19]
    source = observe(frame.iloc[:20], label, as_of=cutoff)
    future = observe(frame, label, as_of=cutoff)
    frame["future_tp1_first"] = True
    frame["future_max_gain_pct"] = 1000
    contaminated = observe(frame, label, as_of=cutoff)
    assert source == future == contaminated
    assert source["pattern_status"] == "FORMING"
    assert source["confirmation_close_time"] is None


def test_insufficient_right_confirmed_pivots_cannot_create_watch():
    assert observe(candles(FALL[:14]))["pattern_status"] == "UNAVAILABLE"


def test_nearly_parallel_channel_is_not_wedge():
    # Force the ratio test above any structurally plausible slope ratio.
    result = observe(candles(FALL), min_slope_ratio=10)
    assert result["pattern_status"] == "UNAVAILABLE"


def test_insufficient_channel_contraction_is_unavailable():
    result = observe(candles(FALL), min_contraction_fraction=0.70)
    assert result["pattern_status"] == "UNAVAILABLE"


def test_three_touch_residual_rejects_misaligned_internal_turning_point():
    result = observe(candles(FALL), max_middle_residual_pct=0.01)
    assert result["pattern_status"] == "UNAVAILABLE"


def test_wedge_requires_significant_initial_spread():
    result = observe(candles(FALL), min_initial_width_pct=99)
    assert result["pattern_status"] == "UNAVAILABLE"


def test_wrong_geometry_label_does_not_emit_falling_wedge():
    assert observe(candles(RISE), "FALLING_WEDGE")["pattern_status"] == "UNAVAILABLE"
    assert observe(candles(FALL), "RISING_WEDGE")["pattern_status"] == "UNAVAILABLE"


def test_invalid_closed_bar_timestamp_duplicate_fails_closed():
    frame = candles(FALL)
    frame.loc[9, "close_time"] = frame.loc[8, "close_time"]
    result = observe(frame)
    assert result["pattern_status"] == "UNAVAILABLE"
    assert result["status_reason"] == "INVALID_CLOSED_BAR_CHRONOLOGY"


def test_corrupt_ohlc_in_past_fails_closed():
    frame = candles(FALL)
    frame.loc[8, "high"] = -2.0
    result = observe(frame)
    assert result["pattern_status"] == "UNAVAILABLE"
    assert result["status_reason"] == "INVALID_CLOSED_OHLC"


def test_no_candle_closed_as_of_does_not_create_early_watch():
    frame = candles(FALL)
    result = observe(frame, as_of=frame["close_time"].iloc[0] - timedelta(minutes=15))
    assert result["pattern_status"] == "UNAVAILABLE"
    assert result["source_close_time"] is None
    assert result["causal_boundary_verified"] is False


def test_unsupported_label_is_not_reinterpreted_as_wedge():
    with pytest.raises(ValueError, match="UNSUPPORTED_WEDGE"):
        observe(candles(FALL), "HEAD_AND_SHOULDERS")


def test_bearish_rising_wedge_is_spot_risk_watch_not_short_permission():
    result = observe(candles(RISE), "RISING_WEDGE")
    assert result["direction"] == "BEARISH"
    assert result["decision_authority"] == "NONE"
    assert result["execution_effect"] == "NONE"
    assert result["live_order_change"] is False
