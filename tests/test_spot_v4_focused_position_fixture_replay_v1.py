from __future__ import annotations

import json
from pathlib import Path

from scripts.spot_v4_focused_position_fixture_replay_v1 import (
    DEFAULT_CATALOG,
    run_replay,
)

ROOT = Path(__file__).resolve().parents[1]


def test_fpi5_required_fixture_matrix_passes():
    summary = run_replay(DEFAULT_CATALOG)
    assert summary["fixture_count"] == 10
    assert summary["positive_fixture_count"] == 5
    assert summary["negative_control_count"] == 5
    assert summary["pass_count"] == 10
    assert summary["fail_count"] == 0
    assert summary["all_fixtures_pass"] is True
    assert summary["premature_exit_failures"] == 0


def test_fpi5_positive_state_sequences_are_frozen():
    summary = run_replay(DEFAULT_CATALOG)
    states = {
        row["fixture_id"]: row["observed_states"]
        for row in summary["results"]
    }
    assert states["POS_HEALTHY_PULLBACK_CONTINUATION"] == [
        "HOLD_HEALTHY",
        "CONTINUATION_ACTIVE",
    ]
    assert states["POS_SECOND_IGNITION_REACCELERATION"] == [
        "SECOND_IGNITION_READY",
        "SECOND_IGNITION_ACTIVE",
    ]
    assert states["POS_VERTICAL_PROTECT_NOT_EXIT"] == [
        "PROFIT_PROTECTION",
    ]
    assert states["POS_FAILED_RECLAIM_WARN_THEN_INVALID"] == [
        "EXIT_WARNING",
        "INVALID",
    ]
    assert states["POS_LSK_STYLE_DELAYED_MAJOR_MOVER_PROTECTION"] == [
        "HOLD_STALLED",
        "HOLD_DEGRADED",
        "INVALID",
    ]


def test_fpi5_negative_controls_do_not_promote_unsafe_states():
    summary = run_replay(DEFAULT_CATALOG)
    rows = {
        row["fixture_id"]: row
        for row in summary["results"]
        if row["fixture_class"] == "NEGATIVE_CONTROL"
    }
    assert rows["NEG_FALSE_ACCELERATION"]["observed_states"] == [
        "HOLD_DEGRADED"
    ]
    for fixture_id in (
        "NEG_SINGLE_WICK",
        "NEG_ONE_WEAK_TAKER_PRINT",
        "NEG_STALE_INTERNAL_SONAR",
        "NEG_EXTERNAL_ONLY_ALERT",
    ):
        assert rows[fixture_id]["observed_states"] == ["HOLD_HEALTHY"]


def test_fpi5_lsk_style_fixture_protects_micro_noise_but_allows_htf_failure():
    summary = run_replay(DEFAULT_CATALOG)
    assert summary["lsk_style_micro_15m_protection_pass"] is True
    assert summary["lsk_style_htf_failure_exit_pass"] is True
    assert summary["clear_failure_progression_pass"] is True


def test_fpi5_replay_never_passes_outcome_metadata_into_engine():
    catalog = json.loads(DEFAULT_CATALOG.read_text(encoding="utf-8"))
    lsk = next(
        row for row in catalog["fixtures"]
        if row["id"] == "POS_LSK_STYLE_DELAYED_MAJOR_MOVER_PROTECTION"
    )
    assert "research_provenance" in lsk
    assert catalog["outcome_labels_used_as_engine_inputs"] is False

    summary = run_replay(DEFAULT_CATALOG)
    assert summary["outcome_labels_used_as_engine_inputs"] is False
    assert all(
        row["outcome_metadata_passed_to_engine"] is False
        for row in summary["results"]
    )


def test_fpi5_lsk_reference_is_grounded_in_existing_repository_research():
    lsk_doc = (
        ROOT / "docs/SPOT_V4_LSK_MAJOR_MOVER_HTF_EXIT_RESEARCH_V1.md"
    ).read_text(encoding="utf-8")
    selector_doc = (
        ROOT / "docs/SPOT_V4_CAUSAL_RISE_PROFILE_SELECTOR_VALIDATION_V1.md"
    ).read_text(encoding="utf-8")

    assert "entry   = 0.1135" in lsk_doc
    assert "56 jam 30 menit" in lsk_doc
    assert "1H close structural trail" in lsk_doc
    assert "15M close structural trail" in lsk_doc
    assert "tidak memilih LSK G2 baik di entry maupun TP2" in selector_doc


def test_fpi5_shadow_contract_remains_non_mutating():
    summary = run_replay(DEFAULT_CATALOG)
    for row in summary["results"]:
        for phase in row["safety"]:
            assert phase["shadow_contract_pass"] is True
            assert phase["mutation_contract_pass"] is True

    assert summary["automatic_promotion"] is False
    assert summary["promotion_verdict"] == "HOLD_SHADOW_FOR_FORWARD_EVIDENCE"
    assert summary["decision_authority"] == "NONE_CANONICAL"
    assert summary["execution_effect"] == "NONE"
    assert summary["runtime_change"] is False
