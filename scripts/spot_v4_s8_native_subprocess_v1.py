#!/usr/bin/env python3
"""S8-only native discovery subprocess isolation and bounded descendant cleanup.

Only called behind SPOT_V4_S8_TRUSTED_CODE_ROOT/exact-release verification.
Do not use on legacy scheduler. No additional network or trading authority.
"""
from __future__ import annotations

import os
import signal
import subprocess
from typing import Mapping, Sequence


def _signal_group(pgid: int, sig: signal.Signals) -> None:
    try:
        os.killpg(pgid, sig)
    except ProcessLookupError:
        pass


def run_native_group(
    argv: Sequence[str], *, env: Mapping[str, str], timeout_seconds: int,
    grace_seconds: float = 3.0,
) -> subprocess.CompletedProcess[str]:
    """Execute a Bash launcher and descendants as one killable process group.

    In the S8 shell launcher the native Python scanner is the Bash descendant.
    Timeout must terminate *both* the launcher and the child; subprocess.run()
    alone only kills the direct Bash child and can leave scanner running.
    """
    timeout = max(1, int(timeout_seconds))
    if not 0 < grace_seconds <= 10:
        raise ValueError("S8_INVALID_CLEANUP_GRACE")
    args = list(argv)
    process = subprocess.Popen(
        args, env=dict(env), stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, start_new_session=True, close_fds=True,
    )
    try:
        out, err = process.communicate(timeout=timeout)
    except BaseException:
        # On timeout (or interruption) terminate all descendants in the
        # *dedicated* process group. Never send signals to a legacy scheduler.
        _signal_group(process.pid, signal.SIGTERM)
        try:
            process.communicate(timeout=grace_seconds)
        except subprocess.TimeoutExpired:
            _signal_group(process.pid, signal.SIGKILL)
            try:
                process.communicate(timeout=grace_seconds)
            except subprocess.TimeoutExpired:
                # A previously orphaned uninterruptible child must not keep
                # this worker indefinitely. The outer systemd cgroup is the
                # independent final stop boundary.
                pass
        finally:
            _signal_group(process.pid, signal.SIGKILL)
        raise
    return subprocess.CompletedProcess(args, process.returncode, out, err)
