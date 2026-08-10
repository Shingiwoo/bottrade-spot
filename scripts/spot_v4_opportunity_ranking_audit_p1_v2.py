#!/usr/bin/env python3
from __future__ import annotations

"""P1 V2 audit: correct open-room edge provenance without outcome tuning.

The historical P1 V1 report is retained as evidence. V2 re-scores the same
frozen R5/V1/V5 inputs, marks baseline READY explicitly as canonical for scoring,
and prevents OPEN_ROOM rows from treating canonical TP1 distance as remaining
structural edge. Outcomes are joined only after score/tier freeze.
"""

import argparse
from collections import Counter, defaultdict
from datetime import UTC, datetime
import importlib.util
import json
from pathlib import Path
import sys
from typing import Any, Mapping

GIT_ROOT = Path(__file__).resolve().parents[1]
if str(GIT_ROOT) in sys.path:
    sys.path.remove(str(GIT_ROOT))
sys.path.insert(0, str(GIT_ROOT))

from screener_v33.spot_v4.ranking import HIGH_PRIORITY, MEDIUM_PRIORITY  # noqa: E402
from screener_v33.spot_v4.ranking_v2 import (  # noqa: E402
    EDGE_OPEN_UNBOUNDED,
    as_dict,
    evaluate_opportunity,
)

MODEL = "SPOT_V4_OPPORTUNITY_RANKING_AUDIT_P1_V2"
SCHEMA_VERSION = "1.0.0"


def _load_v1_module():
    path = Path(__file__).resolve().parent / "spot_v4_opportunity_ranking_audit_p1.py"
    spec = importlib.util.spec_from_file_location("spot_v4_p1_v1_audit_dep", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("P1_V1_AUDIT_LOAD_FAILED")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


v1audit = _load_v1_module()


def amap(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def alist(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def load(path: Path, fragment: str) -> Mapping[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, Mapping):
        raise RuntimeError(f"INVALID_REPORT_ROOT:{path}")
    model = str(payload.get("model") or "")
    if fragment not in model:
        raise RuntimeError(f"REPORT_MODEL_MISMATCH:{path}:{model}")
    return payload


def tier_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[str(row.get("tier") or "UNKNOWN")].append(row)
    out: dict[str, Any] = {}
    for tier, items in sorted(grouped.items()):
        outcomes = Counter(str(item.get("canonical_outcome") or "NO_REPLAY") for item in items)
        tp1, stop = outcomes.get("TP1_FIRST", 0), outcomes.get("STOP_FIRST", 0)
        resolved = tp1 + stop
        out[tier] = {
            "generation_count": len(items),
            "resolved_count": resolved,
            "tp1_first_count": tp1,
            "stop_first_count": stop,
            "tp1_rate_pct": round(tp1 / resolved * 100.0, 3) if resolved else None,
            "symbols": sorted({str(item.get("symbol") or "") for item in items}),
            "outcomes": dict(outcomes),
        }
    return out


def build_report(
    r5: Mapping[str, Any],
    shadow_report: Mapping[str, Any],
    v5: Mapping[str, Any],
    p1_v1: Mapping[str, Any],
) -> dict[str, Any]:
    base, base_meta = v1audit.index_generations(r5)
    shadow, shadow_meta = v1audit.index_generations(shadow_report)
    meta = {**shadow_meta, **base_meta}

    scored_ready: list[dict[str, Any]] = []
    baseline_outcomes: Counter[str] = Counter()
    leakage = 0
    ready_mutation = 0
    open_room_corrections = 0

    for (symbol, number), raw in sorted(base.items()):
        if not v1audit.baseline_ready(raw):
            continue
        row = v1audit.enrich_pre_entry(raw, meta.get(symbol, {}))
        row["canonical_ready"] = True
        row["status"] = "READY_SIGNAL"
        rank = evaluate_opportunity(row, lifecycle_state="CANONICAL_READY")
        frozen = as_dict(rank, source_row=row)
        leakage += len(frozen.get("outcome_fields_used") or [])
        ready_mutation += int(bool(frozen.get("ready_created")))
        open_room_corrections += int(frozen.get("remaining_edge_provenance") == EDGE_OPEN_UNBOUNDED)
        canonical = v1audit.outcome(raw)
        baseline_outcomes[canonical] += 1
        scored_ready.append({
            "symbol": symbol,
            "generation_number": number,
            **frozen,
            "canonical_outcome": canonical,
        })

    tiers = tier_summary(scored_ready)
    baseline_tp1 = baseline_outcomes.get("TP1_FIRST", 0)
    baseline_stop = baseline_outcomes.get("STOP_FIRST", 0)
    baseline_resolved = baseline_tp1 + baseline_stop
    baseline_rate = round(baseline_tp1 / baseline_resolved * 100.0, 3) if baseline_resolved else None

    high = [row for row in scored_ready if row.get("tier") == HIGH_PRIORITY]
    high_outcomes = Counter(str(row.get("canonical_outcome") or "NO_REPLAY") for row in high)
    high_tp1, high_stop = high_outcomes.get("TP1_FIRST", 0), high_outcomes.get("STOP_FIRST", 0)
    high_resolved = high_tp1 + high_stop
    high_rate = round(high_tp1 / high_resolved * 100.0, 3) if high_resolved else None

    top2 = [row for row in scored_ready if row.get("tier") in {HIGH_PRIORITY, MEDIUM_PRIORITY}]
    top2_outcomes = Counter(str(row.get("canonical_outcome") or "NO_REPLAY") for row in top2)
    top2_tp1, top2_stop = top2_outcomes.get("TP1_FIRST", 0), top2_outcomes.get("STOP_FIRST", 0)
    top2_resolved = top2_tp1 + top2_stop
    top2_rate = round(top2_tp1 / top2_resolved * 100.0, 3) if top2_resolved else None

    active_state = amap(v5.get("active_symbol_state"))
    active_rows: list[dict[str, Any]] = []
    active_tiers: Counter[str] = Counter()
    for symbol, state_raw in sorted(active_state.items()):
        state = amap(state_raw)
        try:
            number = int(state.get("generation_number") or 0)
        except (TypeError, ValueError):
            number = 0
        key = (str(symbol).upper(), number)
        canonical = bool(state.get("canonical_ready"))
        source = base.get(key) if canonical else shadow.get(key)
        if source is None:
            source = base.get(key) or shadow.get(key)
        if source is None:
            continue
        row = v1audit.enrich_pre_entry(source, meta.get(str(symbol).upper(), {}))
        if canonical:
            row["canonical_ready"] = True
            row["status"] = "READY_SIGNAL"
        rank = evaluate_opportunity(row, lifecycle_state=str(state.get("state") or ""))
        frozen = as_dict(rank, source_row=row)
        leakage += len(frozen.get("outcome_fields_used") or [])
        ready_mutation += int(bool(frozen.get("ready_created")))
        active_tiers[frozen["tier"]] += 1
        active_rows.append({"symbol": str(symbol).upper(), "generation_number": number, "canonical_ready": canonical, **frozen})

    active_rows.sort(key=lambda row: (-float(row.get("score") or 0.0), str(row.get("symbol") or "")))
    for idx, row in enumerate(active_rows, start=1):
        row["rank"] = idx

    prior_active = {str(row.get("symbol") or ""): row for row in alist(p1_v1.get("active_rankings")) if isinstance(row, Mapping)}
    transitions: Counter[str] = Counter()
    for row in active_rows:
        before = amap(prior_active.get(str(row.get("symbol") or ""))).get("tier") or "MISSING"
        transitions[f"{before}->{row.get('tier')}"] += 1

    recommendation = "HOLD"
    if (
        high_resolved >= 5
        and high_rate is not None
        and high_rate >= 60.0
        and baseline_rate is not None
        and high_rate >= baseline_rate
        and leakage == 0
        and ready_mutation == 0
    ):
        recommendation = "FORWARD_SHADOW_HIGH_TIER_CANDIDATE"

    return {
        "schema_version": SCHEMA_VERSION,
        "model": MODEL,
        "read_only": True,
        "generated_at": datetime.now(UTC).isoformat(),
        "code_source": "GIT_CHECKOUT",
        "methodology": "P1_V1_PRESERVED_OPEN_ROOM_EDGE_PROVENANCE_CORRECTED_OUTCOME_JOIN_AFTER_SCORE",
        "baseline_ready": {
            "generation_count": len(scored_ready),
            "resolved_count": baseline_resolved,
            "tp1_first_count": baseline_tp1,
            "stop_first_count": baseline_stop,
            "tp1_rate_pct": baseline_rate,
        },
        "tier_outcome_summary": tiers,
        "high_priority": {
            "generation_count": len(high),
            "resolved_count": high_resolved,
            "tp1_first_count": high_tp1,
            "stop_first_count": high_stop,
            "tp1_rate_pct": high_rate,
            "outcomes": dict(high_outcomes),
        },
        "top_two_tiers": {
            "generation_count": len(top2),
            "resolved_count": top2_resolved,
            "tp1_first_count": top2_tp1,
            "stop_first_count": top2_stop,
            "tp1_rate_pct": top2_rate,
        },
        "open_room_edge_correction_count": open_room_corrections,
        "active_tier_counts": dict(active_tiers),
        "active_tier_transitions_from_v1": dict(transitions),
        "active_rankings": active_rows,
        "outcome_leakage_field_count": leakage,
        "ready_mutation_count": ready_mutation,
        "p1_v2_recommendation": recommendation,
        "safety": {
            "execution_effect": "NONE",
            "canonical_ready_mutated": False,
            "risk_policy_changed": False,
            "room_policy_changed": False,
            "trigger_policy_changed": False,
            "smc_policy_changed": False,
            "chase_policy_changed": False,
            "executor_changed": False,
        },
    }


def print_compact(report: Mapping[str, Any]) -> None:
    base = amap(report.get("baseline_ready"))
    high = amap(report.get("high_priority"))
    top2 = amap(report.get("top_two_tiers"))
    print(MODEL)
    print("READ_ONLY=TRUE")
    print("V4_CODE_SOURCE=GIT_CHECKOUT")
    print("METHODOLOGY=P1_V1_PRESERVED_OPEN_ROOM_EDGE_PROVENANCE_CORRECTED_OUTCOME_JOIN_AFTER_SCORE")
    print(f"BASELINE_READY_GENERATION_COUNT={base.get('generation_count')}")
    print(f"BASELINE_TP1_RATE_PCT={base.get('tp1_rate_pct')}")
    print("TIER_OUTCOME_SUMMARY=" + json.dumps(amap(report.get("tier_outcome_summary")), sort_keys=True))
    print(f"HIGH_RESOLVED_COUNT={high.get('resolved_count')}")
    print(f"HIGH_TP1_FIRST={high.get('tp1_first_count')}")
    print(f"HIGH_STOP_FIRST={high.get('stop_first_count')}")
    print(f"HIGH_TP1_RATE_PCT={high.get('tp1_rate_pct')}")
    print(f"TOP2_TP1_RATE_PCT={top2.get('tp1_rate_pct')}")
    print(f"OPEN_ROOM_EDGE_CORRECTION_COUNT={report.get('open_room_edge_correction_count')}")
    print("ACTIVE_TIER_COUNTS=" + json.dumps(amap(report.get("active_tier_counts")), sort_keys=True))
    print("ACTIVE_TIER_TRANSITIONS_FROM_V1=" + json.dumps(amap(report.get("active_tier_transitions_from_v1")), sort_keys=True))
    print(f"OUTCOME_LEAKAGE_FIELD_COUNT={report.get('outcome_leakage_field_count')}")
    print(f"READY_MUTATION_COUNT={report.get('ready_mutation_count')}")
    print(f"P1_V2_RECOMMENDATION={report.get('p1_v2_recommendation')}")
    for row in alist(report.get("active_rankings")):
        print("ACTIVE_RANK_V2=" + json.dumps(row, sort_keys=True))
    print("PRODUCTION_GATE_CHANGE=NO")


def main() -> int:
    parser = argparse.ArgumentParser(description="SPOT V4 P1 V2 opportunity ranking audit")
    parser.add_argument("--r5-report", type=Path, required=True)
    parser.add_argument("--v1-report", type=Path, required=True)
    parser.add_argument("--v5-report", type=Path, required=True)
    parser.add_argument("--p1-v1-report", type=Path, required=True)
    parser.add_argument("--json-out", type=Path, required=True)
    args = parser.parse_args()

    r5 = load(args.r5_report.resolve(), "V6_R5")
    shadow = load(args.v1_report.resolve(), "SPOT_V4_PERSISTENT_PROMOTION_REARM_SHADOW_V1")
    v5 = load(args.v5_report.resolve(), "SPOT_V4_PERSISTENT_LIFECYCLE_AUDIT_V5")
    p1_v1 = load(args.p1_v1_report.resolve(), "SPOT_V4_OPPORTUNITY_RANKING_AUDIT_P1")
    report = build_report(r5, shadow, v5, p1_v1)
    if int(report.get("outcome_leakage_field_count") or 0) != 0:
        raise RuntimeError("OUTCOME_LEAKAGE_IN_RANKING_SCORE")
    if int(report.get("ready_mutation_count") or 0) != 0:
        raise RuntimeError("RANKING_CREATED_READY_INVARIANT_FAILED")
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(report, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
    print(f"FULL_REPORT={args.json_out}")
    print_compact(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
