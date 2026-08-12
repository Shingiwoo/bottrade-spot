#!/usr/bin/env python3
from __future__ import annotations

import argparse
from collections import Counter
from datetime import UTC, datetime
import json
from pathlib import Path
from statistics import median
from typing import Any

MODEL = "SPOT_V3335_FINAL_ACCEPTANCE_AUDIT_V1"
EXECUTION_EFFECT = "NONE"
PRODUCTION_GATE_CHANGE = "NO"


def _load_json(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise RuntimeError(f"JSON_ROOT_NOT_OBJECT:{path}")
    return payload


def _ts(value: Any) -> datetime:
    text = str(value).strip().replace("Z", "+00:00")
    parsed = datetime.fromisoformat(text)
    return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _percentile(values: list[float], q: float) -> float | None:
    if not values:
        return None
    rows = sorted(values)
    if len(rows) == 1:
        return rows[0]
    pos = (len(rows) - 1) * q
    lo = int(pos)
    hi = min(len(rows) - 1, lo + 1)
    frac = pos - lo
    return rows[lo] * (1.0 - frac) + rows[hi] * frac


def audit(
    root: Path,
    *,
    expected_hours: float = 168.0,
    max_run_gap_minutes: float = 60.0,
    max_last_start_before_deadline_minutes: float = 30.0,
    max_completion_after_deadline_minutes: float = 30.0,
) -> dict[str, Any]:
    metadata = _load_json(root / "shadow_metadata_v3335.json")
    summary = _load_json(root / "shadow_summary_v3335.json")
    ready_state = _load_json(root / "ready_state_v3335.json")

    started = _ts(metadata["shadow_started_at"])
    deadline = _ts(metadata["shadow_deadline"])
    now = datetime.now(UTC)
    window_hours = (deadline - started).total_seconds() / 3600.0

    runs_path = root / "runs.jsonl"
    runs: list[dict[str, Any]] = []
    malformed_lines = 0
    with runs_path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                malformed_lines += 1
                continue
            if isinstance(row, dict):
                runs.append(row)
            else:
                malformed_lines += 1

    parsed_runs: list[tuple[datetime, datetime, int]] = []
    invalid_timestamp_count = 0
    for row in runs:
        try:
            run_start = _ts(row.get("started_at"))
            run_complete = _ts(row.get("completed_at"))
            exit_code = int(row.get("exit_code"))
        except Exception:
            invalid_timestamp_count += 1
            continue
        parsed_runs.append((run_start, run_complete, exit_code))
    parsed_runs.sort(key=lambda item: item[0])

    start_gaps_minutes: list[float] = []
    for prior, current in zip(parsed_runs, parsed_runs[1:]):
        start_gaps_minutes.append((current[0] - prior[0]).total_seconds() / 60.0)

    exit_counts = Counter(code for _, _, code in parsed_runs)
    post_deadline_started = [item for item in parsed_runs if item[0] > deadline]
    pre_window_started = [item for item in parsed_runs if item[0] < started]

    first_start = parsed_runs[0][0] if parsed_runs else None
    last_start = parsed_runs[-1][0] if parsed_runs else None
    last_complete = parsed_runs[-1][1] if parsed_runs else None
    first_start_delay_minutes = (
        (first_start - started).total_seconds() / 60.0 if first_start is not None else None
    )
    last_start_before_deadline_minutes = (
        (deadline - last_start).total_seconds() / 60.0 if last_start is not None else None
    )
    completion_after_deadline_minutes = (
        (last_complete - deadline).total_seconds() / 60.0 if last_complete is not None else None
    )

    violations: list[str] = []

    def require(condition: bool, code: str) -> None:
        if not condition:
            violations.append(code)

    require(abs(window_hours - expected_hours) <= 1e-6, "WINDOW_HOURS_MISMATCH")
    require(now >= deadline, "DEADLINE_NOT_PASSED")
    require(malformed_lines == 0, "RUNS_JSONL_MALFORMED_LINES")
    require(invalid_timestamp_count == 0, "RUN_TIMESTAMP_OR_EXIT_INVALID")
    require(bool(parsed_runs), "NO_VALID_RUNS")
    require(all(code == 0 for _, _, code in parsed_runs), "NONZERO_RUN_EXIT_PRESENT")
    require(len(post_deadline_started) == 0, "RUN_STARTED_AFTER_DEADLINE")
    require(len(pre_window_started) == 0, "RUN_STARTED_BEFORE_WINDOW")
    require(int(summary.get("run_count", -1)) == len(runs), "SUMMARY_RUN_COUNT_MISMATCH")
    require(int(summary.get("historical_ready_ignored", -1)) == 0, "HISTORICAL_READY_IMPORTED")
    if first_start_delay_minutes is not None:
        require(first_start_delay_minutes <= 5.0 + 1e-9, "FIRST_RUN_STARTED_LATE")
        require(first_start_delay_minutes >= -1e-9, "FIRST_RUN_BEFORE_WINDOW")
    if last_start_before_deadline_minutes is not None:
        require(
            0.0 <= last_start_before_deadline_minutes <= max_last_start_before_deadline_minutes + 1e-9,
            "LAST_RUN_START_TOO_FAR_FROM_DEADLINE",
        )
    if completion_after_deadline_minutes is not None:
        require(
            completion_after_deadline_minutes <= max_completion_after_deadline_minutes + 1e-9,
            "LAST_RUN_COMPLETED_TOO_LONG_AFTER_DEADLINE",
        )
    if start_gaps_minutes:
        require(max(start_gaps_minutes) <= max_run_gap_minutes + 1e-9, "RUN_COVERAGE_GAP_EXCEEDS_LIMIT")

    current_ready = summary.get("ready_states_current_window")
    if not isinstance(current_ready, dict):
        current_ready = {}
    require(
        int(summary.get("current_window_ready_total", -1)) == len(current_ready),
        "CURRENT_READY_COUNT_MISMATCH",
    )

    ready_rows: list[dict[str, Any]] = []
    for key, state in sorted(current_ready.items()):
        if not isinstance(state, dict):
            continue
        outcome = state.get("outcome") if isinstance(state.get("outcome"), dict) else {}
        plan = state.get("plan") if isinstance(state.get("plan"), dict) else {}
        ready_rows.append({
            "state_key": key,
            "symbol": state.get("symbol"),
            "signal_id": state.get("signal_id"),
            "mode": state.get("mode"),
            "ready_at": plan.get("ready_at"),
            "outcome": outcome.get("outcome"),
            "classification": outcome.get("classification"),
            "event_time": outcome.get("event_time"),
        })

    outcome_counts = Counter(str(row.get("outcome") or "UNKNOWN") for row in ready_rows)
    target_first = outcome_counts.get("TARGET_FIRST", 0)
    stop_first = outcome_counts.get("STOP_FIRST", 0)
    terminal = target_first + stop_first
    terminal_tp1_rate_pct = (target_first / terminal * 100.0) if terminal else None
    all_ready_tp1_rate_pct = (target_first / len(ready_rows) * 100.0) if ready_rows else None

    report = {
        "model": MODEL,
        "read_only": True,
        "execution_effect": EXECUTION_EFFECT,
        "root": str(root),
        "shadow_started_at": started.isoformat(),
        "shadow_deadline": deadline.isoformat(),
        "audit_at": now.isoformat(),
        "window_hours": round(window_hours, 6),
        "deadline_passed": now >= deadline,
        "run_count": len(runs),
        "valid_run_count": len(parsed_runs),
        "malformed_run_line_count": malformed_lines,
        "invalid_run_timestamp_count": invalid_timestamp_count,
        "exit_code_counts": dict(sorted(exit_counts.items())),
        "first_run_started_at": first_start.isoformat() if first_start else None,
        "last_run_started_at": last_start.isoformat() if last_start else None,
        "last_run_completed_at": last_complete.isoformat() if last_complete else None,
        "first_start_delay_minutes": round(first_start_delay_minutes, 6) if first_start_delay_minutes is not None else None,
        "last_start_before_deadline_minutes": round(last_start_before_deadline_minutes, 6) if last_start_before_deadline_minutes is not None else None,
        "completion_after_deadline_minutes": round(completion_after_deadline_minutes, 6) if completion_after_deadline_minutes is not None else None,
        "post_deadline_run_start_count": len(post_deadline_started),
        "pre_window_run_start_count": len(pre_window_started),
        "run_gap_minutes": {
            "count": len(start_gaps_minutes),
            "median": round(median(start_gaps_minutes), 6) if start_gaps_minutes else None,
            "p95": round(_percentile(start_gaps_minutes, 0.95), 6) if start_gaps_minutes else None,
            "max": round(max(start_gaps_minutes), 6) if start_gaps_minutes else None,
            "limit": float(max_run_gap_minutes),
        },
        "historical_ready_ignored": int(summary.get("historical_ready_ignored", 0)),
        "current_window_ready_total": len(ready_rows),
        "current_window_outcome_counts": dict(sorted(outcome_counts.items())),
        "target_first_count": target_first,
        "stop_first_count": stop_first,
        "terminal_ready_count": terminal,
        "terminal_tp1_rate_pct": round(terminal_tp1_rate_pct, 6) if terminal_tp1_rate_pct is not None else None,
        "all_ready_tp1_rate_pct": round(all_ready_tp1_rate_pct, 6) if all_ready_tp1_rate_pct is not None else None,
        "ready_rows": ready_rows,
        "operational_acceptance_status": "PASS" if not violations else "FAIL",
        "quality_evidence_status": "DESCRIPTIVE_ONLY_INSUFFICIENT_SAMPLE",
        "violations": violations,
        "production_gate_change": PRODUCTION_GATE_CHANGE,
    }
    return report


def _print(report: dict[str, Any]) -> None:
    print(MODEL)
    print("READ_ONLY=TRUE")
    keys = (
        "operational_acceptance_status",
        "shadow_started_at",
        "shadow_deadline",
        "window_hours",
        "deadline_passed",
        "run_count",
        "valid_run_count",
        "exit_code_counts",
        "first_run_started_at",
        "last_run_started_at",
        "last_run_completed_at",
        "first_start_delay_minutes",
        "last_start_before_deadline_minutes",
        "completion_after_deadline_minutes",
        "post_deadline_run_start_count",
        "pre_window_run_start_count",
        "historical_ready_ignored",
        "current_window_ready_total",
        "current_window_outcome_counts",
        "target_first_count",
        "stop_first_count",
        "terminal_ready_count",
        "terminal_tp1_rate_pct",
        "all_ready_tp1_rate_pct",
        "quality_evidence_status",
    )
    for key in keys:
        value = report.get(key)
        if isinstance(value, (dict, list)):
            value = json.dumps(value, sort_keys=True)
        print(f"{key.upper()}={value}")
    print("RUN_GAP_MINUTES=" + json.dumps(report.get("run_gap_minutes") or {}, sort_keys=True))
    print("READY_ROWS=" + json.dumps(report.get("ready_rows") or [], sort_keys=True))
    print("VIOLATIONS=" + json.dumps(report.get("violations") or []))
    print("PRODUCTION_GATE_CHANGE=NO")


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only final audit for v3.3.35 168h shadow acceptance")
    parser.add_argument("--root", required=True)
    parser.add_argument("--expected-hours", type=float, default=168.0)
    parser.add_argument("--max-run-gap-minutes", type=float, default=60.0)
    parser.add_argument("--max-last-start-before-deadline-minutes", type=float, default=30.0)
    parser.add_argument("--max-completion-after-deadline-minutes", type=float, default=30.0)
    parser.add_argument("--json-out", default="")
    args = parser.parse_args()

    report = audit(
        Path(args.root),
        expected_hours=args.expected_hours,
        max_run_gap_minutes=args.max_run_gap_minutes,
        max_last_start_before_deadline_minutes=args.max_last_start_before_deadline_minutes,
        max_completion_after_deadline_minutes=args.max_completion_after_deadline_minutes,
    )
    if args.json_out:
        output = Path(args.json_out)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(f"FULL_REPORT={output}")
    _print(report)
    return 0 if report["operational_acceptance_status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
