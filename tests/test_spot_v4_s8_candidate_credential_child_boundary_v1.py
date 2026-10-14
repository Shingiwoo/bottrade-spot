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



def candidate_facade():
    tree = ast.parse(BS_SCRIPT.read_text())
    cls = next(n for n in tree.body if isinstance(n, ast.If)
               and any(isinstance(x, ast.ClassDef) and x.name == "_S8CandidateSubprocess"
                       for x in n.body))
    node = next(x for x in cls.body if isinstance(x, ast.ClassDef)
                and x.name == "_S8CandidateSubprocess")
    namespace = {"Any": object,
                 "subprocess": types.SimpleNamespace(CompletedProcess=object)}
    exec(compile(ast.fix_missing_locations(ast.Module(body=[node], type_ignores=[])),
                 str(BS_SCRIPT), "exec"), namespace)
    return namespace["_S8CandidateSubprocess"], namespace


def test_existing_unified_bs_calls_preserved_with_candidate_only_facade():
    tree = ast.parse(BS_SCRIPT.read_text())
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
             and isinstance(n.func, ast.Attribute)
             and isinstance(n.func.value, ast.Name)
             and n.func.value.id == "subprocess"
             and n.func.attr == "run"]
    # Exactly one additional research-only Stage call is approved in the
    # integrated L3 source; every subprocess.run remains intercepted by the
    # existing S8 candidate-only sanitized environment facade.
    assert len(calls) == 27
    stage = next(
        node for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name == "_run_unified_opportunity_stage_receipt_sidecar"
    )
    stage_calls = [
        node for node in ast.walk(stage)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "subprocess"
        and node.func.attr == "run"
    ]
    assert len(stage_calls) == 1
    assert "--stage-receipts-only" in ast.unparse(stage_calls[0])
    assert "env=" not in ast.unparse(stage_calls[0])
    assert len([n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)
                and n.name == "_S8CandidateSubprocess"]) == 1


def test_candidate_facade_explicit_sanitized_env():
    fake_runs = []
    facade, ns = candidate_facade()
    ns.update({
        "_s8_unified_selection": selection(),
        "_s8_candidate_child_environment": candidate_child_environment,
        "os": types.SimpleNamespace(environ=inherited()),
        "_s8_original_subprocess": types.SimpleNamespace(
            run=lambda *args, **kwargs: fake_runs.append((args, kwargs))),
    })
    facade().run(["python", "-c", "pass"], check=False)
    assert len(fake_runs) == 1
    env = fake_runs[0][1]["env"]
    assert "BINANCE_API_KEY" not in env
    assert "TELEGRAM_BOT_TOKEN" not in env
    assert env["PYTHONPATH"] == str(ROOT)


def test_candidate_facade_rejects_a_second_env_owner():
    facade, ns = candidate_facade()
    ns.update({
        "_s8_unified_selection": selection(),
        "_s8_candidate_child_environment": candidate_child_environment,
        "os": types.SimpleNamespace(environ=inherited()),
        "_s8_original_subprocess": types.SimpleNamespace(
            run=lambda *a, **kw: None),
    })
    import pytest
    with pytest.raises(RuntimeError, match="owner collision"):
        facade().run(["python"], env={"X": "Y"})


def test_legacy_not_modified_by_facade():
    tree = ast.parse(BS_SCRIPT.read_text())
    named = [n for n in tree.body if isinstance(n, ast.If) and
             any(isinstance(x, ast.ClassDef) and x.name == "_S8CandidateSubprocess"
                 for x in n.body)]
    assert len(named) == 1
    assert ast.unparse(named[0].test) == "_S8_UNIFIED_CODE_ROOT is not None"
