#!/usr/bin/env python3
from __future__ import annotations

"""P1 V3 evaluation-only audit for ranking discrimination.

This audit freezes the existing P1 V2 scorer.  It does not change weights,
thresholds or tier cutoffs.  Canonical TP1/STOP outcomes are joined only after
all scores are computed, then used to measure whether score ordering separates
TP1_FIRST from STOP_FIRST better than the unranked baseline.
"""

import argparse
from collections import Counter
from datetime import UTC, datetime
import importlib.util
import json
from pathlib import Path
import statistics
import sys
from typing import Any, Mapping

GIT_ROOT = Path(__file__).resolve().parents[1]
if str(GIT_ROOT) in sys.path:
    sys.path.remove(str(GIT_ROOT))
sys.path.insert(0, str(GIT_ROOT))

from screener_v33.spot_v4.ranking_v2 import as_dict, evaluate_opportunity  # noqa: E402

MODEL = "SPOT_V4_OPPORTUNITY_RANKING_DISCRIMINATION_P1_V3"
SCHEMA_VERSION = "1.0.0"
TOP_K_VALUES = (3, 5, 8, 10, 12, 15)


def _load_v1_module():
    path = Path(__file__).resolve().parent / "spot_v4_opportunity_ranking_audit_p1.py"
    spec = importlib.util.spec_from_file_location("spot_v4_p1_v1_audit_dep_v3", path)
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


def pairwise_discrimination(rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    wins = [float(row.get("score") or 0.0) for row in rows if str(row.get("canonical_outcome") or "").upper() == "TP1_FIRST"]
    losses = [float(row.get("score") or 0.0) for row in rows if str(row.get("canonical_outcome") or "").upper() == "STOP_FIRST"]
    better = ties = worse = 0
    for win in wins:
        for loss in losses:
            if win > loss:
                better += 1
            elif win == loss:
                ties += 1
            else:
                worse += 1
    pairs = better + ties + worse
    auc_like = (better + 0.5 * ties) / pairs if pairs else None
    return {
        "tp1_count": len(wins),
        "stop_count": len(losses),
        "pair_count": pairs,
        "tp1_score_gt_stop_pairs": better,
        "score_tie_pairs": ties,
        "tp1_score_lt_stop_pairs": worse,
        "auc_like": round(auc_like, 6) if auc_like is not None else None,
        "median_tp1_score": round(statistics.median(wins), 6) if wins else None,
        "median_stop_score": round(statistics.median(losses), 6) if losses else None,
    }


def top_k_curve(rows: list[Mapping[str, Any]], ks: tuple[int, ...] = TOP_K_VALUES) -> dict[str, Any]:
    ordered = sorted(
        [dict(row) for row in rows],
        key=lambda row: (-float(row.get("score") or 0.0), str(row.get("symbol") or ""), int(row.get("generation_number") or 0)),
    )
    result: dict[str, Any] = {}
    for requested in ks:
        k = min(max(1, int(requested)), len(ordered)) if ordered else 0
        if k == 0:
            continue
        sample = ordered[:k]
        outcomes = Counter(str(row.get("canonical_outcome") or "NO_REPLAY").upper() for row in sample)
        tp1 = outcomes.get("TP1_FIRST", 0)
        stop = outcomes.get("STOP_FIRST", 0)
        resolved = tp1 + stop
        result[str(requested)] = {
            "actual_k": k,
            "resolved_count": resolved,
            "tp1_first_count": tp1,
            "stop_first_count": stop,
            "tp1_rate_pct": round(tp1 / resolved * 100.0, 3) if resolved else None,
            "min_score": round(min(float(row.get("score") or 0.0) for row in sample), 6),
            "symbols": [str(row.get("symbol") or "") for row in sample],
        }
    return result


def build_report(r5: Mapping[str, Any]) -> dict[str, Any]:
    base, base_meta = v1audit.index_generations(r5)
    scored: list[dict[str, Any]] = []
    leakage = 0
    ready_mutation = 0
    outcomes: Counter[str] = Counter()

    # Score first from pre-entry data only.
    frozen_rows: list[tuple[str, int, Mapping[str, Any], dict[str, Any]]] = []
    for (symbol, number), raw in sorted(base.items()):
        if not v1audit.baseline_ready(raw):
            continue
        row = v1audit.enrich_pre_entry(raw, base_meta.get(symbol, {}))
        row["canonical_ready"] = True
        row["status"] = "READY_SIGNAL"
        rank = evaluate_opportunity(row, lifecycle_state="CANONICAL_READY")
        frozen = as_dict(rank, source_row=row)
        leakage += len(frozen.get("outcome_fields_used") or [])
        ready_mutation += int(bool(frozen.get("ready_created")))
        frozen_rows.append((symbol, number, raw, frozen))

    # Outcomes are joined only after every score has been frozen.
    for symbol, number, raw, frozen in frozen_rows:
        canonical = v1audit.outcome(raw)
        outcomes[canonical] += 1
        scored.append({
            "symbol": symbol,
            "generation_number": number,
            **frozen,
            "canonical_outcome": canonical,
        })

    scored.sort(key=lambda row: (-float(row.get("score") or 0.0), str(row.get("symbol") or ""), int(row.get("generation_number") or 0)))
    for idx, row in enumerate(scored, start=1):
        row["rank"] = idx

    tp1 = outcomes.get("TP1_FIRST", 0)
    stop = outcomes.get("STOP_FIRST", 0)
    resolved = tp1 + stop
    baseline_rate = round(tp1 / resolved * 100.0, 3) if resolved else None
    discrimination = pairwise_discrimination(scored)
    curve = top_k_curve(scored)

    # This is diagnostic only. It is intentionally not a production gate and
    # never changes the scorer from this same cohort.
    auc_like = discrimination.get("auc_like")
    median_tp1 = discrimination.get("median_tp1_score")
    median_stop = discrimination.get("median_stop_score")
    ordering_signal = bool(
        auc_like is not None
        and float(auc_like) > 0.5
        and median_tp1 is not None
        and median_stop is not None
        and float(median_tp1) > float(median_stop)
    )

    return {
        "schema_version": SCHEMA_VERSION,
        "model": MODEL,
        "read_only": True,
        "generated_at": datetime.now(UTC).isoformat(),
        "code_source": "GIT_CHECKOUT",
        "methodology": "P1_V2_SCORER_FROZEN_OUTCOME_JOIN_AFTER_SCORE_TOPK_AND_PAIRWISE_ONLY",
        "baseline": {
            "ready_generation_count": len(scored),
            "resolved_count": resolved,
            "tp1_first_count": tp1,
            "stop_first_count": stop,
            "tp1_rate_pct": baseline_rate,
        },
        "pairwise_discrimination": discrimination,
        "top_k_curve": curve,
        "scored_ready": scored,
        "outcome_leakage_field_count": leakage,
        "ready_mutation_count": ready_mutation,
        "ordering_signal_present": ordering_signal,
        "p1_v3_recommendation": "FORWARD_SHADOW_ORDERING_ONLY" if ordering_signal else "HOLD_ORDERING_NOT_PROVEN",
        "small_sample_warning": len(scored) < 30,
        "safety": {
            "execution_effect": "NONE",
            "ranking_weights_changed": False,
            "tier_thresholds_changed": False,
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
    base = amap(report.get("baseline"))
    disc = amap(report.get("pairwise_discrimination"))
    print(MODEL)
    print("READ_ONLY=TRUE")
    print("V4_CODE_SOURCE=GIT_CHECKOUT")
    print("METHODOLOGY=P1_V2_SCORER_FROZEN_OUTCOME_JOIN_AFTER_SCORE_TOPK_AND_PAIRWISE_ONLY")
    print(f"BASELINE_READY_GENERATION_COUNT={base.get('ready_generation_count')}")
    print(f"BASELINE_TP1_RATE_PCT={base.get('tp1_rate_pct')}")
    print(f"AUC_LIKE={disc.get('auc_like')}")
    print(f"MEDIAN_TP1_SCORE={disc.get('median_tp1_score')}")
    print(f"MEDIAN_STOP_SCORE={disc.get('median_stop_score')}")
    print("PAIRWISE_DISCRIMINATION=" + json.dumps(disc, sort_keys=True))
    print("TOP_K_CURVE=" + json.dumps(amap(report.get("top_k_curve")), sort_keys=True))
    print(f"OUTCOME_LEAKAGE_FIELD_COUNT={report.get('outcome_leakage_field_count')}")
    print(f"READY_MUTATION_COUNT={report.get('ready_mutation_count')}")
    print(f"ORDERING_SIGNAL_PRESENT={str(bool(report.get('ordering_signal_present'))).upper()}")
    print(f"P1_V3_RECOMMENDATION={report.get('p1_v3_recommendation')}")
    print(f"SMALL_SAMPLE_WARNING={str(bool(report.get('small_sample_warning'))).upper()}")
    for row in alist(report.get("scored_ready")):
        print("READY_RANK=" + json.dumps(row, sort_keys=True))
    print("PRODUCTION_GATE_CHANGE=NO")


def main() -> int:
    parser = argparse.ArgumentParser(description="SPOT V4 P1 V3 ranking discrimination audit")
    parser.add_argument("--r5-report", type=Path, required=True)
    parser.add_argument("--json-out", type=Path, required=True)
    args = parser.parse_args()

    r5 = load(args.r5_report.resolve(), "V6_R5")
    report = build_report(r5)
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
