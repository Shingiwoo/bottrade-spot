"""S8R-4S: sandbox-only filesystem checkpoint crash fixture.

Never a production consumer. Strictly limits opened directories to private
/tmp fixture trees; no root service, exchange credentials, or research spool.
fsync is actually called, but injected exceptions are NOT power-loss tests.
"""
from __future__ import annotations
import fcntl
import hashlib
import json
import os
from pathlib import Path
import stat
import uuid
from dataclasses import asdict
if __name__ == "__main__":
    print("S8R-4S fixture-only")
    raise SystemExit(4)

from scripts.spot_v4_s8_consumer_checkpoint_crash_model_v1 import Head, ModelStore, _well_formed

NAME = "checkpoint.json"
LOCK = ".checkpoint.lock"
FORMAT = "S8R4S_TEST_ONLY_V1"
MAX_SIZE = 8192


class Hold(RuntimeError):
    pass


class SimulatedCrash(RuntimeError):
    pass


def _dirfd(path: Path) -> int:
    text = str(path)
    if not path.is_absolute() or not text.startswith("/tmp/"):
        raise Hold("FIXTURE_ROOT_ONLY")
    parts = text.split("/")[1:]
    if any(v in ("", ".", "..") for v in parts):
        raise Hold("UNSAFE_PATH")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    fd = os.open("/", flags)
    try:
        for part in parts:
            child = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = child
        meta = os.fstat(fd)
        if meta.st_uid != os.geteuid() or stat.S_IMODE(meta.st_mode) & 0o077:
            raise Hold("FIXTURE_DIRECTORY_NOT_PRIVATE")
        return fd
    except BaseException:
        os.close(fd)
        raise


def _json_pairs(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise Hold("DUPLICATE_KEY")
        out[k] = v
    return out


def _serialize(head: Head) -> bytes:
    data = asdict(head)
    canonical = json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
    packet = {"format": FORMAT, "head": data,
              "sha256": hashlib.sha256(canonical).hexdigest()}
    raw = json.dumps(packet, sort_keys=True, separators=(",", ":")).encode()
    if len(raw) > MAX_SIZE:
        raise Hold("OVERSIZE")
    return raw


def _read(dirfd: int) -> Head | None:
    try:
        before = os.stat(NAME, dir_fd=dirfd, follow_symlinks=False)
        fd = os.open(NAME, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK |
                     os.O_CLOEXEC, dir_fd=dirfd)
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise Hold("UNSAFE_CHECKPOINT_OPEN") from exc
    try:
        meta = os.fstat(fd)
        if not stat.S_ISREG(meta.st_mode) or meta.st_nlink != 1 or meta.st_size > MAX_SIZE:
            raise Hold("UNSAFE_CHECKPOINT_FILE")
        raw = os.read(fd, MAX_SIZE + 1)
        after = os.fstat(fd)
        current = os.stat(NAME, dir_fd=dirfd, follow_symlinks=False)
        ident = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns)
        if ident(before) != ident(meta) or ident(meta) != ident(after) or ident(after) != ident(current) or len(raw) != meta.st_size:
            raise Hold("CHECKPOINT_CHANGED_DURING_READ")
        obj = json.loads(raw.decode(), object_pairs_hook=_json_pairs)
        if not isinstance(obj, dict) or set(obj) != {"format", "head", "sha256"} or obj["format"] != FORMAT:
            raise Hold("INVALID_CHECKPOINT_SCHEMA")
        data = obj["head"]
        if not isinstance(data, dict) or set(data) != set(Head.__dataclass_fields__):
            raise Hold("INVALID_HEAD_SCHEMA")
        canonical = json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
        if hashlib.sha256(canonical).hexdigest() != obj["sha256"]:
            raise Hold("CHECKPOINT_DIGEST_MISMATCH")
        value = Head(**data)
        if not _well_formed(value):
            raise Hold("INVALID_CHECKPOINT_FIELDS")
        return value
    except (UnicodeError, ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
        raise Hold("CORRUPT_CHECKPOINT") from exc
    finally:
        os.close(fd)


def _lock(dirfd: int) -> int:
    fd = os.open(LOCK, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC,
                 0o600, dir_fd=dirfd)
    st = os.fstat(fd)
    if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or st.st_uid != os.geteuid() or stat.S_IMODE(st.st_mode) & 0o077:
        os.close(fd)
        raise Hold("UNSAFE_LOCK")
    fcntl.flock(fd, fcntl.LOCK_EX)
    return fd


def _atomic(dirfd: int, head: Head, *, crash: str | None) -> None:
    raw = _serialize(head)
    temp = ".checkpoint." + uuid.uuid4().hex + ".tmp"
    fd = os.open(temp, os.O_CREAT | os.O_EXCL | os.O_WRONLY |
                 os.O_NOFOLLOW | os.O_CLOEXEC, 0o600, dir_fd=dirfd)
    try:
        try:
            offset = 0
            while offset < len(raw):
                wrote = os.write(fd, raw[offset:])
                if wrote <= 0:
                    raise Hold("ZERO_OR_NEGATIVE_WRITE")
                offset += wrote
            os.fsync(fd)
        finally:
            os.close(fd)
        if crash == "after_file_fsync":
            raise SimulatedCrash(crash)
        os.replace(temp, NAME, src_dir_fd=dirfd, dst_dir_fd=dirfd)
        if crash == "after_replace":
            raise SimulatedCrash(crash)
        os.fsync(dirfd)
        if crash == "after_dir_fsync":
            raise SimulatedCrash(crash)
    finally:
        # This must run even if the initial file write/fsync fails.
        try:
            os.unlink(temp, dir_fd=dirfd)
        except FileNotFoundError:
            pass


def seed_synthetic(path: Path, head: Head) -> None:
    fd = _dirfd(path)
    try:
        lock = _lock(fd)
        try:
            if _read(fd) is not None:
                raise Hold("NO_RESEED")
            if not isinstance(head, Head):
                raise Hold("INVALID_SEED")
            _atomic(fd, head, crash=None)
        finally:
            os.close(lock)
    finally:
        os.close(fd)


def read_synthetic(path: Path) -> Head:
    fd = _dirfd(path)
    try:
        lock = _lock(fd)
        try:
            head = _read(fd)
            if head is None:
                raise Hold("MISSING_CONSUMER_CHECKPOINT")
            return head
        finally:
            os.close(lock)
    finally:
        os.close(fd)


def advance_synthetic(path: Path, expected: Head, next_head: Head,
                      *, predecessor_hash: str, pin: str,
                      crash: str | None = None) -> str:
    if crash not in (None, "after_file_fsync", "after_replace", "after_dir_fsync"):
        raise Hold("UNKNOWN_CRASH_POINT")
    fd = _dirfd(path)
    try:
        lock = _lock(fd)
        try:
            actual = _read(fd)
            if actual is None:
                raise Hold("MISSING_CONSUMER_CHECKPOINT")
            if actual != expected:
                raise Hold("STALE_CAS")
            proposal, result = ModelStore(actual).propose(
                next_head, previous_hash=predecessor_hash, pinned_source_sha=pin)
            if proposal is None:
                raise Hold(result["reason"])
            _atomic(fd, next_head, crash=crash)
            return "SYNTHETIC_FILESYSTEM_ADVANCED_NOT_ATTESTED"
        finally:
            os.close(lock)
    finally:
        os.close(fd)
