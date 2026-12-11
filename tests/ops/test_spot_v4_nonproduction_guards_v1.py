"""C3: a sandbox --root must not write production state or send production alerts."""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OPS = ROOT / "scripts/ops"


def _load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, OPS / filename)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


SCRUB_SCHEDULED = _load("scrub_scheduled2",
                        "spot_v4_native_ledger_scrub_scheduled_v1.py")
MONITOR = _load("monitor2", "spot_v4_ledger_health_monitor_v1.py")
BACKUP = _load("backup2", "spot_v4_native_ledger_backup_v1.py")
BACKUP_REMOTE = _load("backup_remote2",
                      "spot_v4_native_ledger_backup_remote_v1.py")
SCRUB = _load("scrub_core2", "spot_v4_native_ledger_scrub_v1.py")


def _write_ledger(root: Path, segments: int = 2) -> dict:
    meta = root / "native_ledger_meta"
    meta.mkdir(parents=True)
    entries = []
    for index in range(1, segments + 1):
        data = (json.dumps({"receipt_id": f"r{index}"}) + "\n").encode()
        (root / f"native_pattern_lane_watch_receipts.part-{index:06d}.jsonl").write_bytes(data)
        entries.append({"segment_id": f"{index:06d}",
                        "sha256": hashlib.sha256(data).hexdigest(),
                        "size_bytes": len(data), "record_count": 1})
    (meta / "segment_manifest.json").write_text(json.dumps({"segments": entries}))
    (root / "native_pattern_lane_watch_receipts.jsonl").write_bytes(b'{"active":true}\n')
    return {"segments": entries}


def _monitor_fixture(tmp_path: Path) -> list[str]:
    import datetime as dt

    ledger = tmp_path / "ledger"
    manifest = _write_ledger(ledger)
    anchor_dir = tmp_path / "anchors"
    anchor_dir.mkdir()
    (anchor_dir / "native-ledger-manifest-anchor.json").write_text(json.dumps({
        "segment_count": len(manifest["segments"]),
        "manifest_sha256": hashlib.sha256(
            (ledger / "native_ledger_meta/segment_manifest.json").read_bytes()).hexdigest()}))
    now = dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")
    scrub_status = tmp_path / "scrub"
    scrub_status.mkdir()
    (scrub_status / "status.json").write_text(json.dumps({
        "level": "OK", "status": "PASS_GROWTH", "evaluated_at": now,
        "problems": []}))
    backup_status = tmp_path / "backup"
    backup_status.mkdir()
    (backup_status / "status.json").write_text(json.dumps({
        "level": "OK", "used_percent": 10.0, "alarm_80": False,
        "generated_at": now, "mode": "local_only"}))
    (ledger / "stage_provenance_cycle_diagnostics.json").write_text(json.dumps({
        "status": "PASS_RESEARCH_STAGE_RECEIPT_CYCLE", "evaluated_at": now,
        "native_watch_segment_count": len(manifest["segments"])}))
    return ["--ledger-root", str(ledger), "--anchor-dir", str(anchor_dir),
            "--backup-status-dir", str(backup_status),
            "--scrub-status-dir", str(scrub_status)]


def test_scrub_state_dir_automatic_tmp_when_omitted(tmp_path):
    state, guard = SCRUB_SCHEDULED.resolve_state_dir(tmp_path / "ledger", None)
    assert guard == "AUTO_TMP"
    assert not SCRUB_SCHEDULED._inside_production_state(state)


def test_scrub_state_dir_production_redirected_for_sandbox_root(tmp_path):
    state, guard = SCRUB_SCHEDULED.resolve_state_dir(
        tmp_path / "ledger", Path("/var/lib/bottrade-spot-ledger-scrub"))
    assert guard == "REDIRECTED_NON_PRODUCTION"
    assert not SCRUB_SCHEDULED._inside_production_state(state)


def test_scrub_wrapper_writes_tmp_and_never_notifies_by_default(tmp_path,
                                                               monkeypatch):
    ledger = tmp_path / "ledger"
    ledger.mkdir()
    auto_state = tmp_path / "auto-state"
    auto_state.mkdir()
    sent = []
    monkeypatch.setattr(SCRUB_SCHEDULED.tempfile, "mkdtemp",
                        lambda **k: str(auto_state))
    monkeypatch.setattr(SCRUB_SCHEDULED, "send_system_message",
                        lambda *a, **k: sent.append(True) or {"ok": True})
    monkeypatch.setattr(SCRUB_SCHEDULED, "run_scrub",
                        lambda args: ({"status": "INVALID", "problems": ["SHA256_MISMATCH"],
                                       "segment_count": 1, "record_count": 1}, 2, False))
    code = SCRUB_SCHEDULED.main(["--root", str(ledger),
                                 "--anchor-dir", str(tmp_path / "anchor")])
    status = json.loads((auto_state / "status.json").read_text())
    assert code == 3
    assert status["state_dir_guard"] == "AUTO_TMP"
    assert status["notification"]["reason"] == "NOTIFY_DISABLED_DEFAULT"
    assert sent == []


def test_scrub_wrapper_suppresses_notify_for_sandbox_root(tmp_path, monkeypatch):
    ledger = tmp_path / "ledger"
    ledger.mkdir()
    sent = []
    monkeypatch.setattr(SCRUB_SCHEDULED, "send_system_message",
                        lambda *a, **k: sent.append(True) or {"ok": True})
    monkeypatch.setattr(SCRUB_SCHEDULED, "run_scrub",
                        lambda args: ({"status": "INVALID", "problems": ["SHA256_MISMATCH"],
                                       "segment_count": 1, "record_count": 1}, 2, False))
    state = tmp_path / "state"
    code = SCRUB_SCHEDULED.main(["--root", str(ledger),
                                 "--anchor-dir", str(tmp_path / "anchor"),
                                 "--state-dir", str(state), "--notify"])
    status = json.loads((state / "status.json").read_text())
    assert code == 3
    assert sent == []
    assert status["notification"]["reason"] == "NON_PRODUCTION_NOTIFY_SUPPRESSED"


def test_monitor_state_dir_automatic_tmp_and_redirect(tmp_path):
    state, guard = MONITOR.resolve_state_dir(tmp_path / "ledger", None)
    assert guard == "AUTO_TMP"
    assert not MONITOR._inside_production_state(state)
    state, guard = MONITOR.resolve_state_dir(
        tmp_path / "ledger", Path("/var/lib/bottrade-spot-ledger-health"))
    assert guard == "REDIRECTED_NON_PRODUCTION"
    assert not MONITOR._inside_production_state(state)


def test_monitor_suppresses_notify_for_sandbox_root(tmp_path, monkeypatch,
                                                    capsys):
    args = _monitor_fixture(tmp_path)
    sent = []
    monkeypatch.setattr(MONITOR, "notify",
                        lambda text: sent.append(text) or {"sent": True})
    state = tmp_path / "state"
    # Force FAIL by pointing at an empty ledger.
    args[1] = str(tmp_path / "absent")
    code = MONITOR.main(args + ["--state-dir", str(state), "--notify"])
    result = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert code == 1
    assert sent == []
    assert result["notification"]["reason"] == "NON_PRODUCTION_NOTIFY_SUPPRESSED"


def test_monitor_heartbeat_is_suppressed_for_sandbox_root(tmp_path,
                                                         monkeypatch):
    args = _monitor_fixture(tmp_path)
    sent = []
    monkeypatch.setattr(MONITOR, "notify",
                        lambda text: sent.append(text) or {"sent": True})
    state = tmp_path / "state"
    code = MONITOR.main(args + ["--state-dir", str(state),
                                "--notify", "--heartbeat"])
    assert code == 0
    assert sent == []
    assert not (state / "heartbeat.json").exists()


def test_monitor_heartbeat_sends_at_most_weekly(tmp_path, monkeypatch):
    args = _monitor_fixture(tmp_path)
    sent = []
    monkeypatch.setattr(MONITOR, "is_production_root", lambda root: True)
    monkeypatch.setattr(MONITOR, "notify",
                        lambda text: sent.append(text) or {"sent": True})
    state = tmp_path / "state"
    argv = args + ["--state-dir", str(state), "--notify", "--heartbeat"]
    assert MONITOR.main(argv) == 0
    assert len(sent) == 1 and "ledger/backup OK" in sent[0]
    assert MONITOR.main(argv) == 0
    assert len(sent) == 1


def test_backup_status_dir_redirected_for_sandbox_root(tmp_path):
    status_dir, guard = BACKUP.resolve_status_dir(
        tmp_path / "ledger", Path("/var/lib/bottrade-spot-ledger-backup"))
    assert guard == "REDIRECTED_NON_PRODUCTION"
    assert not BACKUP._inside_production_state(status_dir)


def test_backup_suppresses_notify_for_sandbox_root(tmp_path, monkeypatch):
    ledger = tmp_path / "ledger"
    _write_ledger(ledger)
    anchor = tmp_path / "anchor"
    anchor.mkdir()
    sent = []
    monkeypatch.setattr(BACKUP, "notify",
                        lambda text, **k: sent.append(text) or {"ok": True})
    # Force a failure (missing dest parent is fine; use an impossible ledger
    # manifest hash so the run fails after the guard).
    (ledger / "native_ledger_meta/segment_manifest.json").write_text(
        json.dumps({"segments": [{"segment_id": "000001", "sha256": "bad"}]}))
    code = BACKUP.run(["--root", str(ledger), "--anchor-dir", str(anchor),
                       "--dest", str(tmp_path / "dest"),
                       "--status-dir", str(tmp_path / "state"),
                       "--local-only", "--notify"])
    status = json.loads((tmp_path / "state" / "status.json").read_text())
    assert code != 0
    assert sent == []
    assert status["notification"]["reason"] == "NON_PRODUCTION_NOTIFY_SUPPRESSED"


def test_remote_push_from_sandbox_root_is_refused(tmp_path, capsys):
    code = BACKUP_REMOTE.main(["push", "--root", str(tmp_path / "ledger"),
                               "--anchor-dir", str(tmp_path / "anchor")])
    printed = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert code == 64
    assert "REFUSED_NON_PRODUCTION_PUSH" in printed["problems"]


def test_core_scrub_refuses_init_manifest_inside_production():
    import pytest

    with pytest.raises(SystemExit) as excinfo:
        SCRUB.main(["--root", "/var/lib/bottrade-spot-s8/sandbox-copy",
                    "--init-manifest"])
    assert excinfo.value.code == 2


def test_core_scrub_refuses_production_anchor_from_sandbox(tmp_path):
    import pytest

    with pytest.raises(SystemExit) as excinfo:
        SCRUB.main(["--root", str(tmp_path / "ledger"),
                    "--anchor-dir", "/mnt/spot/research/ops_audit_receipts",
                    "--advance-anchor", "--acknowledge-loss",
                    "--loss-reason", "drill"])
    assert excinfo.value.code == 2
