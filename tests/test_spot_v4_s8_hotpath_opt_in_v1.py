"""S8R-4L candidate opt-in negative tests. No live service or trading call."""
from __future__ import annotations

import ast
import importlib.util
from contextlib import contextmanager
import os
from pathlib import Path
import sys
from types import ModuleType
from unittest.mock import patch
import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _module():
    # The pure code/data contract is loaded from source in the test worktree;
    # never load or import the active VPS application.
    path = SCRIPTS / "spot_v4_s8_code_root_paths_v1.py"
    _load("spot_v4_s8_code_root_paths_v1", path)
    return _load("spot_v4_s8_hotpath_opt_in_v1", SCRIPTS / "spot_v4_s8_hotpath_opt_in_v1.py")


@contextmanager
def _isolated_release_module_table():
    """Do not inherit prior pytest modules; restore every module on exit.

    This isolation is TEST ONLY. Production code must still reject modules
    originating outside the immutable release, including preloaded packages.
    """
    with patch.dict(sys.modules):
        for name in tuple(sys.modules):
            if name == "screener_v33" or name.startswith("screener_v33."):
                sys.modules.pop(name, None)
        yield


SHA = "0e964f822a0e43780b243b5b06d51778a0139f5d"


def _candidate(tmp_path):
    base = tmp_path / "releases"
    root = base / SHA / "app"
    script = root / "scripts" / "spot_v4_canonical_signal_dev_paper_v1.py"
    script.parent.mkdir(parents=True)
    script.write_text("from __future__ import annotations\n")
    return {
        "script": script, "root": root, "base": base,
        "state": tmp_path / "mutable_runtime",
        "env": {
            "SPOT_V4_S8_TRUSTED_CODE_ROOT": str(root),
            "SPOT_V4_S8_EXACT_MERGED_SHA": SHA,
            "SPOT_V4_S8_RELEASE_BASE": str(base),
            "SPOT_V4_S8_MUTABLE_RUNTIME_ROOT": str(tmp_path / "mutable_runtime"),
        },
    }


def test_no_optin_returns_original_code_and_state_defaults(tmp_path):
    m = _module()
    r = m.select("/tmp/nonexistent.py", environment={}, search_path=[])
    assert r["enabled"] is False
    assert r["code_root"] == m.LEGACY_APP
    assert r["runtime_root"] == m.LEGACY_ROOT


def test_good_candidate_is_still_not_deploy_authorized(tmp_path):
    m = _module()
    c = _candidate(tmp_path)
    with _isolated_release_module_table():
        r = m.select(c["script"], environment=c["env"], search_path=[str(c["root"])])
    assert r["enabled"] is True
    assert r["candidate_only"] is True
    assert r["deployment_authorized"] is False
    assert r["code_root"] != r["runtime_root"]
    assert m.child_code_path(r, "scripts/scanner.py") == c["root"] / "scripts" / "scanner.py"


def test_optin_cannot_execute_script_from_old_mutable_source(tmp_path):
    m = _module()
    c = _candidate(tmp_path)
    legacy_script = c["state"] / "app" / "scripts" / c["script"].name
    legacy_script.parent.mkdir(parents=True)
    legacy_script.write_text("print('never executed')\n")
    with pytest.raises(m.PathContractError):
        m.select(legacy_script, environment=c["env"], search_path=[str(c["root"])])


@pytest.mark.parametrize("field,value", [
    ("SPOT_V4_S8_EXACT_MERGED_SHA", "main"),
    ("SPOT_V4_S8_TRUSTED_CODE_ROOT", "/tmp/not-the-candidate"),
    ("SPOT_V4_S8_RELEASE_BASE", "/home/coin_screener_v4_0_0_rc1_1"),
])
def test_invalid_release_parameters_fail_closed(tmp_path, field, value):
    m = _module()
    c = _candidate(tmp_path)
    c["env"][field] = value
    with pytest.raises(m.PathContractError):
        m.select(c["script"], environment=c["env"], search_path=[str(c["root"])])


def test_legacy_path_remaining_in_import_search_is_rejected(tmp_path):
    m = _module()
    c = _candidate(tmp_path)
    with pytest.raises(m.PathContractError):
        m.select(c["script"], environment=c["env"],
                 search_path=[str(c["root"]), str(c["state"] / "app")])


@pytest.mark.parametrize("entry", ["", ".", "relative/path"])
def test_cwd_relative_import_entry_rejected(tmp_path, entry):
    m = _module()
    c = _candidate(tmp_path)
    with pytest.raises(m.PathContractError):
        m.select(c["script"], environment=c["env"], search_path=[str(c["root"]), entry])


def test_preloaded_legacy_package_is_rejected(tmp_path):
    m = _module()
    c = _candidate(tmp_path)
    fake = ModuleType("screener_v33")
    fake.__file__ = str(c["state"] / "app" / "screener_v33" / "__init__.py")
    with patch.dict(sys.modules, {"screener_v33": fake}):
        with pytest.raises(m.PathContractError):
            m.select(c["script"], environment=c["env"], search_path=[str(c["root"])])


def test_child_scanner_and_client_must_be_release_local(tmp_path):
    m = _module()
    c = _candidate(tmp_path)
    with _isolated_release_module_table():
        selection = m.select(c["script"], environment=c["env"], search_path=[str(c["root"])])
    trusted = tmp_path / "trusted-python"
    kwargs = {
        "scanner": c["root"] / "scripts" / "spot_v4_bs_fresh_rotation_top10_v1.py",
        "client": c["root"] / "screener_v33" / "client.py",
        "interpreter": trusted,
    }
    assert m.reject_legacy_executable(selection, **kwargs) is None
    for name, bad in (
        ("scanner", c["state"] / "app" / "scripts" / "spot_v4_bs_fresh_rotation_top10_v1.py"),
        ("client", c["state"] / "app" / "screener_v33" / "client.py"),
        ("interpreter", c["state"] / ".venv" / "bin" / "python"),
    ):
        args = dict(kwargs)
        args[name] = bad
        with pytest.raises(m.PathContractError):
            m.reject_legacy_executable(selection, **args)


def test_signal_dev_entrypoint_has_optin_before_project_imports_and_retains_data_root():
    tree = ast.parse((SCRIPTS / "spot_v4_canonical_signal_dev_paper_v1.py").read_text())
    src = (SCRIPTS / "spot_v4_canonical_signal_dev_paper_v1.py").read_text()
    assert src.index("_select_s8_hotpath(__file__)") < src.index("from screener_v33.client import")
    assert "MUTABLE_RUNTIME_ROOT = Path(_s8_candidate[\"runtime_root\"])" in src
    assert "runtime_root = APP_ROOT.parent" not in src
    assert "runtime_root = MUTABLE_RUNTIME_ROOT" in src
    assert "if not _S8_TRUSTED_ROOT:\n        _load_env_file(_LEGACY_APP_ROOT / \".env\")" in src
    assert "os.environ[\"PYTHONPATH\"] = str(APP_ROOT)" in src
    assert isinstance(tree, ast.Module)


def test_fresh_rotation_rejects_unsafe_explicit_runner_before_any_writer():
    source = (SCRIPTS / "spot_v4_bs_fresh_rotation_refresh_v1.py").read_text()
    assert "if _S8_CODE_ROOT_OPT_IN:" in source
    assert "_s8_reject_legacy_executable(" in source
    assert source.index("_s8_reject_legacy_executable(") < source.index("scanner_blob = blob_fn(scanner_path)")
    assert "**({\"env\": _s8_child_env} if _s8_child_env is not None else {})" in source


def test_bad_code_symlink_in_source_script_rejected(tmp_path):
    m = _module()
    c = _candidate(tmp_path)
    c["script"].unlink()
    c["script"].symlink_to(c["state"] / "fake.py")
    with pytest.raises(m.PathContractError):
        m.select(c["script"], environment=c["env"], search_path=[str(c["root"])])
