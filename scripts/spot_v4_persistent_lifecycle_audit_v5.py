#!/usr/bin/env python3
from __future__ import annotations

"""Persisted-report audit for the canonical-safe SPOT V4 promotion policy.

Inputs are the existing R5 baseline and V4 persistent-acceptance V1 report.
No market data is fetched. Baseline canonical READY rows are immutable. V4
persistent acceptance may only expose WATCH/ARMED lifecycle states and can never
create READY.
"""

import argparse
from collections import Counter
from datetime import UTC, datetime
import json
from pathlib import Path
import sys
from typing import Any, Mapping

# The V4 package lives in the Git checkout while the active v3.3.35 runtime is
# intentionally left untouched during its 168-hour acceptance.  Prefer this
# checkout explicitly so the audit cannot accidentally import an older runtime
# package that does not contain the V4 modules.
GIT_ROOT = Path(__file__).resolve().parents[1]
if str(GIT_ROOT) not in sys.path:
    sys.path.insert(0, str(GIT_ROOT))

from screener_v33.spot_v4.promotion import arbitrate_family, evaluate_promotion

MODEL = "SPOT_V4_PERSISTENT_LIFECYCLE_AUDIT_V5"
SCHEMA_VERSION = "1.0.0"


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


def generation_key(symbol: str, row: Mapping[str, Any]) -> tuple[str, int]:
    try:
        number = int(row.get("generation_number") or 0)
    except (TypeError, ValueError):
        number = 0
    return symbol.upper(), number


def index(report: Mapping[str, Any]) -> dict[tuple[str, int], dict[str, Any]]:
    out: dict[tuple[str, int], dict[str, Any]] = {}
    for lineage in alist(report.get("rows")):
        if not isinstance(lineage, Mapping):
            continue
        symbol = str(lineage.get("symbol") or "").upper()
        if not symbol:
            continue
        for raw in alist(lineage.get("generations")):
            if not isinstance(raw, Mapping):
                continue
            row = dict(raw)
            key = generation_key(symbol, row)
            if key[1] > 0:
                out[key] = row
    return out


def baseline_ready(row: Mapping[str, Any] | None) -> bool:
    return bool(row and row.get("strategy_ready_executable_shadow"))


def build_report(r5: Mapping[str, Any], v1: Mapping[str, Any]) -> dict[str, Any]:
    base = index(r5)
    shadow = index(v1)
    keys = sorted(set(base) | set(shadow))

    by_symbol: dict[str, list[dict[str, Any]]] = {}
    baseline_ready_count = 0
    for symbol, number in keys:
        base_row = base.get((symbol, number))
        shadow_row = shadow.get((symbol, number))
        if baseline_ready(base_row):
            baseline_ready_count += 1
        row = dict(shadow_row or base_row or {})
        row["generation_number"] = number
        row["symbol"] = symbol
        # Baseline canonical READY is immutable and wins over any later shadow
        # timestamp/geometry for the same generation.
        if baseline_ready(base_row):
            row["canonical_ready"] = True
            row["status"] = "READY_SIGNAL"
        else:
            row["canonical_ready"] = False
        by_symbol.setdefault(symbol, []).append(row)

    state_counts: Counter[str] = Counter()
    active_state_counts: Counter[str] = Counter()
    active_symbols: dict[str, dict[str, Any]] = {}
    armed_symbols: set[str] = set()
    acceptance_created_ready_count = 0
    canonical_ready_after_policy = 0

    for symbol, rows in sorted(by_symbol.items()):
        for row in rows:
            decision = evaluate_promotion(row)
            state_counts[decision.state] += 1
            acceptance_created_ready_count += int(decision.ready_created_by_acceptance)
            canonical_ready_after_policy += int(decision.canonical_ready)
        family = arbitrate_family(rows)
        active = amap(family.get("active_generation"))
        promo = amap(active.get("spot_v4_promotion"))
        state = str(promo.get("state") or "NONE")
        active_state_counts[state] += 1
        if state == "ARMED_WAIT_FINAL_TRIGGER":
            armed_symbols.add(symbol)
        active_symbols[symbol] = {
            "state": state,
            "generation_number": active.get("generation_number"),
            "trigger_at": active.get("trigger_at"),
            "accepted_at": amap(active.get("persistent_acceptance")).get("accepted_at"),
            "blockers": promo.get("blockers") or [],
            "canonical_ready": bool(promo.get("canonical_ready")),
            "persistent_acceptance": bool(promo.get("persistent_acceptance")),
        }

    canonical_ready_preserved = canonical_ready_after_policy == baseline_ready_count
    return {
        "schema_version": SCHEMA_VERSION,
        "model": MODEL,
        "read_only": True,
        "generated_at": datetime.now(UTC).isoformat(),
        "methodology": "BASELINE_READY_IMMUTABLE_ACCEPTANCE_LIFECYCLE_ONLY",
        "code_source": "GIT_CHECKOUT",
        "input": {
            "baseline_generation_count": len(base),
            "shadow_generation_count": len(shadow),
            "union_generation_count": len(keys),
            "symbol_count": len(by_symbol),
        },
        "baseline_ready_generation_count": baseline_ready_count,
        "canonical_ready_after_policy_count": canonical_ready_after_policy,
        "canonical_ready_preserved": canonical_ready_preserved,
        "acceptance_created_ready_count": acceptance_created_ready_count,
        "state_counts": dict(state_counts),
        "active_state_counts": dict(active_state_counts),
        "armed_wait_final_trigger_symbol_count": len(armed_symbols),
        "armed_wait_final_trigger_symbols": sorted(armed_symbols),
        "active_symbol_state": active_symbols,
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
    print(MODEL)
    print("READ_ONLY=TRUE")
    print("V4_CODE_SOURCE=GIT_CHECKOUT")
    print("METHODOLOGY=BASELINE_READY_IMMUTABLE_ACCEPTANCE_LIFECYCLE_ONLY")
    print(f"BASELINE_READY_GENERATION_COUNT={report.get('baseline_ready_generation_count')}")
    print(f"CANONICAL_READY_AFTER_POLICY_COUNT={report.get('canonical_ready_after_policy_count')}")
    print(f"CANONICAL_READY_PRESERVED={str(bool(report.get('canonical_ready_preserved'))).upper()}")
    print(f"ACCEPTANCE_CREATED_READY_COUNT={report.get('acceptance_created_ready_count')}")
    print("STATE_COUNTS=" + json.dumps(amap(report.get("state_counts")), sort_keys=True))
    print("ACTIVE_STATE_COUNTS=" + json.dumps(amap(report.get("active_state_counts")), sort_keys=True))
    print(f"ARMED_WAIT_FINAL_TRIGGER_SYMBOL_COUNT={report.get('armed_wait_final_trigger_symbol_count')}")
    print("ARMED_WAIT_FINAL_TRIGGER_SYMBOLS=" + json.dumps(report.get("armed_wait_final_trigger_symbols") or []))
    for symbol, state in sorted(amap(report.get("active_symbol_state")).items()):
        print("ACTIVE_SYMBOL=" + json.dumps({"symbol": symbol, **dict(amap(state))}, sort_keys=True))
    print("PRODUCTION_GATE_CHANGE=NO")


def main() -> int:
    parser = argparse.ArgumentParser(description="SPOT V4 persistent lifecycle audit V5")
    parser.add_argument("--r5-report", type=Path, required=True)
    parser.add_argument("--v1-report", type=Path, required=True)
    parser.add_argument("--json-out", type=Path, required=True)
    args = parser.parse_args()

    r5 = load(args.r5_report.resolve(), "V6_R5")
    v1 = load(args.v1_report.resolve(), "SPOT_V4_PERSISTENT_PROMOTION_REARM_SHADOW_V1")
    report = build_report(r5, v1)
    if not report["canonical_ready_preserved"]:
        raise RuntimeError("CANONICAL_READY_PRESERVATION_FAILED")
    if int(report["acceptance_created_ready_count"]) != 0:
        raise RuntimeError("ACCEPTANCE_CREATED_READY_INVARIANT_FAILED")
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(report, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
    print(f"FULL_REPORT={args.json_out}")
    print_compact(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
