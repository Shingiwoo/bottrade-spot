from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
RESEARCH = ROOT / "research"

def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module

base = load("p0_recovered_test", RESEARCH / "spot_v4_entry_plan_quality_p0_replay_v1_recovered.py")
rep = load("spot_v4_entry_plan_quality_p0_candidate_v4_reproducer_v1", RESEARCH / "spot_v4_entry_plan_quality_p0_candidate_v4_reproducer_v1.py")
runner = load("manifest_runner_test", RESEARCH / "spot_v4_entry_plan_quality_p0_candidate_v4_manifest_runner_v1.py")


def test_recovered_base_policy_matches_candidate_v4_contract():
    assert base.POLICY["pivot_left"] == 2
    assert base.POLICY["pivot_right"] == 2
    assert base.POLICY["outcome_horizon_hours"] == 24.0


def test_candidate_v4_core_has_expected_archetypes():
    source = (RESEARCH / "spot_v4_entry_plan_quality_p0_candidate_v4_reproducer_v1.py").read_text()
    assert "SWEEP_CHOCH_BOS" in source
    assert "CONFIRMED_HL_BOS_CONTINUATION" in source
    assert "NO_RESOLVED_EXECUTION_STRUCTURE" in source


def test_manifest_runner_calls_exact_replay_v4_symbol():
    assert runner.recovered.replay_v4 is rep.replay_v4
    assert runner.SAFETY["planner_logic_change"] is False
    assert runner.SAFETY["intake_bridge_only"] is True


def test_recovery_provenance_points_to_audit_lines():
    assert rep.AUDIT_PROVENANCE["base_source_audit_line"] == 4685
    assert rep.AUDIT_PROVENANCE["candidate_v4_audit_line"] == 4724
    assert rep.AUDIT_PROVENANCE["selection_uses_outcome"] is False


def test_recovered_sources_and_holdout_manifest_are_frozen():
    import hashlib

    base_path = RESEARCH / "spot_v4_entry_plan_quality_p0_replay_v1_recovered.py"
    rep_path = RESEARCH / "spot_v4_entry_plan_quality_p0_candidate_v4_reproducer_v1.py"
    manifest_path = RESEARCH / "fixtures" / "spot_v4_p2_holdout_20260902_07_manifest_v1.json"

    assert hashlib.sha256(base_path.read_bytes()).hexdigest() == (
        "987ff6b6af4ce131758e52a3f34408d18b3bbf83209b40146e7078cae0f6e236"
    )
    assert hashlib.sha256(rep_path.read_bytes()).hexdigest() == (
        "55d4e2348457067973cc4bc32a32bab38d730003caba72dc6735af499029c1b6"
    )

    manifest = json.loads(manifest_path.read_text())
    assert manifest["selector_provenance"] == "SENTINELX_AUDIT_LINE_5088"
    assert manifest["row_count"] == 39
    assert manifest["stop_first_count"] == 26
    assert manifest["tp1_first_count"] == 13
    assert manifest["excluded_count"] == 4
    assert manifest["manifest_sha256"] == (
        "e8de6268918f8d079f4bb3fd6da852943350c92e3cdde4b8f8b6fac6ebfb558c"
    )
    ids = [row["signal_id"] for row in manifest["rows"]]
    assert len(ids) == len(set(ids)) == 39
