#!/usr/bin/env python3
from __future__ import annotations

"""Rich ex-ante diagnostics for the V4 ARMED-miss replay.

Consumes an R2-enriched SPOT_V4_ARMED_MISS_GENERATION_REARM_REPLAY_V1 report.
The source candidate remains the fixed earliest qualifying generation; this
script only studies information available at candidate time. It never changes
strategy or candidate selection.

Rule sweeps are predeclared engineering diagnostics, not promotion evidence.
The same historical cohort supplies both features and outcomes, so any apparent
precision lift must later survive genuinely forward validation.
"""

import argparse
from collections import Counter
from datetime import UTC, datetime
import json
import math
from pathlib import Path
from statistics import median
from typing import Any, Callable, Mapping

MODEL = "SPOT_V4_ARMED_MISS_REPLAY_DIAGNOSTICS_V2"
SOURCE_MODEL = "SPOT_V4_ARMED_MISS_GENERATION_REARM_REPLAY_V1"
FEATURE_SCHEMA = "SPOT_V4_ARMED_MISS_EX_ANTE_FEATURES_V2"
SCHEMA_VERSION = "2.0.0"
EXECUTION_EFFECT = "NONE"
MIN_INTERPRETABLE_RULE_RESOLVED = 8
PRECISION_FLOOR_PCT = 60.0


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


def _generation_for_primary(source: Mapping[str, Any], primary: Mapping[str, Any]) -> Mapping[str, Any]:
    gid = str(primary.get("generation_id") or "")
    for raw in alist(source.get("generations")):
        if isinstance(raw, Mapping) and str(raw.get("generation_id") or "") == gid:
            return raw
    return {}


def candidate_rows(report: Mapping[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for source in alist(report.get("symbols")):
        if not isinstance(source, Mapping):
            continue
        primary = source.get("primary_candidate")
        if not isinstance(primary, Mapping):
            continue
        generation = _generation_for_primary(source, primary)
        features = amap(generation.get("ex_ante_features"))
        if features and str(features.get("schema_version") or "") != FEATURE_SCHEMA:
            raise RuntimeError(f"FEATURE_SCHEMA_MISMATCH:{source.get('symbol')}")
        outcome = str(amap(primary.get("ordered_tp1_replay")).get("state") or "NO_REPLAY")
        anchor = its(source.get("anchor_at"))
        at = its(primary.get("candidate_at"))
        delay = (at - anchor).total_seconds() / 60.0 if at is not None and anchor is not None else None
        row = {
            "symbol": str(source.get("symbol") or "").upper(),
            "candidate_at": primary.get("candidate_at"),
            "anchor_at": source.get("anchor_at"),
            "outcome": outcome,
            "generation_number": int(primary.get("generation_number") or 0),
            "delay_from_anchor_minutes": round(delay, 6) if delay is not None else None,
            "candidate_before_first_4": primary.get("candidate_before_first_4"),
            "feature_available": bool(features),
        }
        for key in (
            "local_chase_pct", "local_chase_limit_pct", "local_chase_headroom_pct",
            "volume_accel", "volume_accel_min", "volume_accel_ratio_to_min", "volume_accel_excess",
            "ema13_hold_5m", "ema13_hold_15m",
            "support_source", "support_timeframe", "support_risk_pct", "support_priority",
            "risk_pct", "mode_risk_cap_pct", "risk_cap_headroom_pct", "risk_fraction_of_cap",
            "rr_tp1", "room_state", "room_pct", "room_minimum_pct", "room_headroom_pct",
            "open_room_no_active_resistance", "smc_structure_score", "smc_execution_readiness_score",
            "smc_direction_pass", "opposing_volume_contracting",
        ):
            row[key] = features.get(key)
        rows.append(row)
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


def numeric_outcome_stats(rows: list[Mapping[str, Any]], key: str) -> dict[str, Any]:
    output: dict[str, Any] = {}
    for outcome in ("TP1_FIRST", "STOP_FIRST"):
        values = [fnum(row.get(key)) for row in rows if str(row.get("outcome")) == outcome]
        clean = sorted(value for value in values if value is not None)
        output[outcome] = {
            "count": len(clean),
            "min": clean[0] if clean else None,
            "median": round(median(clean), 6) if clean else None,
            "max": clean[-1] if clean else None,
        }
    return output


def categorical_group(rows: list[Mapping[str, Any]], key: str) -> dict[str, Any]:
    grouped: dict[str, list[Mapping[str, Any]]] = {}
    for row in rows:
        value = row.get(key)
        label = str(value) if value not in (None, "") else "UNKNOWN"
        grouped.setdefault(label, []).append(row)
    return {label: summarize(group) for label, group in sorted(grouped.items())}


def _le(key: str, limit: float) -> Callable[[Mapping[str, Any]], bool]:
    return lambda row: fnum(row.get(key)) is not None and float(row[key]) <= limit + 1e-12


def _ge(key: str, limit: float) -> Callable[[Mapping[str, Any]], bool]:
    return lambda row: fnum(row.get(key)) is not None and float(row[key]) + 1e-12 >= limit


def predeclared_rules() -> list[tuple[str, Callable[[Mapping[str, Any]], bool]]]:
    rules: list[tuple[str, Callable[[Mapping[str, Any]], bool]]] = [
        ("ALL_FEATURED", lambda r: bool(r.get("feature_available"))),
        ("RISK_FRAC_LE_050", _le("risk_fraction_of_cap", 0.50)),
        ("RISK_FRAC_LE_065", _le("risk_fraction_of_cap", 0.65)),
        ("RISK_FRAC_LE_080", _le("risk_fraction_of_cap", 0.80)),
        ("RISK_PCT_LE_150", _le("risk_pct", 1.50)),
        ("RISK_PCT_LE_200", _le("risk_pct", 2.00)),
        ("RISK_PCT_LE_250", _le("risk_pct", 2.50)),
        ("CHASE_LE_050", _le("local_chase_pct", 0.50)),
        ("CHASE_LE_100", _le("local_chase_pct", 1.00)),
        ("CHASE_LE_150", _le("local_chase_pct", 1.50)),
        ("CHASE_HEADROOM_GE_100", _ge("local_chase_headroom_pct", 1.00)),
        ("CHASE_HEADROOM_GE_150", _ge("local_chase_headroom_pct", 1.50)),
        ("VOL_RATIO_GE_110", _ge("volume_accel_ratio_to_min", 1.10)),
        ("VOL_RATIO_GE_125", _ge("volume_accel_ratio_to_min", 1.25)),
        ("VOL_RATIO_GE_150", _ge("volume_accel_ratio_to_min", 1.50)),
        ("SMC_EXEC_GE_60", _ge("smc_execution_readiness_score", 60.0)),
        ("SMC_EXEC_GE_70", _ge("smc_execution_readiness_score", 70.0)),
        ("SMC_STRUCT_GE_60", _ge("smc_structure_score", 60.0)),
        ("SMC_STRUCT_GE_70", _ge("smc_structure_score", 70.0)),
        ("RR_GE_200", _ge("rr_tp1", 2.00)),
        ("RR_GE_225", _ge("rr_tp1", 2.25)),
        ("RR_GE_250", _ge("rr_tp1", 2.50)),
        ("SUPPORT_15M", lambda r: str(r.get("support_timeframe") or "").lower() == "15m"),
        ("EXPLICIT_RESISTANCE_ROOM", lambda r: not bool(r.get("open_room_no_active_resistance"))),
        ("ROOM_HEADROOM_GE_050", _ge("room_headroom_pct", 0.50)),
        ("ROOM_HEADROOM_GE_100", _ge("room_headroom_pct", 1.00)),
    ]
    rules.extend([
        ("RISK_FRAC_LE_065_AND_SMC_EXEC_GE_60", lambda r: _le("risk_fraction_of_cap", 0.65)(r) and _ge("smc_execution_readiness_score", 60.0)(r)),
        ("CHASE_LE_100_AND_VOL_RATIO_GE_110", lambda r: _le("local_chase_pct", 1.00)(r) and _ge("volume_accel_ratio_to_min", 1.10)(r)),
        ("RISK_PCT_LE_200_AND_CHASE_LE_100", lambda r: _le("risk_pct", 2.00)(r) and _le("local_chase_pct", 1.00)(r)),
        ("SMC_EXEC_GE_60_AND_STRUCT_GE_60", lambda r: _ge("smc_execution_readiness_score", 60.0)(r) and _ge("smc_structure_score", 60.0)(r)),
        ("RISK_FRAC_LE_065_AND_VOL_RATIO_GE_110", lambda r: _le("risk_fraction_of_cap", 0.65)(r) and _ge("volume_accel_ratio_to_min", 1.10)(r)),
    ])
    return rules


def temporal_split(rows: list[Mapping[str, Any]]) -> tuple[list[Mapping[str, Any]], list[Mapping[str, Any]]]:
    resolved = [row for row in rows if str(row.get("outcome")) in {"TP1_FIRST", "STOP_FIRST"}]
    if len(resolved) <= 1:
        return resolved, []
    split = max(1, min(len(resolved) - 1, int(len(resolved) * 0.6)))
    return resolved[:split], resolved[split:]


def rule_sweep(rows: list[Mapping[str, Any]]) -> list[dict[str, Any]]:
    train, holdout = temporal_split(rows)
    output: list[dict[str, Any]] = []
    for name, predicate in predeclared_rules():
        selected = [row for row in rows if predicate(row)]
        selected_train = [row for row in train if predicate(row)]
        selected_holdout = [row for row in holdout if predicate(row)]
        overall = summarize(selected)
        train_summary = summarize(selected_train)
        holdout_summary = summarize(selected_holdout)
        interpretable = int(overall["resolved"]) >= MIN_INTERPRETABLE_RULE_RESOLVED
        floor_met = bool(
            interpretable
            and overall["tp1_rate_pct"] is not None
            and float(overall["tp1_rate_pct"]) >= PRECISION_FLOOR_PCT
        )
        output.append({
            "rule": name,
            **overall,
            "train": train_summary,
            "holdout": holdout_summary,
            "interpretable_same_cohort": interpretable,
            "same_cohort_precision_floor_met": floor_met,
            "promotion_evidence": False,
        })
    output.sort(key=lambda row: (
        not bool(row.get("same_cohort_precision_floor_met")),
        -(float(row.get("tp1_rate_pct")) if row.get("tp1_rate_pct") is not None else -1.0),
        -int(row.get("resolved") or 0),
        str(row.get("rule") or ""),
    ))
    return output


def build_report(source: Mapping[str, Any]) -> dict[str, Any]:
    rows = candidate_rows(source)
    featured = [row for row in rows if row.get("feature_available")]
    missing = [row["symbol"] for row in rows if not row.get("feature_available")]
    numeric_keys = (
        "delay_from_anchor_minutes", "generation_number", "local_chase_pct",
        "local_chase_headroom_pct", "volume_accel_ratio_to_min", "risk_pct",
        "risk_fraction_of_cap", "rr_tp1", "room_headroom_pct",
        "smc_structure_score", "smc_execution_readiness_score",
    )
    rules = rule_sweep(featured)
    floor_rules = [row for row in rules if row.get("same_cohort_precision_floor_met")]
    return {
        "schema_version": SCHEMA_VERSION,
        "model": MODEL,
        "source_model": SOURCE_MODEL,
        "feature_schema": FEATURE_SCHEMA,
        "read_only": True,
        "execution_effect": EXECUTION_EFFECT,
        "production_gate_change": "NO",
        "methodology": {
            "candidate_policy_unchanged": "EARLIEST_QUALIFIED_GENERATION_PER_SYMBOL",
            "feature_timing": "POINT_IN_TIME_EX_ANTE_ONLY",
            "rule_set": "PREDECLARED_ENGINEERING_DIAGNOSTICS_V2",
            "minimum_interpretable_same_cohort_resolved": MIN_INTERPRETABLE_RULE_RESOLVED,
            "same_cohort_precision_floor_pct": PRECISION_FLOOR_PCT,
            "rule_sweep_status": "EXPLORATORY_NOT_INDEPENDENT_NOT_PROMOTION_EVIDENCE",
            "candidate_before_first_4_usage": "HINDSIGHT_DIAGNOSTIC_ONLY_NOT_RULE_INPUT",
        },
        "overall": summarize(rows),
        "featured": summarize(featured),
        "feature_missing_symbols": missing,
        "numeric_outcome_stats": {key: numeric_outcome_stats(featured, key) for key in numeric_keys},
        "by_support_source": categorical_group(featured, "support_source"),
        "by_support_timeframe": categorical_group(featured, "support_timeframe"),
        "by_room_state": categorical_group(featured, "room_state"),
        "predeclared_rule_sweep": rules,
        "same_cohort_floor_rule_count": len(floor_rules),
        "same_cohort_floor_rules": floor_rules,
        "candidates": rows,
        "safety": {
            "strategy_changed": False,
            "candidate_selection_changed": False,
            "canonical_ready_changed": False,
            "threshold_changed": False,
            "outcome_used_for_candidate_selection": False,
            "hindsight_first_4_used_as_rule": False,
            "same_cohort_rule_sweep_not_promotion_evidence": True,
        },
    }


def print_compact(report: Mapping[str, Any]) -> None:
    overall = amap(report.get("overall"))
    featured = amap(report.get("featured"))
    print(MODEL)
    print("READ_ONLY=TRUE")
    print(f"RECOVERED_CANDIDATE_COUNT={overall.get('count')}")
    print(f"FEATURED_CANDIDATE_COUNT={featured.get('count')}")
    print(f"FEATURE_MISSING_COUNT={len(alist(report.get('feature_missing_symbols')))}")
    print(f"RESOLVED_COUNT={overall.get('resolved')}")
    print(f"TP1_FIRST_COUNT={overall.get('tp1_first')}")
    print(f"STOP_FIRST_COUNT={overall.get('stop_first')}")
    print(f"TP1_RATE_PCT={overall.get('tp1_rate_pct')}")
    for key, stats in amap(report.get("numeric_outcome_stats")).items():
        print("FEATURE_STATS=" + json.dumps({"feature": key, **dict(amap(stats))}, sort_keys=True))
    for row in alist(report.get("predeclared_rule_sweep"))[:12]:
        if isinstance(row, Mapping):
            print("TOP_RULE=" + json.dumps(dict(row), sort_keys=True))
    print(f"SAME_COHORT_FLOOR_RULE_COUNT={report.get('same_cohort_floor_rule_count')}")
    print("RULE_SWEEP_PROMOTION_EVIDENCE=FALSE")
    print("PRODUCTION_GATE_CHANGE=NO")


def main() -> int:
    parser = argparse.ArgumentParser(description="Rich ex-ante diagnostics for V4 ARMED-miss replay")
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
