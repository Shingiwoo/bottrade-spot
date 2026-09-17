#!/usr/bin/env python3
from __future__ import annotations

"""Descriptive forward evaluator for Fair Admission Scheduler Shadow V1.

Research-only. This script joins point-in-time fair-admission shadow cycles with
point-in-time RC1 scheduler ledger cycles. It measures selection coverage and
lead-time without mutating the scheduler, strategy, READY, Telegram, paper/live
execution, or BE authority.

Outcome fields are used only after the selector decisions already exist in the
journals. They are never fed back into current/fair selection.
"""

import argparse
from bisect import bisect_left
from datetime import UTC, datetime
import json
import math
from pathlib import Path
from statistics import median
import sys
from typing import Any, Iterable, Mapping

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
from screener_v33.config import is_excluded_spot_symbol

MODEL = "SPOT_V4_FAIR_ADMISSION_ACCEPTANCE_EVALUATOR_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"
PROMOTION_ALLOWED = False
AUTOMATIC_PROMOTION = False
OUTCOME_USED_FOR_SELECTION = False
OUTCOME_USED_FOR_EVALUATION = True
THRESHOLDS = (4.0, 12.0, 20.0)
DEFAULT_PAIR_TOLERANCE_SECONDS = 180.0
DEFAULT_NOT_BEFORE = "2026-09-17T02:26:01.912299Z"
DEFAULT_FAIR_JOURNAL = Path(
    "/mnt/spot/ext/replay/spot_v4_fair_admission_scheduler_shadow_v1.jsonl"
)
DEFAULT_SCHEDULER_LEDGER = Path(
    "/home/coin_screener_v4_0_0_rc1_1/paper/scheduler_selection_v1.jsonl"
)
DEFAULT_OUTPUT = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_fair_admission_acceptance_evaluator_v1/latest.json"
)


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        stamp = value
    else:
        try:
            stamp = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
        except (TypeError, ValueError):
            return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC)


def _fnum(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _ratio(num: int, den: int) -> float | None:
    if den <= 0:
        return None
    return round(num / den, 6)


def _median(values: Iterable[float]) -> float | None:
    rows = [float(v) for v in values if math.isfinite(float(v))]
    return round(float(median(rows)), 6) if rows else None


def _minutes(start: datetime | None, end: datetime | None) -> float | None:
    if start is None or end is None:
        return None
    return (end - start).total_seconds() / 60.0


def _load_fair_cycles(
    path: Path, *, not_before: datetime | None = None
) -> list[dict[str, Any]]:
    cycles: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for raw in handle:
            try:
                row = json.loads(raw)
            except json.JSONDecodeError:
                continue
            if not isinstance(row, Mapping):
                continue
            stamp = _ts(row.get("observed_at"))
            if stamp is None:
                continue
            if not_before is not None and stamp < not_before:
                continue
            current = {
                str(item).upper()
                for item in row.get("current_selected_symbols", [])
                if str(item)
            }
            fair = {
                str(item).upper()
                for item in row.get("fair_selected_symbols", [])
                if str(item)
            }
            cycles.append(
                {
                    "observed_at": stamp,
                    "current": current,
                    "fair": fair,
                    "eligible_pool_count": int(row.get("eligible_pool_count") or 0),
                    "current_selected_count": int(row.get("current_selected_count") or len(current)),
                    "fair_selected_count": int(row.get("fair_selected_count") or len(fair)),
                    "selection_overlap_count": int(row.get("selection_overlap_count") or len(current & fair)),
                    "fairness_slots": int(row.get("fairness_slots") or 0),
                    "priority_slots": int(row.get("priority_slots") or 0),
                    "target_coverage_minutes": _fnum(row.get("target_coverage_minutes")),
                    "projected_fair_full_coverage_minutes": _fnum(
                        row.get("projected_fair_full_coverage_minutes")
                    ),
                    "market_data_requests_added": int(row.get("market_data_requests_added") or 0),
                    "ready_created": int(row.get("ready_created") or 0),
                    "paper_state_mutated": bool(row.get("paper_state_mutated", False)),
                    "strategy_change": str(row.get("strategy_change") or "NO"),
                    "live_order_change": str(row.get("live_order_change") or "NO"),
                    "production_gate_change": str(row.get("production_gate_change") or "NO"),
                }
            )
    cycles.sort(key=lambda row: row["observed_at"])
    return cycles


def _nearest_fair_index(
    stamp: datetime,
    fair_times: list[float],
    *,
    tolerance_seconds: float,
) -> int | None:
    target = stamp.timestamp()
    idx = bisect_left(fair_times, target)
    candidates = [i for i in (idx - 1, idx) if 0 <= i < len(fair_times)]
    if not candidates:
        return None
    best = min(candidates, key=lambda i: abs(fair_times[i] - target))
    return best if abs(fair_times[best] - target) <= tolerance_seconds else None


def _symbol_state() -> dict[str, Any]:
    return {
        "first_pool_at": None,
        "first_peak_pct": None,
        "final_peak_pct": None,
        "first_current_selected_at": None,
        "first_fair_selected_at": None,
        "threshold_cross_at": {str(t): None for t in THRESHOLDS},
    }


def evaluate(
    fair_cycles: list[dict[str, Any]],
    scheduler_ledger: Path,
    *,
    pair_tolerance_seconds: float = DEFAULT_PAIR_TOLERANCE_SECONDS,
    not_before: datetime | None = None,
) -> dict[str, Any]:
    if not fair_cycles:
        raise RuntimeError("FAIR_JOURNAL_EMPTY")

    fair_times = [row["observed_at"].timestamp() for row in fair_cycles]
    used_fair_indices: set[int] = set()
    symbol_states: dict[str, dict[str, Any]] = {}

    scheduler_cycle_count = 0
    paired_cycle_count = 0
    exact_policy_match_count = 0
    jaccards: list[float] = []
    pair_skews: list[float] = []
    fairness_slots: list[float] = []
    priority_slots: list[float] = []
    projected_coverage: list[float] = []
    target_coverage: list[float] = []

    current_retention_num = 0
    current_retention_den = 0
    watch2_retention_num = 0
    watch2_retention_den = 0
    same_budget_violation_count = 0
    safety_violation_count = 0
    crypto_only_excluded_symbols: set[str] = set()
    crypto_only_excluded_cycle_count = 0
    crypto_only_excluded_candidate_cycle_count = 0
    crypto_only_excluded_current_selected_cycle_count = 0
    crypto_only_excluded_fair_selected_cycle_count = 0

    paired_start: datetime | None = None
    paired_end: datetime | None = None

    with scheduler_ledger.open("r", encoding="utf-8") as handle:
        for raw in handle:
            try:
                sched = json.loads(raw)
            except json.JSONDecodeError:
                continue
            if not isinstance(sched, Mapping):
                continue
            stamp = _ts(sched.get("observed_at"))
            if stamp is None:
                continue
            if not_before is not None and stamp < not_before:
                continue
            scheduler_cycle_count += 1
            fair_idx = _nearest_fair_index(
                stamp,
                fair_times,
                tolerance_seconds=max(0.0, pair_tolerance_seconds),
            )
            if fair_idx is None or fair_idx in used_fair_indices:
                continue
            used_fair_indices.add(fair_idx)
            fair = fair_cycles[fair_idx]
            paired_cycle_count += 1
            paired_start = stamp if paired_start is None else min(paired_start, stamp)
            paired_end = stamp if paired_end is None else max(paired_end, stamp)
            pair_skews.append(abs((fair["observed_at"] - stamp).total_seconds()))

            current_set = set(fair["current"])
            fair_set = set(fair["fair"])
            candidates = {
                str(row.get("symbol") or "").upper(): row
                for row in sched.get("candidates", [])
                if isinstance(row, Mapping) and str(row.get("symbol") or "")
            }
            scheduler_selected = {
                symbol
                for symbol, row in candidates.items()
                if bool(row.get("selected", False))
            }
            excluded_candidates = {
                symbol for symbol in candidates if is_excluded_spot_symbol(symbol)
            }
            excluded_current = {
                symbol for symbol in current_set if is_excluded_spot_symbol(symbol)
            }
            excluded_fair = {
                symbol for symbol in fair_set if is_excluded_spot_symbol(symbol)
            }
            excluded_this_cycle = excluded_candidates | excluded_current | excluded_fair
            if excluded_this_cycle:
                crypto_only_excluded_cycle_count += 1
                crypto_only_excluded_symbols.update(excluded_this_cycle)
            if excluded_candidates:
                crypto_only_excluded_candidate_cycle_count += 1
            if excluded_current:
                crypto_only_excluded_current_selected_cycle_count += 1
            if excluded_fair:
                crypto_only_excluded_fair_selected_cycle_count += 1

            current_crypto = {s for s in current_set if not is_excluded_spot_symbol(s)}
            fair_crypto = {s for s in fair_set if not is_excluded_spot_symbol(s)}
            scheduler_selected_crypto = {
                s for s in scheduler_selected if not is_excluded_spot_symbol(s)
            }
            if scheduler_selected_crypto == current_crypto:
                exact_policy_match_count += 1
            union = scheduler_selected_crypto | current_crypto
            jaccards.append(
                1.0
                if not union
                else len(scheduler_selected_crypto & current_crypto) / len(union)
            )

            current_retention_num += len(current_crypto & fair_crypto)
            current_retention_den += len(current_crypto)
            watch2 = {
                symbol
                for symbol in current_crypto
                if symbol in candidates and int(candidates[symbol].get("watch_rank") or 0) == 2
            }
            watch2_retention_num += len(watch2 & fair_crypto)
            watch2_retention_den += len(watch2)

            if int(fair["current_selected_count"]) != int(fair["fair_selected_count"]):
                same_budget_violation_count += 1
            if (
                int(fair["market_data_requests_added"]) != 0
                or int(fair["ready_created"]) != 0
                or bool(fair["paper_state_mutated"])
                or str(fair["strategy_change"]).upper() != "NO"
                or str(fair["live_order_change"]).upper() != "NO"
                or str(fair["production_gate_change"]).upper() != "NO"
            ):
                safety_violation_count += 1

            fairness_slots.append(float(fair["fairness_slots"]))
            priority_slots.append(float(fair["priority_slots"]))
            if fair["projected_fair_full_coverage_minutes"] is not None:
                projected_coverage.append(float(fair["projected_fair_full_coverage_minutes"]))
            if fair["target_coverage_minutes"] is not None:
                target_coverage.append(float(fair["target_coverage_minutes"]))

            for symbol, row in candidates.items():
                if is_excluded_spot_symbol(symbol):
                    continue
                state = symbol_states.setdefault(symbol, _symbol_state())
                if state["first_pool_at"] is None:
                    state["first_pool_at"] = stamp
                peak = _fnum(row.get("peak_move_pct"))
                if peak is not None:
                    if state["first_peak_pct"] is None:
                        state["first_peak_pct"] = peak
                    state["final_peak_pct"] = (
                        peak
                        if state["final_peak_pct"] is None
                        else max(float(state["final_peak_pct"]), peak)
                    )
                    for threshold in THRESHOLDS:
                        key = str(threshold)
                        if state["threshold_cross_at"][key] is None and peak >= threshold:
                            state["threshold_cross_at"][key] = stamp
                if symbol in current_crypto and state["first_current_selected_at"] is None:
                    state["first_current_selected_at"] = fair["observed_at"]
                if symbol in fair_crypto and state["first_fair_selected_at"] is None:
                    state["first_fair_selected_at"] = fair["observed_at"]

    threshold_metrics: dict[str, Any] = {}
    for threshold in THRESHOLDS:
        key = str(threshold)
        cohort: list[dict[str, Any]] = []
        for symbol, state in symbol_states.items():
            first_peak = _fnum(state.get("first_peak_pct"))
            final_peak = _fnum(state.get("final_peak_pct"))
            cross = state.get("threshold_cross_at", {}).get(key)
            if (
                first_peak is None
                or final_peak is None
                or cross is None
                or first_peak >= threshold
                or final_peak < threshold
            ):
                continue
            current_at = state.get("first_current_selected_at")
            fair_at = state.get("first_fair_selected_at")
            current_before = bool(current_at is not None and current_at <= cross)
            fair_before = bool(fair_at is not None and fair_at <= cross)
            cohort.append(
                {
                    "symbol": symbol,
                    "cross_at": cross,
                    "current_before": current_before,
                    "fair_before": fair_before,
                    "current_lead_minutes": (
                        _minutes(current_at, cross) if current_before else None
                    ),
                    "fair_lead_minutes": _minutes(fair_at, cross) if fair_before else None,
                }
            )
        current_before_count = sum(1 for row in cohort if row["current_before"])
        fair_before_count = sum(1 for row in cohort if row["fair_before"])
        fair_rescue_count = sum(
            1 for row in cohort if row["fair_before"] and not row["current_before"]
        )
        current_only_count = sum(
            1 for row in cohort if row["current_before"] and not row["fair_before"]
        )
        both_count = sum(
            1 for row in cohort if row["current_before"] and row["fair_before"]
        )
        neither_count = sum(
            1 for row in cohort if not row["current_before"] and not row["fair_before"]
        )
        current_rate = _ratio(current_before_count, len(cohort))
        fair_rate = _ratio(fair_before_count, len(cohort))
        threshold_metrics[key] = {
            "threshold_pct": threshold,
            "observable_pre_threshold_symbol_count": len(cohort),
            "current_selected_before_threshold_count": current_before_count,
            "fair_selected_before_threshold_count": fair_before_count,
            "current_selected_before_threshold_rate": current_rate,
            "fair_selected_before_threshold_rate": fair_rate,
            "fair_minus_current_rate_pp": (
                round((fair_rate - current_rate) * 100.0, 6)
                if fair_rate is not None and current_rate is not None
                else None
            ),
            "fair_only_rescue_count": fair_rescue_count,
            "current_only_loss_count": current_only_count,
            "both_before_threshold_count": both_count,
            "neither_before_threshold_count": neither_count,
            "current_median_lead_minutes": _median(
                row["current_lead_minutes"]
                for row in cohort
                if row["current_lead_minutes"] is not None
            ),
            "fair_median_lead_minutes": _median(
                row["fair_lead_minutes"]
                for row in cohort
                if row["fair_lead_minutes"] is not None
            ),
            "fair_only_rescue_symbols": sorted(
                row["symbol"]
                for row in cohort
                if row["fair_before"] and not row["current_before"]
            )[:100],
            "current_only_loss_symbols": sorted(
                row["symbol"]
                for row in cohort
                if row["current_before"] and not row["fair_before"]
            )[:100],
        }

    projected_within_target_count = 0
    projected_comparable_count = 0
    for projected, target in zip(projected_coverage, target_coverage):
        projected_comparable_count += 1
        if projected <= target:
            projected_within_target_count += 1

    payload = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": "RESEARCH_EVALUATION_COMPLETE",
        "execution_effect": EXECUTION_EFFECT,
        "promotion_allowed": PROMOTION_ALLOWED,
        "automatic_promotion": AUTOMATIC_PROMOTION,
        "promotion_state": "HOLD_HUMAN_REVIEW",
        "outcome_used_for_selection": OUTCOME_USED_FOR_SELECTION,
        "outcome_used_for_evaluation": OUTCOME_USED_FOR_EVALUATION,
        "sample_unit": "SYMBOL_LEVEL_POINT_IN_TIME_SELECTION_NOT_INDEPENDENT_TRADES",
        "pair_tolerance_seconds": float(pair_tolerance_seconds),
        "fair_cycle_count": len(fair_cycles),
        "scheduler_cycle_count": scheduler_cycle_count,
        "paired_cycle_count": paired_cycle_count,
        "paired_start_at": paired_start.isoformat() if paired_start else None,
        "paired_end_at": paired_end.isoformat() if paired_end else None,
        "pair_rate_vs_scheduler": _ratio(paired_cycle_count, scheduler_cycle_count),
        "median_pair_skew_seconds": _median(pair_skews),
        "current_policy_exact_match_rate": _ratio(
            exact_policy_match_count, paired_cycle_count
        ),
        "current_policy_jaccard_median": _median(jaccards),
        "same_budget_violation_count": same_budget_violation_count,
        "safety_violation_count": safety_violation_count,
        "crypto_only_integrity": (
            "PASS" if not crypto_only_excluded_symbols else "FAIL"
        ),
        "crypto_only_excluded_cycle_count": crypto_only_excluded_cycle_count,
        "crypto_only_excluded_candidate_cycle_count": (
            crypto_only_excluded_candidate_cycle_count
        ),
        "crypto_only_excluded_current_selected_cycle_count": (
            crypto_only_excluded_current_selected_cycle_count
        ),
        "crypto_only_excluded_fair_selected_cycle_count": (
            crypto_only_excluded_fair_selected_cycle_count
        ),
        "crypto_only_excluded_symbol_count": len(crypto_only_excluded_symbols),
        "crypto_only_excluded_symbols": sorted(crypto_only_excluded_symbols),
        "safety_integrity": (
            "PASS"
            if (
                same_budget_violation_count == 0
                and safety_violation_count == 0
                and not crypto_only_excluded_symbols
            )
            else "FAIL"
        ),
        "selection_retention": {
            "current_selected_retained_by_fair_count": current_retention_num,
            "current_selected_opportunity_count": current_retention_den,
            "current_selected_retention_rate": _ratio(
                current_retention_num, current_retention_den
            ),
            "watch_rank2_retained_by_fair_count": watch2_retention_num,
            "watch_rank2_opportunity_count": watch2_retention_den,
            "watch_rank2_retention_rate": _ratio(
                watch2_retention_num, watch2_retention_den
            ),
        },
        "fairness_budget": {
            "median_fairness_slots": _median(fairness_slots),
            "median_priority_slots": _median(priority_slots),
            "median_projected_full_coverage_minutes": _median(projected_coverage),
            "median_target_coverage_minutes": _median(target_coverage),
            "projected_within_target_count": projected_within_target_count,
            "projected_comparable_count": projected_comparable_count,
            "projected_within_target_rate": _ratio(
                projected_within_target_count, projected_comparable_count
            ),
        },
        "mover_coverage": threshold_metrics,
        "safety": {
            "strategy_mutation": False,
            "scheduler_mutation": False,
            "ready_mutation": False,
            "telegram_mutation": False,
            "paper_execution_mutation": False,
            "live_order_mutation": False,
            "be_authority_change": False,
            "market_data_requests_added": 0,
        },
    }
    return payload


def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_text(
        json.dumps(dict(payload), ensure_ascii=False, sort_keys=True, indent=2, default=str)
        + "\n",
        encoding="utf-8",
    )
    tmp.replace(path)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Evaluate Fair Admission Scheduler Shadow V1 point-in-time evidence"
    )
    parser.add_argument("--fair-journal", type=Path, default=DEFAULT_FAIR_JOURNAL)
    parser.add_argument("--scheduler-ledger", type=Path, default=DEFAULT_SCHEDULER_LEDGER)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--pair-tolerance-seconds",
        type=float,
        default=DEFAULT_PAIR_TOLERANCE_SECONDS,
    )
    parser.add_argument("--not-before", default=DEFAULT_NOT_BEFORE)
    parser.add_argument("--no-write", action="store_true")
    args = parser.parse_args()

    if not args.fair_journal.is_file():
        raise RuntimeError(f"FAIR_JOURNAL_NOT_FOUND:{args.fair_journal}")
    if not args.scheduler_ledger.is_file():
        raise RuntimeError(f"SCHEDULER_LEDGER_NOT_FOUND:{args.scheduler_ledger}")

    not_before = _ts(args.not_before)
    if not_before is None:
        raise RuntimeError(f"INVALID_NOT_BEFORE:{args.not_before}")
    fair_cycles = _load_fair_cycles(args.fair_journal, not_before=not_before)
    report = evaluate(
        fair_cycles,
        args.scheduler_ledger,
        pair_tolerance_seconds=max(0.0, args.pair_tolerance_seconds),
        not_before=not_before,
    )
    report["cohort_not_before"] = not_before.isoformat()
    report["fair_journal"] = str(args.fair_journal)
    report["scheduler_ledger"] = str(args.scheduler_ledger)
    report["observed_at"] = datetime.now(UTC).isoformat()

    if not args.no_write:
        _atomic_json(args.output, report)

    print(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
