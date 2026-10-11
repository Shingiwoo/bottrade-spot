"""S8 P0.6 root-only writer cron/cgroup read-only survey tests; no production I/O."""
from __future__ import annotations
import hashlib
import importlib.util
import json
from pathlib import Path
import os
import stat
from types import SimpleNamespace
import pytest


SRC = (Path(__file__).resolve().parents[1]
       / "scripts/ops/spot_v4_s8_p06_root_writer_cron_cgroup_readonly_v1.py")


@pytest.fixture
def m():
    spec=importlib.util.spec_from_file_location("s8_p06",SRC)
    assert spec and spec.loader
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_no_production_mutation_path_available(m):
    text=SRC.read_text()
    for forbidden in ['systemctl stop','systemctl start','subprocess.Popen(',
                      'os.rename(','.unlink(', 'shutil.rmtree(', 'os.chmod(']:
        assert forbidden not in text


def test_cron_hash_and_reference_count_without_commands(m,tmp_path):
    f=tmp_path/"alice"
    f.write_text("* * * * * /safe/spot_v4_unified_attention_sonar\n")
    out=m.read_cron_metadata([f])
    row=out[str(f)]
    assert row["sha256"]==hashlib.sha256(f.read_bytes()).hexdigest()
    assert row["reference_counts"]["spot_v4_unified_attention_sonar"]==1
    assert "contents" not in row
    assert "commands" not in row


def test_cron_symlink_not_followed(m,tmp_path):
    target=tmp_path/"sensitive"
    target.write_text("SECRET")
    alias=tmp_path/"root"
    alias.symlink_to(target)
    row=m.read_cron_metadata([alias])[str(alias)]
    assert row["incomplete"] is True
    assert "sha256" not in row


def test_cron_file_limit_fails_closed(m,tmp_path):
    with pytest.raises(m.Blocked,match="CRON_FILE_COUNT_EXCEEDED"):
        m.read_cron_metadata([tmp_path / str(i) for i in range(m.MAX_CRON_FILES+1)])


def test_missing_spool_marks_incomplete(m,tmp_path):
    etc=tmp_path/"cron.d"
    etc.mkdir()
    spool=tmp_path/"crontabs"
    other=tmp_path/"cron"
    paths,gaps=m.collect_cron_paths(etc=etc,spool=spool,alternate=other)
    assert any("CRON_DIRECTORY_MISSING" in x for x in gaps)
    assert Path("/etc/crontab") in paths


def test_unit_fragment_hash_and_exact_fragment_check(m,monkeypatch,tmp_path):
    class MockFile:
        def __init__(self,unit):
            self.unit=unit
        def lstat(self):
            return SimpleNamespace(st_mode=stat.S_IFREG | 0o644,
                                   st_uid=0,st_nlink=1,st_size=13)
        def open(self,mode):
            import io
            return io.BytesIO(self.unit.encode())
    def safe(path,*,allowed_uid):
        assert allowed_uid==0
        return str(path.name).encode()
    monkeypatch.setattr(m,"_safe_regular",safe)
    def reader(unit,*opts):
        return {
            "FragmentPath":str(tmp_path/unit),"DropInPaths":"",
            "ActiveState":"active","SubState":"running",
            "MainPID":"345","ControlGroup":"/system.slice/"+unit,
            "UnitFileState":"enabled",
        }
    result=m.unit_metadata(root=tmp_path,reader=reader)
    assert len(result)==6
    assert all(x["control_group"].startswith("/system.slice/") for x in result.values())
    assert all(x["main_pid_present"] for x in result.values())
    assert not all(x["unit_sha256_matches"] for x in result.values())


def test_unit_dropin_blocks(m,tmp_path,monkeypatch):
    monkeypatch.setattr(m,"_safe_regular",lambda p,allowed_uid: b"x")
    def reader(unit,*options):
        return {"FragmentPath":str(tmp_path/unit),
                "DropInPaths":"/tmp/unreviewed.conf"}
    with pytest.raises(m.Blocked,match="UNPINNED_SYSTEMD_FRAGMENT"):
        m.unit_metadata(root=tmp_path,reader=reader)


def test_root_fragment_rejects_group_writable(m):
    class F:
        def lstat(self):
            return SimpleNamespace(st_mode=stat.S_IFREG | 0o664,
                                   st_uid=0,st_nlink=1,st_size=4)
        def open(self,mode):
            raise AssertionError("unsafe file should never be opened")
    with pytest.raises(m.Blocked,match="GROUP_OR_WORLD_WRITABLE"):
        m._safe_regular(F(),allowed_uid=0)


def test_cgroup_descendant_and_unrelated_process_distinguished(m,tmp_path):
    proc=tmp_path/"proc"
    proc.mkdir()
    (proc/"101").mkdir()
    (proc/"101"/"cgroup").write_text("0::/system.slice/spot-v4-unified-bs-v1.service\n")
    (proc/"102").mkdir()
    (proc/"102"/"cgroup").write_text("0::/system.slice/spot-v4-unified-bs-v1.service/child.scope\n")
    (proc/"103").mkdir()
    (proc/"103"/"cgroup").write_text("0::/system.slice/spot-v4-unified-bs-v1.service-fake\n")
    out=m.process_cgroup_counts(proc=proc,groups=("/system.slice/spot-v4-unified-bs-v1.service",))
    assert out["group_process_counts"]=={"/system.slice/spot-v4-unified-bs-v1.service":2}
    assert out["complete"] is True


def test_cgroup_disappearing_process_is_incomplete(m,tmp_path):
    proc=tmp_path/"proc"
    (proc/"15").mkdir(parents=True)
    out=m.process_cgroup_counts(proc=proc,groups=("/system.slice/writer.service",))
    assert out["complete"] is False
    assert out["proc_coverage_errors"]=={"PROCESS_VANISHED":1}


def test_snapshot_always_denies_writer_freeze(m,monkeypatch,tmp_path):
    monkeypatch.setattr(m,"unit_metadata",lambda **kw:{
        "spot-v4-unified-bs-v1.service":{
            "unit_sha256_matches":True,"control_group":"/system.slice/spot-v4-unified-bs-v1.service"
        }
    })
    monkeypatch.setattr(m,"process_cgroup_counts",lambda **kw:{
        "complete":True,"group_process_counts":{},"proc_coverage_errors":{}
    })
    cron=tmp_path/"root"
    cron.write_text("spot_v4_unified_attention_sonar")
    out=m.snapshot(cron_paths=[cron],cron_directory_gaps=[])
    assert out["cron_entries_with_known_refs"]==1
    assert out["service_source_writer_mapping_complete"] is False
    assert out["cron_inventory_complete"] is False
    assert out["writer_drained"] is False
    assert out["freeze_authorized"] is False
    assert out["quarantine_performed"] is False
    assert out["s8_cutover_authorized"] is False


def test_failclosed_nonroot(m,monkeypatch,capsys):
    monkeypatch.setattr(m.os,"geteuid",lambda:994)
    assert m.main()==40
    out=json.loads(capsys.readouterr().out)
    assert out["freeze_authorized"] is False
    assert out["s8_cutover_authorized"] is False


def test_failclosed_root_with_options(m,monkeypatch,capsys):
    monkeypatch.setattr(m.os,"geteuid",lambda:0)
    monkeypatch.setattr(m.sys,"argv",["program","--quarantine"])
    assert m.main()==42
    assert json.loads(capsys.readouterr().out)["verdict"]=="BLOCKED_ARGUMENTS_FORBIDDEN"


def test_failclosed_partial_root_scan(m,monkeypatch,capsys):
    monkeypatch.setattr(m.os,"geteuid",lambda:0)
    monkeypatch.setattr(m.sys,"argv",["program"])
    monkeypatch.setattr(m,"collect_cron_paths",lambda:(_ for _ in ()).throw(PermissionError()))
    assert m.main()==4
    out=json.loads(capsys.readouterr().out)
    assert out["verdict"]=="BLOCKED_INCOMPLETE_READONLY_OWNER_AUDIT"
    assert out["quarantine_performed"] is False
    assert out["s8_cutover_authorized"] is False


def test_periodic_cron_scripts_included_as_indirect_writer_candidates(m,tmp_path):
    etc=tmp_path/"cron.d"
    etc.mkdir()
    spool=tmp_path/"crontabs"
    spool.mkdir()
    alt=tmp_path/"cron"
    alt.mkdir()
    periodic=tmp_path/"cron.hourly"
    periodic.mkdir()
    wrapper=periodic/"sonar-wrapper"
    wrapper.write_text("#!/bin/sh\\necho 'spot_v4_strategy_matrix_shadow'\\n")
    paths,gaps=m.collect_cron_paths(etc=etc,spool=spool,alternate=alt,
                                     periodic=(periodic,))
    assert wrapper in paths
    out=m.read_cron_metadata([wrapper])
    assert out[str(wrapper)]["reference_counts"]["spot_v4_strategy_matrix_shadow"]==1
    assert not gaps
