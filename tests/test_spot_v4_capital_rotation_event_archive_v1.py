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
