from __future__ import annotations

import importlib.util
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "spot_v4_strategy_matrix_shadow_v1.py"
spec = importlib.util.spec_from_file_location("phase10c_orchestrator_test", SCRIPT)
assert spec and spec.loader
MOD = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = MOD
spec.loader.exec_module(MOD)


def test_conversion_evidence_skips_when_continuation_not_pass(tmp_path):
    out = MOD._run_research_conversion_evidence_sidecar(
        tmp_path,
        upstream_status="FAIL_OPEN",
    )
    assert out == {
        "status": "SKIP_UPSTREAM_NOT_PASS",
        "execution_effect": "NONE",
        "upstream_status": "FAIL_OPEN",
    }


def test_conversion_evidence_missing_source_is_non_authoritative(tmp_path):
    out = MOD._run_research_conversion_evidence_sidecar(tmp_path, upstream_status="PASS")
    assert out["status"] == "SKIP_SOURCE_MISSING"
    assert out["execution_effect"] == "NONE"


def test_conversion_evidence_failure_is_fail_open(monkeypatch, tmp_path):
    script = tmp_path / "app" / "scripts" / "spot_v4_research_conversion_evidence_v1.py"
    continuation = (
        tmp_path
        / "research"
        / "spot_v4_research_continuation_lane_v1"
        / "latest.json"
    )
    script.parent.mkdir(parents=True)
    continuation.parent.mkdir(parents=True)
    script.write_text("# dummy\n", encoding="utf-8")
    continuation.write_text("{}\n", encoding="utf-8")

    class Result:
        returncode = 2
        stdout = ""
        stderr = "conversion evidence failure"

    monkeypatch.setattr(subprocess, "run", lambda *a, **k: Result())
    out = MOD._run_research_conversion_evidence_sidecar(tmp_path, upstream_status="PASS")
    assert out["status"] == "FAIL_OPEN"
    assert out["execution_effect"] == "NONE"
    assert out["returncode"] == 2
    assert "conversion evidence failure" in out["stderr_tail"]
