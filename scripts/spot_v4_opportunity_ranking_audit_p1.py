#!/usr/bin/env python3
from __future__ import annotations

"""Persisted-report P1 audit for SPOT V4 opportunity ranking.

The audit uses only data already frozen in R5/V4 V1/V5 reports. Ranking is
computed without TP1/STOP/MFE/MAE. Outcomes are joined only after scores are
frozen to evaluate tier precision.
"""

import argparse
from collections import Counter, defaultdict
from datetime import UTC, datetime
import json
from pathlib import Path
import sys
from typing import Any, Mapping

GIT_ROOT = Path(__file__).resolve().parents[1]
if str(GIT_ROOT) in sys.path:
    sys.path.remove(str(GIT_ROOT))
sys.path.insert(0, str(GIT_ROOT))

from screener_v33.spot_v4.ranking import (  # noqa: E402
    HIGH_PRIORITY,
    MEDIUM_PRIORITY,
    as_dict,
    evaluate_opportunity,
)

MODEL = "SPOT_V4_OPPORTUNITY_RANKING_AUDIT_P1"
SCHEMA_VERSION = "1.0.0"


def amap(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def alist(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def fnum(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number


def load(path: Path, fragment: str) -> Mapping[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, Mapping):
        raise RuntimeError(f"INVALID_REPORT_ROOT:{path}")
    model = str(payload.get("model") or "")
    if fragment not in model:
        raise RuntimeError(f"REPORT_MODEL_MISMATCH:{path}:{model}")
    return payload


def generation_key(symbol: str, row: Mapping[str, Any]) -> tuple[str, int]:
    try:
        number = int(row.get("generation_number") or 0)
    except (TypeError, ValueError):
        number = 0
    return symbol.upper(), number


def index_generations(report: Mapping[str, Any]) -> tuple[dict[tuple[str, int], dict[str, Any]], dict[str, dict[str, Any]]]:
    rows: dict[tuple[str, int], dict[str, Any]] = {}
    lineage_meta: dict[str, dict[str, Any]] = {}
    for lineage_raw in alist(report.get("rows")):
        if not isinstance(lineage_raw, Mapping):
            continue
        lineage = dict(lineage_raw)
        symbol = str(lineage.get("symbol") or "").upper()
        if not symbol:
            continue
        lineage_meta[symbol] = {
            key: lineage.get(key)
            for key in ("origin_price", "origin_change_24h_pct", "anchor_at", "anchor_source", "macro_episode_id")
            if lineage.get(key) is not None
        }
        for raw in alist(lineage.get("generations")):
            if not isinstance(raw, Mapping):
                continue
            row = dict(raw)
            key = generation_key(symbol, row)
            if key[1] > 0:
                row["symbol"] = symbol
                rows[key] = row
    return rows, lineage_meta


def baseline_ready(row: Mapping[str, Any] | None) -> bool:
    return bool(row and row.get("strategy_ready_executable_shadow"))


def enrich_pre_entry(row: Mapping[str, Any], meta: Mapping[str, Any]) -> dict[str, Any]:
    """Add only pre-entry lineage context; never add outcome fields to scoring."""
    result = dict(row)
    entry = fnum(result.get("entry_reference"))
    origin = fnum(meta.get("origin_price"))
    if result.get("prior_move_consumed_pct") is None and entry and origin and origin > 0:
        result["prior_move_consumed_pct"] = max(0.0, (entry / origin - 1.0) * 100.0)
    for key in ("origin_change_24h_pct", "anchor_at", "anchor_source"):
        if key not in result and meta.get(key) is not None:
            result[key] = meta.get(key)
    return result


def outcome(row: Mapping[str, Any]) -> str:
    return str(amap(row.get("ordered_tp1_replay")).get("state") or row.get("ordered_tp1_outcome") or "NO_REPLAY").upper()


def summarize_tiers(scored_ready: list[dict[str, Any]]) -> dict[str, Any]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in scored_ready:
        grouped[str(item.get("tier") or "UNKNOWN")].append(item)
    result: dict[str, Any] = {}
    for tier, rows in sorted(grouped.items()):
        outcomes = Counter(str(row.get("canonical_outcome") or "NO_REPLAY") for row in rows)
        tp1 = outcomes.get("TP1_FIRST", 0)
        stop = outcomes.get("STOP_FIRST", 0)
        resolved = tp1 + stop
        result[tier] = {
            "generation_count": len(rows),
            "resolved_count": resolved,
            "tp1_first_count": tp1,
            "stop_first_count": stop,
            "tp1_rate_pct": round(tp1 / resolved * 100.0, 3) if resolved else None,
            "symbols": sorted({str(row.get("symbol") or "") for row in rows}),
            "outcomes": dict(outcomes),
        }
    return result


def build_report(r5: Mapping[str, Any], v1: Mapping[str, Any], v5: Mapping[str, Any]) -> dict[str, Any]:
    base, base_meta = index_generations(r5)
    shadow, shadow_meta = index_generations(v1)
    meta = {**shadow_meta, **base_meta}

    # Score canonical READY generations using their immutable R5 geometry. The
    # outcome is joined only after evaluate_opportunity() returns.
    scored_ready: list[dict[str, Any]] = []
    baseline_outcomes: Counter[str] = Counter()
    score_outcome_leakage_count = 0
    ready_mutation_count = 0
    for (symbol, number), raw in sorted(base.items()):
        if not baseline_ready(raw):
            continue
        row = enrich_pre_entry(raw, meta.get(symbol, {}))
        row["canonical_ready"] = True
        row["status"] = "READY_SIGNAL"
        rank = evaluate_opportunity(row, lifecycle_state="CANONICAL_READY")
        frozen = as_dict(rank)
        score_outcome_leakage_count += len(frozen.get("outcome_fields_used") or [])
        ready_mutation_count += int(bool(frozen.get("ready_created")))
        canonical = outcome(raw)
        baseline_outcomes[canonical] += 1
        scored_ready.append({
            "symbol": symbol,
            "generation_number": number,
            **frozen,
            "canonical_outcome": canonical,
        })

    tiers = summarize_tiers(scored_ready)
    baseline_tp1 = baseline_outcomes.get("TP1_FIRST", 0)
    baseline_stop = baseline_outcomes.get("STOP_FIRST", 0)
    baseline_resolved = baseline_tp1 + baseline_stop
    baseline_rate = round(baseline_tp1 / baseline_resolved * 100.0, 3) if baseline_resolved else None

    top_two = [row for row in scored_ready if row.get("tier") in {HIGH_PRIORITY, MEDIUM_PRIORITY}]
    top_outcomes = Counter(str(row.get("canonical_outcome") or "NO_REPLAY") for row in top_two)
    top_tp1 = top_outcomes.get("TP1_FIRST", 0)
    top_stop = top_outcomes.get("STOP_FIRST", 0)
    top_resolved = top_tp1 + top_stop
    top_rate = round(top_tp1 / top_resolved * 100.0, 3) if top_resolved else None

    # Rank exactly the V5 effective active generation per symbol. Canonical READY
    # uses immutable R5 geometry; non-READY lifecycle candidates use V1 geometry.
    active_state = amap(v5.get("active_symbol_state"))
    active_rankings: list[dict[str, Any]] = []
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
        row = enrich_pre_entry(source, meta.get(str(symbol).upper(), {}))
        if canonical:
            row["canonical_ready"] = True
            row["status"] = "READY_SIGNAL"
        rank = evaluate_opportunity(row, lifecycle_state=str(state.get("state") or ""))
        frozen = as_dict(rank)
        score_outcome_leakage_count += len(frozen.get("outcome_fields_used") or [])
        ready_mutation_count += int(bool(frozen.get("ready_created")))
        active_tiers[frozen["tier"]] += 1
        active_rankings.append({
            "symbol": str(symbol).upper(),
            "generation_number": number,
            "canonical_ready": canonical,
            **frozen,
        })

    active_rankings.sort(key=lambda row: (-float(row.get("score") or 0.0), str(row.get("symbol") or "")))
    for index, row in enumerate(active_rankings, start=1):
        row["rank"] = index

    top_priority_symbols = [row["symbol"] for row in active_rankings if row.get("tier") == HIGH_PRIORITY]
    recommendation = "HOLD"
    if (
        top_resolved >= 5
        and top_rate is not None
        and top_rate >= 60.0
        and baseline_rate is not None
        and top_rate >= baseline_rate
        and score_outcome_leakage_count == 0
        and ready_mutation_count == 0
    ):
        recommendation = "PROVISIONAL_RANKING_CANDIDATE"

    return {
        "schema_version": SCHEMA_VERSION,
        "model": MODEL,
        "read_only": True,
        "generated_at": datetime.now(UTC).isoformat(),
        "code_source": "GIT_CHECKOUT",
        "methodology": "PRE_ENTRY_SCORE_FIRST_OUTCOME_JOIN_AFTER_FREEZE",
        "input": {
            "baseline_generation_count": len(base),
            "shadow_generation_count": len(shadow),
            "active_symbol_count": len(active_state),
        },
        "baseline_ready": {
            "generation_count": len(scored_ready),
            "resolved_count": baseline_resolved,
            "tp1_first_count": baseline_tp1,
            "stop_first_count": baseline_stop,
            "tp1_rate_pct": baseline_rate,
            "outcomes": dict(baseline_outcomes),
        },
        "tier_outcome_summary": tiers,
        "top_two_tiers": {
            "tiers": [HIGH_PRIORITY, MEDIUM_PRIORITY],
            "generation_count": len(top_two),
            "resolved_count": top_resolved,
            "tp1_first_count": top_tp1,
            "stop_first_count": top_stop,
            "tp1_rate_pct": top_rate,
            "outcomes": dict(top_outcomes),
        },
        "active_tier_counts": dict(active_tiers),
        "active_rankings": active_rankings,
        "top_priority_symbols": top_priority_symbols,
        "outcome_leakage_field_count": score_outcome_leakage_count,
        "ready_mutation_count": ready_mutation_count,
        "p1_recommendation": recommendation,
        "safety": {
            "execution_effect": "NONE",
            "canonical_ready_mutated": False,
            "risk_policy_changed": False,
            "room_policy_changed": False,
            "trigger_policy_changed": False,
            "smc_policy_changed": False,
            "chase_policy_changed": False,
            "executor_changed": False,
            "runtime_state_touched": False,
        },
    }


def print_compact(report: Mapping[str, Any]) -> None:
    base = amap(report.get("baseline_ready"))
    top = amap(report.get("top_two_tiers"))
    print(MODEL)
    print("READ_ONLY=TRUE")
    print("V4_CODE_SOURCE=GIT_CHECKOUT")
    print("METHODOLOGY=PRE_ENTRY_SCORE_FIRST_OUTCOME_JOIN_AFTER_FREEZE")
    print(f"BASELINE_READY_GENERATION_COUNT={base.get('generation_count')}")
    print(f"BASELINE_RESOLVED_COUNT={base.get('resolved_count')}")
    print(f"BASELINE_TP1_FIRST={base.get('tp1_first_count')}")
    print(f"BASELINE_STOP_FIRST={base.get('stop_first_count')}")
    print(f"BASELINE_TP1_RATE_PCT={base.get('tp1_rate_pct')}")
    print("TIER_OUTCOME_SUMMARY=" + json.dumps(amap(report.get("tier_outcome_summary")), sort_keys=True))
    print(f"TOP2_RESOLVED_COUNT={top.get('resolved_count')}")
    print(f"TOP2_TP1_FIRST={top.get('tp1_first_count')}")
    print(f"TOP2_STOP_FIRST={top.get('stop_first_count')}")
    print(f"TOP2_TP1_RATE_PCT={top.get('tp1_rate_pct')}")
    print("ACTIVE_TIER_COUNTS=" + json.dumps(amap(report.get("active_tier_counts")), sort_keys=True))
    print("TOP_PRIORITY_SYMBOLS=" + json.dumps(report.get("top_priority_symbols") or []))
    print(f"OUTCOME_LEAKAGE_FIELD_COUNT={report.get('outcome_leakage_field_count')}")
    print(f"READY_MUTATION_COUNT={report.get('ready_mutation_count')}")
    print(f"P1_RECOMMENDATION={report.get('p1_recommendation')}")
    for row in alist(report.get("active_rankings")):
        print("ACTIVE_RANK=" + json.dumps(row, sort_keys=True))
    print("PRODUCTION_GATE_CHANGE=NO")


def main() -> int:
    parser = argparse.ArgumentParser(description="SPOT V4 P1 opportunity ranking audit")
    parser.add_argument("--r5-report", type=Path, required=True)
    parser.add_argument("--v1-report", type=Path, required=True)
    parser.add_argument("--v5-report", type=Path, required=True)
    parser.add_argument("--json-out", type=Path, required=True)
    args = parser.parse_args()

    r5 = load(args.r5_report.resolve(), "V6_R5")
    v1 = load(args.v1_report.resolve(), "SPOT_V4_PERSISTENT_PROMOTION_REARM_SHADOW_V1")
    v5 = load(args.v5_report.resolve(), "SPOT_V4_PERSISTENT_LIFECYCLE_AUDIT_V5")
    report = build_report(r5, v1, v5)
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
