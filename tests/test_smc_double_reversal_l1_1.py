"""L1.1 closed-candle WATCH geometry, never a canonical trade signal.

LUMIA here is a synthetic WATCH/recheck negative-control sequence,
not a replay or assertion about actual October 10-11 historical READY.
"""
from datetime import datetime, timedelta, timezone

import pandas as pd

from screener_v33.smc import double_reversal_pattern


BULL = [100, 99, 95, 91, 94, 100, 105, 108, 101, 96, 92, 95, 100, 106, 112]
BEAR = [100, 101, 105, 109, 106, 100, 95, 92, 99, 104, 108, 105, 100, 94, 88]


def _candles(closes, *, shadow_wick=None):
    t0 = datetime(2026, 10, 10, 0, 0, tzinfo=timezone.utc)
    rows = []
    for i, close in enumerate(closes):
        open_ = (closes[i - 1] + close) / 2 if i else close
        high = max(open_, close) + 0.3
        low = min(open_, close) - 0.3
        if shadow_wick is not None and i == len(closes) - 1:
            high = max(high, shadow_wick)
        rows.append({
            "open": open_, "high": high, "low": low, "close": close,
            "volume": 100 + i,
            "close_time": t0 + timedelta(minutes=15 * (i + 1)),
        })
    return pd.DataFrame(rows)


def _observe(frame, name="DOUBLE_BOTTOM", *, as_of=None, **kwargs):
    cutoff = frame["close_time"].iloc[-1] if as_of is None else as_of
    kwargs.setdefault("left", 1)
    kwargs.setdefault("right", 1)
    return double_reversal_pattern(
        frame, timeframe="15m", pattern_label=name, as_of=cutoff,
        **kwargs
    )


def test_double_bottom_bullish_confirmed_after_pivot_and_closed_neckline():
    p = _observe(_candles(BULL))
    assert p["pattern_label"] == "DOUBLE_BOTTOM"
    assert p["pattern_status"] == "CONFIRMED"
    assert p["direction"] == "BULLISH"
    assert [a["kind"] for a in p["pivot_anchors"]] == ["LOW", "HIGH", "LOW"]
    assert p["pivot_anchors"][0]["index"] < p["pivot_anchors"][1]["index"] < p["pivot_anchors"][2]["index"]
    assert p["pivot_confirmation_time"] < p["confirmation_close_time"]
    assert p["neckline"] > p["invalidation"] > 0
    assert p["decision_authority"] == "NONE"
    assert p["execution_effect"] == "NONE"
    assert not p["ready_mutation"] and not p["paper_mutation"] and not p["live_order_change"]


def test_double_top_bearish_confirmed_is_spot_risk_watch_not_short():
    p = _observe(_candles(BEAR), "DOUBLE_TOP")
    assert p["pattern_status"] == "CONFIRMED"
    assert p["direction"] == "BEARISH"
    assert [a["kind"] for a in p["pivot_anchors"]] == ["HIGH", "LOW", "HIGH"]
    assert p["neckline"] < p["invalidation"]
    assert p["confirmation_close_time"] > p["pivot_confirmation_time"]
    assert p["decision_authority"] == "NONE"


def test_lumia_synthetic_watch_before_recheck_and_no_early_ready():
    frame = _candles(BULL)
    forming = _observe(frame.iloc[:12])
    assert forming["pattern_status"] == "FORMING"
    assert forming["confirmation_close_time"] is None
    assert forming["pivot_confirmation_time"] is not None
    assert forming["ready_mutation"] is False
    later = _observe(frame)
    assert later["pattern_status"] == "CONFIRMED"
    assert later["pivot_anchors"] == forming["pivot_anchors"]
    assert later["neckline"] == forming["neckline"]
    assert later["pivot_confirmation_time"] == forming["pivot_confirmation_time"]


def test_insufficient_confirmed_right_bars_unavailable():
    frame = _candles(BULL).iloc[:11]
    p = _observe(frame)
    assert p["pattern_status"] == "UNAVAILABLE"
    assert not p["pivot_anchors"]


def test_false_unequal_low_or_high_rejected():
    bad_bottom = BULL.copy()
    bad_bottom[10] = 83
    assert _observe(_candles(bad_bottom))["pattern_status"] == "UNAVAILABLE"
    bad_top = BEAR.copy()
    bad_top[10] = 119
    assert _observe(_candles(bad_top), "DOUBLE_TOP")["pattern_status"] == "UNAVAILABLE"


def test_false_neckline_weak_relief_rally_rejected():
    p = _observe(_candles(BULL), min_neckline_height_pct=25)
    assert p["pattern_status"] == "UNAVAILABLE"


def test_base_breakdown_after_formation_failed():
    frame = _candles(BULL[:12] + [85, 84])
    p = _observe(frame)
    assert p["pattern_status"] == "FAILED"
    assert p["status_reason"] == "STRUCTURAL_INVALIDATION_CLOSE"
    assert p["failure_close_time"] is not None
    assert p["confirmation_close_time"] is None


def test_bearish_top_invalidates_if_closed_price_breaks_upper_anchor():
    p = _observe(_candles(BEAR[:12] + [115, 117]), "DOUBLE_TOP")
    assert p["pattern_status"] == "FAILED"
    assert p["failure_close_time"] is not None


def test_no_lookahead_from_later_complete_future_bars():
    frame = _candles(BULL)
    at = frame["close_time"].iloc[11]
    original = _observe(frame.iloc[:12], as_of=at)
    prefixed = _observe(frame, as_of=at)
    assert original == prefixed
    assert prefixed["pattern_status"] == "FORMING"
    assert prefixed["source_close_time"] == original["source_close_time"]


def test_future_only_pivot_confirmation_must_not_leak():
    frame = _candles(BULL)
    at = frame["close_time"].iloc[10]
    assert _observe(frame, as_of=at)["pattern_status"] == "UNAVAILABLE"
    at = frame["close_time"].iloc[11]
    assert _observe(frame, as_of=at)["pattern_status"] == "FORMING"


def test_current_wick_beyond_neckline_without_close_stays_forming():
    p = _observe(_candles(BULL[:12] + [103], shadow_wick=115))
    assert p["pattern_status"] == "FORMING"


def test_invalid_chronology_and_missing_close_time_unavailable():
    frame = _candles(BULL)
    broken = frame.copy()
    broken.loc[8, "close_time"] = broken.loc[7, "close_time"]
    assert _observe(broken)["pattern_status"] == "UNAVAILABLE"
    assert double_reversal_pattern(
        frame.drop(columns=["close_time"]), timeframe="1h",
        pattern_label="DOUBLE_BOTTOM", as_of=frame["close_time"].iloc[-1]
    )["pattern_status"] == "UNAVAILABLE"


def test_injected_future_outcome_columns_cannot_change_pattern():
    frame = _candles(BULL)
    base = _observe(frame)
    frame["future_tp1_first"] = True
    frame["future_seven_day_profit"] = 1000
    assert base == _observe(frame)


def test_timeframe_and_label_ownership_strict():
    frame = _candles(BULL)
    try:
        _observe(frame, "BULLISH_FLAG")
        assert False, "Unsupported family accidentally accepted"
    except ValueError:
        pass
    assert _observe(frame)["timeframe"] == "15m"


def test_confirmed_then_support_loss_remains_failed_not_stale_confirmed():
    p = _observe(_candles(BULL + [103, 88, 85]))
    assert p["pattern_status"] == "FAILED"
    assert p["status_reason"] == "STRUCTURAL_INVALIDATION_CLOSE"
    assert p["confirmation_close_time"] is not None
    assert p["failure_close_time"] > p["confirmation_close_time"]


def test_second_top_wick_below_neckline_does_not_confirm_spot_risk_breakdown():
    frame = _candles(BEAR[:12] + [99])
    frame.loc[len(frame)-1, "low"] = 84
    p = _observe(frame, "DOUBLE_TOP")
    assert p["pattern_status"] == "FORMING"
    assert p["confirmation_close_time"] is None


def test_future_only_input_does_not_become_available_or_create_spurious_t0_pattern():
    frame = _candles(BULL)
    as_of = frame["close_time"].iloc[0] - timedelta(minutes=15)
    p = _observe(frame, as_of=as_of)
    assert p["pattern_status"] == "UNAVAILABLE"
    assert p["source_close_time"] is None
    assert p["causal_boundary_verified"] is False


def test_corrupt_closed_ohlc_fails_closed():
    frame = _candles(BULL)
    frame.loc[3, "low"] = 1000.0
    p = _observe(frame)
    assert p["pattern_status"] == "UNAVAILABLE"
    assert p["status_reason"] == "INVALID_CLOSED_OHLC"
    assert p["pivot_confirmation_time"] is None


def test_two_right_closed_candles_required_at_swing_authority():
    f = _candles(BULL)
    early = _observe(f, as_of=f["close_time"].iloc[11], right=2)
    assert early["pattern_status"] == "UNAVAILABLE"
    matured = _observe(f, as_of=f["close_time"].iloc[12], right=2)
    assert matured["pattern_status"] == "FORMING"
    assert matured["pivot_confirmation_time"] == matured["source_close_time"]
    terminal = _observe(f, right=2)
    assert terminal["pattern_status"] == "CONFIRMED"
    assert terminal["confirmation_close_time"] > matured["pivot_confirmation_time"]


def test_second_top_needs_full_right_side_before_watch():
    f = _candles(BEAR)
    early = _observe(f, "DOUBLE_TOP", as_of=f["close_time"].iloc[11], right=2)
    assert early["pattern_status"] == "UNAVAILABLE"
    matured = _observe(f, "DOUBLE_TOP", as_of=f["close_time"].iloc[12], right=2)
    assert matured["pattern_status"] == "FORMING"
    assert matured["decision_authority"] == "NONE"
