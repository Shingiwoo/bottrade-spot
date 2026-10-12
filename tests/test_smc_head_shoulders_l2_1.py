"""L2.1 causal five-pivot Head & Shoulders observations, no historical READY."""
from datetime import datetime, timedelta, timezone

import pandas as pd
import pytest

from screener_v33.smc import head_shoulders_reversal_pattern


INVERSE = [
    110, 108, 104, 100, 104, 111, 116, 118, 113, 106,
    96, 87, 93, 103, 113, 118.5, 113, 108, 103, 101,
    105, 110, 116, 120,
]
BEAR = [250 - price for price in INVERSE]


def candles(closes, *, last_wick=None):
    begin = datetime(2026, 10, 10, tzinfo=timezone.utc)
    rows = []
    for i, close in enumerate(closes):
        opening = (closes[i - 1] + close) / 2 if i else close
        high = max(opening, close) + 0.25
        low = min(opening, close) - 0.25
        if last_wick is not None and i == len(closes) - 1:
            high = max(high, last_wick)
            low = min(low, last_wick)
        rows.append({
            "open": opening, "high": high, "low": low, "close": close,
            "volume": 1000 + i,
            "close_time": begin + timedelta(minutes=15 * (i + 1)),
        })
    return pd.DataFrame(rows)


def observe(frame, label="INVERSE_HEAD_AND_SHOULDERS", *, as_of=None, **kwargs):
    kwargs.setdefault("left", 1)
    kwargs.setdefault("right", 1)
    return head_shoulders_reversal_pattern(
        frame, timeframe="15m", pattern_label=label,
        as_of=as_of if as_of is not None else frame["close_time"].iloc[-1],
        **kwargs,
    )


@pytest.mark.parametrize("name,values,expected,direction", [
    ("INVERSE_HEAD_AND_SHOULDERS", INVERSE, ["LOW","HIGH","LOW","HIGH","LOW"], "BULLISH"),
    ("HEAD_AND_SHOULDERS", BEAR, ["HIGH","LOW","HIGH","LOW","HIGH"], "BEARISH"),
])
def test_confirmed_neckline_break_and_observation_only(name, values, expected, direction):
    result = observe(candles(values), name)
    assert result["pattern_status"] == "CONFIRMED"
    assert [p["kind"] for p in result["pivot_anchors"]] == expected
    assert result["direction"] == direction
    assert len(result["neckline_anchors"]) == 2
    assert result["pivot_confirmation_time"] < result["confirmation_close_time"]
    assert result["source_close_time"] >= result["confirmation_close_time"]
    assert result["neckline_trendline"]["projected_at_source_close"] == result["neckline"]
    assert result["geometry"]["head_prominence_pct"] >= 2.0
    assert result["geometry"]["shoulder_neckline_height_pct"] >= 2.0
    assert result["decision_authority"] == "NONE"
    assert result["execution_effect"] == "NONE"
    assert not result["ready_mutation"]
    assert not result["paper_mutation"]
    assert not result["live_order_change"]


@pytest.mark.parametrize("name,values", [
    ("INVERSE_HEAD_AND_SHOULDERS", INVERSE),
    ("HEAD_AND_SHOULDERS", BEAR),
])
def test_right_shoulder_confirmed_forms_watch_without_ready(name, values):
    result = observe(candles(values[:21]), name)
    assert result["pattern_status"] == "FORMING"
    assert result["pivot_confirmation_time"] == result["source_close_time"]
    assert result["confirmation_close_time"] is None
    assert len(result["pivot_anchors"]) == 5
    assert result["ready_mutation"] is False


@pytest.mark.parametrize("name,values", [
    ("INVERSE_HEAD_AND_SHOULDERS", INVERSE),
    ("HEAD_AND_SHOULDERS", BEAR),
])
def test_right_shoulder_unconfirmed_must_not_watch(name, values):
    frame = candles(values)
    assert observe(frame, name, as_of=frame["close_time"].iloc[19])["pattern_status"] == "UNAVAILABLE"
    assert observe(frame, name, as_of=frame["close_time"].iloc[20])["pattern_status"] == "FORMING"


@pytest.mark.parametrize("name,values", [
    ("INVERSE_HEAD_AND_SHOULDERS", INVERSE),
    ("HEAD_AND_SHOULDERS", BEAR),
])
def test_two_right_closed_bars_required(name, values):
    frame = candles(values)
    assert observe(frame, name, as_of=frame["close_time"].iloc[20], right=2)["pattern_status"] == "UNAVAILABLE"
    assert observe(frame, name, as_of=frame["close_time"].iloc[21], right=2)["pattern_status"] == "FORMING"


def test_inverse_wick_only_neckline_break_stays_forming():
    result = observe(candles(INVERSE[:23], last_wick=150))
    assert result["pattern_status"] == "FORMING"
    assert result["confirmation_close_time"] is None


def test_head_and_shoulders_wick_only_neckline_break_stays_forming():
    result = observe(candles(BEAR[:23], last_wick=99), "HEAD_AND_SHOULDERS")
    assert result["pattern_status"] == "FORMING"
    assert result["confirmation_close_time"] is None


@pytest.mark.parametrize("name,values,tail", [
    ("INVERSE_HEAD_AND_SHOULDERS", INVERSE[:21], [80, 79]),
    ("HEAD_AND_SHOULDERS", BEAR[:21], [170, 171]),
])
def test_break_head_before_neckline_rejected_as_failed(name, values, tail):
    result = observe(candles(values + tail), name)
    assert result["pattern_status"] == "FAILED"
    assert result["status_reason"] == "HEAD_SHOULDERS_HEAD_BREACH_CLOSE"
    assert result["confirmation_close_time"] is None
    assert result["failure_close_time"] is not None


@pytest.mark.parametrize("name,values,tail", [
    ("INVERSE_HEAD_AND_SHOULDERS", INVERSE, [80, 79]),
    ("HEAD_AND_SHOULDERS", BEAR, [170, 171]),
])
def test_confirmed_then_head_loss_preserves_terminal_failure(name, values, tail):
    result = observe(candles(values + tail), name)
    assert result["pattern_status"] == "FAILED"
    assert result["confirmation_close_time"] is not None
    assert result["failure_close_time"] > result["confirmation_close_time"]


@pytest.mark.parametrize("name,values", [
    ("INVERSE_HEAD_AND_SHOULDERS", INVERSE),
    ("HEAD_AND_SHOULDERS", BEAR),
])
def test_future_tail_and_outcome_columns_cannot_change_as_of(name, values):
    frame = candles(values)
    frozen_as_of = frame["close_time"].iloc[20]
    expected = observe(frame.iloc[:21], name, as_of=frozen_as_of)
    full = observe(frame, name, as_of=frozen_as_of)
    frame["future_tp1_first"] = True
    frame["future_max_profit_pct"] = 1000.0
    assert expected == full == observe(frame, name, as_of=frozen_as_of)
    assert expected["pattern_status"] == "FORMING"
    assert expected["confirmation_close_time"] is None


def test_shoulder_divergence_hard_negative_control():
    assert observe(candles(INVERSE), max_shoulder_divergence_pct=.05)["pattern_status"] == "UNAVAILABLE"


def test_head_not_prominent_enough_hard_negative_control():
    assert observe(candles(INVERSE), min_head_prominence_pct=30)["pattern_status"] == "UNAVAILABLE"


def test_neckline_not_near_balanced_hard_negative_control():
    assert observe(candles(INVERSE), max_neckline_divergence_pct=.01)["pattern_status"] == "UNAVAILABLE"


def test_shoulder_neckline_separation_insufficient_negative_control():
    assert observe(candles(INVERSE), min_shoulder_neckline_height_pct=25)["pattern_status"] == "UNAVAILABLE"


def test_max_pattern_span_negative_control():
    assert observe(candles(INVERSE), max_pattern_bars=12)["pattern_status"] == "UNAVAILABLE"


def test_incomplete_ohlc_no_pattern():
    assert observe(candles(INVERSE[:12]))["pattern_status"] == "UNAVAILABLE"


def test_duplicate_close_time_fails_closed():
    frame = candles(INVERSE)
    frame.loc[8, "close_time"] = frame.loc[7, "close_time"]
    result = observe(frame)
    assert result["pattern_status"] == "UNAVAILABLE"
    assert result["status_reason"] == "INVALID_CLOSED_BAR_CHRONOLOGY"


def test_invalid_ohlc_fails_closed():
    frame = candles(INVERSE)
    frame.loc[7, "high"] = 0
    result = observe(frame)
    assert result["pattern_status"] == "UNAVAILABLE"
    assert result["status_reason"] == "INVALID_CLOSED_OHLC"


def test_prehistory_cutoff_cannot_watch():
    frame = candles(INVERSE)
    cutoff = frame["close_time"].iloc[0] - timedelta(minutes=15)
    result = observe(frame, as_of=cutoff)
    assert result["pattern_status"] == "UNAVAILABLE"
    assert result["causal_boundary_verified"] is False
    assert result["pivot_confirmation_time"] is None


def test_label_does_not_accept_unsupported_l2_pattern():
    with pytest.raises(ValueError, match="UNSUPPORTED_HEAD_SHOULDERS"):
        observe(candles(INVERSE), "CUP_AND_HANDLE")


def test_bearish_spot_pattern_does_not_issue_short_authority():
    result = observe(candles(BEAR), "HEAD_AND_SHOULDERS")
    assert result["direction"] == "BEARISH"
    assert result["decision_authority"] == "NONE"
    assert result["execution_effect"] == "NONE"
    assert result["live_order_change"] is False


def test_invalid_parameters_fail_closed():
    result = observe(candles(INVERSE), min_head_prominence_pct=-1)
    assert result["pattern_status"] == "UNAVAILABLE"
    assert result["status_reason"] == "INVALID_INPUT_OR_GEOMETRY_PARAMETERS"
