#!/usr/bin/env python3
from __future__ import annotations

"""Research-only DQ1B capacity-aware shadow comparison. NEVER an execution gate."""
import argparse
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import time

MODEL = "SPOT_V4_DQ1B_STORAGE_FIRST_CAPACITY_SHADOW_V1"
DATA_ROOT = Path("/mnt/bottrade-data")
MIN_DISK_GIB = 120.0
MIN_MEM_GIB = 3.0
CURRENT_MAX_LOAD1 = 1.5
# Explicit research hypotheses, not approved execution thresholds.
HYP_MAX_LOAD_PER_CPU = 0.75
HYP_MAX_CPU_PSI_SOME_AVG60_PCT = 25.0
HYP_MAX_IO_PSI_SOME_AVG60_PCT = 5.0
HYP_MAX_BUSY_PCT = 65.0
SYMBOLS = ("BTCUSDT", "ETHUSDT", "ONEUSDT", "LSKUSDT")


def read(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None


def psi_avg60(raw: str | None) -> float | None:
    if not raw:
        return None
    for line in raw.splitlines():
        if line.startswith("some "):
            for item in line.split()[1:]:
                if item.startswith("avg60="):
                    try:
                        v = float(item.split("=", 1)[1])
                        return v if math.isfinite(v) and 0 <= v <= 100 else None
                    except ValueError:
                        return None
    return None


def cpu_ticks(raw: str | None) -> tuple[int, int, int] | None:
    if raw is None:
        return None
    parts = raw.splitlines()[0].split()
    if len(parts) < 9 or parts[0] != "cpu":
        return None
    try:
        vals = [int(x) for x in parts[1:]]
    except ValueError:
        return None
    if any(v < 0 for v in vals):
        return None
    return sum(vals), vals[3], vals[4]


def interval_busy(before: tuple | None, after: tuple | None) -> float | None:
    if before is None or after is None:
        return None
    total, idle, wait = [b - a for a, b in zip(before, after)]
    if total <= 0 or idle < 0 or wait < 0 or idle + wait > total:
        return None
    return round(100 * (total - idle - wait) / total, 2)


def available_mem_bytes(raw: str | None) -> int | None:
    for line in (raw or "").splitlines():
        if line.startswith("MemAvailable:"):
            try:
                return int(line.split()[1]) * 1024
            except (ValueError, IndexError):
                return None
    return None


def storage_snapshot(root: Path) -> dict:
    try:
        st = os.statvfs(root)
        free = int(st.f_bavail * st.f_frsize)
        total = int(st.f_blocks * st.f_frsize)
        inodes = int(st.f_favail)
        inode_total = int(st.f_files)
        readonly = bool(st.f_flag & getattr(os, "ST_RDONLY", 1))
        same_dev_as_root = os.stat(root).st_dev == os.stat("/").st_dev
        return {
            "available": True, "free_bytes": free, "total_bytes": total,
            "free_inodes": inodes, "total_inodes": inode_total,
            "readonly": readonly, "same_device_as_root": same_dev_as_root,
            "existing_min_free_gib": MIN_DISK_GIB,
            "original_disk_floor_pass": free >= int(MIN_DISK_GIB * 1024**3),
            "filesystem_has_free_inodes": inodes > 0,
        }
    except OSError:
        return {
            "available": False, "free_bytes": None, "total_bytes": None,
            "free_inodes": None, "total_inodes": None, "readonly": None,
            "same_device_as_root": None, "existing_min_free_gib": MIN_DISK_GIB,
            "original_disk_floor_pass": False,
            "filesystem_has_free_inodes": False,
        }


def compare(snapshot: dict) -> dict:
    """Side-by-side evidence. A hypothetical PASS has zero execution authority."""
    storage = snapshot["storage"]
    health_known = (
        storage["available"]
        and storage["original_disk_floor_pass"]
        and storage["filesystem_has_free_inodes"]
        and storage["readonly"] is False
        and snapshot["mem_available_bytes"] is not None
        and snapshot["mem_available_bytes"] >= int(MIN_MEM_GIB * 1024**3)
        and snapshot["load1"] is not None
        and snapshot["allowed_cpus"] is not None
        and snapshot["allowed_cpus"] > 0
        and snapshot["cpu_psi_avg60_pct"] is not None
        and snapshot["io_psi_avg60_pct"] is not None
        and snapshot["cpu_busy_pct"] is not None
    )
    conditions = {
        "storage_free_and_writable": bool(
            storage["available"] and storage["original_disk_floor_pass"]
            and storage["filesystem_has_free_inodes"] and storage["readonly"] is False
        ),
        "memory_floor": bool(
            snapshot["mem_available_bytes"] is not None and
            snapshot["mem_available_bytes"] >= int(MIN_MEM_GIB * 1024**3)
        ),
        "normalized_load_hypothesis": bool(
            snapshot["load1"] is not None and snapshot["allowed_cpus"] and
            snapshot["load1"] / snapshot["allowed_cpus"] <= HYP_MAX_LOAD_PER_CPU
        ),
        "cpu_psi_hypothesis": bool(
            snapshot["cpu_psi_avg60_pct"] is not None
            and snapshot["cpu_psi_avg60_pct"] <= HYP_MAX_CPU_PSI_SOME_AVG60_PCT
        ),
        "io_psi_hypothesis": bool(
            snapshot["io_psi_avg60_pct"] is not None
            and snapshot["io_psi_avg60_pct"] <= HYP_MAX_IO_PSI_SOME_AVG60_PCT
        ),
        "cpu_busy_hypothesis": bool(
            snapshot["cpu_busy_pct"] is not None
            and snapshot["cpu_busy_pct"] <= HYP_MAX_BUSY_PCT
        ),
    }
    hypothetical_pass = bool(health_known and all(conditions.values()))
    current_load_gate_pass = (
        snapshot["load1"] is not None
        and snapshot["load1"] <= CURRENT_MAX_LOAD1
    )
    return {
        "original_load_gate_pass": current_load_gate_pass,
        "original_load1_max_unchanged": CURRENT_MAX_LOAD1,
        "storage_evidence_conditions": conditions,
        "experimental_thresholds": {
            "load_per_allowed_cpu_max": HYP_MAX_LOAD_PER_CPU,
            "cpu_psi_some_avg60_max_pct": HYP_MAX_CPU_PSI_SOME_AVG60_PCT,
            "io_psi_some_avg60_max_pct": HYP_MAX_IO_PSI_SOME_AVG60_PCT,
            "cpu_busy_max_pct": HYP_MAX_BUSY_PCT,
        },
        "experimental_evidence_complete": bool(health_known),
        "experimental_profile": (
            "RESEARCH_CANDIDATE_PASS" if hypothetical_pass
            else "RESEARCH_INCOMPLETE_OR_BLOCKED"
        ),
        "execution_authorized": False,
        "resource_policy_changed": False,
        "quiet_window_authorized": False,
    }


def sample(data_root: Path = DATA_ROOT, duration: float = 1.0) -> dict:
    if not 0 <= duration <= 3:
        raise ValueError("DURATION_OUT_OF_RANGE_0_TO_3")
    allowed = None
    try:
        allowed = len(os.sched_getaffinity(0))
    except (OSError, AttributeError):
        allowed = os.cpu_count()
    try:
        load1 = os.getloadavg()[0]
        if not math.isfinite(load1) or load1 < 0:
            load1 = None
    except (OSError, ValueError):
        load1 = None
    first = cpu_ticks(read(Path("/proc/stat")))
    time.sleep(duration)
    second = cpu_ticks(read(Path("/proc/stat")))
    evidence = {
        "model": MODEL,
        "sampled_at_utc": datetime.now(timezone.utc).isoformat(),
        "sampling_seconds": duration,
        "data_root": str(data_root),
        "load1": load1,
        "allowed_cpus": allowed,
        "load1_per_allowed_cpu": round(load1 / allowed, 4)
            if load1 is not None and allowed and allowed > 0 else None,
        "cpu_busy_pct": interval_busy(first, second),
        "cpu_psi_avg60_pct": psi_avg60(read(Path("/proc/pressure/cpu"))),
        "io_psi_avg60_pct": psi_avg60(read(Path("/proc/pressure/io"))),
        "mem_available_bytes": available_mem_bytes(read(Path("/proc/meminfo"))),
        "storage": storage_snapshot(data_root),
        "archive_write": False,
        "network_requests": False,
        "scheduler_mutation": False,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }
    evidence["comparison"] = compare(evidence)
    return evidence


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--duration-seconds", type=float, default=1.0)
    args = p.parse_args()
    print(json.dumps(sample(duration=args.duration_seconds), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
