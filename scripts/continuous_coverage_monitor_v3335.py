#!/usr/bin/env python3
from __future__ import annotations

"""Read-only operational snapshot for the v3.3.35 shadow acceptance."""

import argparse
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screener_v33.forward_high_mover import read_forward_rows, summarize_forward_rows


def read_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--shadow-root", type=Path, default=Path("shadow_acceptance_v3335"))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    root = args.shadow_root
    metadata = read_json(root / "shadow_metadata_v3335.json", {})
    shadow = read_json(root / "shadow_summary_v3335.json", {})
    forward_path = root / "forward_high_mover_v3335.json"
    rows = read_forward_rows(state_path=forward_path, include_active=True)
    forward = summarize_forward_rows(rows)
    runs = root / "runs.jsonl"
    run_count = 0
    last_run = None
    if runs.exists():
        with runs.open("r", encoding="utf-8", errors="replace") as handle:
            for line in handle:
                if not line.strip():
                    continue
                run_count += 1
                try:
                    last_run = json.loads(line)
                except json.JSONDecodeError:
                    pass

    payload = {
        "artifact_type": "V3335_CONTINUOUS_COVERAGE_MONITOR",
        "schema_version": "1.0.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "shadow_root": str(root),
        "shadow_started_at": metadata.get("shadow_started_at"),
        "shadow_deadline": metadata.get("shadow_deadline"),
        "run_count": run_count,
        "last_run_completed_at": (last_run or {}).get("completed_at"),
        "last_run_exit_code": (last_run or {}).get("exit_code"),
        "current_window_ready_total": shadow.get("current_window_ready_total", 0),
        "current_window_outcomes": shadow.get("current_window_outcomes", {}),
        "forward": forward,
        "acceptance_sample_gate": {
            "minimum_observation_days": 7,
            "minimum_high_mover_8pct_episodes": 20,
            "minimum_mature_ready_outcomes": 15,
            "high_mover_sample_sufficient": int(forward.get("high_mover_8pct_count", 0) or 0) >= 20,
            "ready_sample_sufficient": int(shadow.get("current_window_ready_total", 0) or 0) >= 15,
        },
        "executor_enabled": False,
    }
    output = args.output or (root / "continuous_coverage_monitor_v3335.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = output.with_suffix(output.suffix + ".tmp")
    temp.write_text(json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    temp.replace(output)

    print(f"V3335_COVERAGE_MONITOR={output}")
    print(f"RUN_COUNT={run_count}")
    print(f"CURRENT_WINDOW_READY={payload['current_window_ready_total']}")
    print(f"HIGH_MOVER_8PCT={forward.get('high_mover_8pct_count', 0)}")
    print(f"DISCOVERY_RECALL_PCT={forward.get('high_mover_discovery_recall_pct')}")
    print(f"READY_RECALL_PCT={forward.get('high_mover_ready_recall_pct')}")
    print("EXECUTOR_ENABLED=NO")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
