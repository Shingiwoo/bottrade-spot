#!/usr/bin/env python3
from __future__ import annotations

"""DQ1B read-only host/cgroup capacity evidence. Never authorizes backfill."""

import argparse
from datetime import UTC, datetime
import json
import math
import os
from pathlib import Path
import re
import shutil
import time

MODEL = "SPOT_V4_CAPITAL_ROTATION_DQ1B_CAPACITY_AUDIT_V1"
DEFAULT_DATA_ROOT = Path("/mnt/bottrade-data")
CGROUP_ROOT = Path("/sys/fs/cgroup")
SERVICES = (
    "spot-v4-unified-bs-v1.service",
    "fresh-rotation-web.service",
)
LOAD_POLICY_UNCHANGED = 1.5


def _read(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None


def parse_pressure(raw: str | None) -> dict:
    """Missing PSI must stay null, never silently mean zero pressure."""
    out: dict = {"some": None, "full": None}
    if not raw:
        return out
    for line in raw.splitlines():
        match = re.match(
            r"^(some|full)\s+avg10=([0-9.]+)\s+avg60=([0-9.]+)"
            r"\s+avg300=([0-9.]+)\s+total=(\d+)\s*$", line.strip()
        )
        if not match:
            continue
        try:
            values = [float(match.group(i)) for i in (2, 3, 4)]
            if not all(math.isfinite(v) and 0.0 <= v <= 100.0
                       for v in values):
                continue
            out[match.group(1)] = {
                "avg10_pct": values[0],
                "avg60_pct": values[1],
                "avg300_pct": values[2],
                "total_microseconds": int(match.group(5)),
            }
        except ValueError:
            continue
    return out


def parse_cpu_totals(raw: str | None) -> dict | None:
    if not raw:
        return None
    line = raw.splitlines()[0].split()
    if not line or line[0] != "cpu" or len(line) < 9:
        return None
    try:
        values = [int(v) for v in line[1:]]
        if any(v < 0 for v in values):
            return None
    except ValueError:
        return None
    return {
        "total_ticks": sum(values),
        "idle_ticks": values[3],
        "iowait_ticks": values[4],
        "steal_ticks": values[7],
    }


def cpu_interval(first: dict | None, second: dict | None) -> dict:
    if first is None or second is None:
        return {"busy_pct": None, "idle_pct": None, "iowait_pct": None}
    dt = second["total_ticks"] - first["total_ticks"]
    if dt <= 0:
        return {"busy_pct": None, "idle_pct": None, "iowait_pct": None}
    idle = second["idle_ticks"] - first["idle_ticks"]
    iowait = second["iowait_ticks"] - first["iowait_ticks"]
    if idle < 0 or iowait < 0 or idle + iowait > dt:
        return {"busy_pct": None, "idle_pct": None, "iowait_pct": None}
    return {
        "busy_pct": round(100 * (dt - idle - iowait) / dt, 2),
        "idle_pct": round(100 * idle / dt, 2),
        "iowait_pct": round(100 * iowait / dt, 2),
    }


def parse_cpu_quota(raw: str | None) -> dict:
    if not raw:
        return {"quota_cpu_equivalents": None, "quota_mode": "UNAVAILABLE"}
    tokens = raw.strip().split()
    if len(tokens) != 2:
        return {"quota_cpu_equivalents": None, "quota_mode": "UNPARSEABLE"}
    if tokens[0] == "max":
        return {"quota_cpu_equivalents": None, "quota_mode": "UNLIMITED"}
    try:
        quota, period = map(int, tokens)
        if quota <= 0 or period <= 0:
            raise ValueError
        return {"quota_cpu_equivalents": round(quota / period, 4),
                "quota_mode": "LIMITED"}
    except ValueError:
        return {"quota_cpu_equivalents": None, "quota_mode": "UNPARSEABLE"}


def _cpu_stat(raw: str | None) -> dict:
    if raw is None:
        return {"nr_throttled": None, "throttled_usec": None,
                "nr_periods": None}
    data: dict = {}
    for line in raw.splitlines():
        parts = line.split()
        if len(parts) != 2 or parts[0] not in (
            "nr_periods", "nr_throttled", "throttled_usec"
        ):
            continue
        try:
            data[parts[0]] = int(parts[1])
        except ValueError:
            pass
    return {key: data.get(key) for key in
            ("nr_periods", "nr_throttled", "throttled_usec")}


def _cgroup_summary(path: Path) -> dict:
    return {
        "cgroup_present": path.is_dir(),
        "cpu_quota": parse_cpu_quota(_read(path / "cpu.max")),
        "cpu_stat_cumulative": _cpu_stat(_read(path / "cpu.stat")),
        "cpu_pressure": parse_pressure(_read(path / "cpu.pressure")),
    }


def _available_memory_bytes() -> int | None:
    raw = _read(Path("/proc/meminfo"))
    if raw is None:
        return None
    for line in raw.splitlines():
        if line.startswith("MemAvailable:"):
            try:
                return int(line.split()[1]) * 1024
            except (IndexError, ValueError):
                return None
    return None


def collect(data_root: Path, *, duration_seconds: float = 1.0) -> dict:
    """No write-capable operations, network, scheduler, or privilege elevation."""
    if not 0.0 <= duration_seconds <= 3.0:
        raise ValueError("DURATION_MUST_BE_0_TO_3_SECONDS")
    cpus = None
    try:
        cpus = len(os.sched_getaffinity(0))
    except (AttributeError, OSError):
        cpus = os.cpu_count()
    try:
        load1, load5, load15 = os.getloadavg()
        loads = [float(load1), float(load5), float(load15)]
        if not all(math.isfinite(v) and v >= 0 for v in loads):
            loads = [None, None, None]
    except (OSError, ValueError):
        loads = [None, None, None]
    cpu_before = parse_cpu_totals(_read(Path("/proc/stat")))
    time.sleep(duration_seconds)
    cpu_after = parse_cpu_totals(_read(Path("/proc/stat")))
    try:
        disk_bytes = shutil.disk_usage(data_root).free
    except OSError:
        disk_bytes = None

    cgroups = {
        service: _cgroup_summary(CGROUP_ROOT / "system.slice" / service)
        for service in SERVICES
    }
    return {
        "model": MODEL,
        "sampled_at_utc": datetime.now(UTC).isoformat(),
        "sample_duration_seconds": duration_seconds,
        "logical_cpu_allowed": cpus,
        "load_average": {"1m": loads[0], "5m": loads[1], "15m": loads[2]},
        "load1_per_allowed_cpu": (
            round(loads[0] / cpus, 4)
            if loads[0] is not None and cpus is not None and cpus > 0
            else None
        ),
        "cpu_utilization_interval": cpu_interval(cpu_before, cpu_after),
        "pressure": {
            kind: parse_pressure(_read(Path("/proc/pressure") / kind))
            for kind in ("cpu", "io", "memory")
        },
        "root_cpu_quota": parse_cpu_quota(_read(CGROUP_ROOT / "cpu.max")),
        "service_cgroups": cgroups,
        "available_memory_bytes": _available_memory_bytes(),
        "data_disk_free_bytes": disk_bytes,
        "existing_load1_limit_unchanged": LOAD_POLICY_UNCHANGED,
        "existing_load_guard_observed_pass": (
            loads[0] <= LOAD_POLICY_UNCHANGED if loads[0] is not None else False
        ),
        "interpretation": (
            "CPU PSI some is time with at least one task delayed, "
            "not whole-machine CPU utilization; short samples cannot "
            "justify changing the recovery load threshold."
        ),
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "allows_producer_execution": False,
        "archive_mutation": False,
        "ready_paper_telegram_be_live_mutation": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, default=DEFAULT_DATA_ROOT)
    parser.add_argument("--duration-seconds", type=float, default=1.0)
    args = parser.parse_args()
    result = collect(args.data_root, duration_seconds=args.duration_seconds)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
