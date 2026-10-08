"""S8R-4M: test static Python startup risks and S8-only child env cleanup."""
from __future__ import annotations
from pathlib import Path
import importlib.util
import sys
import pytest

DIR = Path(__file__).resolve().parents[1] / "scripts"

def _load(name, path):
    spec=importlib.util.spec_from_file_location(name, path)
    mod=importlib.util.module_from_spec(spec)
    sys.modules[name]=mod
    spec.loader.exec_module(mod)
    return mod

AUDIT=_load("s8_python_audit", DIR/"spot_v4_s8_python_startup_audit_readonly_v1.py")
_load("spot_v4_s8_code_root_paths_v1", DIR/"spot_v4_s8_code_root_paths_v1.py")
HOTPATH=_load("spot_v4_s8_hotpath_opt_in_v1", DIR/"spot_v4_s8_hotpath_opt_in_v1.py")

def fixture(tmp_path):
    base=tmp_path/"releases"
    sha="0e964f822a0e43780b243b5b06d51778a0139f5d"
    app=base/sha/"app"
    (app/"scripts").mkdir(parents=True)
    runtime=tmp_path/"runtime"
    venv=base/sha/"venv"
    python=venv/"bin/python"
    python.parent.mkdir(parents=True)
    python.write_text("mock fixture, never executed")
    (venv/"pyvenv.cfg").write_text("include-system-site-packages = false\n")
    package=venv/"lib/python3.14/site-packages"
    package.mkdir(parents=True)
    selection={"enabled":True,"code_root":app,"runtime_root":runtime,"sha":sha,"candidate_only":True,"deployment_authorized":False}
    return selection,python,package

def test_no_hooks_remains_not_attested(tmp_path):
    selected,executable,site=fixture(tmp_path)
    report=AUDIT.inspect(executable,mutable_runtime_root=selected["runtime_root"])
    assert report["interpreter_binary_and_dependency_attested"] is False
    assert report["deployment_authorized"] is False
    assert report["executes_interpreter"] is False
    assert report["site_packages_count"]==1

def test_executable_pth_line_detected_without_execution(tmp_path):
    selected,executable,site=fixture(tmp_path)
    (site/"danger.pth").write_text("import unknown_bad_module\n")
    report=AUDIT.inspect(executable,mutable_runtime_root=selected["runtime_root"])
    assert "PTH_EXECUTABLE_IMPORT_HOOK" in report["blockers"]
    assert report["pth"][0]["import_lines"] == 1

def test_pth_import_path_injection_detected(tmp_path):
    selected,exe,site=fixture(tmp_path)
    (site/"extra.pth").write_text("/tmp/unknown_code\n")
    assert "PTH_IMPORT_PATH_INJECTION_NOT_ATTESTED" in AUDIT.inspect(exe,mutable_runtime_root=selected["runtime_root"])["blockers"]

def test_sitecustomize_hook_detected(tmp_path):
    selected,exe,site=fixture(tmp_path)
    (site/"sitecustomize.py").write_text("raise AssertionError('not executed')")
    report=AUDIT.inspect(exe,mutable_runtime_root=selected["runtime_root"])
    assert "SITE_CUSTOMIZATION_HOOK_REQUIRES_REVIEW" in report["blockers"]

def test_inherited_python_env_values_not_reported(tmp_path):
    selected,exe,site=fixture(tmp_path)
    secret="DO_NOT_PRINT_THIS_VALUE"
    report=AUDIT.inspect(exe,mutable_runtime_root=selected["runtime_root"],
                         environment={"PYTHONHOME":secret,"LD_PRELOAD":secret})
    assert "INHERITED_STARTUP_ENV:PYTHONHOME" in report["blockers"]
    assert "INHERITED_STARTUP_ENV:LD_PRELOAD" in report["blockers"]
    assert secret not in str(report)

def test_no_python_interpreter_under_mutable_root(tmp_path):
    selected,exe,site=fixture(tmp_path)
    old=selected["runtime_root"]/".venv/bin/python"
    old.parent.mkdir(parents=True)
    old.write_text("never execute")
    assert "INTERPRETER_UNDER_MUTABLE_RUNTIME" in AUDIT.inspect(old,mutable_runtime_root=selected["runtime_root"])["blockers"]

def test_candidate_child_env_scrubs_all_inherited_python_and_linker_vars(tmp_path):
    selected,exe,site=fixture(tmp_path)
    supplied={"PATH":"/usr/bin","CUSTOM_CONTEXT":"keep","PYTHONHOME":"evil",
              "PYTHONWARNINGS":"ignore","PYTHONPATH":"/tmp/evil",
              "PYTHONUSERBASE":"/tmp/evil","LD_PRELOAD":"bad.so","LD_LIBRARY_PATH":"/tmp",
              "BASH_ENV":"/tmp/hooks","ENV":"/tmp/hook"}
    result=HOTPATH.candidate_child_environment(selected,supplied)
    assert result["PYTHONPATH"]==str(selected["code_root"])
    assert result["PYTHONNOUSERSITE"]=="1"
    assert result["PYTHONDONTWRITEBYTECODE"]=="1"
    assert result["CUSTOM_CONTEXT"]=="keep"
    assert result["PATH"]=="/usr/bin"
    for key in ("PYTHONHOME","PYTHONWARNINGS","PYTHONUSERBASE","LD_PRELOAD",
                "LD_LIBRARY_PATH","BASH_ENV","ENV"):
        assert key not in result
    assert all(v!="evil" for v in result.values())
    assert not selected["deployment_authorized"]

def test_child_env_without_optin_rejected(tmp_path):
    selected,exe,site=fixture(tmp_path)
    with pytest.raises(HOTPATH.PathContractError):
        HOTPATH.candidate_child_environment({"enabled":False}, {"PYTHONPATH":"x"})

def test_external_micro_sonar_root_requires_existing_safe_dir(tmp_path):
    selected,exe,site=fixture(tmp_path)
    outside=tmp_path/"pinned_sonar"
    outside.mkdir()
    result=HOTPATH.candidate_child_environment(selected,{"PYTHONHOME":"X"},external_code_root=outside)
    assert result["PYTHONPATH"]==str(outside)
    with pytest.raises(HOTPATH.PathContractError):
        HOTPATH.candidate_child_environment(selected,{},external_code_root=selected["runtime_root"]/"research")

def test_fresh_rotation_candidate_uses_central_scrubber():
    source=(DIR/"spot_v4_bs_fresh_rotation_refresh_v1.py").read_text()
    assert "_s8_child_env = _s8_candidate_child_environment(" in source
    assert "if _S8_CODE_ROOT_OPT_IN:" in source

def test_signal_dev_all_sidecars_use_scrubber_candidate_only():
    source=(DIR/"spot_v4_canonical_signal_dev_paper_v1.py").read_text()
    assert "def _spot_s8_child_env(" in source
    assert source.count("env=_spot_s8_child_env()") >= 8
    assert "env = _spot_s8_child_env(" in source
    assert "env = dict(os.environ)" not in source
    assert "if not _S8_TRUSTED_ROOT:\n        return dict(os.environ)" in source
