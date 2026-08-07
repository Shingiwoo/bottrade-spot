#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import pandas as pd


def read_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def utc(value: Any) -> pd.Timestamp:
    stamp = pd.Timestamp(value)
    return stamp.tz_localize("UTC") if stamp.tzinfo is None else stamp.tz_convert("UTC")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--shadow-root", type=Path, default=Path("shadow_acceptance_v3335"))
    parser.add_argument("--output", type=Path, default=Path("smc_shadow_report_v3335.json"))
    parser.add_argument("--start-at")
    parser.add_argument("--end-at")
    args = parser.parse_args()

    metadata = read_json(args.shadow_root / "shadow_metadata_v3335.json", {})
    states = read_json(args.shadow_root / "ready_state_v3335.json", {})
    start = utc(args.start_at or metadata.get("shadow_started_at")) if (args.start_at or metadata.get("shadow_started_at")) else None
    end = utc(args.end_at or metadata.get("shadow_deadline")) if (args.end_at or metadata.get("shadow_deadline")) else None

    historical: list[dict[str, Any]] = []
    current: list[dict[str, Any]] = []
    outcomes_by_score: defaultdict[str, Counter[str]] = defaultdict(Counter)
    outcomes_by_mode: defaultdict[str, Counter[str]] = defaultdict(Counter)
    classification_counts: Counter[str] = Counter()
    tag_outcomes: defaultdict[str, Counter[str]] = defaultdict(Counter)

    for key, state in states.items():
        if not isinstance(state, dict):
            continue
        plan = state.get("plan") or {}
        ready_at_raw = plan.get("ready_at")
        smc = state.get("smc_confluence") or {}
        score = int(smc.get("score", 0) or 0)
        mode = str(state.get("mode", "UNKNOWN"))
        outcome_data = state.get("outcome") or {}
        outcome = str(outcome_data.get("outcome", "PENDING"))
        classification = str(outcome_data.get("classification", outcome))
        row = {
            "state_key": key,
            "signal_id": state.get("signal_id"),
            "signal_generation": state.get("signal_generation", 1),
            "symbol": state.get("symbol"),
            "mode": mode,
            "ready_at": ready_at_raw,
            "outcome": outcome,
            "classification": classification,
            "event_time": outcome_data.get("event_time"),
            "time_to_event_minutes": outcome_data.get("time_to_event_minutes"),
            "mfe_before_event_pct": outcome_data.get("mfe_before_event_pct"),
            "mae_before_event_pct": outcome_data.get("mae_before_event_pct"),
            "post_stop_low_pct": outcome_data.get("post_stop_low_pct"),
            "post_stop_high_pct": outcome_data.get("post_stop_high_pct"),
            "recovered_entry_after_stop": outcome_data.get("recovered_entry_after_stop"),
            "target_level_after_stop": outcome_data.get("target_level_after_stop"),
            "smc_score": score,
            "smc_pass": bool(smc.get("production_confluence", False)),
            "smc_positives": list(smc.get("positives", []) or []),
            "smc_warnings": list(smc.get("warnings", []) or []),
            "support_maturity_pass": bool((state.get("support_resistance") or {}).get("support_maturity_gate_pass", False)),
            "retest_required": bool((state.get("pre_pump_structure") or {}).get("retest_required", False)),
        }
        is_current = False
        if ready_at_raw and start is not None and end is not None:
            ready_at = utc(ready_at_raw)
            is_current = start <= ready_at <= end
        elif start is None and end is None:
            is_current = True
        (current if is_current else historical).append(row)
        if not is_current:
            continue
        outcomes_by_score[str(score)][outcome] += 1
        outcomes_by_mode[mode][outcome] += 1
        classification_counts[classification] += 1
        for tag in smc.get("positives", []) or []:
            tag_outcomes[str(tag)][outcome] += 1

    payload = {
        "schema_version": "1.1.0",
        "source": str(args.shadow_root),
        "window": {
            "start_at": start.isoformat() if start is not None else None,
            "end_at": end.isoformat() if end is not None else None,
            "policy": "CURRENT_WINDOW_ONLY",
        },
        "historical_ready": len(historical),
        "current_window_ready": len(current),
        "current_window_outcomes": dict(Counter(row["outcome"] for row in current)),
        "current_window_classifications": dict(classification_counts),
        "outcomes_by_smc_score": {key: dict(value) for key, value in sorted(outcomes_by_score.items(), key=lambda item: int(item[0]))},
        "outcomes_by_mode": {key: dict(value) for key, value in sorted(outcomes_by_mode.items())},
        "tag_outcomes": {key: dict(value) for key, value in sorted(tag_outcomes.items())},
        "records": current,
        "historical_records_ignored": historical,
        "interpretation": "Shadow-only outcome audit; current-window records are separated from migrated or older state.",
    }
    args.output.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"SMC_SHADOW_REPORT={args.output}")
    print(f"HISTORICAL_READY={len(historical)}")
    print(f"CURRENT_WINDOW_READY={len(current)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
