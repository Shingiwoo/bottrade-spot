"""S8R4N Micro Sonar: Git SHA matching is not filesystem trust."""
import importlib.util
from pathlib import Path
import sys
from unittest.mock import patch

SOURCE=Path(__file__).resolve().parents[1]/"scripts/spot_v4_s8_micro_sonar_provenance_readonly_v1.py"
spec=importlib.util.spec_from_file_location("sonar_provenance",SOURCE)
mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=mod;spec.loader.exec_module(mod)

def _git_ok(root,*args):
    if args == ("rev-parse","HEAD"):return True,mod.EXPECTED_SHA
    if args == ("status","--porcelain"):return True,""
    if args[0]=="rev-parse":return True,"matchingblob"
    if args[0]=="hash-object":return True,"matchingblob"
    return False,""

def _metadata(path):
    return {"status":"READ","owner_uid":994,"mode":"0o775",
            "is_symlink":False,"auditor_writable":True,
            "replaceable_by_auditor":True,"group_or_other_writable":True}

def test_clean_git_still_blocks_writable_script(tmp_path):
    p=tmp_path/"sonar";p.mkdir()
    with patch.object(mod,"_git",side_effect=_git_ok), patch.object(mod,"_meta",side_effect=_metadata),patch.object(mod.os,"geteuid",return_value=994):
        r=mod.inspect(p)
    assert r["head_matches"] and r["worktree_clean"] and r["runner_blob_matches"]
    assert "RUNNER_MODIFIABLE_BY_NONROOT" in r["blockers"]
    assert r["deployment_authorized"] is False
    assert r["runs_micro_sonar"] is False

def test_immutable_fixture_still_not_deploy_authority(tmp_path):
    p=tmp_path/"sonar";p.mkdir()
    def safe_meta(path):
        return {"status":"READ","owner_uid":0,"mode":"0o755",
                "is_symlink":False,"auditor_writable":False,
                "replaceable_by_auditor":False,"group_or_other_writable":False}
    with patch.object(mod,"_git",side_effect=_git_ok),patch.object(mod,"_meta",side_effect=safe_meta),patch.object(mod.os,"geteuid",return_value=994):
        r=mod.inspect(p)
    assert not r["blockers"]
    assert not r["deployment_authorized"]
    assert not r["root_acl_attested"]

def test_dirty_worktree_blocks(tmp_path):
    def dirty(root,*args):
        if args == ("status","--porcelain"):return True," M scripts/observer.py"
        return _git_ok(root,*args)
    with patch.object(mod,"_git",side_effect=dirty),patch.object(mod,"_meta",side_effect=_metadata):
        r=mod.inspect(tmp_path)
    assert "WORKTREE_DIRTY_OR_UNVERIFIED" in r["blockers"]

def test_mismatched_observer_blob_blocks(tmp_path):
    def blob_mismatch(root,*args):
        if args and args[0]=="hash-object":return True,"otherblob"
        return _git_ok(root,*args)
    with patch.object(mod,"_git",side_effect=blob_mismatch),patch.object(mod,"_meta",side_effect=_metadata):
        r=mod.inspect(tmp_path)
    assert "OBSERVER_SCRIPT_BLOB_MISMATCH" in r["blockers"]

def test_root_auditor_cannot_clear_nonroot_access(tmp_path):
    with patch.object(mod,"_git",side_effect=_git_ok),patch.object(mod,"_meta",side_effect=_metadata),patch.object(mod.os,"geteuid",return_value=0):
        r=mod.inspect(tmp_path)
    assert "INDEPENDENT_NONROOT_ACCESS_AUDIT_REQUIRED" in r["blockers"]

def test_no_runner_executed_by_audit():
    source=SOURCE.read_text()
    assert '["git", "-C", str(root), *args]' in source
    assert "subprocess.Popen(" not in source
    assert "requests.post(" not in source
