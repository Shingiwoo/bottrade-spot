#!/usr/bin/env python3
"""Inert until explicitly installed as a separate UID980 systemd oneshot.

No privileged uid switch, direct network, Web password, or extra timer.
The PAPER unit's OnSuccess hook is a candidate trigger, not activated here.
"""
from __future__ import annotations

import fcntl
import os
import re
from pathlib import Path
import stat
import subprocess
import sys

MICRO_UID = 980
MICRO_GID = 974
BROKER_UID = 977
STATE = Path("/opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1")
SOCKET = Path("/run/bottrade-spot-public-market/micro/market.sock")
TIMEOUT_SECONDS = 45


class MicroDelegateRejected(RuntimeError):
    """Fail closed before any Micro state publication."""


def identity_passed(uid: int, gid: int, groups: tuple[int, ...]) -> bool:
    return (
        type(uid) is int and uid == MICRO_UID
        and type(gid) is int and gid == MICRO_GID
        and all(type(group) is int and group == MICRO_GID for group in groups)
    )


def root_owned_release(app: Path) -> bool:
    """Only root-controlled immutable release files are valid execution source."""
    # No path traversal, alias, symlink, or unpinned worktree.
    base = Path("/opt/bottrade-spot/releases")
    if (not app.is_absolute() or app.name != "app"
            or app.parent.parent != base
            or not re.fullmatch(r"[0-9a-f]{40}", app.parent.name)):
        return False
    try:
        if app.resolve(strict=True) != app:
            return False
    except OSError:
        return False
    for path in (app, app.parent, app / "scripts",
                 app / "scripts/spot_v4_micro_sonar_observer_v1.py"):
        try:
            m = path.lstat()
        except OSError:
            return False
        if m.st_uid != 0 or m.st_mode & 0o022 or stat.S_ISLNK(m.st_mode):
            return False
        if path.name.endswith(".py"):
            if not stat.S_ISREG(m.st_mode):
                return False
        elif not stat.S_ISDIR(m.st_mode):
            return False
    return True


def protected_state_passed(state: Path = STATE) -> bool:
    if state != STATE:
        return False
    try:
        root = state.lstat()
        latest = (state / "latest.json").lstat()
        prior = (state / "state.json").lstat()
    except OSError:
        return False
    return (
        stat.S_ISDIR(root.st_mode) and root.st_uid == 0 and root.st_gid == 0
        and not root.st_mode & 0o007
        and all(
            stat.S_ISREG(m.st_mode) and m.st_uid == MICRO_UID
            and not m.st_mode & 0o007 and m.st_size > 0
            for m in (latest, prior)
        )
    )


def micro_socket_passed(path: Path = SOCKET) -> bool:
    if path != SOCKET:
        return False
    try:
        parent = path.parent.lstat()
        data = path.lstat()
    except OSError:
        return False
    return (
        stat.S_ISDIR(parent.st_mode) and parent.st_uid == BROKER_UID
        and not parent.st_mode & 0o007
        and stat.S_ISSOCK(data.st_mode) and data.st_uid == BROKER_UID
        and not data.st_mode & 0o007
    )


def sanitized_child_environment(app: Path) -> dict[str, str]:
    return {
        "PATH": "/usr/bin:/bin",
        "HOME": "/nonexistent",
        "LANG": "C.UTF-8",
        "USER": "spotv4micro",
        "LOGNAME": "spotv4micro",
        "PYTHONPATH": str(app),
        "PYTHONNOUSERSITE": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "SPOT_V4_S8_TRUSTED_CODE_ROOT": str(app),
        "SPOT_V4_S8_PUBLIC_MARKET_SOCKET": str(SOCKET),
        "SPOT_V4_S8_MARKET_BROKER_UID": str(BROKER_UID),
    }


def lock_metadata_passed(meta: os.stat_result) -> bool:
    return (
        meta.st_uid == MICRO_UID
        and stat.S_ISREG(meta.st_mode)
        and not meta.st_mode & 0o077
    )


def execute(app: Path, *, runner=subprocess.run) -> str:
    if not identity_passed(os.geteuid(), os.getegid(), tuple(os.getgroups())):
        raise MicroDelegateRejected("MICRO_WRONG_PROCESS_IDENTITY")
    if not root_owned_release(app):
        raise MicroDelegateRejected("MICRO_RELEASE_UNTRUSTED")
    if not protected_state_passed():
        raise MicroDelegateRejected("MICRO_STATE_UNTRUSTED")
    if not micro_socket_passed():
        raise MicroDelegateRejected("MICRO_MARKET_BROKER_NOT_APPROVED")

    # A second trigger may never create a concurrent writer. Lock FD closes
    # automatically even after child timeout/exit. No lock/state is created
    # unless all trust and broker checks above passed.
    fd = os.open(str(STATE / ".delegated_worker.lock"),
                 os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        m = os.fstat(fd)
        if not lock_metadata_passed(m):
            raise MicroDelegateRejected("MICRO_WRITER_LOCK_UNTRUSTED")
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise MicroDelegateRejected("MICRO_WORKER_ALREADY_RUNNING") from exc
        child = runner(
            [sys.executable, str(app / "scripts/spot_v4_micro_sonar_observer_v1.py"),
             "--state-root", str(STATE)],
            cwd=str(app),
            env=sanitized_child_environment(app),
            check=False, capture_output=True, text=True,
            timeout=TIMEOUT_SECONDS,
        )
        if child.returncode:
            raise MicroDelegateRejected("MICRO_CHILD_FAILED")
    finally:
        os.close(fd)
    return "MICRO_DELEGATED_WORKER_PASS"


def main() -> int:
    # The release root is always a root-owned deployment setting, not an
    # arbitrary CLI path controlled by a browser or PAPER subprocess.
    root = os.environ.get("SPOT_V4_S8_TRUSTED_CODE_ROOT", "")
    try:
        result = execute(Path(root))
    except (MicroDelegateRejected, OSError, subprocess.TimeoutExpired) as exc:
        label = type(exc).__name__ if not isinstance(exc, MicroDelegateRejected) else str(exc)
        print(f"MICRO_DELEGATED_WORKER_HOLD={label}")
        return 4
    print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
