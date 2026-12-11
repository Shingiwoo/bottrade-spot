"""H8 tests: kill switch, runner refusals, independent verifier, monitor."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OPS = ROOT / "scripts/ops"
sys.path.insert(0, str(OPS))


def _load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, OPS / filename)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


KILL = _load("kill_switch", "spot_v4_ledger_ops_kill_switch_v1.py")
RUNNER = _load("ops_runner", "spot_v4_ledger_ops_runner_v1.py")
VERIFIER = _load("verifier", "spot_v4_ledger_verifier_independent_v1.py")
MONITOR = _load("monitor", "spot_v4_ledger_health_monitor_v1.py")


def _write_ledger(root: Path, segments: int = 3) -> dict:
    meta = root / "native_ledger_meta"
    meta.mkdir(parents=True)
    entries = []
    for index in range(1, segments + 1):
        segment_id = f"{index:06d}"
        data = (json.dumps({"receipt_id": f"r{index}"}) + "\n").encode()
        path = root / f"native_pattern_lane_watch_receipts.part-{segment_id}.jsonl"
        path.write_bytes(data)
        entries.append({"segment_id": segment_id, "sha256": hashlib.sha256(data).hexdigest(),
                        "size_bytes": len(data), "record_count": 1})
    manifest = {"segments": entries}
    (meta / "segment_manifest.json").write_text(json.dumps(manifest))
    (root / "native_pattern_lane_watch_receipts.jsonl").write_bytes(
        (json.dumps({"active": True}) + "\n").encode())
    return manifest


def test_circuit_breaker_freezes_after_three(tmp_path):
    state = tmp_path / "freeze.json"
    for _ in range(2):
        assert KILL.record_failure(state, "scrub")["frozen"] is False
    assert KILL.record_failure(state, "scrub")["frozen"] is True
    assert KILL.is_frozen(state) is True
    # A success clears the counter but only the operator unfreezes.
    KILL.record_success(state)
    assert KILL.is_frozen(state) is True
    KILL.main(["--state", str(state), "unfreeze"])
    assert KILL.is_frozen(state) is False


def test_freeze_stops_runner_without_executing(tmp_path):
    freeze = tmp_path / "freeze.json"
    KILL.main(["--state", str(freeze), "freeze", "--reason", "TEST"])
    policy = json.loads((ROOT / "config/ledger_ops_policy_v1.json").read_text())
    policy["allowed_roots"].append(str(tmp_path))
    policy_path = tmp_path / "policy.json"
    policy_path.write_text(json.dumps(policy))
    code, record = RUNNER.run(
        "backup-local", policy=policy, release=tmp_path,
        ledger=tmp_path / "ledger", anchor=tmp_path / "anchors",
        dest=tmp_path / "dest", state_dir=tmp_path / "state",
        audit_dir=tmp_path / "audit", freeze_state=freeze, timeout=5)
    assert code == 1
    assert record["outcome"] == "REFUSED_FROZEN"
    assert not (tmp_path / "dest").exists()


def test_runner_rejects_paths_outside_policy(tmp_path):
    policy = json.loads((ROOT / "config/ledger_ops_policy_v1.json").read_text())
    try:
        RUNNER.run("status", policy=policy, release=tmp_path,
                   ledger=Path("/etc"), anchor=Path("/etc"), dest=tmp_path,
                   state_dir=tmp_path, audit_dir=tmp_path / "audit",
                   freeze_state=tmp_path / "freeze.json", timeout=5)
    except ValueError as exc:
        assert "PATH_OUTSIDE_ALLOWED_ROOTS" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("runner accepted a forbidden path")


def test_runner_has_no_forbidden_commands(tmp_path):
    assert "acknowledge-loss" not in RUNNER.COMMANDS
    assert "delete-ledger" not in RUNNER.COMMANDS


def test_independent_verifier_pass_and_tamper(tmp_path):
    ledger = tmp_path / "ledger"
    _write_ledger(ledger)
    result = VERIFIER.verify(ledger)
    assert result["status"] == "PASS", result["problems"]
    segment = ledger / "native_pattern_lane_watch_receipts.part-000002.jsonl"
    segment.write_bytes(segment.read_bytes().replace(b"r2", b"rX"))
    result = VERIFIER.verify(ledger)
    assert result["status"] == "FAIL"
    assert any("SEGMENT_SHA256_MISMATCH" in item for item in result["problems"])


def _monitor_fixture(tmp_path: Path) -> dict:
    import datetime as dt

    ledger = tmp_path / "ledger"
    manifest = _write_ledger(ledger)
    anchor_dir = tmp_path / "anchors"
    anchor_dir.mkdir()
    (anchor_dir / "native-ledger-manifest-anchor.json").write_text(json.dumps({
        "segment_count": len(manifest["segments"]),
        "manifest_sha256": hashlib.sha256(
            (ledger / "native_ledger_meta/segment_manifest.json").read_bytes()).hexdigest(),
    }))
    now = dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")
    state = tmp_path / "state"
    state.mkdir()
    (state / "status.json").write_text(json.dumps({
        "level": "OK", "status": "PASS_GROWTH", "evaluated_at": now, "problems": []}))
    backup = tmp_path / "backup"
    backup.mkdir()
    (backup / "status.json").write_text(json.dumps({
        "level": "OK", "used_percent": 10.0, "alarm_80": False,
        "generated_at": now, "mode": "local_only"}))
    (ledger / "stage_provenance_cycle_diagnostics.json").write_text(json.dumps({
        "status": "PASS_RESEARCH_STAGE_RECEIPT_CYCLE", "evaluated_at": now,
        "native_watch_segment_count": len(manifest["segments"])}))
    return {"ledger_root": ledger, "anchor_dir": anchor_dir, "state_dir": state,
            "backup_status": backup / "status.json",
            "scrub_status": state / "status.json",
            "writer_diag": ledger / "stage_provenance_cycle_diagnostics.json",
            "remote_configured": False}


def test_monitor_pass_then_fail(tmp_path):
    fixture = _monitor_fixture(tmp_path)
    result = MONITOR.collect(**fixture)
    assert result["status"] == "PASS", result["problems"]
    fixture["scrub_status"].write_text(json.dumps({
        "level": "ALERT", "status": "INVALID",
        "evaluated_at": "2026-12-10T00:00:00Z", "problems": ["SHA256_MISMATCH"]}))
    result = MONITOR.collect(**fixture)
    assert result["status"] == "FAIL"
    assert "SCRUB_ALERT" in result["problems"]


def test_monitor_remote_transient_network_failure_is_only_a_warning(tmp_path):
    import datetime as dt

    fixture = _monitor_fixture(tmp_path)
    now = dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")
    remote = tmp_path / "remote-status.json"
    remote.write_text(json.dumps({
        "status": "FAIL", "at": now, "last_success_at": now,
        "used_percent": 90.0,
        "restore_check": {"segment": "part-000001", "ok": True},
        "problems": ["REMOTE_RSYNC_FAILED"]}))
    fixture["remote_configured"] = True
    fixture["remote_status"] = remote
    result = MONITOR.collect(**fixture)
    # A single failed attempt with a fresh successful run behind it is a
    # transient network WARN; the writer/scrub verdict stays PASS.
    assert result["status"] == "PASS"
    assert result["problems"] == []
    assert "REMOTE_BACKUP_FAILED" in result["warnings"]
    assert any(item.startswith("REMOTE_BUDGET_ALARM_80") for item in result["warnings"])


def test_monitor_remote_failed_restore_is_an_alert(tmp_path):
    import datetime as dt

    fixture = _monitor_fixture(tmp_path)
    now = dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")
    remote = tmp_path / "remote-status.json"
    remote.write_text(json.dumps({
        "status": "FAIL", "at": now, "last_success_at": now,
        "restore_check": {"segment": "part-000001", "ok": False},
        "problems": ["REMOTE_RESTORE_FAILED"]}))
    fixture["remote_configured"] = True
    fixture["remote_status"] = remote
    result = MONITOR.collect(**fixture)
    assert result["status"] == "FAIL"
    assert "REMOTE_RESTORE_FAILED" in result["problems"]


def test_monitor_remote_last_success_older_than_48h_is_an_alert(tmp_path):
    import datetime as dt

    fixture = _monitor_fixture(tmp_path)
    stale = (dt.datetime.now(dt.timezone.utc)
             - dt.timedelta(hours=49)).isoformat().replace("+00:00", "Z")
    remote = tmp_path / "remote-status.json"
    remote.write_text(json.dumps({
        "status": "FAIL", "at": stale, "last_success_at": stale,
        "restore_check": {"segment": "part-000001", "ok": True},
        "problems": ["REMOTE_RSYNC_FAILED"]}))
    fixture["remote_configured"] = True
    fixture["remote_status"] = remote
    result = MONITOR.collect(**fixture)
    assert result["status"] == "FAIL"
    assert any(item.startswith("REMOTE_LAST_SUCCESS_STALE")
               for item in result["problems"])


def test_monitor_missing_remote_status_is_an_alert(tmp_path):
    fixture = _monitor_fixture(tmp_path)
    fixture["remote_configured"] = True
    fixture["remote_status"] = tmp_path / "absent.json"
    result = MONITOR.collect(**fixture)
    # The remote copy is the only protection against a single-disk failure.
    assert result["status"] == "FAIL"
    assert "REMOTE_STATUS_MISSING" in result["problems"]


def test_monitor_stale_previous_verdict_is_an_alert(tmp_path):
    import os
    import time

    fixture = _monitor_fixture(tmp_path)
    verdict = fixture["state_dir"] / "health_verdict.json"
    verdict.write_text(json.dumps({"status": "PASS"}))
    old = time.time() - 31 * 60
    os.utime(verdict, (old, old))
    code = MONITOR.main([
        "--ledger-root", str(fixture["ledger_root"]),
        "--anchor-dir", str(fixture["anchor_dir"]),
        "--state-dir", str(fixture["state_dir"]),
        "--backup-status-dir", str(fixture["backup_status"].parent),
        "--scrub-status-dir", str(fixture["scrub_status"].parent),
        "--no-notify"])
    written = json.loads(verdict.read_text())
    assert code == 1
    assert written["status"] == "FAIL"
    assert any(item.startswith("VERDICT_STALE") for item in written["problems"])


def test_monitor_notify_alert_mode_needs_no_ledger(tmp_path):
    code = MONITOR.main(["--notify-alert", "example.service", "--state-dir",
                         str(tmp_path)])
    assert code == 0
