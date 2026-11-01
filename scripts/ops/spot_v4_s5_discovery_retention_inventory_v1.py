#!/usr/bin/env python3
"""S5 discovery disk-retention inventory: metadata only, NEVER delete."""

from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import stat
from typing import Any

RUN = re.compile(r"^run_(\d{8})T(\d{6})Z$")


def _run_time(name: str) -> datetime | None:
    found = RUN.fullmatch(name)
    if not found:
        return None
    try:
        return datetime.strptime("".join(found.groups()), "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def inventory(root: Path, *, keep: int, days: int, now: datetime) -> dict[str, Any]:
    if keep < 24 or days < 7:
        raise ValueError("minimum keep=24 and age=7 days")
    root_stat = root.lstat()
    if not stat.S_ISDIR(root_stat.st_mode) or root.is_symlink():
        raise ValueError("root must be a real directory")
    runs: list[tuple[str, datetime, int, bool]] = []
    unexpected = 0
    unsafe = 0
    for entry in os.scandir(root):
        ts = _run_time(entry.name)
        if ts is None:
            unexpected += 1
            continue
        info = entry.stat(follow_symlinks=False)
        if not stat.S_ISDIR(info.st_mode) or info.st_dev != root_stat.st_dev:
            unsafe += 1
            continue
        byte_count = info.st_blocks * 512
        integrity_ok = True
        for child in os.scandir(entry.path):
            child_stat = child.stat(follow_symlinks=False)
            if not stat.S_ISREG(child_stat.st_mode) or child_stat.st_nlink != 1 or child_stat.st_dev != root_stat.st_dev:
                integrity_ok = False
                continue
            byte_count += child_stat.st_blocks * 512
        if not integrity_ok:
            unsafe += 1
        runs.append((entry.name, ts, byte_count, integrity_ok))
    runs.sort(key=lambda row: row[0])
    cutoff = now - timedelta(days=days)
    protected = {row[0] for row in runs[-keep:]}
    candidate = [row for row in runs if row[0] not in protected and row[1] < cutoff and row[3]]
    all_except_latest = [row for row in runs if row[0] not in protected and row[3]]
    return {
        "root": str(root),
        "run_count": len(runs),
        "first_run": runs[0][0] if runs else None,
        "latest_run": runs[-1][0] if runs else None,
        "keep_recent_count": min(keep, len(runs)),
        "non_run_entries": unexpected,
        "unsafe_runs": unsafe,
        "all_runs_allocated_bytes": sum(row[2] for row in runs),
        "older_than_keep_allocated_bytes": sum(row[2] for row in all_except_latest),
        "seven_day_candidate_count": len(candidate),
        "seven_day_candidate_allocated_bytes": sum(row[2] for row in candidate),
        "file_content_accessed": False,
        "delete_authorized": False,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--s8", type=Path, default=Path("/var/lib/bottrade-spot-s8/bs/discovery"))
    parser.add_argument("--legacy", type=Path, default=Path("/home/coin_screener_v4_0_0_rc1_1/discovery"))
    parser.add_argument("--keep", type=int, default=24)
    parser.add_argument("--min-age-days", type=int, default=7)
    args = parser.parse_args(argv)
    now = datetime.now(timezone.utc)
    try:
        roots = [
            inventory(args.s8, keep=args.keep, days=args.min_age_days, now=now),
            inventory(args.legacy, keep=args.keep, days=args.min_age_days, now=now),
        ]
        result: dict[str, Any] = {
            "schema": "S5_DISCOVERY_RETENTION_READONLY_V1",
            "status": "NO_GO_DELETION",
            "source_time_utc": now.isoformat(),
            "retention_scenario_only": {"keep_last": args.keep, "min_age_days": args.min_age_days},
            "candidate_allocated_bytes": sum(x["seven_day_candidate_allocated_bytes"] for x in roots),
            "older_than_last_kept_allocated_bytes": sum(x["older_than_keep_allocated_bytes"] for x in roots),
            "roots": roots,
            "required_gates": [
                "WRITER_OWNER_REFERENCE_COMPLETE",
                "INDEPENDENT_COHERENT_BACKUP_OF_EXACT_TARGETS",
                "VERIFIED_RESTORE",
                "RETENTION_APPROVAL",
                "CONTROLLED_TRANSACTIONAL_ROLLBACK",
            ],
            "delete_authorized": False,
            "filesystem_modified": False,
        }
    except (OSError, ValueError) as exc:
        result = {
            "schema": "S5_DISCOVERY_RETENTION_READONLY_V1",
            "status": "NO_GO_INVENTORY_INCOMPLETE",
            "reason": type(exc).__name__,
            "delete_authorized": False,
            "filesystem_modified": False,
        }
    print(json.dumps(result, sort_keys=True), flush=True)
    return 0 if result["status"] == "NO_GO_DELETION" else 4


if __name__ == "__main__":
    raise SystemExit(main())
