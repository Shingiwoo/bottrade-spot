#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


REQUIRED_FIELDS = {
    "detection_at",
    "detection_checkpoint_high",
    "first_5m_execution_trigger_at",
    "first_15m_trigger_at",
    "first_valid_trigger_close",
    "first_valid_execution_price",
    "tp1_first_touch_at",
    "invalid_first_touch_at",
    "entry_reference",
    "entry_zone",
    "invalid_below",
    "targets",
    "tp1_source",
    "EMA13_5M",
    "micro_lh_5M",
    "trigger_reason",
}


def extract_mito_rows(rows: list[dict[str, Any]]) -> tuple[
    list[dict[str, Any]],
    list[dict[str, Any]],
]:
    payload: list[dict[str, Any]] = []
    missing: list[dict[str, Any]] = []
    for row in rows:
        if row.get("symbol") != "MITOUSDT":
            continue
        replay = row.get("historical_replay", {})
        forensics = replay.get("forensics", {})
        absent = sorted(REQUIRED_FIELDS - set(forensics))
        item = {
            "symbol": row.get("symbol"),
            "status": replay.get("status"),
            "reason": replay.get("reason"),
            "outcome": (replay.get("replay_outcome") or {}).get(
                "outcome"
            ),
            "forensics": forensics,
            "missing_required_fields": absent,
            "canonical_signal": row.get("canonical_signal"),
        }
        payload.append(item)
        if absent:
            missing.append({
                "status": replay.get("status"),
                "missing": absent,
            })
    return payload, missing


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("path")
    parser.add_argument("--output", default="mito_forensics_v3329.json")
    args = parser.parse_args()
    source = Path(args.path)
    if not source.exists():
        print(f"FAIL_MITO_SOURCE_MISSING={source}")
        return 10
    rows = json.loads(source.read_text(encoding="utf-8"))
    payload, missing = extract_mito_rows(rows)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"MITO_FORENSICS_JSON={output}")
    if not payload:
        print("FAIL_MITO_RECORD_NOT_FOUND")
        return 4
    if missing:
        print(
            "FAIL_MITO_FORENSICS_FIELDS_MISSING="
            + json.dumps(missing, sort_keys=True)
        )
        return 5
    print("PASS_MITO_FORENSICS_CONTRACT")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
