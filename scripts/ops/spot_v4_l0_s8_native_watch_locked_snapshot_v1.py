"""L0/S8: protected native WATCH ledger-chain checkpoint, no service cutover.

The operator-copy mode needs root and an explicit *native-only* acknowledgment.
It acquires the real Opportunity owner lock (shared, nonblocking), copies all
archives and the active segment into an exclusive root-private directory,
releases the lock and verifies signed receipt hashes on the copy.

It NEVER restores production, changes a service, creates a release, invokes
Binance/Telegram/pip or touches a separate sidecar writer. This is deliberately
NOT a complete Unified BS transactional state snapshot.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import time

MODEL = "SPOT_V4_L0_S8_NATIVE_WATCH_LOCKED_SNAPSHOT_V1"
ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_unified_opportunity_v1")
DEST_PARENT = Path("/mnt/spot/research/ops_audit_receipts/root/staging")
LOCK_NAME = ".stage_provenance.lock"
ACTIVE = "native_pattern_lane_watch_receipts.jsonl"
PART_RE = re.compile(r"native_pattern_lane_watch_receipts\.part-(\d{6})\.jsonl\Z")
# A4c (Option X): one source of truth for capacity. Loaded by path rather than
# as a package import so this root-only tool keeps zero third-party dependencies
# (importing screener_v33 would pull pandas).
_LIMITS_PATH = (Path(__file__).resolve().parents[2]
                / "screener_v33" / "spot_v4"
                / "native_watch_ledger_limits_v1.py")
_LIMITS_SPEC = importlib.util.spec_from_file_location(
    "spot_v4_native_watch_ledger_limits_v1", _LIMITS_PATH)
if _LIMITS_SPEC is None or _LIMITS_SPEC.loader is None:
    raise RuntimeError("NATIVE_LEDGER_LIMITS_UNAVAILABLE")
_LIMITS = importlib.util.module_from_spec(_LIMITS_SPEC)
_LIMITS_SPEC.loader.exec_module(_LIMITS)
MAX_SEGMENTS = _LIMITS.MAX_SEGMENTS
MAX_FILE_BYTES = _LIMITS.MAX_BYTES
MAX_TOTAL_BYTES = _LIMITS.MAX_TOTAL_BYTES
MAX_LOCK_SECONDS = 5.0
SNAPSHOT_PREFIX = "l0-s8-watch-locked-native-only-"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _file(path: Path, *, allow_empty: bool = False) -> os.stat_result:
    s = path.lstat()
    if (not stat.S_ISREG(s.st_mode) or s.st_uid != os.geteuid()
        or s.st_nlink != 1 or stat.S_IMODE(s.st_mode) & 0o077
        or s.st_size > MAX_FILE_BYTES
        or (s.st_size == 0 and not allow_empty)):
        raise ValueError("NATIVE_SOURCE_NOT_PRIVATE_REGULAR")
    return s


def _dir(path: Path, *, strict: bool = False) -> None:
    m = path.lstat()
    if (not stat.S_ISDIR(m.st_mode) or m.st_uid != os.geteuid()
        or (strict and stat.S_IMODE(m.st_mode) != 0o700)):
        raise ValueError("NATIVE_DIRECTORY_UNTRUSTED")


def _inventory(root: Path) -> list[Path]:
    _dir(root)
    found = {}
    for path in root.iterdir():
        if not path.name.startswith("native_pattern_lane_watch_receipts.part-"):
            continue
        matched = PART_RE.fullmatch(path.name)
        if not matched:
            raise ValueError("NATIVE_UNRECOGNIZED_ARCHIVE")
        idx = int(matched.group(1))
        if idx < 1 or idx > MAX_SEGMENTS or idx in found:
            raise ValueError("NATIVE_ARCHIVE_INDEX_INVALID")
        found[idx] = path
    if sorted(found) != list(range(1, len(found) + 1)):
        raise ValueError("NATIVE_ARCHIVE_GAP")
    active = root / ACTIVE
    _file(active, allow_empty=True)
    ordered = [found[n] for n in sorted(found)] + [active]
    total = 0
    for entry in ordered:
        total += _file(entry, allow_empty=(entry == active)).st_size
    if total > MAX_TOTAL_BYTES:
        raise ValueError("NATIVE_SNAPSHOT_TOO_LARGE_FOR_BOUNDED_LOCK")
    if found and os.path.samefile(found[len(found)], active):
        raise ValueError("NATIVE_ACTIVE_PENDING_ROTATION_RETRY_LATER")
    return ordered


def _copy_file(src: Path, dest: Path, *, deadline: float) -> tuple[str, int]:
    before = _file(src, allow_empty=(src.name == ACTIVE))
    rfd = os.open(src, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    wfd = -1
    count = 0
    sha = hashlib.sha256()
    try:
        opened = os.fstat(rfd)
        if (before.st_ino, before.st_dev, before.st_size) != (
            opened.st_ino, opened.st_dev, opened.st_size
        ):
            raise ValueError("NATIVE_INODE_CHANGED_ON_OPEN")
        wfd = os.open(dest, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        while True:
            if time.monotonic() > deadline:
                raise ValueError("NATIVE_CAPTURE_EXCEEDED_LOCK_BUDGET")
            chunk = os.read(rfd, 262144)
            if not chunk:
                break
            sha.update(chunk)
            count += len(chunk)
            view = memoryview(chunk)
            while view:
                written = os.write(wfd, view)
                if written <= 0:
                    raise OSError("NATIVE_SNAPSHOT_SHORT_WRITE")
                view = view[written:]
        os.fsync(wfd)
        after = src.lstat()
        if (before.st_ino, before.st_dev, before.st_size,
            before.st_mtime_ns, before.st_ctime_ns) != (
            after.st_ino, after.st_dev, after.st_size,
            after.st_mtime_ns, after.st_ctime_ns
        ) or count != before.st_size:
            raise ValueError("NATIVE_SOURCE_CHANGED_UNDER_OWNER_LOCK")
        return sha.hexdigest(), count
    finally:
        os.close(rfd)
        if wfd >= 0:
            os.close(wfd)


def _verify_chain(path: Path) -> tuple[int, int]:
    paths = _inventory(path)
    seen = set()
    records = 0
    for entry in paths:
        raw = entry.read_bytes()
        if raw and not raw.endswith(b"\n"):
            raise ValueError("NATIVE_SNAPSHOT_PARTIAL_JSONL")
        for line in raw.splitlines():
            if not line:
                raise ValueError("NATIVE_SNAPSHOT_EMPTY_ROW")
            row = json.loads(line)
            if not isinstance(row, dict):
                raise ValueError("NATIVE_SNAPSHOT_ROW_NOT_OBJECT")
            signature = row.pop("receipt_id", None)
            expected = digest(json.dumps(row, sort_keys=True,
                                         separators=(",", ":"),
                                         allow_nan=False).encode())
            if (not isinstance(signature, str) or len(signature) != 64
                or signature != expected or signature in seen):
                raise ValueError("NATIVE_SNAPSHOT_SIGNATURE_OR_DUPLICATE")
            seen.add(signature)
            records += 1
    return records, len(paths) - 1


def _fsync_directory(path: Path) -> None:
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _write_manifest(directory: Path, payload: dict) -> None:
    data = (json.dumps(payload, sort_keys=True, indent=2) + "\n").encode()
    out = directory / "NATIVE_ONLY_SNAPSHOT.json"
    fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as w:
        w.write(data)
        w.flush()
        os.fsync(w.fileno())
    _fsync_directory(directory)


def _lock_fd(root: Path) -> int:
    lock = root / LOCK_NAME
    st = _file(lock, allow_empty=True)
    fd = os.open(lock, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    opened = os.fstat(fd)
    if opened.st_ino != st.st_ino or opened.st_dev != st.st_dev:
        os.close(fd)
        raise ValueError("NATIVE_OWNER_LOCK_INODE_CHANGED")
    try:
        fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
    except BlockingIOError as exc:
        os.close(fd)
        raise ValueError("HOLD_NATIVE_OWNER_BUSY_RETRY_NOT_FORCE") from exc
    return fd


def copy_native_only(root: Path = ROOT, parent: Path = DEST_PARENT) -> dict:
    _dir(parent, strict=True)
    _dir(root)
    fd = _lock_fd(root)
    snapshot = None
    captured = {}
    try:
        started = time.monotonic()
        # We keep the lock only through exact byte capture, not JSON verification.
        files = _inventory(root)
        snapshot = Path(tempfile.mkdtemp(prefix=SNAPSHOT_PREFIX, dir=parent))
        _dir(snapshot, strict=True)
        _fsync_directory(parent)
        deadline = started + MAX_LOCK_SECONDS
        for item in files:
            sha, length = _copy_file(item, snapshot / item.name, deadline=deadline)
            captured[item.name] = {"sha256": sha, "size": length}
        if time.monotonic() > deadline:
            raise ValueError("NATIVE_CAPTURE_EXCEEDED_LOCK_BUDGET")
    except BaseException:
        # Keep failed private copy for operator forensics; never report it as
        # a PASS or restore it into production.
        raise
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)
    # No live source reads here; only signed receipt verification of copies.
    for name, meta in captured.items():
        copied = (snapshot / name).read_bytes()
        if len(copied) != meta["size"] or digest(copied) != meta["sha256"]:
            raise ValueError("NATIVE_SNAPSHOT_POSTCOPY_HASH_CHANGED")
    records, archives = _verify_chain(snapshot)
    report = {
        "model": MODEL, "result": "PASS_NATIVE_WATCH_ONLY_LOCKED_SNAPSHOT",
        "captured_at_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "NATIVE_WATCH_LEDGER_CHAIN_ONLY",
        "backup_directory": str(snapshot), "archives_verified": archives,
        "receipt_count": records, "files": captured,
        "owner_lock_acquired": True, "no_producer_timer_stopped": True,
        "service_modified": False, "ledger_production_modified": False,
        "production_restore_tested": False, "complete_bs_state_backed_up": False,
        "os_isolation_approved": False, "s8_deployment_authorized": False,
        "orders_created": False,
    }
    _write_manifest(snapshot, report)
    return {k: v for k, v in report.items() if k != "files"}


def preflight(root: Path = ROOT) -> dict:
    # No root permission, no lock acquisition, no private ledger contents.
    _dir(root) if os.geteuid() == 0 else None
    segment_names = sorted(p.name for p in root.iterdir()
                           if PART_RE.fullmatch(p.name))
    return {"model": MODEL, "result": "HOLD_ROOT_OPERATOR_COPY_NOT_EXECUTED",
            "archives_seen_by_name": len(segment_names),
            "native_ledger_exists": (root / ACTIVE).exists(),
            "service_modified": False, "production_restore_tested": False,
            "complete_bs_state_backed_up": False,
            "s8_deployment_authorized": False}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["preflight", "copy-native-only"],
                        default="preflight")
    parser.add_argument("--ack-native-only", action="store_true")
    args = parser.parse_args()
    if args.mode == "preflight":
        print(json.dumps(preflight(), sort_keys=True))
        return 2
    if os.geteuid() != 0 or not args.ack_native_only:
        print(json.dumps({"result": "HOLD_ROOT_AND_SCOPED_ACK_REQUIRED",
                          "s8_deployment_authorized": False}))
        return 2
    try:
        result = copy_native_only()
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as error:
        print(json.dumps({"result": "HOLD_NATIVE_SNAPSHOT_INTEGRITY",
                          "blocker": str(error)[:100],
                          "s8_deployment_authorized": False}))
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
