"""Offline S8 Sonar pre-write guard regression (no production writer)."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import subprocess
from types import SimpleNamespace

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/spot_v4_strategy_matrix_shadow_v1.py"


@pytest.fixture
def runner(monkeypatch):
    monkeypatch.delenv("SPOT_V4_S8_TRUSTED_CODE_ROOT", raising=False)
    spec = importlib.util.spec_from_file_location("sonar_s8_state_gate_v1", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def app(tmp_path):
    p = tmp_path / "app/scripts/spot_v4_unified_attention_sonar_v1.py"
    p.parent.mkdir(parents=True)
    p.write_text("# synthetic CLI never executed")
    latest = tmp_path / "research/spot_v4_unified_opportunity_v1/latest.json"
    latest.parent.mkdir(parents=True)
    latest.write_text('{"synthetic":true}')
    return tmp_path


def candidate(monkeypatch, runner, app):
    monkeypatch.setattr(runner, "_S8_UNIFIED_CODE_ROOT", app / "app")
    monkeypatch.setattr(runner, "_s8_protected_micro_latest",
                        lambda: app / "micro_nonexistent.json", raising=False)
    monkeypatch.setattr(runner, "subprocess", SimpleNamespace(
        run=lambda *_a, **_k: (_ for _ in ()).throw(AssertionError("DO_NOT_RUN"))))


def test_s8_empty_history_cannot_bootstrap_second_cohort(monkeypatch, runner, app):
    candidate(monkeypatch, runner, app)
    actual = runner._run_unified_attention_sonar_sidecar(app)
    assert actual == {
        "status": "SKIP_S8_SONAR_STATE_NOT_RESTORED",
        "execution_effect": "NONE", "decision_authority": "NONE", "history_reset": False}
    assert not (app / "research/spot_v4_unified_attention_sonar_v1").exists()


def test_s8_partial_history_never_launches(monkeypatch, runner, app):
    candidate(monkeypatch, runner, app)
    target = app / "research/spot_v4_unified_attention_sonar_v1"
    target.mkdir()
    for filename in ("state.json", "latest.json", "forward_state.json"):
        (target / filename).write_text('{"test":true}')
    assert runner._run_unified_attention_sonar_sidecar(app)["status"] == "SKIP_S8_SONAR_STATE_NOT_RESTORED"


def test_s8_rejects_symlinked_state(monkeypatch, runner, app):
    candidate(monkeypatch, runner, app)
    target = app / "research/spot_v4_unified_attention_sonar_v1"
    target.mkdir()
    (target / "source.json").write_text('{"test":true}')
    for filename in ("state.json", "latest.json", "forward_state.json"):
        (target / filename).write_text('{"test":true}')
    (target / "forward_v2_state.json").symlink_to(target / "source.json")
    assert runner._run_unified_attention_sonar_sidecar(app)["status"] == "SKIP_S8_SONAR_STATE_NOT_RESTORED"


def test_s8_attested_files_allow_existing_sidecar_path(monkeypatch, runner, app):
    target = app / "research/spot_v4_unified_attention_sonar_v1"
    target.mkdir()
    for filename in ("state.json", "latest.json", "forward_state.json", "forward_v2_state.json"):
        (target / filename).write_text('{"synthetic":true}')
    monkeypatch.setattr(runner, "_S8_UNIFIED_CODE_ROOT", app / "app")
    monkeypatch.setattr(runner, "_s8_protected_micro_latest",
                        lambda: app / "micro_nonexistent.json", raising=False)
    called = []
    def synthetic_run(cmd, **kwargs):
        called.append((cmd, kwargs))
        return subprocess.CompletedProcess(cmd, 0, "ok", "")
    monkeypatch.setattr(runner, "subprocess", SimpleNamespace(run=synthetic_run))
    output = runner._run_unified_attention_sonar_sidecar(app)
    assert output["status"] == "PASS"
    assert len(called) == 1
    assert called[0][1]["timeout"] == 45
    assert "--micro-sonar-latest" not in called[0][0]
    assert "--state" in called[0][0]


def test_legacy_path_remains_unchanged(monkeypatch, runner, app):
    monkeypatch.setattr(runner, "_S8_UNIFIED_CODE_ROOT", None)
    called = []
    def synthetic_run(cmd, **kwargs):
        called.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, "", "")
    monkeypatch.setattr(runner, "subprocess", SimpleNamespace(run=synthetic_run))
    result = runner._run_unified_attention_sonar_sidecar(app)
    assert result["status"] == "PASS"
    assert len(called) == 1
