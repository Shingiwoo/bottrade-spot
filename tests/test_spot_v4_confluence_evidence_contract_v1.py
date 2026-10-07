from __future__ import annotations

import pytest

from screener_v33.spot_v4.confluence_evidence_contract_v1 import (
    DECISION_AUTHORITY,
    EVIDENCE_ROLES,
    EVIDENCE_STATES,
    EXECUTION_EFFECT,
    MODEL,
    SCHEMA_VERSION,
    TIMEFRAME_OWNERSHIP,
    build_contract_snapshot,
    classify_blocking_effect,
    validate_evidence_item,
    validate_exact_identity,
)


def _identity(lane: str = "MEDIUM"):
    return {
        "opportunity_id": "UO-1",
        "generation_id": "UG-1",
        "market_context_id": "MC-1",
        "generation_instance_id": "GI-1",
        "entry_plan_id": "EP-1",
        "symbol": "TESTUSDT",
        "lane": lane,
        "side": "LONG",
    }


def _item(
    *,
    name: str = "STRUCTURE_15M",
    timeframe: str = "15M",
    state: str = "CONFIRM",
    role: str = "HARD_REQUIREMENT",
    freshness: str = "FRESH",
):
    return {
        "evidence_name": name,
        "source_owner": "LANE_ENTRY_TIMING",
        "source_model": "SOURCE_MODEL_V1",
        "source_schema_version": "1.0.0",
        "timeframe": timeframe,
        "source_event_at": "2026-10-07T08:00:00Z" if state != "UNAVAILABLE" else None,
        "observed_at": "2026-10-07T08:01:00Z",
        "state": state,
        "role": role,
        "freshness_status": freshness,
        "causal_boundary_verified": state != "UNAVAILABLE",
        "future_source_read": False,
        "outcome_source_read": False,
        "reason": "fixture",
        "value": {"ok": True},
    }


def test_contract_is_shadow_only_and_has_no_execution_authority():
    payload = build_contract_snapshot(
        identity=_identity(),
        evidence_items=[_item()],
        evaluated_at="2026-10-07T08:02:00Z",
    )
    assert payload["model"] == MODEL
    assert payload["schema_version"] == SCHEMA_VERSION
    assert payload["decision_authority"] == DECISION_AUTHORITY == "RESEARCH_SHADOW_ONLY"
    assert payload["execution_effect"] == EXECUTION_EFFECT == "NONE"
    assert payload["shadow_only"] is True
    for field in (
        "strategy_mutation",
        "profile_mutation",
        "entry_mutation",
        "invalidation_mutation",
        "target_mutation",
        "ready_mutation",
        "paper_mutation",
        "telegram_mutation",
        "be_mutation",
        "live_order_change",
    ):
        assert payload[field] is False


def test_exact_generation_identity_is_required():
    broken = _identity()
    broken["generation_id"] = None
    with pytest.raises(ValueError, match="GENERATION_ID_MISSING"):
        validate_exact_identity(broken)


def test_stronger_generation_instance_and_entry_plan_identity_are_preserved_not_fabricated():
    exact = validate_exact_identity(_identity())
    assert exact["generation_instance_id"] == "GI-1"
    assert exact["entry_plan_id"] == "EP-1"

    base = _identity()
    base.pop("generation_instance_id")
    base.pop("entry_plan_id")
    exact = validate_exact_identity(base)
    assert exact["generation_instance_id"] is None
    assert exact["entry_plan_id"] is None


def test_allowed_states_and_roles_are_frozen():
    assert EVIDENCE_STATES == {
        "CONFIRM",
        "CONTRADICT",
        "NEUTRAL",
        "DEVELOPING",
        "UNAVAILABLE",
    }
    assert EVIDENCE_ROLES == {
        "HARD_REQUIREMENT",
        "CONFIRMATION",
        "CONTEXT_RISK_MODIFIER",
    }


def test_unavailable_is_not_contradiction_but_missing_hard_requirement_can_block():
    effect = classify_blocking_effect(
        state="UNAVAILABLE",
        role="HARD_REQUIREMENT",
        freshness_status="UNAVAILABLE",
    )
    assert effect == "BLOCKING_MISSING_REQUIRED_EVIDENCE"
    item = validate_evidence_item(
        _item(state="UNAVAILABLE", role="HARD_REQUIREMENT", freshness="UNAVAILABLE")
    )
    assert item["state"] == "UNAVAILABLE"
    assert item["blocking_effect"] != "BLOCKING_CONTRADICTION"


def test_context_contradiction_is_non_blocking():
    effect = classify_blocking_effect(
        state="CONTRADICT",
        role="CONTEXT_RISK_MODIFIER",
        freshness_status="FRESH",
    )
    assert effect == "NON_BLOCKING_CONTRADICTION"


def test_hard_requirement_contradiction_is_blocking():
    effect = classify_blocking_effect(
        state="CONTRADICT",
        role="HARD_REQUIREMENT",
        freshness_status="FRESH",
    )
    assert effect == "BLOCKING_CONTRADICTION"


def test_stale_hard_requirement_blocks_as_stale_without_rewriting_state():
    item = validate_evidence_item(
        _item(state="CONFIRM", role="HARD_REQUIREMENT", freshness="STALE")
    )
    assert item["state"] == "CONFIRM"
    assert item["blocking_effect"] == "BLOCKING_STALE_REQUIRED_EVIDENCE"


def test_timeframe_ownership_is_lane_specific_and_1h_is_not_universal_timing_blocker():
    assert TIMEFRAME_OWNERSHIP["FAST"]["entry_structure"] == ("15M",)
    assert TIMEFRAME_OWNERSHIP["FAST"]["execution_precision"] == ("5M",)
    assert TIMEFRAME_OWNERSHIP["MEDIUM"]["setup_context"] == ("4H",)
    assert TIMEFRAME_OWNERSHIP["MEDIUM"]["parent_thesis"] == ("1H",)
    assert TIMEFRAME_OWNERSHIP["SWING"]["setup_context"] == ("D1", "4H")
    assert TIMEFRAME_OWNERSHIP["SWING"]["confirmation"] == ("1H",)
    assert all(
        owner["one_hour_is_universal_timing_hard_blocker"] is False
        for owner in TIMEFRAME_OWNERSHIP.values()
    )


def test_future_source_event_is_rejected():
    item = _item()
    item["source_event_at"] = "2026-10-07T08:02:00Z"
    item["observed_at"] = "2026-10-07T08:01:00Z"
    with pytest.raises(ValueError, match="FUTURE_SOURCE_EVENT_FORBIDDEN"):
        validate_evidence_item(item)


def test_noncausal_evidence_cannot_assert_confirm_or_contradict():
    item = _item()
    item["causal_boundary_verified"] = False
    with pytest.raises(ValueError, match="NONCAUSAL_EVIDENCE_CANNOT_ASSERT_STATE"):
        validate_evidence_item(item)


def test_contract_snapshot_is_deterministic_and_separates_blocking_from_nonblocking():
    items = [
        _item(
            name="BTC_CONTEXT",
            timeframe="MARKET",
            state="CONTRADICT",
            role="CONTEXT_RISK_MODIFIER",
        ),
        _item(
            name="ENTRY_15M",
            timeframe="15M",
            state="CONTRADICT",
            role="HARD_REQUIREMENT",
        ),
        _item(
            name="PARENT_1H",
            timeframe="1H",
            state="CONFIRM",
            role="HARD_REQUIREMENT",
        ),
    ]
    a = build_contract_snapshot(
        identity=_identity(),
        evidence_items=items,
        evaluated_at="2026-10-07T08:03:00Z",
    )
    b = build_contract_snapshot(
        identity=_identity(),
        evidence_items=list(reversed(items)),
        evaluated_at="2026-10-07T08:03:00Z",
    )
    assert a == b
    assert [x["evidence_name"] for x in a["evidence_items"]] == [
        "PARENT_1H",
        "ENTRY_15M",
        "BTC_CONTEXT",
    ]
    assert [x["evidence_name"] for x in a["blocking_conflicts"]] == ["ENTRY_15M"]
    assert [x["evidence_name"] for x in a["non_blocking_risks"]] == ["BTC_CONTEXT"]


def test_duplicate_evidence_key_is_rejected():
    with pytest.raises(ValueError, match="DUPLICATE_EVIDENCE_KEY"):
        build_contract_snapshot(
            identity=_identity(),
            evidence_items=[_item(), _item()],
            evaluated_at="2026-10-07T08:03:00Z",
        )


def test_contract_has_no_score_or_vote_output():
    payload = build_contract_snapshot(
        identity=_identity(),
        evidence_items=[_item()],
        evaluated_at="2026-10-07T08:02:00Z",
    )
    forbidden = {"score", "vote", "weighted_score", "bullish_votes", "bearish_votes"}
    assert forbidden.isdisjoint(payload)
