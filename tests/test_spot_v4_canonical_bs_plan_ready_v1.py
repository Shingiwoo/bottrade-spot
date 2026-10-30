from __future__ import annotations

from copy import deepcopy

import pytest

from screener_v33.spot_v4.canonical_bs_plan_ready_v1 import (
    AUTHORITY_MODE,
    MODEL,
    build_canonical_plan_registry,
    build_ready_feed,
    classify_canonical_plan_changes,
)
from screener_v33.spot_v4.ready_authority_cutover_v1 import (
    NEW_READY_OWNER,
    make_authority_state,
)

NOW = "2026-09-22T11:00:00Z"


def _opportunity_state():
    return {
        "model": "SPOT_V4_UNIFIED_OPPORTUNITY_V1",
        "schema_version": "1.0.0",
        "evaluated_at": "2026-09-22T10:59:40Z",
        "opportunities": [{
            "opportunity_id": "UO-1",
            "symbol": "TESTUSDT",
            "side": "LONG",
            "first_seen_at": "2026-09-22T10:00:00Z",
            "source_class": "BOTH",
            "sources": ["PURE_BS", "FRESH_ROTATION"],
            "source_count": 2,
            "source_provenance": [{
                "source": "PURE_BS",
                "payload": {"peak_move_pct": 99.0},
            }],
        }],
    }


def _market_state():
    return {
        "model": "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
        "schema_version": "1.0.0",
        "observed_at": "2026-09-22T10:59:41Z",
        "contexts": [{
            "opportunity_id": "UO-1",
            "market_context_id": "MC-1",
            "symbol": "TESTUSDT",
            "context_complete": True,
            "causal_boundary_verified": True,
            "market_data_as_of": "2026-09-22T10:59:40Z",
            "observed_at": "2026-09-22T10:59:41Z",
            "macro_regime": "BTC_NEUTRAL_USDTD_FALLING",
            "btc": {"btc_stress_state": "NEUTRAL"},
            "usdt_d": {"usdt_d_context_complete": True},
            "relative_strength": {"relative_strength_1h_state": "OUTPERFORMING"},
            "market_pressure_resilience": {
                "model": "SPOT_V4_MARKET_PRESSURE_RESILIENCE_V2",
                "primary_timeframe": "5m",
                "resilience_class": "COUNTER_MARKET_LEADER",
                "resilience_score": 100.0,
                "hard_gate": False,
                "used_for_decision": False,
                "decision_authority": "NONE",
                "risk_off_frames": ["5m", "15m", "1h"],
            },
            "coin_context": {"from_1h_high_pct": -5.0},
            "source_cutoffs": {"coin_closed_bar_cutoff_at": "2026-09-22T10:59:39Z"},
        }],
    }


def _qualification_state():
    return {
        "model": "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1",
        "schema_version": "1.1.0",
        "evaluated_at": "2026-09-22T10:59:50Z",
        "contexts": [{
            "qualification_id": "FQ-1",
            "opportunity_id": "UO-1",
            "generation_id": "UG-1",
            "generation_seq": 1,
            "generation_source": "SONAR_ACTIONABLE_CANONICAL_BRIDGE",
            "sonar_request_id": "SGR-S5",
            "sonar_decision_id": "SD-S5",
            "fast_strength_episode_id": "FSI-S5",
            "sonar_action": "DIRECT_ENTRY",
            "sonar_decision_at": "2026-09-22T10:59:45Z",
            "sonar_evaluated_at": "2026-09-22T10:59:50Z",
            "entry_policy_id": "EP-1",
            "market_context_id": "MC-1",
            "symbol": "TESTUSDT",
            "side": "LONG",
            "lane": "FAST",
            "strategy_id": "MOMENTUM",
            "profile_id": "FAST_EXPLOSIVE",
            "qualification_status": "QUALIFIED_RESEARCH_CANDIDATE",
            "candidate_entry_reference": 100.0,
            "candidate_invalidation": {
                "scope": "GENERATION",
                "anchor": {"price": 98.0, "timeframe": "5m"},
            },
            "generation_risk_pct": 2.0,
            "selected_structural_risk_pct": 2.0,
            "invalidation_selection": {
                "policy_id": "LANE_AWARE_STRUCTURAL_INVALIDATION_V1",
                "selected_timeframe": "5m",
            },
            "active_resistance_gate": {
                "policy": "CAUSAL_ACTIVE_RESISTANCE_ENTRY_GATE_V1",
                "gate_pass": True,
                "state": "CLEAR_NO_ACTIVE_RESISTANCE_CONFLICT",
            },
            "momentum_flow_gate": {
                "policy": "FRESH_ENTRY_MOMENTUM_FLOW_GUARD_V1",
                "gate_pass": True,
                "state": "MOMENTUM_FLOW_HEALTHY",
                "closed_bar_only": True,
            },
            "execution_readiness_gate": {
                "policy": "ADAPTIVE_15M_5M_EXECUTION_READINESS_V1",
                "gate_pass": True,
                "state": "EXECUTION_READY_NORMAL_RETEST",
                "mode": "NORMAL_RETEST",
                "causal_boundary_verified": True,
            },
            "anti_chase": {"state": "CLEAR"},
            "room_evidence": {"room_pct": 12.0},
            "risk_policy": {"generation_risk_pct": 2.0, "risk_max_pct": 3.0},
            "owner_conflict": {"state": None, "conflict": False},
            "liquidity": {"exchange_status": "TRADING", "bid_price": 99.9, "ask_price": 100.0},
            "reason_codes": ["PHASE5_ENTRYABLE", "MINIMUM_ROOM_MET"],
        }],
    }


def _target_state(status="TARGET_EXIT_PLAN_RESEARCH_CANDIDATE"):
    return {
        "model": "SPOT_V4_FINAL_TARGET_EXIT_PLAN_RESEARCH_V1",
        "schema_version": "1.1.0",
        "evaluated_at": "2026-09-22T10:59:55Z",
        "contexts": [{
            "target_exit_plan_id": "TE-1",
            "qualification_id": "FQ-1",
            "opportunity_id": "UO-1",
            "generation_id": "UG-1",
            "generation_seq": 1,
            "symbol": "TESTUSDT",
            "side": "LONG",
            "lane": "FAST",
            "strategy_id": "MOMENTUM",
            "profile_id": "FAST_EXPLOSIVE",
            "target_exit_status": status,
            "target_exit_complete": status == "TARGET_EXIT_PLAN_RESEARCH_CANDIDATE",
            "target_plan": {
                "entry_reference": 100.0,
                "structural_invalidation": 98.0,
                "risk_pct": 2.0,
                "minimum_tp1_pct": 4.0,
                "room_pct": 12.0,
                "tick_size": 0.01,
                "target_count": 3,
                "targets": [
                    {"level": 1, "price": 104.0, "return_pct": 4.0, "rr": 2.0},
                    {"level": 2, "price": 108.0, "return_pct": 8.0, "rr": 4.0},
                    {"level": 3, "price": 112.0, "return_pct": 12.0, "rr": 6.0},
                ],
            },
            "exit_plan": {
                "exit_policy_id": "STANDARD_60_20_20_REFERENCE_V1",
                "policy_source": "P5B_CANONICAL_PROMOTION_EXISTING_REFERENCE_POLICY",
                "policy_complete": True,
                "allocations": [
                    {"target_level": 1, "fraction": 0.6},
                    {"target_level": 2, "fraction": 0.2},
                ],
                "target_allocation_sum": 0.8,
                "runner_fraction": 0.2,
                "allocation_sum": 1.0,
                "runner_allowed": True,
                "runner_activation_after_target_level": 2,
                "runner_exit_policy_id": "STRUCTURAL_INVALIDATION_ONLY_V1",
                "runner_target_role": "TP3_PLUS_STRUCTURAL_OBJECTIVES_OBSERVATION_ONLY",
                "trailing_allowed": False,
                "break_even_auto_move_allowed": False,
                "forbidden_auto_stop_widening": True,
                "stop_management_policy_id": "STRUCTURAL_INVALIDATION_UNCHANGED_UNTIL_EXIT_V1",
            },
        }],
    }


def _prior_empty():
    return {
        "activation_watermark": "2026-09-22T10:58:00Z",
        "pre_activation_complete_keys": [],
        "contexts": [],
    }


def _authority(cutover_at="2026-09-22T10:59:59Z"):
    return make_authority_state(
        cutover_at=cutover_at,
        activated_at="2026-09-22T11:00:00Z",
        deployed_source_sha="a" * 40,
    )


def _admission_states(lane):
    thesis_id = "TH-1"
    timing_id = "LT-1"
    parent = {
        "model": "SPOT_V4_LANE_PARENT_THESIS_LIFECYCLE_V1",
        "schema_version": "1.1.0",
        "evaluated_at": "2026-09-22T10:59:50Z",
        "decision_authority": "CANONICAL_MEDIUM_SWING_PARENT_THESIS",
        "canonical_dependency": "MEDIUM_SWING_PARENT_THESIS",
        "canonical_consumer_gate": "PHASE7_PHASE8_CANONICAL_ADMISSION",
        "shadow_only": False,
        "contexts": [{
            "opportunity_id": "UO-1",
            "generation_id": "UG-1",
            "market_context_id": "MC-1",
            "symbol": "TESTUSDT",
            "side": "LONG",
            "lane": lane,
            "thesis_id": thesis_id,
            "thesis_state": "ACTIVE",
            "canonical_parent_eligible": True,
            "fresh_generation_required": False,
            "stale_generation_reuse_blocked": False,
            "new_thesis_required": False,
            "canonical_identity": {
                "opportunity_id": "UO-1",
                "generation_id": "UG-1",
                "market_context_id": "MC-1",
                "lane": lane,
                "thesis_id": thesis_id,
            },
        }],
    }
    timing = {
        "model": "SPOT_V4_LANE_ENTRY_TIMING_V1",
        "schema_version": "1.1.0",
        "evaluated_at": "2026-09-22T10:59:50Z",
        "decision_authority": "CANONICAL_MEDIUM_SWING_LANE_ENTRY_TIMING",
        "canonical_dependency": "MEDIUM_SWING_LANE_ENTRY_TIMING",
        "canonical_consumer_gate": "PHASE7_PHASE8_CANONICAL_ADMISSION",
        "shadow_only": False,
        "contexts": [{
            "opportunity_id": "UO-1",
            "generation_id": "UG-1",
            "market_context_id": "MC-1",
            "symbol": "TESTUSDT",
            "side": "LONG",
            "lane": lane,
            "timing_id": timing_id,
            "parent_thesis_id": thesis_id,
            "timing_status": "ENTRY_TIMING_READY",
            "entry_window_open": True,
            "canonical_timing_eligible": True,
            "canonical_identity": {
                "opportunity_id": "UO-1",
                "generation_id": "UG-1",
                "market_context_id": "MC-1",
                "lane": lane,
                "timing_id": timing_id,
                "parent_thesis_id": thesis_id,
            },
        }],
    }
    identity = {
        "opportunity_id": "UO-1",
        "generation_id": "UG-1",
        "market_context_id": "MC-1",
        "lane": lane,
        "parent_thesis_id": thesis_id,
        "lane_entry_timing_id": timing_id,
    }
    return parent, timing, identity


def _build(
    *,
    target=None,
    qualification=None,
    market=None,
    opportunity=None,
    parent=None,
    timing=None,
    prior="default",
    authority=None,
    now=NOW,
):
    return build_canonical_plan_registry(
        target_exit_state=target or _target_state(),
        qualification_state=qualification or _qualification_state(),
        market_context_state=market or _market_state(),
        opportunity_state=opportunity or _opportunity_state(),
        parent_thesis_state=parent,
        lane_entry_timing_state=timing,
        prior_state=_prior_empty() if prior == "default" else prior,
        authority_state=authority,
        evaluated_at=now,
    )


def test_complete_exact_generation_builds_pending_plan_not_ready():
    state = _build()
    row = state["contexts"][0]
    assert state["model"] == MODEL
    assert state["authority_mode"] == "CANONICAL_PENDING"
    assert row["plan_status"] == "CANONICAL_PLAN_CANDIDATE"
    assert row["plan_complete"] is True
    assert row["canonical_ready"] is False
    assert row["immutable"] is False
    assert row["ready_mutation"] is False
    assert row["plan"]["targets"][0]["price"] == pytest.approx(104.0)
    assert row["plan"]["exit_profile"] == "STANDARD_60_20_20_REFERENCE_V1"
    assert row["plan"]["entry_plan"]["entry_reference"] == pytest.approx(100.0)
    assert row["plan"]["invalidation"]["selection"]["policy_id"] == "LANE_AWARE_STRUCTURAL_INVALIDATION_V1"
    assert row["plan"]["invalidation"]["selection"]["selected_timeframe"] == "5m"
    assert row["plan"]["invalidation"]["structural_risk_pct"] == pytest.approx(2.0)
    assert row["plan"]["entry_plan"]["execution_mode"] == "NORMAL_RETEST"
    assert row["plan"]["qualification"]["execution_readiness_gate"]["state"] == "EXECUTION_READY_NORMAL_RETEST"
    assert row["plan"]["qualification"]["active_resistance_gate"]["gate_pass"] is True
    assert row["plan"]["qualification"]["momentum_flow_gate"]["state"] == "MOMENTUM_FLOW_HEALTHY"
    assert row["plan_hash"]
    assert row["signal_id"].startswith("BSP-")


def test_source_provenance_excludes_post_discovery_payload():
    plan = _build()["contexts"][0]["plan"]
    assert "peak_move_pct" not in repr(plan["source_provenance"])
    assert plan["source_provenance"]["sources"] == ["PURE_BS", "FRESH_ROTATION"]


def test_market_pressure_resilience_is_preserved_in_canonical_plan():
    state = _build(authority=_authority())
    plan = state["contexts"][0]["plan"]
    resilience = plan["market_context"]["market_pressure_resilience"]
    assert resilience["model"] == "SPOT_V4_MARKET_PRESSURE_RESILIENCE_V2"
    assert resilience["primary_timeframe"] == "5m"
    assert resilience["resilience_class"] == "COUNTER_MARKET_LEADER"
    assert resilience["hard_gate"] is False
    assert resilience["used_for_decision"] is False
    assert resilience["decision_authority"] == "NONE"


def test_noncomplete_phase7_waits():
    row = _build(target=_target_state("WAIT_FINAL_QUALIFICATION"))["contexts"][0]
    assert row["plan_status"] == "WAIT_TARGET_EXIT_PLAN"
    assert row["plan_complete"] is False


def test_initial_activation_freezes_existing_complete_plan():
    state = build_canonical_plan_registry(
        target_exit_state=_target_state(),
        qualification_state=_qualification_state(),
        market_context_state=_market_state(),
        opportunity_state=_opportunity_state(),
        evaluated_at=NOW,
    )
    row = state["contexts"][0]
    assert state["pre_activation_complete_keys"] == ["UO-1|UG-1"]
    assert row["plan_status"] == "OBSERVE_PRE_ACTIVATION_COMPLETE_PLAN"


def test_requires_exact_qualification_identity():
    q = _qualification_state()
    q["contexts"][0]["generation_id"] = "UG-WRONG"
    row = _build(qualification=q)["contexts"][0]
    assert row["plan_status"] == "WAIT_PLAN_INTEGRITY"
    assert "EXACT_PHASE6_QUALIFICATION_MISSING" in row["reason_codes"]


def test_requires_market_context_id_parity():
    m = _market_state()
    m["contexts"][0]["market_context_id"] = "MC-WRONG"
    row = _build(market=m)["contexts"][0]
    assert row["plan_status"] == "WAIT_PLAN_INTEGRITY"
    assert "MARKET_CONTEXT_ID_MISMATCH" in row["reason_codes"]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("strategy_id", None),
        ("strategy_id", "BREAKOUT"),
        ("profile_id", None),
        ("profile_id", "NO_EDGE_UNCLASSIFIED"),
    ],
)
def test_phase8_unpromoted_strategy_profile_mismatch_does_not_block_ready_assembly(field, value):
    q = _qualification_state()
    q["contexts"][0][field] = value

    row = _build(qualification=q)["contexts"][0]

    assert row["plan_status"] == "CANONICAL_PLAN_CANDIDATE"
    assert row["plan_complete"] is True
    assert "PLAN_ASSEMBLED_CANONICAL_PENDING" in row["reason_codes"]
    assert not any(code in {"STRATEGY_IDENTITY_MISMATCH", "PROFILE_IDENTITY_MISMATCH"} for code in row["reason_codes"])


@pytest.mark.parametrize(
    ("field", "value", "reason"),
    [
        ("symbol", "OTHERUSDT", "SYMBOL_IDENTITY_MISMATCH"),
        ("side", "SHORT", "SIDE_IDENTITY_MISMATCH"),
        ("lane", "MEDIUM", "LANE_IDENTITY_MISMATCH"),
    ],
)
def test_phase8_promoted_canonical_identity_mismatch_still_blocks(field, value, reason):
    q = _qualification_state()
    q["contexts"][0][field] = value

    row = _build(qualification=q)["contexts"][0]

    assert row["plan_status"] == "WAIT_PLAN_INTEGRITY"
    assert row["reason_codes"] == [reason]


def test_rejects_entry_geometry_mismatch():
    t = _target_state()
    t["contexts"][0]["target_plan"]["entry_reference"] = 101.0
    row = _build(target=t)["contexts"][0]
    assert row["plan_status"] == "WAIT_PLAN_INTEGRITY"
    assert "ENTRY_INVALIDATION_GEOMETRY_MISMATCH" in row["reason_codes"]


def test_rejects_bad_exit_allocation_sum():
    t = _target_state()
    t["contexts"][0]["exit_plan"]["allocation_sum"] = 0.8
    row = _build(target=t)["contexts"][0]
    assert row["plan_status"] == "WAIT_PLAN_INTEGRITY"
    assert "EXIT_ALLOCATION_SUM_INVALID" in row["reason_codes"]


def test_candidate_is_frozen_on_repeat_cycle():
    first = _build(now="2026-09-22T11:00:00Z")
    second_target = deepcopy(_target_state())
    second_target["evaluated_at"] = "2026-09-22T11:04:55Z"
    second = _build(
        target=second_target,
        prior=first,
        now="2026-09-22T11:05:00Z",
    )
    before = first["contexts"][0]
    after = second["contexts"][0]
    assert after["plan_hash"] == before["plan_hash"]
    assert after["decision_at"] == before["decision_at"]
    assert after["plan"] == before["plan"]
    assert classify_canonical_plan_changes(first, second) == []


def test_events_are_nonexecuting():
    current = _build()
    events = classify_canonical_plan_changes(None, current)
    assert len(events) == 1
    assert events[0]["event_type"] == "CANONICAL_PLAN_PENDING_INITIALIZED"
    assert events[0]["execution_effect"] == "NONE"
    assert events[0]["ready_mutation"] is False


def test_contract_tuple_is_complete():
    contracts = _build()["contexts"][0]["contract_versions"]
    required = {
        "universe_contract",
        "discovery_contract",
        "opportunity_contract",
        "market_context_contract",
        "lane_strategy_contract",
        "profile_contract",
        "entry_contract",
        "qualification_contract",
        "target_exit_contract",
        "ready_plan_contract",
    }
    assert required <= set(contracts)
    assert "CANONICAL_PENDING" in contracts["ready_plan_contract"]


def test_all_mutation_guards_remain_false():
    state = _build()
    assert state["authority_mode"] == AUTHORITY_MODE
    assert state["decision_authority"] == "NONE"
    assert state["execution_effect"] == "NONE"
    assert state["shadow_only"] is True
    for key in (
        "opportunity_mutation",
        "market_context_mutation",
        "strategy_mutation",
        "entry_mutation",
        "invalidation_mutation",
        "target_mutation",
        "ready_mutation",
        "paper_mutation",
        "telegram_mutation",
        "be_mutation",
        "live_order_change",
    ):
        assert state[key] is False


def test_upstream_staleness_fails_closed():
    t = _target_state()
    t["evaluated_at"] = "2026-09-22T10:00:00Z"
    with pytest.raises(ValueError, match="PHASE8_UPSTREAM_STALE"):
        _build(target=t)


def test_model_mismatch_fails_closed():
    t = _target_state()
    t["model"] = "WRONG"
    with pytest.raises(ValueError, match="PHASE8_TARGET_EXIT_MODEL_MISMATCH"):
        _build(target=t)


def test_incomplete_phase6_wait_row_without_generation_does_not_abort_registry():
    qualification = _qualification_state()
    qualification["contexts"].append({
        "qualification_id": "FQ-WAIT",
        "opportunity_id": "UO-WAIT",
        "generation_id": None,
        "symbol": "WAITUSDT",
        "qualification_status": "WAIT_ENTRY_POLICY",
    })
    state = _build(qualification=qualification)
    assert state["contexts"][0]["plan_status"] == "CANONICAL_PLAN_CANDIDATE"


def test_phase8d_post_cutover_first_assembly_emits_immutable_canonical_ready():
    state = _build(authority=_authority())
    row = state["contexts"][0]
    assert state["authority_mode"] == "CANONICAL_ACTIVE"
    assert state["active_ready_owner"] == NEW_READY_OWNER
    assert state["counts"]["canonical_ready_registry"] == 1
    assert row["plan_status"] == "CANONICAL_READY"
    assert row["canonical_ready"] is True
    assert row["immutable"] is True
    assert row["ready_mutation"] is True
    assert row["decision_authority"] == NEW_READY_OWNER
    assert row["lane"] == "FAST"
    assert row["strategy"] is None
    assert row["profile"] is None
    assert row["plan"]["lane"] == "FAST"
    assert row["plan"]["strategy"] is None
    assert row["plan"]["profile"] is None
    assert row["plan"]["sector_authority"]["lane"]["authority"] == "CANONICAL_ACTIVE"
    assert row["plan"]["sector_authority"]["lane"]["adopted_from"] == "PHASE6_EXACT_GENERATION_LANE_EVIDENCE"
    assert row["plan"]["invalidation"]["canonical_invalidation"] is True
    assert row["plan"]["qualification"]["canonical_qualification"] == "QUALIFIED"
    assert row["candidate_plan_hash"] != row["plan_hash"]


@pytest.mark.parametrize("lane", ["FAST", "MEDIUM", "SWING"])
def test_phase8d_preserves_promoted_canonical_lane(lane):
    q = _qualification_state()
    q["contexts"][0]["lane"] = lane
    q["contexts"][0]["strategy_id"] = None
    q["contexts"][0]["profile_id"] = None
    t = _target_state()
    t["contexts"][0]["lane"] = lane
    t["contexts"][0]["strategy_id"] = None
    t["contexts"][0]["profile_id"] = None
    parent = timing = None
    if lane in {"MEDIUM", "SWING"}:
        parent, timing, identity = _admission_states(lane)
        t["contexts"][0]["market_context_id"] = "MC-1"
        t["contexts"][0]["canonical_parent_thesis_id"] = identity["parent_thesis_id"]
        t["contexts"][0]["canonical_lane_entry_timing_id"] = identity["lane_entry_timing_id"]
        t["contexts"][0]["canonical_admission"] = {
            "required": True,
            "eligible": True,
            "status": "CANONICAL_MEDIUM_SWING_ADMISSION_PASS",
            "reason_code": "CANONICAL_MEDIUM_SWING_ADMISSION_PASS",
            "identity": identity,
        }
    state = _build(
        target=t,
        qualification=q,
        parent=parent,
        timing=timing,
        authority=_authority(),
    )
    row = state["contexts"][0]
    assert row["plan_status"] == "CANONICAL_READY"
    assert row["lane"] == lane
    assert row["plan"]["lane"] == lane
    assert row["plan"]["strategy"] is None
    assert row["plan"]["profile"] is None


def test_phase8d_existing_pre_cutover_candidate_never_promotes_retroactively():
    first = _build(now="2026-09-22T11:00:00Z")
    target = deepcopy(_target_state())
    target["evaluated_at"] = "2026-09-22T11:04:55Z"
    second = _build(
        target=target,
        prior=first,
        authority=_authority("2026-09-22T11:02:00Z"),
        now="2026-09-22T11:05:00Z",
    )
    row = second["contexts"][0]
    assert row["plan_status"] == "CANONICAL_PLAN_CANDIDATE"
    assert row["canonical_ready"] is False
    assert row["decision_at"] == first["contexts"][0]["decision_at"]
    assert second["counts"]["canonical_ready_registry"] == 0


def test_phase8d_ready_is_immutable_when_upstream_later_waits():
    first = _build(authority=_authority(), now="2026-09-22T11:00:00Z")
    target = deepcopy(_target_state("WAIT_FINAL_QUALIFICATION"))
    target["evaluated_at"] = "2026-09-22T11:04:55Z"
    second = _build(
        target=target,
        prior=first,
        authority=_authority(),
        now="2026-09-22T11:05:00Z",
    )
    before = first["contexts"][0]
    after = second["contexts"][0]
    assert after["plan_status"] == "CANONICAL_READY"
    assert after["plan_hash"] == before["plan_hash"]
    assert after["decision_at"] == before["decision_at"]
    assert after["plan"] == before["plan"]
    assert classify_canonical_plan_changes(first, second) == []


def test_phase8d_ready_registry_survives_generation_disappearance():
    first = _build(authority=_authority(), now="2026-09-22T11:00:00Z")
    target = deepcopy(_target_state())
    target["evaluated_at"] = "2026-09-22T11:04:55Z"
    target["contexts"] = []
    second = _build(
        target=target,
        prior=first,
        authority=_authority(),
        now="2026-09-22T11:05:00Z",
    )
    assert second["contexts"] == []
    assert second["counts"]["canonical_ready_registry"] == 1
    assert second["ready_registry"][0]["plan_hash"] == first["ready_registry"][0]["plan_hash"]
    feed = build_ready_feed(second)
    assert feed["signal_count"] == 1
    assert feed["paper_consumer_connected"] is False
    assert feed["telegram_consumer_connected"] is False
    assert feed["be_consumer_connected"] is False


def test_phase8d_ready_event_is_emitted_once():
    first = _build(authority=_authority(), now="2026-09-22T11:00:00Z")
    events = classify_canonical_plan_changes(_prior_empty(), first)
    assert len(events) == 1
    assert events[0]["event_type"] == "CANONICAL_READY_EMITTED"
    assert events[0]["ready_mutation"] is True
    assert events[0]["execution_effect"] == "NONE"

    target = deepcopy(_target_state())
    target["evaluated_at"] = "2026-09-22T11:04:55Z"
    second = _build(
        target=target,
        prior=first,
        authority=_authority(),
        now="2026-09-22T11:05:00Z",
    )
    assert classify_canonical_plan_changes(first, second) == []


def test_phase8d_invalid_authority_state_fails_closed():
    with pytest.raises(ValueError, match="PHASE8_READY_AUTHORITY_STATE_INVALID"):
        _build(authority={"model": "WRONG"})


def test_phase8d_new_generation_after_cutover_can_promote_while_old_candidate_stays_pending():
    first = _build(now="2026-09-22T11:00:00Z")

    qualification = _qualification_state()
    qualification["evaluated_at"] = "2026-09-22T11:04:50Z"
    qualification["contexts"][0]["qualification_id"] = "FQ-2"
    qualification["contexts"][0]["generation_id"] = "UG-2"

    target = _target_state()
    target["evaluated_at"] = "2026-09-22T11:04:55Z"
    target["contexts"][0]["qualification_id"] = "FQ-2"
    target["contexts"][0]["generation_id"] = "UG-2"

    second = _build(
        qualification=qualification,
        target=target,
        prior=first,
        authority=_authority("2026-09-22T11:02:00Z"),
        now="2026-09-22T11:05:00Z",
    )
    row = second["contexts"][0]
    assert row["generation_id"] == "UG-2"
    assert row["plan_status"] == "CANONICAL_READY"
    assert second["counts"]["canonical_ready_registry"] == 1

def test_s5_canonical_ready_freezes_exact_sonar_lineage_without_ready_authority():
    row = _build(authority=_authority())["contexts"][0]
    assert row["plan_status"] == "CANONICAL_READY"
    lineage = row["plan"]["sonar_lineage"]
    assert lineage["generation_source"] == "SONAR_ACTIONABLE_CANONICAL_BRIDGE"
    assert lineage["opportunity_id"] == "UO-1"
    assert lineage["generation_id"] == "UG-1"
    assert lineage["sonar_request_id"] == "SGR-S5"
    assert lineage["sonar_decision_id"] == "SD-S5"
    assert lineage["fast_strength_episode_id"] == "FSI-S5"
    assert lineage["decision_authority"] == "NONE"
    assert lineage["used_for_ready_decision"] is False



def _target_state_runner_v2():
    state = _target_state()
    plan = state["contexts"][0]["exit_plan"]
    plan.update({
        "runner_exit_policy_id": "FRESH_STRUCTURE_RATCHET_MAX_HOLD_V2",
        "runner_structure_timeframe": "5m",
        "runner_higher_timeframe_guard": None,
        "runner_invalidation_floor_target_level": 2,
        "runner_invalidation_fresh_after_activation": True,
        "runner_invalidation_ratchet": "NON_DECREASING_LONG",
        "runner_close_confirmation": "CLOSED_RUNNER_TIMEFRAME_BAR",
        "runner_max_hold_mode": "ELAPSED",
        "runner_max_hold_seconds": 4 * 60 * 60,
        "runner_timezone": "Asia/Jakarta",
        "stop_management_policy_id": "RUNNER_FRESH_STRUCTURE_RATCHET_V2",
    })
    return state


def test_runner_v2_contract_reaches_canonical_plan_candidate():
    state = _build(target=_target_state_runner_v2())
    row = state["contexts"][0]
    assert row["plan_status"] == "CANONICAL_PLAN_CANDIDATE"
    assert row["plan_complete"] is True
    assert row["plan"]["exit_plan"]["runner_exit_policy_id"] == "FRESH_STRUCTURE_RATCHET_MAX_HOLD_V2"
    assert row["plan"]["exit_plan"]["runner_structure_timeframe"] == "5m"


def test_runner_v2_wrong_lane_timeframe_fails_closed():
    target = _target_state_runner_v2()
    target["contexts"][0]["exit_plan"]["runner_structure_timeframe"] = "1h"
    state = _build(target=target)
    row = state["contexts"][0]
    assert row["plan_complete"] is False
    assert "STANDARD_RUNNER_STRUCTURE_TIMEFRAME_INVALID" in row["reason_codes"]
