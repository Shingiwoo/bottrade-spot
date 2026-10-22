#!/usr/bin/env python3
"""Lossless Capital Rotation event-log archive COPY (never rotate active log).

One bounded, independently verified gzip segment per approved invocation.
Dry-run is the default. Production activation remains a separate operator gate.
"""
from __future__ import annotations

import argparse
import fcntl
from datetime import UTC, datetime
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
from typing import Any

MODEL = "SPOT_V4_CR_EVENT_ARCHIVE_COPY_V1"
DEFAULT_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_capital_rotation_v1")
ARCHIVE_DIR = "event_archive_copy_v1"
MANIFEST = "manifest.json"
LOCK = ".copy.lock"
MAX_MANIFEST_SEGMENTS = 10000
MIN_FREE_BYTES = 130 * (1 << 30)
MAX_SOURCE_BYTES = 1 << 40
MAX_LINE_BYTES = 1 << 20
MAX_SEGMENT_BYTES = 256 * (1 << 20)
DEFAULT_SEGMENT_BYTES = 64 * (1 << 20)
SHA_RE = re.compile(r"^[a-f0-9]{40}$")


class ArchiveHold(ValueError):
    pass


def _safe_file(path: Path) -> os.stat_result:
    if path.is_symlink() or not path.is_file():
        raise ArchiveHold("SOURCE_NOT_REGULAR_OR_SYMLINK")
    st = path.stat()
    if not stat.S_ISREG(st.st_mode):
        raise ArchiveHold("SOURCE_NOT_REGULAR_OR_SYMLINK")
    if st.st_size > MAX_SOURCE_BYTES:
        raise ArchiveHold("SOURCE_OVER_HARD_LIMIT")
    return st


def _safe_archive_dir(path: Path) -> None:
    if path.is_symlink() or (path.exists() and not path.is_dir()):
        raise ArchiveHold("ARCHIVE_DIRECTORY_UNTRUSTED")


def _load_manifest(path: Path, source: os.stat_result) -> dict[str, Any]:
    if not path.exists():
        return {
            "model": MODEL, "version": 1, "source_dev": source.st_dev,
            "source_ino": source.st_ino, "next_offset": 0, "segments": [],
        }
    _safe_file(path)
    data = json.loads(path.read_text(encoding="utf-8"))
    if (not isinstance(data, dict) or data.get("model") != MODEL
            or data.get("version") != 1
            or data.get("source_dev") != source.st_dev
            or data.get("source_ino") != source.st_ino):
        raise ArchiveHold("SOURCE_IDENTITY_OR_MANIFEST_INVALID")
    segments = data.get("segments")
    if not isinstance(segments, list) or len(segments) > MAX_MANIFEST_SEGMENTS:
        raise ArchiveHold("MANIFEST_SEGMENTS_INVALID")
    cursor = 0
    for seg in segments:
        if (not isinstance(seg, dict)
                or not isinstance(seg.get("start"), int)
                or not isinstance(seg.get("end"), int)
                or seg["start"] != cursor or seg["end"] <= cursor
                or not isinstance(seg.get("sha256"), str)
                or not re.fullmatch(r"[a-f0-9]{64}", seg["sha256"])
                or not isinstance(seg.get("archive_sha256"), str)
                or not re.fullmatch(r"[a-f0-9]{64}", seg["archive_sha256"])
                or not isinstance(seg.get("records"), int) or seg["records"] < 1):
            raise ArchiveHold("MANIFEST_CHAIN_INVALID")
        cursor = seg["end"]
    if data.get("next_offset") != cursor or cursor > source.st_size:
        raise ArchiveHold("MANIFEST_CURSOR_INVALID")
    return data


def _segment_name(start: int, end: int) -> str:
    return f"events-{start:013d}-{end:013d}.jsonl.gz"


def _verify_last(root: Path, manifest: dict[str, Any], source: Path) -> None:
    if not manifest["segments"]:
        return
    last = manifest["segments"][-1]
    archive = root / _segment_name(last["start"], last["end"])
    _safe_file(archive)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != last["archive_sha256"]:
        raise ArchiveHold("LAST_ARCHIVE_CHECKSUM_MISMATCH")
    current = hashlib.sha256()
    with source.open("rb") as f:
        f.seek(last["start"])
        remaining = last["end"] - last["start"]
        while remaining:
            part = f.read(min(1 << 20, remaining))
            if not part:
                raise ArchiveHold("SOURCE_TRUNCATED_AFTER_ARCHIVING")
            current.update(part)
            remaining -= len(part)
    if current.hexdigest() != last["sha256"]:
        raise ArchiveHold("ARCHIVED_SOURCE_PREFIX_MUTATED")


def _verify_inventory(folder: Path, manifest: dict[str, Any]) -> None:
    """Refuse stray copies left by a crash instead of silently skipping them."""
    expected = {_segment_name(x["start"], x["end"]) for x in manifest["segments"]}
    for item in folder.iterdir():
        if item.name in {MANIFEST, LOCK}:
            continue
        if (item.name.endswith(".jsonl.gz") and item.name not in expected
                or item.name.endswith(".tmp")):
            raise ArchiveHold("UNTRACKED_ARCHIVE_REQUIRES_OPERATOR_REVIEW")


def _sha256_range(source: Path, start: int, end: int) -> str:
    digest = hashlib.sha256()
    with source.open("rb") as stream:
        stream.seek(start)
        remaining = end - start
        while remaining:
            blob = stream.read(min(1 << 20, remaining))
            if not blob:
                raise ArchiveHold("SOURCE_TRUNCATED_AFTER_ARCHIVING")
            digest.update(blob)
            remaining -= len(blob)
    return digest.hexdigest()


def verify_all(root: Path) -> dict[str, Any]:
    """Read-only audit of every completed archive and original source range."""
    if root.is_symlink() or not root.is_dir():
        raise ArchiveHold("STATE_ROOT_NOT_REGULAR_DIRECTORY")
    source = root / "events.jsonl"
    original = _safe_file(source)
    folder = root / ARCHIVE_DIR
    _safe_archive_dir(folder)
    manifest = _load_manifest(folder / MANIFEST, original)
    if folder.exists():
        _verify_inventory(folder, manifest)
    count = 0
    for entry in manifest["segments"]:
        archive = folder / _segment_name(entry["start"], entry["end"])
        _safe_file(archive)
        digest = hashlib.sha256()
        with archive.open("rb") as raw:
            while True:
                blob = raw.read(1 << 20)
                if not blob:
                    break
                digest.update(blob)
        if digest.hexdigest() != entry["archive_sha256"]:
            raise ArchiveHold("ARCHIVE_CHAIN_COMPRESSED_CHECKSUM_MISMATCH")
        decoded = hashlib.sha256()
        decoded_bytes = 0
        try:
            with gzip.open(archive, "rb") as compressed:
                while True:
                    blob = compressed.read(1 << 20)
                    if not blob:
                        break
                    decoded.update(blob)
                    decoded_bytes += len(blob)
        except (OSError, EOFError, ValueError) as exc:
            raise ArchiveHold("ARCHIVE_CHAIN_DECOMPRESSION_INVALID") from exc
        if (decoded_bytes != entry["end"] - entry["start"]
                or decoded.hexdigest() != entry["sha256"]):
            raise ArchiveHold("ARCHIVE_CHAIN_DECOMPRESSED_CHECKSUM_MISMATCH")
        if _sha256_range(source, entry["start"], entry["end"]) != entry["sha256"]:
            raise ArchiveHold("ARCHIVED_SOURCE_PREFIX_MUTATED")
        count += 1
    final = _safe_file(source)
    if (final.st_dev != original.st_dev or final.st_ino != original.st_ino
            or final.st_size < manifest["next_offset"]):
        raise ArchiveHold("SOURCE_REPLACED_DURING_FULL_AUDIT")
    return {
        "model": MODEL, "mode": "READ_ONLY_FULL_CHAIN_AUDIT",
        "verified_segments": count, "verified_bytes": manifest["next_offset"],
        "source_size": final.st_size, "verified": True,
        "trading_authority": "NONE",
    }


def _bounded_end(source: Path, start: int, size: int, limit: int) -> int:
    """Stop at the last complete LF before the bounded limit."""
    max_end = min(size, start + limit)
    if max_end <= start:
        return start
    # Find final newline in the last 1 MiB, without loading a whole segment.
    with source.open("rb") as file:
        lower = max(start, max_end - MAX_LINE_BYTES)
        file.seek(lower)
        last_part = file.read(max_end - lower)
    index = last_part.rfind(b"\n")
    if index < 0:
        raise ArchiveHold("NO_BOUNDED_COMPLETE_JSONL_RECORD")
    return lower + index + 1


def plan(root: Path, *, max_bytes: int = DEFAULT_SEGMENT_BYTES,
         available_bytes: int | None = None) -> dict[str, Any]:
    if not 1 <= max_bytes <= MAX_SEGMENT_BYTES:
        raise ValueError("SEGMENT_BYTES_OUT_OF_BOUNDS")
    if root.is_symlink() or not root.is_dir():
        raise ArchiveHold("STATE_ROOT_NOT_REGULAR_DIRECTORY")
    source = root / "events.jsonl"
    st = _safe_file(source)
    archives = root / ARCHIVE_DIR
    _safe_archive_dir(archives)
    manifest = _load_manifest(archives / MANIFEST, st)
    if archives.exists():
        _verify_inventory(archives, manifest)
        _verify_last(archives, manifest, source)
    free = available_bytes if available_bytes is not None else shutil.disk_usage(root).free
    if free < 0:
        raise ValueError("FREE_DISK_INVALID")
    start = manifest["next_offset"]
    end = _bounded_end(source, start, st.st_size, max_bytes)
    blocking: list[str] = []
    if free < MIN_FREE_BYTES:
        blocking.append("DISK_FREE_BELOW_130_GIB")
    if start == end:
        blocking.append("NO_COMPLETE_UNARCHIVED_EVENT")
    if archives.exists() and (archives / _segment_name(start, end)).exists():
        blocking.append("TARGET_ALREADY_EXISTS_REVIEW_REQUIRED")
    return {
        "model": MODEL, "mode": "COPY_ONLY_NO_ACTIVE_LOG_MUTATION",
        "root": str(root), "source": str(source),
        "source_dev": st.st_dev, "source_ino": st.st_ino,
        "source_size": st.st_size, "start": start, "end": end,
        "archive_name": _segment_name(start, end) if end > start else None,
        "segments_completed": len(manifest["segments"]),
        "available_gib": round(free / (1 << 30), 3),
        "eligible": not blocking, "blocked_reasons": blocking,
        "active_log_rotate": False, "active_log_truncate": False,
        "reclaim_disk_bytes": 0,
        "approved_sha_role": "AUDIT_LABEL_ONLY_EXTERNAL_TRUST_REQUIRED",
        "trading_authority": "NONE",
    }


def _sync_dir(path: Path) -> None:
    fd = os.open(str(path), os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _write_manifest_atomic(path: Path, body: dict[str, Any]) -> None:
    tmp = path.with_name(f".{MANIFEST}.{os.getpid()}.tmp")
    fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(body, f, sort_keys=True, indent=2)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)
    _sync_dir(path.parent)


def _stream_segment(source: Path, start: int, end: int, output: Path) -> dict[str, Any]:
    digest = hashlib.sha256()
    records = 0
    limit = end - start
    fd = os.open(str(output), os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with source.open("rb") as src, os.fdopen(fd, "wb") as raw:
        src.seek(start)
        with gzip.GzipFile(fileobj=raw, mode="wb", compresslevel=6, mtime=0) as zipped:
            while limit:
                line = src.readline(min(MAX_LINE_BYTES + 1, limit))
                if not line or len(line) > MAX_LINE_BYTES or not line.endswith(b"\n"):
                    raise ArchiveHold("INVALID_OR_OVERSIZED_JSONL_EVENT")
                try:
                    record = json.loads(line)
                except (ValueError, UnicodeDecodeError) as exc:
                    raise ArchiveHold("INVALID_EVENT_JSON") from exc
                if not isinstance(record, dict):
                    raise ArchiveHold("EVENT_OBJECT_REQUIRED")
                digest.update(line)
                zipped.write(line)
                limit -= len(line)
                records += 1
        raw.flush()
        os.fsync(raw.fileno())
    if records < 1:
        raise ArchiveHold("NO_EVENTS_ARCHIVED")
    # Round-trip the compressed artifact and compare source bytes/hash.
    roundtrip = hashlib.sha256()
    total = 0
    with gzip.open(output, "rb") as zipped:
        while True:
            chunk = zipped.read(1 << 20)
            if not chunk:
                break
            roundtrip.update(chunk)
            total += len(chunk)
    if roundtrip.hexdigest() != digest.hexdigest() or total != end - start:
        raise ArchiveHold("ARCHIVE_ROUNDTRIP_MISMATCH")
    return {
        "start": start, "end": end, "records": records,
        "sha256": digest.hexdigest(),
        "archive_sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
    }


def _execute_unlocked(root: Path, *, approved_sha: str, max_bytes: int = DEFAULT_SEGMENT_BYTES) -> dict[str, Any]:
    """Copy a verifiable segment; does not touch the active append-only file."""
    if not SHA_RE.fullmatch(approved_sha):
        raise ArchiveHold("EXACT_APPROVED_SOURCE_SHA_REQUIRED")
    # The SHA is an operator/audit identifier, NOT proof that this checkout
    # is trusted. Release authorization and source verification are external.
    before = plan(root, max_bytes=max_bytes)
    if not before["eligible"]:
        raise ArchiveHold("PREVIEW_GATE_HOLD:" + ",".join(before["blocked_reasons"]))
    dest = root / ARCHIVE_DIR
    _safe_archive_dir(dest)
    if not dest.exists():
        dest.mkdir(mode=0o700)
        _sync_dir(root)
    st = _safe_file(root / "events.jsonl")
    manifest_file = dest / MANIFEST
    manifest = _load_manifest(manifest_file, st)
    _verify_last(dest, manifest, root / "events.jsonl")
    if (manifest["next_offset"] != before["start"]
            or st.st_ino != before["source_ino"] or st.st_dev != before["source_dev"]):
        raise ArchiveHold("SOURCE_CHANGED_DURING_PREFLIGHT")
    filename = before["archive_name"]
    target = dest / filename
    temp = dest / f".{filename}.{os.getpid()}.tmp"
    if target.exists() or temp.exists():
        raise ArchiveHold("ARCHIVE_TARGET_CONFLICT")
    try:
        record = _stream_segment(root / "events.jsonl", before["start"], before["end"], temp)
        latest = _safe_file(root / "events.jsonl")
        if (latest.st_dev != st.st_dev or latest.st_ino != st.st_ino
                or latest.st_size < before["end"]):
            raise ArchiveHold("SOURCE_REPLACED_OR_TRUNCATED_DURING_COPY")
        # Re-read the segment; detect writers modifying old bytes (not append).
        current = hashlib.sha256()
        with (root / "events.jsonl").open("rb") as f:
            f.seek(before["start"])
            remain = before["end"] - before["start"]
            while remain:
                piece = f.read(min(1 << 20, remain))
                if not piece:
                    raise ArchiveHold("SOURCE_CHANGED_DURING_COPY")
                current.update(piece)
                remain -= len(piece)
        if current.hexdigest() != record["sha256"]:
            raise ArchiveHold("SOURCE_CHANGED_DURING_COPY")
        # Never overwrite an existing archive; no delete/truncate of source.
        os.link(temp, target, follow_symlinks=False)
        temp.unlink()
        _sync_dir(dest)
        manifest["segments"].append(record)
        manifest["next_offset"] = record["end"]
        manifest["last_approved_source_sha"] = approved_sha
        manifest["last_written_utc"] = datetime.now(UTC).isoformat()
        _write_manifest_atomic(manifest_file, manifest)
        return {**before, "archive": str(target), "record_count": record["records"],
                "source_sha256": record["sha256"], "archive_sha256": record["archive_sha256"],
                "complete": True}
    finally:
        if temp.exists():
            temp.unlink()


def execute(root: Path, *, approved_sha: str,
            max_bytes: int = DEFAULT_SEGMENT_BYTES) -> dict[str, Any]:
    """Allow one archive copy at a time; revalidate after taking the lock."""
    if not SHA_RE.fullmatch(approved_sha):
        raise ArchiveHold("EXACT_APPROVED_SOURCE_SHA_REQUIRED")
    preview = plan(root, max_bytes=max_bytes)
    if not preview["eligible"]:
        raise ArchiveHold("PREVIEW_GATE_HOLD:" + ",".join(preview["blocked_reasons"]))
    folder = root / ARCHIVE_DIR
    _safe_archive_dir(folder)
    if not folder.exists():
        folder.mkdir(mode=0o700)
        _sync_dir(root)
    lock = folder / LOCK
    fd = os.open(str(lock), os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "r+b") as handle:
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ArchiveHold("ARCHIVE_COPY_ALREADY_RUNNING") from exc
        return _execute_unlocked(root, approved_sha=approved_sha, max_bytes=max_bytes)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--max-segment-mib", type=int, default=64)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--verify-all", action="store_true", help="Read-only audit every archived segment")
    parser.add_argument("--ack-copy-only", action="store_true")
    parser.add_argument("--approved-source-sha")
    args = parser.parse_args()
    size = args.max_segment_mib * (1 << 20)
    if args.execute and args.verify_all:
        raise SystemExit("EXECUTE_AND_VERIFY_ALL_MUTUALLY_EXCLUSIVE")
    if args.verify_all:
        result = verify_all(args.state_root)
    elif args.execute:
        if not args.ack_copy_only or not args.approved_source_sha:
            raise SystemExit("EXECUTION_REFUSED_ACK_AND_SHA_REQUIRED")
        result = execute(args.state_root, approved_sha=args.approved_source_sha,
                         max_bytes=size)
    else:
        result = plan(args.state_root, max_bytes=size)
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
