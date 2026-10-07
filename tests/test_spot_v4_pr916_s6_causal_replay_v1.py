from __future__ import annotations

import json

from research.spot_v4_pr916_s6_causal_replay_v1 import (
    DEFAULT_OUTPUT,
    MODEL,
    build_report,
)


def _frozen() -> dict:
    return json.loads(DEFAULT_OUTPUT.read_text(encoding="utf-8"))


def _case(case_id: str) -> dict:
    rows = [row for row in _frozen()["medium_swing_cases"] if row["case_id"] == case_id]
    assert len(rows) == 1
    return rows[0]


def test_s6_replay_regenerates_frozen_artifact_exactly():
    assert build_report() == _frozen()


def test_s6_verdict_and_causality_pass():
    payload = _frozen()
    assert payload["model"] == MODEL
    assert payload["verdict"] == "PASS_PR916_S6_CAUSAL_REPLAY_REGRESSION"
    assert payload["decision_logic_reads_historical_outcome"] is False
    assert payload["assessment_outcomes_used_for_decision"] is False
    assert payload["future_leakage_count"] == 0
    assert payload["healthy_control_collapse_count"] == 0
    assert payload["all_wait_collapse"] is False
    assert all(payload["required_outcomes"].values())


def test_s6_pr717_source_is_pinned_and_s9_baseline_passes():
    payload = _frozen()
    assert payload["source_manifest"]["pr717_commit_sha"] == (
        "a8f8d834dd938fd2e75d7de1eaa3c96396a68ce1"
    )
    assert payload["required_outcomes"]["pr717_source_pinned"] is True
    assert payload["required_outcomes"]["s9_baseline_pass"] is True
    assert payload["required_outcomes"]["source_feature_parity_pass"] is True


def test_s6_medium_healthy_atom_remains_eligible():
    row = _case("MEDIUM_HEALTHY_ATOM_807")
    assert row["pass"] is True
    assert row["candidate_admission"]["eligible"] is True
    assert row["candidate_admission"]["status"] == "CANONICAL_MEDIUM_SWING_ADMISSION_PASS"


def test_s6_pha_and_rlc_bad_timing_remain_wait_with_reason_provenance():
    pha = _case("SWING_BAD_ENTRY_PHA_803")
    rlc = _case("SWING_BAD_ENTRY_RLC_806")

    assert pha["candidate_admission"]["eligible"] is False
    assert pha["candidate_admission"]["dependency_state"] == "WAIT_15M_RESET"
    assert pha["candidate_admission"]["dependency_reason_codes"] == [
        "15M_STRUCTURE_RESET_REQUIRED"
    ]

    assert rlc["candidate_admission"]["eligible"] is False
    assert rlc["candidate_admission"]["dependency_state"] == "WAIT_5M_MICRO_EXECUTION"
    assert rlc["candidate_admission"]["dependency_reason_codes"] == [
        "5M_EXPLICIT_BEARISH_STRUCTURE_BLOCKS_CHILD_NOT_PARENT",
        "WAIT_COOLING",
    ]


def test_s6_alice_stale_g1_rejected_and_fresh_g2_allowed():
    row = _case("SWING_ALICE_FRESH_REQUALIFICATION")
    assert row["candidate_g1_admission"]["reason_code"] == (
        "STALE_EXECUTION_GENERATION_REUSE_FORBIDDEN"
    )
    assert row["candidate_g2_admission"]["eligible"] is True
    assert row["candidate_g2_admission"]["identity"]["generation_id"] == "G2"
    assert row["candidate_g2_admission"]["identity"]["parent_thesis_id"] == "TH-ALICE"


def test_s6_lsk_terminal_parent_blocks_old_thesis():
    row = _case("SWING_LSK_TRUE_LATER_THESIS_FAILURE")
    assert row["candidate_admission"]["eligible"] is False
    assert row["candidate_admission"]["reason_code"] == (
        "PARENT_THESIS_TERMINAL_NEW_THESIS_REQUIRED"
    )


def test_s6_ace_execution_failure_requires_reentry_lifecycle():
    row = _case("SWING_ACE_SL_FIRST_LATER_RECOVERY")
    assert row["candidate_admission"]["eligible"] is False
    assert row["candidate_admission"]["reason_code"] == "PARENT_THESIS_NOT_ACTIVE"


def test_s6_fast_865_controls_preserve_entry_quality_and_only_bypass_parent_timing():
    payload = _frozen()
    observed = {
        row["symbol"]: row["source_entry_quality_state"]
        for row in payload["fast_865_controls"]
    }
    assert observed == {
        "SEIUSDT": "READY",
        "NEIROUSDT": "WAIT_EXECUTION_READINESS",
        "PENGUUSDT": "WAIT_EXECUTION_READINESS",
        "ACEUSDT": "WAIT_ACTIVE_RESISTANCE",
    }
    for row in payload["fast_865_controls"]:
        assert row["pass"] is True
        assert row["parent_timing_admission"]["status"] == "FAST_PARENT_TIMING_BYPASS"
        assert row["parent_timing_admission"]["eligible"] is True


def test_s6_candidate_source_hash_manifest_is_complete():
    hashes = _frozen()["source_manifest"]["candidate_source_sha256"]
    assert set(hashes) == {
        "screener_v33/spot_v4/lane_parent_thesis_lifecycle_v1.py",
        "screener_v33/spot_v4/lane_entry_timing_v1.py",
        "screener_v33/spot_v4/canonical_medium_swing_admission_v1.py",
        "screener_v33/spot_v4/final_target_exit_plan_research_v1.py",
        "screener_v33/spot_v4/canonical_bs_plan_ready_v1.py",
    }
    assert all(len(value) == 64 for value in hashes.values())


def test_s6_is_non_mutating_until_s7():
    payload = _frozen()
    for field in (
        "runtime_mutation",
        "ready_mutation",
        "paper_mutation",
        "telegram_mutation",
        "be_mutation",
        "live_order_change",
    ):
        assert payload[field] is False
