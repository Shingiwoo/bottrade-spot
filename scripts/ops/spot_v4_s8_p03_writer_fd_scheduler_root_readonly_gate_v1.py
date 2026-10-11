#!/usr/bin/env python3
"""S8 P0.3 root-only, metadata-only, FAIL-CLOSED Sonar writer/FD/scheduler survey.

No quarantine, delete, chmod, chown, process stop, timer edit or state write.
Only an operator may run a SHA256-pinned root-private copy, never a UID994
mutable script as root. This is a diagnostic NO-GO gate, NOT a freeze tool.
"""
from __future__ import annotations

from collections import Counter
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

MODEL = "S8_P03_WRITER_FD_SCHEDULER_ROOT_READONLY_GATE_V1"
STATE = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_unified_attention_sonar_v1"
)
PROC = Path("/proc")
TMP_RE = re.compile(
    r"^\.(?:forward_state|forward_latest|forward_v2_state|forward_v2_latest)\.json\.(\d+)\.tmp$"
)
UNITS = (
    "spot-v4-unified-bs-v1.service",
    "spot-v4-unified-bs-v1.timer",
    "spot-v4-canonical-signal-dev-paper-v1.service",
    "spot-v4-canonical-signal-dev-paper-v1.timer",
    "spot-v4-storage-housekeeping.service",
    "spot-v4-storage-housekeeping.timer",
)
MAX_PROCESSES = 100000
MAX_FDS = 500000
MAX_ENTRIES = 10000


class FailClosed(RuntimeError):
    pass


def _stat_dir(path: Path) -> os.stat_result:
    st = path.lstat()
    if not stat.S_ISDIR(st.st_mode) or stat.S_ISLNK(st.st_mode):
        raise FailClosed("NOT_A_TRUSTED_DIRECTORY")
    return st


def state_inventory(root: Path, *, proc: Path, now: float) -> dict:
    _stat_dir(root)
    temp_count = temp_bytes = candidate_count = candidate_bytes = 0
    excluded = Counter()
    identities = set()
    files = []
    for index, entry in enumerate(sorted(root.iterdir(), key=lambda f: f.name)):
        if index >= MAX_ENTRIES:
            raise FailClosed("STATE_ENTRY_LIMIT")
        if not entry.name.endswith(".tmp"):
            continue
        st = entry.lstat()
        temp_count += 1
        temp_bytes += st.st_size
        identities.add((st.st_dev, st.st_ino))
        m = TMP_RE.fullmatch(entry.name)
        reasons = []
        if m is None:
            reasons.append("UNKNOWN_NAME")
        if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:
            reasons.append("UNSAFE_LINK_OR_TYPE")
        if st.st_uid != 0:
            reasons.append("UNEXPECTED_OWNER")
        if now - st.st_mtime < 86400:
            reasons.append("RECENT")
        if m is not None and (proc / m.group(1)).exists():
            reasons.append("PID_PRESENT")
        if reasons:
            excluded.update(reasons)
        else:
            candidate_count += 1
            candidate_bytes += st.st_size
        # Metadata only. Do not open any Sonar content.
        files.append((entry.name, st.st_dev, st.st_ino, st.st_uid, st.st_mode,
                      st.st_nlink, st.st_size, st.st_mtime_ns, st.st_ctime_ns))
    fingerprint = hashlib.sha256(
        json.dumps(files, separators=(",", ":"), ensure_ascii=True).encode()
    ).hexdigest()
    return {
        "temp_count": temp_count,
        "temp_bytes": temp_bytes,
        "old_candidate_count": candidate_count,
        "old_candidate_bytes": candidate_bytes,
        "excluded_reasons": dict(excluded),
        "metadata_sha256": fingerprint,
        "temp_file_identities": identities,  # Internal only, NEVER JSON serialize.
    }


def fd_error_bucket(exc: OSError, process_dir: Path) -> str:
    """Classify a scan race/permission problem without exposing PID/command."""
    if isinstance(exc, PermissionError):
        return "ACCESS_DENIED"
    if isinstance(exc, (FileNotFoundError, ProcessLookupError)):
        # /proc can disappear during listdir -> readlink/stat.
        return "PROCESS_VANISHED" if not process_dir.exists() else "FD_ENTRY_VANISHED"
    return "OTHER_OS_ERROR"


def fd_survey(proc: Path, root: Path, identities: set[tuple[int, int]]) -> dict:
    """Read /proc links and stat FD inodes; never open FD data or environ."""
    _stat_dir(proc)
    prefix = str(root.resolve(strict=True)).rstrip("/") + "/"
    seen_proc = seen_fd = root_fd = other_state_fd = 0
    unreadable = 0
    error_categories: Counter[str] = Counter()
    cwd_errors: Counter[str] = Counter()
    linked_temp = 0
    cwd_in_state = 0
    pids_with_temp_fds = set()
    for item in proc.iterdir():
        if not item.name.isdecimal():
            continue
        seen_proc += 1
        if seen_proc > MAX_PROCESSES:
            raise FailClosed("PROC_COUNT_LIMIT")
        try:
            cwd = os.readlink(item / "cwd")
            if cwd == str(root) or cwd.startswith(prefix):
                cwd_in_state += 1
        except OSError as exc:
            cwd_errors[fd_error_bucket(exc, item)] += 1
            # CWD evidence is auxiliary; no open-FD or freeze claim follows.
        try:
            fd_items = list((item / "fd").iterdir())
        except OSError as exc:
            # Process races are distinguished from access failures, but ALL
            # gaps remain fail-closed. A disappeared process isn't proof
            # that a new process/writer cannot start after the scan.
            unreadable += 1
            error_categories["FD_DIRECTORY_" + fd_error_bucket(exc, item)] += 1
            continue
        for fd in fd_items:
            seen_fd += 1
            if seen_fd > MAX_FDS:
                raise FailClosed("PROC_FD_COUNT_LIMIT")
            try:
                target = os.readlink(fd)
                if target.startswith(prefix):
                    root_fd += 1
                    st = fd.stat()  # metadata, no read of file contents
                    if (st.st_dev, st.st_ino) in identities:
                        linked_temp += 1
                        pids_with_temp_fds.add(item.name)
                    else:
                        other_state_fd += 1
                else:
                    # Path may be renamed/unlinked: identity still matches.
                    st = fd.stat()
                    if (st.st_dev, st.st_ino) in identities:
                        linked_temp += 1
                        pids_with_temp_fds.add(item.name)
            except OSError as exc:
                unreadable += 1
                error_categories["FD_ENTRY_" + fd_error_bucket(exc, item)] += 1
                continue
    return {
        "processes_observed": seen_proc,
        "fds_checked": seen_fd,
        "fds_pointing_inside_state": root_fd,
        "fds_pointing_to_temp_inodes": linked_temp,
        "processes_holding_temp_fds": len(pids_with_temp_fds),
        "other_state_fds": other_state_fd,
        "process_cwd_inside_state": cwd_in_state,
        "unreadable_or_raced_entries": unreadable,
        "fd_error_categories": dict(sorted(error_categories.items())),
        "cwd_error_categories": dict(sorted(cwd_errors.items())),
        "fd_survey_zero_gap": unreadable == 0,
        "complete": unreadable == 0,
        "open_fd_zero_claim": False,  # NO finite /proc snapshot proves freeze.
    }


def _run_output(args: list[str], *, timeout: int = 5) -> str:
    p = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    if p.returncode != 0:
        raise FailClosed("SCHEDULER_QUERY_FAILED")
    return p.stdout


def scheduler_survey() -> dict:
    """Names/states and SHA of sources only. Never print crontab commands."""
    timer_listing = _run_output([
        "systemctl", "list-timers", "--all", "--no-legend", "--no-pager"
    ], timeout=6)
    active_timers = []
    timer_names = set()
    # Extract only unit names, no arbitrary text or untrusted ExecStart payload.
    for line in timer_listing.splitlines():
        for token in line.split():
            if token.startswith("spot-v4-") and token.endswith(".timer"):
                timer_names.add(token)
    for timer in sorted(timer_names):
        status = _run_output([
            "systemctl", "show", timer, "-p", "ActiveState", "--no-pager"
        ])
        if "ActiveState=active" in status.splitlines():
            active_timers.append(timer)
    units = []
    for unit in UNITS:
        rows = _run_output([
            "systemctl", "show", unit, "-p", "ActiveState",
            "-p", "FragmentPath", "-p", "DropInPaths", "--no-pager"
        ])
        props = dict(line.split("=", 1) for line in rows.splitlines() if "=" in line)
        file = props.get("FragmentPath", "")
        if not file.startswith("/etc/systemd/system/"):
            raise FailClosed("UNTRUSTED_UNIT_FRAGMENT")
        fragment = Path(file)
        st = fragment.lstat()
        if not stat.S_ISREG(st.st_mode) or st.st_uid != 0 or st.st_mode & 0o022:
            raise FailClosed("UNTRUSTED_UNIT_FILE")
        units.append({
            "unit": unit,
            "active": props.get("ActiveState", "UNKNOWN"),
            "fragment_sha256": hashlib.sha256(fragment.read_bytes()).hexdigest(),
            "has_dropins": bool(props.get("DropInPaths", "")),
        })
    crons = {}
    # Checking only per-system and root crontab metadata; doesn't attest
    # third-party orchestrators or every user crontab, hence NO-GO.
    paths = [Path("/etc/crontab")] + sorted(Path("/etc/cron.d").glob("*"))
    for path in paths:
        try:
            s = path.lstat()
            if not stat.S_ISREG(s.st_mode) or stat.S_ISLNK(s.st_mode):
                continue
            data = path.read_bytes()
            crons[path.name] = {
                "sha256": hashlib.sha256(data).hexdigest(),
                "sonar_or_unified_refs": data.count(b"spot_v4_unified_attention_sonar")
                 + data.count(b"spot-v4-unified-bs"),
            }
        except OSError:
            crons[path.name] = {"error": "UNREADABLE"}
    try:
        root_cron = _run_output(["crontab", "-u", "root", "-l"])
        crons["ROOT_CRONTAB"] = {
            "sha256": hashlib.sha256(root_cron.encode()).hexdigest(),
            "sonar_or_unified_refs": root_cron.count("spot_v4_unified_attention_sonar")
            + root_cron.count("spot-v4-unified-bs"),
        }
    except (FailClosed, FileNotFoundError, subprocess.TimeoutExpired):
        crons["ROOT_CRONTAB"] = {"status": "UNAVAILABLE_OR_NOT_SET"}
    return {
        "known_units": units,
        "enumerated_spot_v4_timers": len(timer_names),
        "active_spot_v4_timers": active_timers,
        "cron_metadata": crons,
        "all_writer_scheduler_owners_attested": False,
    }


def report(state_root: Path = STATE, proc_root: Path = PROC,
           *, gap_seconds: float = 1.0) -> dict:
    if not (0 <= gap_seconds <= 5):
        raise FailClosed("GAP_INVALID")
    first = state_inventory(state_root, proc=proc_root, now=time.time())
    fd1 = fd_survey(proc_root, state_root, first["temp_file_identities"])
    time.sleep(gap_seconds)
    second = state_inventory(state_root, proc=proc_root, now=time.time())
    fd2 = fd_survey(proc_root, state_root, second["temp_file_identities"])
    scheduler = scheduler_survey()
    first.pop("temp_file_identities")
    second.pop("temp_file_identities")
    return {
        "model": MODEL,
        "at_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "ROOT_METADATA_READONLY_NO_REMEDIATION",
        "state": second,
        "stable_between_scans": first["metadata_sha256"] == second["metadata_sha256"],
        "fd_first": fd1,
        "fd_second": fd2,
        "scheduler": scheduler,
        "root_only": True,
        "all_writers_frozen": False,
        "open_fd_zero_attested": False,
        "real_quarantine_performed": False,
        "restore_rehearsed": False,
        "s8_cutover_authorized": False,
        "verdict": "BLOCKED_WRITER_FREEZE_AND_RECOVERY_NOT_ATTESTED",
    }


def main() -> int:
    if os.geteuid() != 0:
        print(json.dumps({"verdict":"BLOCKED_ROOT_REQUIRED",
                          "real_quarantine_performed":False,
                          "s8_cutover_authorized":False}))
        return 40
    if len(sys.argv) != 1:
        print(json.dumps({"verdict":"BLOCKED_NO_MUTATING_CLI"}))
        return 42
    try:
        result = report()
    except Exception as exc:
        result = {
            "verdict":"BLOCKED_INCOMPLETE_READONLY_SURVEY",
            "error_class":type(exc).__name__,
            "all_writers_frozen":False,
            "open_fd_zero_attested":False,
            "real_quarantine_performed":False,
            "s8_cutover_authorized":False,
        }
    print(json.dumps(result, indent=2, sort_keys=True))
    return 4  # Intentionally never authorizes quarantine or cutover.


if __name__ == "__main__":
    raise SystemExit(main())
