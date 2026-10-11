"""P0.11 isolated backup-domain census: metadata only and never GO."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import os
import pytest

SRC=(Path(__file__).resolve().parents[1]/
     "scripts/ops/spot_v4_s8_p011_signal_dev_recovery_census_readonly_v1.py")


@pytest.fixture
def m(monkeypatch):
    spec=importlib.util.spec_from_file_location("p011",SRC)
    assert spec and spec.loader
    obj=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    monkeypatch.setattr(obj.os,"geteuid",lambda:994)
    return obj


@pytest.fixture
def roots(tmp_path,m):
    code=tmp_path/"source"
    p=code/m.SOURCE_PATH
    p.parent.mkdir(parents=True)
    p.write_text("\n".join(m.SOURCE_ANCHORS))
    state=tmp_path/"state"
    for name in ("signals","triggers","trigger_evaluation","events","telegram"):
        (state/name).mkdir(parents=True)
    (state/"signals"/"test.json").write_text('{"PRIVATE":true}')
    for journal in m.JOURNALS:
        (state/"events"/journal).write_text('{"PRIVATE":true}\n')
    for name in m.TELEGRAM:
        (state/"telegram"/name).write_text("SECRET_FIXTURE")
    for key,_,name,wanted in m.SPECS:
        if wanted=="file":
            (state/name).write_text("PRIVATE")
    legacy=tmp_path/"legacy"
    (legacy/"telegram").mkdir(parents=True)
    for name in ("route.json","public_signal_ids_dev_v1.json"):
        (legacy/"telegram"/name).write_text("PRIVATE")
    paper=tmp_path/"paper"
    paper.mkdir()
    (paper/"telegram_messages.json").write_text("PRIVATE")
    return code,state,legacy,paper


def test_source_anchor_hash(m,roots):
    result=m.source_check(roots[0])
    assert result["all_declared_anchors_present"] is True
    assert len(result["sha256"])==64


def test_source_missing_marker_blocks(m,roots):
    path=roots[0]/m.SOURCE_PATH
    path.write_text("drift")
    assert m.source_check(roots[0])["all_declared_anchors_present"] is False


def test_observer_separates_telegram_dedup_and_journals(m,roots):
    d=m.observe(roots[0],state_root=roots[1],legacy=roots[2],paper=roots[3])
    assert d["critical_signal_dev_paths_accessible"] is True
    assert d["domains"]["signal_objects"]["census"]["file_count"]==1
    assert d["domains"]["journals"]["census"]["file_count"]==len(m.JOURNALS)
    assert all(x["complete"] for x in d["telegram"].values())
    assert d["migration"]["separate_paper_messages"]["complete"] is True
    assert d["full_state_ledger_backup_allowlist_attested"] is False
    assert d["s8_cutover_authorized"] is False


def test_missing_public_id_file_blocks_core_paths(m,roots):
    (roots[1]/"telegram"/"public_signal_ids_v1.json").unlink()
    d=m.observe(roots[0],state_root=roots[1],legacy=roots[2],paper=roots[3])
    assert d["critical_signal_dev_paths_accessible"] is False
    assert d["telegram"]["public_signal_ids_v1.json"]["status"]=="MISSING"
    assert d["quarantine_authorized"] is False


def test_scan_rejects_symlink_child(m,roots):
    link=roots[1]/"signals"/"alias"
    link.symlink_to("/etc/passwd")
    c=m.census_folder(roots[1]/"signals")
    assert c["unsafe_entries"]==1
    assert c["complete"] is False


def test_scan_rejects_hardlinks(m,roots):
    src=roots[1]/"signals"/"test.json"
    (roots[1]/"signals"/"hard").hardlink_to(src)
    assert m.census_folder(src.parent)["unsafe_entries"]==2


def test_no_payload_read_in_runtime(m,roots,monkeypatch):
    real=Path.read_bytes
    def only_source(self):
        if self==roots[0]/m.SOURCE_PATH:
            return real(self)
        raise AssertionError("runtime payload must never be read")
    monkeypatch.setattr(Path,"read_bytes",only_source)
    assert m.observe(roots[0],state_root=roots[1],legacy=roots[2],
                     paper=roots[3])["data_file_contents_read"] is False


def test_roots_stat_symlink_not_followed(m,roots):
    path=roots[1]/"telegram"/"symlink.json"
    path.symlink_to("/etc/passwd")
    assert m._stat(path,"file")["status"]=="UNTRUSTED_TYPE_OR_LINK"


def test_readonly_root_denied(m,roots,monkeypatch):
    monkeypatch.setattr(m.os,"geteuid",lambda:0)
    with pytest.raises(m.Blocked,match="ROOT_FORBIDDEN"):
        m.observe(roots[0],state_root=roots[1],legacy=roots[2],paper=roots[3])


def test_main_rejects_args(m,monkeypatch,capsys):
    monkeypatch.setattr(m.sys,"argv",["scanner","--backup"])
    assert m.main()==42
    assert json.loads(capsys.readouterr().out)["s8_cutover_authorized"] is False


def test_all_possible_observations_no_go(m,roots):
    d=m.observe(roots[0],state_root=roots[1],legacy=roots[2],paper=roots[3])
    for k in ("source_runtime_execution_parity_attested",
              "full_state_ledger_backup_allowlist_attested",
              "coherent_snapshot_taken","writer_freeze_verified",
              "real_restore_verified","quarantine_authorized",
              "s8_cutover_authorized"):
        assert d[k] is False


def test_source_contains_no_production_mutation_calls():
    s=SRC.read_text()
    for forbidden in ("systemctl stop","systemctl start","subprocess.run(",
                      "os.replace(","shutil.rmtree(", ".unlink(", "os.chmod("):
        assert forbidden not in s
