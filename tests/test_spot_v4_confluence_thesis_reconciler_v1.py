from __future__ import annotations

from screener_v33.spot_v4.confluence_thesis_reconciler_v1 import (
    THESIS_STATES,
    resolve_shadow_thesis,
)


OBSERVED = "2026-10-07T14:00:00Z"
SOURCE = "2026-10-07T13:59:00Z"


def _identity(lane="MEDIUM", side="LONG"):
    return {
        "opportunity_id": "UO-1",
        "generation_id": "UG-1",
        "market_context_id": "MC-1",
        "generation_instance_id": "GI-1",
        "entry_plan_id": "EP-1",
        "parent_thesis_id": "PT-1",
        "lane_entry_timing_id": "LET-1",
        "symbol": "TESTUSDT",
        "lane": lane,
        "side": side,
    }


def _item(
    name,
    tf,
    state,
    *,
    role="CONFIRMATION",
    value=None,
    reason=None,
    model="FIXTURE_MODEL_V1",
    freshness="FRESH",
):
    if state == "UNAVAILABLE":
        source_event = None
        freshness = "UNAVAILABLE"
    else:
        source_event = SOURCE
    return {
        "evidence_name": name,
        "source_owner": "SESSION5_FIXTURE",
        "source_model": model,
        "source_schema_version": "1.0.0",
        "timeframe": tf,
        "source_event_at": source_event,
        "observed_at": OBSERVED,
        "state": state,
        "role": role,
        "freshness_status": freshness,
        "causal_boundary_verified": state != "UNAVAILABLE",
        "future_source_read": False,
        "outcome_source_read": False,
        "reason": reason or f"{name}_{tf}_{state}",
        "value": value or {},
    }


def _resolve(items, lane="MEDIUM", side="LONG"):
    return resolve_shadow_thesis(
        identity=_identity(lane, side),
        evidence_items=items,
        evaluated_at=OBSERVED,
    )


def test_thesis_vocabulary_contains_planned_states():
    assert {
        "TREND_CONTINUATION",
        "PULLBACK_HEALTHY",
        "BOUNCE_DEVELOPING",
        "BOUNCE_CONFIRMING",
        "REACCELERATION_CONFIRMED",
        "CORRECTION_RISK",
        "TRENDLINE_BREAK",
        "FAILED_RECLAIM",
        "STRUCTURE_REVERSAL",
        "RANGE_NO_EDGE",
    } == THESIS_STATES


def test_healthy_pullback_uses_structure_location_and_cooling_not_all_green():
    result = _resolve([
        _item("NATIVE_HTF_STRUCTURE", "4H", "CONFIRM"),
        _item("PARENT_THESIS_STRUCTURE", "1H", "CONFIRM"),
        _item(
            "TRENDLINE20_DYNAMIC_GEOMETRY",
            "1H",
            "CONFIRM",
            value={"location_state": "HOLD", "adverse": False},
            model="TV_TRENDLINE20_CLOSE_BODY_REFERENCE",
        ),
        _item("ENTRY_STRUCTURE", "15M", "DEVELOPING"),
        _item(
            "RSI_MACD_MOMENTUM",
            "15M",
            "DEVELOPING",
            value={"macd_histogram": 0.1, "macd_histogram_slope": -0.02},
            model="SPOT_V4_SOP_MOMENTUM_PACKET_V1",
        ),
        _item(
            "RSI_MACD_MOMENTUM",
            "5M",
            "CONTRADICT",
            role="CONFIRMATION",
            value={"macd_histogram": -0.1},
            model="SPOT_V4_SOP_MOMENTUM_PACKET_V1",
        ),
    ])
    assert result["thesis_state"] == "PULLBACK_HEALTHY"
    assert result["price_phase"] == "PULLBACK"
    assert result["all_indicators_must_agree"] is False
    assert result["contradictions"]
    assert result["blocking_conflicts"] == []


def test_bounce_developing_requires_more_participation():
    result = _resolve([
        _item(
            "TRENDLINE20_DYNAMIC_GEOMETRY",
            "1H",
            "CONFIRM",
            value={"location_state": "HOLD", "adverse": False},
            model="TV_TRENDLINE20_CLOSE_BODY_REFERENCE",
        ),
        _item("ENTRY_STRUCTURE", "15M", "DEVELOPING", value={"event": "RECLAIM"}),
        _item("EXECUTION_STRUCTURE", "5M", "CONFIRM", value={"event": "CHOCH"}),
    ])
    assert result["thesis_state"] == "BOUNCE_DEVELOPING"
    assert "FLOW_OR_RVOL_EXPANSION" in result["next_evidence_needed"]


def test_bounce_confirming_when_flow_is_present_but_entry_quality_missing():
    result = _resolve([
        _item(
            "TRENDLINE20_DYNAMIC_GEOMETRY",
            "1H",
            "CONFIRM",
            value={"location_state": "RECLAIM", "adverse": False},
            model="TV_TRENDLINE20_CLOSE_BODY_REFERENCE",
        ),
        _item("ENTRY_STRUCTURE", "15M", "CONFIRM", value={"event": "RECLAIM_CONFIRMED"}),
        _item("EXECUTION_STRUCTURE", "5M", "CONFIRM", value={"event": "CHOCH_CONFIRMED"}),
        _item("TAKER_FLOW", "5M", "CONFIRM", value={"flow_state": "BUY_AGGRESSION"}),
    ])
    assert result["thesis_state"] == "BOUNCE_CONFIRMING"
    assert "ANTI_CHASE_AND_ROOM_EVIDENCE" in result["next_evidence_needed"]


def test_reacceleration_requires_structure_flow_and_entry_quality():
    result = _resolve([
        _item("ENTRY_STRUCTURE", "15M", "CONFIRM", value={"event": "BOS_CONFIRMED"}),
        _item(
            "EXECUTION_STRUCTURE",
            "5M",
            "CONFIRM",
            value={"MICRO_HL": True, "BOS": True},
        ),
        _item("TAKER_FLOW", "5M", "CONFIRM", value={"flow_state": "BUY_AGGRESSION"}),
        _item(
            "ENTRY_QUALITY",
            "15M",
            "CONFIRM",
            value={"anti_chase_pass": True, "room_pass": True},
        ),
    ])
    assert result["thesis_state"] == "REACCELERATION_CONFIRMED"
    assert result["price_phase"] == "REACCELERATION"
    assert result["next_evidence_needed"] == []


def test_correction_risk_requires_break_damage_and_sell_expansion():
    result = _resolve([
        _item(
            "TRENDLINE20_DYNAMIC_GEOMETRY",
            "15M",
            "CONTRADICT",
            value={
                "break_confirmed": True,
                "adverse": True,
                "location_state": "BREAKDOWN",
            },
            model="TV_TRENDLINE20_CLOSE_BODY_REFERENCE",
        ),
        _item("ENTRY_STRUCTURE", "15M", "CONTRADICT"),
        _item(
            "TAKER_FLOW",
            "5M",
            "CONTRADICT",
            value={"flow_state": "SELL_EXPANDING"},
        ),
    ])
    assert result["thesis_state"] == "CORRECTION_RISK"
    assert result["price_phase"] == "CORRECTION_ACTIVE"


def test_trendline_break_does_not_require_full_reversal_proof():
    result = _resolve([
        _item(
            "TRENDLINE20_DYNAMIC_GEOMETRY",
            "15M",
            "CONTRADICT",
            value={
                "break_confirmed": True,
                "adverse": True,
                "location_state": "BREAKDOWN",
            },
            model="TV_TRENDLINE20_CLOSE_BODY_REFERENCE",
        ),
    ])
    assert result["thesis_state"] == "TRENDLINE_BREAK"
    assert "STRUCTURE_REVALIDATION" in result["next_evidence_needed"]


def test_failed_reclaim_has_precedence():
    result = _resolve([
        _item(
            "TRENDLINE20_DYNAMIC_GEOMETRY",
            "15M",
            "CONTRADICT",
            value={
                "break_confirmed": True,
                "adverse": True,
                "location_state": "FAILED_RECLAIM",
            },
            model="TV_TRENDLINE20_CLOSE_BODY_REFERENCE",
        ),
        _item("ENTRY_STRUCTURE", "15M", "CONFIRM"),
    ])
    assert result["thesis_state"] == "FAILED_RECLAIM"


def test_structure_reversal_requires_htf_and_entry_damage():
    result = _resolve([
        _item("PARENT_THESIS_STRUCTURE", "1H", "CONTRADICT"),
        _item("ENTRY_STRUCTURE", "15M", "CONTRADICT"),
    ])
    assert result["thesis_state"] == "STRUCTURE_REVERSAL"
    assert result["price_phase"] == "STRUCTURE_REVERSAL"


def test_hard_blocker_produces_unresolved_not_fake_bearish_thesis():
    result = _resolve([
        _item(
            "PARENT_THESIS_REQUIREMENT",
            "1H",
            "UNAVAILABLE",
            role="HARD_REQUIREMENT",
        ),
        _item("RSI_MACD_MOMENTUM", "15M", "CONFIRM"),
    ])
    assert result["resolver_status"] == "UNRESOLVED_BLOCKING_CONFLICT"
    assert result["thesis_state"] is None
    assert result["price_phase"] == "UNRESOLVED"
    assert result["blocking_conflicts"]
    assert result["next_evidence_needed"][0].startswith("RESOLVE_BLOCKING_")


def test_nonblocking_context_contradiction_does_not_block_pullback():
    result = _resolve([
        _item(
            "MARKET_CONTEXT",
            "MARKET",
            "CONTRADICT",
            role="CONTEXT_RISK_MODIFIER",
        ),
        _item("NATIVE_HTF_STRUCTURE", "4H", "CONFIRM"),
        _item("PARENT_THESIS_STRUCTURE", "1H", "CONFIRM"),
        _item(
            "TRENDLINE20_DYNAMIC_GEOMETRY",
            "1H",
            "CONFIRM",
            value={"location_state": "HOLD", "adverse": False},
            model="TV_TRENDLINE20_CLOSE_BODY_REFERENCE",
        ),
        _item("RSI_MACD_MOMENTUM", "15M", "DEVELOPING"),
    ])
    assert result["thesis_state"] == "PULLBACK_HEALTHY"
    assert result["blocking_conflicts"] == []
    assert result["non_blocking_risks"]


def test_no_score_vote_or_trade_mutation_authority():
    result = _resolve([])
    assert result["thesis_state"] == "RANGE_NO_EDGE"
    assert result["score"] is None
    assert result["vote"] is None
    assert result["decision_authority"] == "RESEARCH_SHADOW_ONLY"
    assert result["execution_effect"] == "NONE"
    assert result["ready_mutation"] is False
    assert result["paper_mutation"] is False
    assert result["telegram_mutation"] is False
    assert result["be_mutation"] is False
    assert result["live_order_change"] is False


def test_deterministic_evidence_order_is_independent_of_input_order():
    items = [
        _item("ENTRY_STRUCTURE", "15M", "CONFIRM"),
        _item("NATIVE_HTF_STRUCTURE", "4H", "CONFIRM"),
        _item("RSI_MACD_MOMENTUM", "1H", "CONFIRM"),
    ]
    a = _resolve(items)
    b = _resolve(list(reversed(items)))
    assert a["thesis_state"] == b["thesis_state"]
    assert a["confirmations"] == b["confirmations"]
    assert a["next_evidence_needed"] == b["next_evidence_needed"]
