"""Lossless event archive COPY; no active-writer or production data mutation."""
from __future__ import annotations

import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

FILE = Path(__file__).resolve().parents[1] / "scripts/spot_v4_capital_rotation_event_archive_v1.py"
spec = importlib.util.spec_from_file_location("event_archive_test", FILE)
assert spec and spec.loader
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
SHA = "a" * 40


def _events(tmp_path: Path, n=5) -> tuple[Path, bytes]:
    root = tmp_path / "capital_rotation"
    root.mkdir()
    payload = b"".join(
        (json.dumps({"symbol": "BTCUSDT", "sequence": i}, sort_keys=True) + "\n").encode()
        for i in range(n)
    )
    (root / "events.jsonl").write_bytes(payload)
    return root, payload


def _space(monkeypatch, gib=150):
    monkeypatch.setattr(mod.shutil, "disk_usage",
                        lambda path: SimpleNamespace(total=200 << 30, used=0, free=gib << 30))


def test_preview_is_read_only_even_when_eligible(tmp_path, monkeypatch):
    root, original = _events(tmp_path)
    _space(monkeypatch)
    before = [(str(p), p.read_bytes(), p.stat().st_mtime_ns)
              for p in root.rglob("*") if p.is_file()]
    report = mod.plan(root, max_bytes=64)
    after = [(str(p), p.read_bytes(), p.stat().st_mtime_ns)
             for p in root.rglob("*") if p.is_file()]
    assert report["eligible"] and report["end"] < len(original)
    assert report["active_log_rotate"] is False
    assert before == after
    assert not (root / mod.ARCHIVE_DIR).exists()


def test_archive_copy_immutable_and_resumable_after_append(tmp_path, monkeypatch):
    root, original = _events(tmp_path, 8)
    _space(monkeypatch)
    active = root / "events.jsonl"
    first = mod.execute(root, approved_sha=SHA, max_bytes=90)
    assert first["complete"] and first["record_count"] >= 1
    assert active.read_bytes() == original
    manifest = json.loads((root / mod.ARCHIVE_DIR / mod.MANIFEST).read_text())
    assert manifest["next_offset"] == first["end"]
    assert first["source_sha256"] == hashlib.sha256(original[:first["end"]]).hexdigest()
    with gzip.open(first["archive"], "rb") as z:
        assert z.read() == original[:first["end"]]
    with active.open("ab") as f:
        f.write(b'{"symbol":"ETHUSDT","sequence":99}\n')
    more = mod.execute(root, approved_sha=SHA, max_bytes=90)
    assert more["start"] == first["end"]
    assert active.read_bytes().startswith(original)
    final = json.loads((root / mod.ARCHIVE_DIR / mod.MANIFEST).read_text())
    assert len(final["segments"]) == 2
    assert final["next_offset"] == more["end"]


def test_incomplete_last_jsonl_line_not_copied(tmp_path, monkeypatch):
    root, original = _events(tmp_path, 1)
    with (root / "events.jsonl").open("ab") as f:
        f.write(b'{"incomplete":')
    _space(monkeypatch)
    out = mod.execute(root, approved_sha=SHA, max_bytes=500)
    assert out["end"] == len(original)
    assert (root / "events.jsonl").read_bytes() == original + b'{"incomplete":'
    with gzip.open(out["archive"], "rb") as z:
        assert z.read() == original


def test_resume_detects_source_overwrite(tmp_path, monkeypatch):
    root, _ = _events(tmp_path, 4)
    _space(monkeypatch)
    first = mod.execute(root, approved_sha=SHA, max_bytes=80)
    active = root / "events.jsonl"
    blob = bytearray(active.read_bytes())
    blob[blob.index(b"BTCUSDT")] = ord("X")
    active.write_bytes(blob)
    with pytest.raises(mod.ArchiveHold, match="ARCHIVED_SOURCE_PREFIX_MUTATED"):
        mod.plan(root, max_bytes=80)
    assert Path(first["archive"]).exists()


def test_resume_detects_archive_corruption(tmp_path, monkeypatch):
    root, _ = _events(tmp_path, 4)
    _space(monkeypatch)
    result = mod.execute(root, approved_sha=SHA, max_bytes=80)
    Path(result["archive"]).write_bytes(b"bad")
    with pytest.raises(mod.ArchiveHold, match="LAST_ARCHIVE_CHECKSUM_MISMATCH"):
        mod.plan(root, max_bytes=80)


def test_low_disk_blocks_execution_without_writes(tmp_path, monkeypatch):
    root, data = _events(tmp_path)
    _space(monkeypatch, gib=125)
    report = mod.plan(root, max_bytes=90)
    assert not report["eligible"]
    assert "DISK_FREE_BELOW_130_GIB" in report["blocked_reasons"]
    with pytest.raises(mod.ArchiveHold, match="PREVIEW_GATE_HOLD"):
        mod.execute(root, approved_sha=SHA, max_bytes=90)
    assert (root / "events.jsonl").read_bytes() == data
    assert not (root / mod.ARCHIVE_DIR).exists()


def test_symlink_and_wrong_manifest_identity_fail_closed(tmp_path, monkeypatch):
    root, _ = _events(tmp_path)
    _space(monkeypatch)
    link_root = tmp_path / "linked"
    link_root.symlink_to(root, target_is_directory=True)
    with pytest.raises(mod.ArchiveHold, match="STATE_ROOT"):
        mod.plan(link_root)
    result = mod.execute(root, approved_sha=SHA, max_bytes=80)
    data = json.loads((root / mod.ARCHIVE_DIR / mod.MANIFEST).read_text())
    data["source_ino"] += 1
    (root / mod.ARCHIVE_DIR / mod.MANIFEST).write_text(json.dumps(data))
    with pytest.raises(mod.ArchiveHold, match="SOURCE_IDENTITY"):
        mod.plan(root)
    assert result["record_count"] >= 1


def test_invalid_json_never_commits_archive_manifest(tmp_path, monkeypatch):
    root, _ = _events(tmp_path, 1)
    (root / "events.jsonl").write_bytes(b'not-json\n')
    _space(monkeypatch)
    with pytest.raises(mod.ArchiveHold, match="INVALID_EVENT_JSON"):
        mod.execute(root, approved_sha=SHA)
    assert not (root / mod.ARCHIVE_DIR / mod.MANIFEST).exists()
    assert not list((root / mod.ARCHIVE_DIR).glob("*.jsonl.gz"))


def test_invalid_sha_is_fail_closed(tmp_path, monkeypatch):
    root, data = _events(tmp_path)
    _space(monkeypatch)
    with pytest.raises(mod.ArchiveHold, match="EXACT_APPROVED_SOURCE_SHA_REQUIRED"):
        mod.execute(root, approved_sha="not-a-sha")
    assert (root / "events.jsonl").read_bytes() == data
    assert not (root / mod.ARCHIVE_DIR).exists()


def test_full_archive_chain_roundtrip_and_unchanged_active_log(tmp_path, monkeypatch):
    root, original = _events(tmp_path, 9)
    _space(monkeypatch)
    original_mtime = (root / "events.jsonl").stat().st_mtime_ns
    first = mod.execute(root, approved_sha=SHA, max_bytes=90)
    second = mod.execute(root, approved_sha=SHA, max_bytes=90)
    result = mod.verify_all(root)
    assert result["verified"] is True
    assert result["verified_segments"] == 2
    assert result["verified_bytes"] == second["end"]
    assert second["start"] == first["end"]
    assert (root / "events.jsonl").read_bytes() == original
    assert (root / "events.jsonl").stat().st_mtime_ns == original_mtime


def test_full_audit_detects_earlier_archive_corruption_not_just_latest(tmp_path, monkeypatch):
    root, _ = _events(tmp_path, 9)
    _space(monkeypatch)
    first = mod.execute(root, approved_sha=SHA, max_bytes=90)
    mod.execute(root, approved_sha=SHA, max_bytes=90)
    archive = Path(first["archive"])
    archive.write_bytes(b"corrupted-earlier-archive")
    # Fast resume integrity check covers latest, but full audit must cover ALL.
    with pytest.raises(mod.ArchiveHold, match="ARCHIVE_CHAIN_COMPRESSED_CHECKSUM"):
        mod.verify_all(root)


def test_full_audit_detects_earlier_source_mutation(tmp_path, monkeypatch):
    root, original = _events(tmp_path, 9)
    _space(monkeypatch)
    mod.execute(root, approved_sha=SHA, max_bytes=90)
    mod.execute(root, approved_sha=SHA, max_bytes=90)
    updated = bytearray(original)
    updated[updated.index(b"BTCUSDT")] = ord("X")
    (root / "events.jsonl").write_bytes(updated)
    with pytest.raises(mod.ArchiveHold, match="ARCHIVED_SOURCE_PREFIX_MUTATED"):
        mod.verify_all(root)


def test_copy_lock_contention_is_fail_closed(tmp_path, monkeypatch):
    import fcntl
    import os
    root, original = _events(tmp_path, 9)
    _space(monkeypatch)
    mod.execute(root, approved_sha=SHA, max_bytes=90)
    lock = root / mod.ARCHIVE_DIR / mod.LOCK
    with lock.open("r+b") as held:
        fcntl.flock(held.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        with pytest.raises(mod.ArchiveHold, match="ARCHIVE_COPY_ALREADY_RUNNING"):
            mod.execute(root, approved_sha=SHA, max_bytes=90)
        fcntl.flock(held.fileno(), fcntl.LOCK_UN)
    assert (root / "events.jsonl").read_bytes() == original
    assert mod.verify_all(root)["verified_segments"] == 1


def test_untracked_orphan_gzip_blocks_future_copy(tmp_path, monkeypatch):
    root, original = _events(tmp_path)
    _space(monkeypatch)
    mod.execute(root, approved_sha=SHA, max_bytes=90)
    orphan = root / mod.ARCHIVE_DIR / "events-9999999999999-9999999999999.jsonl.gz"
    orphan.write_bytes(b"unreviewed")
    with pytest.raises(mod.ArchiveHold, match="UNTRACKED_ARCHIVE"):
        mod.plan(root, max_bytes=90)
    with pytest.raises(mod.ArchiveHold, match="UNTRACKED_ARCHIVE"):
        mod.verify_all(root)
    assert (root / "events.jsonl").read_bytes() == original


def test_full_audit_safe_with_unarchived_appended_events(tmp_path, monkeypatch):
    root, original = _events(tmp_path, 9)
    _space(monkeypatch)
    mod.execute(root, approved_sha=SHA, max_bytes=90)
    with (root / "events.jsonl").open("ab") as f:
        f.write(b'{"symbol":"ETHUSDT","sequence":999}\n')
    audit = mod.verify_all(root)
    assert audit["verified_segments"] == 1
    assert audit["source_size"] > len(original)


def test_unarchived_live_jsonl_verifies_without_writing(tmp_path):
    root, _ = _events(tmp_path, 3)
    before = [(p, p.stat().st_size, p.stat().st_mtime_ns) for p in root.iterdir()]
    result = mod.verify_all(root)
    assert result["verified"] and result["verified_segments"] == 0
    assert not (root / mod.ARCHIVE_DIR).exists()
    assert before == [(p, p.stat().st_size, p.stat().st_mtime_ns) for p in root.iterdir()]
