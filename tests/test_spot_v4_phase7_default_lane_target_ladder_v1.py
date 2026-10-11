from __future__ import annotations

from datetime import UTC, datetime, timedelta

from screener_v33.spot_v4.final_target_exit_plan_research_v1 import (
    MODEL,
    UPSTREAM_MODEL,
    _default_lane_ladder_extensions,
    _lane_target_policy,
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


def test_null_lane_policy_falls_back_but_target_admission_fails_closed() -> None:
    # Capacity policy can describe an unclassified lane, but target generation
    # MUST NOT bypass missing canonical lane admission to issue a plan.
    policy = _lane_target_policy(None)
    assert policy["requested_lane"] is None
    assert policy["effective_lane"] == "FAST"
    assert policy["fallback_applied"] is True
    assert policy["max_targets"] == 3
    row = _build(None)["contexts"][0]
    assert row["target_exit_status"] == "WAIT_CANONICAL_ADMISSION_DEPENDENCY"
    assert row["target_exit_complete"] is False
    assert row["canonical_admission"]["reason_code"] == "CANONICAL_LANE_MISSING_OR_INVALID"


def test_fast_lane_has_three_targets() -> None:
    row = _candidate(_build("FAST"))
    assert row["target_plan"]["lane_target_policy"]["effective_lane"] == "FAST"
    assert row["target_plan"]["target_count"] == 3


def test_medium_lane_has_five_targets() -> None:
    row = _candidate(_build("MEDIUM"))
    assert row["target_plan"]["lane_target_policy"]["effective_lane"] == "MEDIUM"
    assert row["target_plan"]["target_count"] == 5


def test_swing_lane_has_ten_targets() -> None:
    row = _candidate(_build("SWING"))
    assert row["target_plan"]["lane_target_policy"]["effective_lane"] == "SWING"
    assert row["target_plan"]["target_count"] == 10


def test_strategy_and_profile_null_do_not_block_valid_fast_ladder() -> None:
    # Null strategy/profile are permitted ONLY after the lane itself is valid.
    row = _candidate(_build("FAST"))
    assert row["strategy_id"] is None
    assert row["profile_id"] is None
    assert row["target_plan"]["lane_target_policy"]["strategy_required"] is False
    assert row["target_plan"]["lane_target_policy"]["profile_required"] is False
    assert row["target_plan"]["target_count"] == 3


def test_default_ladder_is_strictly_ascending_and_respects_4pct_or_r_floor() -> None:
    row = _candidate(_build("SWING"))
    targets = row["target_plan"]["targets"]
    entry = row["target_plan"]["entry_reference"]
    invalid = row["target_plan"]["structural_invalidation"]
    risk = entry - invalid
    assert all(a["price"] < b["price"] for a, b in zip(targets, targets[1:]))
    for target in targets[1:]:
        level = int(target["level"])
        prev = targets[level - 2]["price"]
        assert target["price"] + 1e-12 >= prev * 1.04
        assert target["price"] + 1e-12 >= entry + risk * (level + 1)
        assert target["kind"] == "DEFAULT_LANE_RISK_SPACING_TARGET"


def test_exit_management_remains_full_tp1_only() -> None:
    row = _candidate(_build("SWING"))
    assert row["target_plan"]["target_count"] == 10
    assert row["exit_plan"]["exit_policy_id"] == "FULL_TP1_V1"
    assert row["exit_plan"]["allocations"] == [{"target_level": 1, "fraction": 1.0}]
    assert row["exit_plan"]["runner_allowed"] is False
    assert row["exit_plan"]["trailing_allowed"] is False


def test_unknown_lane_policy_is_fast_capacity_but_admission_fails_closed() -> None:
    policy = _lane_target_policy("UNKNOWN_FUTURE_LANE")
    assert policy["effective_lane"] == "FAST"
    assert policy["fallback_applied"] is True
    row = _build("UNKNOWN_FUTURE_LANE")["contexts"][0]
    assert row["target_exit_status"] == "WAIT_CANONICAL_ADMISSION_DEPENDENCY"
    assert row["target_exit_complete"] is False
    assert row["canonical_admission"]["reason_code"] == "CANONICAL_LANE_MISSING_OR_INVALID"


def test_medium_swing_without_dependency_cannot_create_targets() -> None:
    for lane in ("MEDIUM", "SWING"):
        row = build_target_exit_registry(
            qualification_state=_qualification(lane),
            tick_size_by_symbol={"TESTUSDT": 0.0001},
            prior_state=_prior(), evaluated_at=NOW,
        )["contexts"][0]
        assert row["target_exit_status"] == "WAIT_CANONICAL_ADMISSION_DEPENDENCY"
        assert row["target_exit_complete"] is False
        assert row["canonical_admission"]["eligible"] is False


def test_helper_tick_normalization_preserves_target_floor() -> None:
    targets = _default_lane_ladder_extensions(
        entry=1.0,
        invalid=0.96,
        tp1=1.08,
        tick_size=0.01,
        max_targets=3,
    )
    assert len(targets) == 2
    assert targets[0]["price"] >= max(1.08 * 1.04, 1.0 + 0.04 * 3)
    assert targets[1]["price"] >= max(targets[0]["price"] * 1.04, 1.0 + 0.04 * 4)
