from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "research" / "spot_v4_p2_v3_2_owner_aware_outcome_failure_decomposition_v1.py"

spec = importlib.util.spec_from_file_location("p2_v3_2", PATH)
MOD = importlib.util.module_from_spec(spec)
assert spec and spec.loader
sys.modules[spec.name] = MOD
spec.loader.exec_module(MOD)


def test_lifecycle_tp1_first():
    out = MOD.lifecycle_order(
        {
            "first_hit_at": {"TP1": "2026-09-20T01:00:00Z"},
            "invalid_at": "2026-09-20T02:00:00Z",
            "highest_tp_hit": 1,
            "state": "INVALID",
        }
    )
    assert out["state"] == "TP1_FIRST"
    assert out["decisive"] is True


def test_lifecycle_stop_first():
    out = MOD.lifecycle_order(
        {
            "first_hit_at": {"TP1": "2026-09-20T03:00:00Z"},
            "invalid_at": "2026-09-20T02:00:00Z",
            "highest_tp_hit": 1,
            "state": "INVALID",
        }
    )
    assert out["state"] == "STOP_FIRST"


def test_target_geometry_defect_precedes_outcome():
    out = MOD.classify_owner_plan(
        plan={
            "plan_geometry": {
                "core_errors": [],
                "contract_errors": ["TP1_BELOW_CURRENT_RESEARCH_CONTRACT"],
                "current_research_target_contract_pass": False,
            }
        },
        exact_plan_outcome={
            "highest_tp_hit": 1,
            "lifecycle": {"state": "TP1_FIRST", "tp1_at": "2026-09-20T01:00:00Z"},
        },
        detection_movement=None,
        p0=None,
    )
    assert out["research_class"] == "TARGET_GEOMETRY_DEFECT"


def test_good_requires_valid_geometry_and_exact_tp1_first():
    out = MOD.classify_owner_plan(
        plan={
            "plan_geometry": {
                "core_errors": [],
                "contract_errors": [],
                "current_research_target_contract_pass": True,
            }
        },
        exact_plan_outcome={
            "highest_tp_hit": 2,
            "lifecycle": {"state": "TP1_FIRST", "tp1_at": "2026-09-20T01:00:00Z"},
        },
        detection_movement=None,
        p0=None,
    )
    assert out["research_class"] == "GOOD"


def test_entry_geometry_candidate_requires_stop_first_and_p0_recovery():
    out = MOD.classify_owner_plan(
        plan={
            "plan_geometry": {
                "core_errors": [],
                "contract_errors": [],
                "current_research_target_contract_pass": True,
            }
        },
        exact_plan_outcome={
            "highest_tp_hit": 0,
            "lifecycle": {"state": "STOP_FIRST"},
        },
        detection_movement=None,
        p0={
            "baseline_outcome": "STOP_FIRST",
            "old_tp1_reached_after_decision": True,
            "integrity": "PASS",
        },
    )
    assert out["research_class"] == "ENTRY_GEOMETRY_DEFECT"
    assert out["confidence"] == "CANDIDATE_POST_STOP_RECOVERY"


def test_matrix_plan_without_exact_outcome_remains_unresolved():
    out = MOD.classify_owner_plan(
        plan={
            "plan_geometry": {
                "core_errors": [],
                "contract_errors": [],
                "current_research_target_contract_pass": True,
            }
        },
        exact_plan_outcome=None,
        detection_movement={"plus4_reached": True, "complete_24h": True},
        p0=None,
    )
    assert out["research_class"] == "UNRESOLVED"
    assert "DETECTION_MOVEMENT_PLUS4_SUPPORTIVE_ONLY" in out["secondary_hypotheses"]


def test_management_candidate_requires_tp1_only_then_later_invalidation():
    out = MOD.classify_owner_plan(
        plan={
            "plan_geometry": {
                "core_errors": [],
                "contract_errors": [],
                "current_research_target_contract_pass": True,
            }
        },
        exact_plan_outcome={
            "highest_tp_hit": 1,
            "lifecycle": {
                "state": "TP1_FIRST",
                "tp1_at": "2026-09-20T01:00:00Z",
                "invalid_at": "2026-09-20T02:00:00Z",
            },
        },
        detection_movement=None,
        p0=None,
    )
    assert out["research_class"] == "GOOD"
    assert "MANAGEMENT_PROFILE_CANDIDATE" in out["secondary_hypotheses"]


def test_safety_boundary():
    assert MOD.SAFETY["authority"] == "RESEARCH_ONLY"
    assert MOD.SAFETY["runtime_mutation"] is False
    assert MOD.SAFETY["outcome_allowed_for_forward_classification"] is False
    assert MOD.SAFETY["global_blocker_from_single_profile_allowed"] is False


def test_frozen_v32_fixture_has_expected_identity_and_counts():
    import json

    fixture = (
        ROOT
        / "research"
        / "fixtures"
        / "spot_v4_p2_v3_2_owner_aware_outcome_failure_decomposition_v1.json"
    )
    data = json.loads(fixture.read_text())

    assert data["model"] == MOD.MODEL
    assert data["dataset_sha256"] == (
        "853aa7f5da68a73b8af93684268b0e346d4f33a0c268238b23baf5130ee0039e"
    )
    assert data["v31_feature_freeze"]["dataset_sha256"] == (
        "21258bccf31bbcf079bec7edd07302f628b67ea24b3f51e8af6e8db7c02770ee"
    )
    assert data["v31_feature_freeze"]["feature_recomputed"] is False

    summary = data["summary"]
    assert summary["v31_independence_unit_count"] == 957
    assert summary["owner_plan_count"] == 409
    assert summary["exact_full_plan_outcome_count"] == 372
    assert summary["no_exact_plan_outcome_count"] == 37
    assert summary["movement_outcome_join_count"] == 794
    assert summary["movement_complete_24h_count"] == 694
    assert summary["movement_wait_horizon_count"] == 100
    assert summary["p0_recovery_join_count"] == 99
    assert summary["class_counts"] == {
        "ALT_PROFILE": 0,
        "ENTRY_GEOMETRY_DEFECT": 7,
        "GOOD": 39,
        "INVALIDATION_GEOMETRY_DEFECT": 0,
        "MANAGEMENT_PROFILE": 0,
        "PROFILE_BLOCKER": 0,
        "TARGET_GEOMETRY_DEFECT": 230,
        "UNRESOLVED": 133,
    }
    assert summary["confidence_counts"] == {
        "CANDIDATE_POST_STOP_RECOVERY": 7,
        "CONTRACT": 230,
        "DECISIVE_FAILURE_UNDECOMPOSED": 94,
        "DECISIVE_FULL_PLAN": 39,
        "OUTCOME_SCOPE_LIMITED": 37,
        "WAIT_HORIZON": 2,
    }
    assert summary["management_profile_candidate_count"] == 13
    assert summary["profile_blocker_promoted_count"] == 0


def test_frozen_v32_source_manifests_are_exact():
    import json

    fixture = (
        ROOT
        / "research"
        / "fixtures"
        / "spot_v4_p2_v3_2_owner_aware_outcome_failure_decomposition_v1.json"
    )
    data = json.loads(fixture.read_text())
    source = data["source_manifest"]

    assert source["early_current_selected"]["file_count"] == 794
    assert source["early_current_selected"]["manifest_sha256"] == (
        "157ac44df53b8cb60c238620e73156537ce685cbb5fcd2cee60f5f4585016064"
    )
    assert source["early_current_selected"]["missing_frozen_ids"] == []

    assert source["msp_signal_selected"]["file_count"] == 372
    assert source["msp_signal_selected"]["manifest_sha256"] == (
        "d2b8949ba7a423bdb7316c9dc78fc12878c0918e2c407666ca6622870df3e100"
    )
    assert source["msp_signal_selected"]["missing_signal_ids"] == []

    assert source["p0_replay"]["row_count"] == 99
    assert source["p0_replay"]["file_sha256"] == (
        "49d8a32fa8fd5cf869afb74bc2c1814fad09c5bb9be4b2f9ce8e408a47f7a1ea"
    )


def test_matrix_planners_are_not_promoted_from_detection_movement():
    import json

    fixture = (
        ROOT
        / "research"
        / "fixtures"
        / "spot_v4_p2_v3_2_owner_aware_outcome_failure_decomposition_v1.json"
    )
    data = json.loads(fixture.read_text())
    matrix = [
        row
        for row in data["owner_plan_rows"]
        if row["plan_namespace"] == "STRATEGY_MATRIX_P3P4_PLANNER"
    ]

    assert len(matrix) == 37
    assert all(row["exact_plan_outcome"] is None for row in matrix)
    assert all(
        row["decomposition"]["research_class"] == "UNRESOLVED"
        for row in matrix
    )
    assert all(
        row["decomposition"]["confidence"] == "OUTCOME_SCOPE_LIMITED"
        for row in matrix
    )
