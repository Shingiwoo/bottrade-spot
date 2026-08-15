#!/usr/bin/env python3
from __future__ import annotations

"""SPOT V4 RC2 multi-generation fast-entry replay V2.

Research-only successor replay over the immutable RC1 paper cohort.

V1 proved that selecting only the latest structural generation before RC1 READY
was too narrow for the two known execution-repair controls.  V2 therefore:

* keeps every mature raw structural generation inside a bounded pre-READY window;
* evaluates the same bounded 1m/3m EMA13 hold-4 policies against each generation;
* requires the generation's higher-low confirmation to exist before the fast
  candidate timestamp;
* recomputes the existing point-in-time Spot support / stop / risk / room / SMC /
  anti-chase geometry through the V1 evaluator;
* selects the earliest qualified candidate by timestamp only, never by TP/SL
  outcome;
* preserves RC1 TP1_FIRST rows as hard regression controls and reports any
  winner that would regress to STOP_FIRST.

Nothing in this script mutates RC1, emits canonical READY, changes Telegram,
changes the paper executor, or enables live orders.  Historical Market
Intelligence book/flow evidence is not reconstructed from OHLCV.
"""

import argparse
from collections import Counter
from datetime import UTC, datetime, timedelta
import importlib.util
import json
from pathlib import Path
import sys
from typing import Any, Iterable, Mapping, Optional


MODEL = "SPOT_V4_RC2_MULTI_GENERATION_FAST_ENTRY_REPLAY_V2"
SCHEMA_VERSION = "2.0.0"
EXECUTION_EFFECT = "NONE"
STRATEGY_CHANGE = "NO"
COHORT_RESET = "NO"
LIVE_ORDER_CHANGE = "NO"
PRODUCTION_GATE_CHANGE = "NO"

DEFAULT_GIT_ROOT = Path("/home/bottrade-spot-sync")
DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_V1_REPORT = Path("/mnt/spot/ext/replay/spot_v4_entry_timing_forensic_v1.json")
DEFAULT_OUTPUT = Path("/mnt/spot/ext/replay/spot_v4_rc2_multi_generation_fast_entry_replay_v2.json")
DEFAULT_STRUCTURE_LOOKBACK_HOURS = 4.0
DEFAULT_REPLAY_HORIZON_HOURS = 48.0
MAX_GENERATIONS = 12

KEEP_RC1_WINNER_PATH = "KEEP_RC1_WINNER_PATH"
REPAIR_LATE_OR_TIGHT_EXECUTION = "REPAIR_LATE_OR_TIGHT_EXECUTION"
COMBINED_POLICY = "FAST_MULTI_GEN_EARLIEST_1M3M"


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"DEPENDENCY_LOAD_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


SCRIPT_DIR = Path(__file__).resolve().parent
V1 = _load(
    SCRIPT_DIR / "spot_v4_rc2_fast_entry_replay_v1.py",
    "spot_v4_rc2_fast_entry_replay_v1_dep_multi_v2",
)
POLICIES = dict(V1.POLICIES)


def ts(value: Any):
    return V1.ts(value)


def fnum(value: Any):
    return V1.fnum(value)


def amap(value: Any) -> Mapping[str, Any]:
    return V1.amap(value)


def alist(value: Any) -> list[Any]:
    return V1.alist(value)


def mature_structural_generations_before(
    detections: Iterable[Mapping[str, Any]],
    *,
    ready_at: Any,
    max_age_hours: float,
) -> list[dict[str, Any]]:
    """Return every mature structural generation in chronological order.

    Eligibility is strictly point-in-time: trigger and confirmed higher-low must
    exist no later than the frozen RC1 READY timestamp.  No outcome field is
    inspected here.
    """
    ready = ts(ready_at)
    if ready is None:
        return []
    lower = ready - timedelta(hours=max(0.25, float(max_age_hours)))
    rows: list[tuple[Any, dict[str, Any]]] = []
    for raw in detections:
        trigger = ts(raw.get("trigger_at"))
        if trigger is None or trigger < lower or trigger > ready:
            continue
        hl = amap(raw.get("higher_low"))
        confirmed = ts(hl.get("confirmed_at"))
        price = fnum(hl.get("price"))
        if not bool(hl.get("higher_low")) or price is None or confirmed is None:
            continue
        if confirmed > trigger or confirmed > ready:
            continue
        row = dict(raw)
        row["v2_generation_maturity"] = {
            "higher_low_confirmed_at": confirmed.isoformat(),
            "higher_low_confirmed_before_trigger": True,
            "point_in_time": True,
        }
        rows.append((trigger, row))
    rows.sort(key=lambda item: item[0])
    return [row for _, row in rows]


def generation_identity(raw: Mapping[str, Any], ordinal: int) -> str:
    trigger = str(raw.get("trigger_at") or "")
    breakout = str(raw.get("breakout_level") or "")
    return f"G{ordinal}:{trigger}:{breakout}"


def apply_pre_entry_generation_gate(
    candidate: Mapping[str, Any],
    *,
    generation: Mapping[str, Any],
) -> dict[str, Any]:
    """Fail closed if the higher-low was not known by the candidate timestamp."""
    out = dict(candidate)
    if not bool(out.get("candidate_found")):
        out["pre_entry_generation_gate"] = {
            "passed": False,
            "reason": "NO_CANDIDATE",
        }
        return out

    candidate_at = ts(out.get("candidate_at"))
    hl = amap(generation.get("higher_low"))
    confirmed = ts(hl.get("confirmed_at"))
    trigger = ts(generation.get("trigger_at"))
    passed = bool(
        candidate_at is not None
        and confirmed is not None
        and trigger is not None
        and confirmed <= trigger <= candidate_at
    )
    out["pre_entry_generation_gate"] = {
        "passed": passed,
        "higher_low_confirmed_at": confirmed.isoformat() if confirmed else None,
        "trigger_at": trigger.isoformat() if trigger else None,
        "candidate_at": candidate_at.isoformat() if candidate_at else None,
        "reason": "PASS" if passed else "HIGHER_LOW_NOT_CONFIRMED_BEFORE_FAST_CANDIDATE",
    }
    if not passed:
        out["qualified"] = False
        out["qualification_rejected_by_v2"] = True
    return out


def annotate_candidate(
    candidate: Mapping[str, Any],
    *,
    generation: Mapping[str, Any],
    generation_ordinal: int,
    baseline_entry: Optional[float],
) -> dict[str, Any]:
    out = apply_pre_entry_generation_gate(candidate, generation=generation)
    plan = amap(out.get("plan"))
    fast_entry = fnum(plan.get("entry_reference"))
    improvement = None
    if baseline_entry is not None and fast_entry is not None and fast_entry > 0:
        improvement = round((baseline_entry / fast_entry - 1.0) * 100.0, 6)
    out.update(
        {
            "generation_ordinal": int(generation_ordinal),
            "generation_identity": generation_identity(generation, generation_ordinal),
            "generation_trigger_at": generation.get("trigger_at"),
            "generation_breakout_level": generation.get("breakout_level"),
            "generation_higher_low": dict(amap(generation.get("higher_low"))),
            "entry_improvement_vs_rc1_pct": improvement,
            "selection_uses_outcome": False,
        }
    )
    return out


def choose_earliest_qualified(candidates: Iterable[Mapping[str, Any]]) -> Optional[dict[str, Any]]:
    """Choose solely by candidate time with deterministic tie breaking."""
    rows: list[tuple[Any, int, str, dict[str, Any]]] = []
    for raw in candidates:
        if not bool(raw.get("qualified")):
            continue
        stamp = ts(raw.get("candidate_at"))
        if stamp is None:
            continue
        rows.append(
            (
                stamp,
                int(raw.get("generation_ordinal") or 0),
                str(raw.get("policy") or ""),
                dict(raw),
            )
        )
    if not rows:
        return None
    rows.sort(key=lambda item: (item[0], item[1], item[2]))
    chosen = rows[0][3]
    chosen["multi_generation_selected"] = True
    chosen["multi_generation_selection_rule"] = (
        "EARLIEST_QUALIFIED_TIMESTAMP_ACROSS_ALL_MATURE_GENERATIONS_NO_OUTCOME_SELECTION"
    )
    return chosen


def choose_policy_candidate(
    generation_rows: Iterable[Mapping[str, Any]],
    policy_name: str,
) -> Optional[dict[str, Any]]:
    candidates: list[Mapping[str, Any]] = []
    for gen in generation_rows:
        candidate = amap(amap(gen.get("fast_candidates")).get(policy_name))
        if candidate:
            candidates.append(candidate)
    return choose_earliest_qualified(candidates)


def selected_outcome(candidate: Mapping[str, Any] | None) -> str:
    if not candidate:
        return "NO_TAKEOVER"
    return str(amap(candidate.get("plan")).get("canonical_outcome") or "UNRESOLVED")


def summarize_policy(rows: list[Mapping[str, Any]], policy_name: str) -> dict[str, Any]:
    fast_outcomes = Counter()
    candidate_found_signals = 0
    qualified_signals = 0
    total_generation_candidates = 0
    total_generation_qualified = 0
    baseline_winners = 0
    winner_takeovers = 0
    winner_fast_tp1 = 0
    winner_regression_stop = 0
    repair_controls = 0
    repair_takeovers = 0
    repair_converted_tp1 = 0

    selected_key = "combined_fast_candidate" if policy_name == COMBINED_POLICY else None

    for row in rows:
        generation_rows = alist(row.get("structural_generations"))
        found_for_signal = False
        for gen in generation_rows:
            if policy_name == COMBINED_POLICY:
                items = list(amap(gen.get("fast_candidates")).values())
            else:
                items = [amap(amap(gen.get("fast_candidates")).get(policy_name))]
            for candidate in items:
                if not candidate:
                    continue
                if candidate.get("candidate_found"):
                    total_generation_candidates += 1
                    found_for_signal = True
                if candidate.get("qualified"):
                    total_generation_qualified += 1

        if found_for_signal:
            candidate_found_signals += 1

        if selected_key:
            selected = amap(row.get(selected_key))
        else:
            selected = amap(amap(row.get("selected_fast_by_policy")).get(policy_name))

        if selected:
            qualified_signals += 1
            outcome = selected_outcome(selected)
            fast_outcomes[outcome] += 1

        baseline_outcome = str(amap(row.get("baseline")).get("canonical_outcome") or "")
        classification = str(row.get("v1_classification") or "")
        if baseline_outcome == "TP1_FIRST":
            baseline_winners += 1
            if selected:
                winner_takeovers += 1
                outcome = selected_outcome(selected)
                if outcome == "TP1_FIRST":
                    winner_fast_tp1 += 1
                if outcome == "STOP_FIRST":
                    winner_regression_stop += 1

        if classification == REPAIR_LATE_OR_TIGHT_EXECUTION:
            repair_controls += 1
            if selected:
                repair_takeovers += 1
                if selected_outcome(selected) == "TP1_FIRST":
                    repair_converted_tp1 += 1

    if winner_regression_stop > 0:
        verdict = "REJECT_FAST_POLICY_WINNER_REGRESSION"
    elif repair_converted_tp1 > 0:
        verdict = "PROMISING_MULTI_GENERATION_REPAIR_WITHOUT_WINNER_STOP_REGRESSION"
    elif qualified_signals == 0:
        verdict = "NO_QUALIFIED_MULTI_GENERATION_FAST_CANDIDATES"
    else:
        verdict = "INSUFFICIENT_REPAIR_EVIDENCE"

    return {
        "policy": policy_name,
        "candidate_found_signal_count": candidate_found_signals,
        "qualified_signal_count": qualified_signals,
        "generation_candidate_found_count": total_generation_candidates,
        "generation_qualified_count": total_generation_qualified,
        "fast_outcome_counts": dict(sorted(fast_outcomes.items())),
        "baseline_winner_count": baseline_winners,
        "winner_takeover_count": winner_takeovers,
        "winner_fast_tp1_count": winner_fast_tp1,
        "winner_regression_stop_count": winner_regression_stop,
        "repair_control_count": repair_controls,
        "repair_takeover_count": repair_takeovers,
        "repair_converted_to_tp1_count": repair_converted_tp1,
        "research_verdict": verdict,
        "production_promotion_allowed": False,
    }


def _load_v1_classifications(path: Path) -> dict[str, str]:
    if not path.is_file():
        raise RuntimeError(f"V1_FORENSIC_REPORT_REQUIRED:{path}")
    payload = V1.V1._read_json(path, {})
    if str(payload.get("model") or "") != V1.V1.MODEL:
        raise RuntimeError(f"V1_FORENSIC_MODEL_MISMATCH:{payload.get('model')}")
    return {
        str(row.get("snapshot_id") or ""): str(amap(row.get("classification")).get("classification") or "")
        for row in alist(payload.get("rows"))
        if isinstance(row, Mapping) and row.get("snapshot_id")
    }


def build_report(
    *,
    git_root: Path,
    runtime_root: Path,
    v1_report_path: Path,
    as_of: Any,
    symbols: set[str] | None,
    structure_lookback_hours: float,
    replay_horizon_hours: float,
) -> dict[str, Any]:
    git_root = git_root.resolve()
    runtime_root = runtime_root.resolve()
    root = str(git_root)
    if root not in sys.path:
        sys.path.insert(0, root)

    from screener_v33.indicators import calc_atr, calc_ema_stack, detect_hhll  # type: ignore
    from screener_v33.smc import extract_smc_confluence  # type: ignore
    from screener_v33.support_resistance import extract_support_resistance  # type: ignore

    as_of_dt = ts(as_of)
    if as_of_dt is None:
        raise RuntimeError(f"AS_OF_INVALID:{as_of}")

    frozen = V1.V1.load_frozen(runtime_root)
    settlements = V1.V1.load_settlement_map(runtime_root)
    class_by_snapshot = _load_v1_classifications(v1_report_path)
    if symbols:
        frozen = [row for row in frozen if str(row.get("symbol") or "").upper() in symbols]
    if not frozen:
        raise RuntimeError(f"FROZEN_COHORT_EMPTY:{runtime_root}")

    core = V1.REPLAY.v6.v5.v4._load_core(git_root)
    client = core["BinancePublicClient"]()
    config = core["CONFIG"]

    rows: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []

    for snapshot in frozen:
        sid = str(snapshot.get("snapshot_id") or "")
        symbol = str(snapshot.get("symbol") or "").upper()
        ready_at = ts(snapshot.get("trigger_at"))
        if not symbol or ready_at is None:
            errors.append({"snapshot_id": sid, "symbol": symbol, "error": "IDENTITY_OR_READY_AT_INVALID"})
            continue

        scan_start = ready_at - timedelta(hours=max(0.25, float(structure_lookback_hours)))
        replay_end = min(as_of_dt, ready_at + timedelta(hours=max(1.0, float(replay_horizon_hours))))
        settlement = settlements.get(sid, {})
        baseline_entry = fnum(snapshot.get("entry_reference"))

        try:
            full_frames, frame_errors = V1.REPLAY.v6._fetch_frames(client, symbol, scan_start, replay_end)
            errors.extend(frame_errors)
            detections = V1.REPLAY.r2.detect_generation_triggers_full_horizon(
                full_frames.get("5m"),
                full_frames.get("15m"),
                start_at=scan_start,
                config=config,
                max_generations=MAX_GENERATIONS,
            )
            mature = mature_structural_generations_before(
                detections,
                ready_at=ready_at,
                max_age_hours=structure_lookback_hours,
            )

            row: dict[str, Any] = {
                "symbol": symbol,
                "signal_id": snapshot.get("signal_id"),
                "snapshot_id": sid,
                "generation_id": snapshot.get("generation_id"),
                "v1_classification": class_by_snapshot.get(sid),
                "baseline": {
                    "ready_at": ready_at.isoformat(),
                    "entry_reference": baseline_entry,
                    "invalid_below": fnum(snapshot.get("invalid_below")),
                    "canonical_tp1": fnum(snapshot.get("canonical_tp1")),
                    "canonical_outcome": V1.parse_outcome(settlement),
                },
                "raw_generation_count": len(detections),
                "mature_generation_count": len(mature),
                "structural_generations": [],
                "selected_fast_by_policy": {},
                "combined_fast_candidate": None,
            }

            if not mature:
                row["structural_selection_error"] = "NO_MATURE_STRUCTURAL_GENERATION_BEFORE_RC1_READY"
                rows.append(row)
                continue

            fast_frames: dict[str, Any] = {}
            earliest_trigger = min(ts(gen.get("trigger_at")) for gen in mature if ts(gen.get("trigger_at")) is not None)
            fetch_start = earliest_trigger - timedelta(minutes=30)
            for spec in POLICIES.values():
                tf = str(spec["timeframe"])
                if tf not in fast_frames:
                    fast_frames[tf] = client.get_klines_between_paginated(
                        symbol,
                        tf,
                        fetch_start,
                        ready_at,
                        max_rows=10000,
                    )

            all_candidates: list[dict[str, Any]] = []
            for ordinal, generation in enumerate(mature, start=1):
                gen_row = {
                    "generation_ordinal": ordinal,
                    "generation_identity": generation_identity(generation, ordinal),
                    "trigger_at": generation.get("trigger_at"),
                    "breakout_level": generation.get("breakout_level"),
                    "higher_low": dict(amap(generation.get("higher_low"))),
                    "maturity": dict(amap(generation.get("v2_generation_maturity"))),
                    "fast_candidates": {},
                }
                for policy_name, policy in POLICIES.items():
                    candidate = V1.evaluate_policy_candidate(
                        symbol=symbol,
                        policy_name=policy_name,
                        policy=policy,
                        original=generation,
                        ready_at=ready_at,
                        full_frames=full_frames,
                        fast_frame=fast_frames.get(str(policy["timeframe"])),
                        client=client,
                        config=config,
                        replay_horizon_hours=replay_horizon_hours,
                        calc_atr=calc_atr,
                        calc_ema_stack=calc_ema_stack,
                        detect_hhll=detect_hhll,
                        extract_smc_confluence=extract_smc_confluence,
                        extract_support_resistance=extract_support_resistance,
                    )
                    candidate = annotate_candidate(
                        candidate,
                        generation=generation,
                        generation_ordinal=ordinal,
                        baseline_entry=baseline_entry,
                    )
                    gen_row["fast_candidates"][policy_name] = candidate
                    all_candidates.append(candidate)
                row["structural_generations"].append(gen_row)

            for policy_name in POLICIES:
                row["selected_fast_by_policy"][policy_name] = choose_policy_candidate(
                    row["structural_generations"], policy_name
                )
            row["combined_fast_candidate"] = choose_earliest_qualified(all_candidates)
            rows.append(row)

            full_frames.clear()
            V1.REPLAY.v6.v5._clear_client_kline_cache(client)
        except Exception as exc:
            errors.append({"snapshot_id": sid, "symbol": symbol, "error": f"{type(exc).__name__}:{exc}"})

    baseline_outcomes = Counter(str(amap(row.get("baseline")).get("canonical_outcome") or "") for row in rows)
    policy_summaries = {
        name: summarize_policy(rows, name)
        for name in [*POLICIES.keys(), COMBINED_POLICY]
    }

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "generated_at": datetime.now(UTC).isoformat(),
        "as_of": as_of_dt.isoformat(),
        "read_only": True,
        "execution_effect": EXECUTION_EFFECT,
        "strategy_change": STRATEGY_CHANGE,
        "cohort_reset": COHORT_RESET,
        "live_order_change": LIVE_ORDER_CHANGE,
        "production_gate_change": PRODUCTION_GATE_CHANGE,
        "runtime_root": str(runtime_root),
        "source_git_root": str(git_root),
        "v1_forensic_report": str(v1_report_path),
        "parameters": {
            "structure_lookback_hours": float(structure_lookback_hours),
            "replay_horizon_hours": float(replay_horizon_hours),
            "max_generations": MAX_GENERATIONS,
            "policies": POLICIES,
            "combined_policy": COMBINED_POLICY,
        },
        "methodology": {
            "generation_scope": "ALL_MATURE_RAW_STRUCTURAL_GENERATIONS_BEFORE_RC1_READY",
            "generation_order": "CHRONOLOGICAL",
            "higher_low_confirmation_required_before_trigger": True,
            "fast_acceptance": "BOUNDED_1M_OR_3M_EMA13_HOLD4_AFTER_SAME_GENERATION_TRIGGER",
            "candidate_selection": "EARLIEST_QUALIFIED_TIMESTAMP_ACROSS_GENERATIONS_NO_OUTCOME_SELECTION",
            "safety_recompute": "EXISTING_POINT_IN_TIME_SPOT_SNR_SUPPORT_STOP_RISK_SMC_ANTI_CHASE_RESEARCH_EVALUATOR",
            "historical_market_intelligence_exact": False,
            "outcome_used_for_candidate_selection": False,
        },
        "baseline": {
            "frozen_count": len(frozen),
            "audited_count": len(rows),
            "outcome_counts": dict(sorted(baseline_outcomes.items())),
        },
        "policy_summaries": policy_summaries,
        "rows": rows,
        "errors": errors,
        "frame_or_symbol_error_count": len(errors),
        "promotion_contract": {
            "preserve_existing_rc1_winner_path": True,
            "winner_stop_regression_rejects_policy": True,
            "repair_controls_must_improve_ex_ante": True,
            "wrong_direction_rejection_remains_separate": True,
            "room_minimum_unchanged": True,
            "risk_cap_unchanged": True,
            "smc_direction_gate_unchanged": True,
            "anti_chase_unchanged": True,
            "volume_confirmation_not_globally_relaxed": True,
            "market_intelligence_requires_forward_timestamped_evidence": True,
            "canonical_ready_changed": False,
            "paper_executor_changed": False,
            "telegram_changed": False,
            "live_order_enabled": False,
        },
    }


def print_compact(report: Mapping[str, Any]) -> None:
    baseline = amap(report.get("baseline"))
    print(MODEL)
    print("READ_ONLY=TRUE")
    print(f"V1_FORENSIC_REPORT={report.get('v1_forensic_report')}")
    print(f"FROZEN_COUNT={baseline.get('frozen_count', 0)}")
    print(f"AUDITED_COUNT={baseline.get('audited_count', 0)}")
    print("BASELINE_OUTCOME_COUNTS=" + json.dumps(baseline.get("outcome_counts") or {}, sort_keys=True))
    for name, summary in amap(report.get("policy_summaries")).items():
        print(f"POLICY={name}")
        print(f"  CANDIDATE_FOUND_SIGNAL_COUNT={summary.get('candidate_found_signal_count', 0)}")
        print(f"  QUALIFIED_SIGNAL_COUNT={summary.get('qualified_signal_count', 0)}")
        print(f"  GENERATION_CANDIDATE_FOUND_COUNT={summary.get('generation_candidate_found_count', 0)}")
        print(f"  GENERATION_QUALIFIED_COUNT={summary.get('generation_qualified_count', 0)}")
        print("  FAST_OUTCOME_COUNTS=" + json.dumps(summary.get("fast_outcome_counts") or {}, sort_keys=True))
        print(f"  WINNER_TAKEOVER_COUNT={summary.get('winner_takeover_count', 0)}")
        print(f"  WINNER_REGRESSION_STOP_COUNT={summary.get('winner_regression_stop_count', 0)}")
        print(f"  REPAIR_CONTROL_COUNT={summary.get('repair_control_count', 0)}")
        print(f"  REPAIR_TAKEOVER_COUNT={summary.get('repair_takeover_count', 0)}")
        print(f"  REPAIR_CONVERTED_TO_TP1_COUNT={summary.get('repair_converted_to_tp1_count', 0)}")
        print(f"  RESEARCH_VERDICT={summary.get('research_verdict')}")
    print(f"FRAME_OR_SYMBOL_ERROR_COUNT={report.get('frame_or_symbol_error_count', 0)}")
    print("STRATEGY_CHANGE=NO")
    print("COHORT_RESET=NO")
    print("LIVE_ORDER_CHANGE=NO")
    print("PRODUCTION_GATE_CHANGE=NO")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Replay all mature pre-READY structural generations with bounded 1m/3m fast-entry policies"
    )
    parser.add_argument("--git-root", type=Path, default=DEFAULT_GIT_ROOT)
    parser.add_argument("--runtime-root", type=Path, default=DEFAULT_RUNTIME_ROOT)
    parser.add_argument("--v1-report", type=Path, default=DEFAULT_V1_REPORT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--as-of", default="")
    parser.add_argument("--symbols", default="")
    parser.add_argument("--structure-lookback-hours", type=float, default=DEFAULT_STRUCTURE_LOOKBACK_HOURS)
    parser.add_argument("--replay-horizon-hours", type=float, default=DEFAULT_REPLAY_HORIZON_HOURS)
    args = parser.parse_args()

    as_of = ts(args.as_of) if args.as_of else datetime.now(UTC)
    if as_of is None:
        raise RuntimeError(f"AS_OF_INVALID:{args.as_of}")
    symbols = {item.strip().upper() for item in str(args.symbols).split(",") if item.strip()} or None
    report = build_report(
        git_root=args.git_root,
        runtime_root=args.runtime_root,
        v1_report_path=args.v1_report,
        as_of=as_of,
        symbols=symbols,
        structure_lookback_hours=max(0.25, float(args.structure_lookback_hours)),
        replay_horizon_hours=max(1.0, float(args.replay_horizon_hours)),
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True, default=str) + "\n",
        encoding="utf-8",
    )
    print_compact(report)
    print(f"FULL_REPORT={args.output}")
    return 0 if int(report.get("frame_or_symbol_error_count") or 0) == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
