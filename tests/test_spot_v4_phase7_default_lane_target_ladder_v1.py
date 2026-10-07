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


def _build(lane=None):
    return build_target_exit_registry(
        qualification_state=_qualification(lane),
        tick_size_by_symbol={"TESTUSDT": 0.0001},
        target_exit_evidence_state=None,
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


def test_null_lane_falls_back_to_fast_capacity_three() -> None:
    row = _candidate(_build(None))
    policy = row["target_plan"]["lane_target_policy"]
    assert policy["requested_lane"] is None
    assert policy["effective_lane"] == "FAST"
    assert policy["fallback_applied"] is True
    assert policy["max_targets"] == 3
    assert row["target_plan"]["target_count"] == 3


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


def test_strategy_and_profile_null_do_not_block_ladder() -> None:
    row = _candidate(_build(None))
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


def test_unknown_lane_fails_safe_to_fast_capacity() -> None:
    row = _candidate(_build("UNKNOWN_FUTURE_LANE"))
    policy = row["target_plan"]["lane_target_policy"]
    assert policy["effective_lane"] == "FAST"
    assert policy["fallback_applied"] is True
    assert row["target_plan"]["target_count"] == 3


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
