from __future__ import annotations

import pandas as pd
import pytest

from screener_v33.spot_v4.confluence_trendline_evidence_v1 import (
    MODEL,
    SAFETY,
    adapt_trendline_reference,
    build_trendline_evidence_from_frame,
)


def _identity(side: str = "LONG", lane: str = "MEDIUM"):
    return {
        "opportunity_id": "UO-1",
        "generation_id": "UG-1",
        "market_context_id": "MC-1",
        "generation_instance_id": "GI-1",
        "entry_plan_id": "EP-1",
        "symbol": "TESTUSDT",
        "lane": lane,
        "side": side,
    }


def _reference(**updates):
    base = {
        "model": "TV_TRENDLINE20_CLOSE_BODY_REFERENCE",
        "schema_version": "1.0.0",
        "safety": {
            "authority": "RESEARCH_ONLY",
            "execution_effect": "NONE",
        },
        "available": True,
        "period": 20,
        "source": "CLOSE_BODY",
        "decision_cutoff": "2026-10-07T08:00:00+00:00",
        "latest_price": 100.0,
        "upper_tl_price_now": 101.0,
        "upper_tl_slope": -1e-9,
        "lower_tl_price_now": 98.0,
        "lower_tl_slope": 1e-9,
        "price_vs_upper_pct": -0.990099,
        "price_vs_lower_pct": 2.040816,
        "upper_break_confirmed": False,
        "upper_retest_hold": False,
        "lower_break_confirmed": False,
        "lower_reclaim_confirmed": False,
        "causal_invariant": "PIVOT_AVAILABLE_ONLY_AFTER_RIGHT_PERIOD_CLOSES",
    }
    base.update(updates)
    return base


def _frame(closes, *, minutes=5):
    start = pd.Timestamp("2026-10-07T07:00:00Z")
    rows = []
    for index, value in enumerate(closes):
        open_time = start + pd.to_timedelta(index * minutes, unit="min")
        close_time = (
            open_time
            + pd.to_timedelta(minutes, unit="min")
            - pd.to_timedelta(1, unit="ms")
        )
        rows.append({
            "open_time": open_time,
            "close_time": close_time,
            "open": float(value),
            "high": float(value) + 0.2,
            "low": float(value) - 0.2,
            "close": float(value),
            "volume": 100.0,
        })
    return pd.DataFrame(rows)


def test_adapter_is_shadow_confirmation_not_hard_gate():
    result = adapt_trendline_reference(
        _reference(),
        identity=_identity(),
        timeframe="1H",
        observed_at="2026-10-07T08:01:00Z",
    )
    assert result["model"] == MODEL
    assert result["decision_authority"] == "RESEARCH_SHADOW_ONLY"
    assert result["execution_effect"] == "NONE"
    assert result["shadow_only"] is True
    assert result["evidence_item"]["role"] == "CONFIRMATION"
    assert result["universal_hard_gate"] is False
    assert result["touch_equals_buy"] is False


def test_long_ascending_support_is_confirmation():
    result = adapt_trendline_reference(
        _reference(),
        identity=_identity("LONG"),
        timeframe="1H",
        observed_at="2026-10-07T08:01:00Z",
    )
    item = result["evidence_item"]
    assert item["state"] == "CONFIRM"
    assert item["value"]["supportive"] is True
    assert item["value"]["location_state"] == "HOLD"


def test_long_lower_break_without_reclaim_is_nonblocking_contradiction():
    result = adapt_trendline_reference(
        _reference(
            latest_price=96.0,
            lower_tl_price_now=98.0,
            lower_break_confirmed=True,
            lower_reclaim_confirmed=False,
        ),
        identity=_identity("LONG"),
        timeframe="5M",
        observed_at="2026-10-07T08:01:00Z",
    )
    item = result["evidence_item"]
    assert item["state"] == "CONTRADICT"
    assert item["blocking_effect"] == "NON_BLOCKING_CONTRADICTION"
    assert item["value"]["location_state"] == "BREAKDOWN"


def test_long_upper_break_retest_hold_confirms():
    result = adapt_trendline_reference(
        _reference(
            latest_price=103.0,
            upper_tl_price_now=101.0,
            upper_break_confirmed=True,
            upper_retest_hold=True,
        ),
        identity=_identity("LONG"),
        timeframe="15M",
        observed_at="2026-10-07T08:01:00Z",
    )
    item = result["evidence_item"]
    assert item["state"] == "CONFIRM"
    assert item["value"]["retest_hold"] is True
    assert item["value"]["location_state"] == "RETEST_HOLD"


def test_short_lower_break_is_confirmation():
    result = adapt_trendline_reference(
        _reference(
            latest_price=96.0,
            lower_tl_price_now=98.0,
            lower_break_confirmed=True,
            lower_reclaim_confirmed=False,
        ),
        identity=_identity("SHORT"),
        timeframe="15M",
        observed_at="2026-10-07T08:01:00Z",
    )
    assert result["evidence_item"]["state"] == "CONFIRM"
    assert result["evidence_item"]["value"]["supportive"] is True


def test_short_upper_break_retest_is_nonblocking_contradiction():
    result = adapt_trendline_reference(
        _reference(
            latest_price=103.0,
            upper_tl_price_now=101.0,
            upper_break_confirmed=True,
            upper_retest_hold=True,
        ),
        identity=_identity("SHORT"),
        timeframe="5M",
        observed_at="2026-10-07T08:01:00Z",
    )
    item = result["evidence_item"]
    assert item["state"] == "CONTRADICT"
    assert item["blocking_effect"] == "NON_BLOCKING_CONTRADICTION"


def test_slope_is_normalized_per_timeframe_bar():
    result = adapt_trendline_reference(
        _reference(lower_tl_slope=1e-9),
        identity=_identity(),
        timeframe="1H",
        observed_at="2026-10-07T08:01:00Z",
    )
    lower = result["evidence_item"]["value"]["trend_slope_normalized_pct_per_bar"]["lower"]
    assert lower == pytest.approx(0.0036)


def test_horizontal_snr_is_mirrored_not_replaced():
    horizontal = {
        "nearest_support": {"bottom": 97.0, "top": 98.0},
        "nearest_resistance": {"bottom": 104.0, "top": 105.0},
        "inside_active_resistance": True,
        "room_gate_policy": "INSIDE_ACTIVE_RESISTANCE_ONLY",
        "room_gate_pass": False,
    }
    result = adapt_trendline_reference(
        _reference(),
        identity=_identity(),
        timeframe="1H",
        observed_at="2026-10-07T08:01:00Z",
        horizontal_snr=horizontal,
    )
    value = result["evidence_item"]["value"]
    assert value["horizontal_snr"]["room_gate_pass"] is False
    assert value["canonical_snr_replacement"] is False
    assert value["dynamic_horizontal_pairing"]["dynamic_support_plus_horizontal_support"] is True
    assert value["dynamic_horizontal_pairing"]["dynamic_resistance_plus_horizontal_resistance"] is True


def test_failed_retest_is_not_invented_when_reference_has_no_native_event():
    result = adapt_trendline_reference(
        _reference(),
        identity=_identity(),
        timeframe="1H",
        observed_at="2026-10-07T08:01:00Z",
    )
    value = result["evidence_item"]["value"]
    assert value["failed_retest"] is None
    assert value["failed_retest_status"] == "UNAVAILABLE_IN_PRESERVED_REFERENCE_V1"


def test_unavailable_reference_remains_unavailable_not_contradiction():
    reference = _reference(
        available=False,
        latest_price=None,
        upper_tl_price_now=None,
        lower_tl_price_now=None,
        upper_tl_slope=None,
        lower_tl_slope=None,
    )
    result = adapt_trendline_reference(
        reference,
        identity=_identity(),
        timeframe="4H",
        observed_at="2026-10-07T08:01:00Z",
    )
    item = result["evidence_item"]
    assert item["state"] == "UNAVAILABLE"
    assert item["freshness_status"] == "UNAVAILABLE"
    assert item["blocking_effect"] == "NON_BLOCKING_UNAVAILABLE"


def test_build_from_frame_preserves_right_period_causal_confirmation():
    frame = _frame([8, 10, 8, 9, 7, 9, 8])
    before = build_trendline_evidence_from_frame(
        frame,
        identity=_identity(),
        timeframe="5M",
        decision_cutoff=frame.iloc[3]["close_time"],
        observed_at=frame.iloc[3]["close_time"],
        period=1,
    )
    after = build_trendline_evidence_from_frame(
        frame,
        identity=_identity(),
        timeframe="5M",
        decision_cutoff=frame.iloc[4]["close_time"],
        observed_at=frame.iloc[4]["close_time"],
        period=1,
    )
    assert before["reference"]["upper_tl_anchor_2"] is None
    assert after["reference"]["upper_tl_anchor_2"] is not None
    assert (
        after["reference"]["upper_tl_anchor_2"]["available_at"]
        <= after["reference"]["decision_cutoff"]
    )


def test_no_score_vote_or_trade_mutation_contract():
    result = adapt_trendline_reference(
        _reference(),
        identity=_identity(),
        timeframe="1H",
        observed_at="2026-10-07T08:01:00Z",
    )
    forbidden = {"score", "vote", "weighted_score", "ready", "paper_order"}
    assert forbidden.isdisjoint(result)
    assert SAFETY["trendline_engine_reimplemented"] is False
    assert SAFETY["ready_mutation"] is False
    assert SAFETY["paper_mutation"] is False
    assert SAFETY["telegram_mutation"] is False
    assert SAFETY["be_mutation"] is False
    assert SAFETY["live_order_change"] is False
