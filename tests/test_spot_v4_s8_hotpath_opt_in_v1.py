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


def _unified_script_code_root_function():
    # Load only the source AST function, not the root scheduler or its imports.
    source = (SCRIPTS / "spot_v4_strategy_matrix_shadow_v1.py").read_text()
    tree = ast.parse(source)
    fn = next(node for node in tree.body if isinstance(node, ast.FunctionDef)
              and node.name == "_s8_unified_code_app")
    function_only = ast.Module(body=[fn], type_ignores=[])
    namespace = {"Path": Path, "_S8_UNIFIED_CODE_ROOT": None}
    # These legacy AST dispatch fixtures deliberately use tmp_path, not the
    # canonical protected S8 root. Stub input binding only in this no-execution
    # harness: exact mappings, root rejection and legacy [] are exercised by
    # test_s8_phase7_8_protected_inputs.py. Preserve the dispatch/rollback checks.
    namespace["_s8_phase_input_args"] = lambda app_root, stage: (
        ["--qa-only-protected-input", str(app_root / "research" / stage)]
        if namespace["_S8_UNIFIED_CODE_ROOT"] is not None else []
    )
    exec(compile(function_only, "<isolated-unified-code-root-test>", "exec"), namespace)
    return source, namespace


def _install_current_s8_phase_input_contract(source, namespace):
    """Compile the actual S8 Phase2-6 source-path map and guard, no stubs."""
    tree = ast.parse(source)
    owners = [
        node for node in tree.body
        if (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.target.id == "_S8_PHASE_INPUTS"
        ) or (
            isinstance(node, ast.FunctionDef)
            and node.name == "_s8_phase_input_args"
        )
    ]
    assert len(owners) == 2
    exec(compile(ast.fix_missing_locations(
        ast.Module(body=owners, type_ignores=[])),
        "<current-s8-phase-input-contract>", "exec"
    ), namespace)


def test_unified_bs_root_service_retains_legacy_scripts_until_optin(tmp_path):
    source, ns = _unified_script_code_root_function()
    app = tmp_path / "mutable-runtime"
    assert ns["_s8_unified_code_app"](app) == app / "app"
    assert (ns["_s8_unified_code_app"](app) / "scripts" / "scanner.py"
            == app / "app" / "scripts" / "scanner.py")


def test_unified_bs_root_service_uses_release_code_and_mutable_state(tmp_path):
    source, ns = _unified_script_code_root_function()
    runtime = tmp_path / "mutable-runtime"
    release = tmp_path / "releases" / SHA / "app"
    ns["_S8_UNIFIED_CODE_ROOT"] = release
    assert ns["_s8_unified_code_app"](runtime) == release
    assert ns["_s8_unified_code_app"](runtime) / "scripts" / "child.py" == release / "scripts" / "child.py"
    assert runtime / "research" != release / "research"
    # All existing direct app/scripts subprocess paths are forced through
    # the S8 function; no implicit legacy child path remains in opt-in.
    assert source.count('app_root / "app"') == 1
    assert 'app_root / "app" / "scripts"' not in source
    assert 'str(app_root / "app")' not in source


def test_unified_bs_root_service_checks_exact_sha_before_project_import():
    source, ns = _unified_script_code_root_function()
    assert source.index("_s8_select_hotpath(__file__)") < source.index(
        "from screener_v33.spot_v4.strategy_matrix_shadow import (")
    assert source.index('sys.path.insert(0, str(_S8_UNIFIED_CODE_ROOT))') < source.index(
        "from screener_v33.spot_v4.strategy_matrix_shadow import (")
    assert 'SPOT_V4_S8_TRUSTED_CODE_ROOT' in source
    assert 'S8 Unified BS candidate interpreter remains in mutable runtime' in source



def test_unified_bs_dispatches_children_from_exact_candidate_root(tmp_path):
    from types import SimpleNamespace
    source, ns = _unified_script_code_root_function()
    tree = ast.parse(source)
    names = {
        "_run_bs_pure_discovery_sidecar",
        "_run_bs_fresh_rotation_sidecar",
        "_run_fast_strength_ingress_sidecar",
    }
    funcs = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
    assert len(funcs) == len(names)
    calls = []

    def fake_run(command, **kwargs):
        calls.append(list(command))
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    module = ast.Module(body=funcs, type_ignores=[])
    ns.update({
        "sys": SimpleNamespace(executable="/verified/test-python"),
        "subprocess": SimpleNamespace(run=fake_run),
        "Any": object,
        "_s8_protected_micro_latest": lambda: Path("/opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1/latest.json"),
        "_S8MicroPathError": RuntimeError,
    })
    exec(compile(module, "<isolated-unified-dispatch>", "exec"), ns)
    legacy = tmp_path / "mutable"
    release = tmp_path / "releases" / SHA / "app"
    ns["_S8_UNIFIED_CODE_ROOT"] = release
    for name in (
        "spot_v4_bs_pure_discovery_refresh_v1.py",
        "spot_v4_bs_fresh_rotation_refresh_v1.py",
        "spot_v4_fast_strength_ingress_v1.py",
    ):
        path = release / "scripts" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# TEST ONLY; NEVER EXECUTED\n")

    assert ns["_run_bs_pure_discovery_sidecar"](legacy)["status"] == "PASS"
    assert ns["_run_bs_fresh_rotation_sidecar"](legacy)["status"] == "PASS"
    assert ns["_run_fast_strength_ingress_sidecar"](legacy, upstream_status="PASS")["status"] == "PASS"
    assert len(calls) == 3
    assert [Path(a[1]) for a in calls] == [
        release / "scripts" / name for name in (
            "spot_v4_bs_pure_discovery_refresh_v1.py",
            "spot_v4_bs_fresh_rotation_refresh_v1.py",
            "spot_v4_fast_strength_ingress_v1.py",
        )
    ]
    assert calls[0][calls[0].index("--app-root") + 1] == str(release)
    assert calls[0][calls[0].index("--runtime-root") + 1] == str(legacy)
    assert all(all("/mutable/app/scripts" not in arg for arg in command) for command in calls)

    # Missing in the candidate cannot silently execute from legacy source.
    (release / "scripts" / "spot_v4_bs_fresh_rotation_refresh_v1.py").unlink()
    assert ns["_run_bs_fresh_rotation_sidecar"](legacy)["status"] == "SKIP_SOURCE_MISSING"
    assert len(calls) == 3


def test_unified_bs_phase3_invalidation_uses_release_code_and_legacy_state(tmp_path):
    # Compile the actual existing Phase-3 helper; no service or script execution.
    from types import SimpleNamespace
    source, ns = _unified_script_code_root_function()
    tree = ast.parse(source)
    fn = next(node for node in tree.body
              if isinstance(node, ast.FunctionDef)
              and node.name == "_run_unified_invalidation_sidecar")
    calls = []

    def fake_run(args, **kwargs):
        calls.append(list(args))
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    ns.update({
        "sys": SimpleNamespace(executable="/verified/test-python"),
        "subprocess": SimpleNamespace(run=fake_run),
        "Any": object,
    })
    exec(compile(ast.fix_missing_locations(ast.Module(body=[fn], type_ignores=[])),
                 "<exact-existing-phase3-dispatch>", "exec"), ns)

    runtime = tmp_path / "mutable-runtime"
    legacy = runtime / "app" / "scripts" / "spot_v4_unified_invalidation_research_v1.py"
    release = tmp_path / "releases" / SHA / "app"
    trusted = release / "scripts" / legacy.name
    for path in (legacy, trusted):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# QA ONLY; never executed")

    ns["_S8_UNIFIED_CODE_ROOT"] = release
    ns["_s8_unified_selection"] = {
        "runtime_root": "/var/lib/bottrade-spot-s8/bs"
    }
    _install_current_s8_phase_input_contract(source, ns)
    # #1170: candidate cannot read old mutable state even with release code.
    assert ns["_run_unified_invalidation_sidecar"](
        runtime, upstream_status="PASS")["status"] == "FAIL_OPEN"
    assert calls == []
    bs_root = Path("/var/lib/bottrade-spot-s8/bs")
    assert ns["_run_unified_invalidation_sidecar"](
        bs_root, upstream_status="PASS")["status"] == "PASS"
    assert len(calls) == 1
    assert Path(calls[0][1]) == trusted
    assert Path(calls[0][calls[0].index("--state-root") + 1]) == (
        bs_root / "research" / "spot_v4_unified_invalidation_research_v1")
    assert calls[0][calls[0].index("--market-context-state") + 1] == str(
        bs_root / "research/spot_v4_unified_market_context_v1/latest.json"
    )

    trusted.unlink()
    assert ns["_run_unified_invalidation_sidecar"](
        bs_root, upstream_status="PASS")["status"] == "SKIP_SOURCE_MISSING"
    assert len(calls) == 1  # never execute mutable legacy fallback

    ns["_S8_UNIFIED_CODE_ROOT"] = None
    assert ns["_run_unified_invalidation_sidecar"](
        runtime, upstream_status="PASS")["status"] == "PASS"
    assert len(calls) == 2
    assert Path(calls[1][1]) == legacy

    assert ns["_run_unified_invalidation_sidecar"](
        runtime, upstream_status="SKIP_UPSTREAM_NOT_PASS")["status"] == "SKIP_UPSTREAM_NOT_PASS"
    assert len(calls) == 2


@pytest.mark.parametrize("function_name,script_name", [
    ("_run_lane_parent_thesis_lifecycle_sidecar",
     "spot_v4_lane_parent_thesis_lifecycle_v1.py"),
    ("_run_lane_regime_remaining_move_sidecar",
     "spot_v4_lane_regime_remaining_move_v1.py"),
    ("_run_p4_fast_pullback_holdout_sidecar",
     "spot_v4_p4_fast_pullback_repair_shadow_v1.py"),
])
def test_s8_existing_research_children_cannot_dispatch_mutable_legacy_source(
    tmp_path, function_name, script_name
):
    # Root-owned existing Unified BS must never execute UID994-writable legacy
    # code under candidate S8. Research/lane policy is unchanged, not promoted.
    from types import SimpleNamespace
    source, ns = _unified_script_code_root_function()
    fn = next(n for n in ast.parse(source).body
              if isinstance(n, ast.FunctionDef) and n.name == function_name)
    calls = []
    ns.update({
        "sys": SimpleNamespace(executable="/verified/python"),
        "subprocess": SimpleNamespace(
            run=lambda argv, **kw: (
                calls.append(list(argv)) or
                SimpleNamespace(returncode=0, stdout="", stderr=""))),
        "Any": object,
    })
    exec(compile(ast.fix_missing_locations(ast.Module(body=[fn], type_ignores=[])),
                 "<qa-existing-research-dispatch>", "exec"), ns)
    runtime = tmp_path / "mutable"
    release = tmp_path / "releases" / SHA / "app"
    legacy = runtime / "app" / "scripts" / script_name
    trusted = release / "scripts" / script_name
    for path in (legacy, trusted):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# synthetic, never executed")
    ns["_S8_UNIFIED_CODE_ROOT"] = release
    call = ns[function_name]
    assert call(runtime, upstream_status="PASS")["status"] == "PASS"
    assert len(calls) == 1
    assert calls[0][1] == str(trusted)
    if "--state-root" in calls[0]:
        assert str(runtime / "research") in calls[0][calls[0].index("--state-root") + 1]
    trusted.unlink()
    assert call(runtime, upstream_status="PASS")["status"] == "SKIP_SOURCE_MISSING"
    assert len(calls) == 1  # never fallback to mutable legacy executable
    ns["_S8_UNIFIED_CODE_ROOT"] = None
    assert call(runtime, upstream_status="PASS")["status"] == "PASS"
    assert calls[1][1] == str(legacy)
    assert call(runtime, upstream_status="SKIP")["status"] == "SKIP_UPSTREAM_NOT_PASS"
    assert len(calls) == 2


def test_unified_bs_unopted_child_still_uses_existing_location(tmp_path):
    from types import SimpleNamespace
    source, ns = _unified_script_code_root_function()
    tree = ast.parse(source)
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef)
              and n.name == "_run_bs_fresh_rotation_sidecar")
    calls = []
    ns.update({
        "sys": SimpleNamespace(executable="/verified/test-python"),
        "subprocess": SimpleNamespace(run=lambda args, **kwargs:
            (calls.append(list(args)) or SimpleNamespace(returncode=0, stdout="", stderr=""))),
        "Any": object,
    })
    exec(compile(ast.Module(body=[fn], type_ignores=[]), "<isolated-legacy-dispatch>", "exec"), ns)
    runtime = tmp_path / "runtime"
    old_script = runtime / "app" / "scripts" / "spot_v4_bs_fresh_rotation_refresh_v1.py"
    old_script.parent.mkdir(parents=True)
    old_script.write_text("# TEST ONLY; NEVER EXECUTED\n")
    assert ns["_run_bs_fresh_rotation_sidecar"](runtime)["status"] == "PASS"
    assert len(calls) == 1 and Path(calls[0][1]) == old_script



def _extract_s8_micro_dispatch():
    # Only compile existing function body, never import/run live Signal Dev.
    source = (SCRIPTS / "spot_v4_canonical_signal_dev_paper_v1.py").read_text()
    tree = ast.parse(source)
    fn = next(node for node in tree.body if isinstance(node, ast.FunctionDef)
              and node.name == "_run_micro_sonar_sidecar")
    ns = {"_S8_TRUSTED_ROOT": "/opt/reviewed-exact-sha",
          "_s8_protected_micro_latest": lambda: Path("/opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1/latest.json"),
          "_S8MicroPathError": RuntimeError,
          "Any": object}
    exec(compile(ast.fix_missing_locations(ast.Module(body=[fn], type_ignores=[])),
                 "<isolated-S8-Micro-dispatch>", "exec"), ns)
    return ns


def test_s8_micro_requires_separate_nonroot_principal_before_any_execution(tmp_path):
    from types import SimpleNamespace
    from unittest.mock import patch
    import os
    release = tmp_path / "release" / SHA / "app"
    runner = release / "scripts" / "spot_v4_micro_sonar_observer_v1.py"
    runner.parent.mkdir(parents=True)
    runner.write_text("# QA only")
    ns = _extract_s8_micro_dispatch()
    calls = []
    ns.update({"APP_ROOT": release, "os": SimpleNamespace(geteuid=lambda: 0),
               "subprocess": SimpleNamespace(run=lambda *a, **k: calls.append((a, k)))})
    with patch("pwd.getpwnam", side_effect=KeyError("spotv4micro")):
        out = ns["_run_micro_sonar_sidecar"]()
    assert out["status"] == "SKIP_S8_MICRO_NONROOT_PRINCIPAL_UNAVAILABLE"
    assert out["ready_mutation"] is False
    assert out["paper_mutation"] is False
    assert calls == []


def test_s8_micro_runs_only_trusted_in_tree_script_as_unprivileged_identity(tmp_path):
    from types import SimpleNamespace
    from unittest.mock import patch
    release = tmp_path / "release" / SHA / "app"
    runner = release / "scripts" / "spot_v4_micro_sonar_observer_v1.py"
    runner.parent.mkdir(parents=True)
    runner.write_text("# QA only")
    ns = _extract_s8_micro_dispatch()
    calls = []
    def fake_run(argv, **kwargs):
        calls.append((list(argv), kwargs))
        return SimpleNamespace(returncode=0, stdout="MODEL=MICRO", stderr="")
    ns.update({"APP_ROOT": release,
               "os": SimpleNamespace(geteuid=lambda: 0),
               "sys": SimpleNamespace(executable="/verified/isolated-python"),
               "subprocess": SimpleNamespace(run=fake_run)})
    identity = SimpleNamespace(pw_uid=12345, pw_gid=12346)
    # The parent environment could have secrets, but the child must not.
    with patch("pwd.getpwnam", return_value=identity):
        out = ns["_run_micro_sonar_sidecar"]()
    assert out["status"] == "PASS"
    assert out["decision_authority"] == "NONE"
    assert out["ready_mutation"] is False and out["paper_mutation"] is False
    assert len(calls) == 1
    command, opts = calls[0]
    assert command == [
        "/verified/isolated-python", str(runner), "--state-root",
        "/opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1",
    ]
    assert opts["cwd"] == str(release)
    assert opts["user"] == 12345 and opts["group"] == 12346
    assert opts["extra_groups"] == []
    assert opts["env"] == {
        "PATH": "/usr/bin:/bin", "HOME": "/nonexistent", "LANG": "C.UTF-8",
        "USER": "spotv4micro", "LOGNAME": "spotv4micro",
        "PYTHONPATH": str(release), "PYTHONNOUSERSITE": "1",
        "PYTHONDONTWRITEBYTECODE": "1"}
    assert "API_KEY" not in opts["env"] and "TELEGRAM_TOKEN" not in opts["env"]
    assert opts["timeout"] == 15


def test_s8_micro_fails_closed_without_release_binary_or_safe_principal(tmp_path):
    from types import SimpleNamespace
    from unittest.mock import patch
    release = tmp_path / "release" / SHA / "app"
    script = release / "scripts" / "spot_v4_micro_sonar_observer_v1.py"
    ns = _extract_s8_micro_dispatch()
    calls = []
    ns.update({"APP_ROOT": release,
               "os": SimpleNamespace(geteuid=lambda: 0),
               "subprocess": SimpleNamespace(run=lambda *a, **kw: calls.append(True))})
    assert ns["_run_micro_sonar_sidecar"]()["status"] == "SKIP_S8_MICRO_TRUSTED_RUNNER_MISSING"
    script.parent.mkdir(parents=True)
    script.write_text("# QA only")
    link = script.parent / "other.py"
    script.unlink()
    link.write_text("# QA only")
    script.symlink_to(link)
    assert ns["_run_micro_sonar_sidecar"]()["status"] == "SKIP_S8_MICRO_TRUSTED_RUNNER_MISSING"
    script.unlink()
    script.write_text("# QA only")
    ns["os"] = SimpleNamespace(geteuid=lambda: 12345)
    assert ns["_run_micro_sonar_sidecar"]()["status"] == "SKIP_S8_MICRO_PARENT_NOT_ROOT"
    ns["os"] = SimpleNamespace(geteuid=lambda: 0)
    with patch("pwd.getpwnam", return_value=SimpleNamespace(pw_uid=0, pw_gid=0)):
        assert ns["_run_micro_sonar_sidecar"]()["status"] == "SKIP_S8_MICRO_PRINCIPAL_NOT_NONROOT"
    assert calls == []


def test_s8_micro_child_execution_nonzero_fails_closed_and_no_fast_ingress(tmp_path):
    from types import SimpleNamespace
    from unittest.mock import patch
    release = tmp_path / "release" / SHA / "app"
    runner = release / "scripts" / "spot_v4_micro_sonar_observer_v1.py"
    runner.parent.mkdir(parents=True)
    runner.write_text("# QA only")
    ns = _extract_s8_micro_dispatch()
    ns.update({"APP_ROOT": release,
               "os": SimpleNamespace(geteuid=lambda: 0),
               "sys": SimpleNamespace(executable="/verified/python"),
               "subprocess": SimpleNamespace(run=lambda *a, **kw: SimpleNamespace(
                   returncode=2, stdout="", stderr="permission denied"))})
    with patch("pwd.getpwnam", return_value=SimpleNamespace(pw_uid=12345, pw_gid=12346)):
        out = ns["_run_micro_sonar_sidecar"]()
    assert out["status"] == "FAIL_OPEN"
    assert out["returncode"] == 2
    assert out["ready_mutation"] is False
    assert out["paper_mutation"] is False

def test_s8r3_fast_minute_does_not_run_after_candidate_micro_skip():
    source = (SCRIPTS / "spot_v4_canonical_signal_dev_paper_v1.py").read_text()
    tree = ast.parse(source)
    matches = []
    for n in ast.walk(tree):
        if not isinstance(n, ast.If) or not isinstance(n.test, ast.Compare):
            continue
        if ast.unparse(n.test) == "sidecar.get('status') == 'PASS'":
            calls = [x for x in ast.walk(ast.Module(body=n.body, type_ignores=[]))
                     if isinstance(x, ast.Call)
                     and isinstance(x.func, ast.Name)
                     and x.func.id == "_run_fast_strength_ingress_minute_sidecar"]
            if calls:
                matches.append(n)
    assert len(matches) == 1
    node = matches[0]
    called = []
    ns = {"sidecar": {"status": "SKIP_S8_MICRO_NONROOT_PRINCIPAL_UNAVAILABLE"},
          "_run_fast_strength_ingress_minute_sidecar": lambda: called.append(True)}
    exec(compile(ast.Module(body=[node], type_ignores=[]),
                 "<candidate-fast-skip-fixture>", "exec"), ns)
    assert called == []
    assert ns["fast_strength_minute"]["status"] == "SKIP_MICRO_NOT_PASS"
    assert ns["fast_strength_minute"]["ready_mutation"] is False
    assert ns["fast_strength_minute"]["paper_mutation"] is False



def test_s8_micro_pass_enables_exact_existing_fast_minute_guard():
    # Actual Signal Dev main() branch, but never import/execute service or child.
    tree = ast.parse((SCRIPTS / "spot_v4_canonical_signal_dev_paper_v1.py").read_text())
    nodes = [n for n in ast.walk(tree)
             if isinstance(n, ast.If)
             and ast.unparse(n.test) == "sidecar.get('status') == 'PASS'"
             and any(isinstance(call, ast.Call)
                     and isinstance(call.func, ast.Name)
                     and call.func.id == "_run_fast_strength_ingress_minute_sidecar"
                     for stmt in n.body for call in ast.walk(stmt))]
    assert len(nodes) == 1
    calls = []
    ns = {
        "sidecar": {"status": "PASS", "decision_authority": "NONE"},
        "_run_fast_strength_ingress_minute_sidecar": lambda: (
            calls.append("FAST") or
            {"status": "PASS", "decision_authority": "NONE",
             "execution_effect": "NONE"})
    }
    exec(compile(ast.fix_missing_locations(
        ast.Module(body=[nodes[0]], type_ignores=[])),
        "<exact-micro-pass-to-fast-guard>", "exec"), ns)
    assert calls == ["FAST"]
    assert ns["fast_strength_minute"]["status"] == "PASS"


def _s8_scope_main_guard_for(callee: str):
    """Extract one production guard; never execute the entire Signal Dev."""
    source = (SCRIPTS / "spot_v4_canonical_signal_dev_paper_v1.py").read_text()
    tree = ast.parse(source)
    main = next(x for x in tree.body if isinstance(x, ast.FunctionDef) and x.name == "main")
    found = []
    for node in main.body:
        if not isinstance(node, ast.If):
            continue
        if any(isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
               and call.func.id == callee
               for line in node.body for call in ast.walk(line)):
            found.append(node)
    assert len(found) == 1, f"SCOPED_GUARD_MISSING_OR_AMBIGUOUS:{callee}"
    return compile(ast.fix_missing_locations(
        ast.Module(body=[found[0]], type_ignores=[])),
        "<s8-scope-guard-fixture>", "exec")


def test_s8_scope_micro_to_request_skip_chain_is_strict():
    """Prove actual #942 request is not created if S8 skips external Micro."""
    calls = []
    def forbidden(name):
        def action():
            calls.append(name)
            raise AssertionError("UNSAFE_UPSTREAM_WAS_INVOKED:" + name)
        return action
    ns = {
        "sidecar": {"status": "SKIP_S8_MICRO_NONROOT_PRINCIPAL_UNAVAILABLE"},
        "_run_fast_strength_ingress_minute_sidecar": forbidden("FAST"),
        "_run_sonar_fast_qualification_sidecar": forbidden("QUALIFY"),
        "_run_sonar_entry_decision_sidecar": forbidden("DECIDE"),
        "_run_sonar_generation_request_sidecar": forbidden("REQUEST"),
    }
    for callee in (
        "_run_fast_strength_ingress_minute_sidecar",
        "_run_sonar_fast_qualification_sidecar",
        "_run_sonar_entry_decision_sidecar",
        "_run_sonar_generation_request_sidecar",
    ):
        exec(_s8_scope_main_guard_for(callee), ns)
    assert calls == []
    assert ns["fast_strength_minute"]["status"] == "SKIP_MICRO_NOT_PASS"
    assert ns["fast_qualification"]["status"] == "SKIP_MICRO_NOT_PASS"
    assert ns["entry_decision"]["status"] == "SKIP_FAST_QUALIFICATION_NOT_PASS"
    assert ns["generation_request"]["status"] == "SKIP_SONAR_ENTRY_DECISION_NOT_PASS"
    assert ns["generation_request"]["creates_generation"] is False
    assert ns["generation_request"]["creates_ready"] is False
    assert ns["generation_request"]["creates_paper_signal"] is False
    assert ns["generation_request"]["live_order_change"] is False


def test_s8_scope_request_guard_is_positive_only_when_decision_passes():
    calls = []
    ns = {
        "entry_decision": {"status": "PASS"},
        "_run_sonar_generation_request_sidecar": lambda: (
            calls.append("REQUEST") or
            {"status": "PASS", "decision_authority": "REQUEST_ONLY",
             "creates_generation": False, "creates_ready": False,
             "creates_paper_signal": False}
        ),
    }
    exec(_s8_scope_main_guard_for("_run_sonar_generation_request_sidecar"), ns)
    assert calls == ["REQUEST"]
    assert ns["generation_request"]["status"] == "PASS"
    assert ns["generation_request"]["creates_ready"] is False



def test_session2_phase4_consumer_exact_trusted_dispatch_and_no_legacy_fallback(tmp_path):
    """Use the real Phase-4 wrapper body with a fake non-executing subprocess."""
    from types import SimpleNamespace
    source, ns = _unified_script_code_root_function()
    tree = ast.parse(source)
    fn = next(node for node in tree.body if isinstance(node, ast.FunctionDef)
              and node.name == "_run_unified_generation_requalification_sidecar")
    calls = []

    def fake_run(argv, **kwargs):
        calls.append((list(argv), kwargs))
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    ns.update({
        "sys": SimpleNamespace(executable="/verified/qa-python"),
        "subprocess": SimpleNamespace(run=fake_run),
        "Any": object,
    })
    exec(compile(ast.fix_missing_locations(ast.Module(body=[fn], type_ignores=[])),
                 "<phase4-s8-dispatch>", "exec"), ns)
    runtime = tmp_path / "mutable"
    release = tmp_path / "release" / SHA / "app"
    script = release / "scripts" / "spot_v4_unified_generation_requalification_v1.py"
    script.parent.mkdir(parents=True)
    script.write_text("# QA only, never executed")
    (runtime / "app" / "scripts").mkdir(parents=True)
    legacy = runtime / "app" / "scripts" / script.name
    legacy.write_text("# QA only, should not execute")
    ns["_S8_UNIFIED_CODE_ROOT"] = release
    ns["_s8_unified_selection"] = {
        "runtime_root": "/var/lib/bottrade-spot-s8/bs"
    }
    _install_current_s8_phase_input_contract(source, ns)
    # #1170: S8 candidate must deny legacy state; no subprocess is launched.
    assert ns["_run_unified_generation_requalification_sidecar"](
        runtime, upstream_status="PASS"
    )["status"] == "FAIL_OPEN"
    assert calls == []
    bs_root = Path("/var/lib/bottrade-spot-s8/bs")
    assert ns["_run_unified_generation_requalification_sidecar"](
        bs_root, upstream_status="PASS"
    )["status"] == "PASS"
    assert len(calls) == 1
    assert calls[0][0][:2] == ["/verified/qa-python", str(script)]
    assert calls[0][0][calls[0][0].index("--state-root") + 1] == str(
        bs_root / "research" / "spot_v4_unified_generation_requalification_v1"
    )
    for flag, relative in ns["_S8_PHASE_INPUTS"]["generation"]:
        assert calls[0][0][calls[0][0].index(flag) + 1] == str(bs_root / relative)
    # Missing candidate must fail closed, despite a present legacy script.
    script.unlink()
    assert ns["_run_unified_generation_requalification_sidecar"](
        bs_root, upstream_status="PASS"
    )["status"] == "SKIP_SOURCE_MISSING"
    assert len(calls) == 1
    # Legacy must remain byte-compatible while candidate opt-in is disabled.
    ns["_S8_UNIFIED_CODE_ROOT"] = None
    assert ns["_run_unified_generation_requalification_sidecar"](
        runtime, upstream_status="PASS"
    )["status"] == "PASS"
    assert len(calls) == 2
    assert calls[-1][0][1] == str(legacy)
    # Existing upstream ordering cannot bypass a failed Phase-3.
    assert ns["_run_unified_generation_requalification_sidecar"](
        runtime, upstream_status="FAIL_OPEN"
    )["status"] == "SKIP_UPSTREAM_NOT_PASS"
    assert len(calls) == 2
