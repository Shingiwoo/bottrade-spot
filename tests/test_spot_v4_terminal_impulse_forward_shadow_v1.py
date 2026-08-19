from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from scripts import spot_v4_terminal_impulse_deceleration_forensic_v1 as terminal
from scripts import spot_v4_terminal_impulse_forward_shadow_v1 as forward


def utc(hour: int = 12, minute: int = 0) -> datetime:
    return datetime(2026, 8, 19, hour, minute, tzinfo=UTC)


def feature_payload() -> dict:
    return {
        "candidate_id": "TIFWD-test",
        "symbol": "TESTUSDT",
        "episode_anchor_at": "2026-08-19T10:00:00+00:00",
        "generation_number": 1,
        "trigger_at": "2026-08-19T10:05:00+00:00",
        "accepted_at": "2026-08-19T10:10:00+00:00",
        "entry_reference": 1.0,
        "target4_reference": 1.04,
        "structural_invalid": 0.97,
        "features": {
            "ratio_3_to_12": 0.25,
            "ratio_6_to_12": 0.50,
            "gap_12_minus_3": 3.0,
            "gap_12_minus_6": 2.0,
        },
        "feature_contract_sha256": forward.FEATURE_CONTRACT_SHA256,
    }


def record(outcome: str, *, symbol: str, ratio6: float, gap6: float) -> dict:
    payload = feature_payload()
    payload["symbol"] = symbol
    payload["features"]["ratio_6_to_12"] = ratio6
    payload["features"]["gap_12_minus_6"] = gap6
    fhash = forward.feature_hash(payload)
    return {
        "candidate_id": f"{symbol}-{outcome}",
        "symbol": symbol,
        "accepted_at": payload["accepted_at"],
        "feature_hash": fhash,
        "capture": {"feature_payload": payload},
        "outcome": {"state": outcome},
    }


def test_feature_contract_matches_frozen_terminal_forensic() -> None:
    primary = forward.FEATURE_CONTRACT["primary_features"]
    secondary = forward.FEATURE_CONTRACT["secondary_features"]
    assert primary["ratio_3_to_12"]["formula"] == "displacement_3bar_atr / displacement_12bar_atr"
    assert primary["ratio_6_to_12"]["formula"] == "displacement_6bar_atr / displacement_12bar_atr"
    assert secondary["gap_12_minus_3"]["formula"] == "displacement_12bar_atr - displacement_3bar_atr"
    assert secondary["gap_12_minus_6"]["formula"] == "displacement_12bar_atr - displacement_6bar_atr"
    assert primary["ratio_3_to_12"]["failure_risk_direction"] == terminal.FEATURE_SPECS["ratio_3_to_12"]
    assert primary["ratio_6_to_12"]["failure_risk_direction"] == terminal.FEATURE_SPECS["ratio_6_to_12"]
    assert secondary["gap_12_minus_3"]["failure_risk_direction"] == terminal.FEATURE_SPECS["gap_12_minus_3"]
    assert secondary["gap_12_minus_6"]["failure_risk_direction"] == terminal.FEATURE_SPECS["gap_12_minus_6"]
    assert forward.FEATURE_CONTRACT["volume_role"] == "CONTEXT_ONLY_NO_HARD_GATE"
    assert forward.FEATURE_CONTRACT["threshold_sweep"] is False
    assert forward.FEATURE_CONTRACT["classifier_training"] is False
    assert forward.FEATURE_CONTRACT["aggregate_score"] is False


def test_terminal_formula_semantics_remain_exact() -> None:
    result = terminal.derive_deceleration_features(
        displacement_3bar_atr=1.0,
        displacement_6bar_atr=2.0,
        displacement_12bar_atr=4.0,
        volume_vs_prior20_median=3.0,
        volume_vs_prior20_mean=2.0,
    )
    assert result["ratio_3_to_12"] == 0.25
    assert result["ratio_6_to_12"] == 0.5
    assert result["gap_12_minus_3"] == 3.0
    assert result["gap_12_minus_6"] == 2.0
    assert result["deceleration_fraction_6_vs_12"] == 0.5
    assert result["volume_climax_ge_2_5x"] is True


def test_ratio_is_unavailable_without_positive_long_impulse() -> None:
    result = terminal.derive_deceleration_features(
        displacement_3bar_atr=1.0,
        displacement_6bar_atr=1.0,
        displacement_12bar_atr=0.0,
        volume_vs_prior20_median=1.0,
        volume_vs_prior20_mean=1.0,
    )
    assert result["positive_long_impulse_for_ratio"] is False
    assert result["ratio_3_to_12"] is None
    assert result["ratio_6_to_12"] is None


def test_state_initialization_freezes_cutover_and_feature_contract(tmp_path: Path) -> None:
    state_path = tmp_path / "state.json"
    journal_path = tmp_path / "journal.jsonl"
    first_now = utc(10, 0)
    state, initialized = forward.load_or_initialize_state(
        state_path=state_path,
        journal_path=journal_path,
        now=first_now,
        initialize_cutover_now=True,
        explicit_cutover="",
    )
    assert initialized is True
    assert state["cutover_at"] == first_now.isoformat()
    assert state["feature_contract_sha256"] == forward.FEATURE_CONTRACT_SHA256

    second_now = utc(11, 0)
    state2, initialized2 = forward.load_or_initialize_state(
        state_path=state_path,
        journal_path=journal_path,
        now=second_now,
        initialize_cutover_now=True,
        explicit_cutover="",
    )
    assert initialized2 is False
    assert state2["cutover_at"] == first_now.isoformat()


def test_state_rejects_cutover_rewrite(tmp_path: Path) -> None:
    state_path = tmp_path / "state.json"
    journal_path = tmp_path / "journal.jsonl"
    forward.load_or_initialize_state(
        state_path=state_path,
        journal_path=journal_path,
        now=utc(10, 0),
        initialize_cutover_now=True,
        explicit_cutover="",
    )
    with pytest.raises(RuntimeError, match="IMMUTABLE_CUTOVER_MISMATCH"):
        forward.load_or_initialize_state(
            state_path=state_path,
            journal_path=journal_path,
            now=utc(11, 0),
            initialize_cutover_now=False,
            explicit_cutover=utc(10, 5).isoformat(),
        )


def test_strictly_later_boundary_is_exclusive() -> None:
    cutover = utc(10, 0)
    eligible, reason, _ = forward.capture_temporal_decision(
        accepted_at=cutover,
        cutover_at=cutover,
        as_of=cutover + timedelta(minutes=5),
        max_capture_lag_minutes=20,
        pre_capture_outcome_state="HORIZON",
    )
    assert eligible is False
    assert reason == "NOT_STRICTLY_LATER_THAN_CUTOVER"


def test_timely_unresolved_acceptance_is_eligible() -> None:
    cutover = utc(10, 0)
    accepted = utc(10, 5)
    eligible, reason, delay = forward.capture_temporal_decision(
        accepted_at=accepted,
        cutover_at=cutover,
        as_of=utc(10, 10),
        max_capture_lag_minutes=20,
        pre_capture_outcome_state="HORIZON",
    )
    assert eligible is True
    assert reason == "ELIGIBLE"
    assert delay == 300.0


def test_late_capture_is_rejected() -> None:
    eligible, reason, _ = forward.capture_temporal_decision(
        accepted_at=utc(10, 5),
        cutover_at=utc(10, 0),
        as_of=utc(10, 30),
        max_capture_lag_minutes=20,
        pre_capture_outcome_state="HORIZON",
    )
    assert eligible is False
    assert reason == "CAPTURE_LAG_EXCEEDED"


@pytest.mark.parametrize("state", ["TARGET4_FIRST", "INVALIDATION_FIRST", "BOTH_SAME_BAR"])
def test_outcome_already_observable_before_capture_is_rejected(state: str) -> None:
    eligible, reason, _ = forward.capture_temporal_decision(
        accepted_at=utc(10, 5),
        cutover_at=utc(10, 0),
        as_of=utc(10, 10),
        max_capture_lag_minutes=20,
        pre_capture_outcome_state=state,
    )
    assert eligible is False
    assert reason == "OUTCOME_ALREADY_OBSERVABLE_AT_CAPTURE"


def test_feature_hash_does_not_depend_on_future_outcome() -> None:
    payload = feature_payload()
    before = forward.feature_hash(payload)
    rec = {
        "feature_hash": before,
        "capture": {"feature_payload": payload},
        "outcome": {"state": "PENDING"},
    }
    rec["outcome"] = {"state": "TARGET4_FIRST", "event_at": "2026-08-19T11:00:00+00:00"}
    assert forward.verify_record_feature_hash(rec) is True
    assert forward.feature_hash(payload) == before


def test_feature_hash_detects_capture_mutation() -> None:
    payload = feature_payload()
    rec = {
        "feature_hash": forward.feature_hash(payload),
        "capture": {"feature_payload": payload},
        "outcome": {"state": "PENDING"},
    }
    rec["capture"]["feature_payload"]["features"]["ratio_6_to_12"] = 0.9
    assert forward.verify_record_feature_hash(rec) is False


def test_risk_auc_respects_predeclared_direction() -> None:
    rows = [
        record("TARGET4_FIRST", symbol="WIN1", ratio6=0.8, gap6=1.0),
        record("TARGET4_FIRST", symbol="WIN2", ratio6=0.7, gap6=1.5),
        record("INVALIDATION_FIRST", symbol="FAIL1", ratio6=0.2, gap6=4.0),
        record("INVALIDATION_FIRST", symbol="FAIL2", ratio6=0.3, gap6=3.0),
    ]
    assert forward.risk_auc(rows, "ratio_6_to_12", "LOWER_FAILURE_RISK") == 1.0
    assert forward.risk_auc(rows, "gap_12_minus_6", "HIGHER_FAILURE_RISK") == 1.0
    assert forward.risk_auc(rows, "ratio_6_to_12", "HIGHER_FAILURE_RISK") == 0.0


def test_empty_forward_report_is_valid_collection_state() -> None:
    state = forward.initial_state(
        cutover_at=utc(10, 0),
        journal_path=Path("/tmp/journal.jsonl"),
        created_at=utc(10, 0),
    )
    report = forward.build_report(
        state=state,
        as_of=utc(10, 0),
        discovery_errors=[],
        capture_counts={},
        resolution_counts={},
    )
    summary = report["summary"]
    assert summary["capture_count"] == 0
    assert summary["feature_hash_integrity_pass"] is True
    assert summary["strictly_later_integrity_pass"] is True
    assert summary["research_decision"] == "FORWARD_COLLECTION_ONLY_NO_POLICY_DECISION"
    assert summary["room_threshold_recommendation"] == "KEEP_4PCT"
    assert summary["production_change_recommendation"] == "NO"
    assert report["production_gate_change"] == "NO"
    assert report["threshold_change"] == "NO"
    assert report["cohort_reset"] == "NO"
