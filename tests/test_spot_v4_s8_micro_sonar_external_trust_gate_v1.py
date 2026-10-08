"""S8R-4N: external Micro Sonar cannot execute in opt-in candidate mode.

Import/execution of full Signal Dev is intentionally prohibited in this
isolated test. Compile ONLY the actual sidecar function AST from Git source,
which tests the real early branch without invoking the production modules.
"""
from __future__ import annotations

import ast
from pathlib import Path
from types import SimpleNamespace

SRC = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_canonical_signal_dev_paper_v1.py"


def _function():
    source = ast.parse(SRC.read_text(encoding="utf-8"), filename=str(SRC))
    node = next(n for n in source.body
                if isinstance(n, ast.FunctionDef)
                and n.name == "_run_micro_sonar_sidecar")
    module = ast.Module(body=[node], type_ignores=[])
    ast.fix_missing_locations(module)
    return compile(module, str(SRC), "exec")


class NeverAccessRunner:
    def is_file(self):
        raise AssertionError("external writable script was accessed")


def _runner(opt_in: bool, runner: object):
    namespace = {
        "_S8_TRUSTED_ROOT": ("/opt/bottrade-spot/releases/mock/app" if opt_in else ""),
        "MICRO_SONAR_RUNNER": runner,
        "Any": object,
        "Path": Path,
    }
    exec(_function(), namespace, namespace)
    return namespace["_run_micro_sonar_sidecar"]


def test_candidate_blocks_before_any_external_worktree_access():
    result = _runner(True, NeverAccessRunner())()
    assert result["status"] == "SKIP_S8_EXTERNAL_MICRO_SONAR_SOURCE_UNTRUSTED"
    assert result["decision_authority"] == "NONE"
    assert result["execution_effect"] == "NONE"
    assert result["ready_mutation"] is False
    assert result["paper_mutation"] is False


def test_legacy_missing_external_runner_still_preserves_old_skip():
    result = _runner(False, SimpleNamespace(is_file=lambda: False))()
    assert result["status"] == "SKIP_RUNNER_MISSING"
    assert result["decision_authority"] == "NONE"


def test_canonical_candidate_skip_cannot_be_interpreted_as_pass():
    result = _runner(True, NeverAccessRunner())()
    assert result["status"] != "PASS"
    assert result["reason"] == "EXTERNAL_WORKTREE_ACL_PROVENANCE_NOT_ATTESTED"


def test_no_enable_toggle_bypasses_candidate_skip():
    src = SRC.read_text(encoding="utf-8")
    assert "if _S8_TRUSTED_ROOT:" in src
    assert "SKIP_S8_EXTERNAL_MICRO_SONAR_SOURCE_UNTRUSTED" in src
    assert "if sidecar.get(\"status\") == \"PASS\":" in src
    # When Micro Sonar is skipped the minute FAST sidecar is also skipped.
    # This must remain a separately documented S8 shadow data limitation.
    assert "SKIP_MICRO_NOT_PASS" in src


def test_function_contains_no_production_change_outside_candidate_gate():
    tree = ast.parse(SRC.read_text(encoding="utf-8"))
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef)
              and n.name == "_run_micro_sonar_sidecar")
    # Existing SHA check stays after the candidate gate.
    branches = [n for n in fn.body if isinstance(n, ast.If)]
    assert branches and "S8_TRUSTED_ROOT" in ast.unparse(branches[0].test)
    assert "SKIP_RUNNER_MISSING" in ast.unparse(fn)
    assert "MICRO_SONAR_EXPECTED_SHA" in ast.unparse(fn)
