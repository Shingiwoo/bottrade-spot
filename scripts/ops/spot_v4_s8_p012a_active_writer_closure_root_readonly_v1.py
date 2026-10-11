"""S8 P0.12A root-private, READ-ONLY active-writer and state-root coverage census.

No timer/systemd modifications, copies, cleanup, restoration, network or exchange I/O.
Run ONLY as SHA256-verified copy installed in root-owned mode 0700 directory.
Every execution returns exit 4 / NO_GO; this program cannot authorize cutover.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import subprocess
import sys
from pathlib import Path

APP = Path("/home/coin_screener_v4_0_0_rc1_1")
RESEARCH = APP / "research"
PROTECTED = Path("/opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1")
LIVE_SOURCES = {
    "spot_v4_strategy_matrix_shadow_v1.py":
        "5ad518c9f6f713e1c44953d12947f39f5a10fa64402524c7e348fc10a84f57ea",
    "spot_v4_canonical_signal_dev_paper_v1.py":
        "db41daaa202d18733ec2b6f7a98cf186bbcf7d221abb83c988273e65562813e3",
}
CORE_TIMERS = (
    "spot-v4-unified-bs-v1.timer",
    "spot-v4-canonical-signal-dev-paper-v1.timer",
    "spot-v4-storage-housekeeping.timer",
)
ROOT_PATTERN = re.compile(r"\bspot_v4_[a-z0-9_]+_v[0-9]+\b")
TIMER_PATTERN = re.compile(r"(?<!\S)(spot-[A-Za-z0-9_.-]+\.timer)(?!\S)")
MAX_SOURCE = 2_000_000
MAX_PROC = 20000


def safe_source_domains(source_text: str) -> tuple[str, ...]:
    """Candidate path names; regex matches are NOT evidence of active writers."""
    return tuple(sorted(set(ROOT_PATTERN.findall(source_text))))


def timer_names(text: str) -> tuple[str, ...]:
    return tuple(sorted(set(TIMER_PATTERN.findall(text))))


def count_cron_lines(text: str, sensitive_roots: tuple[str, ...]) -> dict:
    lines = [
        x.strip() for x in text.splitlines()
        if x.strip() and not x.lstrip().startswith("#")
    ]
    matched = sum(any(root in line for root in sensitive_roots) for line in lines)
    return {
        "total_executable_entries": len(lines),
        "direct_sensitive_root_references": matched,
        # Indirection is NOT closed by absence of a literal path.
        "indirection_not_resolved": True,
    }


def run(*args: str) -> str:
    out = subprocess.run(
        list(args), text=True, capture_output=True, timeout=12, check=False,
    )
    if out.returncode and args[0] == "systemctl":
        raise RuntimeError("SYSTEMCTL_METADATA_NOT_AVAILABLE")
    return out.stdout


def source_scan() -> tuple[list[str], dict]:
    roots = set()
    fingerprints = {}
    for name, expected in LIVE_SOURCES.items():
        p = APP / "app/scripts" / name
        info = p.stat(follow_symlinks=False)
        if not stat.S_ISREG(info.st_mode) or info.st_size <= 0 or info.st_size > MAX_SOURCE:
            raise RuntimeError("LIVE_SOURCE_UNSAFE")
        raw = p.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        fingerprints[name] = {"sha256_match": digest == expected}
        if digest != expected:
            raise RuntimeError("LIVE_SOURCE_DRIFT")
        roots.update(safe_source_domains(raw.decode("utf-8")))
    return sorted(roots), fingerprints


def cron_census() -> dict:
    paths = [
        Path("/var/spool/cron/crontabs/root"),
        Path("/etc/crontab"),
    ]
    d = Path("/etc/cron.d")
    if d.exists():
        paths.extend(p for p in d.iterdir() if p.is_file() and not p.is_symlink())
    totals = {"files_examined": 0, "executable_entries": 0,
              "direct_sensitive_root_references": 0,
              "indirection_not_resolved": True}
    for p in paths:
        if not p.exists():
            continue
        info = p.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_size > 500_000:
            raise RuntimeError("CRON_UNSAFE_FILE")
        text = p.read_text(errors="replace")
        one = count_cron_lines(text, (str(APP), str(PROTECTED),
                                     "spot_v4_signal_dev_paper_v1",
                                     "spot_v4_unified_opportunity_v1"))
        totals["files_examined"] += 1
        totals["executable_entries"] += one["total_executable_entries"]
        totals["direct_sensitive_root_references"] += one["direct_sensitive_root_references"]
    return totals


def live_writable_fds() -> dict:
    """Observe writable FD targets; zero observed does NOT prove no future writers."""
    result = {"pids_checked": 0, "writable_fd_matches": 0,
              "matching_processes": 0, "scan_errors": 0,
              "by_domain": {}}
    observed_pids = set()
    scopes = (str(RESEARCH) + "/", str(PROTECTED) + "/")
    for entry in Path("/proc").iterdir():
        if not entry.name.isdecimal():
            continue
        if result["pids_checked"] >= MAX_PROC:
            raise RuntimeError("PROC_SCAN_BOUNDS")
        result["pids_checked"] += 1
        fd_dir = entry / "fd"
        try:
            fds = list(fd_dir.iterdir())
        except (PermissionError, FileNotFoundError, ProcessLookupError):
            result["scan_errors"] += 1
            continue
        for fd in fds[:2000]:
            try:
                target = os.readlink(fd)
                if not any(target.startswith(s) for s in scopes):
                    continue
                fdinfo = (entry / "fdinfo" / fd.name).read_text(errors="replace")
                match = re.search(r"^flags:\s+([0-7]+)\s*$", fdinfo, re.MULTILINE)
                if not match or (int(match.group(1), 8) & os.O_ACCMODE) == os.O_RDONLY:
                    continue
                result["writable_fd_matches"] += 1
                observed_pids.add(entry.name)
                relative = target[len(scopes[0]):] if target.startswith(scopes[0]) else "protected_micro"
                domain = relative.split("/", 1)[0]
                result["by_domain"][domain] = result["by_domain"].get(domain, 0) + 1
            except (OSError, ValueError):
                result["scan_errors"] += 1
    result["matching_processes"] = len(observed_pids)
    return result


def inspect_root() -> dict:
    if os.geteuid() != 0:
        raise PermissionError("ROOT_REQUIRED")
    domains, hashes = source_scan()
    rows = run("systemctl", "list-timers", "--all", "--no-legend", "--plain", "--no-pager")
    spot_timers = timer_names(rows)
    states = {}
    for timer in spot_timers:
        s = run("systemctl", "show", timer,
                "-p", "ActiveState,UnitFileState,Triggers")
        vals = dict(z.split("=", 1) for z in s.splitlines() if "=" in z)
        states[timer] = {"active": vals.get("ActiveState") == "active",
                         "enabled": vals.get("UnitFileState") == "enabled",
                         "triggers_service": vals.get("Triggers", "")[:180]}
    roots = {}
    for domain in domains:
        p = RESEARCH / domain
        try:
            info = p.lstat()
            roots[domain] = "DIR" if stat.S_ISDIR(info.st_mode) else "NON_DIR"
        except FileNotFoundError:
            roots[domain] = "MISSING"
    protected = {}
    for name in ("latest.json", "state.json"):
        p = PROTECTED / name
        try:
            st = p.lstat()
            protected[name] = {
                "regular": stat.S_ISREG(st.st_mode),
                "uid": st.st_uid, "size": st.st_size,
                "nlink_one": st.st_nlink == 1,
            }
        except FileNotFoundError:
            protected[name] = {"present": False}
    cron = cron_census()
    fd = live_writable_fds()
    return {
        "model": "S8_P012A_ROOT_WRITER_CENSUS_READ_ONLY_V1",
        "source_hashes": hashes,
        "source_named_research_roots": roots,
        "source_named_root_count": len(roots),
        "live_spot_timers": states,
        "core_timers_present": all(x in states for x in CORE_TIMERS),
        "cron": cron,
        "writable_fd_observation": fd,
        "protected_micro_pair_metadata": protected,
        "note": "Source names are candidates; cron indirection and timer child write paths are NOT closed.",
        "writer_graph_closed": False,
        "consistent_backup_verified": False,
        "isolated_restore_verified": False,
        "s8_paper_cutover_authorized": False,
        "production_mutation": False,
    }


def main() -> int:
    if len(sys.argv) != 1:
        print("BLOCKED_UNEXPECTED_ARGS")
        return 42
    if os.geteuid() != 0:
        print("BLOCKED_ROOT_REQUIRED")
        return 40
    try:
        data = inspect_root()
        print(json.dumps(data, sort_keys=True, separators=(",", ":")))
    except Exception as exc:
        # No root path, source line, cron content or privileged exception messages.
        print(json.dumps({"model": "S8_P012A_ROOT_WRITER_CENSUS_READ_ONLY_V1",
                          "error_type": type(exc).__name__,
                          "writer_graph_closed": False,
                          "s8_paper_cutover_authorized": False}))
    return 4


if __name__ == "__main__":
    raise SystemExit(main())
