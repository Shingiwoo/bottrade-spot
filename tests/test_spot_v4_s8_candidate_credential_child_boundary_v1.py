"""Opt-in-only child credential isolation tests. No producer or order executed."""
from __future__ import annotations

import ast
from pathlib import Path
import types

from spot_v4_s8_hotpath_opt_in_v1 import candidate_child_environment

ROOT = Path(__file__).resolve().parents[1]
S8_ROOT = ROOT / "scripts/spot_v4_s8_hotpath_opt_in_v1.py"
BS_SCRIPT = ROOT / "scripts/spot_v4_strategy_matrix_shadow_v1.py"


def selection():
    return {"enabled": True, "code_root": ROOT,
            "runtime_root": Path("/home/coin_screener_v4_0_0_rc1_1")}


def inherited():
    return {
        "PATH": "/usr/bin:/bin", "LANG": "C.UTF-8",
        "SPOT_V4_FAST_REQUIRE_SONAR_ACTIONABLE": "true",
        "SPOT_V4_S8_TRUSTED_CODE_ROOT": str(ROOT),
        "PYTHONPATH": "/tmp/untrusted",
        "LD_PRELOAD": "/tmp/inject.so",
        "BINANCE_API_KEY": "FAKE_TEST_ONLY",
        "BINANCE_API_SECRET": "FAKE_TEST_ONLY",
        "BOT_TOKEN": "FAKE_TEST_ONLY",
        "TELEGRAM_BOT_TOKEN": "FAKE_TEST_ONLY",
        "SPOT_PRIVATE_KEY_PATH": "/tmp/fake",
        "CREDENTIAL_FILE": "/tmp/fake",
        "WEBHOOK_URL": "https://example.invalid/test",
        "SESSION_KEY": "FAKE_TEST_ONLY",
        "JWT_AUTHORIZATION": "FAKE_TEST_ONLY",
    }


def test_candidate_sanitizes_auth_and_preserves_safe_mode():
    env = candidate_child_environment(selection(), inherited())
    for name in (
        "BINANCE_API_KEY", "BINANCE_API_SECRET", "BOT_TOKEN",
        "TELEGRAM_BOT_TOKEN", "SPOT_PRIVATE_KEY_PATH", "CREDENTIAL_FILE",
        "WEBHOOK_URL", "SESSION_KEY", "JWT_AUTHORIZATION",
        "LD_PRELOAD",
    ):
        assert name not in env, name
    assert env["SPOT_V4_FAST_REQUIRE_SONAR_ACTIONABLE"] == "true"
    assert env["PYTHONPATH"] == str(ROOT)
    assert env["PYTHONNOUSERSITE"] == "1"


def wrapper_function():
    tree = ast.parse(BS_SCRIPT.read_text())
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef)
              and n.name == "_s8_subprocess_run")
    namespace = {}
    exec(compile(ast.fix_missing_locations(ast.Module(body=[fn], type_ignores=[])),
                 str(BS_SCRIPT), "exec"), namespace)
    return namespace["_s8_subprocess_run"]


def test_all_unified_bs_subprocesses_use_guard():
    tree = ast.parse(BS_SCRIPT.read_text())
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
             and isinstance(n.func, ast.Attribute)
             and isinstance(n.func.value, ast.Name)
             and n.func.value.id == "subprocess"
             and n.func.attr == "run"]
    assert len(calls) == 1
    funcs = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)
             and n.name == "_s8_subprocess_run"]
    assert len(funcs) == 1
    assert any(c in ast.walk(funcs[0]) for c in calls)
    wrapped = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
               and isinstance(n.func, ast.Name)
               and n.func.id == "_s8_subprocess_run"]
    assert len(wrapped) == 26


def test_candidate_wrapper_uses_explicit_sanitized_env():
    fake_runs = []
    fn = wrapper_function()
    fn.__globals__.update({
        "_S8_UNIFIED_CODE_ROOT": ROOT,
        "_s8_unified_selection": selection(),
        "_s8_candidate_child_environment": candidate_child_environment,
        "os": types.SimpleNamespace(environ=inherited()),
        "subprocess": types.SimpleNamespace(run=lambda *a, **kw: fake_runs.append((a, kw))),
    })
    fn(["python", "-c", "pass"], check=False)
    assert len(fake_runs) == 1
    env = fake_runs[0][1]["env"]
    assert "BINANCE_API_KEY" not in env and "TELEGRAM_BOT_TOKEN" not in env
    assert env["PYTHONPATH"] == str(ROOT)


def test_legacy_wrapper_has_no_forced_env():
    fake_runs = []
    fn = wrapper_function()
    fn.__globals__.update({
        "_S8_UNIFIED_CODE_ROOT": None,
        "subprocess": types.SimpleNamespace(run=lambda *a, **kw: fake_runs.append((a, kw))),
    })
    fn(["python", "-c", "pass"], check=False)
    assert len(fake_runs) == 1
    assert "env" not in fake_runs[0][1]
