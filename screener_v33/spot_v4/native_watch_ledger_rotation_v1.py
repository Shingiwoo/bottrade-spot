"""Native Pattern/Lane source-owner ledger rotation. No trading authority.

All operations must occur under the existing Opportunity owner flock. Archive
segments are immutable same-directory hardlinks, fsynced before the active file
is atomically replaced. No truncate, delete, chmod of existing receipts.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import stat
import struct
import tempfile
from typing import Mapping

MODEL = "SPOT_V4_NATIVE_WATCH_LEDGER_SEGMENTS_V1"
ACTIVE = "native_pattern_lane_watch_receipts.jsonl"
PREFIX = "native_pattern_lane_watch_receipts.part-"
SUFFIX = ".jsonl"
MAX_BYTES = 8_000_000
MAX_SEGMENTS = 64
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


def _regular(path: Path):
    meta = path.lstat()
    if not stat.S_ISREG(meta.st_mode) or stat.S_ISLNK(meta.st_mode):
        raise ValueError("NATIVE_LEDGER_UNTRUSTED_FILE")
    if meta.st_size > MAX_BYTES:
        raise ValueError("NATIVE_LEDGER_SIZE_OVER_CAP")
    mode = stat.S_IMODE(meta.st_mode)
    if mode != 0o600 and not (mode == 0o640 and _named_readonly_acl(path)):
        raise ValueError("NATIVE_LEDGER_PRIVATE_MODE_REQUIRED")
    return meta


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


def _read_records(path: Path, seen: set[str]):
    meta = _regular(path)
    with path.open("rb") as stream:
        contents = stream.read(MAX_BYTES + 1)
    if len(contents) != meta.st_size or (contents and not contents.endswith(b"\n")):
        raise ValueError("NATIVE_LEDGER_INCOMPLETE_RECORD_OR_RACE")
    count = 0
    for raw in contents.splitlines():
        if not raw.strip():
            raise ValueError("NATIVE_LEDGER_EMPTY_LINE")
        try:
            row = json.loads(raw)
            if not isinstance(row, dict):
                raise ValueError("NATIVE_LEDGER_ROW_NOT_MAPPING")
            signature = row.get("receipt_id")
            body = dict(row)
            body.pop("receipt_id", None)
            if not isinstance(signature, str) or len(signature) != 64 or _digest(body) != signature:
                raise ValueError("NATIVE_LEDGER_RECEIPT_HASH_MISMATCH")
        except (UnicodeError, TypeError, ValueError, json.JSONDecodeError) as exc:
            raise ValueError("NATIVE_LEDGER_UNVERIFIED_RECEIPT") from exc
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


def _rotate_or_finish(root: Path, metadata: dict):
    active = root / ACTIVE
    count = metadata["archive_count"]
    if metadata["pending_split"]:
        # Same validated inode is already durably linked to the newest archive.
        if count < 1 or not os.path.samefile(active, root / f"{PREFIX}{count:06d}{SUFFIX}"):
            raise ValueError("NATIVE_LEDGER_PENDING_SPLIT_TAMPERED")
        _new_empty_active(root)
        return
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
    _new_empty_active(root)


def _atomic_append_active(root: Path, payload: bytes):
    """Stage a complete active ledger before publishing, even if write/fsync fails.

    An OSError(ENOSPC), partial write or failed file fsync must never leave a
    torn JSONL line in the authoritative active path. The existing owner holds
    its established exclusive flock. Archival segments are never rewritten.
    """
    active = root / ACTIVE
    original = _regular(active)
    if original.st_size + len(payload) > MAX_BYTES:
        raise ValueError("NATIVE_LEDGER_APPEND_CAP_RACE")
    fd, temp = tempfile.mkstemp(prefix=".native_watch_append-", dir=root)
    try:
        os.fchmod(fd, 0o600)
        # Same-directory complete replacement; bounded to the active segment.
        with active.open("rb") as source:
            if os.fstat(source.fileno()).st_ino != original.st_ino:
                raise ValueError("NATIVE_LEDGER_ACTIVE_SOURCE_RACE")
            while True:
                chunk = source.read(262144)
                if not chunk:
                    break
                _write_all(fd, chunk)
        _write_all(fd, payload)
        if os.fstat(fd).st_size != original.st_size + len(payload):
            raise OSError("NATIVE_LEDGER_STAGED_SIZE_MISMATCH")
        os.fsync(fd)
        os.close(fd)
        fd = -1
        if _regular(active).st_ino != original.st_ino:
            raise ValueError("NATIVE_LEDGER_ACTIVE_REPLACED_WHILE_STAGING")
        os.replace(temp, active)
        _fsync_directory(root)
    finally:
        if fd >= 0:
            os.close(fd)
        if os.path.lexists(temp):
            os.unlink(temp)


def _write_all(fd: int, payload: bytes):
    offset = 0
    while offset < len(payload):
        written = os.write(fd, payload[offset:])
        if written <= 0:
            raise OSError("NATIVE_LEDGER_STAGED_SHORT_WRITE")
        offset += written


def append_native_receipt(root: Path, row: Mapping):
    """Append one original signed receipt, idempotently, under existing lock.

    Reverify every archived signed receipt before mutation; do not fabricate
    a new watch, price, stage, generation, READY or decision.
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
    seen, metadata = load_receipt_ids(root)
    if signature in seen:
        return False
    active = root / ACTIVE
    if not active.exists():
        fd = os.open(active, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        _fsync_directory(root)
    size = _regular(active).st_size
    if metadata["pending_split"] or size + len(payload) > MAX_BYTES:
        _rotate_or_finish(root, metadata)
    _atomic_append_active(root, payload)
    return True
