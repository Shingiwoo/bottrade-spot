from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = (
    ROOT
    / "research"
    / "fixtures"
    / "spot_v4_planner_refresh_origin_observability_v1_validation.json"
)
SOURCE = ROOT / "research" / "spot_v4_planner_evidence_refresh_v1_2.py"


def payload():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_validation_fixture_is_frozen():
    assert hashlib.sha256(FIXTURE.read_bytes()).hexdigest() == (
        "1e2c16f57f27edc6a21d18b843f38c10e0add81c23a6938ba60010049930c6a2"
    )
    data = payload()
    assert data["stage_integrity"] == "PASS"
    assert data["stage_route_count"] == 39
    assert data["shared_immutable_plan_count"] == 39
    assert data["byte_identical_plan_count"] == 39
    assert data["immutable_plan_mismatch_count"] == 0


def test_patched_source_hash_is_frozen():
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == (
        "26525a27743f88f0e6a58935051d82aa3ec4404563d5521fed5dec8e4f3af9fe"
    )


def test_skl_origin_metrics_distinguish_detection_from_planner_entry():
    obs = payload()["skl_validation"]["origin_observability"]
    assert obs["source_checkpoint_price"] == 0.00352
    assert obs["source_detection_executable_fill_price"] == 0.00374
    assert obs["source_detection_fill_move_declared_pct"] == 6.25
    assert obs["source_detection_fill_move_recomputed_pct"] == 6.25
    assert obs["source_detection_fill_move_consistent"] is True
    assert obs["planner_entry_reference"] == 0.00403
    assert obs["planner_entry_chase_from_source_checkpoint_pct"] == 14.488636
    assert obs["planner_entry_drift_from_source_detection_fill_pct"] == 7.754011


def test_validation_is_observability_only():
    data = payload()
    assert data["selection_uses_outcome"] is False
    assert data["outcome_source_read"] is False
    assert data["market_outcome_read"] is False
    assert data["runtime_mutation"] is False
    assert data["entry_policy_change"] is False
    assert data["invalidation_policy_change"] is False
    assert data["target_policy_change"] is False
    assert data["ready_mutation"] is False
    assert data["telegram_mutation"] is False
    assert data["be_mutation"] is False
    assert data["live_order_change"] is False
