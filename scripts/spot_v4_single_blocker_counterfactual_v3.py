#!/usr/bin/env python3
from __future__ import annotations

"""SPOT V4 single-blocker counterfactual audit V3.

V2 proved that naively adding every persistent-acceptance recovery lowers
precision.  V3 narrows the question to baseline-NON-READY generations only and
asks which *single* post-acceptance blocker remains.

Important methodology corrections:
- baseline R5 READY generations are excluded from the recovery denominator;
- EXECUTION_SUPPORT_OUTSIDE_RISK_CAP is attributed to RISK, not generic SUPPORT;
- support-unavailable candidates never receive an invented stop;
- only ROOM-only and TRIGGER-only rows with a complete point-in-time plan are
  replayed counterfactually;
- risk thresholds, room thresholds, SMC, chase, executor and canonical READY are
  never changed.

The replay is diagnostic.  A positive ROOM counterfactual does not prove that
room should be relaxed; it identifies resistance/room rows that deserve a
point-in-time S/R false-negative audit.  A positive TRIGGER counterfactual tests
whether the already-observed persistent acceptance composite may be a useful
alternative confirmation path.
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

MODEL = "SPOT_V4_SINGLE_BLOCKER_COUNTERFACTUAL_V3"
SCHEMA_VERSION = "1.0.0"
REPLAYABLE_SINGLE_BLOCKERS = {"ROOM", "TRIGGER"}


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"DEPENDENCY_LOAD_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


SCRIPT_DIR = Path(__file__).resolve().parent
v1 = _load(SCRIPT_DIR / "spot_v4_promotion_rearm_shadow_v1.py", "spot_v4_shadow_v1_dep_v3")
v2 = _load(SCRIPT_DIR / "spot_v4_promotion_rearm_shadow_v2.py", "spot_v4_shadow_v2_dep_v3")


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


def parse_ts(value: Any) -> Optional[datetime]:
    return v1.parse_ts(value)


def load_report(path: Path, expected_fragment: str) -> Mapping[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, Mapping):
        raise RuntimeError(f"REPORT_INVALID_ROOT:{path}")
    model = str(payload.get("model") or "")
    if expected_fragment not in model:
        raise RuntimeError(f"REPORT_MODEL_MISMATCH:{path}:{model}")
    return payload


def refined_blockers(row: Mapping[str, Any]) -> tuple[str, ...]:
    """Refine V2 broad attribution without changing any strategy policy."""
    categories = set(v2.blocker_categories(row))
    support = amap(row.get("execution_support"))
    support_state = str(support.get("state") or "").upper()
    candidates = [item for item in alist(support.get("candidates")) if isinstance(item, Mapping)]

    if "SUPPORT" in categories:
        categories.discard("SUPPORT")
        if support_state == "EXECUTION_SUPPORT_OUTSIDE_RISK_CAP":
            categories.add("RISK")
        elif support_state == "EXECUTION_SUPPORT_UNAVAILABLE" or not candidates:
            categories.add("SUPPORT_UNAVAILABLE")
        else:
            categories.add("SUPPORT_SELECTION")

    # If support selection explicitly says all structural candidates are outside
    # the unchanged risk cap, risk is the blocker even when no research plan was
    # built and therefore no MODE_RISK_CAP_EXCEEDED string exists.
    if support_state == "EXECUTION_SUPPORT_OUTSIDE_RISK_CAP":
        categories.add("RISK")

    return tuple(sorted(categories))


def trigger_subreasons(row: Mapping[str, Any]) -> tuple[str, ...]:
    if bool(row.get("trigger_valid")):
        return ()
    reasons: set[str] = set()
    if not amap(row.get("higher_low")):
        reasons.add("HIGHER_LOW_MISSING")
    volume = fnum(row.get("volume_accel"))
    minimum = fnum(row.get("volume_accel_min"))
    if volume is None:
        reasons.add("VOLUME_ACCEL_UNAVAILABLE")
    elif minimum is not None and volume + 1e-12 < minimum:
        reasons.add("VOLUME_ACCEL_BELOW_MIN")
    chase = fnum(row.get("local_chase_pct"))
    chase_limit = fnum(row.get("local_chase_limit_pct"))
    if chase is None:
        reasons.add("CHASE_REFERENCE_UNAVAILABLE")
    elif chase_limit is not None and chase > chase_limit + 1e-9:
        reasons.add("CHASE_EXCEEDED")
    if not reasons:
        reasons.add("TRIGGER_COMPOSITE_OTHER")
    return tuple(sorted(reasons))


def room_gap(row: Mapping[str, Any]) -> dict[str, Any]:
    snr = amap(row.get("support_resistance"))
    actual = fnum(snr.get("nearest_resistance_room_pct"))
    minimum = fnum(snr.get("minimum_room_pct"))
    if actual is None or minimum is None:
        return {"actual_pct": actual, "minimum_pct": minimum, "gap_pct": None, "class": "UNAVAILABLE"}
    gap = max(0.0, minimum - actual)
    if gap <= 1e-9:
        klass = "AT_OR_ABOVE_BOUNDARY"
    elif gap <= 0.05:
        klass = "EPSILON_NEAR_BOUNDARY"
    elif gap <= 0.50:
        klass = "NARROW_SHORTFALL"
    else:
        klass = "MATERIAL_SHORTFALL"
    return {
        "actual_pct": round(actual, 6),
        "minimum_pct": round(minimum, 6),
        "gap_pct": round(gap, 6),
        "class": klass,
    }


def plan_complete(row: Mapping[str, Any]) -> bool:
    plan = amap(row.get("research_plan"))
    zone = alist(plan.get("entry_zone"))
    entry = fnum(plan.get("entry_reference"))
    invalid = fnum(plan.get("invalid_below"))
    tp1 = fnum(plan.get("tp1"))
    return bool(
        entry is not None
        and invalid is not None
        and tp1 is not None
        and 0 < invalid < entry < tp1
        and len(zone) == 2
        and fnum(zone[0]) is not None
        and fnum(zone[1]) is not None
    )


def counterfactual_kind(blocker: str) -> str:
    if blocker == "TRIGGER":
        return "PERSISTENT_ACCEPTANCE_SUBSTITUTES_FINAL_TRIGGER"
    if blocker == "ROOM":
        return "ROOM_GATE_FALSE_NEGATIVE_DIAGNOSTIC"
    if blocker == "RISK":
        return "NO_REPLAY_HARD_RISK_CAP"
    if blocker.startswith("SUPPORT"):
        return "NO_REPLAY_NO_SAFE_STRUCTURAL_STOP"
    return "NO_REPLAY_UNSUPPORTED_BLOCKER"


def _outcome(replay: Mapping[str, Any] | None) -> str:
    return str(amap(replay).get("state") or "NO_REPLAY")


def build_report(
    *,
    target: Path,
    r5: Mapping[str, Any],
    v1_report: Mapping[str, Any],
    horizon_hours: float,
) -> dict[str, Any]:
    base_index = v2.index_generations(r5)
    v1_index = v2.index_generations(v1_report)

    core = v1.v6.v5.v4._load_core(target)
    client = core["BinancePublicClient"]()
    ordered_replay = v1.v6.v5.v4.v3.ordered_replay

    baseline_ready_excluded = 0
    accepted_recovery_candidates: list[tuple[str, int, dict[str, Any]]] = []
    for key, raw in sorted(v1_index.items()):
        row = dict(raw)
        if not bool(row.get("persistent_acceptance")) or bool(row.get("strategy_ready_executable_shadow")):
            continue
        base_row = base_index.get(key)
        if bool(base_row and base_row.get("strategy_ready_executable_shadow")):
            baseline_ready_excluded += 1
            continue
        accepted_recovery_candidates.append((key[0], key[1], row))

    refined_combo = Counter()
    refined_single = Counter()
    trigger_reason_counts = Counter()
    room_gap_counts = Counter()
    rows: list[dict[str, Any]] = []
    replay_outcomes: dict[str, Counter[str]] = defaultdict(Counter)
    replayable_count = 0

    for symbol, number, row in accepted_recovery_candidates:
        blockers = refined_blockers(row)
        refined_combo["+".join(blockers)] += 1
        if len(blockers) == 1:
            refined_single[blockers[0]] += 1

        trigger_reasons = trigger_subreasons(row) if "TRIGGER" in blockers else ()
        for reason in trigger_reasons:
            trigger_reason_counts[reason] += 1
        rgap = room_gap(row) if "ROOM" in blockers else None
        if rgap:
            room_gap_counts[str(rgap.get("class"))] += 1

        replay = None
        single = blockers[0] if len(blockers) == 1 else None
        kind = counterfactual_kind(single) if single else "NO_REPLAY_MULTI_BLOCKER"
        complete = plan_complete(row)
        if single in REPLAYABLE_SINGLE_BLOCKERS and complete:
            at = parse_ts(amap(row.get("persistent_acceptance")).get("accepted_at") or row.get("trigger_at"))
            if at is not None:
                try:
                    replay = ordered_replay(
                        client=client,
                        symbol=symbol,
                        signal_at=at,
                        plan=dict(amap(row.get("research_plan"))),
                        horizon_hours=horizon_hours,
                    )
                except Exception as exc:
                    replay = {"state": "REPLAY_UNAVAILABLE", "reason": f"{type(exc).__name__}:{exc}"}
                replayable_count += 1
                replay_outcomes[single][_outcome(replay)] += 1

        rows.append({
            "symbol": symbol,
            "generation_number": number,
            "accepted_at": amap(row.get("persistent_acceptance")).get("accepted_at"),
            "entry_reference": row.get("entry_reference"),
            "blockers": list(blockers),
            "single_blocker": single,
            "counterfactual_kind": kind,
            "plan_complete": complete,
            "trigger_subreasons": list(trigger_reasons),
            "room_gap": rgap,
            "execution_support_state": amap(row.get("execution_support")).get("state"),
            "research_plan_state": amap(row.get("research_plan")).get("state"),
            "research_plan_failures": amap(row.get("research_plan")).get("failures"),
            "risk_pct": amap(row.get("research_plan")).get("risk_pct"),
            "local_chase_pct": row.get("local_chase_pct"),
            "volume_accel": row.get("volume_accel"),
            "counterfactual_replay": replay,
        })

    replay_summary: dict[str, Any] = {}
    for blocker in sorted(replay_outcomes):
        counts = replay_outcomes[blocker]
        tp1 = counts.get("TP1_FIRST", 0)
        stop = counts.get("STOP_FIRST", 0)
        resolved = tp1 + stop
        replay_summary[blocker] = {
            "outcomes": dict(counts),
            "resolved_count": resolved,
            "tp1_first_count": tp1,
            "stop_first_count": stop,
            "tp1_rate_pct": round(tp1 / resolved * 100.0, 3) if resolved else None,
        }

    symbol_summary: dict[str, Any] = {}
    for symbol in sorted({row["symbol"] for row in rows}):
        symbol_rows = [row for row in rows if row["symbol"] == symbol]
        singles = Counter(str(row.get("single_blocker")) for row in symbol_rows if row.get("single_blocker"))
        replays = Counter(_outcome(row.get("counterfactual_replay")) for row in symbol_rows if row.get("counterfactual_replay"))
        symbol_summary[symbol] = {
            "accepted_recovery_candidate_count": len(symbol_rows),
            "single_blockers": dict(singles),
            "counterfactual_outcomes": dict(replays),
        }

    return {
        "schema_version": SCHEMA_VERSION,
        "model": MODEL,
        "read_only": True,
        "generated_at": datetime.now(UTC).isoformat(),
        "methodology": "BASELINE_NON_READY_ONLY_SINGLE_BLOCKER_COUNTERFACTUAL",
        "parameters": {"horizon_hours": horizon_hours, "target": str(target)},
        "denominator": {
            "v1_generation_count": len(v1_index),
            "baseline_generation_count": len(base_index),
            "baseline_ready_excluded_from_recovery_audit": baseline_ready_excluded,
            "accepted_baseline_non_ready_count": len(accepted_recovery_candidates),
        },
        "refined_blocker_audit": {
            "combinations": dict(refined_combo),
            "single_blocker_only": dict(refined_single),
            "trigger_subreasons": dict(trigger_reason_counts),
            "room_gap_classes": dict(room_gap_counts),
        },
        "counterfactual_replay": {
            "replayable_count": replayable_count,
            "by_single_blocker": replay_summary,
        },
        "symbol_summary": symbol_summary,
        "rows": rows,
        "safety": {
            "execution_effect": "NONE",
            "canonical_ready_changed": False,
            "baseline_ready_mutated": False,
            "risk_policy_changed": False,
            "room_policy_changed": False,
            "smc_policy_changed": False,
            "chase_policy_changed": False,
            "support_invented": False,
            "executor_changed": False,
            "runtime_state_touched": False,
        },
    }


def print_compact(report: Mapping[str, Any]) -> None:
    denom = amap(report.get("denominator"))
    audit = amap(report.get("refined_blocker_audit"))
    replay = amap(report.get("counterfactual_replay"))
    print(MODEL)
    print("READ_ONLY=TRUE")
    print("METHODOLOGY=BASELINE_NON_READY_ONLY_SINGLE_BLOCKER_COUNTERFACTUAL")
    print(f"BASELINE_READY_EXCLUDED={denom.get('baseline_ready_excluded_from_recovery_audit')}")
    print(f"ACCEPTED_BASELINE_NON_READY_COUNT={denom.get('accepted_baseline_non_ready_count')}")
    print("REFINED_BLOCKER_COMBINATIONS=" + json.dumps(amap(audit.get("combinations")), sort_keys=True))
    print("REFINED_SINGLE_BLOCKER_ONLY=" + json.dumps(amap(audit.get("single_blocker_only")), sort_keys=True))
    print("TRIGGER_SUBREASONS=" + json.dumps(amap(audit.get("trigger_subreasons")), sort_keys=True))
    print("ROOM_GAP_CLASSES=" + json.dumps(amap(audit.get("room_gap_classes")), sort_keys=True))
    print(f"COUNTERFACTUAL_REPLAYABLE_COUNT={replay.get('replayable_count')}")
    for blocker, summary in sorted(amap(replay.get("by_single_blocker")).items()):
        print(f"COUNTERFACTUAL={blocker} SUMMARY=" + json.dumps(summary, sort_keys=True))
    for symbol, summary in sorted(amap(report.get("symbol_summary")).items()):
        print("SYMBOL_SUMMARY=" + json.dumps({"symbol": symbol, **dict(amap(summary))}, sort_keys=True))
    print("PRODUCTION_GATE_CHANGE=NO")


def main() -> int:
    parser = argparse.ArgumentParser(description="SPOT V4 single-blocker counterfactual audit V3")
    parser.add_argument("--target", type=Path, required=True)
    parser.add_argument("--r5-report", type=Path, required=True)
    parser.add_argument("--v1-report", type=Path, required=True)
    parser.add_argument("--horizon-hours", type=float, default=96.0)
    parser.add_argument("--json-out", type=Path, required=True)
    args = parser.parse_args()

    target = args.target.resolve()
    if not target.is_dir():
        raise RuntimeError(f"TARGET_NOT_FOUND:{target}")
    r5 = load_report(args.r5_report.resolve(), "V6_R5")
    v1_report = load_report(args.v1_report.resolve(), "SPOT_V4_PERSISTENT_PROMOTION_REARM_SHADOW_V1")
    report = build_report(
        target=target,
        r5=r5,
        v1_report=v1_report,
        horizon_hours=max(1.0, args.horizon_hours),
    )
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(report, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
    print(f"FULL_REPORT={args.json_out}")
    print_compact(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
