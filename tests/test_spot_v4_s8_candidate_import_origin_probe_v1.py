"""S8R-4K origin regression: synthetic modules only, no real BS entrypoint."""
import importlib.util
from pathlib import Path
import sys
import pytest

SOURCE = Path(__file__).resolve().parents[1]/"scripts"/"spot_v4_s8_candidate_import_origin_probe_v1.py"
spec = importlib.util.spec_from_file_location("s8r4k_probe", SOURCE)
probe = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = probe
spec.loader.exec_module(probe)

def fixture(tmp_path):
    release = tmp_path/"releases"/("0e964f82"*5)/"app"
    old = tmp_path/"legacy"/"app"
    for root in (release, old):
        pkg = root/"screener_v33"
        pkg.mkdir(parents=True)
        (pkg/"__init__.py").write_text("raise RuntimeError('MUST NEVER IMPORT')\n")
        (pkg/"client.py").write_text("raise RuntimeError('MUST NEVER IMPORT')\n")
    return release, old, old.parent

def test_old_path_first_resolves_old_and_blocks(tmp_path):
    release, old, mutable = fixture(tmp_path)
    result = probe.inspect(release, mutable, [str(old), str(release)])
    assert "MUTABLE_RUNTIME_IN_PYTHON_SEARCH_PATH" in result["blockers"]
    assert "MODULE_ORIGIN_OUTSIDE_RELEASE:screener_v33.client" in result["blockers"]
    assert result["module_origins"]["screener_v33.client"].startswith(str(old))
    assert result["deployment_authorized"] is False

def test_release_first_still_rejects_legacy_path_in_search(tmp_path):
    release, old, mutable = fixture(tmp_path)
    result = probe.inspect(release, mutable, [str(release), str(old)])
    assert result["module_origins"]["screener_v33.client"].startswith(str(release))
    assert "MUTABLE_RUNTIME_IN_PYTHON_SEARCH_PATH" in result["blockers"]
    assert result["deployment_authorized"] is False

def test_release_only_is_partial_evidence_never_release_approval(tmp_path):
    release, old, mutable = fixture(tmp_path)
    result = probe.inspect(release, mutable, [str(release)])
    assert not result["blockers"]
    assert result["package_spec_resolved"] is True
    assert result["interpreter_and_site_packages_attested"] is False
    assert result["imports_target_package"] is False
    assert result["deployment_authorized"] is False

def test_environment_injected_unknown_code_search_path_blocks(tmp_path):
    release, old, mutable = fixture(tmp_path)
    other = tmp_path/"other-packages"
    other.mkdir()
    result = probe.inspect(release, mutable, [str(release), str(other)])
    assert "ADDITIONAL_IMPORT_ROOT_NOT_ATTESTED" in result["blockers"]

def test_empty_or_relative_import_search_blocks(tmp_path):
    release, old, mutable = fixture(tmp_path)
    for path in ("", ".", "relative"):
        result = probe.inspect(release, mutable, [str(release), path])
        assert "EMPTY_OR_RELATIVE_SEARCH_ENTRY" in result["blockers"]

def test_preloaded_module_origin_still_points_to_legacy(tmp_path):
    release, old, mutable = fixture(tmp_path)
    result = probe.inspect(release, mutable, [str(release)], {
        "screener_v33.client": str(old/"screener_v33"/"client.py")
    })
    assert "PRELOADED_MODULE_OUTSIDE_RELEASE:screener_v33.client" in result["blockers"]

def test_code_root_symlink_into_mutable_is_rejected(tmp_path):
    release, old, mutable = fixture(tmp_path)
    alias = tmp_path/"alias"
    alias.symlink_to(old, target_is_directory=True)
    result = probe.inspect(alias, mutable, [str(alias)])
    assert "RELEASE_ALIASES_MUTABLE_ROOT" in result["blockers"]

def test_missing_package_returns_no_authority(tmp_path):
    release, old, mutable = fixture(tmp_path)
    (release/"screener_v33"/"client.py").unlink()
    result = probe.inspect(release, mutable, [str(release)])
    assert "MODULE_ORIGIN_UNAVAILABLE:screener_v33.client" in result["blockers"]
    assert not result["package_spec_resolved"]

def test_audit_does_not_modify_source_files(tmp_path):
    release, old, mutable = fixture(tmp_path)
    watched = [release/"screener_v33"/"__init__.py", release/"screener_v33"/"client.py"]
    before = [(x.stat().st_mtime_ns, x.read_bytes()) for x in watched]
    result = probe.inspect(release, mutable, [str(release)])
    after = [(x.stat().st_mtime_ns, x.read_bytes()) for x in watched]
    assert before == after
    assert result["mutates_runtime"] is False
    assert result["imports_target_package"] is False
