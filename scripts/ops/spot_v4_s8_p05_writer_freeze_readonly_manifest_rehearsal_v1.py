#!/usr/bin/env python3
"""S8 P0.5: read-only unit provenance and memory-only freeze/restore rehearsal.

No root use, no shell, no file mutations, no service/timer start/stop, no
production state reads. Even green checks never authorize freeze/quarantine.
"""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time
from typing import Any, Callable

MODEL = "SPOT_V4_S8_P05_FREEZE_READINESS_READONLY_V1"

# Confirmed live fragments and hashes from 2026-10-11 10:17 UTC inspection.
PINNED_FRAGMENTS = {
    "spot-v4-unified-bs-v1.service": "6851a3e84ed5d4b70259e11d9cad786897e650f4041c9d4f57614da17730b872",
    "spot-v4-unified-bs-v1.timer": "cd683b92d01b8e406e57d524076d1df69ca9fb48bc932aedc85ab7c3dd082767",
    "spot-v4-canonical-signal-dev-paper-v1.service": "e5358f7a5de1e5066207efe1b04d88026a30617853fb7c79a62b78df8beb8cdf",
    "spot-v4-canonical-signal-dev-paper-v1.timer": "8c4bfa882438cee79a7fef51475f65f8d70aeb438bfdde54c7a3c7548b4734cd",
    "spot-v4-storage-housekeeping.service": "2222cf93c7928c00375947e3bbec2e8bb13a9015ae36e942216168b533eaf8e2",
    "spot-v4-storage-housekeeping.timer": "29bf1018cf1198e2de99f9c2af846c1b85568ed49a1eb9d0f6278a41c2ecf072",
}
CANDIDATE_TIMER_SCOPE = (
    "spot-v4-unified-bs-v1.timer",
    "spot-v4-canonical-signal-dev-paper-v1.timer",
    "spot-v4-storage-housekeeping.timer",
)
EXPECTED_ACTIVE_SPOT_TIMERS = frozenset((
    "spot-v4-unified-bs-v1.timer",
    "spot-v4-canonical-signal-dev-paper-v1.timer",
    "spot-v4-storage-housekeeping.timer",
    "spot-v4-a2-incremental-refresh-v1.timer",
    "spot-v4-account-performance-v2-reconcile.timer",
    "spot-v4-account-performance-v2.timer",
    "spot-v4-custom-signal-v1.timer",
    "spot-v4-fred-daily-v1.timer",
    "spot-v4-taker-flow-forward-cycle-v1.timer",
))
UNIT_NAME = re.compile(r"^spot-v4-[a-z0-9-]+\.(service|timer)$")


class FreezeBlocked(RuntimeError):
    pass


def _systemctl(*args: str) -> str:
    p = subprocess.run(["systemctl", *args], check=False,
                       capture_output=True, text=True, timeout=8)
    if p.returncode:
        raise FreezeBlocked("SYSTEMCTL_READ_FAILED")
    return p.stdout


def _properties(text: str) -> dict[str, str]:
    return dict(row.split("=", 1) for row in text.splitlines() if "=" in row)


def _pinned_fragment(path: Path, expected: str) -> dict[str, Any]:
    s = path.lstat()
    if not stat.S_ISREG(s.st_mode) or stat.S_ISLNK(s.st_mode):
        raise FreezeBlocked("UNIT_FRAGMENT_NOT_REGULAR")
    if s.st_uid != 0 or s.st_mode & 0o022:
        raise FreezeBlocked("UNIT_FRAGMENT_OWNER_OR_PERMISSIONS")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return {
        "hash_matches_pin": digest == expected,
        "sha256": digest,
        "uid": s.st_uid,
        "mode": stat.S_IMODE(s.st_mode),
    }


def snapshot(*, reader: Callable[..., str] = _systemctl,
             file_root: Path = Path("/etc/systemd/system")) -> dict[str, Any]:
    if os.geteuid() == 0:
        # A production inventory does NOT require root. Never run code loaded
        # from UID994-writable Git staging as root.
        raise FreezeBlocked("NONROOT_READONLY_SURVEY_ONLY")
    units = {}
    for name, expected in sorted(PINNED_FRAGMENTS.items()):
        props = _properties(reader(
            "show", name, "-p", "ActiveState", "-p", "SubState",
            "-p", "UnitFileState", "-p", "FragmentPath",
            "-p", "DropInPaths", "-p", "MainPID", "--no-pager"))
        path = file_root/name
        expected_path = str(path)
        if props.get("FragmentPath") != expected_path or props.get("DropInPaths"):
            raise FreezeBlocked("UNPINNED_UNIT_SOURCE_OR_DROPIN")
        units[name] = {
            "active": props.get("ActiveState","UNKNOWN"),
            "substate": props.get("SubState","UNKNOWN"),
            "unit_file_state": props.get("UnitFileState","UNKNOWN"),
            "main_pid_present": (
                props.get("MainPID","0").isdigit()
                and int(props.get("MainPID","0")) > 0),
            "fragment": _pinned_fragment(path, expected),
        }
    raw = reader("list-timers","--all","--no-legend","--no-pager")
    discovered = set()
    for line in raw.splitlines():
        for token in line.split():
            if UNIT_NAME.fullmatch(token) and token.endswith(".timer"):
                discovered.add(token)
    active = set()
    for name in discovered:
        props = _properties(reader("show",name,"-p","ActiveState","--no-pager"))
        if props.get("ActiveState") == "active":
            active.add(name)
    unknown = sorted(active - EXPECTED_ACTIVE_SPOT_TIMERS)
    missing = sorted(EXPECTED_ACTIVE_SPOT_TIMERS - active)
    return {
        "units": units,
        "active_spot_timers": sorted(active),
        "unknown_active_spot_timers": unknown,
        "missing_expected_active_spot_timers": missing,
        "scheduler_unit_count": len(discovered),
        "every_known_fragment_matches_pin": all(
            u["fragment"]["hash_matches_pin"] for u in units.values()),
        "timer_owner_mapping_complete": False,  # Additional root/user cron unknown.
        "all_writers_frozen": False,
        "production_freeze_authorized": False,
    }


def fingerprint(snapshot_result: dict) -> str:
    # No PID values, environment or credential material are stored.
    return hashlib.sha256(
        json.dumps(snapshot_result, sort_keys=True,
                   separators=(",", ":")).encode()).hexdigest()


def synthetic_freeze_restore_fixture(
    initial: dict[str, str], *, fail_at: int | None = None,
) -> dict[str, Any]:
    """In-memory ONLY; no systemctl commands or production filesystem writes.

    Fail injection at a timer stage proves restoring the *prior* active states,
    including timers already inactive. This is NOT a production freeze rehearsal.
    """
    if not isinstance(initial, dict) or set(initial) != set(CANDIDATE_TIMER_SCOPE):
        raise FreezeBlocked("MISSING_EXACT_CANDIDATE_TIMER_SCOPE")
    if any(v not in ("active", "inactive") for v in initial.values()):
        raise FreezeBlocked("UNKNOWN_INITIAL_TIMER_STATE")
    if fail_at is not None and (not isinstance(fail_at, int) or
                                not 0 <= fail_at < len(CANDIDATE_TIMER_SCOPE)):
        raise FreezeBlocked("INVALID_FAILURE_INJECTION")
    state = deepcopy(initial)
    original_hash = fingerprint(initial)
    changed = []
    failure = False
    try:
        for i, name in enumerate(CANDIDATE_TIMER_SCOPE):
            if fail_at == i:
                raise FreezeBlocked("SYNTHETIC_TIMER_FREEZE_FAILURE")
            state[name] = "inactive"
            changed.append(name)
        # A no-live-writer claim CANNOT follow: this only models timers.
        assert all(state[n] == "inactive" for n in CANDIDATE_TIMER_SCOPE)
    except FreezeBlocked:
        failure = True
    finally:
        for name in reversed(changed):
            state[name] = initial[name]
    return {
        "synthetic_only": True,
        "failure_injected": failure,
        "prior_timer_state_hash": original_hash,
        "restored_timer_state_hash": fingerprint(state),
        "all_prior_timer_states_restored": state == initial,
        "production_timers_touched": False,
        "real_writer_freeze_tested": False,
        "real_restore_rehearsed": False,
    }


def observe(*, reader: Callable[..., str] = _systemctl,
            file_root: Path = Path("/etc/systemd/system"),
            sleep_fn: Callable[[float], None] = time.sleep) -> dict[str, Any]:
    prior = snapshot(reader=reader, file_root=file_root)
    sleep_fn(1.0)
    after = snapshot(reader=reader, file_root=file_root)
    snapshots_match = fingerprint(prior) == fingerprint(after)
    rehearsal = synthetic_freeze_restore_fixture({
        name: prior["units"][name]["active"] for name in CANDIDATE_TIMER_SCOPE
    }) if all(prior["units"][name]["active"] in ("active","inactive")
              for name in CANDIDATE_TIMER_SCOPE) else None
    return {
        "model": MODEL,
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "snapshot": after,
        "two_pass_metadata_stable": snapshots_match,
        "synthetic_rehearsal": rehearsal,
        "all_active_writers_drained": False,
        "live_file_descriptors_zero_attested": False,
        "cron_writers_covered": False,
        "coordinated_freeze_performed": False,
        "snapshot_atomic": False,
        "ledger_and_dedup_restored": False,
        "production_quarantine_performed": False,
        "s8_cutover_authorized": False,
        "verdict": "NO_GO_PRODUCTION_FREEZE_AND_ROLLBACK_UNATTESTED",
    }


def main() -> int:
    if len(sys.argv) != 1:
        print(json.dumps({"verdict":"BLOCKED_READONLY_NO_ARGUMENTS"}))
        return 42
    try:
        result = observe()
    except Exception as exc:
        result = {
            "model": MODEL,
            "verdict": "BLOCKED_INCOMPLETE_PREVIEW",
            "error_class": type(exc).__name__,
            "coordinated_freeze_performed": False,
            "production_quarantine_performed": False,
            "s8_cutover_authorized": False,
        }
    print(json.dumps(result, sort_keys=True, indent=2))
    return 4


if __name__ == "__main__":
    raise SystemExit(main())
