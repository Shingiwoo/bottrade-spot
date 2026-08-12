#!/usr/bin/env python3
from __future__ import annotations

"""Read-only storage inventory for a completed v3.3.35 acceptance root."""

import argparse
import json
import os
from pathlib import Path
from typing import Any

MODEL = "SPOT_V3335_ACCEPTANCE_STORAGE_AUDIT_V1"
CORE_NAMES = {
    "shadow_metadata_v3335.json",
    "runs.jsonl",
    "ready_state_v3335.json",
    "shadow_summary_v3335.json",
    "lifecycle_store_v3335.json",
    "gainer_persistence_v3335.json",
    "forward_high_mover_v3335.json",
    "forward_high_mover_v3335.jsonl",
    "final_acceptance_audit_v1.json",
}


def file_size(path: Path) -> int:
    try:
        return path.stat().st_size
    except OSError:
        return 0


def tree_size(path: Path) -> int:
    total = 0
    stack = [path]
    while stack:
        current = stack.pop()
        try:
            with os.scandir(current) as it:
                for entry in it:
                    try:
                        if entry.is_symlink():
                            continue
                        if entry.is_dir(follow_symlinks=False):
                            stack.append(Path(entry.path))
                        elif entry.is_file(follow_symlinks=False):
                            total += entry.stat(follow_symlinks=False).st_size
                    except OSError:
                        continue
        except OSError:
            continue
    return total


def audit(root: Path, *, top_n: int = 20) -> dict[str, Any]:
    if not root.is_dir():
        raise RuntimeError(f"ROOT_NOT_DIRECTORY:{root}")

    run_dirs = sorted(p for p in root.iterdir() if p.is_dir() and p.name.startswith("run_"))
    run_logs = sorted(p for p in root.iterdir() if p.is_file() and p.name.startswith("run_") and p.suffix == ".log")
    core_files = sorted(p for p in root.iterdir() if p.is_file() and p.name in CORE_NAMES)

    run_dir_rows = [{"path": str(p), "bytes": tree_size(p)} for p in run_dirs]
    run_log_rows = [{"path": str(p), "bytes": file_size(p)} for p in run_logs]
    core_rows = [{"path": str(p), "bytes": file_size(p)} for p in core_files]

    known = {p.resolve() for p in run_dirs + run_logs + core_files}
    other_rows: list[dict[str, Any]] = []
    for p in root.iterdir():
        try:
            resolved = p.resolve()
        except OSError:
            continue
        if resolved in known:
            continue
        size = tree_size(p) if p.is_dir() else file_size(p)
        other_rows.append({"path": str(p), "bytes": size, "type": "dir" if p.is_dir() else "file"})

    largest = sorted(run_dir_rows + run_log_rows + core_rows + other_rows, key=lambda r: int(r["bytes"]), reverse=True)[: max(1, top_n)]
    run_dir_bytes = sum(int(r["bytes"]) for r in run_dir_rows)
    run_log_bytes = sum(int(r["bytes"]) for r in run_log_rows)
    core_bytes = sum(int(r["bytes"]) for r in core_rows)
    other_bytes = sum(int(r["bytes"]) for r in other_rows)
    total = run_dir_bytes + run_log_bytes + core_bytes + other_bytes

    return {
        "model": MODEL,
        "read_only": True,
        "root": str(root),
        "total_bytes": total,
        "run_directory_count": len(run_dir_rows),
        "run_directory_bytes": run_dir_bytes,
        "run_log_count": len(run_log_rows),
        "run_log_bytes": run_log_bytes,
        "candidate_transient_bytes": run_dir_bytes + run_log_bytes,
        "core_file_count": len(core_rows),
        "core_file_bytes": core_bytes,
        "core_files": core_rows,
        "other_top_level": sorted(other_rows, key=lambda r: r["path"]),
        "largest_top_level_items": largest,
        "deletion_performed": False,
        "production_gate_change": "NO",
    }


def human(value: int) -> str:
    units = ["B", "KiB", "MiB", "GiB", "TiB"]
    n = float(value)
    for unit in units:
        if n < 1024.0 or unit == units[-1]:
            return f"{n:.2f}{unit}"
        n /= 1024.0
    return f"{value}B"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    parser.add_argument("--top-n", type=int, default=20)
    parser.add_argument("--json-out", default="")
    args = parser.parse_args()

    report = audit(Path(args.root), top_n=args.top_n)
    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(f"FULL_REPORT={out}")

    print(MODEL)
    print("READ_ONLY=TRUE")
    print(f"ROOT={report['root']}")
    print(f"TOTAL={human(report['total_bytes'])}")
    print(f"RUN_DIRECTORY_COUNT={report['run_directory_count']}")
    print(f"RUN_DIRECTORY_BYTES={human(report['run_directory_bytes'])}")
    print(f"RUN_LOG_COUNT={report['run_log_count']}")
    print(f"RUN_LOG_BYTES={human(report['run_log_bytes'])}")
    print(f"CANDIDATE_TRANSIENT_BYTES={human(report['candidate_transient_bytes'])}")
    print(f"CORE_FILE_COUNT={report['core_file_count']}")
    print(f"CORE_FILE_BYTES={human(report['core_file_bytes'])}")
    print("LARGEST_TOP_LEVEL_ITEMS=" + json.dumps(report["largest_top_level_items"]))
    print("OTHER_TOP_LEVEL=" + json.dumps(report["other_top_level"]))
    print("DELETION_PERFORMED=FALSE")
    print("PRODUCTION_GATE_CHANGE=NO")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
