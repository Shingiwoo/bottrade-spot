from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
RESEARCH = ROOT / "research"
PREREG = RESEARCH / "fixtures" / "spot_v4_p2_forward_cohort_prereg_v1.json"

spec = importlib.util.spec_from_file_location(
    "p2_forward_finalize",
    RESEARCH / "spot_v4_p2_forward_cohort_finalize_v1.py",
)
MOD = importlib.util.module_from_spec(spec)
assert spec and spec.loader
sys.modules[spec.name] = MOD
spec.loader.exec_module(MOD)


def test_preregistration_window_is_disjoint_from_consumed_evidence():
    data = json.loads(PREREG.read_text())
    selector = data["selector"]
    assert selector["decision_at_gte"] == "2026-09-18T00:00:00Z"
    assert selector["decision_at_lt"] == "2026-09-19T00:00:00Z"
    assert data["prior_consumed_evidence"]["development_window"].endswith(
        "2026-09-18T00:00:00Z"
    )
    assert data["prior_consumed_evidence"]["independent_holdout_window"].endswith(
        "2026-09-07T00:00:00Z"
    )


def test_preregistration_requires_full_24h_after_window_end():
    data = json.loads(PREREG.read_text())
    assert data["evaluation_not_before"] == "2026-09-20T00:00:00Z"
    assert data["outcome_horizon_hours"] == 24
    assert data["replay"]["explicit_observed_at_required"] is True
    assert data["replay"]["complete_horizon_required"] is True


def test_profile_is_frozen_and_needs_two_more_independent_routes():
    data = json.loads(PREREG.read_text())
    assert data["profile"]["archetype"] == "CONFIRMED_HL_BOS_CONTINUATION"
    assert data["profile"]["profile_specific_blocker"] == "POST_PUMP_RETRACE"
    assert data["acceptance"]["previous_independent_routed"] == 3
    assert data["acceptance"]["minimum_cumulative_independent_routed"] == 5
    assert data["acceptance"]["minimum_additional_routed_required"] == 2
    assert data["acceptance"]["profile_threshold_change_allowed"] is False


def test_preregistration_snapshot_contains_no_outcome_fields():
    data = json.loads(PREREG.read_text())
    snap = data["metadata_snapshot_at_prereg"]
    assert snap["outcome_fields_read"] is False
    assert snap["matching_row_count"] == len(snap["rows"])
    for row in snap["rows"]:
        assert set(row) == {"signal_id", "symbol", "decision_at"}


def test_finalize_fails_before_gate_without_reading_signal_directory(tmp_path):
    missing_signal_dir = tmp_path / "does-not-exist"
    with pytest.raises(RuntimeError, match="PREREGISTRATION_EVALUATION_NOT_OPEN"):
        MOD.finalize(
            prereg_path=PREREG,
            signal_dir=missing_signal_dir,
            output_path=tmp_path / "manifest.json",
            observed_at="2026-09-19T23:59:59Z",
        )


def test_governance_has_no_runtime_or_p3_authority():
    data = json.loads(PREREG.read_text())
    gov = data["governance"]
    assert gov["new_shadow_service"] is False
    assert gov["runtime_mutation"] is False
    assert gov["strategy_mutation"] is False
    assert gov["p3_implementation_allowed"] is False
    assert gov["production_promotion_allowed"] is False
