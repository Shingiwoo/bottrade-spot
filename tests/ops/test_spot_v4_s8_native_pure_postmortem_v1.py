"""No-runtime tests for the root-owned S8 native/Pure/Fresh postmortem."""
from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "scripts/ops/spot_v4_s8_native_pure_postmortem_v1.py"

def module():
    spec=importlib.util.spec_from_file_location("s8_native_diag", SOURCE)
    assert spec and spec.loader
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

def make(label, values, mtime="2026-10-12T10:49:09+00:00"):
    return {"present": True, "allowed": values, "mtime_utc": mtime, "bytes": 120}

def test_native_completed_before_outer_deadline_but_pure_not_committed():
    m=module()
    d=make("discovery_status", {"cycle_status":"PASS",
         "started_at":"2026-10-12T10:43:39Z",
         "completed_at":"2026-10-12T10:49:09Z"})
    r={"files": {"discovery_status":d,
                  "pure_summary":{"present":False},
                  "fresh_summary":{"present":False}}}
    assert m.classify(r) == "NATIVE_DISCOVERY_PASS_PURE_SUMMARY_NOT_COMMITTED"
    assert r["native_discovery_elapsed_seconds"] == 330
    assert r["native_discovery_completed_before_operator_stop_sec"] == 71

def test_classification_does_not_use_stale_native_or_pure():
    m=module()
    r={"files":{"discovery_status":make("discovery_status", {
         "cycle_status":"PASS","completed_at":"2026-10-12T09:49:09Z"}),
         "pure_summary":make("pure_summary",{"status":"PASS"},
                            "2026-10-12T09:49:09+00:00"),
         "fresh_summary":make("fresh_summary",{"status":"PASS"})}}
    assert m.classify(r)=="NATIVE_DISCOVERY_PASS_NOT_FROM_TARGET_WINDOW"

def test_pure_pass_fresh_unwritten_stays_blocked():
    m=module()
    r={"files":{"discovery_status":make("discovery_status", {
            "cycle_status":"PASS","completed_at":"2026-10-12T10:49:09Z"}),
        "pure_summary":make("pure_summary", {"status":"PASS"}),
        "fresh_summary":{"present":False}}}
    assert m.classify(r)=="PURE_PASS_FRESH_SUMMARY_NOT_COMMITTED"

def test_only_allowlisted_scalars_not_secrets():
    m=module()
    row={"data":{"cycle_status":"PASS",
                 "completed_at":"2026-10-12T10:49:09Z",
                 "api_key":"SECRET_VALUE_NEVER_EXPORT",
                 "token":"shhh",
                 "exit_code":0},"mtime_utc":"2026-10-12T10:49:09+00:00",
         "bytes":250}
    out=m.summarize("discovery_status",row)
    assert out["allowed"]=={"cycle_status":"PASS",
                             "completed_at":"2026-10-12T10:49:09Z","exit_code":0}
    assert "SECRET_VALUE_NEVER_EXPORT" not in json.dumps(out)
    assert m.eligible_scalar("API_KEY_HIDDEN")=="REDACTED"

def test_read_only_regular_file_and_no_symlink(tmp_path,monkeypatch):
    m=module()
    monkeypatch.setattr(m,"RUNTIME",tmp_path)
    (tmp_path/"state").mkdir()
    (tmp_path/"state"/"discovery_status.json").write_text(
        '{"cycle_status":"PASS","token":"sensitive"}',encoding="utf8")
    data=m.open_trusted("state/discovery_status.json")
    got=m.summarize("discovery_status",data)
    assert got["allowed"]=={"cycle_status":"PASS"}
    (tmp_path/"state"/"discovery_status.json").unlink()
    (tmp_path/"state"/"discovery_status.json").symlink_to("/etc/passwd")
    assert m.open_trusted("state/discovery_status.json")=={"source_invalid":True}

def test_nonroot_no_report_side_effects(monkeypatch):
    m=module()
    monkeypatch.setattr(m.os,"geteuid",lambda:994)
    with pytest.raises(RuntimeError,match="root_required"):
        m.main(["--run-id","s8-test"])

def test_only_read_os_paths_and_no_runtime_activation():
    s=SOURCE.read_text()
    for bad in ("systemctl start","systemctl stop","daemon-reload",
                "systemd-run","git checkout","LIVE_TRADING=true",
                "subprocess.run","urlopen("):
        assert bad not in s
    assert "O_NOFOLLOW" in s
    assert "O_EXCL" in s
    assert "S8_NATIVE_PURE_POSTMORTEM_V1" in s
