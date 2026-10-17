"""Read-only inventory tests: no runtime writes, no source drift acceptance by mistake."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

MODULE=Path(__file__).resolve().parents[2]/'scripts/ops/spot_v4_p0_runtime_source_inventory_v1.py'
spec=importlib.util.spec_from_file_location('p0_src_inventory',MODULE)
mod=importlib.util.module_from_spec(spec)
sys.modules[spec.name]=mod
spec.loader.exec_module(mod)

def _cmd(*args):
    return subprocess.check_output(args,text=True,stderr=subprocess.DEVNULL).strip()

def _fixture(tmp_path):
    source=tmp_path/'repo';runtime=tmp_path/'runtime';source.mkdir();runtime.mkdir()
    _cmd('git','-C',str(source),'init','-q')
    _cmd('git','-C',str(source),'config','user.email','p0@example.invalid')
    _cmd('git','-C',str(source),'config','user.name','P0 Fixture')
    for rel,sector in mod.FILES:
        for parent in (source,runtime):
            target=parent/rel;target.parent.mkdir(parents=True,exist_ok=True)
            target.write_text('# '+sector+'\n')
    _cmd('git','-C',str(source),'add','.')
    _cmd('git','-C',str(source),'commit','-qm','fixture')
    ref=_cmd('git','-C',str(source),'rev-parse','HEAD')
    marker=tmp_path/'SOURCE_GIT_SHA';marker.write_text(ref+'\n')
    return source,runtime,ref,marker

def test_eight_exact_blobs_parity_and_no_runtime_changes(tmp_path):
    repo,runtime,ref,marker=_fixture(tmp_path)
    old={f:str((runtime/f).read_bytes()) for f,_ in mod.FILES}
    result=mod.inspect(repo=repo,git_ref=ref,runtime_app=runtime,baseline_marker=marker)
    assert result['counts']['EXACT_PARITY']==len(mod.FILES)==8
    assert result['counts']['SOURCE_DRIFT_REVIEW_REQUIRED']==0
    assert result['baseline_matches_git_ref'] is True
    assert all(item['status']=='EXACT_PARITY' for item in result['files'])
    assert {f:str((runtime/f).read_bytes()) for f,_ in mod.FILES}==old
    assert result['source_mutation'] is False
    assert result['ready_mutation'] is False and result['live_order_change'] is False

def test_one_drift_is_never_accepted_as_parity(tmp_path):
    repo,runtime,ref,marker=_fixture(tmp_path)
    target=runtime/mod.FILES[1][0];target.write_text('deliberately different')
    result=mod.inspect(repo=repo,git_ref=ref,runtime_app=runtime,baseline_marker=marker)
    assert result['counts']['EXACT_PARITY']==7
    assert result['counts']['SOURCE_DRIFT_REVIEW_REQUIRED']==1
    assert result['files'][1]['status']=='SOURCE_DRIFT_REVIEW_REQUIRED'
    r=subprocess.run([sys.executable,str(MODULE),'--source-repo',str(repo),'--git-ref',ref,
                      '--runtime-app',str(runtime),'--baseline-marker',str(marker),
                      '--require-parity'],text=True,capture_output=True)
    assert r.returncode==2
    assert json.loads(r.stdout)['counts']['EXACT_PARITY']==7

def test_symlink_and_missing_file_fail_closed_without_following_link(tmp_path):
    repo,runtime,ref,marker=_fixture(tmp_path)
    first=runtime/mod.FILES[0][0];first.unlink();first.symlink_to(marker)
    last=runtime/mod.FILES[-1][0];last.unlink()
    result=mod.inspect(repo=repo,git_ref=ref,runtime_app=runtime,baseline_marker=marker)
    assert result['counts']['UNTRUSTED_SYMLINK']==1
    assert result['counts']['MISSING_RUNTIME']==1
    assert result['files'][0]['runtime_blob'] is None
    assert result['files'][-1]['runtime_blob'] is None

def test_baseline_marker_older_than_actual_git_ref_is_reported_not_rewritten(tmp_path):
    repo,runtime,ref,marker=_fixture(tmp_path)
    marker.write_text('a'*40+'\n')
    result=mod.inspect(repo=repo,git_ref=ref,runtime_app=runtime,baseline_marker=marker)
    assert result['baseline_matches_git_ref'] is False
    assert marker.read_text()=='a'*40+'\n'
    assert result['counts']['EXACT_PARITY']==8

def test_malformed_or_symlinked_marker_fails_closed(tmp_path):
    repo,runtime,ref,marker=_fixture(tmp_path)
    marker.write_text('STAGE READY FALSE')
    import pytest
    with pytest.raises(ValueError,match='BASELINE_MARKER_INVALID'):
        mod.inspect(repo=repo,git_ref=ref,runtime_app=runtime,baseline_marker=marker)
    marker.unlink();marker.symlink_to(runtime/mod.FILES[0][0])
    with pytest.raises(ValueError,match='BASELINE_MARKER_UNTRUSTED'):
        mod.inspect(repo=repo,git_ref=ref,runtime_app=runtime,baseline_marker=marker)
