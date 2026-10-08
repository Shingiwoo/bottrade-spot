#!/usr/bin/env python3
"""S8R-4X disposable two-UID DAC proof, operator-root ONLY.

No accounts, groups, services, ACLs, credentials, API orders, or production
paths are touched. Uses numeric unused test UIDs/GIDs and temporary /tmp
directory. This is *not* a producer/consumer production deployment proof.
Use --preflight unprivileged first; --execute-root-fixture only after operator
review and verification of exact Git SHA and script SHA256.
"""
from __future__ import annotations

import argparse
import errno
import grp
import json
import os
import pathlib
import signal
import pwd
import secrets
import shutil
import stat
import sys
import time
import tempfile

PRODUCER_ID = 61231
CONSUMER_ID = 61232
TMP_PARENT = pathlib.Path("/tmp")
EXPECTED_ABSENT = (PRODUCER_ID, CONSUMER_ID)
DENIED = frozenset((errno.EACCES, errno.EPERM))
OPERATIONS = ("read", "append", "create", "unlink", "rename", "hardlink", "symlink", "rename_dir")
MAX_CHILD_SECONDS = 5.0


def _free_numeric_id(number: int) -> bool:
    try:
        pwd.getpwuid(number)
        return False
    except KeyError:
        pass
    try:
        grp.getgrgid(number)
        return False
    except KeyError:
        return True


def preflight(*, uid: int | None = None) -> dict[str, object]:
    """Read-only. Never read or print environment variables or secrets."""
    uid = os.geteuid() if uid is None else uid
    try:
        p = TMP_PARENT.lstat()
        tmp_safe = (stat.S_ISDIR(p.st_mode) and not stat.S_ISLNK(p.st_mode)
                    and p.st_uid == 0
                    and bool(stat.S_IMODE(p.st_mode) & stat.S_ISVTX))
    except OSError:
        tmp_safe = False
    identities_unused = all(_free_numeric_id(n) for n in EXPECTED_ABSENT)
    return {
        "model": "S8R4X_OPERATOR_APPROVED_DISPOSABLE_TWO_UID_TEST_V1",
        "current_uid": uid,
        "producer_uid": PRODUCER_ID,
        "consumer_uid": CONSUMER_ID,
        "ids_unallocated_in_passwd_group": identities_unused,
        "tmp_parent_root_sticky_dir": tmp_safe,
        "root_execution_available": uid == 0,
        "test_scope": "DISPOSABLE_TMP_ONLY",
        "changes_production": False,
        "authorizes_deployment": False,
        "ready_paper_be_order_allowed": False,
    }


def _child(test_uid: int, consumer_dir: pathlib.Path, root: pathlib.Path,
           op: str, payload: bytes) -> dict[str, object]:
    """Runs only after fork, setgroups([]), setgid, setuid."""
    try:
        os.chdir("/")
        os.setgroups([])
        os.setgid(test_uid)
        os.setuid(test_uid)
        if os.geteuid() != test_uid or os.getegid() != test_uid or os.getgroups():
            return {"operation": op, "status": "INVALID_CHILD_IDENTITY"}
        file = consumer_dir / "checkpoint.fixture"
        if op == "seed":
            fd = os.open(file, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            try:
                os.write(fd, payload)
                os.fsync(fd)
            finally:
                os.close(fd)
            return {"operation": op, "status": "ALLOWED"}
        if op == "consumer_read":
            fd = os.open(file, os.O_RDONLY | os.O_NOFOLLOW)
            try:
                value = os.read(fd, 256)
            finally:
                os.close(fd)
            return {"operation": op, "status": "ALLOWED" if value == payload else "MISMATCH"}
        try:
            if op == "read":
                fd = os.open(file, os.O_RDONLY | os.O_NOFOLLOW)
                os.close(fd)
            elif op == "append":
                fd = os.open(file, os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW)
                try:
                    os.write(fd, b"unexpected")
                finally:
                    os.close(fd)
            elif op == "create":
                fd = os.open(consumer_dir / "intrusion.fixture",
                             os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
                os.close(fd)
            elif op == "unlink":
                os.unlink(file)
            elif op == "rename":
                os.rename(file, consumer_dir / "renamed.fixture")
            elif op == "hardlink":
                os.link(file, consumer_dir / "hardlink.fixture", follow_symlinks=False)
            elif op == "symlink":
                os.symlink(file, consumer_dir / "symlink.fixture")
            elif op == "rename_dir":
                os.rename(consumer_dir, root / "consumer_relocated")
            else:
                return {"operation": op, "status": "UNKNOWN_OPERATION"}
            return {"operation": op, "status": "UNEXPECTED_ALLOWED"}
        except OSError as exc:
            return {"operation": op,
                    "status": "DENIED_BY_KERNEL" if exc.errno in DENIED else "WRONG_ERRNO",
                    "errno": exc.errno}
    except OSError as exc:
        return {"operation": op, "status": "SETUP_OR_IO_ERROR", "errno": exc.errno}
    except Exception:
        return {"operation": op, "status": "UNEXPECTED_EXCEPTION"}


def _fork_as(test_uid: int, consumer_dir: pathlib.Path, root: pathlib.Path,
             op: str, payload: bytes) -> dict[str, object]:
    """One bounded child per operation; never block the privileged parent."""
    rfd, wfd = os.pipe()
    try:
        pid = os.fork()
    except OSError:
        os.close(rfd)
        os.close(wfd)
        return {"operation": op, "status": "CHILD_FORK_FAILED"}
    if pid == 0:
        os.close(rfd)
        result = _child(test_uid, consumer_dir, root, op, payload)
        try:
            with os.fdopen(wfd, "wb", closefd=True) as writer:
                writer.write(json.dumps(result, separators=(",", ":")).encode() + b"\n")
        finally:
            os._exit(0)
    os.close(wfd)
    reaped = False
    try:
        deadline = time.monotonic() + MAX_CHILD_SECONDS
        while time.monotonic() < deadline:
            try:
                waited, status = os.waitpid(pid, os.WNOHANG)
            except InterruptedError:
                continue
            if waited == pid:
                reaped = True
                if not os.WIFEXITED(status) or os.WEXITSTATUS(status) != 0:
                    return {"operation": op, "status": "CHILD_FAILED"}
                try:
                    raw = os.read(rfd, 4096)
                    parsed = json.loads(raw)
                except (OSError, UnicodeError, ValueError, TypeError):
                    return {"operation": op, "status": "CHILD_COMMUNICATION_ERROR"}
                if not isinstance(parsed, dict) or parsed.get("operation") != op:
                    return {"operation": op, "status": "CHILD_BAD_REPORT"}
                return parsed
            time.sleep(0.02)
        return {"operation": op, "status": "CHILD_TIMEOUT"}
    finally:
        if not reaped:
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            try:
                os.waitpid(pid, 0)
            except ChildProcessError:
                pass
        os.close(rfd)


def execute_root_fixture() -> dict[str, object]:
    """Root writes ONLY in a fresh /tmp fixture. No production paths."""
    before = preflight()
    if not (before["root_execution_available"] and
            before["ids_unallocated_in_passwd_group"] and
            before["tmp_parent_root_sticky_dir"]):
        return {"status": "BLOCKED_PREFLIGHT", "preflight": before}
    name = None
    try:
        name = pathlib.Path(tempfile.mkdtemp(prefix="s8r4x_two_uid_", dir=str(TMP_PARENT)))
        if name.is_symlink() or name.lstat().st_uid != 0:
            return {"status": "BLOCKED_UNSAFE_TEMP"}
        # Root-controlled outer directory allows traversing but neither
        # listing nor creating/replacing the consumer-owned inner directory.
        os.chmod(name, 0o711)
        inner = name / "consumer"
        inner.mkdir(mode=0o700)
        os.chown(inner, CONSUMER_ID, CONSUMER_ID)
        os.chmod(inner, 0o700)
        test = inner.lstat()
        if (test.st_uid, test.st_gid, stat.S_IMODE(test.st_mode)) != (
                CONSUMER_ID, CONSUMER_ID, 0o700):
            return {"status": "BLOCKED_INNER_OWNERSHIP"}
        payload = secrets.token_bytes(32)
        seed = _fork_as(CONSUMER_ID, inner, name, "seed", payload)
        if seed.get("status") != "ALLOWED":
            return {"status": "BLOCKED_CONSUMER_SEED", "receipt": seed}
        read = _fork_as(CONSUMER_ID, inner, name, "consumer_read", payload)
        if read.get("status") != "ALLOWED":
            return {"status": "BLOCKED_CONSUMER_READ", "receipt": read}
        results = [_fork_as(PRODUCER_ID, inner, name, action, payload)
                   for action in OPERATIONS]
        original = (inner / "checkpoint.fixture")
        actual_bytes = original.read_bytes() if original.is_file() and not original.is_symlink() else b""
        clean = (actual_bytes == payload and
                 not any((inner / n).exists() for n in (
                     "intrusion.fixture", "renamed.fixture",
                     "hardlink.fixture", "symlink.fixture"))
                 and inner.exists()
                 and name.lstat().st_uid == 0)
        all_denied = all(x.get("status") == "DENIED_BY_KERNEL" for x in results)
        return {
            "status": "PASS_TEST_ONLY_KERNEL_DAC_DENIAL"
            if all_denied and clean else "FAIL_TEST_ONLY_DAC_DENIAL",
            "consumer_seed": seed["status"],
            "consumer_read": read["status"],
            "producer_operations": results,
            "original_payload_unchanged": clean,
            "producer_uid": PRODUCER_ID,
            "consumer_uid": CONSUMER_ID,
            "real_two_uid_kernel_test": True,
            "production_isolation_attested": False,
            "consumer_anchor_protected_in_production": False,
            "order_path_unreachable_attested": False,
            "deployment_authorized": False,
        }
    finally:
        if name is not None:
            # Cleanup is limited to exact mkdtemp path within /tmp. Root
            # owns this fixture; it does not touch any production path.
            shutil.rmtree(name)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--preflight", action="store_true")
    group.add_argument("--execute-root-fixture", action="store_true")
    args = ap.parse_args()
    result = preflight() if args.preflight else execute_root_fixture()
    print(json.dumps(result, sort_keys=True))
    if args.preflight:
        raise SystemExit(0 if (result["ids_unallocated_in_passwd_group"]
                               and result["tmp_parent_root_sticky_dir"]) else 4)
    # A successful sandbox test STILL must not return deployment permission.
    raise SystemExit(0 if result["status"] == "PASS_TEST_ONLY_KERNEL_DAC_DENIAL" else 4)
