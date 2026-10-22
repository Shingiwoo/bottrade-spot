from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_external_intelligence_runs_from_existing_unified_bs_cycle():
    source = (ROOT / "scripts/spot_v4_strategy_matrix_shadow_v1.py").read_text(encoding="utf-8")
    assert "def _run_external_intelligence_shadow_sidecar" in source
    assert "EXTERNAL_INTELLIGENCE_SHADOW_SIDECAR=" in source
    assert "spot_v4_external_intelligence_shadow_v1.py" in source
    assert '"status": "FAIL_OPEN"' in source
    assert '"decision_authority": "NONE"' in source
    assert '"execution_effect": "NONE"' in source


def test_no_dedicated_external_intelligence_timer_is_shipped():
    assert not (ROOT / "ops/systemd/spot-v4-external-intelligence-shadow-v1.timer").exists()
    assert not (ROOT / "ops/systemd/spot-v4-external-intelligence-shadow-v1.service").exists()


def _isolated_function():
    """Compile one source function without importing a live pipeline."""
    import ast
    import os
    import subprocess
    import sys
    from types import SimpleNamespace
    from unittest.mock import Mock
    source = (ROOT / "scripts/spot_v4_strategy_matrix_shadow_v1.py").read_text()
    nodes = ast.parse(source)
    target = next(x for x in nodes.body if isinstance(x, ast.FunctionDef)
                  and x.name == "_run_external_intelligence_shadow_sidecar")
    target.decorator_list = []
    code = compile(ast.Module(body=[target], type_ignores=[]), "<isolated>", "exec")
    ns = {"os": os, "sys": sys, "subprocess": subprocess,
          "Path": Path, "Any": object,
          "_s8_unified_code_app": lambda root: root}
    exec(code, ns)
    return ns["_run_external_intelligence_shadow_sidecar"]


def test_s8_isolation_skips_legacy_external_fetch_before_spawning(monkeypatch, tmp_path):
    from unittest.mock import Mock
    fn = _isolated_function()
    monkeypatch.setenv("SPOT_V4_S8_MUTABLE_RUNTIME_ROOT", "/var/lib/bottrade-spot-s8/bs")
    monkeypatch.setenv("SPOT_V4_S8_PUBLIC_MARKET_SOCKET", "/run/spot-s8-public.sock")
    monkeypatch.setattr("subprocess.run", Mock(side_effect=AssertionError("child_spawned")))
    result = fn(tmp_path)
    assert result["status"] == "SKIP_S8_EXTERNAL_INGRESS_NOT_AVAILABLE"
    assert result["reason"] == "PRIVATE_NETWORK_AND_LEGACY_WRITE_ROOT_INCOMPATIBLE"
    assert result["decision_authority"] == result["execution_effect"] == "NONE"
    assert all(result[k] is False for k in
               ("ready_mutation", "paper_mutation", "be_mutation", "live_order_change"))


def test_classic_non_isolated_existing_shadow_path_unchanged(monkeypatch, tmp_path):
    from unittest.mock import Mock
    fn = _isolated_function()
    monkeypatch.delenv("SPOT_V4_S8_MUTABLE_RUNTIME_ROOT", raising=False)
    monkeypatch.delenv("SPOT_V4_S8_PUBLIC_MARKET_SOCKET", raising=False)
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    (scripts / "spot_v4_external_intelligence_shadow_v1.py").touch()
    child = Mock(returncode=0, stdout="MODEL=SHADOW", stderr="")
    runner = Mock(return_value=child)
    monkeypatch.setattr("subprocess.run", runner)
    result = fn(tmp_path)
    assert result["status"] == "PASS"
    assert result["decision_authority"] == result["execution_effect"] == "NONE"
    assert runner.call_args.kwargs["timeout"] == 45


def test_partial_s8_env_is_not_enough_to_change_classic_behavior(monkeypatch, tmp_path):
    from unittest.mock import Mock
    fn = _isolated_function()
    monkeypatch.setenv("SPOT_V4_S8_MUTABLE_RUNTIME_ROOT", "/var/lib/partial")
    monkeypatch.delenv("SPOT_V4_S8_PUBLIC_MARKET_SOCKET", raising=False)
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "spot_v4_external_intelligence_shadow_v1.py").touch()
    runner = Mock(return_value=Mock(returncode=1, stdout="", stderr="not available"))
    monkeypatch.setattr("subprocess.run", runner)
    assert fn(tmp_path)["status"] == "FAIL_OPEN"
    assert runner.called
