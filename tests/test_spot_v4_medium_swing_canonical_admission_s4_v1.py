from __future__ import annotations

from copy import deepcopy

from screener_v33.spot_v4.canonical_bs_plan_ready_v1 import (
    build_canonical_plan_registry,
)
from screener_v33.spot_v4.final_target_exit_plan_research_v1 import (
    build_target_exit_registry,
)
from screener_v33.spot_v4.ready_authority_cutover_v1 import make_authority_state

NOW = "2026-10-07T00:10:00Z"
UPSTREAM_AT = "2026-10-07T00:09:50Z"


def _qualification(lane="MEDIUM"):
    return {
        "qualification_id": "FQ-1",
        "opportunity_id": "UO-1",
        "generation_id": "UG-2",
        "generation_seq": 2,
        "market_context_id": "MC-2",
        "symbol": "TESTUSDT",
        "side": "LONG",
        "lane": lane,
        "strategy_id": None,
        "profile_id": None,
        "entry_policy_id": "EP-1",
        "evaluated_at": UPSTREAM_AT,
        "qualification_status": "QUALIFIED_RESEARCH_CANDIDATE",
        "qualification_pass": True,
        "candidate_entry_reference": 100.0,
        "candidate_invalidation": {
            "scope": "GENERATION",
            "anchor": {"price": 98.0, "timeframe": "15m"},
        },
        "phase5_generation_invalidation": {
            "scope": "GENERATION",
            "anchor": {"price": 98.0, "timeframe": "15m"},
        },
        "phase5_thesis_invalidation_reference": {
            "scope": "THESIS",
            "anchor": {"price": 95.0, "timeframe": "4h"},
        },
        "generation_risk_pct": 2.0,
        "selected_structural_risk_pct": 2.0,
        "invalidation_selection": {
            "policy_id": "LANE_AWARE_STRUCTURAL_INVALIDATION_V1",
            "selected_timeframe": "15m",
        },
        "room_evidence": {"room_pct": 12.0},
        "risk_policy": {"generation_risk_pct": 2.0, "risk_max_pct": 3.0},
        "owner_conflict": {"conflict": False},
        "liquidity": {"exchange_status": "TRADING"},
        "active_resistance_gate": {
            "gate_pass": True,
            "state": "CLEAR_NO_ACTIVE_RESISTANCE_CONFLICT",
        },
        "entry_support_resistance_geometry": {
            "available": True,
            "causal_boundary_verified": True,
            "market_data_as_of": UPSTREAM_AT,
            "nearest_resistance": {
                "direction": "RESISTANCE",
                "state": "ACTIVE",
                "timeframe": "15m",
                "zone_id": "fixture:p72:resistance:1",
                "available_at": "2026-10-07T00:09:00Z",
                "bottom": 102.0,
                "base_price": 103.0,
                "top": 104.0,
            },
        },
        "momentum_flow_gate": {
            "gate_pass": True,
            "state": "MOMENTUM_FLOW_HEALTHY",
        },
        "execution_readiness_gate": {
            "gate_pass": True,
            "state": "EXECUTION_READY_NORMAL_RETEST",
            "mode": "NORMAL_RETEST",
            "causal_boundary_verified": True,
        },
        "anti_chase": {"state": "CLEAR"},
        "reason_codes": ["PHASE5_ENTRYABLE"],
    }


def _qualification_state(lane="MEDIUM"):
    return {
        "model": "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1",
        "schema_version": "1.8.0",
        "evaluated_at": UPSTREAM_AT,
        "contexts": [_qualification(lane)],
    }


def _parent_state(lane="MEDIUM", *, state="ACTIVE", eligible=True, gid="UG-2"):
    thesis_id = "TH-1"
    return {
        "model": "SPOT_V4_LANE_PARENT_THESIS_LIFECYCLE_V1",
        "schema_version": "1.1.0",
        "evaluated_at": UPSTREAM_AT,
        "decision_authority": "CANONICAL_MEDIUM_SWING_PARENT_THESIS",
        "canonical_dependency": "MEDIUM_SWING_PARENT_THESIS",
        "canonical_consumer_gate": "PHASE7_PHASE8_CANONICAL_ADMISSION",
        "shadow_only": False,
        "contexts": [{
            "opportunity_id": "UO-1",
            "generation_id": gid,
            "market_context_id": "MC-2",
            "symbol": "TESTUSDT",
            "side": "LONG",
            "lane": lane,
            "thesis_id": thesis_id,
            "thesis_state": state,
            "canonical_parent_eligible": eligible,
            "fresh_generation_required": False,
            "stale_generation_reuse_blocked": False,
            "new_thesis_required": False,
            "canonical_identity": {
                "opportunity_id": "UO-1",
                "generation_id": gid,
                "market_context_id": "MC-2",
                "lane": lane,
                "thesis_id": thesis_id,
            },
        }],
    }


def _timing_state(lane="MEDIUM", *, ready=True, timing_id="LT-1"):
    return {
        "model": "SPOT_V4_LANE_ENTRY_TIMING_V1",
        "schema_version": "1.1.0",
        "evaluated_at": UPSTREAM_AT,
        "decision_authority": "CANONICAL_MEDIUM_SWING_LANE_ENTRY_TIMING",
        "canonical_dependency": "MEDIUM_SWING_LANE_ENTRY_TIMING",
        "canonical_consumer_gate": "PHASE7_PHASE8_CANONICAL_ADMISSION",
        "shadow_only": False,
        "contexts": [{
            "opportunity_id": "UO-1",
            "generation_id": "UG-2",
            "market_context_id": "MC-2",
            "symbol": "TESTUSDT",
            "side": "LONG",
            "lane": lane,
            "timing_id": timing_id,
            "parent_thesis_id": "TH-1",
            "timing_status": "ENTRY_TIMING_READY" if ready else "WAIT_15M_ACCEPTANCE",
            "entry_window_open": ready,
            "canonical_timing_eligible": ready,
            "canonical_identity": {
                "opportunity_id": "UO-1",
                "generation_id": "UG-2",
                "market_context_id": "MC-2",
                "lane": lane,
                "timing_id": timing_id,
                "parent_thesis_id": "TH-1",
            },
        }],
    }


def _phase7(lane="MEDIUM", *, parent=None, timing=None):
    return build_target_exit_registry(
        qualification_state=_qualification_state(lane),
        tick_size_by_symbol={"TESTUSDT": 0.01},
        parent_thesis_state=parent,
        lane_entry_timing_state=timing,
        evaluated_at=NOW,
        prior_state={
            "activation_watermark": "2026-10-07T00:00:00Z",
            "pre_activation_qualified_keys": [],
            "contexts": [],
        },
    )


def _market_state():
    return {
        "model": "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
        "schema_version": "1.0.0",
        "evaluated_at": UPSTREAM_AT,
        "contexts": [{
            "opportunity_id": "UO-1",
            "market_context_id": "MC-2",
            "symbol": "TESTUSDT",
            "context_complete": True,
            "causal_boundary_verified": True,
            "market_data_as_of": UPSTREAM_AT,
            "macro_regime": "NEUTRAL",
            "btc": {},
            "usdt_d": {},
            "relative_strength": {},
            "coin_context": {},
            "source_cutoffs": {},
        }],
    }


def _opportunity_state():
    return {
        "model": "SPOT_V4_UNIFIED_OPPORTUNITY_V1",
        "schema_version": "1.0.0",
        "evaluated_at": UPSTREAM_AT,
        "opportunities": [{
            "opportunity_id": "UO-1",
            "symbol": "TESTUSDT",
            "side": "LONG",
            "source_class": "PURE_BS",
            "sources": ["PURE_BS"],
            "source_count": 1,
            "source_provenance": [],
        }],
    }


def _authority():
    return make_authority_state(
        cutover_at="2026-10-07T00:05:00Z",
        activated_at="2026-10-07T00:05:01Z",
        deployed_source_sha="a" * 40,
    )


def _phase8(target_state, lane="MEDIUM", *, parent=None, timing=None, prior=None, now=NOW):
    return build_canonical_plan_registry(
        target_exit_state=target_state,
        qualification_state=_qualification_state(lane),
        market_context_state=_market_state(),
        opportunity_state=_opportunity_state(),
        parent_thesis_state=parent,
        lane_entry_timing_state=timing,
        prior_state=(
            {
                "activation_watermark": "2026-10-07T00:00:00Z",
                "pre_activation_complete_keys": [],
                "contexts": [],
            }
            if prior is None
            else prior
        ),
        authority_state=_authority(),
        evaluated_at=now,
    )


def test_fast_bypasses_parent_timing_and_plan_shape_stays_unmodified():
    target = _phase7("FAST")
    target_row = target["contexts"][0]
    assert target_row["target_exit_status"] == "TARGET_EXIT_PLAN_RESEARCH_CANDIDATE"
    assert target_row["canonical_admission"]["status"] == "FAST_PARENT_TIMING_BYPASS"

    ready = _phase8(target, "FAST")
    row = ready["contexts"][0]
    assert row["plan_status"] == "CANONICAL_READY"
    assert "canonical_admission" not in row["plan"]


def test_medium_exact_parent_and_timing_gate_phase7_then_ready():
    parent = _parent_state("MEDIUM")
    timing = _timing_state("MEDIUM")
    target = _phase7("MEDIUM", parent=parent, timing=timing)
    target_row = target["contexts"][0]

    assert target_row["target_exit_status"] == "TARGET_EXIT_PLAN_RESEARCH_CANDIDATE"
    assert target_row["canonical_parent_thesis_id"] == "TH-1"
    assert target_row["canonical_lane_entry_timing_id"] == "LT-1"
    assert target_row["canonical_admission"]["eligible"] is True

    ready = _phase8(target, "MEDIUM", parent=parent, timing=timing)
    row = ready["contexts"][0]
    assert row["plan_status"] == "CANONICAL_READY"
    assert row["canonical_ready"] is True
    assert row["plan"]["canonical_admission"]["identity"]["parent_thesis_id"] == "TH-1"
    assert row["plan"]["canonical_admission"]["identity"]["lane_entry_timing_id"] == "LT-1"


def test_swing_closed_timing_blocks_phase7_plan_materialization():
    target = _phase7(
        "SWING",
        parent=_parent_state("SWING"),
        timing=_timing_state("SWING", ready=False),
    )
    row = target["contexts"][0]
    assert row["target_exit_status"] == "WAIT_CANONICAL_ADMISSION_DEPENDENCY"
    assert row["target_exit_complete"] is False
    assert row["reason_codes"] == ["LANE_ENTRY_TIMING_NOT_OPEN"]


def test_phase8_revalidates_timing_id_and_blocks_race_before_first_ready():
    parent = _parent_state("MEDIUM")
    phase7_timing = _timing_state("MEDIUM", timing_id="LT-OLD")
    target = _phase7("MEDIUM", parent=parent, timing=phase7_timing)

    current_timing = _timing_state("MEDIUM", timing_id="LT-NEW")
    ready = _phase8(target, "MEDIUM", parent=parent, timing=current_timing)
    row = ready["contexts"][0]

    assert row["plan_status"] == "WAIT_CANONICAL_ADMISSION_DEPENDENCY"
    assert row["canonical_ready"] is False
    assert row["reason_codes"] == ["PHASE7_CURRENT_ADMISSION_IDENTITY_MISMATCH"]


def test_phase8_blocks_parent_degradation_after_phase7():
    parent = _parent_state("MEDIUM")
    timing = _timing_state("MEDIUM")
    target = _phase7("MEDIUM", parent=parent, timing=timing)

    degraded = _parent_state("MEDIUM", state="DEGRADED", eligible=False)
    ready = _phase8(target, "MEDIUM", parent=degraded, timing=timing)
    row = ready["contexts"][0]

    assert row["plan_status"] == "WAIT_CANONICAL_ADMISSION_DEPENDENCY"
    assert row["canonical_ready"] is False
    assert row["reason_codes"] == ["PARENT_THESIS_NOT_ACTIVE"]


def test_stale_parent_generation_cannot_materialize_medium_phase7():
    target = _phase7(
        "MEDIUM",
        parent=_parent_state("MEDIUM", gid="UG-OLD"),
        timing=_timing_state("MEDIUM"),
    )
    row = target["contexts"][0]
    assert row["target_exit_status"] == "WAIT_CANONICAL_ADMISSION_DEPENDENCY"
    assert row["reason_codes"] == ["EXACT_PARENT_THESIS_MISSING"]


def test_existing_ready_remains_immutable_if_parent_timing_later_disappear():
    parent = _parent_state("MEDIUM")
    timing = _timing_state("MEDIUM")
    target = _phase7("MEDIUM", parent=parent, timing=timing)
    first = _phase8(target, "MEDIUM", parent=parent, timing=timing)
    before = deepcopy(first["contexts"][0])

    target2 = deepcopy(target)
    target2["evaluated_at"] = "2026-10-07T00:14:50Z"
    second = _phase8(
        target2,
        "MEDIUM",
        parent=None,
        timing=None,
        prior=first,
        now="2026-10-07T00:15:00Z",
    )
    after = second["contexts"][0]

    assert after["plan_status"] == "CANONICAL_READY"
    assert after["plan_hash"] == before["plan_hash"]
    assert after["decision_at"] == before["decision_at"]
    assert second["counts"]["canonical_ready_registry"] == 1


def test_disconnected_parent_consumer_gate_fails_closed():
    parent = _parent_state("MEDIUM")
    parent["canonical_consumer_gate"] = "NOT_CONNECTED_UNTIL_PR916_S4"
    target = _phase7(
        "MEDIUM",
        parent=parent,
        timing=_timing_state("MEDIUM"),
    )
    row = target["contexts"][0]
    assert row["target_exit_status"] == "WAIT_CANONICAL_ADMISSION_DEPENDENCY"
    assert row["reason_codes"] == ["PARENT_CONSUMER_GATE_NOT_CONNECTED"]


def test_s5_alice_failed_generation_reuse_is_forbidden_even_if_parent_flag_is_malformed():
    parent = _parent_state("SWING")
    row = parent["contexts"][0]
    row["execution_failed_generation_id"] = "UG-2"
    row["canonical_parent_eligible"] = True
    row["fresh_generation_required"] = False
    row["stale_generation_reuse_blocked"] = False

    target = _phase7(
        "SWING",
        parent=parent,
        timing=_timing_state("SWING"),
    )
    item = target["contexts"][0]

    assert item["target_exit_status"] == "WAIT_CANONICAL_ADMISSION_DEPENDENCY"
    assert item["reason_codes"] == ["STALE_EXECUTION_GENERATION_REUSE_FORBIDDEN"]
    assert item["canonical_admission"]["failed_generation_id"] == "UG-2"


def test_s5_alice_fresh_g2_reentry_keeps_parent_thesis_and_can_reach_ready():
    parent = _parent_state("SWING")
    row = parent["contexts"][0]
    row["execution_failed_generation_id"] = "UG-1"
    row["last_execution_generation_id"] = "UG-2"
    row["successful_reentry_count"] = 1
    row["canonical_parent_eligible"] = True
    row["fresh_generation_required"] = False
    row["stale_generation_reuse_blocked"] = False

    timing = _timing_state("SWING")
    target = _phase7("SWING", parent=parent, timing=timing)
    phase7 = target["contexts"][0]

    assert phase7["target_exit_status"] == "TARGET_EXIT_PLAN_RESEARCH_CANDIDATE"
    assert phase7["canonical_admission"]["eligible"] is True
    assert phase7["canonical_admission"]["identity"]["generation_id"] == "UG-2"
    assert phase7["canonical_admission"]["identity"]["parent_thesis_id"] == "TH-1"

    ready = _phase8(target, "SWING", parent=parent, timing=timing)
    item = ready["contexts"][0]
    assert item["plan_status"] == "CANONICAL_READY"
    assert item["plan"]["canonical_admission"]["identity"]["generation_id"] == "UG-2"
    assert item["plan"]["canonical_admission"]["identity"]["parent_thesis_id"] == "TH-1"


def test_s5_fresh_generation_required_state_cannot_admit_same_child():
    parent = _parent_state("MEDIUM")
    row = parent["contexts"][0]
    row["execution_failed_generation_id"] = "UG-1"
    row["fresh_generation_required"] = True
    row["canonical_parent_eligible"] = True

    target = _phase7(
        "MEDIUM",
        parent=parent,
        timing=_timing_state("MEDIUM"),
    )
    item = target["contexts"][0]

    assert item["target_exit_status"] == "WAIT_CANONICAL_ADMISSION_DEPENDENCY"
    assert item["reason_codes"] == ["FRESH_GENERATION_REQUIRED_FOR_REENTRY"]
    assert item["canonical_admission"]["failed_generation_id"] == "UG-1"


def test_s5_lsk_terminal_parent_requires_new_thesis_and_blocks_admission():
    parent = _parent_state("SWING", state="INVALID", eligible=False)
    row = parent["contexts"][0]
    row["new_thesis_required"] = True
    row["canonical_parent_eligible"] = False

    target = _phase7(
        "SWING",
        parent=parent,
        timing=_timing_state("SWING"),
    )
    item = target["contexts"][0]

    assert item["target_exit_status"] == "WAIT_CANONICAL_ADMISSION_DEPENDENCY"
    assert item["reason_codes"] == ["PARENT_THESIS_TERMINAL_NEW_THESIS_REQUIRED"]
    assert item["canonical_admission"]["dependency_state"] == "INVALID"


def test_s5_pha_15m_reset_remains_wait_and_preserves_timing_reason():
    timing = _timing_state("SWING", ready=False)
    row = timing["contexts"][0]
    row["timing_status"] = "WAIT_15M_RESET"
    row["reason_codes"] = ["15M_STRUCTURE_RESET_REQUIRED"]

    target = _phase7(
        "SWING",
        parent=_parent_state("SWING"),
        timing=timing,
    )
    item = target["contexts"][0]

    assert item["target_exit_status"] == "WAIT_CANONICAL_ADMISSION_DEPENDENCY"
    assert item["reason_codes"] == ["LANE_ENTRY_TIMING_NOT_OPEN"]
    assert item["canonical_admission"]["dependency_state"] == "WAIT_15M_RESET"
    assert item["canonical_admission"]["dependency_reason_codes"] == [
        "15M_STRUCTURE_RESET_REQUIRED"
    ]


def test_s5_rlc_5m_opposition_blocks_child_not_parent_and_preserves_reason():
    parent = _parent_state("SWING")
    timing = _timing_state("SWING", ready=False)
    row = timing["contexts"][0]
    row["timing_status"] = "WAIT_5M_MICRO_EXECUTION"
    row["reason_codes"] = [
        "5M_EXPLICIT_BEARISH_STRUCTURE_BLOCKS_CHILD_NOT_PARENT",
        "WAIT_COOLING",
    ]

    target = _phase7(
        "SWING",
        parent=parent,
        timing=timing,
    )
    item = target["contexts"][0]

    assert parent["contexts"][0]["thesis_state"] == "ACTIVE"
    assert parent["contexts"][0]["canonical_parent_eligible"] is True
    assert item["target_exit_status"] == "WAIT_CANONICAL_ADMISSION_DEPENDENCY"
    assert item["reason_codes"] == ["LANE_ENTRY_TIMING_NOT_OPEN"]
    assert item["canonical_admission"]["dependency_state"] == "WAIT_5M_MICRO_EXECUTION"
    assert item["canonical_admission"]["dependency_reason_codes"] == [
        "5M_EXPLICIT_BEARISH_STRUCTURE_BLOCKS_CHILD_NOT_PARENT",
        "WAIT_COOLING",
    ]
