from __future__ import annotations

import importlib.util
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "spot_v4_strategy_matrix_shadow_v1.py"
spec = importlib.util.spec_from_file_location("phase10a_orchestrator_test", SCRIPT)
assert spec and spec.loader
MOD = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = MOD
spec.loader.exec_module(MOD)


def test_taxonomy_sidecar_skips_when_canonical_upstream_not_pass(tmp_path):
    result = MOD._run_blocker_taxonomy_sidecar(
        tmp_path, upstream_status="FAIL_OPEN"
    )
    assert result == {
        "status": "SKIP_UPSTREAM_NOT_PASS",
        "execution_effect": "NONE",
        "upstream_status": "FAIL_OPEN",
    }


def test_taxonomy_sidecar_missing_source_is_non_authoritative(tmp_path):
    result = MOD._run_blocker_taxonomy_sidecar(tmp_path, upstream_status="PASS")
    assert result["status"] == "SKIP_SOURCE_MISSING"
    assert result["execution_effect"] == "NONE"


def test_taxonomy_sidecar_failure_is_fail_open(monkeypatch, tmp_path):
    script = tmp_path / "app" / "scripts" / "spot_v4_blocker_taxonomy_research_v1.py"
    script.parent.mkdir(parents=True)
    script.write_text("# dummy\n", encoding="utf-8")

    class Result:
        returncode = 2
        stdout = ""
        stderr = "taxonomy failure"

    monkeypatch.setattr(subprocess, "run", lambda *a, **k: Result())
    result = MOD._run_blocker_taxonomy_sidecar(tmp_path, upstream_status="PASS")
    assert result["status"] == "FAIL_OPEN"
    assert result["execution_effect"] == "NONE"
    assert result["returncode"] == 2
    assert "taxonomy failure" in result["stderr_tail"]
