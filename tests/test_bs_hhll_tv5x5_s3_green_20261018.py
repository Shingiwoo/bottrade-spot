from __future__ import annotations

"""S3 GREEN: source-derived Pine a..e labels on CLOSED 5/5 events.

Synthetic fixtures do not certify actual TradingView tie semantics.
S2 xfail in baseline smc.py remains intentionally unchanged.
"""

from datetime import timedelta
import pandas as pd
import pytest

from research.tv_hhll_5x5_pine_state_comparator_v2 import (
    SAFETY, classify_pattern, compare_hhll,
)
from tests.test_bs_hhll_tv5x5_red_20261018 import _equal_separated_highs_15m
from screener_v33.smc import alternating_swing_chain


def _run(frame, **kwargs):
    return compare_hhll(frame, decision_cutoff=frame.iloc[-1]["close_time"], **kwargs)


def _event(result, index):
    return next(p for p in result["points"] if p["pivot_index"] == index)


def test_s2_red_equation_is_green_only_in_research_comparator():
    frame = _equal_separated_highs_15m()
    result = _run(frame)
    target = _event(result, 58)
    assert target["kind"] == "LOW"
    assert target["label"] is None
    assert target["pattern"]["b"] == target["pattern"]["d"]
    assert target["pattern"]["a"] > target["pattern"]["c"]
    # Original canonical SMC is still intentionally unchanged.
    canonical = alternating_swing_chain(frame, left=5, right=5)
    assert next(p for p in canonical["points"] if p["index"] == 58)["label"] == "HL"
    assert result["decision_authority"] == "NONE"


def test_s2_red_becomes_valid_hl_if_high_b_strictly_above_d():
    frame = _equal_separated_highs_15m()
    # Adjust only previous high B; confirmed local extrema remain separated.
    frame.loc[46, "high"] = 16.05
    frame.loc[46, "close"] = 16.0
    out = _run(frame)
    point = _event(out, 58)
    assert point["pattern"]["b"] > point["pattern"]["d"]
    assert point["label"] == "HL"
    assert point["available_at"] == frame.iloc[63]["close_time"].isoformat()
    assert point["pivot_time"] == frame.iloc[58]["open_time"].isoformat()


def test_prefix_no_future_access_and_right_fifth_close_required():
    frame = _equal_separated_highs_15m()
    early = compare_hhll(frame, decision_cutoff=frame.iloc[62]["close_time"])
    ready = compare_hhll(frame, decision_cutoff=frame.iloc[63]["close_time"])
    tail = compare_hhll(frame.iloc[:64], decision_cutoff=frame.iloc[63]["close_time"])
    assert not any(e["pivot_index"] == 58 for e in early["points"])
    assert _event(ready, 58)["confirmed_index"] == 63
    assert ready["points"] == tail["points"]
    assert all(p["available_at"] <= ready["decision_cutoff"] for p in ready["points"])


def test_explicit_unclosed_rightmost_candle_is_excluded():
    frame = _equal_separated_highs_15m().iloc[:64].copy()
    frame["is_closed"] = True
    frame.loc[63, "is_closed"] = False
    result = _run(frame)
    assert not any(e["pivot_index"] == 58 for e in result["points"])
    frame.loc[63, "is_closed"] = True
    assert _event(_run(frame), 58)["confirmed_index"] == 63


def test_300_bar_findprevious_bound_and_strict_tie():
    frame = _equal_separated_highs_15m()
    frame.loc[46, "high"] = 16.05
    assert _event(_run(frame, max_lookback=300), 58)["label"] == "HL"
    # Prior events are separated by >=12 confirmation bars.
    assert _event(_run(frame, max_lookback=9), 58)["label"] is None


def _base_frame(n=54):
    start = pd.Timestamp("2026-10-17T00:00:00Z")
    out = []
    for i in range(n):
        t = start + timedelta(minutes=15*i)
        out.append({
            "open_time": t,
            "close_time": t + timedelta(minutes=15) - timedelta(milliseconds=1),
            "open": 10.0, "high": 10.5, "low": 9.0,
            "close": 10.0, "volume": 5.0,
        })
    return pd.DataFrame(out)


def test_same_direction_weaker_high_is_rejected_by_pine_zz():
    frame = _base_frame()
    frame.loc[10, "high"] = 20.
    frame.loc[25, "high"] = 18.
    result = _run(frame)
    assert _event(result, 10)["kind"] == "HIGH"
    assert not any(p["pivot_index"] == 25 for p in result["points"])
    assert any(r["pivot_index"] == 25 and r["reason"] == "WEAKER_SAME_DIRECTION_HIGH"
               for r in result["rejected_candidates"])


def test_same_direction_stronger_high_retains_past_event_history():
    frame = _base_frame()
    frame.loc[10, "high"] = 20.
    frame.loc[25, "high"] = 22.
    points = _run(frame)["points"]
    assert [p["pivot_index"] for p in points if p["kind"] == "HIGH"] == [10, 25]


def test_simultaneous_candidate_prefers_pine_ph_branch():
    frame = _base_frame()
    frame.loc[15, "high"] = 30.
    frame.loc[15, "low"] = 1.
    result = _run(frame)
    assert _event(result, 15)["kind"] == "HIGH"
    assert not any(e["pivot_index"] == 15 and e["kind"] == "LOW" for e in result["points"])


def test_high_plateau_assumption_is_provisional_until_tv_export():
    frame = _base_frame()
    frame.loc[15, "high"] = 30.
    frame.loc[16, "high"] = 30.
    result = _run(frame)
    # Last-tie-wins is an implementation assumption, not a TV-certified fact.
    assert result["tie_handling"].startswith("ASSUMED_")
    assert [e["pivot_index"] for e in result["points"] if e["kind"] == "HIGH"] == [16]


def test_invalid_or_unverifiable_close_time_fails_closed():
    frame = _base_frame()
    with pytest.raises(ValueError, match="CAUSAL_DECISION_CUTOFF"):
        compare_hhll(frame, decision_cutoff=None)
    with pytest.raises(ValueError, match="CUTOFF_TIMEZONE"):
        compare_hhll(frame, decision_cutoff="2026-10-17 00:00")
    bad = frame.drop(columns=["close_time"])
    with pytest.raises(ValueError, match="OHLC_WITH_EXPLICIT_CLOSE_TIME"):
        compare_hhll(bad, decision_cutoff=pd.Timestamp("2026-10-18T00:00:00Z"))
    with pytest.raises(ValueError, match="UNSORTED_OR_DUPLICATE_CLOSE_TIME"):
        _run(pd.concat([frame, frame.iloc[[-1]]], ignore_index=True))


def test_research_only_safety_hard_block_and_clauses():
    for key in ("ready_mutation", "paper_mutation", "telegram_mutation",
                "be_mutation", "live_order_change", "selection_uses_outcome"):
        assert SAFETY[key] is False
    assert classify_pattern(12, 10, 11, 9, 8) == "HH"
    assert classify_pattern(8, 10, 9, 11, 12) == "LL"
    assert classify_pattern(10, 12, 9, 11, 8) == "HL"
    assert classify_pattern(10, 8, 11, 9, 12) == "LH"



def test_future_invalid_price_does_not_poison_decision_prefix():
    frame = _equal_separated_highs_15m()
    cutoff = frame.iloc[63]["close_time"]
    baseline = compare_hhll(frame.iloc[:64], decision_cutoff=cutoff)
    altered = frame.copy()
    altered.loc[70, "high"] = float("nan")
    later = compare_hhll(altered, decision_cutoff=cutoff)
    assert later["points"] == baseline["points"]


def test_discontinuous_close_flags_fail_closed():
    frame = _equal_separated_highs_15m()
    frame["is_closed"] = True
    frame.loc[44, "is_closed"] = False
    with pytest.raises(ValueError, match="INTERIOR_UNCONFIRMED_BAR"):
        _run(frame)
