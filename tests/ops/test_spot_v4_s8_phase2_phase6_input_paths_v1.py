"""S8-only protected Phase-2 to Phase-6 input provenance and no legacy drift."""
from __future__ import annotations
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[2]
BS = Path("/var/lib/bottrade-spot-s8/bs")
STAGES = (
    ("market", "_run_unified_market_context_sidecar", "spot_v4_unified_market_context_v1.py"),
    ("invalidation", "_run_unified_invalidation_sidecar", "spot_v4_unified_invalidation_research_v1.py"),
    ("generation", "_run_unified_generation_requalification_sidecar", "spot_v4_unified_generation_requalification_v1.py"),
    ("entry", "_run_final_entry_policy_sidecar", "spot_v4_final_entry_policy_v1.py"),
    ("qualification_evidence", "_run_final_qualification_evidence_sidecar", "spot_v4_final_qualification_evidence_v1.py"),
    ("qualification", "_run_final_qualification_sidecar", "spot_v4_final_qualification_v1.py"),
)


def module(name, source):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / source)
    assert spec and spec.loader
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


@pytest.mark.parametrize("stage,fn,script_name", STAGES)
def test_candidate_passes_all_explicit_bs_owned_inputs(stage, fn, script_name, tmp_path, monkeypatch):
    m = module("s8_phase_parent_" + stage, "spot_v4_strategy_matrix_shadow_v1.py")
    root = tmp_path / "trusted_app"
    script = root / "scripts" / script_name
    script.parent.mkdir(parents=True)
    script.write_text("")
    monkeypatch.setattr(m, "_S8_UNIFIED_CODE_ROOT", root)
    monkeypatch.setattr(m, "_s8_unified_selection", {"runtime_root": str(BS)}, raising=False)
    called = []
    def run(args, **kw):
        called.append((args, kw))
        return subprocess.CompletedProcess(args, 0, "{}", "")
    monkeypatch.setattr(m, "subprocess", SimpleNamespace(run=run))
    result = getattr(m, fn)(BS, upstream_status="PASS")
    assert result["status"] == "PASS"
    assert len(called) == 1
    argv = called[0][0]
    assert argv[1] == str(script)
    assert all("/home/" not in str(a) for a in argv)
    expected = m._S8_PHASE_INPUTS[stage]
    assert len(expected) > 0
    for flag, relative in expected:
        assert argv.count(flag) == 1
        assert argv[argv.index(flag) + 1] == str(BS / relative)
    # Existing M1/M2/M3/M7 source is mounted read-only into this S8-local path.
    if stage == "market":
        assert argv[argv.index("--macro-state-root") + 1] == str(
            BS / "research/spot_v4_weekly_macro_context_v1_official_ro"
        )
        assert argv[argv.index("--macro-state-root") + 1] != str(
            BS / "research/spot_v4_weekly_macro_context_v1"
        )  # M9A mutable state is a separate namespace.
    # Do not let S8 candidate read from protected PAPER runtime.
    assert not any(str(a).startswith("/var/lib/bottrade-spot-s8/paper") for a in argv)


@pytest.mark.parametrize("stage,fn,script_name", STAGES)
def test_legacy_stage_keeps_default_child_source_flags(stage, fn, script_name, tmp_path, monkeypatch):
    m = module("legacy_phase_" + stage, "spot_v4_strategy_matrix_shadow_v1.py")
    app = tmp_path / "legacy"
    script = app / "app/scripts" / script_name
    script.parent.mkdir(parents=True)
    script.write_text("")
    monkeypatch.setattr(m, "_S8_UNIFIED_CODE_ROOT", None)
    called = []
    def run(args, **kw):
        called.append(args)
        return subprocess.CompletedProcess(args, 0, "{}", "")
    monkeypatch.setattr(m, "subprocess", SimpleNamespace(run=run))
    result = getattr(m, fn)(app, upstream_status="PASS")
    assert result["status"] == "PASS"
    assert len(called) == 1
    assert called[0] == [m.sys.executable, str(script), "--state-root",
                         str(app / "research" / {
                             "market": "spot_v4_unified_market_context_v1",
                             "invalidation": "spot_v4_unified_invalidation_research_v1",
                             "generation": "spot_v4_unified_generation_requalification_v1",
                             "entry": "spot_v4_final_entry_policy_v1",
                             "qualification_evidence": "spot_v4_final_qualification_inputs_v1",
                             "qualification": "spot_v4_unified_final_qualification_v1",
                         }[stage])]


@pytest.mark.parametrize("stage,fn,script_name", STAGES)
def test_bad_s8_root_never_launches(stage, fn, script_name, tmp_path, monkeypatch):
    m = module("bad_root_" + stage, "spot_v4_strategy_matrix_shadow_v1.py")
    root = tmp_path / "code"
    script = root / "scripts" / script_name
    script.parent.mkdir(parents=True)
    script.write_text("")
    monkeypatch.setattr(m, "_S8_UNIFIED_CODE_ROOT", root)
    monkeypatch.setattr(m, "_s8_unified_selection", {"runtime_root": str(BS)}, raising=False)
    called = []
    monkeypatch.setattr(m, "subprocess", SimpleNamespace(run=lambda *a, **k: called.append(a)))
    result = getattr(m, fn)(tmp_path, upstream_status="PASS")
    assert result["status"] == "FAIL_OPEN"
    assert result["error_type"] == "RuntimeError"
    assert not called


def test_s8_mover_fallback_uses_protected_snapshot_and_state(monkeypatch):
    m = module("mover_candidate_paths", "spot_v4_unified_market_context_v1.py")
    monkeypatch.setenv("SPOT_V4_S8_TRUSTED_CODE_ROOT", "/opt/trusted/app")
    monkeypatch.setenv("SPOT_V4_S8_MUTABLE_RUNTIME_ROOT", str(BS))
    paths = m._s8_mover_fallback_paths()
    assert paths["fresh_rotation_path"] == BS / "research/spot_v4_bs_fresh_rotation_refresh_v1/fresh_rotation_top10_latest.json"
    assert paths["state_root"] == BS / "research/spot_v4_market_mover_resilience_context_v1"


def test_legacy_mover_fallback_unchanged(monkeypatch):
    m = module("mover_legacy_paths", "spot_v4_unified_market_context_v1.py")
    monkeypatch.delenv("SPOT_V4_S8_TRUSTED_CODE_ROOT", raising=False)
    assert m._s8_mover_fallback_paths() == {}


def test_bad_s8_mover_root_denied(monkeypatch):
    m = module("mover_bad_root", "spot_v4_unified_market_context_v1.py")
    monkeypatch.setenv("SPOT_V4_S8_TRUSTED_CODE_ROOT", "/opt/trusted/app")
    monkeypatch.setenv("SPOT_V4_S8_MUTABLE_RUNTIME_ROOT", "/home/legacy")
    with pytest.raises(RuntimeError, match="S8_MARKET_FALLBACK_ROOT_MISMATCH"):
        m._s8_mover_fallback_paths()


def test_qualification_owner_is_bs_local_optional_never_paper_runtime():
    m = module("q_owner_guard", "spot_v4_strategy_matrix_shadow_v1.py")
    entries = m._S8_PHASE_INPUTS["qualification"]
    owner = next(value for flag, value in entries if flag == "--owner-state")
    assert owner == "paper/latest_states.json"
    assert str(BS / owner) != "/var/lib/bottrade-spot-s8/paper/latest_states.json"
