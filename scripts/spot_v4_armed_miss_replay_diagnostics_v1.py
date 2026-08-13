#!/usr/bin/env python3
from __future__ import annotations

"""Read-only diagnostics for the V4 ARMED-miss generation-rearm replay.

This script does not alter candidate selection. It decomposes the already-fixed
*earliest qualifying candidate per symbol* cohort by ex-ante features that were
available at candidate time (generation number, age since ARMED anchor, EMA13
hold depth, room state/open-room semantics) and by one hindsight-only diagnostic
(before/after first +4%).

The rule sweep is exploratory research only. It must not be interpreted as a
production gate or as independent validation because the same historical cohort
provides the outcomes being summarized.
"""

import argparse
from collections import Counter
from datetime import UTC, datetime
import json
import math
from pathlib import Path
from typing import Any, Callable, Mapping

MODEL = "SPOT_V4_ARMED_MISS_REPLAY_DIAGNOSTICS_V1"
SOURCE_MODEL = "SPOT_V4_ARMED_MISS_GENERATION_REARM_REPLAY_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"


def amap(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def alist(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def fnum(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def its(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    text = str(value).strip().replace("Z", "+00:00")
    try:
        stamp = datetime.fromisoformat(text)
    except ValueError:
        return None
    return stamp.astimezone(UTC) if stamp.tzinfo else stamp.replace(tzinfo=UTC)


def load_report(path: Path) -> Mapping[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, Mapping):
        raise RuntimeError("REPORT_INVALID_ROOT")
    if str(payload.get("model") or "") != SOURCE_MODEL:
        raise RuntimeError(f"REPORT_MODEL_MISMATCH:{payload.get('model')}")
    return payload


def candidate_rows(report: Mapping[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for source in alist(report.get("symbols")):
        if not isinstance(source, Mapping):
            continue
        primary = source.get("primary_candidate")
        if not isinstance(primary, Mapping):
            continue
        candidate = dict(primary)
        outcome = str(amap(candidate.get("ordered_tp1_replay")).get("state") or "NO_REPLAY")
        acceptance = amap(amap(candidate.get("generation_rearm")).get("acceptance"))
        room = amap(candidate.get("room"))
        anchor = its(source.get("anchor_at"))
        at = its(candidate.get("candidate_at"))
        delay = (at - anchor).total_seconds() / 60.0 if at is not None and anchor is not None else None
        hold5 = int(acceptance.get("ema13_hold_5m") or 0)
        hold15 = int(acceptance.get("ema13_hold_15m") or 0)
        rows.append({
            "symbol": str(source.get("symbol") or "").upper(),
            "candidate_at": candidate.get("candidate_at"),
            "anchor_at": source.get("anchor_at"),
            "delay_from_anchor_minutes": round(delay, 6) if delay is not None else None,
            "generation_number": int(candidate.get("generation_number") or 0),
            "candidate_before_first_4": candidate.get("candidate_before_first_4"),
            "lead_minutes_before_4pct": candidate.get("lead_minutes_before_4pct"),
            "outcome": outcome,
            "ema13_hold_5m": hold5,
            "ema13_hold_15m": hold15,
            "ema13_hold_max": max(hold5, hold15),
            "room_state": str(room.get("room_state") or "UNKNOWN"),
            "room_pct": fnum(room.get("room_pct")),
            "open_room_proxy": bool(room.get("open_room_policy_equivalent_proxy_used")),
        })
    rows.sort(key=lambda row: (its(row.get("candidate_at")) or datetime.max.replace(tzinfo=UTC), row["symbol"]))
    return rows


def summarize(rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    outcomes = Counter(str(row.get("outcome") or "NO_REPLAY") for row in rows)
    tp1 = outcomes.get("TP1_FIRST", 0)
    stop = outcomes.get("STOP_FIRST", 0)
    resolved = tp1 + stop
    return {
        "count": len(rows),
        "resolved": resolved,
        "tp1_first": tp1,
        "stop_first": stop,
        "tp1_rate_pct": round(tp1 / resolved * 100.0, 3) if resolved else None,
        "outcomes": dict(sorted(outcomes.items())),
        "symbols": [str(row.get("symbol") or "") for row in rows],
    }


def group(rows: list[Mapping[str, Any]], fn: Callable[[Mapping[str, Any]], str]) -> dict[str, Any]:
    grouped: dict[str, list[Mapping[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(fn(row), []).append(row)
    return {key: summarize(value) for key, value in sorted(grouped.items())}


def delay_bucket(row: Mapping[str, Any]) -> str:
    value = fnum(row.get("delay_from_anchor_minutes"))
    if value is None:
        return "UNKNOWN"
    if value <= 30:
        return "LE_30M"
    if value <= 60:
        return "31_60M"
    if value <= 120:
        return "61_120M"
    if value <= 240:
        return "121_240M"
    return "GT_240M"


def generation_bucket(row: Mapping[str, Any]) -> str:
    number = int(row.get("generation_number") or 0)
    if number <= 0:
        return "UNKNOWN"
    return str(number) if number <= 3 else "4_PLUS"


def hold_bucket(row: Mapping[str, Any]) -> str:
    hold = int(row.get("ema13_hold_max") or 0)
    if hold <= 4:
        return "HOLD_4"
    if hold <= 6:
        return "HOLD_5_6"
    return "HOLD_7_PLUS"


def _rule_rows(rows: list[Mapping[str, Any]], predicate: Callable[[Mapping[str, Any]], bool]) -> list[Mapping[str, Any]]:
    return [row for row in rows if predicate(row)]


def rule_sweep(rows: list[Mapping[str, Any]]) -> list[dict[str, Any]]:
    rules: list[tuple[str, Callable[[Mapping[str, Any]], bool]]] = [
        ("ALL_RECOVERED", lambda r: True),
        ("DELAY_LE_60M", lambda r: (fnum(r.get("delay_from_anchor_minutes")) or math.inf) <= 60.0),
        ("DELAY_LE_120M", lambda r: (fnum(r.get("delay_from_anchor_minutes")) or math.inf) <= 120.0),
        ("DELAY_LE_240M", lambda r: (fnum(r.get("delay_from_anchor_minutes")) or math.inf) <= 240.0),
        ("GEN_LE_2", lambda r: 0 < int(r.get("generation_number") or 0) <= 2),
        ("GEN_LE_3", lambda r: 0 < int(r.get("generation_number") or 0) <= 3),
        ("EMA_HOLD_GE_5", lambda r: int(r.get("ema13_hold_max") or 0) >= 5),
        ("EMA_HOLD_GE_6", lambda r: int(r.get("ema13_hold_max") or 0) >= 6),
        ("ROOM_EXPLICIT_RESISTANCE", lambda r: not bool(r.get("open_room_proxy"))),
        ("DELAY_LE_120M_AND_GEN_LE_3", lambda r: (fnum(r.get("delay_from_anchor_minutes")) or math.inf) <= 120.0 and 0 < int(r.get("generation_number") or 0) <= 3),
        ("DELAY_LE_240M_AND_GEN_LE_3", lambda r: (fnum(r.get("delay_from_anchor_minutes")) or math.inf) <= 240.0 and 0 < int(r.get("generation_number") or 0) <= 3),
        ("DELAY_LE_120M_AND_EMA_GE_5", lambda r: (fnum(r.get("delay_from_anchor_minutes")) or math.inf) <= 120.0 and int(r.get("ema13_hold_max") or 0) >= 5),
    ]
    output: list[dict[str, Any]] = []
    for name, predicate in rules:
        selected = _rule_rows(rows, predicate)
        summary = summarize(selected)
        output.append({"rule": name, **summary})
    return output


def temporal_split(rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    resolved = [row for row in rows if str(row.get("outcome")) in {"TP1_FIRST", "STOP_FIRST"}]
    if not resolved:
        return {"train": summarize([]), "holdout": summarize([]), "split_index": 0}
    split = max(1, min(len(resolved) - 1, int(len(resolved) * 0.6))) if len(resolved) > 1 else 1
    return {
        "policy": "EARLIEST_60PCT_CANDIDATE_TIME_TRAIN_LATEST_40PCT_HOLDOUT",
        "split_index": split,
        "train": summarize(resolved[:split]),
        "holdout": summarize(resolved[split:]),
    }


def build_report(source: Mapping[str, Any]) -> dict[str, Any]:
    rows = candidate_rows(source)
    return {
        "schema_version": SCHEMA_VERSION,
        "model": MODEL,
        "source_model": SOURCE_MODEL,
        "read_only": True,
        "execution_effect": EXECUTION_EFFECT,
        "production_gate_change": "NO",
        "methodology": {
            "fixed_candidate_policy": "EARLIEST_QUALIFIED_GENERATION_PER_SYMBOL_FROM_SOURCE_REPLAY",
            "hindsight_only_field": "candidate_before_first_4",
            "ex_ante_fields": ["delay_from_anchor_minutes", "generation_number", "ema13_hold_max", "room_state", "open_room_proxy"],
            "rule_sweep_status": "EXPLORATORY_SAME_COHORT_NOT_PROMOTION_EVIDENCE",
        },
        "overall": summarize(rows),
        "by_before_first_4_hindsight_only": group(rows, lambda r: "BEFORE_FIRST_4" if r.get("candidate_before_first_4") is True else "AFTER_FIRST_4" if r.get("candidate_before_first_4") is False else "UNKNOWN"),
        "by_delay_from_anchor": group(rows, delay_bucket),
        "by_generation_number": group(rows, generation_bucket),
        "by_ema13_hold": group(rows, hold_bucket),
        "by_room_state": group(rows, lambda r: str(r.get("room_state") or "UNKNOWN")),
        "by_open_room_proxy": group(rows, lambda r: "OPEN_ROOM_PROXY" if r.get("open_room_proxy") else "EXPLICIT_ROOM"),
        "temporal_split_overall": temporal_split(rows),
        "exploratory_ex_ante_rule_sweep": rule_sweep(rows),
        "candidates": rows,
        "safety": {
            "strategy_changed": False,
            "canonical_ready_changed": False,
            "threshold_changed": False,
            "outcome_used_for_source_candidate_selection": False,
            "same_cohort_rule_sweep_not_independent_validation": True,
        },
    }


def print_compact(report: Mapping[str, Any]) -> None:
    overall = amap(report.get("overall"))
    print(MODEL)
    print("READ_ONLY=TRUE")
    print(f"RECOVERED_CANDIDATE_COUNT={overall.get('count')}")
    print(f"RESOLVED_COUNT={overall.get('resolved')}")
    print(f"TP1_FIRST_COUNT={overall.get('tp1_first')}")
    print(f"STOP_FIRST_COUNT={overall.get('stop_first')}")
    print(f"TP1_RATE_PCT={overall.get('tp1_rate_pct')}")
    for label, summary in amap(report.get("by_before_first_4_hindsight_only")).items():
        print("FIRST4_GROUP=" + json.dumps({"group": label, **dict(amap(summary))}, sort_keys=True))
    for label, summary in amap(report.get("by_delay_from_anchor")).items():
        print("DELAY_GROUP=" + json.dumps({"group": label, **dict(amap(summary))}, sort_keys=True))
    for row in alist(report.get("exploratory_ex_ante_rule_sweep")):
        if isinstance(row, Mapping):
            print("RULE=" + json.dumps(dict(row), sort_keys=True))
    print("RULE_SWEEP_PROMOTION_EVIDENCE=FALSE")
    print("PRODUCTION_GATE_CHANGE=NO")


def main() -> int:
    parser = argparse.ArgumentParser(description="Diagnose precision of V4 ARMED-miss replay")
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--json-out", type=Path, required=True)
    args = parser.parse_args()
    source = load_report(args.report.resolve())
    report = build_report(source)
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"FULL_REPORT={args.json_out}")
    print_compact(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
