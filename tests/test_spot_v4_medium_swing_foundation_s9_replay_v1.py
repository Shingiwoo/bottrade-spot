from __future__ import annotations

import json
from pathlib import Path

from research.spot_v4_medium_swing_foundation_s9_replay_v1 import (
    DEFAULT_OUTPUT,
    MODEL,
    build_report,
)


ROOT = Path(__file__).resolve().parents[1]


def _frozen() -> dict:
    return json.loads(DEFAULT_OUTPUT.read_text(encoding="utf-8"))


def _case(case_id: str) -> dict:
    rows = [x for x in _frozen()["cases"] if x["case_id"] == case_id]
    assert len(rows) == 1
    return rows[0]


def test_s9_replay_regenerates_frozen_artifact_exactly() -> None:
    assert build_report() == _frozen()


def test_s9_verdict_and_source_integrity_pass() -> None:
    payload = _frozen()
    assert payload["model"] == MODEL
    assert payload["verdict"] == "PASS_S9_CAUSAL_REPLAY_REGRESSION"
    assert payload["decision_logic_reads_historical_outcome"] is False
    assert payload["future_leak_free"] is True
    assert payload["exact_entry_replay_source_parity_pass"] is True
    assert payload["healthy_control_collapse_count"] == 0


def test_s9_post_865_causal_cohort_is_preserved() -> None:
    cohort = _frozen()["post_865_causal_cohort"]
    assert cohort["source_count"] == 23
    assert cohort["future_leak_free"] is True
    assert cohort["source_feature_parity_pass"] is True
    assert cohort["remain_ready"] == 5
    assert cohort["changed_from_old_ready"] == 18
    assert cohort["likely_false_positive_prevented"] == 16
    assert cohort["potential_false_negative_review"] == 1


def test_s9_medium_healthy_control_has_no_unexplained_collapse() -> None:
    row = _case("MEDIUM_HEALTHY_ATOM_807")
    assert row["old_lane"] == "MEDIUM"
    assert row["new_lane"] == "MEDIUM"
    assert row["old_entry_decision"] == "READY"
    assert row["pre_foundation_replay_decision"] == "READY"
    assert row["new_entry_decision"] == (
        "READY_THROUGH_ENTRY_QUALITY__S7_S8_CONTRACT_CONTROL"
    )
    assert row["healthy_control"] is True
    assert row["future_leak_free"] is True


def test_s9_rlc_and_pha_bad_entries_remain_blocked_without_outcome_input() -> None:
    pha = _case("SWING_BAD_ENTRY_PHA_803")
    rlc = _case("SWING_BAD_ENTRY_RLC_806")

    assert pha["new_entry_decision"] == "WAIT_15M_RESET"
    assert "15M_STRUCTURE_RESET_REQUIRED" in pha["reason_code_delta"]["current_foundation"]
    assert pha["assessment_only"]["used_for_decision"] is False

    assert rlc["new_entry_decision"] == "WAIT_5M_MICRO_EXECUTION"
    assert (
        "5M_EXPLICIT_BEARISH_STRUCTURE_BLOCKS_CHILD_NOT_PARENT"
        in rlc["reason_code_delta"]["current_foundation"]
    )
    assert "WAIT_COOLING" in rlc["reason_code_delta"]["current_foundation"]
    assert rlc["assessment_only"]["used_for_decision"] is False


def test_s9_alice_execution_failure_preserves_parent_then_fresh_reentry() -> None:
    row = _case("SWING_ALICE_FRESH_REQUALIFICATION")
    assert row["old_lane"] == "SWING"
    assert row["new_lane"] == "SWING"
    assert row["execution_invalidation"]["g1"]["timeframe"] == "5m"
    assert row["execution_invalidation"]["g1"]["price"] == 0.2011
    assert row["thesis_invalidation"]["authority"] == ["4h", "1d"]
    assert row["thesis_invalidation"]["g1_runtime_invalid_state"] == (
        "NOT_CONFIRMED_BROKEN"
    )
    assert row["parent_thesis_state"] == (
        "EXECUTION_FAILED_WAIT_REENTRY__THEN_ACTIVE_WITH_FRESH_G2"
    )
    assert row["reentry_eligibility"] == "TRUE_ONLY_WITH_FRESH_GENERATION"
    assert row["assessment_only"]["g2_highest_tp_hit"] == 4
    assert row["assessment_only"]["used_for_decision"] is False


def test_s9_lsk_later_htf_failure_becomes_terminal_parent() -> None:
    row = _case("SWING_LSK_TRUE_LATER_THESIS_FAILURE")
    assert row["execution_invalidation"]["timeframe"] == "5m"
    assert row["thesis_invalidation"]["authority"] == ["4h", "1d"]
    assert row["thesis_invalidation"]["at_execution_invalid"] == (
        "NO_4H_D1_THESIS_BREAK_CONFIRMED"
    )
    assert row["thesis_invalidation"]["later"] == "4H_BREAK_THEN_D1_BREAK"
    assert row["parent_thesis_state"] == "INVALID_AFTER_LATER_HTF_CONFIRMATION"
    assert row["reentry_eligibility"] == "FALSE_AFTER_PARENT_INVALID"


def test_s9_swing_sl_recovery_is_execution_failure_not_thesis_failure() -> None:
    row = _case("SWING_ACE_SL_FIRST_LATER_RECOVERY")
    assert row["execution_invalidation"]["timeframe"] == "5m"
    assert row["parent_thesis_state"] == "EXECUTION_FAILED_WAIT_REENTRY"
    assert row["reentry_eligibility"] == (
        "TRUE_IF_FRESH_GENERATION_AND_CURRENT_HTF_REVALIDATES"
    )
    assert row["assessment_only"]["max_return_7d_from_original_entry_pct"] == 27.92
    assert row["assessment_only"]["used_for_decision"] is False


def test_s9_medium_fast_sl_recoveries_do_not_authorize_stale_reuse() -> None:
    expected = {
        "MEDIUM_FAST_SL_SEI": 16.558966,
        "MEDIUM_FAST_SL_KMNO": 21.224871,
        "MEDIUM_FAST_SL_NOM": 39.15637,
    }
    for case_id, recovery in expected.items():
        row = _case(case_id)
        assert row["old_lane"] == "MEDIUM"
        assert row["new_lane"] == "MEDIUM"
        assert row["execution_invalidation"]["timeframe"] == "5m"
        assert row["thesis_invalidation"]["authority"] == ["1h", "4h"]
        assert row["parent_thesis_state"] == "CANNOT_INFER_INVALID_FROM_5M_STOP_ALONE"
        assert row["reentry_eligibility"] == (
            "REQUIRES_FRESH_GENERATION_PLUS_CURRENT_HTF_HEALTH"
        )
        assert row["assessment_only"]["post_invalid_48h_max_return_from_entry_pct"] == recovery
        assert row["assessment_only"]["used_for_decision"] is False


def test_s9_swing_tp_first_control_does_not_change_full_tp1_exit_baseline() -> None:
    row = _case("SWING_TP_FIRST_QNT_OUTCOME_CONTROL")
    assert row["old_lane"] == "SWING"
    assert row["target_exit_source"] == "FULL_TP1_V1"
    assert row["assessment_only"]["highest_tp_hit"] == 10
    assert row["assessment_only"]["used_for_decision"] is False
    assert "TARGET_COUNT_DOES_NOT_DEFINE_LANE" in row["reason_code_delta"]["current_foundation"]
    assert "FULL_TP1_EXIT_BASELINE_PRESERVED" in row["reason_code_delta"]["current_foundation"]


def test_s9_all_required_acceptance_outcomes_are_true() -> None:
    required = _frozen()["required_outcomes"]
    assert required
    assert all(required.values())


def test_s9_safety_boundary_is_non_mutating() -> None:
    payload = _frozen()
    for key in (
        "runtime_mutation",
        "ready_mutation",
        "paper_mutation",
        "telegram_mutation",
        "be_mutation",
        "live_order_change",
    ):
        assert payload[key] is False


def test_s9_coverage_boundary_is_explicit_not_hidden() -> None:
    payload = _frozen()
    coverage = payload["coverage"]
    assert len(coverage["tier_a_exact_causal_entry_replay"]) == 3
    assert len(coverage["tier_b_lifecycle_forensic"]) == 3
    assert len(coverage["tier_c_medium_post_invalid_assessment"]) == 3
    assert len(coverage["tier_d_target_outcome_control"]) == 1
    assert "not claimed" in coverage["coverage_boundary"]
