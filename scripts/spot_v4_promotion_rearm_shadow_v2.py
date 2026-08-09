#!/usr/bin/env python3
from __future__ import annotations

"""SPOT V4 additive persistent promotion/re-arm audit V2.

V1 intentionally replayed every structural generation at the first later
persistent-acceptance timestamp.  The first 12-symbol run showed that this can
replace an already-good baseline READY geometry with a later geometry and make
validated baseline READY rows disappear.  That is not the intended production
semantics.

V2 is a persisted-report audit that keeps every R5 baseline READY row immutable
and treats V1 persistent acceptance strictly as an additive recovery path for a
generation that was not READY in R5.  No market data is refetched and no runtime
state is touched.

Generation identity for this audit is (symbol, generation_number).  R5 and V1
both redetect the same full-horizon generation sequence from the same persisted
anchor, so this key is intentionally independent from the different historical
ID namespaces used by R5 and V4.
"""

import argparse
import json
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_ADDITIVE_PROMOTION_REARM_SHADOW_V2"
SCHEMA_VERSION = "1.0.0"


def amap(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def alist(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def load_report(path: Path, expected_fragment: str) -> Mapping[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, Mapping):
        raise RuntimeError(f"REPORT_INVALID_ROOT:{path}")
    model = str(payload.get("model") or "")
    if expected_fragment not in model:
        raise RuntimeError(f"REPORT_MODEL_MISMATCH:{path}:{model}")
    return payload


def generation_key(symbol: str, row: Mapping[str, Any]) -> tuple[str, int]:
    try:
        number = int(row.get("generation_number"))
    except (TypeError, ValueError):
        number = 0
    return symbol.upper(), number


def index_generations(report: Mapping[str, Any]) -> dict[tuple[str, int], dict[str, Any]]:
    indexed: dict[tuple[str, int], dict[str, Any]] = {}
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
            if key[1] <= 0:
                continue
            indexed[key] = row
    return indexed


def outcome(row: Mapping[str, Any]) -> str:
    return str(amap(row.get("ordered_tp1_replay")).get("state") or "NO_REPLAY")


def summarize_ready(records: list[tuple[str, Mapping[str, Any]]]) -> dict[str, Any]:
    canonical = Counter(outcome(row) for _, row in records)
    tp1 = canonical.get("TP1_FIRST", 0)
    stop = canonical.get("STOP_FIRST", 0)
    resolved = tp1 + stop
    return {
        "ready_generation_count": len(records),
        "ready_symbol_count": len({symbol for symbol, _ in records}),
        "resolved_tp1_stop_count": resolved,
        "tp1_first_count": tp1,
        "stop_first_count": stop,
        "canonical_tp1_rate_pct": round(tp1 / resolved * 100.0, 3) if resolved else None,
        "canonical_outcomes": dict(canonical),
    }


def _plan_failures(row: Mapping[str, Any]) -> list[str]:
    failures = amap(row.get("research_plan")).get("failures")
    if isinstance(failures, list):
        return [str(item) for item in failures]
    if failures:
        return [str(failures)]
    return []


def blocker_categories(row: Mapping[str, Any]) -> tuple[str, ...]:
    """Classify why an accepted generation still failed executable READY.

    Categories are diagnostic only.  They do not change thresholds and they are
    deliberately broad so they remain valid across the V6 research row schema.
    """
    blockers: set[str] = set()
    failures = _plan_failures(row)
    failure_text = "|".join(failures).upper()

    if not bool(row.get("trigger_valid")):
        blockers.add("TRIGGER")

    support_choice = amap(row.get("execution_support"))
    selected = amap(support_choice.get("selected"))
    if not selected:
        blockers.add("SUPPORT")

    snr = amap(row.get("support_resistance"))
    if snr.get("room_gate_pass") is False or "ROOM" in failure_text or "RESISTANCE" in failure_text:
        blockers.add("ROOM")
    if snr.get("support_maturity_gate_pass") is False or "MATUR" in failure_text:
        blockers.add("SUPPORT_MATURITY")

    smc = amap(row.get("smc"))
    direction = amap(smc.get("ready_direction_gate"))
    if direction.get("passed") is False or "SMC" in failure_text or "DIRECTION" in failure_text:
        blockers.add("SMC")

    risk_tokens = ("RISK", "STOP_OUTSIDE", "RISK_CAP", "TP1_FLOOR_ABOVE_MODE_CAP")
    if any(token in failure_text for token in risk_tokens):
        blockers.add("RISK")

    chase = row.get("local_chase_pct")
    chase_limit = row.get("local_chase_limit_pct")
    try:
        if chase is not None and chase_limit is not None and float(chase) > float(chase_limit) + 1e-9:
            blockers.add("CHASE")
    except (TypeError, ValueError):
        pass
    if "CHASE" in failure_text:
        blockers.add("CHASE")

    if not blockers and amap(row.get("research_plan")).get("state") != "COUNTERFACTUAL_READY":
        blockers.add("PLAN_OTHER")
    if not blockers:
        blockers.add("UNEXPLAINED")
    return tuple(sorted(blockers))


def build_report(r5: Mapping[str, Any], v1: Mapping[str, Any]) -> dict[str, Any]:
    base_index = index_generations(r5)
    v1_index = index_generations(v1)

    base_ready: list[tuple[str, Mapping[str, Any]]] = []
    for (symbol, _), row in sorted(base_index.items()):
        if bool(row.get("strategy_ready_executable_shadow")):
            base_ready.append((symbol, row))

    new_ready: list[tuple[str, Mapping[str, Any]]] = []
    duplicate_ready: list[tuple[str, Mapping[str, Any]]] = []
    accepted_non_ready: list[tuple[str, Mapping[str, Any]]] = []
    new_ready_rows: list[dict[str, Any]] = []

    for key, row in sorted(v1_index.items()):
        symbol, number = key
        accepted = bool(row.get("persistent_acceptance"))
        ready = bool(row.get("strategy_ready_executable_shadow"))
        base_row = base_index.get(key)
        base_was_ready = bool(base_row and base_row.get("strategy_ready_executable_shadow"))

        if ready and base_was_ready:
            duplicate_ready.append((symbol, row))
            continue
        if ready and not base_was_ready:
            new_ready.append((symbol, row))
            new_ready_rows.append({
                "symbol": symbol,
                "generation_number": number,
                "trigger_at": row.get("trigger_at"),
                "accepted_at": amap(row.get("persistent_acceptance")).get("accepted_at"),
                "entry_reference": row.get("entry_reference"),
                "canonical_outcome": outcome(row),
                "spot_v4_generation_id": row.get("spot_v4_generation_id"),
                "spot_v4_plan_snapshot_id": row.get("spot_v4_plan_snapshot_id"),
            })
            continue
        if accepted and not ready:
            accepted_non_ready.append((symbol, row))

    combined = [*base_ready, *new_ready]

    blocker_combo = Counter()
    blocker_single = Counter()
    blocker_symbol: dict[str, Counter[str]] = defaultdict(Counter)
    for symbol, row in accepted_non_ready:
        categories = blocker_categories(row)
        blocker_combo["+".join(categories)] += 1
        if len(categories) == 1:
            blocker_single[categories[0]] += 1
        for category in categories:
            blocker_symbol[symbol][category] += 1

    per_symbol: dict[str, Any] = {}
    symbols = sorted({symbol for symbol, _ in [*base_ready, *new_ready, *accepted_non_ready]})
    for symbol in symbols:
        base_rows = [row for sym, row in base_ready if sym == symbol]
        new_rows = [row for sym, row in new_ready if sym == symbol]
        accepted_rows = [row for sym, row in accepted_non_ready if sym == symbol]
        per_symbol[symbol] = {
            "baseline_ready_count": len(base_rows),
            "new_ready_count": len(new_rows),
            "combined_ready_count": len(base_rows) + len(new_rows),
            "new_ready_outcomes": dict(Counter(outcome(row) for row in new_rows)),
            "accepted_non_ready_count": len(accepted_rows),
            "accepted_non_ready_blockers": dict(blocker_symbol.get(symbol, Counter())),
        }

    base_summary = summarize_ready(base_ready)
    new_summary = summarize_ready(new_ready)
    combined_summary = summarize_ready(combined)

    return {
        "schema_version": SCHEMA_VERSION,
        "model": MODEL,
        "read_only": True,
        "generated_at": datetime.now(UTC).isoformat(),
        "methodology": "BASELINE_READY_IMMUTABLE_PLUS_PERSISTENT_ACCEPTANCE_RECOVERY_ONLY",
        "baseline": base_summary,
        "v4_new_ready_only": new_summary,
        "combined": combined_summary,
        "delta": {
            "ready_generation_count": combined_summary["ready_generation_count"] - base_summary["ready_generation_count"],
            "ready_symbol_count": combined_summary["ready_symbol_count"] - base_summary["ready_symbol_count"],
            "tp1_first_count": combined_summary["tp1_first_count"] - base_summary["tp1_first_count"],
            "stop_first_count": combined_summary["stop_first_count"] - base_summary["stop_first_count"],
        },
        "identity_audit": {
            "baseline_generation_count": len(base_index),
            "v1_generation_count": len(v1_index),
            "baseline_ready_preserved_count": len(base_ready),
            "baseline_ready_dropped_count": 0,
            "v1_ready_already_baseline_ready_count": len(duplicate_ready),
            "v1_new_ready_count": len(new_ready),
        },
        "post_acceptance_blocker_audit": {
            "accepted_non_ready_count": len(accepted_non_ready),
            "blocker_combinations": dict(blocker_combo),
            "single_blocker_only": dict(blocker_single),
        },
        "new_ready_rows": new_ready_rows,
        "symbol_summary": per_symbol,
        "safety": {
            "execution_effect": "NONE",
            "baseline_ready_mutated": False,
            "canonical_ready_changed": False,
            "risk_policy_changed": False,
            "room_policy_changed": False,
            "smc_policy_changed": False,
            "chase_policy_changed": False,
            "executor_changed": False,
            "runtime_state_touched": False,
        },
    }


def print_compact(report: Mapping[str, Any]) -> None:
    base = amap(report.get("baseline"))
    new = amap(report.get("v4_new_ready_only"))
    combined = amap(report.get("combined"))
    identity = amap(report.get("identity_audit"))
    blockers = amap(report.get("post_acceptance_blocker_audit"))
    print(MODEL)
    print("READ_ONLY=TRUE")
    print("METHODOLOGY=BASELINE_READY_IMMUTABLE_PLUS_PERSISTENT_ACCEPTANCE_RECOVERY_ONLY")
    print(f"BASE_READY_SYMBOL_COUNT={base.get('ready_symbol_count')}")
    print(f"BASE_READY_GENERATION_COUNT={base.get('ready_generation_count')}")
    print(f"BASE_TP1_FIRST={base.get('tp1_first_count')}")
    print(f"BASE_STOP_FIRST={base.get('stop_first_count')}")
    print(f"BASE_TP1_RATE_PCT={base.get('canonical_tp1_rate_pct')}")
    print(f"V4_NEW_READY_SYMBOL_COUNT={new.get('ready_symbol_count')}")
    print(f"V4_NEW_READY_GENERATION_COUNT={new.get('ready_generation_count')}")
    print(f"V4_NEW_TP1_FIRST={new.get('tp1_first_count')}")
    print(f"V4_NEW_STOP_FIRST={new.get('stop_first_count')}")
    print(f"V4_NEW_TP1_RATE_PCT={new.get('canonical_tp1_rate_pct')}")
    print(f"COMBINED_READY_SYMBOL_COUNT={combined.get('ready_symbol_count')}")
    print(f"COMBINED_READY_GENERATION_COUNT={combined.get('ready_generation_count')}")
    print(f"COMBINED_TP1_FIRST={combined.get('tp1_first_count')}")
    print(f"COMBINED_STOP_FIRST={combined.get('stop_first_count')}")
    print(f"COMBINED_TP1_RATE_PCT={combined.get('canonical_tp1_rate_pct')}")
    print(f"BASELINE_READY_DROPPED_COUNT={identity.get('baseline_ready_dropped_count')}")
    print(f"V1_READY_ALREADY_BASELINE_READY_COUNT={identity.get('v1_ready_already_baseline_ready_count')}")
    print(f"ACCEPTED_NON_READY_COUNT={blockers.get('accepted_non_ready_count')}")
    print("BLOCKER_COMBINATIONS=" + json.dumps(amap(blockers.get("blocker_combinations")), sort_keys=True))
    print("SINGLE_BLOCKER_ONLY=" + json.dumps(amap(blockers.get("single_blocker_only")), sort_keys=True))
    for row in alist(report.get("new_ready_rows")):
        print("NEW_READY=" + json.dumps(row, sort_keys=True))
    for symbol, summary in sorted(amap(report.get("symbol_summary")).items()):
        print("SYMBOL_SUMMARY=" + json.dumps({"symbol": symbol, **dict(amap(summary))}, sort_keys=True))
    print("PRODUCTION_GATE_CHANGE=NO")


def main() -> int:
    parser = argparse.ArgumentParser(description="SPOT V4 additive persistent promotion/re-arm audit V2")
    parser.add_argument("--r5-report", type=Path, required=True)
    parser.add_argument("--v1-report", type=Path, required=True)
    parser.add_argument("--json-out", type=Path, required=True)
    args = parser.parse_args()

    r5 = load_report(args.r5_report.resolve(), "V6_R5")
    v1 = load_report(args.v1_report.resolve(), "SPOT_V4_PERSISTENT_PROMOTION_REARM_SHADOW_V1")
    report = build_report(r5, v1)
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(report, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
    print(f"FULL_REPORT={args.json_out}")
    print_compact(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
