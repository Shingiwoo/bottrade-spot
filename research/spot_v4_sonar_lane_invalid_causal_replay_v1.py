#!/usr/bin/env python3
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_SONAR_LANE_INVALID_CAUSAL_REPLAY_V1"
SCHEMA_VERSION = "1.0.0"
POSITIVE_FIXTURES = {"QIUSDT", "ONEUSDT", "RAREUSDT", "QNTUSDT", "GLMRUSDT"}
NEGATIVE_CONTROLS = {"RESOLVUSDT", "BABYUSDT", "IOUSDT", "TNSRUSDT", "2ZUSDT"}
RECOVERY_LANES = {"REACCEL", "SECOND_LEG"}


def _map(v: Any) -> Mapping[str, Any]:
    return v if isinstance(v, Mapping) else {}


def _float(v: Any) -> float | None:
    try:
        if v in (None, ""):
            return None
        return float(v)
    except (TypeError, ValueError):
        return None


def classify_repaired_invalid(row: Mapping[str, Any]) -> str:
    """Outcome-blind replay of the R3 terminal-invalid semantics."""
    if str(row.get("action") or "") != "INVALID":
        return "UNCHANGED_NON_INVALID"

    lane = str(row.get("decision_lane") or "FRESH")
    ds = _map(row.get("decision_snapshot"))
    drawdown = _float(ds.get("drawdown_from_high_pct"))
    deep = (
        bool(ds.get("deep_pullback_from_prior_expansion"))
        if "deep_pullback_from_prior_expansion" in ds
        else bool(drawdown is not None and drawdown <= -8.0)
    )
    if lane not in RECOVERY_LANES:
        return "KEEP_INVALID_FRESH_OR_OTHER"
    if not deep:
        return "KEEP_INVALID_NOT_DEEP"

    price = _float(ds.get("price_at_decision"))
    structural_invalid = _float(
        _map(row.get("target_feasibility")).get("structural_invalidation")
    )
    structural_broken = bool(
        ds.get("structural_invalidation_broken")
        if "structural_invalidation_broken" in ds
        else (
            price is not None
            and structural_invalid is not None
            and structural_invalid > 0
            and price <= structural_invalid
        )
    )
    if structural_broken:
        return "KEEP_INVALID_STRUCTURAL"

    setup = _map(row.get("setup_1h"))
    structure15 = _map(row.get("structure_15m"))
    flow = _map(row.get("flow"))
    rs = _map(row.get("relative_strength"))

    current_structure_failure = (
        bool(ds.get("current_structure_failure"))
        if "current_structure_failure" in ds
        else (
            setup.get("pass") is False
            and (
                structure15.get("pass") is False
                if "pass" in structure15
                else not bool(ds.get("ema13_15m_acceptance"))
            )
        )
    )
    current_rs_failure = (
        bool(ds.get("current_rs_failure"))
        if "current_rs_failure" in ds
        else str(rs.get("verdict") or "") == "WEAK"
    )
    current_flow_failure = (
        bool(ds.get("current_flow_failure"))
        if "current_flow_failure" in ds
        else flow.get("pass") is False
    )
    current_reclaim_failure = (
        bool(ds.get("current_reclaim_failure"))
        if "current_reclaim_failure" in ds
        else (
            not bool(ds.get("reclaim_5m"))
            and not bool(ds.get("ema13_15m_acceptance"))
        )
    )

    exact_structure_known = (
        "current_structure_failure" in ds
        or ("pass" in setup and "pass" in structure15)
    )
    if (
        exact_structure_known
        and current_structure_failure
        and current_rs_failure
        and current_flow_failure
        and current_reclaim_failure
    ):
        return "KEEP_INVALID_CURRENT_TERMINAL"

    # Historical rows before R3 did not persist both structure booleans.
    # Reclassify only when at least one frozen current component proves that
    # the all-failure terminal condition could not have been true.
    contradicts_terminal = bool(
        ds.get("reclaim_5m")
        or ds.get("ema13_15m_acceptance")
        or str(rs.get("verdict") or "") != "WEAK"
        or flow.get("pass") is True
        or setup.get("pass") is True
        or structure15.get("pass") is True
    )
    if contradicts_terminal:
        return "REQUALIFY_WAIT_PROVEN_NONTERMINAL"
    return "KEEP_INVALID_CONSERVATIVE_INCOMPLETE"


def _outcome_summary(rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    resolved = [r for r in rows if bool(r.get("resolved_180m"))]
    def hit(name: str) -> int:
        return sum(bool(r.get(name)) for r in resolved)
    mfe = [_float(r.get("max_return_pct")) for r in resolved]
    mae = [_float(r.get("min_return_pct")) for r in resolved]
    mfe = [x for x in mfe if x is not None]
    mae = [x for x in mae if x is not None]
    return {
        "resolved": len(resolved),
        "hit_3pct": hit("outcome_plus3"),
        "hit_5pct": hit("outcome_plus5"),
        "hit_8pct": hit("outcome_plus8"),
        "hit_10pct": hit("outcome_plus10"),
        "avg_mfe_pct": round(sum(mfe) / len(mfe), 6) if mfe else None,
        "avg_mae_pct": round(sum(mae) / len(mae), 6) if mae else None,
    }


def build_report(payload: Mapping[str, Any]) -> dict[str, Any]:
    rows = [r for r in (payload.get("registrations") or []) if isinstance(r, Mapping)]
    selected = [
        r for r in rows
        if str(r.get("symbol") or "") in (POSITIVE_FIXTURES | NEGATIVE_CONTROLS)
        and bool(r.get("resolved_180m"))
    ]

    classified: list[tuple[Mapping[str, Any], str]] = [
        (r, classify_repaired_invalid(r)) for r in selected
    ]
    requalified = [
        r for r, verdict in classified
        if verdict == "REQUALIFY_WAIT_PROVEN_NONTERMINAL"
    ]
    positive_requalified = [
        r for r in requalified if str(r.get("symbol") or "") in POSITIVE_FIXTURES
    ]
    negative_requalified = [
        r for r in requalified if str(r.get("symbol") or "") in NEGATIVE_CONTROLS
    ]

    by_symbol: dict[str, dict[str, Any]] = {}
    for symbol in sorted(POSITIVE_FIXTURES | NEGATIVE_CONTROLS):
        rr = [r for r in selected if str(r.get("symbol") or "") == symbol]
        pairs = [(r, classify_repaired_invalid(r)) for r in rr]
        rescued = [r for r, v in pairs if v == "REQUALIFY_WAIT_PROVEN_NONTERMINAL"]
        by_symbol[symbol] = {
            "fixture_class": "POSITIVE" if symbol in POSITIVE_FIXTURES else "NEGATIVE_CONTROL",
            "resolved_rows": len(rr),
            "old_invalid": sum(str(r.get("action") or "") == "INVALID" for r in rr),
            "requalified_wait": len(rescued),
            "requalified_outcomes": _outcome_summary(rescued),
            "verdict_counts": dict(Counter(v for _, v in pairs)),
        }

    by_lane: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for r in requalified:
        by_lane[str(r.get("decision_lane") or "UNKNOWN")].append(r)

    selection_fields = [
        "action",
        "decision_lane",
        "decision_snapshot.drawdown_from_high_pct",
        "decision_snapshot.deep_pullback_from_prior_expansion",
        "decision_snapshot.price_at_decision",
        "decision_snapshot.reclaim_5m",
        "decision_snapshot.ema13_15m_acceptance",
        "decision_snapshot.current_*_failure",
        "setup_1h.pass",
        "structure_15m.pass",
        "relative_strength.verdict",
        "flow.pass",
        "target_feasibility.structural_invalidation",
    ]
    forbidden_outcome_fields = [
        "outcome_plus3", "outcome_plus5", "outcome_plus8", "outcome_plus10",
        "max_return_pct", "min_return_pct", "time_to_*",
    ]

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "source_model": payload.get("model"),
        "selection_is_outcome_blind": True,
        "selection_fields": selection_fields,
        "forbidden_selection_fields": forbidden_outcome_fields,
        "historical_state_mutation": False,
        "automatic_promotion": False,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "summary": {
            "resolved_fixture_rows": len(selected),
            "old_invalid": sum(str(r.get("action") or "") == "INVALID" for r in selected),
            "requalified_wait": len(requalified),
            "positive_requalified_wait": len(positive_requalified),
            "negative_control_requalified_wait": len(negative_requalified),
            "old_false_invalid_plus5_proxy": sum(
                str(r.get("action") or "") == "INVALID" and bool(r.get("outcome_plus5"))
                for r in selected
            ),
            "repaired_requalified_plus5": sum(bool(r.get("outcome_plus5")) for r in requalified),
            "repaired_requalified_plus10": sum(bool(r.get("outcome_plus10")) for r in requalified),
        },
        "requalified_outcomes": _outcome_summary(requalified),
        "positive_fixture_outcomes": _outcome_summary(positive_requalified),
        "negative_control_outcomes": _outcome_summary(negative_requalified),
        "by_lane": {k: _outcome_summary(v) | {"requalified_wait": len(v)} for k, v in sorted(by_lane.items())},
        "by_symbol": by_symbol,
        "negative_control_gate": {
            "symbols": sorted(NEGATIVE_CONTROLS),
            "unexpected_requalified_wait": len(negative_requalified),
            "pass": len(negative_requalified) == 0,
        },
        "limitations": [
            "HISTORICAL_PRE_R3_ROWS_MAY_LACK_SETUP_1H_AND_STRUCTURE_15M_FLAGS",
            "INCOMPLETE_ROWS_ARE_KEPT_INVALID_CONSERVATIVELY",
            "OUTCOMES_ARE_USED_ONLY_AFTER_CLASSIFICATION_FOR_EVALUATION",
        ],
    }


def main() -> int:
    p = argparse.ArgumentParser(description=MODEL)
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--output", type=Path)
    args = p.parse_args()
    payload = json.loads(args.input.read_text(encoding="utf-8"))
    report = build_report(payload)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], sort_keys=True))
    print("NEGATIVE_CONTROL_GATE=" + ("PASS" if report["negative_control_gate"]["pass"] else "FAIL"))
    print("SELECTION_IS_OUTCOME_BLIND=TRUE")
    print("DECISION_AUTHORITY=NONE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
