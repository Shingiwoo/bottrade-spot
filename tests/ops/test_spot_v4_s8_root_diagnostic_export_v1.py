"""Static and synthetic checks for S8 read-only root evidence exporter."""
from __future__ import annotations
import importlib.util
from pathlib import Path

import pytest

SOURCE = Path(__file__).resolve().parents[2] / "scripts/ops/spot_v4_s8_root_diagnostic_export_v1.py"


def mod():
    spec = importlib.util.spec_from_file_location("s8_export", SOURCE)
    assert spec and spec.loader
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def test_isolated_transient_only_legacy_pass_never_claimed_as_s8_pass():
    m = mod()
    legacy = {"time_utc":"2026-10-12T10:47:34+00:00",
              "unit":"spot-v4-unified-bs-v1.service",
              "message":'BS_PURE_DISCOVERY_SIDECAR={"status":"PASS"}'}
    exact = {"time_utc":"2026-10-12T10:44:35+00:00",
             "unit":m.STAMP_UNIT,
             "message":'BS_FRESH_ROTATION_SIDECAR={"status":"FAIL_CLOSED","returncode":2,"stdout_tail":"SENSITIVE"}'}
    result = m.safe_stage_rows([legacy, exact])
    assert "BS_PURE_DISCOVERY_SIDECAR" not in result
    assert result["BS_FRESH_ROTATION_SIDECAR"]["status"] == "FAIL_CLOSED"
    assert "stdout_tail" not in result["BS_FRESH_ROTATION_SIDECAR"]


def test_stage_payload_with_secret_string_does_not_leak():
    m = mod()
    exact = {"time_utc":"2026-10-12T10:44:35+00:00",
             "unit":m.STAMP_UNIT,
             "message":'BS_PURE_DISCOVERY_SIDECAR={"status":"PASS", "error_type":"API_KEY_HIDDEN", "stderr_tail":"secret"}'}
    s = m.safe_stage_rows([exact])
    assert s["BS_PURE_DISCOVERY_SIDECAR"]["error_type"] == "REDACTED"
    assert "stderr_tail" not in s["BS_PURE_DISCOVERY_SIDECAR"]


def test_lifecycle_405_second_timeout_without_full_journal_dump():
    m = mod()
    events = [
        {"time_utc":"2026-10-12T10:43:35+00:00",
         "identifier":"systemd","message":"Started spot-s8-80f-bs-once-104335.service - path potentially sensitive"},
        {"time_utc":"2026-10-12T10:50:20+00:00",
         "identifier":"systemd","message":"spot-s8-80f-bs-once-104335.service: Consumed 1min 53.014s CPU time over 6min 45.063s wall clock time, 508.2M memory peak."},
    ]
    got = m.lifecycle(events)
    assert got[0]["event"] == "Started"
    assert "path potentially sensitive" not in str(got)
    assert got[1]["wall_seconds"] == 405.063


def test_evidence_boundaries_and_no_runtime_mutation():
    m = mod()
    assert "s8-diagnostics" in str(m.ROOT)
    assert m.STAMP_UNIT == "spot-s8-80f-bs-once-104335.service"
    assert m.BROKER == "spot-s8-public-market-bs.service"
    assert m.PAPER_GUARD.name == "APPROVED_FOR_PAPER_CUTOVER"
    assert m.BS_DROP.name == "50-s8-80f-bs-only-pointer.conf"
    assert m.BROKER_DROP.name == "30-s8-80f-public-market-bs-only.conf"
    src = SOURCE.read_text()
    for command in ("systemctl start", "systemctl stop", "systemd-run", "daemon-reload",
                    "git checkout", "git reset"):
        assert command not in src
    assert "raw_journal_exported" in src


def test_requires_root(monkeypatch):
    m = mod()
    monkeypatch.setattr(m.os, "geteuid", lambda: 994)
    with pytest.raises(RuntimeError, match="root_required"):
        m.main(["--run-id", "s8-test"])
