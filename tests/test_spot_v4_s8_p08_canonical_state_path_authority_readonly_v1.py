"""S8 P0.8 source-backed state path metadata and fail-closed contract tests."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import os
import stat

import pytest


SRC=(Path(__file__).resolve().parents[1] /
     "scripts/ops/spot_v4_s8_p08_canonical_state_path_authority_readonly_v1.py")


@pytest.fixture
def m(monkeypatch):
    spec=importlib.util.spec_from_file_location("p08", SRC)
    assert spec and spec.loader
    obj=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    monkeypatch.setattr(obj.os,"geteuid",lambda:994)
    return obj


@pytest.fixture
def layout(tmp_path, m):
    code=tmp_path/"source"
    for name,markers in m.SOURCE_MARKERS.items():
        f=code/name
        f.parent.mkdir(parents=True,exist_ok=True)
        f.write_text("\n".join(markers))
    research=tmp_path/"research"
    signal=research/"spot_v4_signal_dev_paper_v1"/"telegram"
    signal.mkdir(parents=True)
    for f in ("messages.json","public_signal_ids_v1.json","route.json"):
        (signal/f).write_text("PRIVATE_FIXTURE_DATA")
    multi=research/"spot_v4_multi_strategy_paper_v1"
    multi.mkdir()
    (multi/"telegram_messages.json").write_text("PRIVATE_FIXTURE_DATA")
    bridge=research/"spot_v4_sonar_canonical_generation_bridge_v1"
    bridge.mkdir()
    old=research/"spot_v4_telegram_signal_lifecycle_v2"
    old.mkdir()
    legacy=tmp_path/"legacy"
    (legacy/"telegram").mkdir(parents=True)
    for f in ("route.json","public_signal_ids_dev_v1.json"):
        (legacy/"telegram"/f).write_text("PRIVATE_FIXTURE_DATA")
    protected=tmp_path/"protected"
    protected.mkdir()
    (protected/"latest.json").write_text("PRIVATE_FIXTURE_DATA")
    return code,research,legacy,protected


def test_source_anchors_from_declared_source_only(m,layout):
    code,*_=layout
    result=m.code_anchor_evidence(code)
    assert len(result)==4
    assert all(v["all_markers_present"] for v in result.values())
    assert all(len(v["source_sha256"])==64 for v in result.values())


def test_source_marker_drift_blocks_authority(m,layout):
    code,*_=layout
    p=code/"scripts/spot_v4_canonical_signal_dev_paper_v1.py"
    p.write_text("MISMATCH")
    result=m.snapshot(code,*layout[1:])
    assert result["source_anchors_complete"] is False
    assert result["backup_root_coverage_attested"] is False


def test_snapshot_tracks_separate_real_telegram_path_roles(m,layout):
    code,research,legacy,protected=layout
    result=m.snapshot(code,research,legacy,protected)
    assert result["source_anchors_complete"] is True
    assert result["telegram_signal_dev_paths_present"] is True
    assert result["generation_bridge_default_root_present"] is True
    assert result["protected_latest_metadata_accessible"] is True
    assert result["state_paths"]["multi_strategy_telegram_messages"]["purpose"]=="SEPARATE_PAPER_LIFECYCLE"
    assert result["active_writer_canonical_owner_attested"] is False
    assert result["production_snapshot_taken"] is False
    assert result["s8_cutover_authorized"] is False


def test_historic_inventory_name_missing_does_not_invalidate_actual_telegram(m,layout):
    code,research,legacy,protected=layout
    (research/"spot_v4_telegram_signal_lifecycle_v2").rmdir()
    result=m.snapshot(code,research,legacy,protected)
    assert result["telegram_signal_dev_paths_present"] is True
    assert result["state_paths"]["old_telegram_inventory_root"]["status"]=="MISSING"
    assert result["backup_root_coverage_attested"] is False


def test_missing_generation_default_root_never_approved(m,layout):
    code,research,legacy,protected=layout
    (research/"spot_v4_sonar_canonical_generation_bridge_v1").rmdir()
    result=m.snapshot(code,research,legacy,protected)
    assert result["generation_bridge_default_root_present"] is False
    assert result["production_quarantine_authorized"] is False


def test_stat_only_symlink_and_hardlink_blocked(m,tmp_path):
    file=tmp_path/"base"
    file.write_text("private")
    link=tmp_path/"link"
    link.symlink_to(file)
    hard=tmp_path/"hard"
    hard.hardlink_to(file)
    assert m.stat_only(link)["status"]=="UNSAFE_SYMLINK"
    assert m.stat_only(hard)["status"]=="UNSAFE_HARDLINK"
    assert m.stat_only(file)["status"]=="UNSAFE_HARDLINK"


def test_stat_only_unreadable_does_not_forge_present(m,monkeypatch,tmp_path):
    real=Path.lstat
    def deny(self):
        if str(self).endswith("latest.json"):
            raise PermissionError("fixture restricted")
        return real(self)
    monkeypatch.setattr(Path,"lstat",deny)
    assert m.stat_only(tmp_path/"latest.json")["status"]=="ACCESS_DENIED"


def test_metadata_scan_never_reads_state_payload(m,layout,monkeypatch):
    code,research,legacy,protected=layout
    real=Path.read_bytes
    def restrict(path):
        if str(path).startswith(str(code)):
            return real(path)
        raise AssertionError("Runtime state file payload must not be read")
    monkeypatch.setattr(Path,"read_bytes",restrict)
    result=m.snapshot(code,research,legacy,protected)
    assert result["production_file_contents_read"] is False


def test_two_pass_even_stable_keeps_no_go(m,layout):
    code,research,legacy,protected=layout
    result=m.observe(code,gap=0,sleeper=lambda _:None,research=research,
                     legacy=legacy,protected=protected)
    assert result["scan_stable"] is True
    assert result["writer_freeze"] is False
    assert result["production_backup_authorized"] is False
    assert result["s8_cutover_authorized"] is False


def test_root_only_blocks_main(m,monkeypatch,capsys):
    monkeypatch.setattr(m.os,"geteuid",lambda:0)
    monkeypatch.setattr(m.sys,"argv",["p08"])
    assert m.main()==4
    assert json.loads(capsys.readouterr().out)["verdict"]=="BLOCKED_INCOMPLETE_STATE_AUTHORITY_SCAN"


def test_cli_flags_cannot_enable_backup(m,monkeypatch,capsys):
    monkeypatch.setattr(m.sys,"argv",["p08","--backup"])
    assert m.main()==42
    assert "BLOCKED_NO_ARGUMENTS" in capsys.readouterr().out


def test_source_no_prod_mutation_api():
    src=SRC.read_text()
    for code in ("systemctl stop","systemctl start","os.replace(","os.unlink(",
                 ".unlink(","shutil.rmtree(", "subprocess.run("):
        assert code not in src
