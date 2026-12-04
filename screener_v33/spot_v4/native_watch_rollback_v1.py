"""Independent, bounded Native signed-ledger rollback implementation.

Use ONLY in the pinned rollback release through the existing Unified BS
Opportunity writer and flock. Never creates a scanner, network call, or
trading decision. Does NOT import the primary rotation module. Signed
receipt rows and immutable segment file format match the primary candidate.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile
from collections.abc import Mapping

# Capacity is not logic: take the numbers from the single dependency-free
# source the writer, preflight and L0 tool already share, so this recovery path
# cannot drift behind a ledger that has already rotated past the old cap. The
# independence rule is about not importing the primary rotation module.
from screener_v33.spot_v4.native_watch_ledger_limits_v1 import (
    MAX_BYTES,
    MAX_SEGMENTS as MAX_PARTS,
)

ACTIVE = "native_pattern_lane_watch_receipts.jsonl"
PART_PREFIX = "native_pattern_lane_watch_receipts.part-"
PART_SUFFIX = ".jsonl"
_PART_RE = re.compile(r"^native_pattern_lane_watch_receipts\.part-(\d{6})\.jsonl$")


def _sha(body):
    return hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")).hexdigest()


def _private_regular(path):
    st = path.lstat()
    if (not stat.S_ISREG(st.st_mode) or stat.S_IMODE(st.st_mode) & 0o077
            or st.st_size > MAX_BYTES or st.st_nlink != 1):
        # Archive hardlink pending split is checked explicitly later.
        # A normal archive is retained with link count 1 after active swap.
        raise ValueError("RECOVERY_UNTRUSTED_NATIVE_FILE")
    return st


def _part_paths(root):
    found = {}
    for item in root.iterdir():
        if not item.name.startswith(PART_PREFIX):
            continue
        m = _PART_RE.fullmatch(item.name)
        if not m:
            raise ValueError("RECOVERY_UNRECOGNIZED_NATIVE_ARCHIVE")
        i = int(m.group(1))
        if i < 1 or i > MAX_PARTS or i in found:
            raise ValueError("RECOVERY_ARCHIVE_INDEX_INVALID")
        found[i] = item
    if sorted(found) != list(range(1, len(found) + 1)):
        raise ValueError("RECOVERY_ARCHIVE_SEQUENCE_INVALID")
    return [found[i] for i in sorted(found)]


def _verify_rows(path, seen):
    statdata = path.lstat()
    if (not stat.S_ISREG(statdata.st_mode)
            or stat.S_IMODE(statdata.st_mode) & 0o077
            or statdata.st_size > MAX_BYTES):
        raise ValueError("RECOVERY_UNTRUSTED_NATIVE_FILE")
    raw = path.read_bytes()
    if len(raw) != statdata.st_size or (raw and not raw.endswith(b"\n")):
        raise ValueError("RECOVERY_INCOMPLETE_NATIVE_RECORD")
    count = 0
    for line in raw.splitlines():
        if not line:
            raise ValueError("RECOVERY_EMPTY_NATIVE_LINE")
        try:
            row = json.loads(line)
            if not isinstance(row, dict):
                raise ValueError("RECOVERY_RECORD_NOT_OBJECT")
            sig = row.get("receipt_id")
            body = dict(row)
            body.pop("receipt_id", None)
            if not isinstance(sig, str) or len(sig) != 64 or sig != _sha(body):
                raise ValueError("RECOVERY_NATIVE_SIGNATURE_INVALID")
        except (ValueError, UnicodeError, TypeError) as exc:
            raise ValueError("RECOVERY_NATIVE_SIGNATURE_INVALID") from exc
        if sig in seen:
            raise ValueError("RECOVERY_DUPLICATED_NATIVE_RECEIPT")
        seen.add(sig)
        count += 1
    return count


def verify_history(root):
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("RECOVERY_UNTRUSTED_NATIVE_ROOT")
    parts = _part_paths(root)
    active = root / ACTIVE
    if not active.exists():
        if parts or active.is_symlink():
            raise ValueError("RECOVERY_ACTIVE_MISSING_WITH_ARCHIVES")
        return set(), {"archive_count": 0, "archived_count": 0,
                       "active_count": 0, "pending_split": False}
    seen = set()
    archived = 0
    for index, part in enumerate(parts):
        if index < len(parts) - 1 and os.path.samefile(active, part):
            raise ValueError("RECOVERY_NON_LAST_ARCHIVE_HARDLINK")
        archived += _verify_rows(part, seen)
    pending = bool(parts and os.path.samefile(active, parts[-1]))
    if pending:
        if active.lstat().st_nlink != 2 or parts[-1].lstat().st_nlink != 2:
            raise ValueError("RECOVERY_INVALID_PENDING_HARDLINK_COUNT")
        active_count = 0
    else:
        if active.lstat().st_nlink != 1:
            raise ValueError("RECOVERY_UNTRUSTED_ACTIVE_LINK_COUNT")
        active_count = _verify_rows(active, seen)
    return seen, {"archive_count": len(parts), "archived_count": archived,
                  "active_count": active_count, "pending_split": pending}


def _durable_dir(root):
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _atomic_publish(root, contents, prefix):
    active = root / ACTIVE
    fd, name = tempfile.mkstemp(prefix=prefix, dir=root)
    try:
        os.fchmod(fd, 0o600)
        offset = 0
        while offset < len(contents):
            n = os.write(fd, contents[offset:])
            if n <= 0:
                raise OSError("RECOVERY_STAGED_SHORT_WRITE")
            offset += n
        os.fsync(fd)
        os.close(fd)
        fd = -1
        os.replace(name, active)
        _durable_dir(root)
    finally:
        if fd >= 0:
            os.close(fd)
        if os.path.lexists(name):
            os.unlink(name)


def append_signed(root, row):
    """Recovery-only independent append after archived rotation.

    Caller holds the EXISTING Unified Opportunity state flock for the
    entire read/verify/rotate/append sequence.
    """
    root = Path(root)
    if not isinstance(row, Mapping):
        raise ValueError("RECOVERY_INVALID_NATIVE_ROW")
    d = dict(row)
    signature = d.pop("receipt_id", None)
    if not isinstance(signature, str) or len(signature) != 64 or _sha(d) != signature:
        raise ValueError("RECOVERY_UNSIGNED_NATIVE_ROW")
    payload = (json.dumps(dict(row), sort_keys=True, separators=(",", ":"),
                          allow_nan=False) + "\n").encode("utf-8")
    if len(payload) > MAX_BYTES:
        raise ValueError("RECOVERY_RECORD_EXCEEDS_SEGMENT")
    ids, state = verify_history(root)
    if signature in ids:
        return False
    active = root / ACTIVE
    if not active.exists():
        fd = os.open(active, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        _durable_dir(root)
    if state["pending_split"]:
        # Two names refer to the same fully verified archive inode.
        _atomic_publish(root, b"", ".native-recovery-reset-")
    elif active.stat().st_size + len(payload) > MAX_BYTES:
        if state["archive_count"] >= MAX_PARTS:
            raise ValueError("RECOVERY_ARCHIVE_CAP_EXCEEDED")
        if active.stat().st_size == 0:
            raise ValueError("RECOVERY_EMPTY_ROTATION_DENIED")
        dest = root / (f"{PART_PREFIX}{state['archive_count']+1:06d}{PART_SUFFIX}")
        if dest.exists() or dest.is_symlink():
            raise ValueError("RECOVERY_ARCHIVE_ALREADY_EXISTS")
        os.link(active, dest, follow_symlinks=False)
        _durable_dir(root)
        _atomic_publish(root, b"", ".native-recovery-rotate-")
    old = active.read_bytes()
    if old and not old.endswith(b"\n"):
        raise ValueError("RECOVERY_ACTIVE_INCOMPLETE")
    if len(old) + len(payload) > MAX_BYTES:
        raise ValueError("RECOVERY_APPEND_WOULD_EXCEED_CAP")
    _atomic_publish(root, old + payload, ".native-recovery-append-")
    return True
