"""L1.2 causal observational flags; generated controls, NOT historical fills."""
from datetime import datetime, timedelta, timezone

import pandas as pd
import pytest

from screener_v33.smc import flag_continuation_pattern


BULL = [
    104, 103, 100, 104, 111, 120, 131, 140, 137, 135,
    133, 134, 136, 134, 131, 129, 130, 131, 135, 139,
]
BEAR = [240 - p for p in BULL]


def _candles(closes, *, last_wick=None):
    start = datetime(2026, 10, 10, tzinfo=timezone.utc)
    bars = []
    for idx, value in enumerate(closes):
        prior = closes[idx - 1] if idx else value
        opening = (prior + value) / 2
        high = max(opening, value) + 0.15
        low = min(opening, value) - 0.15
        if last_wick is not None and idx == len(closes) - 1:
            high = max(high, last_wick) if last_wick >= value else high
            low = min(low, last_wick) if last_wick < value else low
        bars.append({
            "open": opening, "high": high, "low": low, "close": value,
            "close_time": start + timedelta(minutes=15 * (idx + 1)),
            "volume": 100 + idx,
        })
    return pd.DataFrame(bars)


def _watch(data, pattern="BULLISH_FLAG", *, as_of=None, **params):
    params.setdefault("left", 1)
    params.setdefault("right", 1)
    return flag_continuation_pattern(
        data, timeframe="15m", pattern_label=pattern,
        as_of=data["close_time"].iloc[-1] if as_of is None else as_of,
        **params,
    )


@pytest.mark.parametrize(
    ("label", "values", "kinds", "direction"),
    [
        ("BULLISH_FLAG", BULL, ["LOW", "HIGH", "LOW", "HIGH", "LOW"], "BULLISH"),
        ("BEARISH_FLAG", BEAR, ["HIGH", "LOW", "HIGH", "LOW", "HIGH"], "BEARISH"),
    ],
)
def test_confirmed_flag_only_after_closed_breakout(label, values, kinds, direction):
    result = _watch(_candles(values), label)
    assert result["pattern_status"] == "CONFIRMED"
    assert [anchor["kind"] for anchor in result["pivot_anchors"]] == kinds
    assert result["direction"] == direction
    assert result["pivot_confirmation_time"] < result["confirmation_close_time"]
    assert result["source_close_time"] >= result["confirmation_close_time"]
    assert result["pole"]["move_pct"] >= 5
    assert result["trendlines"]["upper"]["slope_per_bar"] * (
        1 if direction == "BULLISH" else -1
    ) < 0
    assert result["decision_authority"] == "NONE"
    assert result["execution_effect"] == "NONE"
    assert result["ready_mutation"] is False
    assert result["paper_mutation"] is False
    assert result["live_order_change"] is False


@pytest.mark.parametrize("label,values", [("BULLISH_FLAG", BULL), ("BEARISH_FLAG", BEAR)])
def test_watching_a_confirmed_pivot_never_means_ready(label, values):
    frame = _candles(values)
    result = _watch(frame.iloc[:17], label)
    assert result["pattern_status"] == "FORMING"
    assert result["pivot_confirmation_time"] == result["source_close_time"]
    assert result["confirmation_close_time"] is None
    assert result["invalidation"] is not None
    assert result["neckline"] is None
    assert result["ready_mutation"] is False
    assert result["trendlines"]["upper"]["from_time"] is not None


def test_bull_wick_only_does_not_accept_breakout():
    data = _candles(BULL[:17] + [131], last_wick=155)
    assert _watch(data)["pattern_status"] == "FORMING"


def test_bear_wick_only_does_not_accept_breakdown():
    data = _candles(BEAR[:17] + [BEAR[17]], last_wick=60)
    assert _watch(data, "BEARISH_FLAG")["pattern_status"] == "FORMING"


@pytest.mark.parametrize("label,values,invalid", [
    ("BULLISH_FLAG", BULL, [122, 118]),
    ("BEARISH_FLAG", BEAR, [118, 122]),
])
def test_close_after_confirmation_can_fail_previous_flag(label, values, invalid):
    # For bear, invalid must rise above the corrected flag HIGH=111.
    if label == "BEARISH_FLAG":
        invalid = [115, 120]
    result = _watch(_candles(values + invalid), label)
    assert result["pattern_status"] == "FAILED"
    assert result["confirmation_close_time"] is not None
    assert result["failure_close_time"] > result["confirmation_close_time"]


@pytest.mark.parametrize("label,values,tail", [
    ("BULLISH_FLAG", BULL, [125, 124]),
    ("BEARISH_FLAG", BEAR, [115, 116]),
])
def test_forming_setup_can_fail_without_false_ready(label, values, tail):
    result = _watch(_candles(values[:17] + tail), label)
    assert result["pattern_status"] == "FAILED"
    assert result["confirmation_close_time"] is None
    assert result["failure_close_time"] is not None


def test_future_tail_does_not_change_as_of_forming():
    data = _candles(BULL)
    as_of = data["close_time"].iloc[16]
    prefix = _watch(data.iloc[:17], as_of=as_of)
    entire = _watch(data, as_of=as_of)
    assert entire == prefix
    assert entire["pattern_status"] == "FORMING"


def test_pivot_right_confirmation_is_mandatory():
    data = _candles(BULL)
    not_yet = _watch(data, as_of=data["close_time"].iloc[15])
    confirmed = _watch(data, as_of=data["close_time"].iloc[16])
    assert not_yet["pattern_status"] == "UNAVAILABLE"
    assert confirmed["pattern_status"] == "FORMING"


def test_two_right_bars_must_mature_before_forming():
    data = _candles(BULL)
    early = _watch(data, as_of=data["close_time"].iloc[16], right=2)
    mature = _watch(data, as_of=data["close_time"].iloc[17], right=2)
    assert early["pattern_status"] == "UNAVAILABLE"
    assert mature["pattern_status"] == "FORMING"


def test_deep_pullback_is_not_flag():
    data = _candles(BULL)
    data.loc[15, "close"] = 105
    data.loc[15, "low"] = 104.85
    data.loc[15, "open"] = 106
    data.loc[15, "high"] = 106.15
    assert _watch(data)["pattern_status"] == "UNAVAILABLE"


def test_wedge_does_not_masquerade_as_parallel_flag():
    changed = BULL.copy()
    changed[15] = 122
    changed[16] = 123
    changed[17] = 124
    changed[18] = 127
    changed[19] = 128
    assert _watch(_candles(changed))["pattern_status"] == "UNAVAILABLE"


def test_weak_pole_rejected():
    assert _watch(_candles(BULL), min_pole_pct=80)["pattern_status"] == "UNAVAILABLE"


def test_insufficient_closed_data_is_unavailable():
    assert _watch(_candles(BULL[:7]))["pattern_status"] == "UNAVAILABLE"


def test_future_outcome_column_must_not_affect_pattern():
    data = _candles(BULL)
    baseline = _watch(data)
    data["future_tp1_first"] = True
    data["future_max_gain_pct"] = 5000.0
    assert _watch(data) == baseline


def test_bad_candle_time_fails_closed():
    data = _candles(BULL)
    data.loc[9, "close_time"] = data.loc[8, "close_time"]
    assert _watch(data)["status_reason"] == "INVALID_CLOSED_BAR_CHRONOLOGY"


def test_bad_ohlc_fails_closed():
    data = _candles(BULL)
    data.loc[8, "high"] = 1
    assert _watch(data)["status_reason"] == "INVALID_CLOSED_OHLC"


def test_no_candle_closed_as_of_returns_no_evidence():
    data = _candles(BULL)
    before = data["close_time"].iloc[0] - timedelta(minutes=15)
    result = _watch(data, as_of=before)
    assert result["pattern_status"] == "UNAVAILABLE"
    assert result["source_close_time"] is None


def test_unsupported_label_must_not_be_coerced_to_flag():
    with pytest.raises(ValueError):
        _watch(_candles(BULL), "DOUBLE_TOP")


def test_spot_bear_flag_is_risk_evidence_not_a_short_signal():
    result = _watch(_candles(BEAR), "BEARISH_FLAG")
    assert result["direction"] == "BEARISH"
    assert result["execution_effect"] == "NONE"
    assert result["decision_authority"] == "NONE"
