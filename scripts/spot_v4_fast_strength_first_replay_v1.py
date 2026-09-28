#!/usr/bin/env python3
from __future__ import annotations

import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
from typing import Any, Mapping

ACTIONABLE = {"DIRECT_ENTRY", "BREAKOUT_CONFIRMATION"}


def ts(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        x = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if x.tzinfo is None:
        x = x.replace(tzinfo=UTC)
    return x.astimezone(UTC)


def load_json(path: Path, default: Any):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    out = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return out
    for line in lines:
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict):
            out.append(row)
    return out


def signal_rows(root: Path) -> list[dict[str, Any]]:
    path = root / "signals"
    rows = []
    if not path.is_dir():
        return rows
    for file in sorted(path.glob("*.json")):
        value = load_json(file, {})
        if isinstance(value, dict):
            rows.append(value)
    return rows


def outcome(signal: Mapping[str, Any]) -> dict[str, Any]:
    highest = int(signal.get("highest_tp_hit") or 0)
    state = str(signal.get("state") or "")
    pre = str(signal.get("position_state") or "") == "CLOSED_PRE_TP1_FAILURE" or bool(signal.get("pre_tp1_failure_exit_at"))
    return {
        "tp1_plus": highest >= 1,
        "invalid_before_tp1": state == "INVALID" and highest < 1,
        "pre_tp1_failure": pre and highest < 1,
        "mfe_pct": signal.get("mfe_pct"),
        "mae_pct": signal.get("mae_pct"),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--paper-root", type=Path, required=True)
    ap.add_argument("--decision-events", type=Path, required=True)
    ap.add_argument("--max-age-seconds", type=int, default=120)
    ap.add_argument("--output", type=Path)
    args = ap.parse_args()

    signals = [
        s for s in signal_rows(args.paper_root)
        if str(s.get("lane") or "").upper() == "FAST"
    ]
    events = [
        e for e in read_jsonl(args.decision_events)
        if e.get("event") == "ENTRY_DECISION_CHANGED"
    ]
    events.sort(key=lambda e: str(e.get("observed_at") or ""))
    first_event = min((ts(e.get("observed_at")) for e in events if ts(e.get("observed_at"))), default=None)

    # ENTRY_DECISION_CHANGED records are sufficient for exact episode starts,
    # but old event schema intentionally does not persist every evaluation.
    # Replay therefore evaluates only signals close to a recorded episode
    # transition; older/no-overlap rows are reported as NO_SONAR_COVERAGE,
    # not mislabeled as suppressions.
    by_symbol: dict[str, list[dict[str, Any]]] = {}
    for e in events:
        by_symbol.setdefault(str(e.get("symbol") or "").upper(), []).append(e)

    rows = []
    for s in signals:
        ready_at = ts(s.get("ready_at") or s.get("decision_at") or s.get("admitted_at"))
        symbol = str(s.get("symbol") or "").upper()
        if ready_at is None:
            continue
        nearest = None
        nearest_delta = None
        for e in by_symbol.get(symbol, []):
            eat = ts(e.get("observed_at"))
            if eat is None:
                continue
            delta = abs((eat - ready_at).total_seconds())
            if nearest_delta is None or delta < nearest_delta:
                nearest, nearest_delta = e, delta
        covered = bool(nearest is not None and nearest_delta is not None and nearest_delta <= args.max_age_seconds)
        action = str((nearest or {}).get("to") or "")
        gate = bool(covered and action in ACTIONABLE)
        rows.append({
            "signal_id": s.get("signal_id"),
            "symbol": symbol,
            "ready_at": ready_at.isoformat(),
            "covered": covered,
            "nearest_decision_transition_seconds": nearest_delta,
            "decision_action": action or None,
            "strength_first_admit": gate if covered else None,
            **outcome(s),
        })

    covered = [r for r in rows if r["covered"]]
    admitted = [r for r in covered if r["strength_first_admit"]]
    suppressed = [r for r in covered if r["strength_first_admit"] is False]
    def c(items, key): return sum(1 for r in items if r.get(key))
    result = {
        "model": "SPOT_V4_FAST_STRENGTH_FIRST_FROZEN_REPLAY_V1",
        "max_age_seconds": args.max_age_seconds,
        "first_sonar_transition_at": first_event.isoformat() if first_event else None,
        "legacy_fast_total": len(rows),
        "replay_overlap_covered": len(covered),
        "no_sonar_coverage": len(rows) - len(covered),
        "strength_first_admitted": len(admitted),
        "strength_first_suppressed": len(suppressed),
        "covered_legacy_tp1_plus": c(covered, "tp1_plus"),
        "admitted_tp1_plus": c(admitted, "tp1_plus"),
        "suppressed_winners": c(suppressed, "tp1_plus"),
        "suppressed_invalid_before_tp1": c(suppressed, "invalid_before_tp1"),
        "suppressed_pre_tp1_failure": c(suppressed, "pre_tp1_failure"),
        "covered_legacy_precision_tp1_pct": (
            round(c(covered, "tp1_plus") / len(covered) * 100, 2) if covered else None
        ),
        "strength_first_precision_tp1_pct": (
            round(c(admitted, "tp1_plus") / len(admitted) * 100, 2) if admitted else None
        ),
        "winner_recall_on_covered_pct": (
            round(c(admitted, "tp1_plus") / c(covered, "tp1_plus") * 100, 2)
            if c(covered, "tp1_plus") else None
        ),
        "methodology": {
            "causal": True,
            "uses_recorded_entry_decision_transitions": True,
            "uncovered_history_is_not_counted_as_suppressed": True,
            "limitation": "OLD_EVENT_SCHEMA_LACKS_EVERY_CYCLE_SNAPSHOT_AND_FULL_MFE_WINDOWS",
        },
        "rows": rows,
    }
    output = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True, default=str) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output, encoding="utf-8")
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
