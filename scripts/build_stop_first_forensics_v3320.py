#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any, Iterable


def iter_json_records(paths: Iterable[Path]) -> Iterable[dict[str, Any]]:
    for path in paths:
        if path.is_dir():
            candidates = sorted(path.glob("**/hasil_historical_replay_v3_3.json"))
        else:
            candidates = [path]
        for candidate in candidates:
            if not candidate.exists():
                continue
            payload = json.loads(candidate.read_text(encoding="utf-8"))
            rows = payload if isinstance(payload, list) else [payload]
            for row in rows:
                if isinstance(row, dict):
                    yield row


def extract_stop_first(row: dict[str, Any]) -> dict[str, Any] | None:
    replay = row.get("historical_replay", {})
    signal = row.get("canonical_signal", {})
    outcome = signal.get("replay_outcome") or replay.get("replay_outcome") or {}
    if outcome.get("outcome") != "STOP_FIRST":
        return None
    targets = signal.get("targets") or []
    entry = float(signal.get("entry_reference", 0) or 0)
    invalid = float(signal.get("invalid_below", 0) or 0)
    tp1 = float(targets[0].get("price", 0) or 0) if targets else 0.0
    risk_pct = ((entry - invalid) / entry * 100.0) if entry > 0 else 0.0
    tp1_pct = ((tp1 / entry - 1.0) * 100.0) if entry > 0 else 0.0
    recovery = outcome.get("stop_recovery") or signal.get("stop_recovery_proof") or {}
    stop_then_target = recovery.get("stop_then_target") is True
    return {
        "symbol": row.get("symbol"),
        "owner": "MAIN" if row.get("best_mode") else "PUMP",
        "mode": row.get("best_mode") or row.get("watch_lane"),
        "entry_reference": entry,
        "entry_zone": signal.get("entry_zone"),
        "invalid_below": invalid,
        "tp1": tp1,
        "risk_pct": round(risk_pct, 6),
        "tp1_pct": round(tp1_pct, 6),
        "rr": signal.get("rr"),
        "ready_at": signal.get("ready_at") or replay.get("ready_at"),
        "trigger_timeframe": signal.get("trigger_timeframe") or replay.get("trigger_interval"),
        "trigger_closed_at": signal.get("trigger_closed_at") or replay.get("trigger_closed_at"),
        "stop_event_time": outcome.get("event_time"),
        "before_pump_complete": signal.get("before_pump_complete"),
        "stop_then_target": stop_then_target,
        "target_after_stop_time": recovery.get("target_after_stop_time"),
        "recovery_delay_seconds": recovery.get("recovery_delay_seconds"),
        "post_stop_peak_price": recovery.get("post_stop_peak_price"),
        "forensic_class": (
            "INVALIDATION_TOO_TIGHT_CANDIDATE"
            if stop_then_target
            else "TRIGGER_OR_SETUP_FAILURE_CANDIDATE"
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("paths", nargs="+", type=Path)
    parser.add_argument("--output-dir", type=Path, default=Path("forensics_v3320"))
    args = parser.parse_args()

    rows = [
        extracted
        for row in iter_json_records(args.paths)
        if (extracted := extract_stop_first(row)) is not None
    ]
    rows.sort(key=lambda item: str(item.get("symbol", "")))
    args.output_dir.mkdir(parents=True, exist_ok=True)
    json_path = args.output_dir / "stop_first_forensics_v3320.json"
    csv_path = args.output_dir / "stop_first_forensics_v3320.csv"
    json_path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    if rows:
        with csv_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            for row in rows:
                flat = dict(row)
                flat["entry_zone"] = json.dumps(flat["entry_zone"])
                writer.writerow(flat)
    else:
        csv_path.unlink(missing_ok=True)
    print(f"STOP_FIRST_FORENSIC_COUNT={len(rows)}")
    print(f"STOP_FIRST_FORENSIC_JSON={json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
