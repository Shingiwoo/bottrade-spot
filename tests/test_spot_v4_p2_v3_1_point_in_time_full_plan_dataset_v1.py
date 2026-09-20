from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "research" / "spot_v4_p2_v3_1_point_in_time_full_plan_dataset_v1.py"

spec = importlib.util.spec_from_file_location("p2_v3_1_dataset", PATH)
MOD = importlib.util.module_from_spec(spec)
assert spec and spec.loader
sys.modules[spec.name] = MOD
spec.loader.exec_module(MOD)


def test_plan_geometry_uses_actual_plan_entry_and_max_4pct_2r():
    out = MOD.plan_geometry(
        entry=100.0,
        stop=97.0,
        targets=[{"price": 106.0}],
    )
    assert out["risk_pct_computed"] == 3.0
    assert out["required_tp1_distance_pct"] == 6.0
    assert out["full_plan_integrity_pass"] is True


def test_plan_geometry_rejects_stale_target_below_required_distance():
    out = MOD.plan_geometry(
        entry=100.0,
        stop=98.0,
        targets=[{"price": 103.0}],
    )
    assert out["core_geometry_pass"] is True
    assert out["current_research_target_contract_pass"] is False
    assert "TP1_BELOW_CURRENT_RESEARCH_CONTRACT" in out["contract_errors"]


def test_detection_temporal_integrity_rejects_future_closed_bar():
    early = {
        "detection_executable_fill_at": "2026-09-20T01:00:00Z",
        "features_at_detection": {
            "closed_bar_cutoff_at": "2026-09-20T01:04:59Z",
        },
    }
    out = MOD.detection_temporal_integrity(early, None)
    assert out["status"] == "FAIL"
    assert out["violations"]


def test_structure_temporal_integrity_accepts_events_at_or_before_decision():
    structure = {
        "decision_at": "2026-09-20T01:10:00Z",
        "entry_trigger_at": "2026-09-20T01:09:59Z",
        "first_bos_at": "2026-09-20T01:09:59Z",
        "channels": [
            {
                "bullish_bos_after_choch": {
                    "event_at": "2026-09-20T01:09:59Z",
                    "pivot_confirmed_at": "2026-09-20T01:00:00Z",
                }
            }
        ],
    }
    out = MOD.structure_temporal_integrity(structure)
    assert out["status"] == "PASS"
    assert out["violations"] == []


def test_forbidden_outcome_keys_are_detected_recursively():
    hits = MOD.output_forbidden_keys({"a": [{"mfe_pct": 5.0}]})
    assert hits == ["$.a[0].mfe_pct"]


def test_safety_contract_is_outcome_free_research_only():
    assert MOD.SAFETY["authority"] == "RESEARCH_ONLY"
    assert MOD.SAFETY["outcome_source_read"] is False
    assert MOD.SAFETY["selection_uses_outcome"] is False
    assert MOD.SAFETY["runtime_mutation"] is False
    assert MOD.SAFETY["ready_mutation"] is False
    assert MOD.SAFETY["be_authority_change"] is False


def test_frozen_dataset_fixture_is_outcome_free_and_deduplicated():
    import json

    fixture = (
        ROOT
        / "research"
        / "fixtures"
        / "spot_v4_p2_v3_1_point_in_time_full_plan_dataset_v1.json"
    )
    data = json.loads(fixture.read_text())

    assert data["model"] == MOD.MODEL
    assert data["dataset_sha256"] == (
        "21258bccf31bbcf079bec7edd07302f628b67ea24b3f51e8af6e8db7c02770ee"
    )
    assert data["summary"]["independence_unit_count"] == 957
    assert data["summary"]["detection_cluster_count"] == 794
    assert data["summary"]["continuation_generation_cluster_count"] == 163
    assert data["summary"]["macro_signal_link_count"] == 209
    assert data["summary"]["p3p4_planner_link_count"] == 37
    assert data["summary"]["final_contract_link_count"] == 5
    assert data["summary"]["plan_namespace_counts"] == {
        "CANONICAL_MSP_CONTINUATION": 163,
        "CANONICAL_MSP_MACRO_SCALP": 209,
        "STRATEGY_MATRIX_P3P4_PLANNER": 37,
    }
    assert data["summary"]["plan_integrity_counts"] == {"FAIL": 230, "PASS": 179}
    assert data["summary"]["temporal_integrity_counts"] == {
        "CONTINUATION_NOT_AVAILABLE": 47,
        "CONTINUATION_PASS": 116,
        "PASS": 794,
    }

    cluster_ids = [row["cluster_id"] for row in data["rows"]]
    assert len(cluster_ids) == len(set(cluster_ids)) == 957
    assert MOD.output_forbidden_keys(data) == []

    def scan_key(value, wanted):
        if isinstance(value, dict):
            return any(k == wanted or scan_key(v, wanted) for k, v in value.items())
        if isinstance(value, list):
            return any(scan_key(v, wanted) for v in value)
        return False

    # fill_price is post-decision in the canonical MSP ledger and therefore must
    # not be part of the V3.1 point-in-time feature matrix.
    assert scan_key(data, "fill_price") is False


def test_frozen_dataset_matrix_policy_runtime_sha_is_verified():
    import json

    fixture = (
        ROOT
        / "research"
        / "fixtures"
        / "spot_v4_p2_v3_1_point_in_time_full_plan_dataset_v1.json"
    )
    data = json.loads(fixture.read_text())
    policy = data["source_manifest"]["matrix_policy_runtime_source"]
    assert policy["runtime_sha_match"] is True
    assert policy["runtime_sha256"] == MOD.MATRIX_POLICY_RUNTIME_SHA256
