"""S8 P0.3 root metadata survey tests on synthetic fixtures only."""
from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import time

import pytest


SOURCE = (Path(__file__).resolve().parents[1] /
          "scripts/ops/spot_v4_s8_p03_writer_fd_scheduler_root_readonly_gate_v1.py")
NAME=".forward_state.json.99999999.tmp"


@pytest.fixture
def m():
    spec=importlib.util.spec_from_file_location("s8_p03_survey",SOURCE)
    assert spec and spec.loader
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def layout(tmp_path):
    root=tmp_path/"sonar"
    root.mkdir()
    proc=tmp_path/"fake_proc"
    proc.mkdir()
    legacy=root/NAME
    legacy.write_bytes(b"ORPHAN_FIXTURE_DATA")
    past=time.time()-90000
    os.utime(legacy,(past,past))
    (root/"forward_state.json").write_text('{"untouched":true}\n')
    return root,proc,legacy


def test_metadata_old_legacy_candidate_but_never_approved(m,layout):
    root,proc,legacy=layout
    # Even with a 24-hour-old PID-like file this is only an inventory.
    out=m.state_inventory(root,proc=proc,now=time.time())
    assert out["temp_count"]==1
    assert out["old_candidate_count"]==0  # UID of synthetic fixture is nonroot
    assert out["temp_bytes"]==len(b"ORPHAN_FIXTURE_DATA")
    assert out["excluded_reasons"]["UNEXPECTED_OWNER"]==1
    assert (root/"forward_state.json").read_text()=='{"untouched":true}\n'


def test_unsafe_symlink_and_hardlink_excluded(m,layout):
    root,proc,legacy=layout
    hard=root/"hardcopy"
    hard.hardlink_to(legacy)
    linked=root/".forward_latest.json.88888888.tmp"
    linked.symlink_to("/etc/passwd")
    out=m.state_inventory(root,proc=proc,now=time.time())
    assert out["temp_count"]==2
    assert out["excluded_reasons"]["UNSAFE_LINK_OR_TYPE"]==2
    assert legacy.is_file()


def test_metadata_changed_detected_by_fingerprint(m,layout):
    root,proc,legacy=layout
    a=m.state_inventory(root,proc=proc,now=time.time())
    legacy.write_bytes(b"UPDATED_FOR_QA_ONLY")
    b=m.state_inventory(root,proc=proc,now=time.time())
    assert a["metadata_sha256"]!=b["metadata_sha256"]


def test_recent_and_pid_present_excluded(m,layout):
    root,proc,legacy=layout
    now=time.time()
    os.utime(legacy,(now,now))
    (proc/"99999999").mkdir()
    result=m.state_inventory(root,proc=proc,now=now)
    assert result["excluded_reasons"]["RECENT"]==1
    assert result["excluded_reasons"]["PID_PRESENT"]==1


def test_unknown_tmp_basename_cannot_be_approved(m,layout):
    root,proc,legacy=layout
    (root/".not_whitelisted.123.tmp").write_text("DATA")
    out=m.state_inventory(root,proc=proc,now=time.time())
    assert out["excluded_reasons"]["UNKNOWN_NAME"]==1


def test_symbolic_root_rejected(m,layout,tmp_path):
    root,proc,legacy=layout
    link=tmp_path/"redirect"
    link.symlink_to(root,target_is_directory=True)
    with pytest.raises(m.FailClosed,match="TRUSTED_DIRECTORY"):
        m.state_inventory(link,proc=proc,now=time.time())


def test_fd_survey_detects_open_inode_and_cwd_via_fake_proc(m,layout):
    root,proc,legacy=layout
    pid=proc/"1234"
    fd_dir=pid/"fd"
    fd_dir.mkdir(parents=True)
    (pid/"cwd").symlink_to(root,target_is_directory=True)
    (fd_dir/"7").symlink_to(legacy)
    identities={(legacy.stat().st_dev,legacy.stat().st_ino)}
    out=m.fd_survey(proc,root,identities)
    assert out["fds_checked"]==1
    assert out["fds_pointing_to_temp_inodes"]==1
    assert out["processes_holding_temp_fds"]==1
    assert out["process_cwd_inside_state"]==1
    assert out["complete"] is True
    assert out["open_fd_zero_claim"] is False


def test_fd_survey_no_open_fd_does_not_claim_writer_freeze(m,layout):
    root,proc,legacy=layout
    out=m.fd_survey(proc,root,{(legacy.stat().st_dev,legacy.stat().st_ino)})
    assert out["fds_pointing_to_temp_inodes"]==0
    assert out["open_fd_zero_claim"] is False


def test_fd_survey_unreadable_or_racing_proc_is_incomplete(m,layout):
    root,proc,legacy=layout
    (proc/"125"/"cwd").mkdir(parents=True)
    out=m.fd_survey(proc,root,{(legacy.stat().st_dev,legacy.stat().st_ino)})
    assert out["complete"] is False
    assert out["unreadable_or_raced_entries"]>0


def test_root_required_even_for_noop(m,monkeypatch,capsys):
    monkeypatch.setattr(m.os,"geteuid",lambda:994)
    monkeypatch.setattr(m,"report",lambda:(_ for _ in ()).throw(AssertionError("MUST_NOT_SCAN")))
    assert m.main()==40
    result=json.loads(capsys.readouterr().out)
    assert result["s8_cutover_authorized"] is False


def test_root_refuses_extra_cli_arguments(m,monkeypatch,capsys):
    monkeypatch.setattr(m.os,"geteuid",lambda:0)
    monkeypatch.setattr(m.sys,"argv",["gate.py","--quarantine"])
    monkeypatch.setattr(m,"report",lambda:(_ for _ in ()).throw(AssertionError("MUST_NOT_SCAN")))
    assert m.main()==42
    assert json.loads(capsys.readouterr().out)["verdict"]=="BLOCKED_NO_MUTATING_CLI"


def test_root_failure_is_fail_closed(m,monkeypatch,capsys):
    monkeypatch.setattr(m.os,"geteuid",lambda:0)
    monkeypatch.setattr(m.sys,"argv",["gate.py"])
    monkeypatch.setattr(m,"report",lambda:(_ for _ in ()).throw(OSError("synthetic")))
    assert m.main()==4
    output=json.loads(capsys.readouterr().out)
    assert output["verdict"]=="BLOCKED_INCOMPLETE_READONLY_SURVEY"
    assert output["real_quarantine_performed"] is False


def test_report_with_zero_handles_still_denies_cutover(m,layout,monkeypatch):
    root,proc,_=layout
    monkeypatch.setattr(m,"scheduler_survey",lambda:{
        "active_spot_v4_timers":[],
        "all_writer_scheduler_owners_attested":False,
    })
    report=m.report(root,proc,gap_seconds=0)
    assert report["fd_first"]["fds_pointing_to_temp_inodes"]==0
    assert report["all_writers_frozen"] is False
    assert report["open_fd_zero_attested"] is False
    assert report["real_quarantine_performed"] is False
    assert report["restore_rehearsed"] is False
    assert report["s8_cutover_authorized"] is False
    assert report["verdict"]=="BLOCKED_WRITER_FREEZE_AND_RECOVERY_NOT_ATTESTED"


def test_missing_state_is_not_silently_approved(m,tmp_path):
    with pytest.raises(OSError):
        m.state_inventory(tmp_path/"missing",proc=tmp_path,now=time.time())


def test_fd_gap_classification_permission_and_disappeared(m,tmp_path):
    pid=tmp_path/"91919"
    pid.mkdir()
    assert m.fd_error_bucket(PermissionError("denied"),pid)=="ACCESS_DENIED"
    assert m.fd_error_bucket(FileNotFoundError("missing fd"),pid)=="FD_ENTRY_VANISHED"
    assert m.fd_error_bucket(OSError("unknown"),pid)=="OTHER_OS_ERROR"
    pid.rmdir()
    assert m.fd_error_bucket(FileNotFoundError("gone"),pid)=="PROCESS_VANISHED"


def test_fd_directory_gap_is_accounted_without_whitelist(m,layout):
    root,proc,legacy=layout
    pid=proc/"20001"
    pid.mkdir()
    # PID still exists but lacks fd dir: cannot claim full visibility.
    out=m.fd_survey(proc,root,{(legacy.stat().st_dev,legacy.stat().st_ino)})
    assert out["unreadable_or_raced_entries"]==1
    assert out["fd_error_categories"]=={"FD_DIRECTORY_FD_ENTRY_VANISHED":1}
    assert out["complete"] is False
    assert out["open_fd_zero_claim"] is False


def test_cwd_permission_diagnostic_does_not_claim_writer_freeze(m,layout,monkeypatch):
    root,proc,legacy=layout
    pid=proc/"33333"
    (pid/"fd").mkdir(parents=True)
    real_readlink=m.os.readlink
    def cwd_permission(path):
        if str(path).endswith("/cwd"):
            raise PermissionError("synthetic restricted cwd")
        return real_readlink(path)
    monkeypatch.setattr(m.os,"readlink",cwd_permission)
    out=m.fd_survey(proc,root,{(legacy.stat().st_dev,legacy.stat().st_ino)})
    assert out["cwd_error_categories"]=={"ACCESS_DENIED":1}
    assert out["fds_pointing_to_temp_inodes"]==0
    assert out["open_fd_zero_claim"] is False


def test_extra_fd_gap_blocks_even_if_matching_temporaries_zero(m,layout):
    root,proc,legacy=layout
    pid=proc/"44444"
    pid.mkdir()
    out=m.fd_survey(proc,root,set())
    assert out["fds_pointing_to_temp_inodes"]==0
    assert out["unreadable_or_raced_entries"]==1
    assert out["fd_survey_zero_gap"] is False
    assert out["complete"] is False


def test_fd_entry_disappears_during_stat_still_incomplete(m,layout):
    root,proc,legacy=layout
    pid=proc/"55555"
    fd_dir=pid/"fd"
    fd_dir.mkdir(parents=True)
    # Deliberately dangling symlink: readlink succeeds, stat() races/fails.
    (fd_dir/"8").symlink_to(root/"gone.json")
    out=m.fd_survey(proc,root,{(legacy.stat().st_dev,legacy.stat().st_ino)})
    assert out["unreadable_or_raced_entries"]==1
    assert out["fd_error_categories"]=={"FD_ENTRY_FD_ENTRY_VANISHED":1}
    assert out["complete"] is False
    assert out["open_fd_zero_claim"] is False
