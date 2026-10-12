"""Synthetic read-only S8 late-stage forensic receipt tests."""
from __future__ import annotations
import datetime as dt
import importlib.util
import json
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "scripts/ops/spot_v4_s8_c4ede_late_stage_postmortem_v1.py"


def load():
    spec = importlib.util.spec_from_file_location("s8_late_root", SOURCE)
    assert spec and spec.loader
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def fixture(m, tmp_path, monkeypatch):
    root = tmp_path / "bs"
    (root / "research" / "spot_v4_s8_bs_stage_receipts_v1").mkdir(parents=True)
    report_dir = tmp_path / "export"
    report_dir.mkdir()
    monkeypatch.setattr(m, "BS", root)
    monkeypatch.setattr(m, "DIR", root / "research" / "spot_v4_s8_bs_stage_receipts_v1")
    monkeypatch.setattr(m, "OUT", report_dir / "report.json")
    monkeypatch.setattr(m.os, "geteuid", lambda: 0)
    monkeypatch.setattr(m, "_safe_dir", lambda *a, **k: None)
    # Unit-test synthetic data ownership, never require actual root or mutate host
    original_lstat = Path.lstat
    def fake_lstat(path):
        from types import SimpleNamespace
        s = original_lstat(path)
        return SimpleNamespace(st_mode=s.st_mode, st_uid=979, st_nlink=s.st_nlink,
                               st_size=s.st_size, st_mtime=s.st_mtime)
    monkeypatch.setattr(m.Path, "lstat", fake_lstat)
    return root


def receipt(m, name, *, status="PASS", source=None, secret=None):
    body = {
        "model": "SPOT_V4_S8_BS_STAGE_RECEIPT_V1",
        "stage": name,
        "source_release": source or "/opt/bottrade-spot/releases/" + m.SOURCE,
        "status": status,
        "time_utc": "2026-10-12T16:35:11Z",
        "paper_mutation": False, "telegram_mutation": False,
        "be_mutation": False, "live_order_change": False,
        "returncode": 0,
        "stderr_tail": secret,
        "secret_field": secret,
    }
    p = m.DIR / (name.lower() + ".json")
    p.write_text(json.dumps(body))
    return p


def test_nonroot_denied(monkeypatch):
    m=load()
    monkeypatch.setattr(m.os, "geteuid",lambda:994)
    with pytest.raises(RuntimeError,match="root_required"):
        m.report()


def test_all_stages_have_fixed_exact_allowlist():
    m=load()
    assert len(m.STAGES)==20
    assert len(set(m.STAGES))==20
    assert m.STAGES[-1]=="P4_FAST_PULLBACK_HOLDOUT_SIDECAR"
    assert "CANONICAL_BS_PLAN_READY_SIDECAR" in m.STAGES
    assert "STRATEGY_FORWARD_VALIDATION_SIDECAR" in m.STAGES


def test_sanitized_stage_reports_no_sensitive_payload(tmp_path,monkeypatch):
    m=load()
    fixture(m,tmp_path,monkeypatch)
    receipt(m,"STRATEGY_FORWARD_VALIDATION_SIDECAR",status="FAIL_OPEN",secret="PRIVATE_NEVER_EXPORT")
    receipt(m,"CANONICAL_BS_PLAN_READY_SIDECAR",status="SKIP_UPSTREAM_NOT_PASS")
    receipt(m,"P4_FAST_PULLBACK_HOLDOUT_SIDECAR",status="SKIP_UPSTREAM_NOT_PASS")
    report=m.report()
    assert report["terminal_upstream_strategy_forward_status"]=="FAIL_OPEN"
    assert report["canonical_plan_sidecar_status"]=="SKIP_UPSTREAM_NOT_PASS"
    assert "PRIVATE_NEVER_EXPORT" not in json.dumps(report)
    assert report["canonical_ready_independently_verified"] is False


def test_wrong_source_fail_closed(tmp_path,monkeypatch):
    m=load()
    fixture(m,tmp_path,monkeypatch)
    receipt(m,"CANONICAL_BS_PLAN_READY_SIDECAR",source="/opt/release/OTHER")
    assert m._read_receipt("CANONICAL_BS_PLAN_READY_SIDECAR")["status"]=="INVALID_PROVENANCE"


def test_missing_and_out_of_window_receipts(tmp_path,monkeypatch):
    m=load()
    fixture(m,tmp_path,monkeypatch)
    assert m._read_receipt("LANE_ENTRY_TIMING_SIDECAR")["status"]=="MISSING"
    p=receipt(m,"LANE_ENTRY_TIMING_SIDECAR")
    obj=json.loads(p.read_text())
    obj["time_utc"]="2026-10-12T10:00:00Z"
    p.write_text(json.dumps(obj))
    assert m._read_receipt("LANE_ENTRY_TIMING_SIDECAR")["status"]=="OUTSIDE_TARGET_CYCLE"


def test_one_time_report_and_no_scanner_execution(tmp_path,monkeypatch):
    m=load()
    fixture(m,tmp_path,monkeypatch)
    receipt(m,"STRATEGY_FORWARD_VALIDATION_SIDECAR",status="FAIL_OPEN")
    m.main()
    data=json.loads(m.OUT.read_text())
    assert data["canonical_ready_independently_verified"] is False
    assert data["paper_cutover"] is False
    assert data["raw_payload_exported"] is False
    with pytest.raises(RuntimeError, match="report_already_exists"):
        m.report()
    code=SOURCE.read_text()
    for forbidden in ("subprocess", "systemctl", "systemd-run", "start_new_session", "LIVE_TRADING=true"):
        assert forbidden not in code


def test_source_only_reads_fixed_private_and_public_paths():
    m=load()
    assert m.OUT.as_posix().startswith("/mnt/spot/ext/tmp/s8-diagnostics/")
    assert m.BS.as_posix()=="/var/lib/bottrade-spot-s8/bs"
    assert m.SOURCE=="c4ede52ea40b041528158a6e33daccfefe4b7c70"
