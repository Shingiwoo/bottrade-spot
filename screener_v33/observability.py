from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional

from tabulate import tabulate

from .config import CONFIG, VERSION


METRICS_SCHEMA_VERSION = "1.2.0"


def create_scan_metrics(
    *,
    main_selected: int,
    pump_selected: int,
    union_selected: int,
    universe: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    def lane(selected: int) -> dict[str, int]:
        return {
            "selected": int(selected),
            "attempted": 0,
            "evaluated": 0,
            "matched": 0,
            "no_lane_match": 0,
            "errors": 0,
            "sendable": 0,
            "risk": 0,
            "blocked_trade_plan": 0,
            "blocked_rr": 0,
            "ready_signal": 0,
        }

    return {
        "schema_version": METRICS_SCHEMA_VERSION,
        "screener_version": VERSION,
        "union_selected": int(union_selected),
        "union_completed": 0,
        "universe": dict(universe or {}),
        "main": lane(main_selected),
        "pump": lane(pump_selected),
    }


def record_lane_evaluation(
    metrics: dict[str, Any],
    lane_name: str,
    *,
    attempted: bool,
    evaluated: bool,
    matched: bool,
    error: Optional[str] = None,
) -> None:
    lane = metrics[lane_name]
    if attempted:
        lane["attempted"] += 1
    if evaluated:
        lane["evaluated"] += 1
    if matched:
        lane["matched"] += 1
    if evaluated and not matched:
        lane["no_lane_match"] += 1
    if error is not None:
        lane["errors"] += 1



def record_main_promotion_decision(
    metrics: dict[str, Any],
    decision: Optional[dict[str, Any]],
) -> None:
    if not decision or not decision.get("considered"):
        return
    universe = metrics.setdefault("universe", {})
    universe["main_promotion_considered"] = int(
        universe.get("main_promotion_considered", 0)
    ) + 1
    if decision.get("eligible"):
        universe["main_promoted_from_pump"] = int(
            universe.get("main_promoted_from_pump", 0)
        ) + 1
        metrics["main"]["selected"] += 1
    else:
        universe["main_promotion_rejected"] = int(
            universe.get("main_promotion_rejected", 0)
        ) + 1
        reason = str(
            decision.get("primary_rejection")
            or "PROMOTION_REJECTED_UNKNOWN"
        )
        reasons = universe.setdefault(
            "main_promotion_rejection_reasons",
            {},
        )
        reasons[reason] = int(reasons.get(reason, 0)) + 1
    universe["main_selected_total"] = int(
        metrics["main"]["selected"]
    )


def classify_main(record: dict[str, Any]) -> str:
    status = str(record.get("status", "UNKNOWN"))
    if status == "BLOCKED_TRADE_PLAN":
        return "blocked_trade_plan"
    if status == "BLOCKED_RR":
        return "blocked_rr"
    if status in {
        "READY_SIGNAL",
        "READY_CANDIDATE",
        "WAIT_TRIGGER",
        "WAIT_RETEST",
        "WATCH_SETUP",
        "PRE_PUMP_WATCH",
    }:
        return "sendable"
    return "risk"


def classify_pump(record: dict[str, Any]) -> str:
    return "sendable" if record.get("sendable", False) else "risk"


def record_final_result(
    metrics: dict[str, Any],
    lane_name: str,
    record: Optional[dict[str, Any]],
) -> None:
    if record is None:
        return
    lane = metrics[lane_name]
    category = (
        classify_main(record)
        if lane_name == "main"
        else classify_pump(record)
    )
    lane[category] += 1
    if record.get("status") == "READY_SIGNAL":
        lane["ready_signal"] += 1


def write_scan_metrics(
    output_dir: Path,
    metrics: dict[str, Any],
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / "hasil_scan_metrics_v3_3.json"
    path.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return path


def _flatten_reason(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value] if value else []
    if isinstance(value, dict):
        result: list[str] = []
        for key, item in value.items():
            if bool(item):
                result.append(str(key))
        return result
    if isinstance(value, (list, tuple, set)):
        return [str(item) for item in value if str(item)]
    return [str(value)]


def main_result_reason(record: dict[str, Any]) -> str:
    status = str(record.get("status", "UNKNOWN"))
    trade = record.get("trade_reference", {})
    rr = float(trade.get("rr", 0) or 0)

    if status == "BLOCKED_RR":
        return (
            f"RR {rr:.2f} < minimum "
            f"{float(CONFIG['RR_MIN']):.2f}"
        )

    if status == "BLOCKED_TRADE_PLAN":
        plan_blockers = _flatten_reason(
            trade.get("plan_blockers")
        )
        if plan_blockers:
            return ", ".join(plan_blockers[:4])
        return "TRADE_PLAN_BLOCKED"

    revalidation = record.get("revalidation", {})
    reason = revalidation.get("reason")
    if reason:
        return str(reason)

    reasons: list[str] = []
    for key in (
        "failed_checks",
        "risk_flags",
        "hard_blockers",
        "warning_flags",
    ):
        reasons.extend(_flatten_reason(record.get(key)))

    best_mode = str(record.get("best_mode", ""))
    lane_result = (
        record.get("lane_results", {}).get(best_mode, {})
        if best_mode else {}
    )
    for key in (
        "failed_checks",
        "risk_flags",
        "blockers",
        "reasons",
    ):
        reasons.extend(_flatten_reason(lane_result.get(key)))

    unique: list[str] = []
    for item in reasons:
        if item not in unique:
            unique.append(item)
    return ", ".join(unique[:4]) if unique else status


def print_scan_observability(metrics: dict[str, Any]) -> None:
    if not metrics:
        return
    universe = metrics.get("universe", {})
    if universe:
        print("\n" + tabulate(
            [[
                universe.get("market_total", 0),
                universe.get("market_eligible", 0),
                universe.get("main_core_volume_threshold_usdt", 0),
                universe.get("main_core_admitted", 0),
                universe.get("main_promoted_from_pump", 0),
                universe.get("main_promotion_rejected", 0),
                universe.get("main_selected_total", 0),
            ]],
            headers=[
                "Market",
                "Eligible",
                "Core Vol Threshold",
                "Core",
                "Promoted",
                "Promotion Rejected",
                "Main Total",
            ],
            tablefmt="rounded_outline",
        ))
    rows = []
    for lane_name in ("main", "pump"):
        lane = metrics[lane_name]
        rows.append([
            lane_name.upper(),
            lane["selected"],
            lane["attempted"],
            lane["evaluated"],
            lane["matched"],
            lane["no_lane_match"],
            lane["errors"],
            lane["sendable"],
            lane["risk"],
            lane["blocked_trade_plan"],
            lane["blocked_rr"],
            lane["ready_signal"],
        ])
    print("\n" + tabulate(
        rows,
        headers=[
            "Lane",
            "Selected",
            "Attempted",
            "Evaluated",
            "Matched",
            "No Match",
            "Errors",
            "Sendable",
            "Risk",
            "Blocked Plan",
            "Blocked R:R",
            "READY",
        ],
        tablefmt="rounded_outline",
    ))


def progress_lane_text(metrics: dict[str, Any]) -> str:
    main = metrics["main"]
    pump = metrics["pump"]
    return (
        "MAIN="
        f"{main['attempted']}/{main['selected']} "
        f"M={main['matched']} "
        f"N={main['no_lane_match']} "
        f"E={main['errors']} | "
        "PUMP="
        f"{pump['attempted']}/{pump['selected']} "
        f"M={pump['matched']} "
        f"N={pump['no_lane_match']} "
        f"E={pump['errors']}"
    )
