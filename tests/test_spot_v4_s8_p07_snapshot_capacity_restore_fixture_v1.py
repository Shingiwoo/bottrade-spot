"""P0.7: synthetic-only snapshot capacity/restore and read-only scanning."""
from __future__ import annotations
import importlib.util
import json
import os
from pathlib import Path
import stat
import tempfile
import pytest

SOURCE=(Path(__file__).resolve().parents[1]/
        "scripts/ops/spot_v4_s8_p07_snapshot_capacity_restore_fixture_v1.py")


@pytest.fixture
def mod(monkeypatch):
    spec=importlib.util.spec_from_file_location("p07_fixture",SOURCE)
    assert spec and spec.loader
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    monkeypatch.setattr(m.os,"geteuid",lambda:994)
    return m


@pytest.fixture
def roots(tmp_path,mod):
    a=tmp_path/"domain"
    a.mkdir()
    (a/"state.json").write_bytes(b'{"fixture":"state"}')
    (a/"events.jsonl").write_bytes(b"line1\n")
    (a/".forward_state.json.111.tmp").write_bytes(b"INCOMPLETE")
    return a


@pytest.fixture
def fixture(mod):
    root=Path(tempfile.mkdtemp(prefix="spot_s8_p07_fixture_"))
    (root/mod.FIXTURE_MARKER).write_text("QA ONLY")
    for item in mod.FIXTURE_DATA:
        p=root/item
        p.mkdir()
        (p/(item+".dat")).write_bytes(("DATA_"+item).encode())
    yield root
    # Tests remove their own temporary synthetic dirs, never real state.
    import shutil
    shutil.rmtree(root)


def test_scan_domain_sizes_and_excludes_tmp_from_active_budget(mod,roots):
    got=mod.scan_domain(roots)
    assert got["complete"] is True
    assert got["file_count"]==3
    assert got["temporary_file_count"]==1
    assert got["temporary_file_bytes"]==len(b"INCOMPLETE")
    assert got["ledger_name_count"]==1
    assert got["active_file_bytes"]==len(b'{"fixture":"state"}')+len(b"line1\n")


def test_scan_rejects_symlink_and_hardlink(mod,roots,tmp_path):
    (roots/"redirect").symlink_to(tmp_path)
    src=roots/"state.json"
    (roots/"hardlink").hardlink_to(src)
    got=mod.scan_domain(roots)
    assert got["unsafe_entry_count"]==3  # both names of the hardlink, plus symlink
    assert got["complete"] is False


def test_scan_missing_domain_fails_closed(mod,tmp_path):
    got=mod.scan_domain(tmp_path/"notthere")
    assert got["errors"]==["ROOT_MISSING"]
    assert got["complete"] is False


def test_scan_rejects_symlink_root(mod,roots,tmp_path):
    link=tmp_path/"rootlink"
    link.symlink_to(roots)
    assert mod.scan_domain(link)["complete"] is False


def test_scan_no_content_read_performs_metadata_only(mod,roots,monkeypatch):
    # os.scandir/stat-based inventory must not read any file content.
    def forbidden(*a,**k):
        raise AssertionError("no file contents may be read")
    monkeypatch.setattr(Path,"read_bytes",forbidden)
    monkeypatch.setattr(Path,"read_text",forbidden)
    got=mod.scan_domain(roots)
    assert got["complete"] is True


def test_capacity_reports_missing_root_even_if_disk_large(mod):
    good={"complete":True,"active_file_bytes":100,
          "temporary_file_bytes":300}
    bad={"complete":False,"active_file_bytes":0,
         "temporary_file_bytes":0}
    result=mod.capacity_plan({"ok":good,"missing":bad},free_bytes=100*mod.GIB)
    assert result["full_bytes_if_temps_included"]==400
    assert result["all_declared_roots_traversable_and_safe"] is False
    assert result["production_backup_authorized"] is False
    assert result["real_snapshot_taken"] is False


def test_capacity_reserves_for_whole_roots_not_just_active(mod):
    got=mod.capacity_plan({"a":{"complete":True,"active_file_bytes":1*mod.GIB,
                        "temporary_file_bytes":10*mod.GIB}},free_bytes=10*mod.GIB)
    assert got["active_estimate_fits"] is True
    assert got["full_estimate_fits"] is False
    assert got["full_budget_estimate_bytes"]==22*mod.GIB


def test_capacity_negative_free_is_rejected(mod):
    with pytest.raises(mod.NoGo):
        mod.capacity_plan({},free_bytes=-1)


def test_observer_always_no_go_even_if_roots_are_small(mod,monkeypatch,tmp_path):
    monkeypatch.setattr(mod,"RESEARCH_DOMAINS",("a",))
    research=tmp_path/"research"
    research.mkdir()
    (research/"a").mkdir()
    protected=tmp_path/"protected"
    protected.mkdir()
    observed=mod.observe(research=research,protected=protected,backup_parent=tmp_path)
    assert observed["domains"]["a"]["complete"] is True
    assert observed["capacity"]["all_declared_roots_traversable_and_safe"] is True
    assert observed["quarantine_authorized"] is False
    assert observed["active_writers_drained"] is False
    assert observed["coherent_snapshot_attested"] is False
    assert observed["s8_cutover_authorized"] is False


def test_fixture_restore_bytewise_hash_parity(mod,fixture):
    before=mod._fixture_manifest(fixture)
    out=mod.restore_rehearsal_fixture(fixture)
    assert out["fixture_only"] is True
    assert out["backup_matches"] is True
    assert out["restored_matches"] is True
    assert out["production_restore_tested"] is False
    assert mod._fixture_manifest(fixture)==before
    assert not (fixture/"backup").exists()
    assert not (fixture/"restored").exists()


def test_corrupt_fixture_backup_refuses_restore_and_preserves_original(mod,fixture):
    before=mod._fixture_manifest(fixture)
    with pytest.raises(mod.NoGo,match="BACKUP_HASH_MISMATCH"):
        mod.restore_rehearsal_fixture(fixture,corrupt_copy=True)
    assert mod._fixture_manifest(fixture)==before
    assert not (fixture/"backup").exists()
    assert not (fixture/"restored").exists()


def test_fixture_missing_ledger_or_dedup_is_blocked(mod,fixture):
    (fixture/"ledger"/"ledger.dat").unlink()
    with pytest.raises(mod.NoGo,match="MISSING_CRITICAL_SECTOR"):
        mod.restore_rehearsal_fixture(fixture)


def test_fixture_symlink_is_blocked(mod,fixture):
    (fixture/"ledger"/"alias").symlink_to("/etc/passwd")
    with pytest.raises(mod.NoGo,match="UNSAFE_FIXTURE_CONTENT"):
        mod.restore_rehearsal_fixture(fixture)


def test_fixture_root_name_and_marker_hard_gate(mod,tmp_path):
    (tmp_path/mod.FIXTURE_MARKER).write_text("no")
    with pytest.raises(mod.NoGo,match="FIXTURE_MARKER_OR_ROOT_INVALID"):
        mod.restore_rehearsal_fixture(tmp_path)


def test_fixture_root_refuses_root_execution(mod,monkeypatch,fixture):
    monkeypatch.setattr(mod.os,"geteuid",lambda:0)
    with pytest.raises(mod.NoGo,match="FIXTURE_NONROOT_ONLY"):
        mod.restore_rehearsal_fixture(fixture)


def test_main_no_root_and_no_cli_mutations(mod,monkeypatch,capsys):
    monkeypatch.setattr(mod.sys,"argv",["diagnostic","--backup"])
    assert mod.main()==42
    assert "BLOCKED_ARGUMENTS" in capsys.readouterr().out
    monkeypatch.setattr(mod.sys,"argv",["diagnostic"])
    monkeypatch.setattr(mod.os,"geteuid",lambda:0)
    assert mod.main()==4
    out=json.loads(capsys.readouterr().out)
    assert out["s8_cutover_authorized"] is False


def test_source_has_no_systemctl_or_prod_write_path():
    text=SOURCE.read_text()
    assert "systemctl" not in text
    assert "os.replace(" not in text
    assert "os.unlink(" not in text
    assert "LIVE_ORDER" not in text
