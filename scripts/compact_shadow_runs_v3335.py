#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def compact_run_record(run: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": "1.1.0-compact",
        "started_at": run.get("started_at"),
        "completed_at": run.get("completed_at"),
        "exit_code": run.get("exit_code"),
        "output_dir": run.get("output_dir"),
        "log_path": run.get("log_path"),
        "candidate_funnel": dict(run.get("candidate_funnel") or {}),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--shadow-root", type=Path, default=Path("shadow_acceptance_v3335"))
    args = parser.parse_args()

    source = args.shadow_root / "runs.jsonl"
    if not source.exists():
        raise SystemExit(f"RUNS_JSONL_NOT_FOUND={source}")

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup = source.with_name(f"runs.full_precompact_v3335_{stamp}.jsonl")
    temp = source.with_name(f".{source.name}.{stamp}.tmp")

    original_bytes = source.stat().st_size
    record_count = 0
    invalid_count = 0

    with source.open("r", encoding="utf-8") as src, temp.open("w", encoding="utf-8") as dst:
        for line_number, line in enumerate(src, start=1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                invalid_count += 1
                print(f"INVALID_JSON_LINE={line_number}")
                continue
            dst.write(json.dumps(compact_run_record(row), ensure_ascii=False, separators=(",", ":")) + "\n")
            record_count += 1
        dst.flush()
        os.fsync(dst.fileno())

    os.replace(source, backup)
    os.replace(temp, source)

    compact_bytes = source.stat().st_size
    print("SHADOW_RUNS_COMPACTION=PASS")
    print(f"RUN_RECORD_COUNT={record_count}")
    print(f"INVALID_JSON_COUNT={invalid_count}")
    print(f"ORIGINAL_BYTES={original_bytes}")
    print(f"COMPACT_BYTES={compact_bytes}")
    print(f"BACKUP={backup}")
    print("SOURCE_EVIDENCE_DELETED=NO")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
