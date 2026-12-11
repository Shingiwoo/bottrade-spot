"""Tests for the native-ledger backup size budget, retention, and hardlinks."""
from __future__ import annotations

import datetime as dt
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "ledger_backup",
    ROOT / "scripts/ops/spot_v4_native_ledger_backup_v1.py")
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


def _segment(segment_id: str, records: int = 16) -> bytes:
    # ~4 KiB per record keeps filesystem block overhead small relative to the
    # ledger bytes, so hardlink ratios are realistic.
    padding = "x" * 4000
    lines = []
    for index in range(records):
        lines.append(json.dumps({
            "receipt_id": hashlib.sha256(
                f"{segment_id}-{index}".encode()).hexdigest(),
            "observation": f"row-{segment_id}-{index}",
            "pad": padding,
        }))
    return ("\n".join(lines) + "\n").encode()


def build_ledger(root: Path, *, segments: int = 4) -> dict:
    root.mkdir(parents=True, exist_ok=True)
    meta = root / "native_ledger_meta"
    meta.mkdir(exist_ok=True)
    entries = []
    for index in range(1, segments + 1):
        segment_id = f"{index:06d}"
        data = _segment(segment_id)
        path = root / f"native_pattern_lane_watch_receipts.part-{segment_id}.jsonl"
        path.write_bytes(data)
        entries.append({
            "segment_id": segment_id,
            "sha256": hashlib.sha256(data).hexdigest(),
            "size_bytes": len(data),
            "record_count": data.count(b"\n"),
            "sealed_at": "2026-12-10T00:00:00Z",
        })
    manifest = {"model": "SPOT_V4_NATIVE_WATCH_LEDGER_MANIFEST_V1",
                "schema_version": 1, "segments": entries}
    (meta / "segment_manifest.json").write_text(json.dumps(manifest))
    (root / "native_pattern_lane_watch_receipts.jsonl").write_bytes(
        _segment("active", records=4))
    return manifest


def run_backup(tmp_path: Path, *, run_id: str, extra: list[str] | None = None,
               budget: int | None = None) -> tuple[int, dict, Path, Path]:
    ledger = tmp_path / "ledger"
    if not ledger.exists():
        build_ledger(ledger)
    anchors = tmp_path / "anchors"
    anchors.mkdir(exist_ok=True)
    (anchors / "native-ledger-manifest-anchor.json").write_text(
        json.dumps({"segment_count": 4}))
    dest = tmp_path / "backup"
    argv = ["--root", str(ledger), "--anchor-dir", str(anchors),
            "--dest", str(dest), "--run-id", run_id]
    if budget is not None:
        argv += ["--max-total-bytes", str(budget)]
    argv += extra or []
    code = MODULE.run(argv)
    status = json.loads((dest / "status.json").read_text())
    return code, status, ledger, dest


def test_success_writes_status_and_verifies_snapshot(tmp_path):
    code, status, ledger, dest = run_backup(tmp_path, run_id="20261210T060000Z")
    assert code == 0
    assert status["ok"] is True
    assert status["level"] == "OK"
    assert status["verification"]["segments_verified"] == 4
    assert status["verification"]["active_records"] == 4
    snapshot = dest / "snapshot-20261210T060000Z"
    assert (snapshot / "native_pattern_lane_watch_receipts.part-000004.jsonl").exists()
    # status.json fields required by the budget rule.
    for key in ("used_bytes", "budget_bytes", "used_percent", "projection",
                "hardlink", "retention", "preflight_free_bytes",
                "required_free_bytes"):
        assert key in status
    assert status["budget_bytes"] == MODULE.DEFAULT_MAX_TOTAL_BYTES == 30 * 1024 ** 3
    assert status["required_free_bytes"] >= status["ledger_bytes"]


def test_second_run_uses_hardlinks(tmp_path):
    run_backup(tmp_path, run_id="20261210T060000Z")
    code, status, _ledger, dest = run_backup(tmp_path, run_id="20261211T060000Z")
    assert code == 0
    second = dest / "snapshot-20261211T060000Z"
    assert (status["snapshot"]["link_dest"] == "snapshot-20261210T060000Z")
    first = dest / "snapshot-20261210T060000Z"
    name = "native_pattern_lane_watch_receipts.part-000001.jsonl"
    assert (first / name).stat().st_ino == (second / name).stat().st_ino
    assert (second / name).stat().st_nlink >= 2


def test_preflight_free_space_failure_writes_status_and_copies_nothing(
        tmp_path, monkeypatch):
    monkeypatch.setattr(MODULE, "free_bytes", lambda _path: 10)
    code, status, _ledger, dest = run_backup(
        tmp_path, run_id="20261210T060000Z")
    assert code == MODULE.EXIT_SPACE
    assert status["ok"] is False
    assert "DEST_FREE_SPACE_INSUFFICIENT" in status["problems"]
    assert not list(dest.glob("snapshot-*"))


def test_budget_exceeded_fails_hard_without_deleting_anything(
        tmp_path, monkeypatch):
    run_backup(tmp_path, run_id="20261210T060000Z")
    # Force the post-run measurement above the budget while keeping the
    # hardlink ratio under 1.5 (block overhead + one extra snapshot).
    ledger_bytes = MODULE.ledger_inventory(tmp_path / "ledger")["ledger_bytes"]
    fake_used = int(ledger_bytes * 1.4)
    monkeypatch.setattr(MODULE, "disk_usage_bytes", lambda _path: fake_used)
    code, status, _ledger, dest = run_backup(
        tmp_path, run_id="20261211T060000Z", budget=int(ledger_bytes * 1.3))
    assert code == MODULE.EXIT_BUDGET
    assert status["ok"] is False
    assert "BACKUP_BUDGET_EXCEEDED" in status["problems"]
    # Nothing was pruned: both snapshots and every segment still exist.
    snapshots = sorted(dest.glob("snapshot-*"))
    assert len(snapshots) == 2
    for number in range(1, 5):
        name = f"native_pattern_lane_watch_receipts.part-{number:06d}.jsonl"
        assert (snapshots[0] / name).exists()
        assert (snapshots[1] / name).exists()


def test_retention_keeps_seven_daily_and_four_weekly(tmp_path):
    dest = tmp_path / "backup"
    dest.mkdir()
    start = dt.datetime(2026, 10, 1, 3, 45, tzinfo=dt.timezone.utc)
    metas = []
    # Two snapshots per week for seven weeks.
    for week in range(7):
        for offset in (0, 3):
            moment = start + dt.timedelta(days=week * 7 + offset)
            name = f"snapshot-{moment.strftime('%Y%m%dT%H%M%SZ')}"
            directory = dest / name
            directory.mkdir()
            meta = {"created_at": MODULE._iso(moment), "_dir": directory}
            (directory / MODULE.SNAPSHOT_META).write_text(json.dumps(
                {"created_at": meta["created_at"]}))
            metas.append(meta)
    keep, delete = MODULE.select_retention(metas, daily=7, weekly=4)
    assert len(keep) == 11
    assert len(delete) == len(metas) - 11


def test_retention_never_deletes_the_newest_snapshot(tmp_path):
    code, status, ledger, dest = run_backup(
        tmp_path, run_id="20261210T060000Z")
    assert code == 0
    assert status["retention"]["deleted"] == []
    newest = dest / "snapshot-20261210T060000Z"
    for segment in ledger.glob("native_pattern_lane_watch_receipts.part-*.jsonl"):
        assert (newest / segment.name).exists()


def test_broken_hardlink_ratio_is_detected(tmp_path):
    _code, _status, _ledger, dest = run_backup(
        tmp_path, run_id="20261210T060000Z")
    first = dest / "snapshot-20261210T060000Z"
    second = dest / "snapshot-20261211T060000Z"
    second.mkdir()
    (second / MODULE.SNAPSHOT_META).write_text(json.dumps(
        {"created_at": "2026-12-11T06:00:00Z"}))
    for path in first.glob("native_pattern_lane_watch_receipts.part-*.jsonl"):
        # Copy instead of link: same content, new inode, doubled usage.
        (second / path.name).write_bytes(path.read_bytes())
    metas = MODULE._snapshot_metas(dest)
    used = MODULE.disk_usage_bytes(dest)
    ledger_bytes = sum(p.stat().st_size for p in
                       first.glob("native_pattern_lane_watch_receipts.part-*.jsonl"))
    report = MODULE.hardlink_report(dest, metas, ledger_bytes, used)
    assert report["ratio"] > MODULE.HARDLINK_RATIO_LIMIT
    assert report["ratio_exceeded"] is True
    assert any(row["problem"] == "NOT_LINKED_TO_NEWEST"
               for row in report["broken"])


def test_hardlink_failure_is_hard_fail(tmp_path, monkeypatch):
    run_backup(tmp_path, run_id="20261210T060000Z")
    monkeypatch.setattr(
        MODULE, "hardlink_report",
        lambda *a, **k: {"ratio": 2.0, "limit": 1.5, "ratio_exceeded": True,
                         "broken": [{"segment": "x",
                                     "problem": "NOT_LINKED_TO_NEWEST"}],
                         "broken_count": 1})
    code, status, _ledger, _dest = run_backup(
        tmp_path, run_id="20261211T060000Z")
    assert code == MODULE.EXIT_HARDLINK
    assert "HARDLINK_INTEGRITY_FAILED" in status["problems"]


def test_option_c_cuts_at_last_newline(tmp_path):
    source = tmp_path / "active.jsonl"
    source.write_bytes((b'{"receipt_id":"a"}\n{"receipt_id":"b"}\n'
                        b'{"receipt_id":"torn"'))
    destination = tmp_path / "snapshot" / "active.jsonl"
    facts = MODULE.copy_active_prefix(source, destination)
    assert facts["records"] == 2
    assert destination.read_bytes().endswith(b"\n")
    assert b"torn" not in destination.read_bytes()


def test_alarm_at_eighty_percent_is_not_a_failure(tmp_path, monkeypatch):
    build_ledger(tmp_path / "ledger")
    ledger_bytes = MODULE.ledger_inventory(tmp_path / "ledger")["ledger_bytes"]
    assert ledger_bytes
    fake_used = int(ledger_bytes * 1.3)
    budget = int(fake_used / 0.9)
    monkeypatch.setattr(MODULE, "disk_usage_bytes", lambda _path: fake_used)
    code, status, _ledger, _dest = run_backup(
        tmp_path, run_id="20261210T060000Z", budget=budget)
    assert code == 0
    assert status["ok"] is True
    assert status["level"] == "ALARM"
    assert status["alarm_80"] is True
    assert status["used_percent"] >= 80.0
    assert any(reason.startswith("BUDGET_ALARM_80")
               for reason in status["reasons"])


def test_projection_dates_from_growth_rate(tmp_path):
    ledger = tmp_path / "ledger"
    build_ledger(ledger)
    rate = MODULE.growth_rate_bytes_per_day(ledger)
    assert rate["bytes_per_day"] and rate["bytes_per_day"] > 0
    now = dt.datetime(2026, 12, 10, tzinfo=dt.timezone.utc)
    projection = MODULE._projection(100, 1000, rate, now)
    to80 = dt.datetime.fromisoformat(projection["to_80_percent"].replace("Z", "+00:00"))
    to100 = dt.datetime.fromisoformat(
        projection["to_100_percent"].replace("Z", "+00:00"))
    assert now < to80 < to100


def test_remote_without_target_fails_hard(tmp_path):
    code, status, _ledger, _dest = run_backup(
        tmp_path, run_id="20261210T060000Z", extra=["--remote"])
    assert code == MODULE.EXIT_REMOTE
    assert "REMOTE_TARGET_MISSING" in status["problems"]


def test_remote_requirement_is_thirty_gib():
    assert MODULE.REMOTE_MIN_BYTES == 30 * 1024 ** 3


def test_budget_env_var_is_used(tmp_path, monkeypatch):
    monkeypatch.setenv("BACKUP_MAX_TOTAL_BYTES", str(123456789))
    args = MODULE.parse_args(["--root", str(tmp_path), "--anchor-dir",
                              str(tmp_path), "--dest", str(tmp_path)])
    assert MODULE._budget(args) == 123456789


def test_local_only_needs_no_remote_target(tmp_path):
    code, status, _ledger, _dest = run_backup(
        tmp_path, run_id="20261211T060000Z", extra=["--local-only"])
    assert code == MODULE.EXIT_OK
    assert status["mode"] == "local_only"
    assert status["remote"] is None


def test_local_only_budget_is_a_quarter_of_the_filesystem(tmp_path):
    code, status, _ledger, dest = run_backup(
        tmp_path, run_id="20261211T061000Z", extra=["--local-only"])
    assert code == MODULE.EXIT_OK
    assert status["budget_basis"] == "25pct_filesystem_total"
    assert status["budget_bytes"] == int(
        MODULE.filesystem_total_bytes(dest) * MODULE.DISK_BUDGET_FRACTION)
    # The old 1.2x-ledger rule put a healthy backup at >80%; the new basis
    # must leave a freshly copied ledger far below the alarm.
    assert status["used_percent"] < 5.0
    assert status["alarm_80"] is False


def test_local_only_and_remote_are_mutually_exclusive(tmp_path):
    import pytest
    with pytest.raises(SystemExit):
        MODULE.parse_args(["--root", str(tmp_path), "--anchor-dir", str(tmp_path),
                           "--dest", str(tmp_path), "--local-only", "--remote"])


def test_local_only_reserves_twenty_percent_of_disk(tmp_path, monkeypatch):
    # available == budget + reserve - 1 => insufficient.
    monkeypatch.setattr(MODULE, "free_bytes", lambda path: 1)
    monkeypatch.setattr(MODULE, "filesystem_total_bytes", lambda path: 1000)
    code, status, _ledger, _dest = run_backup(
        tmp_path, run_id="20261211T062000Z", extra=["--local-only"])
    assert code == MODULE.EXIT_SPACE
    assert "DEST_FREE_SPACE_INSUFFICIENT" in status["problems"]
