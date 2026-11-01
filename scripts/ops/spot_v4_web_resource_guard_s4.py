#!/usr/bin/env python3
"""Read-only systemd cgroup/disk resource probe for the M37 Web VPS.

One compact JSON journal record per invocation; no network, no signal,
no trading/data service writes, no resource-limit changes.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
from typing import Any

DEFAULT_CGROUP_ROOT = pathlib.Path("/sys/fs/cgroup/system.slice")
SERVICES = {
    "web": "fresh-rotation-web.service",
    "usdtd_transport": "spot-v4-s8-usdtd-coingecko-egress-v1.service",
}
SEVERITY = {"OK": 0, "WARN": 1, "CRITICAL": 2}


def _integer_file(path: pathlib.Path) -> int | None:
    try:
        value = path.read_text(encoding="utf-8").strip()
        return int(value) if value != "max" else None
    except (OSError, ValueError):
        return None


def disk_usage(mount: str = "/") -> dict[str, Any]:
    stat = os.statvfs(mount)
    used = (stat.f_blocks - stat.f_bfree) * stat.f_frsize
    available = stat.f_bavail * stat.f_frsize
    capacity = used + available  # df semantics: exclude reserved ext4 blocks
    return {
        "used_pct": round(100 * used / capacity, 2) if capacity else None,
        "available_bytes": available,
        "used_bytes": used,
    }


def cgroup_memory(root: pathlib.Path) -> dict[str, Any]:
    current = _integer_file(root / "memory.current")
    peak = _integer_file(root / "memory.peak")
    maximum = _integer_file(root / "memory.max")
    events: dict[str, int] = {}
    try:
        for line in (root / "memory.events").read_text(encoding="utf-8").splitlines():
            key, value = line.split()
            events[key] = int(value)
    except (OSError, ValueError):
        pass
    return {
        "current_bytes": current,
        "peak_bytes": peak,
        "limit_bytes": maximum,
        "utilization_pct": round(current * 100 / maximum, 2)
        if current is not None and maximum else None,
        "oom_kill_count": events.get("oom_kill"),
        "available": current is not None,
    }


def evaluate(
    disk: dict[str, Any],
    cgroups: dict[str, dict[str, Any]],
    disk_warn: float = 90,
    disk_critical: float = 95,
) -> tuple[str, list[str]]:
    findings: list[tuple[str, str]] = []
    used = disk.get("used_pct")
    if used is None:
        findings.append(("CRITICAL", "DISK_METRIC_UNAVAILABLE"))
    elif used >= disk_critical:
        findings.append(("CRITICAL", "DISK_CRITICAL"))
    elif used >= disk_warn:
        findings.append(("WARN", "DISK_HIGH"))
    for label, metric in cgroups.items():
        if not metric.get("available"):
            findings.append(("WARN", f"{label.upper()}_MEMORY_UNAVAILABLE"))
            continue
        pct = metric.get("utilization_pct")
        if pct is not None:
            if pct >= 95:
                findings.append(("CRITICAL", f"{label.upper()}_CGROUP_MEMORY_CRITICAL"))
            elif pct >= 75:
                findings.append(("WARN", f"{label.upper()}_CGROUP_MEMORY_HIGH"))
        elif label == "web" and metric["current_bytes"] is not None:
            if metric["current_bytes"] >= 2 * 1024**3:
                findings.append(("CRITICAL", "WEB_MEMORY_CRITICAL"))
            elif metric["current_bytes"] >= 1024**3:
                findings.append(("WARN", "WEB_MEMORY_HIGH"))
        if (metric.get("oom_kill_count") or 0) > 0:
            findings.append(("CRITICAL", f"{label.upper()}_CGROUP_OOM_KILL_RECORDED"))
    level = max(("OK", *(level for level, _ in findings)), key=SEVERITY.__getitem__)
    return level, [reason for _, reason in findings]


def sample(mount: str = "/", root: pathlib.Path = DEFAULT_CGROUP_ROOT) -> dict[str, Any]:
    disk = disk_usage(mount)
    cgroups = {
        name: cgroup_memory(root / unit) for name, unit in SERVICES.items()
    }
    severity, findings = evaluate(disk, cgroups)
    return {
        "schema": "SPOT_V4_WEB_S4_RESOURCE_GUARD_V1",
        "status": severity,
        "findings": findings,
        "disk": disk,
        "cgroups": cgroups,
        "read_only": True,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--disk", default="/")
    parser.add_argument("--cgroup-root", type=pathlib.Path, default=DEFAULT_CGROUP_ROOT)
    args = parser.parse_args(argv)
    try:
        output = sample(args.disk, args.cgroup_root)
    except (OSError, ValueError, ZeroDivisionError) as exc:
        output = {
            "schema": "SPOT_V4_WEB_S4_RESOURCE_GUARD_V1",
            "status": "CRITICAL",
            "findings": ["RESOURCE_PROBE_FAILED"],
            "error": type(exc).__name__,
            "read_only": True,
        }
    print(json.dumps(output, ensure_ascii=True, sort_keys=True), flush=True)
    # WARN/CRITICAL are informational for the monitor; do not restart a service.
    return 0 if output["status"] != "CRITICAL" or "RESOURCE_PROBE_FAILED" not in output["findings"] else 2


if __name__ == "__main__":
    sys.exit(main())
