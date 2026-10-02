from datetime import UTC, datetime

from screener_v33.spot_v4.a4_exact_strategy_profile_integration_v2 import (
    build_overlay,
    select_expected_move_evidence,
)


def reg():
    row = {
        "model": "SPOT_V4_R4_1_TARGET_DEPTH_PROFILE_EVIDENCE_V1",
        "status": "EXACT_EVALUATION_PLAN_FROZEN",
        "signal_id": "BSP-1",
        "symbol": "AAAUSDT",
        "opportunity_id": "UO-1",
        "generation_id": "UG-1",
        "generation_instance_id": "GI-1",
        "market_context_id": "MC-1",
        "entry_plan_id": "EP-1",
        "signal_plan_hash": "PH-1",
        "owner_cell": "FAST_BREAKOUT",
        "owner_lane": "FAST",
        "origin_primary_strategy": "BREAKOUT",
        "promotion_semantics_eligible": True,
        "decision_at": "2026-10-02T00:00:00Z",
        "profile": {
            "profile_id": "FAST_EXPLOSIVE",
            "profile_evaluation_eligible": True,
            "profile_snapshot_sha256": "PX-1",
        },
    }
    from screener_v33.spot_v4.a4_exact_strategy_profile_integration_v2 import _sha
    row["registration_sha256"] = _sha(row)
    return row


def owner():
    return {
        "signal_id": "BSP-1",
        "opportunity_id": "UO-1",
        "generation_id": "UG-1",
        "generation_instance_id": "GI-1",
        "market_context_id": "MC-1",
        "entry_plan_id": "EP-1",
        "owner_cell": "FAST_BREAKOUT",
        "owner_lane": "FAST",
        "origin_primary_strategy": "BREAKOUT",
    }


def cell(cases=None):
    return {
        "cell": {
            "lane": "FAST",
            "strategy": "BREAKOUT",
            "profile": "FAST_EXPLOSIVE",
        },
        "calibrated_cases_pct": cases,
        "case_contract_status": "PROVISIONAL_LOW_N_NO_PROMOTION",
        "distribution_status": "HOLDOUT_VALIDATED_PROVISIONAL",
        "support_tier": "MODERATE",
        "expected_window": "0-6H",
        "endpoint_horizon": "6h",
        "minimum_edge_pct": 4.0,
        "forward_exact_monitor": {"status": "AVAILABLE_MODERATE"},
    }


def test_exact_cell_contract_is_research_only():
    out = select_expected_move_evidence(
        lane="FAST",
        strategy="BREAKOUT",
        profile_id="FAST_EXPLOSIVE",
        cell_calibration={
            "FAST|BREAKOUT|FAST_EXPLOSIVE": cell(
                {"base": 4.0, "primary": 6.0, "stretch": 9.0}
            )
        },
        lane_proxy={},
    )
    assert out["selection_status"] == "EXACT_CELL_CASE_CONTRACT_RESEARCH_ONLY"
    assert out["fallback_used"] is False
    assert out["promotion_allowed"] is False


def test_lane_proxy_is_explicit_fallback():
    out = select_expected_move_evidence(
        lane="FAST",
        strategy="MOMENTUM",
        profile_id="FAST_EXPLOSIVE",
        cell_calibration={},
        lane_proxy={
            "FAST": {
                "status": "AVAILABLE",
                "endpoint_horizon": "6h",
                "reason": "NO_EXACT_PROFILE",
                "metrics": {"n": 10},
            }
        },
    )
    assert out["selection_status"] == "LANE_PROXY_FALLBACK_RESEARCH_ONLY"
    assert out["fallback_used"] is True
    assert out["promotion_allowed"] is False


def test_missing_r3_owner_fails_closed():
    out = build_overlay(
        registrations=[reg()],
        r3_owners=[],
        a3_cells=[cell({"base": 4.0})],
        a3_summary={},
        evaluated_at=datetime(2026, 10, 2, tzinfo=UTC),
    )
    assert out["summary"]["integrated_row_count"] == 0
    assert out["summary"]["integrity_failure_count"] == 1
    assert out["summary"]["status"] == "A4_V2_FAIL_CLOSED_INTEGRITY_ERRORS"


def test_exact_parity_integrates_without_mutation():
    out = build_overlay(
        registrations=[reg()],
        r3_owners=[owner()],
        a3_cells=[cell({"base": 4.0, "primary": 6.0, "stretch": 9.0})],
        a3_summary={},
        r41_evaluations=[],
        evaluated_at=datetime(2026, 10, 2, tzinfo=UTC),
    )
    assert out["summary"]["integrated_row_count"] == 1
    assert out["summary"]["integrity_failure_count"] == 0
    row = out["rows"][0]
    assert row["strategy_profile"]["reclassified_by_a4_v2"] is False
    assert row["automatic_promotion"] is False
    assert row["ready_mutation"] is False
    assert row["paper_mutation"] is False
    assert row["live_order_change"] is False


def test_outcome_is_observation_not_selection_input():
    evaluation = {
        "identity": {"signal_id": "BSP-1"},
        "first_edge": {
            "outcome": "TP1_FIRST",
            "event_at": "2026-10-02T01:00:00Z",
            "r4_parity": "PASS",
        },
        "target_depth": {
            "highest_tp_hit": 3,
            "target_leader": "TP3",
            "mfe_pct_until_depth_terminal_or_latest": 12.0,
            "mae_pct_until_depth_terminal_or_latest": -1.0,
        },
    }
    out = build_overlay(
        registrations=[reg()],
        r3_owners=[owner()],
        a3_cells=[cell({"base": 4.0})],
        a3_summary={},
        r41_evaluations=[evaluation],
        evaluated_at=datetime(2026, 10, 2, tzinfo=UTC),
    )
    obs = out["rows"][0]["outcome_observation"]
    assert obs["first_edge_outcome"] == "TP1_FIRST"
    assert obs["used_for_selection"] is False
    assert out["summary"]["outcome_feedback_to_strategy"] is False
    assert out["summary"]["outcome_feedback_to_profile"] is False
