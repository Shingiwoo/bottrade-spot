#!/usr/bin/env python3
"""S8 P0.10 protected Micro state read-only root integrity *diagnostic*.

EXACT SHA-PINNED ROOT-PRIVATE COPY ONLY. This never locks writers, mutates
files, prints JSON content, copies state, invokes a service, or authorizes
backup, quarantine, S8 cutover or a live order. Exit 4 means NO-GO.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import time
from typing import Any, Callable

MODEL = "S8_P010_PROTECTED_MICRO_PAIRED_STATE_INTEGRITY_READONLY_V1"
ROOT = Path("/opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1")
NAMES = ("latest.json", "state.json")
EXPECTED_MODELS = {
    "latest.json": "SPOT_V4_MICRO_SONAR_OBSERVER_V1",
    "state.json": "SPOT_V4_MICRO_SONAR_OBSERVER_V1_STATE",
}
EXPECTED_SCHEMA_VERSION = "1.0.0"
MAX_FILE_BYTES = 16 * 1024 * 1024
EXPECTED_FILE_UIDS = frozenset((0, 980))


class Blocked(RuntimeError):
    pass


def _root_ancestor_check(path: Path) -> None:
    for parent in (Path("/opt"), Path("/opt/bottrade-spot"),
                   Path("/opt/bottrade-spot/state")):
        s = parent.lstat()
        if (not stat.S_ISDIR(s.st_mode) or stat.S_ISLNK(s.st_mode)
                or s.st_uid != 0 or (s.st_mode & 0o022)):
            raise Blocked("UNTRUSTED_ANCESTOR")
    s = path.lstat()
    if (not stat.S_ISDIR(s.st_mode) or stat.S_ISLNK(s.st_mode)
            or s.st_uid != 0 or s.st_gid != 0 or s.st_mode & 0o007):
        raise Blocked("UNTRUSTED_PROTECTED_DIRECTORY")


def _secure_open_dir(path: Path) -> int:
    # Even after lstat the final path can race. O_NOFOLLOW forbids final
    # symlink; fstat validates the opened inode, not merely its pathname.
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY |
                 os.O_NOFOLLOW | os.O_CLOEXEC)
    st = os.fstat(fd)
    if (not stat.S_ISDIR(st.st_mode) or st.st_uid != 0
            or st.st_gid != 0 or st.st_mode & 0o007):
        os.close(fd)
        raise Blocked("UNTRUSTED_OPENED_DIRECTORY")
    return fd


def _json_no_duplicate_pairs(pairs: list[tuple[str, Any]]) -> dict:
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise Blocked("JSON_DUPLICATE_KEYS")
        obj[k] = v
    return obj


def _reject_nonfinite(_: str) -> None:
    raise Blocked("JSON_NONFINITE_NUMBER")


def _same_file(before: os.stat_result, after: os.stat_result) -> bool:
    keys = ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_ctime_ns",
            "st_uid", "st_gid", "st_mode", "st_nlink")
    return all(getattr(before,k) == getattr(after,k) for k in keys)


def _read_one(dirfd: int, name: str, directory_dev: int) -> dict:
    if name not in NAMES:
        raise Blocked("UNEXPECTED_FILE")
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW |
                 os.O_CLOEXEC | os.O_NONBLOCK, dir_fd=dirfd)
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            raise Blocked("NONREGULAR_OR_HARDLINK")
        if before.st_dev != directory_dev:
            raise Blocked("FILE_DEVICE_MISMATCH")
        if (before.st_uid not in EXPECTED_FILE_UIDS or before.st_mode & 0o007
                or before.st_size <= 0 or before.st_size > MAX_FILE_BYTES):
            raise Blocked("FILE_OWNER_MODE_OR_SIZE")
        buf = bytearray()
        while len(buf) <= MAX_FILE_BYTES:
            part = os.read(fd, min(256 * 1024, MAX_FILE_BYTES+1-len(buf)))
            if not part:
                break
            buf.extend(part)
        after = os.fstat(fd)
        if len(buf) > MAX_FILE_BYTES or len(buf) != before.st_size:
            raise Blocked("READ_SIZE_DRIFT_OR_LIMIT")
        if not _same_file(before, after):
            raise Blocked("FILE_CHANGED_DURING_READ")
        # Decode and structurally inspect IN MEMORY. Never expose fields,
        # literal values, trading symbols or Telegram credentials.
        try:
            value = json.loads(
                buf.decode("utf-8"),
                object_pairs_hook=_json_no_duplicate_pairs,
                parse_constant=_reject_nonfinite,
            )
        except (UnicodeError, ValueError) as exc:
            raise Blocked("JSON_SYNTAX_INVALID") from exc
        if not isinstance(value, dict):
            raise Blocked("JSON_NOT_OBJECT")
        expected_model = EXPECTED_MODELS[name]
        if (value.get("model") != expected_model
                or value.get("schema_version") != EXPECTED_SCHEMA_VERSION):
            raise Blocked("MODEL_OR_SCHEMA_MISMATCH")
        if name == "latest.json" and not isinstance(value.get("counts"), dict):
            raise Blocked("LATEST_COUNTS_NOT_OBJECT")
        return {
            "status": "VALID_OBSERVED_JSON",
            "sha256": hashlib.sha256(buf).hexdigest(),
            "bytes": len(buf),
            "dev": before.st_dev,
            "inode": before.st_ino,
            "uid": before.st_uid,
            "gid": before.st_gid,
            "mode": stat.S_IMODE(before.st_mode),
            "mtime_ns": before.st_mtime_ns,
            "ctime_ns": before.st_ctime_ns,
            "nlink": before.st_nlink,
            "expected_model_matches": True,
            "schema_version_matches": True,
        }
    finally:
        os.close(fd)


def _sample(path: Path = ROOT) -> dict:
    _root_ancestor_check(path)
    dirfd = _secure_open_dir(path)
    try:
        ds = os.fstat(dirfd)
        files = {name: _read_one(dirfd, name, ds.st_dev) for name in NAMES}
        # Detect if the actual directory at the fixed pathname was replaced
        # during the scan (final symlink protection in _secure_open_dir).
        final = path.lstat()
        if (final.st_dev != ds.st_dev or final.st_ino != ds.st_ino
                or not stat.S_ISDIR(final.st_mode)):
            raise Blocked("DIRECTORY_CHANGED_DURING_SCAN")
        return {"directory_device": ds.st_dev, "directory_inode": ds.st_ino,
                "files": files}
    finally:
        os.close(dirfd)


def scan_twice(path: Path = ROOT, *,
               sleep_fn: Callable[[float], None] = time.sleep) -> dict:
    first = _sample(path)
    sleep_fn(1.0)
    second = _sample(path)
    stable = first == second
    return {
        "model": MODEL,
        "at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "paired_json_observation_complete": True,
        "two_sample_metadata_and_sha_stable": stable,
        "observed": second,
        "writer_freeze_verified": False,
        "state_and_ledger_backup_taken": False,
        "snapshot_generation_atomicity_attested": False,
        "independent_restore_passed": False,
        "quarantine_authorized": False,
        "s8_cutover_authorized": False,
        "verdict": "NO_GO_READONLY_PROTECTED_PAIR_OBSERVED"
        if stable else "BLOCKED_CHANGED_BETWEEN_SCANS",
    }


def main() -> int:
    if os.geteuid() != 0:
        print(json.dumps({"verdict": "BLOCKED_ROOT_REQUIRED",
                          "quarantine_authorized": False,
                          "s8_cutover_authorized": False}))
        return 40
    if len(sys.argv) != 1:
        print(json.dumps({"verdict": "BLOCKED_ARGUMENTS",
                          "quarantine_authorized": False,
                          "s8_cutover_authorized": False}))
        return 42
    try:
        result = scan_twice()
    except Exception as exc:
        result = {
            "model": MODEL,
            "verdict": "BLOCKED_INCOMPLETE_PROTECTED_PAIR_SCAN",
            "error_type": type(exc).__name__,
            # Safe category only: never print exception str (path and values).
            "writer_freeze_verified": False,
            "state_and_ledger_backup_taken": False,
            "independent_restore_passed": False,
            "quarantine_authorized": False,
            "s8_cutover_authorized": False,
        }
    print(json.dumps(result, sort_keys=True, indent=2))
    # Never return 0: even complete syntax and SHA evidence is NOT a
    # coherent full-state backup or permission to quarantine/cut over.
    return 4


if __name__ == "__main__":
    raise SystemExit(main())
