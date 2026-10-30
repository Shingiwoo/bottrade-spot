from __future__ import annotations

from datetime import UTC, datetime, timedelta

from screener_v33.spot_v4.final_target_exit_plan_research_v1 import (
    MODEL,
    UPSTREAM_MODEL,
    build_target_exit_registry,
)


NOW = datetime(2026, 9, 23, 10, 30, tzinfo=UTC)


def _qualification(lane=None):
    entry = 1.0
    invalid = 0.96
    return {
        "model": UPSTREAM_MODEL,
        "schema_version": "1.3.0",
        "evaluated_at": (NOW - timedelta(seconds=20)).isoformat(),
        "contexts": [
            {
                "qualification_id": "FQ-test",
                "opportunity_id": "UO-test",
                "generation_id": "UG-test",
                "generation_seq": 1,
                "market_context_id": "MC-test",
                "symbol": "TESTUSDT",
                "side": "LONG",
                "lane": lane,
                "strategy_id": None,
                "profile_id": None,
                "qualification_status": "QUALIFIED_RESEARCH_CANDIDATE",
                "candidate_entry_reference": entry,
                "candidate_invalidation": {
                    "anchor": {
                        "price": invalid,
                        "source": "TEST_STRUCTURAL_LOW",
                    }
                },
                "generation_risk_pct": 4.0,
                "selected_structural_risk_pct": 4.0,
                "invalidation_selection": {
                    "policy_id": "LANE_AWARE_STRUCTURAL_INVALIDATION_V1",
                    "selected_timeframe": "5m",
                },
                "room_evidence": None,
                "entry_support_resistance_geometry": {
                    "available": True, "causal_boundary_verified": True,
                    "market_data_as_of": (NOW - timedelta(seconds=20)).isoformat(),
                    "nearest_resistance": {
                        "direction": "RESISTANCE", "state": "ACTIVE",
                        "available_at": (NOW - timedelta(minutes=2)).isoformat(),
                        "bottom": 1.01, "base_price": 1.02, "top": 1.03,
                    },
                },
                "evaluated_at": (NOW - timedelta(seconds=20)).isoformat(),
            }
        ],
    }


def _prior():
    return {
        "model": MODEL,
        "schema_version": "1.1.0",
        "activation_watermark": (NOW - timedelta(hours=1)).isoformat(),
        "pre_activation_qualified_keys": [],
        "contexts": [],
    }


def _parent(lane):
    # Real canonical producer contract, with exact opportunity/generation/
    # context identity. No shadow or synthesized positive admission status.
    return {
        "model": "SPOT_V4_LANE_PARENT_THESIS_LIFECYCLE_V1",
        "evaluated_at": NOW.isoformat(),
        "decision_authority": "CANONICAL_MEDIUM_SWING_PARENT_THESIS",
        "canonical_dependency": "MEDIUM_SWING_PARENT_THESIS",
        "canonical_consumer_gate": "PHASE7_PHASE8_CANONICAL_ADMISSION",
        "shadow_only": False,
        "contexts": [{
            "opportunity_id": "UO-test", "generation_id": "UG-test",
            "market_context_id": "MC-test", "symbol": "TESTUSDT",
            "side": "LONG", "lane": lane,
            "thesis_id": "TH-test", "thesis_state": "ACTIVE",
            "canonical_parent_eligible": True,
            "fresh_generation_required": False,
            "stale_generation_reuse_blocked": False,
            "new_thesis_required": False,
            "canonical_identity": {
                "opportunity_id": "UO-test", "generation_id": "UG-test",
                "market_context_id": "MC-test", "lane": lane,
                "thesis_id": "TH-test",
            },
        }],
    }


def _timing(lane):
    return {
        "model": "SPOT_V4_LANE_ENTRY_TIMING_V1",
        "evaluated_at": NOW.isoformat(),
        "decision_authority": "CANONICAL_MEDIUM_SWING_LANE_ENTRY_TIMING",
        "canonical_dependency": "MEDIUM_SWING_LANE_ENTRY_TIMING",
        "canonical_consumer_gate": "PHASE7_PHASE8_CANONICAL_ADMISSION",
        "shadow_only": False,
        "contexts": [{
            "opportunity_id": "UO-test", "generation_id": "UG-test",
            "market_context_id": "MC-test", "symbol": "TESTUSDT",
            "side": "LONG", "lane": lane,
            "timing_id": "LT-test", "parent_thesis_id": "TH-test",
            "timing_status": "ENTRY_TIMING_READY",
            "entry_window_open": True,
            "canonical_timing_eligible": True,
            "canonical_identity": {
                "opportunity_id": "UO-test", "generation_id": "UG-test",
                "market_context_id": "MC-test", "lane": lane,
                "timing_id": "LT-test", "parent_thesis_id": "TH-test",
            },
        }],
    }


def _build(lane=None):
    deps_required = lane in {"MEDIUM", "SWING"}
    return build_target_exit_registry(
        qualification_state=_qualification(lane),
        tick_size_by_symbol={"TESTUSDT": 0.0001},
        target_exit_evidence_state=None,
        parent_thesis_state=_parent(lane) if deps_required else None,
        lane_entry_timing_state=_timing(lane) if deps_required else None,
        prior_state=_prior(),
        evaluated_at=NOW,
        upstream_max_age_minutes=15.0,
    )


def _candidate(state):
    rows = state["contexts"]
    assert len(rows) == 1
    row = rows[0]
    assert row["target_exit_status"] == "TARGET_EXIT_PLAN_RESEARCH_CANDIDATE"
    assert row["target_exit_complete"] is True
    return row



def test_unknown_lane_fails_closed_without_an_admission_owner():
    for lane in (None, "UNKNOWN_FUTURE_LANE"):
        row = _build(lane)["contexts"][0]
        assert row["target_exit_status"] == "WAIT_CANONICAL_ADMISSION_DEPENDENCY"
        assert row["target_exit_complete"] is False


def test_same_actual_line_levels_for_all_valid_lanes():
    for lane in ("FAST", "MEDIUM", "SWING"):
        row = _candidate(_build(lane))
        plan = row["target_plan"]
        assert plan["lane_target_policy"]["effective_lane"] == lane
        assert plan["max_targets_for_lane"] is None
        assert [x["price"] for x in plan["targets"]] == [1.02, 1.03]
        assert plan["default_lane_ladder_used"] is False
        assert all(x["kind"] == "STRUCTURAL" for x in plan["targets"])


def test_first_target_is_first_net_valid_real_line_not_four_pct_floor():
    row = _candidate(_build("FAST"))
    plan = row["target_plan"]
    assert plan["minimum_tp1_pct"] is None
    assert plan["targets"][0]["return_pct"] == 2.0
    assert plan["targets"][0]["rr"] == 0.5


def test_nearest_structural_line_is_preserved_as_skipped_evidence():
    row = _candidate(_build("FAST"))
    plan = row["target_plan"]
    assert plan["structural_line_count"] == 3
    assert plan["skipped_pre_tp1_count"] == 1
    assert plan["skipped_pre_tp1_structural_lines"][0]["price"] == 1.01
    assert plan["skipped_pre_tp1_structural_lines"][0]["net_return_pct"] == 0.799
    assert plan["targets"][0]["structural_line_rank"] == 2
    assert plan["targets"][0]["level"] == 1


def test_null_strategy_profile_no_longer_forces_ladder_size():
    row = _candidate(_build("FAST"))
    assert row["strategy_id"] is None
    assert row["profile_id"] is None
    assert row["target_plan"]["target_count"] == 2
    assert row["target_plan"]["lane_target_policy"]["max_targets"] is None


def test_exit_policy_is_not_promoted_by_structural_target_evidence():
    row = _candidate(_build("SWING"))
    assert row["exit_plan"]["exit_policy_id"] == "FULL_TP1_V1"
    assert row["exit_plan"]["allocations"] == [{"target_level": 1, "fraction": 1.0}]
    assert row["exit_plan"]["runner_allowed"] is False


def test_missing_structural_evidence_fails_closed():
    state = _qualification("FAST")
    state["contexts"][0].pop("entry_support_resistance_geometry")
    output = build_target_exit_registry(
        qualification_state=state,
        tick_size_by_symbol={"TESTUSDT": 0.0001},
        prior_state=_prior(), evaluated_at=NOW,
    )
    row = output["contexts"][0]
    assert row["target_exit_status"] == "WAIT_STRUCTURAL_TARGET_LEVEL"
    assert row["target_exit_complete"] is False
    assert row["reason_codes"] == ["CAUSAL_RESISTANCE_LINE_UNAVAILABLE"]


def test_medium_swing_require_their_canonical_dependencies():
    for lane in ("MEDIUM", "SWING"):
        row = build_target_exit_registry(
            qualification_state=_qualification(lane),
            tick_size_by_symbol={"TESTUSDT": 0.0001},
            prior_state=_prior(), evaluated_at=NOW,
        )["contexts"][0]
        assert row["target_exit_status"] == "WAIT_CANONICAL_ADMISSION_DEPENDENCY"
        assert row["target_exit_complete"] is False
