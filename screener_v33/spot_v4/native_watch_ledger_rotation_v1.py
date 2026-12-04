"""Native Pattern/Lane source-owner ledger rotation. No trading authority.

All operations must occur under the existing Opportunity owner flock. Archive
segments are immutable same-directory hardlinks, fsynced before the active file
is atomically replaced. Appends extend the active segment in place and are
fsynced; a failed append is rolled back to its previous length. The only
truncation permitted is dropping an unterminated trailing record (bytes after
the last newline), which is recorded and can never be a signed receipt. No
delete or chmod of existing receipts, and no truncation of an inode that is
also published as a sealed archive.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import struct
import sys
import tempfile
from typing import Mapping

from screener_v33.spot_v4.native_watch_ledger_limits_v1 import (
    MAX_BYTES,
    MAX_SEGMENTS,
)

MODEL = "SPOT_V4_NATIVE_WATCH_LEDGER_SEGMENTS_V1"
ACTIVE = "native_pattern_lane_watch_receipts.jsonl"
PREFIX = "native_pattern_lane_watch_receipts.part-"
SUFFIX = ".jsonl"
_TAIL_SCAN_CHUNK = 65536
META_DIR = "native_ledger_meta"
MANIFEST = "segment_manifest.json"
INDEX = "receipt_index.sqlite3"
MANIFEST_MODEL = "SPOT_V4_NATIVE_WATCH_LEDGER_MANIFEST_V1"
MANIFEST_SCHEMA = 1
MAX_MANIFEST_BYTES = 2_000_000
LAST_TAIL_REPAIR = None
LAST_MANIFEST_REBUILD = None
_PATTERN = re.compile(r"^native_pattern_lane_watch_receipts\.part-([0-9]{6})\.jsonl$")


def _digest(body):
    return hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")).hexdigest()


_POSIX_ACL_XATTR_VERSION = 0x0002
_ACL_USER_OBJ = 0x01
_ACL_USER = 0x02
_ACL_GROUP_OBJ = 0x04
_ACL_GROUP = 0x08
_ACL_MASK = 0x10
_ACL_OTHER = 0x20


def _named_readonly_acl(path: Path) -> bool:
    """Accept operator-approved named-user read-only observability, nothing wider."""
    try:
        raw = os.getxattr(path, "system.posix_acl_access", follow_symlinks=False)
    except (AttributeError, OSError):
        return False
    if len(raw) < 4 or (len(raw) - 4) % 8:
        return False
    if struct.unpack_from("<I", raw, 0)[0] != _POSIX_ACL_XATTR_VERSION:
        return False

    fixed = {}
    named_users = 0
    for offset in range(4, len(raw), 8):
        tag, perm, ident = struct.unpack_from("<HHI", raw, offset)
        if tag in (_ACL_USER_OBJ, _ACL_GROUP_OBJ, _ACL_MASK, _ACL_OTHER):
            if tag in fixed:
                return False
            fixed[tag] = perm
            continue
        if tag == _ACL_USER:
            if ident == 0xFFFFFFFF or perm != 0o4:
                return False
            named_users += 1
            continue
        # Named groups or unknown ACL tags are broader than this ledger permits.
        if tag == _ACL_GROUP:
            return False
        return False

    return (
        named_users >= 1
        and fixed.get(_ACL_USER_OBJ) == 0o6
        and fixed.get(_ACL_GROUP_OBJ) == 0o0
        and fixed.get(_ACL_MASK) == 0o4
        and fixed.get(_ACL_OTHER) == 0o0
    )


def _regular_sized(path: Path, cap: int):
    meta = path.lstat()
    if not stat.S_ISREG(meta.st_mode) or stat.S_ISLNK(meta.st_mode):
        raise ValueError("NATIVE_LEDGER_UNTRUSTED_FILE")
    if meta.st_size > cap:
        raise ValueError("NATIVE_LEDGER_SIZE_OVER_CAP")
    mode = stat.S_IMODE(meta.st_mode)
    if mode != 0o600 and not (mode == 0o640 and _named_readonly_acl(path)):
        raise ValueError("NATIVE_LEDGER_PRIVATE_MODE_REQUIRED")
    return meta


def _regular(path: Path):
    return _regular_sized(path, MAX_BYTES)


def _directory(root: Path):
    if root.is_symlink() or not root.is_dir():
        raise ValueError("NATIVE_LEDGER_UNTRUSTED_ROOT")
    return root


def _segments(root: Path):
    indexed = {}
    for path in root.iterdir():
        if not path.name.startswith(PREFIX):
            continue
        match = _PATTERN.fullmatch(path.name)
        if match is None:
            raise ValueError("NATIVE_LEDGER_UNRECOGNIZED_ARCHIVE_PATH")
        number = int(match.group(1))
        if number < 1 or number > MAX_SEGMENTS or number in indexed:
            raise ValueError("NATIVE_LEDGER_ARCHIVE_INDEX_INVALID")
        _regular(path)
        indexed[number] = path
    if sorted(indexed) != list(range(1, len(indexed) + 1)):
        raise ValueError("NATIVE_LEDGER_ARCHIVE_SEQUENCE_BROKEN")
    return [indexed[i] for i in sorted(indexed)]


def _decode_receipt(raw: bytes) -> str:
    """Return the verified signature of one JSONL receipt line."""
    if not raw.strip():
        raise ValueError("NATIVE_LEDGER_EMPTY_LINE")
    try:
        row = json.loads(raw)
        if not isinstance(row, dict):
            raise ValueError("NATIVE_LEDGER_ROW_NOT_MAPPING")
        signature = row.get("receipt_id")
        body = dict(row)
        body.pop("receipt_id", None)
        if (not isinstance(signature, str) or len(signature) != 64
                or _digest(body) != signature):
            raise ValueError("NATIVE_LEDGER_RECEIPT_HASH_MISMATCH")
    except (UnicodeError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise ValueError("NATIVE_LEDGER_UNVERIFIED_RECEIPT") from exc
    return signature


def _read_records(path: Path, seen: set[str]):
    meta = _regular(path)
    with path.open("rb") as stream:
        contents = stream.read(MAX_BYTES + 1)
    if len(contents) != meta.st_size or (contents and not contents.endswith(b"\n")):
        raise ValueError("NATIVE_LEDGER_INCOMPLETE_RECORD_OR_RACE")
    count = 0
    for raw in contents.splitlines():
        signature = _decode_receipt(raw)
        if signature in seen:
            raise ValueError("NATIVE_LEDGER_DUPLICATE_ACROSS_SEGMENTS")
        seen.add(signature)
        count += 1
    return count


def load_receipt_ids(root: Path):
    """Verify entire bounded archive history and active receipt ledger.

    A power loss between hard-link and active atomic replace leaves the same
    inode in two names; this is a recoverable PENDING_SPLIT, not duplicate data.
    """
    root = _directory(Path(root))
    archive_paths = _segments(root)
    active = root / ACTIVE
    if not active.exists():
        if active.is_symlink() or archive_paths:
            raise ValueError("NATIVE_LEDGER_MISSING_ACTIVE_WITH_ARCHIVES")
        return set(), {"archive_count": 0, "active_count": 0, "pending_split": False}
    _regular(active)
    seen = set()
    archived_count = sum(_read_records(segment, seen) for segment in archive_paths)
    pending = bool(archive_paths and os.path.samefile(active, archive_paths[-1]))
    if pending:
        # If different archive segments have alias inodes, fail closed.
        active_count = 0
    else:
        active_count = _read_records(active, seen)
    for item in archive_paths[:-1]:
        if os.path.samefile(active, item):
            raise ValueError("NATIVE_LEDGER_NONLAST_ARCHIVE_ALIAS")
    return seen, {
        "archive_count": len(archive_paths),
        "archived_count": archived_count,
        "active_count": active_count,
        "pending_split": pending,
    }


def _utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z")


def _manifest_dir(root: Path) -> Path:
    return root / META_DIR


def _manifest_path(root: Path) -> Path:
    return _manifest_dir(root) / MANIFEST


def _index_path(root: Path) -> Path:
    return _manifest_dir(root) / INDEX


def _write_all(fd: int, payload: bytes):
    offset = 0
    while offset < len(payload):
        written = os.write(fd, payload[offset:])
        if written <= 0:
            raise OSError("NATIVE_LEDGER_APPEND_SHORT_WRITE")
        offset += written


def _atomic_write_json(path: Path, document):
    directory = path.parent
    directory.mkdir(mode=0o700, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=".tmp-native-ledger-", dir=directory)
    try:
        os.fchmod(fd, 0o600)
        _write_all(fd, json.dumps(
            document, sort_keys=True, separators=(",", ":"), allow_nan=False,
        ).encode("utf-8"))
        os.fsync(fd)
        os.close(fd)
        fd = -1
        os.replace(temp, path)
        _fsync_directory(directory)
    finally:
        if fd >= 0:
            os.close(fd)
        if os.path.lexists(temp):
            os.unlink(temp)


def _verify_segment(path: Path) -> dict:
    """Fully verify a segment once, at the moment it becomes immutable."""
    meta = _regular(path)
    with path.open("rb") as stream:
        contents = stream.read(MAX_BYTES + 1)
    if len(contents) != meta.st_size or (contents and not contents.endswith(b"\n")):
        raise ValueError("NATIVE_LEDGER_INCOMPLETE_RECORD_OR_RACE")
    count = 0
    first = last = None
    for raw in contents.splitlines():
        signature = _decode_receipt(raw)
        first = first or signature
        last = signature
        count += 1
    return {
        "record_count": count,
        "size_bytes": len(contents),
        "sha256": hashlib.sha256(contents).hexdigest(),
        "first_receipt_id": first,
        "last_receipt_id": last,
    }


def _seal_entry(path: Path, number: int, previous_sha: str) -> dict:
    info = _verify_segment(path)
    meta = _regular(path)
    return dict(
        {"segment_id": f"{number:06d}"},
        **info,
        previous_segment_sha256=previous_sha,
        inode=meta.st_ino,
        mtime_ns=meta.st_mtime_ns,
        sealed_at=_utc_now(),
    )


def _manifest_document(entries: list) -> dict:
    return {
        "model": MANIFEST_MODEL,
        "schema_version": MANIFEST_SCHEMA,
        "segments": entries,
    }


def _note_manifest_rebuild(root: Path, sealed: int):
    global LAST_MANIFEST_REBUILD
    LAST_MANIFEST_REBUILD = {
        "event": "NATIVE_LEDGER_MANIFEST_REBUILT",
        "path": str(_manifest_path(root)),
        "sealed_segments": sealed,
    }
    print(json.dumps(LAST_MANIFEST_REBUILD, sort_keys=True), file=sys.stderr)


def _note_manifest_extension(root: Path, sealed: int, extended: int):
    global LAST_MANIFEST_REBUILD
    LAST_MANIFEST_REBUILD = {
        "event": "NATIVE_LEDGER_MANIFEST_EXTENDED",
        "path": str(_manifest_path(root)),
        "sealed_segments": sealed,
        "extended_segments": extended,
    }
    print(json.dumps(LAST_MANIFEST_REBUILD, sort_keys=True), file=sys.stderr)


def _seal_missing_manifest(root: Path, segments: list) -> dict:
    entries = []
    previous = ""
    for number, segment in enumerate(segments, 1):
        entry = _seal_entry(segment, number, previous)
        entries.append(entry)
        previous = entry["sha256"]
    document = _manifest_document(entries)
    document["rebuilt_at"] = _utc_now()
    _atomic_write_json(_manifest_path(root), document)
    _note_manifest_rebuild(root, len(entries))
    return document


def load_segment_manifest(root: Path, segments: list | None = None) -> dict:
    """Return the sealed-segment manifest, validating stat and hash chain.

    A missing manifest is rebuilt once from the authoritative ledger and
    recorded. A manifest that is longer than the segment list, or whose stored
    entries disagree with the segments, fails closed. A manifest that is only
    shorter is extended after fully verifying the unknown tail, because the
    independent rollback writer seals segments without touching this metadata.
    """
    root = _directory(Path(root))
    if segments is None:
        segments = _segments(root)
    if not segments:
        return _manifest_document([])
    path = _manifest_path(root)
    if not path.exists():
        return _seal_missing_manifest(root, segments)
    _regular_sized(path, MAX_MANIFEST_BYTES)
    try:
        document = json.loads(path.read_bytes())
    except (OSError, UnicodeError, ValueError) as exc:
        raise ValueError("NATIVE_LEDGER_MANIFEST_UNVERIFIED") from exc
    if (not isinstance(document, dict)
            or document.get("model") != MANIFEST_MODEL
            or document.get("schema_version") != MANIFEST_SCHEMA
            or not isinstance(document.get("segments"), list)):
        raise ValueError("NATIVE_LEDGER_MANIFEST_UNVERIFIED")
    entries = document["segments"]
    # A manifest with *more* entries than segments means a sealed segment was
    # deleted; that always fails closed. A *shorter* manifest means another
    # writer sealed a segment without updating it (the independent rollback
    # path does exactly that), so the tail is verified and appended below.
    if len(entries) > len(segments):
        raise ValueError("NATIVE_LEDGER_MANIFEST_MISMATCH")
    previous = ""
    for number, (entry, segment) in enumerate(zip(entries, segments), 1):
        if (not isinstance(entry, dict)
                or entry.get("segment_id") != f"{number:06d}"
                or entry.get("previous_segment_sha256") != previous):
            raise ValueError("NATIVE_LEDGER_MANIFEST_MISMATCH")
        meta = _regular(segment)
        if (entry.get("size_bytes") != meta.st_size
                or entry.get("inode") != meta.st_ino
                or entry.get("mtime_ns") != meta.st_mtime_ns):
            raise ValueError("NATIVE_LEDGER_SEGMENT_STAT_MISMATCH")
        previous = entry.get("sha256")
    if len(entries) < len(segments):
        # Only the unknown tail is verified in full; the entries that were
        # already sealed stay pinned to their recorded stat and hash, so a short
        # manifest can never rewrite earlier history. The external anchor is
        # what notices that the chain grew without an explicit advance.
        first_unknown = len(entries) + 1
        for number in range(first_unknown, len(segments) + 1):
            entry = _seal_entry(segments[number - 1], number, previous)
            entries.append(entry)
            previous = entry["sha256"]
        document = _manifest_document(entries)
        _atomic_write_json(path, document)
        _note_manifest_extension(root, len(entries), len(segments) - first_unknown + 1)
    return document


def _seal_segment(root: Path, segment: Path, number: int, manifest: dict) -> dict:
    entries = list(manifest["segments"])
    previous = entries[-1]["sha256"] if entries else ""
    entry = _seal_entry(segment, number, previous)
    entries.append(entry)
    _atomic_write_json(_manifest_path(root), _manifest_document(entries))
    return _manifest_document(entries)


def _fsync_directory(root: Path):
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _new_empty_active(root: Path):
    active = root / ACTIVE
    fd, temp = tempfile.mkstemp(prefix=".native_watch_rotation-", dir=root)
    try:
        os.fchmod(fd, 0o600)
        os.fsync(fd)
        os.close(fd)
        fd = -1
        os.replace(temp, active)
        _fsync_directory(root)
    finally:
        if fd >= 0:
            os.close(fd)
        if os.path.exists(temp):
            os.unlink(temp)


def _rotate_or_finish(root: Path, metadata: dict, manifest: dict | None = None):
    active = root / ACTIVE
    count = metadata["archive_count"]
    if metadata["pending_split"]:
        # Same validated inode is already durably linked to the newest archive.
        if count < 1 or not os.path.samefile(active, root / f"{PREFIX}{count:06d}{SUFFIX}"):
            raise ValueError("NATIVE_LEDGER_PENDING_SPLIT_TAMPERED")
        _new_empty_active(root)
        return manifest
    if count >= MAX_SEGMENTS:
        raise ValueError("NATIVE_LEDGER_ARCHIVE_SEGMENT_LIMIT")
    size = _regular(active).st_size
    if size == 0:
        raise ValueError("NATIVE_LEDGER_CANNOT_ROTATE_EMPTY_ACTIVE")
    archive = root / f"{PREFIX}{count + 1:06d}{SUFFIX}"
    if archive.exists() or archive.is_symlink():
        raise ValueError("NATIVE_LEDGER_ARCHIVE_PATH_ALREADY_EXISTS")
    os.link(active, archive, follow_symlinks=False)
    _fsync_directory(root)
    sealed = manifest if manifest is not None else load_segment_manifest(root)
    sealed = _seal_segment(root, archive, count + 1, sealed)
    _new_empty_active(root)
    return sealed


def _last_record_boundary(fd: int, size: int) -> int:
    """Offset just past the final newline, scanning back at most one record."""
    position = size
    scanned = 0
    while position > 0 and scanned < MAX_BYTES:
        step = min(_TAIL_SCAN_CHUNK, position)
        position -= step
        scanned += step
        os.lseek(fd, position, os.SEEK_SET)
        chunk = os.read(fd, step)
        if len(chunk) != step:
            raise ValueError("NATIVE_LEDGER_INCOMPLETE_RECORD_OR_RACE")
        cut = chunk.rfind(b"\n")
        if cut >= 0:
            return position + cut + 1
    raise ValueError("NATIVE_LEDGER_INCOMPLETE_RECORD_OR_RACE")


def _note_tail_repair(active: Path, trimmed: int):
    global LAST_TAIL_REPAIR
    LAST_TAIL_REPAIR = {
        "event": "NATIVE_LEDGER_TAIL_REPAIR",
        "path": str(active),
        "trimmed_bytes": trimmed,
    }
    print(json.dumps(LAST_TAIL_REPAIR, sort_keys=True), file=sys.stderr)


def _repair_torn_tail(active: Path) -> int:
    """Drop only an unterminated trailing record left by a failed append.

    Every committed receipt ends in a newline, so bytes after the final
    newline can never be part of a durable signed receipt. The repair is
    bounded to one record, runs under the owner flock, and is recorded.
    """
    original = _regular(active)
    fd = os.open(active, os.O_RDWR | os.O_NOFOLLOW)
    try:
        live = os.fstat(fd)
        if live.st_ino != original.st_ino or live.st_size != original.st_size:
            raise ValueError("NATIVE_LEDGER_ACTIVE_REPLACED_WHILE_STAGING")
        if live.st_size == 0:
            return 0
        os.lseek(fd, live.st_size - 1, os.SEEK_SET)
        if os.read(fd, 1) == b"\n":
            return 0
        keep = _last_record_boundary(fd, live.st_size)
        trimmed = live.st_size - keep
        if trimmed > MAX_BYTES:
            raise ValueError("NATIVE_LEDGER_INCOMPLETE_RECORD_OR_RACE")
        for sibling in active.parent.iterdir():
            if sibling.name.startswith(PREFIX) and os.path.samefile(active, sibling):
                raise ValueError("NATIVE_LEDGER_INCOMPLETE_RECORD_OR_RACE")
        os.ftruncate(fd, keep)
        os.fsync(fd)
        _note_tail_repair(active, trimmed)
        return trimmed
    finally:
        os.close(fd)


def _restore_size(fd: int, size: int) -> bool:
    """Best-effort rollback of a failed append, keeping the tail repairable."""
    try:
        os.ftruncate(fd, size)
    except OSError:
        return False
    try:
        os.fsync(fd)
    except OSError:
        pass
    return True


def _append_active(root: Path, payload: bytes):
    """Append to the active segment in place instead of rewriting it.

    An OSError(ENOSPC), partial write or failed fsync must never leave a torn
    JSONL line in the authoritative active path: the append is rolled back to
    its previous length, and anything a crash still leaves behind is trimmed by
    the bounded tail repair on the next append. The existing owner holds its
    established exclusive flock. Archival segments are never rewritten.
    """
    active = root / ACTIVE
    original = _regular(active)
    if original.st_size + len(payload) > MAX_BYTES:
        raise ValueError("NATIVE_LEDGER_APPEND_CAP_RACE")
    fd = os.open(active, os.O_RDWR | os.O_APPEND | os.O_NOFOLLOW)
    try:
        live = os.fstat(fd)
        if live.st_ino != original.st_ino or live.st_size != original.st_size:
            raise ValueError("NATIVE_LEDGER_ACTIVE_REPLACED_WHILE_STAGING")
        try:
            _write_all(fd, payload)
            if os.fstat(fd).st_size != original.st_size + len(payload):
                raise OSError("NATIVE_LEDGER_APPEND_SIZE_MISMATCH")
            os.fsync(fd)
        except OSError:
            _restore_size(fd, original.st_size)
            raise
    finally:
        os.close(fd)


def _iter_record_rows(path: Path):
    """Yield (receipt_id, end_byte_offset) without re-serialising receipts."""
    meta = _regular(path)
    with path.open("rb") as stream:
        contents = stream.read(MAX_BYTES + 1)
    if len(contents) != meta.st_size or (contents and not contents.endswith(b"\n")):
        raise ValueError("NATIVE_LEDGER_INCOMPLETE_RECORD_OR_RACE")
    offset = 0
    for raw in contents.splitlines():
        offset += len(raw) + 1
        yield _decode_receipt(raw), offset


def _open_index(root: Path):
    path = _index_path(root)
    path.parent.mkdir(mode=0o700, exist_ok=True)
    connection = sqlite3.connect(path, timeout=30)
    try:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS receipts("
            "receipt_id TEXT PRIMARY KEY, segment_id TEXT NOT NULL, "
            "byte_offset INTEGER) WITHOUT ROWID")
        connection.execute(
            "CREATE TABLE IF NOT EXISTS state("
            "key TEXT PRIMARY KEY, value TEXT) WITHOUT ROWID")
        connection.commit()
        os.chmod(path, 0o600)
    except (sqlite3.Error, OSError):
        connection.close()
        raise
    return connection


def _index_state(connection, key: str) -> str | None:
    row = connection.execute("SELECT value FROM state WHERE key=?", (key,)).fetchone()
    return row[0] if row else None


def _set_index_state(connection, key: str, value: str):
    connection.execute(
        "INSERT OR REPLACE INTO state(key, value) VALUES(?,?)", (key, value))


def _sealed_shape(segments: list, manifest: dict) -> str:
    entries = manifest["segments"]
    total = sum(entry["record_count"] for entry in entries)
    last = entries[-1]["last_receipt_id"] if entries else ""
    return f"{len(segments)}:{total}:{last}"


def _reconcile_index(connection, segments: list, manifest: dict):
    """Keep the derived id index aligned with the sealed segments only.

    The index is a cache: if it is missing, stale or inconsistent it is rebuilt
    from the authoritative ledger instead of failing closed.
    """
    shape = _sealed_shape(segments, manifest)
    count = connection.execute("SELECT COUNT(*) FROM receipts").fetchone()[0]
    expected = sum(entry["record_count"] for entry in manifest["segments"])
    if _index_state(connection, "sealed_shape") == shape and count == expected:
        return
    connection.execute("DELETE FROM receipts")
    for number, segment in enumerate(segments, 1):
        segment_id = f"{number:06d}"
        for receipt_id, offset in _iter_record_rows(segment):
            connection.execute(
                "INSERT OR IGNORE INTO receipts VALUES(?,?,?)",
                (receipt_id, segment_id, offset))
    _set_index_state(connection, "sealed_shape", shape)
    connection.commit()


def _index_has(connection, receipt_id: str) -> bool:
    row = connection.execute(
        "SELECT 1 FROM receipts WHERE receipt_id=?", (receipt_id,)).fetchone()
    return row is not None


def append_native_receipt(root: Path, row: Mapping):
    """Append one original signed receipt, idempotently, under existing lock.

    Sealed segments are proven by the complete verification performed once at
    seal plus the stat/hash-chain manifest; the hot path never re-reads them.
    Only the bounded active segment is parsed, and cross-segment duplicates are
    rejected through the derived id index. Do not fabricate a new watch, price,
    stage, generation, READY or decision.
    """
    root = _directory(Path(root))
    if not isinstance(row, Mapping):
        raise ValueError("NATIVE_LEDGER_ROW_NOT_MAPPING")
    body = dict(row)
    signature = body.pop("receipt_id", None)
    if (not isinstance(signature, str) or len(signature) != 64
            or _digest(body) != signature):
        raise ValueError("NATIVE_LEDGER_NEW_RECEIPT_UNSIGNED")
    payload = (json.dumps(dict(row), sort_keys=True, separators=(",", ":"),
                          allow_nan=False) + "\n").encode("utf-8")
    if len(payload) > MAX_BYTES:
        raise ValueError("NATIVE_LEDGER_ONE_RECEIPT_EXCEEDS_CAP")
    active = root / ACTIVE
    if active.exists():
        # A crash between write and fsync can leave an unterminated tail.
        # Trim it before the strict verifier runs, never after.
        _repair_torn_tail(active)
    segments = _segments(root)
    manifest = load_segment_manifest(root, segments)
    pending = bool(segments and active.exists()
                   and os.path.samefile(active, segments[-1]))
    connection = _open_index(root)
    try:
        _reconcile_index(connection, segments, manifest)
        active_ids = (set() if pending else {
            receipt_id for receipt_id, _ in _iter_record_rows(active)
        }) if active.exists() else set()
        if signature in active_ids or _index_has(connection, signature):
            return False
        if not active.exists():
            fd = os.open(active, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
            _fsync_directory(root)
        size = _regular(active).st_size
        if pending or size + len(payload) > MAX_BYTES:
            sealed_rows = ([] if pending else list(_iter_record_rows(active)))
            seal_number = len(segments) + 1
            manifest = _rotate_or_finish(
                root, {"archive_count": len(segments), "pending_split": pending},
                manifest)
            if sealed_rows and seal_number <= len(manifest["segments"]):
                segment_id = f"{seal_number:06d}"
                connection.execute("DELETE FROM receipts WHERE segment_id=?",
                                   (segment_id,))
                for receipt_id, offset in sealed_rows:
                    connection.execute(
                        "INSERT OR IGNORE INTO receipts VALUES(?,?,?)",
                        (receipt_id, segment_id, offset))
            segments = _segments(root)
            _set_index_state(connection, "sealed_shape",
                             _sealed_shape(segments, manifest))
            connection.commit()
        _append_active(root, payload)
        return True
    finally:
        connection.close()
