#!/usr/bin/env python3
from __future__ import annotations

"""Global BS signal inventory + full-plan integrity audit V1.

Research-only audit spanning distinct ownership namespaces:

1. CANONICAL_MSP_SIGNAL
   - immutable Spot paper signal ledger (CONTINUATION_V4 / MACRO_SCALP_V1)

2. STRATEGY_MATRIX_CELL
   - aggregate 14-cell research evidence from Strategy Matrix Shadow V1

3. STRATEGY_MATRIX_P3P4_ROUTE
   - causal owner routes and their planner artifacts when available

4. STRATEGY_MATRIX_FINAL_CONTRACT
   - Final Signal Contract V2 PAPER READY contracts

Namespaces are deliberately separate. The same detection may appear in
multiple downstream layers and must not be counted as multiple independent
opportunities.

No outcome field is used to select, promote, or reject a strategy/profile.
Historical state/highest_tp_hit are summarized only as ledger status metadata.
"""

import argparse
from collections import Counter, defaultdict
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
from typing import Any, Iterable, Mapping

MODEL = "SPOT_V4_GLOBAL_SIGNAL_INVENTORY_FULL_PLAN_AUDIT_V1"
SCHEMA_VERSION = "1.0.0"

TP1_MIN_DISTANCE_PCT = 4.0
MIN_RR = 2.0

SAFETY = {
    "authority": "RESEARCH_ONLY",
    "execution_effect": "NONE",
    "production_mutation": False,
    "strategy_mutation": False,
    "ready_mutation": False,
    "telegram_mutation": False,
    "paper_execution_mutation": False,
    "live_order_change": False,
    "be_authority_change": False,
    "selection_uses_outcome": False,
    "runtime_mutation": False,
}


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, Mapping):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return dict(value)


def fnum(value: Any) -> float | None:
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out


def canonical_sha(value: Any) -> str:
    raw = json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def file_sha(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def target_prices(raw: Any) -> list[float]:
    result: list[float] = []
    for item in raw or []:
        price = fnum(item.get("price")) if isinstance(item, Mapping) else fnum(item)
        if price is not None:
            result.append(price)
    return result


def plan_geometry(
    *,
    entry: Any,
    stop: Any,
    targets: Any,
    target_count_declared: Any = None,
) -> dict[str, Any]:
    e = fnum(entry)
    s = fnum(stop)
    prices = target_prices(targets)
    core_errors: list[str] = []
    contract_errors: list[str] = []

    if e is None or e <= 0:
        core_errors.append("ENTRY_INVALID")
    if s is None or s <= 0:
        core_errors.append("STOP_INVALID")
    if not prices:
        core_errors.append("TARGETS_MISSING")

    if target_count_declared not in (None, ""):
        declared = None
        try:
            declared = int(target_count_declared)
        except (TypeError, ValueError):
            core_errors.append("TARGET_COUNT_INVALID")
        if declared is not None and declared != len(prices):
            core_errors.append("TARGET_COUNT_MISMATCH")

    if len(prices) > 1 and any(
        prices[index + 1] <= prices[index] for index in range(len(prices) - 1)
    ):
        core_errors.append("TARGET_LADDER_NON_INCREASING")

    risk_pct: float | None = None
    if e is not None and e > 0 and s is not None and s > 0:
        if s >= e:
            core_errors.append("STOP_NOT_BELOW_ENTRY")
        else:
            risk_pct = (e - s) / e * 100.0

    tp1 = prices[0] if prices else None
    tp1_distance_pct: float | None = None
    required_tp1_pct: float | None = None
    if e is not None and e > 0 and tp1 is not None:
        tp1_distance_pct = (tp1 / e - 1.0) * 100.0
        if tp1 <= e:
            core_errors.append("TP1_NOT_ABOVE_ENTRY")
        required_tp1_pct = max(
            TP1_MIN_DISTANCE_PCT,
            MIN_RR * risk_pct if risk_pct is not None and risk_pct > 0 else 0.0,
        )
        if tp1_distance_pct + 1e-9 < required_tp1_pct:
            contract_errors.append("TP1_BELOW_CURRENT_RESEARCH_CONTRACT")

    core_errors = sorted(set(core_errors))
    contract_errors = sorted(set(contract_errors))
    return {
        "entry": e,
        "stop": s,
        "target_count": len(prices),
        "tp1": tp1,
        "risk_pct_computed": round(risk_pct, 6) if risk_pct is not None else None,
        "tp1_distance_pct": (
            round(tp1_distance_pct, 6) if tp1_distance_pct is not None else None
        ),
        "required_tp1_distance_pct": (
            round(required_tp1_pct, 6) if required_tp1_pct is not None else None
        ),
        "core_geometry_pass": not core_errors,
        "current_research_target_contract_pass": not contract_errors,
        "full_plan_integrity_pass": not core_errors and not contract_errors,
        "core_errors": core_errors,
        "contract_errors": contract_errors,
    }


def count_map(counter: Counter[Any]) -> dict[str, int]:
    return {str(k): int(v) for k, v in sorted(counter.items(), key=lambda x: str(x[0]))}


def add_example(
    examples: dict[str, list[dict[str, Any]]],
    reason: str,
    row: Mapping[str, Any],
    *,
    limit: int = 8,
) -> None:
    bucket = examples.setdefault(reason, [])
    if len(bucket) < limit:
        bucket.append(dict(row))


def audit_msp(signal_dir: Path) -> dict[str, Any]:
    total = 0
    strategies: Counter[str] = Counter()
    versions: Counter[str] = Counter()
    pairs: Counter[str] = Counter()
    lanes: Counter[str] = Counter()
    states: Counter[str] = Counter()
    dates: list[str] = []
    core_pass = 0
    target_pass = 0
    full_pass = 0
    error_counts: Counter[str] = Counter()
    by_strategy: dict[str, Counter[str]] = defaultdict(Counter)
    by_pair: dict[str, Counter[str]] = defaultdict(Counter)
    examples: dict[str, list[dict[str, Any]]] = {}

    for path in sorted(signal_dir.glob("*.json")):
        try:
            signal = load_json(path)
        except Exception:
            error_counts["JSON_READ_FAIL"] += 1
            continue

        total += 1
        strategy = str(signal.get("strategy_id") or "MISSING")
        version = str(signal.get("strategy_version") or "MISSING")
        pair = f"{strategy}@{version}"
        lane = str(signal.get("lane") or "MISSING")
        state = str(signal.get("state") or "MISSING")
        strategies[strategy] += 1
        versions[version] += 1
        pairs[pair] += 1
        lanes[lane] += 1
        states[state] += 1
        if signal.get("decision_at"):
            dates.append(str(signal["decision_at"]))

        entry_source = (
            "fill_price"
            if fnum(signal.get("fill_price")) is not None
            and fnum(signal.get("fill_price")) > 0
            else "entry_reference"
        )
        entry = (
            signal.get("fill_price")
            if entry_source == "fill_price"
            else signal.get("entry_reference")
        )
        geom = plan_geometry(
            entry=entry,
            stop=signal.get("invalid_below"),
            targets=signal.get("targets"),
            target_count_declared=signal.get("target_count"),
        )

        if geom["core_geometry_pass"]:
            core_pass += 1
            by_strategy[strategy]["core_geometry_pass"] += 1
            by_pair[pair]["core_geometry_pass"] += 1
        else:
            by_strategy[strategy]["core_geometry_fail"] += 1
            by_pair[pair]["core_geometry_fail"] += 1

        if geom["current_research_target_contract_pass"]:
            target_pass += 1
            by_strategy[strategy]["target_contract_pass"] += 1
            by_pair[pair]["target_contract_pass"] += 1
        else:
            by_strategy[strategy]["target_contract_fail"] += 1
            by_pair[pair]["target_contract_fail"] += 1

        if geom["full_plan_integrity_pass"]:
            full_pass += 1
            by_strategy[strategy]["full_plan_pass"] += 1
            by_pair[pair]["full_plan_pass"] += 1
        else:
            by_strategy[strategy]["full_plan_fail"] += 1
            by_pair[pair]["full_plan_fail"] += 1

        for reason in geom["core_errors"] + geom["contract_errors"]:
            error_counts[reason] += 1
            by_strategy[strategy][reason] += 1
            by_pair[pair][reason] += 1
            add_example(
                examples,
                reason,
                {
                    "signal_id": signal.get("signal_id"),
                    "symbol": signal.get("symbol"),
                    "strategy_id": strategy,
                    "strategy_version": version,
                    "lane": lane,
                    "decision_at": signal.get("decision_at"),
                    "entry_source": entry_source,
                    "entry": geom["entry"],
                    "stop": geom["stop"],
                    "risk_pct_computed": geom["risk_pct_computed"],
                    "tp1": geom["tp1"],
                    "tp1_distance_pct": geom["tp1_distance_pct"],
                    "required_tp1_distance_pct": geom[
                        "required_tp1_distance_pct"
                    ],
                },
            )

    def detail(source: dict[str, Counter[str]]) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for key, values in sorted(source.items()):
            row = dict(values)
            denominator = strategies.get(key, 0) if source is by_strategy else pairs.get(key, 0)
            row["total"] = int(denominator)
            row["full_plan_pass_rate"] = (
                round(row.get("full_plan_pass", 0) / denominator, 6)
                if denominator
                else None
            )
            out[key] = row
        return out

    return {
        "namespace": "CANONICAL_MSP_SIGNAL",
        "source_path": str(signal_dir),
        "total_signal_files": total,
        "strategy_counts": count_map(strategies),
        "strategy_version_counts": count_map(versions),
        "strategy_version_pair_counts": count_map(pairs),
        "lane_counts": count_map(lanes),
        "state_counts_descriptive_only": count_map(states),
        "decision_at_min": min(dates) if dates else None,
        "decision_at_max": max(dates) if dates else None,
        "core_geometry_pass_count": core_pass,
        "core_geometry_fail_count": total - core_pass,
        "target_contract_pass_count": target_pass,
        "target_contract_fail_count": total - target_pass,
        "full_plan_integrity_pass_count": full_pass,
        "full_plan_integrity_fail_count": total - full_pass,
        "full_plan_integrity_pass_rate": (
            round(full_pass / total, 6) if total else None
        ),
        "error_counts": count_map(error_counts),
        "by_strategy": detail(by_strategy),
        "by_strategy_version": detail(by_pair),
        "examples": examples,
        "outcome_used_for_selection": False,
    }


def audit_matrix_summary(
    summary: Mapping[str, Any],
    registry: Mapping[str, Any],
) -> dict[str, Any]:
    cells = summary.get("cells") if isinstance(summary.get("cells"), Mapping) else {}
    reg = registry.get("registry") if isinstance(registry.get("registry"), Mapping) else {}
    rows: dict[str, Any] = {}
    for cell in sorted(set(cells) | set(reg)):
        raw = cells.get(cell) if isinstance(cells.get(cell), Mapping) else {}
        hit_rates = raw.get("hit_rates") if isinstance(raw.get("hit_rates"), Mapping) else {}
        plus4 = hit_rates.get("plus_4") if isinstance(hit_rates.get("plus_4"), Mapping) else {}
        rows[cell] = {
            "cell": cell,
            "lane": cell.split("_", 1)[0] if "_" in cell else None,
            "strategy_family": cell.split("_", 1)[1] if "_" in cell else cell,
            "matrix_status": raw.get("status"),
            "promotion_registry_status": reg.get(cell),
            "qualified_count": int(raw.get("qualified") or 0),
            "terminal_count": (
                int(raw.get("terminal")) if raw.get("terminal") is not None else None
            ),
            "plus4_hit_count_descriptive_only": (
                int(plus4.get("hit")) if plus4.get("hit") is not None else None
            ),
            "plus4_n_descriptive_only": (
                int(plus4.get("n")) if plus4.get("n") is not None else None
            ),
            "plus4_pct_descriptive_only": fnum(plus4.get("pct")),
            "median_mfe_pct_descriptive_only": fnum(raw.get("median_mfe_pct")),
            "median_mae_pct_descriptive_only": fnum(raw.get("median_mae_pct")),
            "missing_evidence": list(raw.get("missing_evidence") or []),
            "full_plan_row_level_evidence": False,
            "evidence_role": "AGGREGATE_MOVEMENT_EVIDENCE_ONLY",
        }

    source_counts = (
        dict(summary.get("source_counts"))
        if isinstance(summary.get("source_counts"), Mapping)
        else {}
    )
    buy_all = (
        dict(summary.get("buy_all_control"))
        if isinstance(summary.get("buy_all_control"), Mapping)
        else {}
    )
    return {
        "namespace": "STRATEGY_MATRIX_CELL",
        "model": summary.get("model"),
        "schema_version": summary.get("schema_version"),
        "observed_at": summary.get("observed_at"),
        "source_counts": source_counts,
        "buy_all_control_descriptive_only": buy_all,
        "cell_count": len(rows),
        "cells": rows,
        "selection_uses_outcome": bool(summary.get("selection_uses_outcome")),
        "outcome_feedback_contract": summary.get("outcome_selection_feedback"),
    }


def audit_p3p4(p3p4: Mapping[str, Any]) -> dict[str, Any]:
    routes = p3p4.get("routes") if isinstance(p3p4.get("routes"), list) else []
    state_counts: Counter[str] = Counter()
    cell_counts: Counter[str] = Counter()
    cell_state: dict[str, Counter[str]] = defaultdict(Counter)
    planner_counts: Counter[str] = Counter()
    plan_errors: Counter[str] = Counter()
    cell_plan: dict[str, Counter[str]] = defaultdict(Counter)
    examples: dict[str, list[dict[str, Any]]] = {}
    reviewable = 0
    reviewable_with_plan = 0
    reviewable_full_pass = 0

    for route in routes:
        if not isinstance(route, Mapping):
            continue
        cell = str(route.get("primary_cell") or "MISSING")
        state = str(route.get("state") or "MISSING")
        cell_counts[cell] += 1
        state_counts[state] += 1
        cell_state[cell][state] += 1

        is_reviewable = bool(route.get("p4_reviewable")) or state == "P4_SHADOW_INTAKE_REVIEWABLE"
        if is_reviewable:
            reviewable += 1

        raw_path = str(route.get("planner_path") or "")
        planner_path = Path(raw_path) if raw_path else None
        if planner_path is None or not planner_path.is_file():
            planner_counts["NO_FULL_PLAN_EVIDENCE_YET"] += 1
            cell_plan[cell]["NO_FULL_PLAN_EVIDENCE_YET"] += 1
            if is_reviewable:
                planner_counts["REVIEWABLE_PLANNER_FILE_MISSING"] += 1
                cell_plan[cell]["REVIEWABLE_PLANNER_FILE_MISSING"] += 1
                add_example(
                    examples,
                    "REVIEWABLE_PLANNER_FILE_MISSING",
                    {
                        "detection_id": route.get("detection_id"),
                        "signal_id": route.get("signal_id"),
                        "symbol": route.get("symbol"),
                        "cell": cell,
                        "planner_path": raw_path or None,
                    },
                )
            continue

        planner_counts["PLANNER_FILE_AVAILABLE"] += 1
        cell_plan[cell]["PLANNER_FILE_AVAILABLE"] += 1
        if is_reviewable:
            reviewable_with_plan += 1

        try:
            planner = load_json(planner_path)
        except Exception:
            planner_counts["PLANNER_READ_FAIL"] += 1
            cell_plan[cell]["PLANNER_READ_FAIL"] += 1
            continue

        route_plan_sha = (
            str((route.get("planner") or {}).get("plan_sha256") or "")
            if isinstance(route.get("planner"), Mapping)
            else ""
        )
        file_plan_sha = str(planner.get("plan_sha256") or "")
        if route_plan_sha and route_plan_sha != file_plan_sha:
            plan_errors["PLAN_SHA_IDENTITY_MISMATCH"] += 1
            cell_plan[cell]["PLAN_SHA_IDENTITY_MISMATCH"] += 1

        entry = (
            planner.get("fill_price")
            if planner.get("fill_price") is not None
            else planner.get("entry_reference_price")
        )
        geom = plan_geometry(
            entry=entry,
            stop=planner.get("invalidation_price"),
            targets=planner.get("targets"),
        )
        if geom["full_plan_integrity_pass"]:
            planner_counts["FULL_PLAN_PASS"] += 1
            cell_plan[cell]["FULL_PLAN_PASS"] += 1
            if is_reviewable:
                reviewable_full_pass += 1
        else:
            planner_counts["FULL_PLAN_FAIL"] += 1
            cell_plan[cell]["FULL_PLAN_FAIL"] += 1

        for reason in geom["core_errors"] + geom["contract_errors"]:
            plan_errors[reason] += 1
            cell_plan[cell][reason] += 1
            add_example(
                examples,
                reason,
                {
                    "detection_id": route.get("detection_id"),
                    "signal_id": route.get("signal_id"),
                    "symbol": route.get("symbol"),
                    "cell": cell,
                    "state": state,
                    "planner_path": raw_path,
                    "entry": geom["entry"],
                    "stop": geom["stop"],
                    "risk_pct_computed": geom["risk_pct_computed"],
                    "tp1": geom["tp1"],
                    "tp1_distance_pct": geom["tp1_distance_pct"],
                    "required_tp1_distance_pct": geom[
                        "required_tp1_distance_pct"
                    ],
                },
            )

    return {
        "namespace": "STRATEGY_MATRIX_P3P4_ROUTE",
        "model": p3p4.get("model"),
        "schema_version": p3p4.get("schema_version"),
        "observed_at": p3p4.get("observed_at"),
        "route_count": len(routes),
        "primary_cell_counts": count_map(cell_counts),
        "route_state_counts": count_map(state_counts),
        "cell_state_counts": {
            cell: count_map(values) for cell, values in sorted(cell_state.items())
        },
        "planner_evidence_counts": count_map(planner_counts),
        "plan_error_counts": count_map(plan_errors),
        "cell_plan_counts": {
            cell: count_map(values) for cell, values in sorted(cell_plan.items())
        },
        "p4_reviewable_count": reviewable,
        "p4_reviewable_with_planner_count": reviewable_with_plan,
        "p4_reviewable_full_plan_pass_count": reviewable_full_pass,
        "examples": examples,
        "selection_uses_outcome": bool(p3p4.get("selection_uses_outcome")),
    }


def audit_final_contract(fsc: Mapping[str, Any]) -> dict[str, Any]:
    signals = fsc.get("signals") if isinstance(fsc.get("signals"), list) else []
    cell_counts: Counter[str] = Counter()
    pass_count = 0
    error_counts: Counter[str] = Counter()
    rows: list[dict[str, Any]] = []

    for signal in signals:
        if not isinstance(signal, Mapping):
            continue
        strategy = signal.get("strategy") if isinstance(signal.get("strategy"), Mapping) else {}
        identity = signal.get("identity") if isinstance(signal.get("identity"), Mapping) else {}
        entry_plan = signal.get("entry_plan") if isinstance(signal.get("entry_plan"), Mapping) else {}
        invalidation = signal.get("invalidation") if isinstance(signal.get("invalidation"), Mapping) else {}
        cell = str(strategy.get("cell") or "MISSING")
        cell_counts[cell] += 1
        geom = plan_geometry(
            entry=entry_plan.get("entry_price"),
            stop=invalidation.get("price"),
            targets=signal.get("targets"),
        )
        if geom["full_plan_integrity_pass"]:
            pass_count += 1
        for reason in geom["core_errors"] + geom["contract_errors"]:
            error_counts[reason] += 1
        rows.append(
            {
                "contract_id": signal.get("contract_id"),
                "detection_id": identity.get("detection_id"),
                "signal_id": identity.get("signal_id"),
                "symbol": identity.get("symbol"),
                "cell": cell,
                "lane": strategy.get("lane"),
                "strategy_family": strategy.get("family"),
                "canonical_status": signal.get("canonical_status"),
                "entry_type": entry_plan.get("entry_type"),
                "entry": geom["entry"],
                "stop": geom["stop"],
                "risk_pct_computed": geom["risk_pct_computed"],
                "tp1": geom["tp1"],
                "tp1_distance_pct": geom["tp1_distance_pct"],
                "required_tp1_distance_pct": geom["required_tp1_distance_pct"],
                "target_count": geom["target_count"],
                "full_plan_integrity_pass": geom["full_plan_integrity_pass"],
                "errors": geom["core_errors"] + geom["contract_errors"],
            }
        )

    return {
        "namespace": "STRATEGY_MATRIX_FINAL_CONTRACT",
        "model": fsc.get("model"),
        "schema_version": fsc.get("schema_version"),
        "observed_at": fsc.get("observed_at"),
        "status": fsc.get("status"),
        "canonical_ready_paper_count": len(signals),
        "cell_counts": count_map(cell_counts),
        "full_plan_integrity_pass_count": pass_count,
        "full_plan_integrity_fail_count": len(signals) - pass_count,
        "error_counts": count_map(error_counts),
        "signals": rows,
        "selection_uses_outcome": bool(fsc.get("selection_uses_outcome")),
    }


def build(
    *,
    signal_dir: Path,
    matrix_summary_path: Path,
    arbitrator_path: Path,
    p3p4_path: Path,
    final_contract_path: Path,
    observed_at: str | None = None,
) -> dict[str, Any]:
    matrix_summary = load_json(matrix_summary_path)
    arbitrator = load_json(arbitrator_path)
    p3p4 = load_json(p3p4_path)
    final_contract = load_json(final_contract_path)

    msp = audit_msp(signal_dir)
    matrix = audit_matrix_summary(matrix_summary, arbitrator)
    p34 = audit_p3p4(p3p4)
    fsc = audit_final_contract(final_contract)

    cell_inventory: dict[str, Any] = {}
    for cell, base in matrix["cells"].items():
        cell_inventory[cell] = {
            **base,
            "p3p4_route_count": int(p34["primary_cell_counts"].get(cell, 0)),
            "p3p4_reviewable_count": int(
                p34["cell_state_counts"].get(cell, {}).get(
                    "P4_SHADOW_INTAKE_REVIEWABLE", 0
                )
            ),
            "p3p4_full_plan_pass_count": int(
                p34["cell_plan_counts"].get(cell, {}).get("FULL_PLAN_PASS", 0)
            ),
            "final_contract_count": int(fsc["cell_counts"].get(cell, 0)),
        }

    payload: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "observed_at": observed_at or datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "contract": {
            "target_formula": "TP1_DISTANCE >= max(4%, 2 * structural_risk_pct)",
            "target_anchor": "ACTUAL_PLAN_ENTRY",
            "spot_side": "LONG",
            "namespace_dedup_rule": "DO_NOT_SUM_CROSS_LAYER_COUNTS_AS_INDEPENDENT_OPPORTUNITIES",
        },
        "sources": {
            "canonical_msp_signal_dir": str(signal_dir),
            "matrix_summary": {
                "path": str(matrix_summary_path),
                "sha256": file_sha(matrix_summary_path),
            },
            "arbitrator": {
                "path": str(arbitrator_path),
                "sha256": file_sha(arbitrator_path),
            },
            "p3p4": {"path": str(p3p4_path), "sha256": file_sha(p3p4_path)},
            "final_contract": {
                "path": str(final_contract_path),
                "sha256": file_sha(final_contract_path),
            },
        },
        "canonical_msp": msp,
        "strategy_matrix": matrix,
        "strategy_matrix_p3p4": p34,
        "strategy_matrix_final_contract": fsc,
        "global_cell_inventory": cell_inventory,
        "research_eligibility": {
            "canonical_msp_full_plan_pass_count": msp[
                "full_plan_integrity_pass_count"
            ],
            "canonical_msp_plan_defect_count": msp[
                "full_plan_integrity_fail_count"
            ],
            "strategy_matrix_cell_count": matrix["cell_count"],
            "strategy_matrix_p3p4_reviewable_count": p34["p4_reviewable_count"],
            "strategy_matrix_p3p4_reviewable_full_plan_pass_count": p34[
                "p4_reviewable_full_plan_pass_count"
            ],
            "strategy_matrix_final_contract_full_plan_pass_count": fsc[
                "full_plan_integrity_pass_count"
            ],
            "positive_control_policy": (
                "ONLY_FULL_PLAN_INTEGRITY_PASS_ROWS_MAY_SERVE_AS_FULL_PLAN_POSITIVE_CONTROLS"
            ),
            "defect_pool_policy": (
                "PLAN_INTEGRITY_FAILURES_REMAIN_FAILURE_DECOMPOSITION_INPUT; "
                "THEY_ARE_NOT_AUTOMATIC_STRATEGY_BLOCKERS"
            ),
            "matrix_aggregate_policy": (
                "CELL_HIT_RATES_ARE_MOVEMENT_EVIDENCE_ONLY_NOT_TRADING_WIN_RATE"
            ),
        },
        **SAFETY,
    }
    payload["snapshot_sha256"] = canonical_sha(
        {k: v for k, v in payload.items() if k != "snapshot_sha256"}
    )
    return payload


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--signal-dir", type=Path, required=True)
    ap.add_argument("--matrix-summary", type=Path, required=True)
    ap.add_argument("--arbitrator", type=Path, required=True)
    ap.add_argument("--p3p4", type=Path, required=True)
    ap.add_argument("--final-contract", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--observed-at", default=None)
    args = ap.parse_args()

    result = build(
        signal_dir=args.signal_dir,
        matrix_summary_path=args.matrix_summary,
        arbitrator_path=args.arbitrator,
        p3p4_path=args.p3p4,
        final_contract_path=args.final_contract,
        observed_at=args.observed_at,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "model": result["model"],
                "observed_at": result["observed_at"],
                "canonical_msp": {
                    "total": result["canonical_msp"]["total_signal_files"],
                    "full_plan_pass": result["canonical_msp"][
                        "full_plan_integrity_pass_count"
                    ],
                    "full_plan_fail": result["canonical_msp"][
                        "full_plan_integrity_fail_count"
                    ],
                },
                "matrix_cells": result["strategy_matrix"]["cell_count"],
                "p3p4_routes": result["strategy_matrix_p3p4"]["route_count"],
                "p3p4_reviewable": result["strategy_matrix_p3p4"][
                    "p4_reviewable_count"
                ],
                "p3p4_reviewable_full_plan_pass": result[
                    "strategy_matrix_p3p4"
                ]["p4_reviewable_full_plan_pass_count"],
                "final_contracts": result["strategy_matrix_final_contract"][
                    "canonical_ready_paper_count"
                ],
                "final_contract_full_plan_pass": result[
                    "strategy_matrix_final_contract"
                ]["full_plan_integrity_pass_count"],
                "snapshot_sha256": result["snapshot_sha256"],
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
