from __future__ import annotations

from datetime import UTC, datetime

import pytest

from screener_v33.spot_v4.blocker_taxonomy_research_v1 import (
    MODEL,
    classify_opportunity,
    run,
)

NOW = datetime(2026, 9, 23, 1, 55, tzinfo=UTC)


def row(oid: str, **kwargs):
    return {"opportunity_id": oid, "symbol": "TESTUSDT", **kwargs}


def classify(p5, p6, p7, p8, p4=None):
    return classify_opportunity(
        opportunity_id="UO-test",
        phase4=p4 or row("UO-test", lifecycle_state="WAIT_GEOMETRY"),
        phase5=p5,
        phase6=p6,
        phase7=p7,
        phase8=p8,
        evaluated_at=NOW,
    )


def test_geometry_wait_is_research_blocker_not_ready_bypass():
    result = classify(
        row("UO-test", entry_policy_status="WAIT_GEOMETRY",
            reason_codes=["GEOMETRY_NOT_ENTRYABLE"]),
        row("UO-test", qualification_status="WAIT_ENTRY_POLICY",
            reason_codes=["PHASE5_NOT_ENTRYABLE"]),
        row("UO-test", target_exit_status="WAIT_FINAL_QUALIFICATION",
            reason_codes=["PHASE6_NOT_QUALIFIED"]),
        row("UO-test", plan_status="WAIT_TARGET_EXIT_PLAN",
            reason_codes=["PHASE7_NOT_COMPLETE"]),
    )
    assert result["root_gate_phase"] == "P5"
    assert result["root_origin_phase"] == "P4"
    assert result["root_code"] == "GEOMETRY_NOT_ENTRYABLE"
    assert result["blocker_class"] == "RESEARCH"
    assert result["canonical_block"] is True
    assert result["research_continuation"] == "CONTINUE"
    assert result["canonical_gate_bypassed"] is False
    assert [x["propagation_only"] for x in result["propagation_chain"]] == [
        False, True, True, True
    ]


def test_phase3_geometry_reason_is_rooted_from_p5_gate_to_p3_origin():
    result = classify(
        row("UO-test", entry_policy_status="WAIT_GEOMETRY",
            reason_codes=["PHASE3_GEOMETRY_INCOMPLETE"]),
        row("UO-test", qualification_status="WAIT_ENTRY_POLICY",
            reason_codes=["PHASE5_NOT_ENTRYABLE"]),
        row("UO-test", target_exit_status="WAIT_FINAL_QUALIFICATION",
            reason_codes=["PHASE6_NOT_QUALIFIED"]),
        row("UO-test", plan_status="WAIT_TARGET_EXIT_PLAN",
            reason_codes=["PHASE7_NOT_COMPLETE"]),
    )
    assert result["root_gate_phase"] == "P5"
    assert result["root_origin_phase"] == "P3"
    assert result["blocker_class"] == "RESEARCH"


def test_thesis_invalidated_is_research_continuation_but_canonical_blocked():
    result = classify(
        row("UO-test", entry_policy_status="WAIT_THESIS_RESET",
            reason_codes=["THESIS_15M_INVALIDATED"]),
        row("UO-test", qualification_status="WAIT_ENTRY_POLICY",
            reason_codes=["PHASE5_NOT_ENTRYABLE"]),
        row("UO-test", target_exit_status="WAIT_FINAL_QUALIFICATION",
            reason_codes=["PHASE6_NOT_QUALIFIED"]),
        row("UO-test", plan_status="WAIT_TARGET_EXIT_PLAN",
            reason_codes=["PHASE7_NOT_COMPLETE"]),
    )
    assert result["blocker_class"] == "RESEARCH"
    assert result["root_origin_phase"] == "P4"
    assert result["research_continuation"] == "CONTINUE"
    assert result["canonical_block"] is True


def test_lane_no_reviewable_owner_is_research_continue_not_false_hard():
    result = classify(
        row("UO-test", entry_policy_status="ENTRYABLE_RESEARCH_CANDIDATE",
            reason_codes=["POST_ACTIVATION_GENERATION"]),
        row("UO-test", qualification_status="WAIT_LANE_EVIDENCE",
            reason_codes=["CANONICAL_LANE_REVIEWABLE_OWNER_NOT_AVAILABLE"]),
        row("UO-test", target_exit_status="WAIT_FINAL_QUALIFICATION",
            reason_codes=["PHASE6_NOT_QUALIFIED"]),
        row("UO-test", plan_status="WAIT_TARGET_EXIT_PLAN",
            reason_codes=["PHASE7_NOT_COMPLETE"]),
    )
    assert result["root_gate_phase"] == "P6"
    assert result["root_origin_phase"] == "P6"
    assert result["root_code"] == "CANONICAL_LANE_REVIEWABLE_OWNER_NOT_AVAILABLE"
    assert result["blocker_class"] == "RESEARCH"
    assert result["canonical_block"] is True
    assert result["research_continuation"] == "CONTINUE"
    assert result["taxonomy_known"] is True


def test_true_unverified_lane_integrity_stays_hard_and_known():
    result = classify(
        row("UO-test", entry_policy_status="ENTRYABLE_RESEARCH_CANDIDATE",
            reason_codes=["POST_ACTIVATION_GENERATION"]),
        row("UO-test", qualification_status="WAIT_LANE_EVIDENCE",
            reason_codes=["CANONICAL_LANE_EVIDENCE_IGNORED_UNVERIFIED"]),
        row("UO-test", target_exit_status="WAIT_FINAL_QUALIFICATION",
            reason_codes=["PHASE6_NOT_QUALIFIED"]),
        row("UO-test", plan_status="WAIT_TARGET_EXIT_PLAN",
            reason_codes=["PHASE7_NOT_COMPLETE"]),
    )
    assert result["blocker_class"] == "HARD"
    assert result["research_continuation"] == "FIX_REQUIRED"
    assert result["taxonomy_known"] is True


def test_binance_tick_metadata_missing_is_hard_executability_blocker():
    result = classify(
        row("UO-test", entry_policy_status="ENTRYABLE_RESEARCH_CANDIDATE",
            reason_codes=["POST_ACTIVATION_GENERATION"]),
        row("UO-test", qualification_status="QUALIFIED_RESEARCH_CANDIDATE",
            reason_codes=["PHASE5_ENTRYABLE"]),
        row("UO-test", target_exit_status="WAIT_TARGET_EXECUTABILITY_METADATA",
            reason_codes=["PRICE_FILTER_TICK_SIZE_MISSING"]),
        row("UO-test", plan_status="WAIT_TARGET_EXIT_PLAN",
            reason_codes=["PHASE7_NOT_COMPLETE"]),
    )
    assert result["root_gate_phase"] == "P7"
    assert result["root_origin_phase"] == "P7"
    assert result["root_code"] == "PRICE_FILTER_TICK_SIZE_MISSING"
    assert result["blocker_class"] == "HARD"
    assert result["research_continuation"] == "FIX_REQUIRED"
    assert result["canonical_block"] is True


def test_canonical_ready_is_info_not_blocked():
    result = classify(
        row("UO-test", entry_policy_status="ENTRYABLE_RESEARCH_CANDIDATE",
            reason_codes=["POST_ACTIVATION_GENERATION"]),
        row("UO-test", qualification_status="QUALIFIED_RESEARCH_CANDIDATE",
            reason_codes=["PHASE5_ENTRYABLE"]),
        row("UO-test", target_exit_status="TARGET_EXIT_PLAN_RESEARCH_CANDIDATE",
            reason_codes=["PHASE6_QUALIFIED"]),
        row("UO-test", plan_status="CANONICAL_READY",
            reason_codes=["PHASE7_TARGET_EXIT_COMPLETE"]),
    )
    assert result["root_code"] == "CANONICAL_READY"
    assert result["blocker_class"] == "INFO"
    assert result["canonical_block"] is False
    assert result["research_continuation"] == "NOT_APPLICABLE"


def test_unknown_reason_fails_closed():
    result = classify(
        row("UO-test", entry_policy_status="WAIT_INTEGRITY",
            reason_codes=["SOMETHING_NEW_UNKNOWN"]),
        row("UO-test", qualification_status="WAIT_ENTRY_POLICY",
            reason_codes=["PHASE5_NOT_ENTRYABLE"]),
        row("UO-test", target_exit_status="WAIT_FINAL_QUALIFICATION",
            reason_codes=["PHASE6_NOT_QUALIFIED"]),
        row("UO-test", plan_status="WAIT_TARGET_EXIT_PLAN",
            reason_codes=["PHASE7_NOT_COMPLETE"]),
    )
    assert result["blocker_class"] == "HARD"
    assert result["taxonomy_known"] is False
    assert result["research_continuation"] == "FIX_REQUIRED"
    assert result["canonical_gate_bypassed"] is False


def test_run_summary_counts_and_exact_id_parity():
    oid1, oid2 = "UO-1", "UO-2"
    phase4 = {"contexts": [
        row(oid1, lifecycle_state="WAIT_GEOMETRY"),
        row(oid2, lifecycle_state="GENERATION_ACTIVE_RESEARCH"),
    ]}
    phase5 = {"contexts": [
        row(oid1, entry_policy_status="WAIT_GEOMETRY",
            reason_codes=["GEOMETRY_NOT_ENTRYABLE"]),
        row(oid2, entry_policy_status="ENTRYABLE_RESEARCH_CANDIDATE",
            reason_codes=["POST_ACTIVATION_GENERATION"]),
    ]}
    phase6 = {"contexts": [
        row(oid1, qualification_status="WAIT_ENTRY_POLICY",
            reason_codes=["PHASE5_NOT_ENTRYABLE"]),
        row(oid2, qualification_status="QUALIFIED_RESEARCH_CANDIDATE",
            reason_codes=["PHASE5_ENTRYABLE"]),
    ]}
    phase7 = {"contexts": [
        row(oid1, target_exit_status="WAIT_FINAL_QUALIFICATION",
            reason_codes=["PHASE6_NOT_QUALIFIED"]),
        row(oid2, target_exit_status="TARGET_EXIT_PLAN_RESEARCH_CANDIDATE",
            reason_codes=["PHASE6_QUALIFIED"]),
    ]}
    phase8 = {"contexts": [
        row(oid1, plan_status="WAIT_TARGET_EXIT_PLAN",
            reason_codes=["PHASE7_NOT_COMPLETE"]),
        row(oid2, plan_status="CANONICAL_READY",
            reason_codes=["PHASE7_TARGET_EXIT_COMPLETE"]),
    ]}
    result = run(
        phase4_state=phase4,
        phase5_state=phase5,
        phase6_state=phase6,
        phase7_state=phase7,
        phase8_state=phase8,
        evaluated_at=NOW,
    )
    assert result["model"] == MODEL
    assert result["opportunity_count"] == 2
    assert result["canonical_ready_count"] == 1
    assert result["canonical_blocked_count"] == 1
    assert result["blocker_class_counts"] == {"INFO": 1, "RESEARCH": 1}
    assert result["unknown_taxonomy_count"] == 0
    assert result["canonical_gate_bypassed"] is False

    phase8_bad = {"contexts": [phase8["contexts"][0]]}
    with pytest.raises(ValueError, match="ID_PARITY"):
        run(
            phase4_state=phase4,
            phase5_state=phase5,
            phase6_state=phase6,
            phase7_state=phase7,
            phase8_state=phase8_bad,
            evaluated_at=NOW,
        )
