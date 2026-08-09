#!/usr/bin/env python3
from __future__ import annotations

"""Research-only quality-reset attribution for continuation re-arm V6 R2.

R3 does not create READY and does not change thresholds. It consumes one or
more persisted V6 R2 reports and measures point-in-time features that may
separate weak re-arm generations from later high-quality generations.

Canonical TP1 outcome is preserved. A separate +4% milestone label is emitted
only for research because TP1 in the current plan is max(4%, 2R); this makes it
possible to distinguish a poor entry from a reasonable move that failed to
reach the stricter 2R target.
"""

import argparse
import glob
import json
import math
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional

MODEL = "SPOT_CONTINUATION_REARM_QUALITY_RESET_ATTRIBUTION_V6_R3"
SCHEMA_VERSION = "1.0.0"


def amap(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def alist(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def fnum(value: Any) -> Optional[float]:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def parse_ts(value: Any) -> Optional[datetime]:
    if not value:
        return None
    text = str(value)
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return None


def pct(a: Optional[float], b: Optional[float]) -> Optional[float]:
    if a is None or b is None or b <= 0:
        return None
    return (a / b - 1.0) * 100.0


def minutes_between(later: Any, earlier: Any) -> Optional[float]:
    a, b = parse_ts(later), parse_ts(earlier)
    if a is None or b is None:
        return None
    return max(0.0, (a - b).total_seconds() / 60.0)


def generation_features(symbol: str, lineage: str, generation: Mapping[str, Any]) -> dict[str, Any]:
    support = amap(amap(generation.get("execution_support")).get("selected"))
    plan = amap(generation.get("research_plan"))
    outcome = amap(generation.get("ordered_tp1_replay"))
    smc = amap(generation.get("smc"))
    snr = amap(generation.get("support_resistance"))
    entry = fnum(generation.get("entry_reference"))
    support_price = fnum(support.get("support_price"))
    tp1 = fnum(plan.get("tp1"))
    risk = fnum(plan.get("risk_pct"))
    mfe = fnum(outcome.get("mfe_pct_until_event"))
    if mfe is None:
        mfe = fnum(outcome.get("mfe_pct"))
    mae = fnum(outcome.get("mae_pct_until_event"))
    if mae is None:
        mae = fnum(outcome.get("mae_pct"))
    canonical = str(outcome.get("state") or "NO_REPLAY")
    four_pct_before_terminal = bool(mfe is not None and mfe + 1e-9 >= 4.0)
    if canonical == "TP1_FIRST":
        milestone = "TP1_FIRST"
    elif canonical == "STOP_FIRST" and four_pct_before_terminal:
        milestone = "FOUR_PCT_BEFORE_STOP"
    elif canonical == "STOP_FIRST":
        milestone = "STOP_BEFORE_FOUR_PCT"
    else:
        milestone = canonical
    return {
        "symbol": symbol,
        "lineage_id": lineage,
        "generation": int(generation.get("generation_number") or 0),
        "trigger_at": generation.get("trigger_at"),
        "entry": entry,
        "breakout": fnum(generation.get("breakout_level")),
        "local_chase_pct": fnum(generation.get("local_chase_pct")),
        "volume_accel": fnum(generation.get("volume_accel")),
        "risk_pct": risk,
        "tp1": tp1,
        "tp1_distance_pct": pct(tp1, entry),
        "support_source": support.get("source"),
        "support_tf": support.get("timeframe"),
        "support_price": support_price,
        "support_distance_pct": pct(entry, support_price),
        "support_confirmed_at": support.get("confirmed_at"),
        "support_age_minutes": minutes_between(generation.get("trigger_at"), support.get("confirmed_at")),
        "support_provenance": support.get("provenance"),
        "smc_structure_score": fnum(smc.get("structure_score")),
        "smc_execution_score": fnum(smc.get("execution_readiness_score")),
        "smc_confluence": bool(smc.get("production_confluence", False)),
        "room_state": snr.get("room_state"),
        "canonical_outcome": canonical,
        "four_pct_before_terminal": four_pct_before_terminal,
        "milestone_outcome": milestone,
        "mfe_pct": mfe,
        "mae_pct": mae,
    }


def rule_flags(row: Mapping[str, Any]) -> dict[str, bool]:
    risk = fnum(row.get("risk_pct"))
    age = fnum(row.get("support_age_minutes"))
    chase = fnum(row.get("local_chase_pct"))
    vol = fnum(row.get("volume_accel"))
    tp1d = fnum(row.get("tp1_distance_pct"))
    support_distance = fnum(row.get("support_distance_pct"))
    return {
        # Single-feature diagnostics.
        "RISK_LE_2P0": risk is not None and risk <= 2.0 + 1e-9,
        "RISK_LE_2P5": risk is not None and risk <= 2.5 + 1e-9,
        "SUPPORT_AGE_LE_5M": age is not None and age <= 5.0 + 1e-9,
        "SUPPORT_AGE_LE_10M": age is not None and age <= 10.0 + 1e-9,
        "SUPPORT_DISTANCE_LE_1P5": support_distance is not None and support_distance <= 1.5 + 1e-9,
        "TP1_DISTANCE_LE_4P25": tp1d is not None and tp1d <= 4.25 + 1e-9,
        # Predeclared combinations. These are attribution probes, never gates.
        "RISK_LE_2P5_AND_SUPPORT_AGE_LE_10M": bool(
            risk is not None and risk <= 2.5 + 1e-9 and age is not None and age <= 10.0 + 1e-9
        ),
        "COMPACT_GEOMETRY": bool(
            risk is not None and risk <= 2.5 + 1e-9
            and support_distance is not None and support_distance <= 1.75 + 1e-9
            and tp1d is not None and tp1d <= 5.0 + 1e-9
        ),
        "BALANCED_REACCELERATION": bool(
            risk is not None and risk <= 2.5 + 1e-9
            and chase is not None and chase <= 0.35 + 1e-9
            and vol is not None and 1.20 - 1e-9 <= vol <= 2.50 + 1e-9
        ),
    }


def summarize_rule(rows: Iterable[Mapping[str, Any]], rule: str) -> dict[str, Any]:
    selected = [row for row in rows if bool(amap(row.get("rule_flags")).get(rule, False))]
    canonical = Counter(str(row.get("canonical_outcome") or "NO_REPLAY") for row in selected)
    milestone = Counter(str(row.get("milestone_outcome") or "NO_REPLAY") for row in selected)
    tp1 = canonical.get("TP1_FIRST", 0)
    stops = canonical.get("STOP_FIRST", 0)
    resolved = tp1 + stops
    four_or_tp1 = tp1 + milestone.get("FOUR_PCT_BEFORE_STOP", 0)
    return {
        "selected_count": len(selected),
        "resolved_tp1_stop_count": resolved,
        "tp1_first_count": tp1,
        "stop_first_count": stops,
        "canonical_tp1_rate_pct": round(tp1 / resolved * 100.0, 3) if resolved else None,
        "four_pct_or_tp1_count": four_or_tp1,
        "four_pct_or_tp1_rate_pct": round(four_or_tp1 / resolved * 100.0, 3) if resolved else None,
        "canonical_outcomes": dict(canonical),
        "milestone_outcomes": dict(milestone),
        "small_sample_warning": len(selected) < 20,
    }


def load_report(path: Path) -> Mapping[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, Mapping):
        raise RuntimeError(f"INVALID_REPORT_ROOT:{path}")
    return payload


def resolve_paths(items: list[str]) -> list[Path]:
    paths: list[Path] = []
    for item in items:
        matches = glob.glob(item)
        if matches:
            paths.extend(Path(match) for match in matches)
        else:
            paths.append(Path(item))
    unique: list[Path] = []
    seen: set[Path] = set()
    for path in paths:
        resolved = path.resolve()
        if resolved not in seen:
            seen.add(resolved)
            unique.append(resolved)
    return unique


def build_report(paths: list[Path]) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    input_models: Counter[str] = Counter()
    for path in paths:
        payload = load_report(path)
        input_models[str(payload.get("model") or "UNKNOWN")] += 1
        audit = amap(payload.get("generation_audit"))
        for lineage in alist(audit.get("rows")):
            if not isinstance(lineage, Mapping):
                continue
            symbol = str(lineage.get("symbol") or "")
            lineage_id = str(lineage.get("rearm_lineage_id") or "")
            for generation in alist(lineage.get("generations")):
                if not isinstance(generation, Mapping) or not bool(generation.get("strategy_ready_executable_shadow")):
                    continue
                feature = generation_features(symbol, lineage_id, generation)
                feature["rule_flags"] = rule_flags(feature)
                rows.append(feature)
    rules = sorted({rule for row in rows for rule in amap(row.get("rule_flags")).keys()})
    return {
        "schema_version": SCHEMA_VERSION,
        "model": MODEL,
        "read_only": True,
        "input_reports": [str(path) for path in paths],
        "input_models": dict(input_models),
        "ready_generation_count": len(rows),
        "symbol_count": len({str(row.get("symbol")) for row in rows}),
        "canonical_outcomes": dict(Counter(str(row.get("canonical_outcome")) for row in rows)),
        "milestone_outcomes": dict(Counter(str(row.get("milestone_outcome")) for row in rows)),
        "rule_sweep": {rule: summarize_rule(rows, rule) for rule in rules},
        "rows": rows,
        "safety": {
            "research_only": True,
            "core_strategy_changed": False,
            "core_thresholds_changed": False,
            "risk_caps_changed": False,
            "room_threshold_changed": False,
            "rr_threshold_changed": False,
            "ready_creation_changed": False,
            "executor_changed": False,
            "production_state_touched": False,
            "outcome_used_for_rule_selection": False,
            "warning": "Rule sweep is descriptive attribution only. Small cohorts must not be promoted to production gates.",
        },
    }


def print_compact(report: Mapping[str, Any]) -> None:
    print("SPOT_CONTINUATION_REARM_QUALITY_RESET_ATTRIBUTION_V6_R3")
    print("READ_ONLY=TRUE")
    print(f"INPUT_REPORT_COUNT={len(alist(report.get('input_reports')))}")
    print(f"READY_GENERATION_COUNT={report.get('ready_generation_count', 0)}")
    print(f"SYMBOL_COUNT={report.get('symbol_count', 0)}")
    print("CANONICAL_OUTCOMES=" + json.dumps(amap(report.get("canonical_outcomes")), sort_keys=True))
    print("MILESTONE_OUTCOMES=" + json.dumps(amap(report.get("milestone_outcomes")), sort_keys=True))
    for rule, summary in amap(report.get("rule_sweep")).items():
        print(f"RULE={rule} SUMMARY=" + json.dumps(summary, sort_keys=True))
    for row in alist(report.get("rows")):
        if str(row.get("symbol")) != "TUTUSDT":
            continue
        print("TUT_R3_READY_GEN=" + json.dumps({
            "generation": row.get("generation"),
            "trigger_at": row.get("trigger_at"),
            "risk_pct": row.get("risk_pct"),
            "tp1_distance_pct": row.get("tp1_distance_pct"),
            "support_age_minutes": row.get("support_age_minutes"),
            "support_distance_pct": row.get("support_distance_pct"),
            "local_chase_pct": row.get("local_chase_pct"),
            "volume_accel": row.get("volume_accel"),
            "canonical_outcome": row.get("canonical_outcome"),
            "milestone_outcome": row.get("milestone_outcome"),
            "mfe_pct": row.get("mfe_pct"),
            "mae_pct": row.get("mae_pct"),
            "rules": [name for name, passed in amap(row.get("rule_flags")).items() if passed],
        }, sort_keys=True))
    print("PRODUCTION_GATE_CHANGE=NO")


def main() -> int:
    parser = argparse.ArgumentParser(description="Research-only V6 R3 quality-reset attribution")
    parser.add_argument("reports", nargs="+", help="V6 R2 JSON report path(s) or glob(s)")
    parser.add_argument("--json-out", default="")
    args = parser.parse_args()
    paths = resolve_paths(args.reports)
    missing = [str(path) for path in paths if not path.is_file()]
    if missing:
        print(json.dumps({"error": "REPORT_NOT_FOUND", "paths": missing}, indent=2))
        return 2
    report = build_report(paths)
    if args.json_out:
        out = Path(args.json_out).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
        print(f"FULL_REPORT={out}")
    print_compact(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
