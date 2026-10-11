"""L2.3 bilateral triangle and pennant causal geometry, no READY authority."""
from datetime import datetime, timedelta, timezone

import pandas as pd
import pytest

from screener_v33.smc import symmetrical_consolidation_pattern


TRIANGLE_KNOTS = [
    (0, 130), (3, 150), (6, 115), (9, 146), (12, 120),
    (15, 142), (18, 123), (19, 125), (20, 126),
    (21, 127), (22, 128), (23, 133), (24, 150),
]
PENNANT_KNOTS = [
    (0, 185), (3, 200), (7, 100),
    (10, 150), (13, 115), (16, 146), (19, 120),
    (22, 142), (25, 123), (26, 127), (27, 129),
    (28, 130), (29, 145),
]


def values_from_knots(knots):
    values = []
    for (start, a), (end, b) in zip(knots, knots[1:]):
        values.extend(a + (b-a)*(index-start)/(end-start)
                      for index in range(start, end))
    return values + [knots[-1][1]]


TRIANGLE = values_from_knots(TRIANGLE_KNOTS)
PENNANT = values_from_knots(PENNANT_KNOTS)
BULL_POLE_PENNANT = [300 - price for price in PENNANT]


def candles(values, *, final_high=None, final_low=None):
    base = datetime(2026, 10, 10, tzinfo=timezone.utc)
    rows = []
    for index, close in enumerate(values):
        opening = (values[index-1] + close)/2 if index else close
        high = max(opening, close) + 0.15
        low = min(opening, close) - 0.15
        if index == len(values)-1:
            if final_high is not None:
                high = max(high, final_high)
            if final_low is not None:
                low = min(low, final_low)
        rows.append({
            "open": opening, "high": high, "low": low, "close": close,
            "volume": 1000 + index,
            "close_time": base + timedelta(minutes=15 * (index+1)),
        })
    return pd.DataFrame(rows)


def observe(frame, label="SYMMETRICAL_TRIANGLE", *, as_of=None, **kwargs):
    kwargs.setdefault("left", 1)
    kwargs.setdefault("right", 1)
    return symmetrical_consolidation_pattern(
        frame, timeframe="15m", pattern_label=label,
        as_of=as_of if as_of is not None else frame["close_time"].iloc[-1],
        **kwargs,
    )


def no_orders(result):
    assert result["decision_authority"] == "NONE"
    assert result["execution_effect"] == "NONE"
    assert result["ready_mutation"] is False
    assert result["paper_mutation"] is False
    assert result["live_order_change"] is False


@pytest.mark.parametrize("label,values", [
    ("SYMMETRICAL_TRIANGLE", TRIANGLE),
    ("SYMMETRICAL_PENNANT", PENNANT),
])
def test_positive_bullish_break_while_source_is_only_observation(label, values):
    out = observe(candles(values), label)
    assert out["pattern_status"] == "CONFIRMED"
    assert out["direction"] == out["breakout_direction"] == "BULLISH"
    assert out["confirmation_close_time"] > out["pivot_confirmation_time"]
    assert out["source_close_time"] >= out["confirmation_close_time"]
    assert len(out["pivot_anchors"]) == 6
    assert [p["kind"] for p in out["pivot_anchors"]] == ["HIGH", "LOW"] * 3
    assert len(out["trendlines"]["upper"]["anchors"]) == 3
    assert len(out["trendlines"]["lower"]["anchors"]) == 3
    assert out["trendlines"]["upper"]["slope_per_bar"] < 0
    assert out["trendlines"]["lower"]["slope_per_bar"] > 0
    assert out["geometry"]["contraction_fraction"] >= .25
    assert set(out["invalidation"]) == {"bullish_breakout", "bearish_breakout"}
    no_orders(out)


@pytest.mark.parametrize("label,values,n", [
    ("SYMMETRICAL_TRIANGLE", TRIANGLE, 20),
    ("SYMMETRICAL_PENNANT", PENNANT, 27),
])
def test_forming_is_explicitly_unresolved_and_not_ready(label,values,n):
    out=observe(candles(values[:n]),label)
    assert out["pattern_status"]=="FORMING"
    assert out["direction"]=="UNRESOLVED"
    assert out["breakout_direction"] is None
    assert out["confirmation_close_time"] is None
    assert out["pivot_confirmation_time"]==out["source_close_time"]
    no_orders(out)


@pytest.mark.parametrize("label,values,n", [
    ("SYMMETRICAL_TRIANGLE", TRIANGLE, 19),
    ("SYMMETRICAL_PENNANT", PENNANT, 26),
])
def test_unconfirmed_sixth_pivot_no_forming_watch(label,values,n):
    out=observe(candles(values[:n]),label)
    assert out["pattern_status"]=="UNAVAILABLE"
    assert out["direction"]=="UNRESOLVED"
    assert out["pivot_confirmation_time"] is None


@pytest.mark.parametrize("label,values,n", [
    ("SYMMETRICAL_TRIANGLE", TRIANGLE, 21),
    ("SYMMETRICAL_PENNANT", PENNANT, 28),
])
def test_two_right_bar_delays_forming(label,values,n):
    frame=candles(values)
    before=observe(frame,label,right=2,as_of=frame.close_time.iloc[n-2])
    after=observe(frame,label,right=2,as_of=frame.close_time.iloc[n-1])
    assert before["pattern_status"]=="UNAVAILABLE"
    assert after["pattern_status"]=="FORMING"
    assert after["direction"]=="UNRESOLVED"


@pytest.mark.parametrize("label,values,n", [
    ("SYMMETRICAL_TRIANGLE", TRIANGLE, 24),
    ("SYMMETRICAL_PENNANT", PENNANT, 29),
])
def test_fake_bullish_wick_does_not_resolve_direction(label,values,n):
    result=observe(candles(values[:n],final_high=250),label)
    assert result["pattern_status"]=="FORMING"
    assert result["direction"]=="UNRESOLVED"


@pytest.mark.parametrize("label,values,n", [
    ("SYMMETRICAL_TRIANGLE", TRIANGLE, 24),
    ("SYMMETRICAL_PENNANT", PENNANT, 29),
])
def test_fake_bearish_wick_does_not_resolve_direction(label,values,n):
    result=observe(candles(values[:n],final_low=50),label)
    assert result["pattern_status"]=="FORMING"
    assert result["direction"]=="UNRESOLVED"


@pytest.mark.parametrize("label,values,n", [
    ("SYMMETRICAL_TRIANGLE", TRIANGLE, 24),
    ("SYMMETRICAL_PENNANT", PENNANT, 29),
])
def test_closed_bearish_break_without_direction_assumption(label,values,n):
    out=observe(candles(values[:n]+[110]),label)
    assert out["pattern_status"]=="CONFIRMED"
    assert out["direction"]=="BEARISH"
    assert out["breakout_direction"]=="BEARISH"
    assert out["confirmation_close_time"] is not None
    no_orders(out)


def test_bearish_pole_may_break_bullish_but_still_no_buy():
    out=observe(candles(PENNANT),"SYMMETRICAL_PENNANT")
    assert out["pole"]["direction"]=="BEARISH"
    assert out["breakout_direction"]=="BULLISH"
    no_orders(out)


def test_confirmed_bullish_pole_may_break_bearish_but_still_no_short():
    out=observe(candles(BULL_POLE_PENNANT),"SYMMETRICAL_PENNANT")
    assert out["pole"]["direction"]=="BULLISH"
    assert out["pattern_status"]=="CONFIRMED"
    assert out["breakout_direction"]=="BEARISH"
    no_orders(out)


@pytest.mark.parametrize("label,values", [
    ("SYMMETRICAL_TRIANGLE", TRIANGLE),
    ("SYMMETRICAL_PENNANT", PENNANT),
])
def test_confirmed_bull_break_can_later_fail_opposite_boundary(label,values):
    out=observe(candles(values+[110]),label)
    assert out["pattern_status"]=="FAILED"
    assert out["breakout_direction"]=="BULLISH"
    assert out["confirmation_close_time"] is not None
    assert out["failure_close_time"]>out["confirmation_close_time"]
    assert out["status_reason"]=="SYMMETRICAL_OPPOSITE_BOUNDARY_BREACH_CLOSE"


@pytest.mark.parametrize("label,values,n", [
    ("SYMMETRICAL_TRIANGLE", TRIANGLE, 24),
    ("SYMMETRICAL_PENNANT", PENNANT, 29),
])
def test_confirmed_bear_break_can_later_fail_opposite_boundary(label,values,n):
    out=observe(candles(values[:n]+[110,155]),label)
    assert out["pattern_status"]=="FAILED"
    assert out["breakout_direction"]=="BEARISH"
    assert out["failure_close_time"]>out["confirmation_close_time"]


@pytest.mark.parametrize("label,values,n", [
    ("SYMMETRICAL_TRIANGLE", TRIANGLE, 20),
    ("SYMMETRICAL_PENNANT", PENNANT, 27),
])
def test_as_of_equal_prefix_with_future_tail_and_future_outcome(label,values,n):
    frame=candles(values)
    cutoff=frame.close_time.iloc[n-1]
    prefix=observe(frame.iloc[:n],label,as_of=cutoff)
    full=observe(frame,label,as_of=cutoff)
    frame["future_tp1_first"]=True
    frame["future_max_gain_pct"]=99999
    injected=observe(frame,label,as_of=cutoff)
    assert prefix==full==injected
    assert prefix["direction"]=="UNRESOLVED"


def test_symmetric_triangle_does_not_automatically_have_pole():
    out=observe(candles(TRIANGLE),"SYMMETRICAL_TRIANGLE")
    assert out["pole"] is None


def test_symmetric_pennant_rejects_triangle_without_confirmed_pole():
    out=observe(candles(TRIANGLE),"SYMMETRICAL_PENNANT")
    assert out["pattern_status"]=="UNAVAILABLE"


def test_symmetric_pennant_bear_pole_provenance_required():
    out=observe(candles(PENNANT),"SYMMETRICAL_PENNANT")
    assert out["pole"]["start"]["confirmed_at"]
    assert out["pole"]["end"]["confirmed_at"]
    assert out["pole"]["move_pct"]>=8
    assert out["pole"]["retracement_fraction"]<=.65


@pytest.mark.parametrize("label,values", [
    ("SYMMETRICAL_TRIANGLE", TRIANGLE),
    ("SYMMETRICAL_PENNANT", PENNANT),
])
def test_parallel_channel_fails_slope_geometry(label,values):
    out=observe(candles(values),label,min_slope_balance_ratio=1.8)
    assert out["pattern_status"]=="UNAVAILABLE"


@pytest.mark.parametrize("label,values", [
    ("SYMMETRICAL_TRIANGLE", TRIANGLE),
    ("SYMMETRICAL_PENNANT", PENNANT),
])
def test_insufficient_contraction_rejected(label,values):
    assert observe(candles(values),label,min_contraction_fraction=.90)["pattern_status"]=="UNAVAILABLE"


@pytest.mark.parametrize("label,values", [
    ("SYMMETRICAL_TRIANGLE", TRIANGLE),
    ("SYMMETRICAL_PENNANT", PENNANT),
])
def test_insufficient_initial_width_rejected(label,values):
    assert observe(candles(values),label,min_initial_width_pct=99)["pattern_status"]=="UNAVAILABLE"


def test_sym_pennant_weak_pole_rejected():
    assert observe(candles(PENNANT),"SYMMETRICAL_PENNANT",min_pole_pct=90)["pattern_status"]=="UNAVAILABLE"


def test_sym_pennant_pole_retracement_over_limit_rejected():
    assert observe(candles(PENNANT),"SYMMETRICAL_PENNANT",max_pole_retracement_fraction=.20)["pattern_status"]=="UNAVAILABLE"


def test_sym_pennant_not_very_long_triangle():
    assert observe(candles(PENNANT),"SYMMETRICAL_PENNANT",max_pennant_bars=11)["pattern_status"]=="UNAVAILABLE"


def test_sym_triangle_max_age_guard():
    assert observe(candles(TRIANGLE),max_triangle_bars=11)["pattern_status"]=="UNAVAILABLE"


@pytest.mark.parametrize("label,values", [
    ("SYMMETRICAL_TRIANGLE", TRIANGLE),
    ("SYMMETRICAL_PENNANT", PENNANT),
])
def test_bad_close_time_rejected_closed(label,values):
    frame=candles(values)
    frame.loc[8,"close_time"]=frame.loc[7,"close_time"]
    out=observe(frame,label)
    assert out["pattern_status"]=="UNAVAILABLE"
    assert out["status_reason"]=="INVALID_CLOSED_BAR_CHRONOLOGY"


@pytest.mark.parametrize("label,values", [
    ("SYMMETRICAL_TRIANGLE", TRIANGLE),
    ("SYMMETRICAL_PENNANT", PENNANT),
])
def test_corrupt_ohlc_rejected_closed(label,values):
    frame=candles(values)
    frame.loc[8,"high"]=-1
    out=observe(frame,label)
    assert out["pattern_status"]=="UNAVAILABLE"
    assert out["status_reason"]=="INVALID_CLOSED_OHLC"


@pytest.mark.parametrize("label,values", [
    ("SYMMETRICAL_TRIANGLE", TRIANGLE),
    ("SYMMETRICAL_PENNANT", PENNANT),
])
def test_no_closed_candles_never_emit_watch(label,values):
    frame=candles(values)
    out=observe(frame,label,as_of=frame.close_time.iloc[0]-timedelta(minutes=15))
    assert out["pattern_status"]=="UNAVAILABLE"
    assert out["source_close_time"] is None
    assert out["causal_boundary_verified"] is False


@pytest.mark.parametrize("label,values", [
    ("SYMMETRICAL_TRIANGLE", TRIANGLE),
    ("SYMMETRICAL_PENNANT", PENNANT),
])
def test_bad_geometry_parameter_fails_closed(label,values):
    out=observe(candles(values),label,min_contraction_fraction=1.5)
    assert out["pattern_status"]=="UNAVAILABLE"
    assert out["status_reason"]=="INVALID_INPUT_OR_GEOMETRY_PARAMETERS"


def test_unrecognized_pattern_not_silently_cast_to_bilateral():
    with pytest.raises(ValueError,match="UNSUPPORTED_SYMMETRICAL"):
        observe(candles(TRIANGLE),"ASCENDING_TRIANGLE")


def test_not_enough_closed_candles_for_pennant():
    assert observe(candles(PENNANT[:12]),"SYMMETRICAL_PENNANT")["pattern_status"]=="UNAVAILABLE"


def test_not_enough_closed_candles_for_triangle():
    assert observe(candles(TRIANGLE[:10]))["pattern_status"]=="UNAVAILABLE"



def test_middle_upper_anchor_must_fit_converging_line_not_false_positive():
    variant = [
        (0, 130), (3, 150), (6, 115), (9, 149.5), (12, 120),
        (15, 142), (18, 123), (19, 125), (20, 126),
        (21, 127), (22, 128), (23, 133), (24, 150),
    ]
    out = observe(candles(values_from_knots(variant)))
    assert out["pattern_status"] == "UNAVAILABLE"


def test_middle_lower_anchor_must_fit_converging_line_not_false_positive():
    variant = [
        (0, 130), (3, 150), (6, 115), (9, 146), (12, 116),
        (15, 142), (18, 123), (19, 125), (20, 126),
        (21, 127), (22, 128), (23, 133), (24, 150),
    ]
    out = observe(candles(values_from_knots(variant)))
    assert out["pattern_status"] == "UNAVAILABLE"


def test_real_triangle_has_small_middle_line_residuals():
    out = observe(candles(TRIANGLE))
    assert out["geometry"]["middle_high_residual_pct"] < 2
    assert out["geometry"]["middle_low_residual_pct"] < 2
