import importlib.util
from datetime import datetime, timezone
from pathlib import Path
import os
import time

FILE=Path(__file__).resolve().parents[1]/"scripts/ops/spot_v4_safe_scratch_retention_v1.py"
spec=importlib.util.spec_from_file_location("scratcher",FILE)
app=importlib.util.module_from_spec(spec)
spec.loader.exec_module(app)

NOW=datetime(2026,11,1,tzinfo=timezone.utc)
OLD=datetime(2026,10,1,tzinfo=timezone.utc).timestamp()

def root(tmp_path):
    p=tmp_path/"scratch_fixture"/"tmp";p.mkdir(parents=True);return p

def aging(p):
    os.utime(p,(OLD,OLD))

def test_dry_run_keeps_original(tmp_path):
    p=root(tmp_path);f=p/"old.log";f.write_text("bye");aging(f)
    out=app.sweep(p,execute=False,now=NOW,fixture=True)
    assert out["processed"]==1 and out["estimated_allocated_bytes"]>0
    assert f.exists()

def test_execute_removes_only_expired(tmp_path):
    p=root(tmp_path);old=p/"old.log";old.write_text("old");aging(old)
    new=p/"fresh.log";new.write_text("fresh")
    out=app.sweep(p,execute=True,now=NOW,fixture=True)
    assert out["processed"]==1 and out["failures"]==0
    assert not old.exists() and new.exists()

def test_git_worktree_marker_preserved(tmp_path):
    p=root(tmp_path);item=p/"branch";item.mkdir()
    (item/".git").write_text("gitdir: /some/worktree")
    aging(item/".git");aging(item)
    out=app.sweep(p,execute=True,now=NOW,fixture=True)
    assert (item/".git").exists() and out["processed"]==0

def test_symlinks_preserved(tmp_path):
    p=root(tmp_path);other=tmp_path/"protected";other.write_text("not scratch")
    link=p/"link";link.symlink_to(other)
    old=p/"bad";old.mkdir();(old/"escape").symlink_to(other)
    aging(old)
    app.sweep(p,execute=True,now=NOW,fixture=True)
    assert link.exists() and other.read_text()=="not scratch" and old.exists()

def test_busy_path_preserved(tmp_path):
    p=root(tmp_path);item=p/"busy";item.mkdir();f=item/"open";f.write_text("hi");aging(f);aging(item)
    out=app.sweep(p,execute=True,now=NOW,fixture=True,busy={f})
    assert item.exists() and out["processed"]==0

def test_hardlink_preserved(tmp_path):
    p=root(tmp_path);outside=tmp_path/"protected";outside.write_text("abc")
    link=p/"hardlink";os.link(outside,link);aging(link)
    out=app.sweep(p,execute=True,now=NOW,fixture=True)
    assert link.exists() and outside.exists() and out["processed"]==0

def test_recent_nested_file_blocks_delete(tmp_path):
    p=root(tmp_path);a=p/"old_dir";a.mkdir();aging(a)
    sub=a/"new";sub.write_text("fresh")
    out=app.sweep(p,execute=True,now=NOW,fixture=True)
    assert a.exists() and out["processed"]==0

def test_other_roots_rejected(tmp_path):
    p=tmp_path/"random";p.mkdir()
    try:app.sweep(p,execute=True,now=NOW,fixture=True)
    except ValueError:pass
    else:raise AssertionError("unexpected arbitrary root accepted")
