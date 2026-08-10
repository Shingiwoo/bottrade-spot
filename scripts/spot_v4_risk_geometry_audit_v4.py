#!/usr/bin/env python3
from __future__ import annotations

"""SPOT V4 risk-only geometry audit V4.

Consumes persisted R5 and V4 V1 reports.  It examines only generations that:
- have persistent acceptance,
- were not READY in baseline R5,
- are not READY in V4 V1, and
- have exactly one refined blocker: RISK.

No stop is invented and no risk cap is relaxed.  The audit only inspects the
point-in-time execution-support candidates already produced by the V6 support
hierarchy and measures how far their minimum structural risk sits above the
unchanged mode risk cap.
"""

import argparse
import importlib.util
import json
import math
import sys
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Mapping, Optional

MODEL = "SPOT_V4_RISK_ONLY_GEOMETRY_AUDIT_V4"
SCHEMA_VERSION = "1.0.0"


def _load_dep(filename: str, module_name: str):
    path = Path(__file__).resolve().with_name(filename)
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"DEPENDENCY_LOAD_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


v3 = _load_dep("spot_v4_single_blocker_counterfactual_v3.py", "spot_v4_risk_audit_v3_dep")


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


def risk_gap_class(excess_pct_points: Optional[float]) -> str:
    if excess_pct_points is None:
        return "UNAVAILABLE"
    if excess_pct_points <= 1e-9:
        return "EPSILON_BOUNDARY"
    if excess_pct_points <= 0.25 + 1e-9:
        return "NARROW_0_TO_0P25"
    if excess_pct_points <= 1.0 + 1e-9:
        return "MODERATE_0P25_TO_1P0"
    return "MATERIAL_GT_1P0"


def candidate_risk_rows(row: Mapping[str, Any]) -> list[dict[str, Any]]:
    support = amap(row.get("execution_support"))
    cap = fnum(support.get("mode_risk_cap_pct"))
    result: list[dict[str, Any]] = []
    for raw in alist(support.get("candidates")):
        if not isinstance(raw, Mapping):
            continue
        risk = fnum(raw.get("risk_pct"))
        candidate_cap = fnum(raw.get("mode_risk_cap_pct"))
        effective_cap = candidate_cap if candidate_cap is not None else cap
        if risk is None:
            continue
        excess = risk - effective_cap if effective_cap is not None else None
        result.append({
            "source": raw.get("source"),
            "timeframe": raw.get("timeframe"),
            "support_price": raw.get("support_price"),
            "invalid_below": raw.get("invalid_below"),
            "risk_pct": round(risk, 6),
            "mode_risk_cap_pct": round(effective_cap, 6) if effective_cap is not None else None,
            "risk_excess_pct_points": round(excess, 6) if excess is not None else None,
            "risk_gap_class": risk_gap_class(excess),
            "acceptance_pass": bool(raw.get("acceptance_pass")),
            "maturity_pass": bool(raw.get("maturity_pass")),
            "within_mode_risk_cap": bool(
                effective_cap is None or risk <= effective_cap + 1e-9
            ),
            "confirmed_at": raw.get("confirmed_at"),
            "provenance": raw.get("provenance"),
        })
    return result


def build_report(r5: Mapping[str, Any], v1: Mapping[str, Any]) -> dict[str, Any]:
    base_index = v3.v2.index_generations(r5)
    v1_index = v3.v2.index_generations(v1)

    rows: list[dict[str, Any]] = []
    gap_counts: Counter[str] = Counter()
    symbol_counts: Counter[str] = Counter()
    source_counts: Counter[str] = Counter()
    invariant_violations: list[dict[str, Any]] = []

    for key, row in sorted(v1_index.items()):
        symbol, generation_number = key
        base_row = base_index.get(key)
        if not bool(row.get("persistent_acceptance")):
            continue
        if bool(row.get("strategy_ready_executable_shadow")):
            continue
        if bool(base_row and base_row.get("strategy_ready_executable_shadow")):
            continue
        categories = v3.refined_blocker_categories(row)
        if categories != ("RISK",):
            continue

        candidates = candidate_risk_rows(row)
        accepted_mature = [
            item for item in candidates
            if item["acceptance_pass"] and item["maturity_pass"]
        ]
        accepted_mature.sort(key=lambda item: float(item["risk_pct"]))
        minimum = accepted_mature[0] if accepted_mature else None
        within_cap = [item for item in accepted_mature if item["within_mode_risk_cap"]]
        if within_cap:
            invariant_violations.append({
                "symbol": symbol,
                "generation_number": generation_number,
                "within_cap_candidates": within_cap,
            })

        gap = str(minimum.get("risk_gap_class") if minimum else "NO_ACCEPTED_MATURE_CANDIDATE")
        gap_counts[gap] += 1
        symbol_counts[symbol] += 1
        if minimum:
            source_counts[str(minimum.get("source") or "UNKNOWN")] += 1

        rows.append({
            "symbol": symbol,
            "generation_number": generation_number,
            "trigger_at": row.get("trigger_at"),
            "entry_reference": row.get("entry_reference"),
            "execution_support_state": amap(row.get("execution_support")).get("state"),
            "candidate_count": len(candidates),
            "accepted_mature_candidate_count": len(accepted_mature),
            "within_cap_candidate_count": len(within_cap),
            "minimum_risk_candidate": minimum,
            "all_candidates": candidates,
        })

    return {
        "schema_version": SCHEMA_VERSION,
        "model": MODEL,
        "read_only": True,
        "generated_at": datetime.now(UTC).isoformat(),
        "methodology": "RISK_ONLY_POINT_IN_TIME_SUPPORT_CANDIDATE_GEOMETRY_NO_CAP_RELAXATION",
        "risk_only_generation_count": len(rows),
        "risk_gap_classes": dict(gap_counts),
        "minimum_risk_support_sources": dict(source_counts),
        "symbol_counts": dict(symbol_counts),
        "selector_invariant_violation_count": len(invariant_violations),
        "selector_invariant_violations": invariant_violations,
        "rows": rows,
        "safety": {
            "execution_effect": "NONE",
            "risk_cap_changed": False,
            "stop_buffer_changed": False,
            "support_policy_changed": False,
            "room_policy_changed": False,
            "trigger_policy_changed": False,
            "smc_policy_changed": False,
            "invented_stop_used": False,
            "future_outcome_used_for_selection": False,
        },
    }


def print_compact(report: Mapping[str, Any]) -> None:
    print(MODEL)
    print("READ_ONLY=TRUE")
    print("METHODOLOGY=RISK_ONLY_POINT_IN_TIME_SUPPORT_CANDIDATE_GEOMETRY_NO_CAP_RELAXATION")
    print(f"RISK_ONLY_GENERATION_COUNT={report.get('risk_only_generation_count')}")
    print("RISK_GAP_CLASSES=" + json.dumps(amap(report.get("risk_gap_classes")), sort_keys=True))
    print("MINIMUM_RISK_SUPPORT_SOURCES=" + json.dumps(amap(report.get("minimum_risk_support_sources")), sort_keys=True))
    print("SYMBOL_COUNTS=" + json.dumps(amap(report.get("symbol_counts")), sort_keys=True))
    print(f"SELECTOR_INVARIANT_VIOLATION_COUNT={report.get('selector_invariant_violation_count')}")
    for row in alist(report.get("rows")):
        compact = {
            "symbol": row.get("symbol"),
            "generation_number": row.get("generation_number"),
            "trigger_at": row.get("trigger_at"),
            "entry_reference": row.get("entry_reference"),
            "candidate_count": row.get("candidate_count"),
            "accepted_mature_candidate_count": row.get("accepted_mature_candidate_count"),
            "within_cap_candidate_count": row.get("within_cap_candidate_count"),
            "minimum_risk_candidate": row.get("minimum_risk_candidate"),
        }
        print("RISK_ROW=" + json.dumps(compact, sort_keys=True))
    print("PRODUCTION_GATE_CHANGE=NO")


def main() -> int:
    parser = argparse.ArgumentParser(description="SPOT V4 risk-only geometry audit V4")
    parser.add_argument("--r5-report", type=Path, required=True)
    parser.add_argument("--v1-report", type=Path, required=True)
    parser.add_argument("--json-out", type=Path, required=True)
    args = parser.parse_args()

    r5 = v3.v2.load_report(args.r5_report.resolve(), "V6_R5")
    v1 = v3.v2.load_report(args.v1_report.resolve(), "SPOT_V4_PERSISTENT_PROMOTION_REARM_SHADOW_V1")
    report = build_report(r5, v1)
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(report, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
    print(f"FULL_REPORT={args.json_out}")
    print_compact(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
