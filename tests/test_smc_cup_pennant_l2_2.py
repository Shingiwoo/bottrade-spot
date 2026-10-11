"""L2.2 observational Cup/Handle and Bear Pennant synthetic causal controls."""
from datetime import datetime, timedelta, timezone

import pandas as pd
import pytest

from screener_v33.smc import bearish_pennant_pattern, cup_handle_pattern


CUP_KNOTS = [
    (0, 108), (3, 120), (8, 105), (10, 95), (11, 91),
    (12, 90.5), (13, 90), (14, 91), (15, 92), (19, 105),
    (24, 119.5), (27, 112), (29, 108.5), (31, 111),
    (33, 119), (34, 123),
]
V_KNOTS = [
    (0, 108), (3, 120), (13, 90), (24, 119.5),
    (27, 112), (29, 108.5), (31, 111), (33, 119), (34, 123),
]
PENNANT_KNOTS = [
    (0, 146), (3, 165), (8, 110), (11, 135), (14, 119),
    (17, 130), (20, 122), (22, 124), (23, 114), (24, 109),
]


def from_knots(knots):
    values = []
    for (start, opening), (end, closing) in zip(knots, knots[1:]):
        values.extend(opening + (closing-opening) * (idx-start)/(end-start)
                      for idx in range(start, end))
    return values + [knots[-1][1]]


CUP = from_knots(CUP_KNOTS)
PENNANT = from_knots(PENNANT_KNOTS)


def candles(values, *, final_high=None, final_low=None):
    start = datetime(2026, 10, 10, tzinfo=timezone.utc)
    rows = []
    for idx, close in enumerate(values):
        opening = (values[idx-1] + close)/2 if idx else close
        high = max(opening, close) + 0.15
        low = min(opening, close) - 0.15
        if idx == len(values)-1 and final_high is not None:
            high = max(high, final_high)
        if idx == len(values)-1 and final_low is not None:
            low = min(low, final_low)
        rows.append({
            "open": opening, "high": high, "low": low, "close": close,
            "volume": 100 + idx,
            "close_time": start + timedelta(minutes=15*(idx+1)),
        })
    return pd.DataFrame(rows)


def cup(frame, *, as_of=None, **kwargs):
    kwargs.setdefault("left", 1)
    kwargs.setdefault("right", 1)
    return cup_handle_pattern(
        frame, timeframe="15m", as_of=as_of if as_of is not None
        else frame["close_time"].iloc[-1], **kwargs
    )


def pennant(frame, *, as_of=None, **kwargs):
    kwargs.setdefault("left", 1)
    kwargs.setdefault("right", 1)
    return bearish_pennant_pattern(
        frame, timeframe="15m", as_of=as_of if as_of is not None
        else frame["close_time"].iloc[-1], **kwargs
    )


def assert_observation_only(evidence):
    assert evidence["decision_authority"] == "NONE"
    assert evidence["execution_effect"] == "NONE"
    assert evidence["ready_mutation"] is False
    assert evidence["paper_mutation"] is False
    assert evidence["live_order_change"] is False


def test_rounded_cup_closed_breakout_and_four_confirmed_anchors():
    result = cup(candles(CUP))
    assert result["pattern_status"] == "CONFIRMED"
    assert result["pattern_label"] == "CUP_AND_HANDLE"
    assert result["direction"] == "BULLISH"
    assert [p["kind"] for p in result["pivot_anchors"]] == ["HIGH", "LOW", "HIGH", "LOW"]
    assert result["pivot_confirmation_time"] < result["confirmation_close_time"]
    assert result["geometry"]["rounded_bottom_closed_bar_count"] >= 6
    assert result["geometry"]["cup_depth_pct"] >= 8.0
    assert result["invalidation"] < result["neckline"]
    assert_observation_only(result)


def test_bear_pennant_closed_breakdown_and_six_confirmed_anchors():
    result = pennant(candles(PENNANT))
    assert result["pattern_status"] == "CONFIRMED"
    assert result["pattern_label"] == "BEARISH_PENNANT"
    assert result["direction"] == "BEARISH"
    assert [p["kind"] for p in result["pivot_anchors"]] == ["HIGH", "LOW", "HIGH", "LOW", "HIGH", "LOW"]
    assert result["pivot_confirmation_time"] < result["confirmation_close_time"]
    assert result["pole"]["move_pct"] >= 8.0
    assert result["trendlines"]["upper"]["slope_per_bar"] < 0
    assert result["trendlines"]["lower"]["slope_per_bar"] > 0
    assert result["geometry"]["contraction_fraction"] >= .20
    assert_observation_only(result)


@pytest.mark.parametrize("fn,values,size", [(cup,CUP,31),(pennant,PENNANT,22)])
def test_forming_is_not_early_ready(fn, values, size):
    result = fn(candles(values[:size]))
    assert result["pattern_status"] == "FORMING"
    assert result["pivot_confirmation_time"] == result["source_close_time"]
    assert result["confirmation_close_time"] is None
    assert_observation_only(result)


@pytest.mark.parametrize("fn,values,size", [(cup,CUP,30),(pennant,PENNANT,21)])
def test_missing_last_right_confirmation_not_yet_watch(fn,values,size):
    assert fn(candles(values[:size]))["pattern_status"] == "UNAVAILABLE"


@pytest.mark.parametrize("fn,values,size", [(cup,CUP,32),(pennant,PENNANT,23)])
def test_two_right_candles_still_required(fn,values,size):
    frame=candles(values)
    as_of=frame["close_time"].iloc[size-1]
    before=fn(frame, as_of=frame["close_time"].iloc[size-2], right=2)
    after=fn(frame, as_of=as_of, right=2)
    assert before["pattern_status"] == "UNAVAILABLE"
    assert after["pattern_status"] == "FORMING"


def test_cup_wick_beyond_rim_never_confirmed():
    result=cup(candles(CUP[:34], final_high=150))
    assert result["pattern_status"]=="FORMING"
    assert result["confirmation_close_time"] is None


def test_pennant_wick_below_support_never_confirmed():
    result=pennant(candles(PENNANT[:23], final_low=70))
    assert result["pattern_status"]=="FORMING"
    assert result["confirmation_close_time"] is None


def test_v_shaped_bounce_not_a_rounded_cup():
    result=cup(candles(from_knots(V_KNOTS)))
    assert result["pattern_status"]=="UNAVAILABLE"


def test_cup_must_have_significant_depth():
    assert cup(candles(CUP), min_cup_depth_pct=80)["pattern_status"]=="UNAVAILABLE"


def test_cup_requires_balanced_rims():
    assert cup(candles(CUP), max_rim_divergence_pct=.01)["pattern_status"]=="UNAVAILABLE"


def test_cup_requires_shallow_handle_retest():
    assert cup(candles(CUP), max_handle_retracement_fraction=.10)["pattern_status"]=="UNAVAILABLE"


def test_cup_requires_sufficient_rounded_base():
    assert cup(candles(CUP), min_bottom_bars=10)["pattern_status"]=="UNAVAILABLE"


def test_cup_cannot_assume_a_deep_handle_is_buyable():
    result=cup(candles(CUP[:31]+[100]))
    assert_observation_only(result)


def test_pennant_weak_pole_rejected():
    assert pennant(candles(PENNANT), min_pole_pct=90)["pattern_status"]=="UNAVAILABLE"


def test_pennant_failing_compression_rejected():
    assert pennant(candles(PENNANT), min_contraction_fraction=.85)["pattern_status"]=="UNAVAILABLE"


def test_pennant_needs_sufficient_initial_width():
    assert pennant(candles(PENNANT), min_initial_width_pct=25)["pattern_status"]=="UNAVAILABLE"


def test_pennant_down_pole_and_two_countertrend_sides_not_just_triangle():
    frame=candles(PENNANT)
    result=pennant(frame)
    assert result["pole"]["start"]["price"] > result["pole"]["end"]["price"]
    assert result["geometry"]["retracement_fraction"] < .60
    assert result["trendlines"]["upper"]["projected_at_source_close"] is not None


def test_pennant_opposite_upper_closed_break_before_confirmation_is_failed():
    result=pennant(candles(PENNANT[:22]+[155]))
    assert result["pattern_status"]=="FAILED"
    assert result["confirmation_close_time"] is None
    assert result["failure_close_time"] is not None


def test_cup_opposite_handle_closed_break_before_confirmation_is_failed():
    result=cup(candles(CUP[:31]+[100]))
    assert result["pattern_status"]=="FAILED"
    assert result["confirmation_close_time"] is None
    assert result["failure_close_time"] is not None


@pytest.mark.parametrize("fn,values,n", [(cup,CUP,31),(pennant,PENNANT,22)])
def test_prefix_equals_full_future_tail_and_outcome_columns(fn,values,n):
    frame=candles(values)
    cutoff=frame["close_time"].iloc[n-1]
    prefix=fn(frame.iloc[:n],as_of=cutoff)
    future=fn(frame,as_of=cutoff)
    frame["future_tp1_first"]=True
    frame["future_max_gain_pct"]=10000
    contaminated=fn(frame,as_of=cutoff)
    assert prefix==future==contaminated
    assert prefix["pattern_status"]=="FORMING"


@pytest.mark.parametrize("fn,values", [(cup,CUP),(pennant,PENNANT)])
def test_invalid_chronology_fails_closed(fn,values):
    frame=candles(values)
    frame.loc[8,"close_time"]=frame.loc[7,"close_time"]
    result=fn(frame)
    assert result["pattern_status"]=="UNAVAILABLE"
    assert result["status_reason"]=="INVALID_CLOSED_BAR_CHRONOLOGY"


@pytest.mark.parametrize("fn,values", [(cup,CUP),(pennant,PENNANT)])
def test_corrupt_ohlc_fails_closed(fn,values):
    frame=candles(values)
    frame.loc[8,"high"]=-1
    result=fn(frame)
    assert result["pattern_status"]=="UNAVAILABLE"
    assert result["status_reason"]=="INVALID_CLOSED_OHLC"


@pytest.mark.parametrize("fn,values", [(cup,CUP),(pennant,PENNANT)])
def test_future_only_input_never_produces_watch(fn,values):
    frame=candles(values)
    cutoff=frame["close_time"].iloc[0]-timedelta(minutes=15)
    result=fn(frame,as_of=cutoff)
    assert result["pattern_status"]=="UNAVAILABLE"
    assert result["source_close_time"] is None
    assert result["causal_boundary_verified"] is False


@pytest.mark.parametrize("fn,values", [(cup,CUP),(pennant,PENNANT)])
def test_invalid_shape_parameter_returns_unavailable(fn,values):
    result=fn(candles(values),left=0)
    assert result["pattern_status"]=="UNAVAILABLE"
    assert result["status_reason"]=="INVALID_INPUT_OR_GEOMETRY_PARAMETERS"


def test_cup_has_no_futures_short_authority():
    assert_observation_only(cup(candles(CUP)))


def test_bearish_spot_pennant_is_risk_watch_not_short_permission():
    assert_observation_only(pennant(candles(PENNANT)))


def test_insufficient_causal_candles_unavailable():
    assert cup(candles(CUP[:8]))["pattern_status"]=="UNAVAILABLE"
    assert pennant(candles(PENNANT[:8]))["pattern_status"]=="UNAVAILABLE"


def test_confirmed_cup_can_later_fail_handle_support_close():
    result = cup(candles(CUP + [100]))
    assert result["pattern_status"] == "FAILED"
    assert result["confirmation_close_time"] is not None
    assert result["failure_close_time"] > result["confirmation_close_time"]
    assert result["status_reason"] == "CUP_HANDLE_LOST_HANDLE_LOW_CLOSE"


def test_confirmed_pennant_can_later_fail_upper_boundary_close():
    result = pennant(candles(PENNANT + [150]))
    assert result["pattern_status"] == "FAILED"
    assert result["confirmation_close_time"] is not None
    assert result["failure_close_time"] > result["confirmation_close_time"]
    assert result["status_reason"] == "PENNANT_UPPER_BOUNDARY_BREACH_CLOSE"
