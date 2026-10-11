"""S8 P0.2 orphan observation + synthetic-only reversible quarantine tests."""
from __future__ import annotations
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import time
from types import SimpleNamespace

import pytest

SRC=Path(__file__).resolve().parents[1]/"scripts/ops/spot_v4_s8_p02_sonar_orphan_observer_recovery_fixture_v1.py"
LEGACY=".forward_state.json.99999999.tmp"
CURRENT=".forward_state.json.unique-secret.tmp"


def module():
    spec=importlib.util.spec_from_file_location("s8_p02",SRC)
    assert spec and spec.loader
    obj=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


@pytest.fixture
def workspace():
    m=module()
    with tempfile.TemporaryDirectory(prefix="spot_s8_p02_fixture_") as name:
        root=Path(name)
        (root/m.FIXTURE_MARKER).write_text("SYNTHETIC_ONLY")
        (root/"state").mkdir()
        legacy=root/"state"/LEGACY
        legacy.write_bytes(b"OLD_ORPHAN_FIXTURE")
        then=time.time()-25*3600
        os.utime(legacy,(then,then))
        (root/"state"/"forward_state.json").write_bytes(b"LIVE_STATE_PRESERVED")
        current=root/"state"/CURRENT
        current.write_bytes(b"NEW_FORMAT_NOT_LEGACY_PID")
        yield root


def test_scan_old_legacy_pid_temp_only(workspace):
    m=module()
    out=m._metadata(workspace/"state",now=time.time(),owner_uid=os.geteuid())
    assert out["entries"][LEGACY]["status"]=="STALE_CANDIDATE_NOT_AUTHORIZED_FOR_MOVE"
    assert out["entries"][CURRENT]["status"]=="UNEXPECTED_TEMP_NAME"
    assert out["other_entries"]==1
    assert out["temp_bytes"]==len(b"OLD_ORPHAN_FIXTURE") + len(b"NEW_FORMAT_NOT_LEGACY_PID")


def test_recent_pid_temp_not_eligible(workspace):
    m=module()
    path=workspace/"state"/LEGACY
    os.utime(path,None)
    out=m._metadata(workspace/"state",now=time.time(),owner_uid=os.geteuid())
    assert "TOO_RECENT" in out["entries"][LEGACY]["status"]


def test_other_owner_never_eligible(workspace):
    m=module()
    out=m._metadata(workspace/"state",now=time.time(),owner_uid=12345678)
    assert "UNEXPECTED_OWNER" in out["entries"][LEGACY]["status"]


def test_symlink_temp_is_nonregular(workspace):
    m=module()
    path=workspace/"state"/LEGACY
    path.unlink()
    path.symlink_to("/etc/passwd")
    out=m._metadata(workspace/"state",now=time.time(),owner_uid=os.geteuid())
    assert "NONREGULAR_OR_HARDLINK" in out["entries"][LEGACY]["status"]


def test_hardlink_legacy_candidate_is_excluded(workspace):
    m=module()
    path=workspace/"state"/LEGACY
    (workspace/"state"/"copy").hardlink_to(path)
    out=m._metadata(workspace/"state",now=time.time(),owner_uid=os.geteuid())
    assert "NONREGULAR_OR_HARDLINK" in out["entries"][LEGACY]["status"]


def test_two_scan_metadata_fingerprint_detects_mutation(workspace):
    m=module()
    a=m._metadata(workspace/"state",now=time.time(),owner_uid=os.geteuid())
    (workspace/"state"/LEGACY).write_bytes(b"CHANGED")
    b=m._metadata(workspace/"state",now=time.time(),owner_uid=os.geteuid())
    assert m.metadata_fingerprint(a)!=m.metadata_fingerprint(b)


def test_successful_fixture_quarantine_restores_exact_bytes_and_untouched_files(workspace):
    m=module()
    original=(workspace/"state"/LEGACY).read_bytes()
    out=m.fixture_quarantine(workspace,now=time.time())
    assert out["production_quarantine"] is False
    assert len(out["items"])==1
    assert not (workspace/"state"/LEGACY).exists()
    assert (workspace/"quarantine"/LEGACY).read_bytes()==original
    assert (workspace/"state"/"forward_state.json").read_bytes()==b"LIVE_STATE_PRESERVED"
    assert (workspace/"state"/CURRENT).read_bytes()==b"NEW_FORMAT_NOT_LEGACY_PID"
    assert json.loads((workspace/"quarantine"/"receipt.json").read_text())==out
    restored=m.fixture_restore(workspace)
    assert restored["status"]=="SYNTHETIC_RESTORE_PASS"
    assert restored["production_rollback_tested"] is False
    assert (workspace/"state"/LEGACY).read_bytes()==original


def test_restore_collision_fails_without_overwriting(workspace):
    m=module()
    m.fixture_quarantine(workspace,now=time.time())
    (workspace/"state"/LEGACY).write_bytes(b"DO_NOT_OVERWRITE")
    with pytest.raises(m.QuarantineBlocked,match="COLLISION"):
        m.fixture_restore(workspace)
    assert (workspace/"state"/LEGACY).read_bytes()==b"DO_NOT_OVERWRITE"


def test_tampered_quarantine_refused(workspace):
    m=module()
    m.fixture_quarantine(workspace,now=time.time())
    (workspace/"quarantine"/LEGACY).write_bytes(b"TAMPER")
    with pytest.raises(m.QuarantineBlocked,match="PARITY"):
        m.fixture_restore(workspace)
    assert not (workspace/"state"/LEGACY).exists()


def test_exception_after_rename_restores_original_fixture(monkeypatch,workspace):
    m=module()
    real_hash=m.hashlib.sha256
    def broken_hash(*_):
        raise RuntimeError("SYNTHETIC_FAIL_AFTER_RENAME")
    monkeypatch.setattr(m.hashlib,"sha256",broken_hash)
    with pytest.raises(RuntimeError,match="AFTER_RENAME"):
        m.fixture_quarantine(workspace,now=time.time())
    assert (workspace/"state"/LEGACY).read_bytes()==b"OLD_ORPHAN_FIXTURE"


def test_marker_missing_blocks_mutation(workspace):
    m=module()
    (workspace/m.FIXTURE_MARKER).unlink()
    with pytest.raises(m.QuarantineBlocked,match="MARKED"):
        m.fixture_quarantine(workspace,now=time.time())
    assert (workspace/"state"/LEGACY).exists()


def test_production_state_cannot_be_fixture_mutated():
    m=module()
    with pytest.raises(m.QuarantineBlocked):
        m._fixture_root(m.PRODUCTION_STATE)


def test_production_observation_always_fails_closed(monkeypatch,workspace):
    m=module()
    monkeypatch.setattr(m,"PRODUCTION_STATE",workspace/"state")
    def fake_run(*args,**kwargs):
        return SimpleNamespace(returncode=0,stdout="ActiveState=active\n")
    monkeypatch.setattr(m.subprocess,"run",fake_run)
    monkeypatch.setattr(m,"_metadata",lambda root,now,owner_uid=0: {
        "entries":{LEGACY:{"status":"STALE_CANDIDATE_NOT_AUTHORIZED_FOR_MOVE",
                          "size":19,"inode":1,"device":1,"uid":0,"mtime_ns":1}},
        "temp_bytes":19,"other_entries":1})
    out=m.production_observation(wait_seconds=0,sleep_fn=lambda _:None)
    assert out["metadata_stable_across_two_scans"] is True
    assert out["stale_candidates_over_24h"]==1
    assert out["all_writers_frozen"] is False
    assert out["production_quarantine_performed"] is False
    assert out["cutover_authorized"] is False


def test_main_rejects_root_and_mutating_arguments(monkeypatch,capsys):
    m=module()
    monkeypatch.setattr(m.os,"geteuid",lambda:0)
    monkeypatch.setattr(m.sys,"argv",["cmd"])
    assert m.main()==40
    monkeypatch.setattr(m.sys,"argv",["cmd","--quarantine"])
    assert m.main()==42
