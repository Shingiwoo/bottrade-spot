#!/usr/bin/env python3
from __future__ import annotations

"""SPOT V4 RC2 fast-entry candidate replay V1.

Research-only replay over the already frozen RC1 paper cohort.

The purpose is deliberately narrow:

* preserve the existing RC1 TP1_FIRST path as the standard control;
* bind a faster execution candidate to the latest *raw structural trigger* that
  existed before the RC1 READY timestamp;
* test 4-bar rising EMA13 acceptance on 1m and 3m only inside bounded windows
  after that same trigger;
* recompute the existing Spot room / support / stop / risk / SMC / anti-chase
  geometry at the earlier timestamp through the existing point-in-time V4
  research evaluator;
* compare the ex-ante fast policy with the frozen RC1 outcome without selecting
  candidates using future TP/SL evidence.

This replay does NOT mutate the active RC1 runtime, does NOT create canonical
READY, does NOT send Telegram, and does NOT enable live orders.  Historical
order-book / executed-flow evidence is not invented.  Market Intelligence can
be added only from timestamped forward evidence in a later successor review.
"""

import argparse
from collections import Counter
from datetime import UTC, datetime, timedelta
import importlib.util
import json
import math
from pathlib import Path
import sys
from typing import Any, Iterable, Mapping, Optional

import pandas as pd

MODEL = "SPOT_V4_RC2_FAST_ENTRY_REPLAY_V1"
SCHEMA_VERSION = "1.0.1"
EXECUTION_EFFECT = "NONE"
STRATEGY_CHANGE = "NO"
COHORT_RESET = "NO"
LIVE_ORDER_CHANGE = "NO"
PRODUCTION_GATE_CHANGE = "NO"

DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_GIT_ROOT = Path("/home/bottrade-spot-sync")
DEFAULT_V1_REPORT = Path("/mnt/spot/ext/replay/spot_v4_entry_timing_forensic_v1.json")
DEFAULT_OUTPUT = Path("/mnt/spot/ext/replay/spot_v4_rc2_fast_entry_replay_v1.json")
DEFAULT_STRUCTURE_LOOKBACK_HOURS = 4.0
DEFAULT_REPLAY_HORIZON_HOURS = 48.0

POLICIES: dict[str, dict[str, Any]] = {
    "FAST_1M_HOLD4_W15": {
        "timeframe": "1m",
        "hold_bars": 4,
        "max_after_trigger_minutes": 15,
    },
    "FAST_3M_HOLD4_W30": {
        "timeframe": "3m",
        "hold_bars": 4,
        "max_after_trigger_minutes": 30,
    },
}
COMBINED_POLICY = "FAST_EARLIEST_1M3M"

KEEP_RC1_WINNER_PATH = "KEEP_RC1_WINNER_PATH"
REPAIR_LATE_OR_TIGHT_EXECUTION = "REPAIR_LATE_OR_TIGHT_EXECUTION"


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"DEPENDENCY_LOAD_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


SCRIPT_DIR = Path(__file__).resolve().parent
V1 = _load(SCRIPT_DIR / "spot_v4_entry_timing_forensic_v1.py", "spot_v4_entry_timing_forensic_v1_dep_rc2")
REPLAY = _load(
    SCRIPT_DIR / "spot_v4_armed_miss_generation_rearm_replay_v1.py",
    "spot_v4_generation_replay_dep_rc2_fast_entry",
)


def ts(value: Any) -> Optional[datetime]:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    try:
        stamp = pd.Timestamp(value)
    except Exception:
        return None
    if pd.isna(stamp):
        return None
    stamp = stamp.tz_localize("UTC") if stamp.tzinfo is None else stamp.tz_convert("UTC")
    return stamp.to_pydatetime()


def fnum(value: Any) -> Optional[float]:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def amap(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def alist(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def parse_outcome(settlement: Mapping[str, Any]) -> str:
    canonical = amap(settlement.get("canonical_resolution"))
    return str(canonical.get("state") or settlement.get("state") or "NO_SETTLEMENT")


def latest_structural_generation_before(
    detections: Iterable[Mapping[str, Any]],
    *,
    ready_at: Any,
    max_age_hours: float,
) -> Optional[dict[str, Any]]:
    """Select latest raw structural generation using timestamp only.

    A usable fast-path anchor must already contain confirmed higher-low evidence.
    The legacy 5m/15m EMA acceptance itself is deliberately not required here,
    because that is the timing component being tested. Future outcome is never
    an input.
    """
    ready = ts(ready_at)
    if ready is None:
        return None
    lower = ready - timedelta(hours=max(0.25, float(max_age_hours)))
    candidates: list[tuple[datetime, dict[str, Any]]] = []
    for raw in detections:
        stamp = ts(raw.get("trigger_at"))
        higher_low = amap(raw.get("higher_low"))
        structural_pullback = bool(higher_low and (higher_low.get("higher_low") or higher_low.get("price")))
        if stamp is None or stamp > ready or stamp < lower or not structural_pullback:
            continue
        candidates.append((stamp, dict(raw)))
    if not candidates:
        return None
    candidates.sort(key=lambda item: item[0])
    return candidates[-1][1]


def policy_window_end(*, trigger_at: Any, ready_at: Any, max_after_trigger_minutes: int) -> Optional[datetime]:
    trigger, ready = ts(trigger_at), ts(ready_at)
    if trigger is None or ready is None or trigger > ready:
        return None
    return min(ready, trigger + timedelta(minutes=max(1, int(max_after_trigger_minutes))))


def fast_acceptance_probe(
    frame: Any,
    *,
    trigger_at: Any,
    ready_at: Any,
    breakout_level: Any,
    hold_bars: int,
    max_after_trigger_minutes: int,
) -> Optional[dict[str, Any]]:
    """Find earliest rising EMA13 hold tied to the same structural trigger."""
    trigger = ts(trigger_at)
    end = policy_window_end(
        trigger_at=trigger_at,
        ready_at=ready_at,
        max_after_trigger_minutes=max_after_trigger_minutes,
    )
    if trigger is None or end is None:
        return None
    hold = V1.first_ema13_hold4(
        frame,
        start_at=trigger,
        end_at=end,
        min_bars=max(1, int(hold_bars)),
    )
    if not hold:
        return None
    close = fnum(hold.get("close"))
    breakout = fnum(breakout_level)
    breakout_accepted = bool(close is not None and (breakout is None or close + 1e-12 >= breakout))
    return {
        **dict(hold),
        "trigger_at": trigger.isoformat(),
        "window_end": end.isoformat(),
        "max_after_trigger_minutes": int(max_after_trigger_minutes),
        "breakout_level": breakout,
        "breakout_accepted": breakout_accepted,
        "fresh_to_same_trigger": True,
    }


def _closed(frame: Any, at: datetime):
    return REPLAY.v6._closed(frame, at, tail=220)


def build_fast_generation(
    *,
    original: Mapping[str, Any],
    acceptance: Mapping[str, Any],
    full_frames: Mapping[str, Any],
    config: Mapping[str, Any],
    policy_name: str,
) -> dict[str, Any]:
    """Create a candidate generation without reusing the old 5m/15m hold gate."""
    accepted_at = ts(acceptance.get("accepted_at"))
    entry = fnum(acceptance.get("close"))
    breakout = fnum(original.get("breakout_level"))
    if accepted_at is None or entry is None:
        return {**dict(original), "trigger_valid": False, "fast_candidate_error": "ACCEPTANCE_INVALID"}

    hist5 = _closed(full_frames.get("5m"), accepted_at)
    volume_lookback = int(config.get("PRE_PUMP_TRIGGER_VOLUME_LOOKBACK", 8))
    volume_min = float(config.get("PRE_PUMP_TRIGGER_VOLUME_ACCEL_MIN", 1.05))
    chase_limit = float(config.get("PRE_PUMP_MAX_CHASE_FROM_TRIGGER_PCT", 2.5))
    volume_accel = REPLAY.v6._volume_acceleration(hist5, volume_lookback)
    chase = (entry / breakout - 1.0) * 100.0 if breakout and breakout > 0 else None
    original_hl = amap(original.get("higher_low"))
    structural_pullback = bool(original_hl and (original_hl.get("higher_low") or original_hl.get("price")))
    breakout_accepted = bool(acceptance.get("breakout_accepted"))
    chase_valid = bool(chase is not None and chase <= chase_limit + 1e-9)
    volume_valid = bool(volume_accel is not None and volume_accel + 1e-12 >= volume_min)

    trigger_valid = bool(
        structural_pullback
        and breakout_accepted
        and chase_valid
        and volume_valid
    )

    out = dict(original)
    out.update(
        {
            "trigger_at": accepted_at.isoformat(),
            "entry_reference": round(entry, 12),
            "local_chase_pct": round(chase, 6) if chase is not None else None,
            "local_chase_limit_pct": chase_limit,
            "volume_accel": round(volume_accel, 6) if volume_accel is not None else None,
            "volume_accel_min": volume_min,
            "structure_valid": structural_pullback,
            "trigger_valid": trigger_valid,
            "fast_policy": policy_name,
            "fast_acceptance": dict(acceptance),
            "fast_gate_components": {
                "structural_pullback": structural_pullback,
                "breakout_accepted": breakout_accepted,
                "chase_valid": chase_valid,
                "volume_acceleration_valid": volume_valid,
            },
            # Explicitly avoid pretending the legacy 5m/15m hold is satisfied.
            "ema13_5m_hold": False,
            "ema13_15m_acceptance": False,
        }
    )
    return out


def compact_plan(evaluated: Mapping[str, Any]) -> dict[str, Any]:
    plan = amap(evaluated.get("research_plan"))
    selected = amap(amap(evaluated.get("execution_support")).get("selected"))
    snr = amap(evaluated.get("support_resistance"))
    smc = amap(evaluated.get("smc"))
    direction = amap(smc.get("ready_direction_gate"))
    ordered = amap(evaluated.get("ordered_tp1_replay"))
    return {
        "qualified": bool(evaluated.get("strategy_ready_executable_shadow")),
        "entry_reference": fnum(plan.get("entry_reference") or evaluated.get("entry_reference")),
        "entry_zone": plan.get("entry_zone"),
        "invalid_below": fnum(plan.get("invalid_below") or selected.get("invalid_below")),
        "tp1": fnum(plan.get("tp1")),
        "risk_pct": fnum(plan.get("risk_pct") or selected.get("risk_pct")),
        "rr_tp1": fnum(plan.get("rr_tp1") or plan.get("reward_risk")),
        "plan_state": plan.get("state"),
        "support_source": selected.get("source"),
        "support_timeframe": selected.get("timeframe"),
        "support_maturity_pass": selected.get("maturity_pass"),
        "room_gate_pass": snr.get("room_gate_pass"),
        "room_pct": snr.get("nearest_resistance_room_pct"),
        "minimum_room_pct": snr.get("minimum_room_pct"),
        "smc_direction_pass": direction.get("passed"),
        "canonical_outcome": ordered.get("state") or "NO_REPLAY",
        "outcome_event_at": ordered.get("event_at"),
        "full_live_book_executability_exact": False,
    }


def evaluate_policy_candidate(
    *,
    symbol: str,
    policy_name: str,
    policy: Mapping[str, Any],
    original: Mapping[str, Any],
    ready_at: datetime,
    full_frames: Mapping[str, Any],
    fast_frame: Any,
    client: Any,
    config: Mapping[str, Any],
    replay_horizon_hours: float,
    calc_atr: Any,
    calc_ema_stack: Any,
    detect_hhll: Any,
    extract_smc_confluence: Any,
    extract_support_resistance: Any,
) -> dict[str, Any]:
    acceptance = fast_acceptance_probe(
        fast_frame,
        trigger_at=original.get("trigger_at"),
        ready_at=ready_at,
        breakout_level=original.get("breakout_level"),
        hold_bars=int(policy.get("hold_bars") or 4),
        max_after_trigger_minutes=int(policy.get("max_after_trigger_minutes") or 15),
    )
    if acceptance is None:
        return {
            "policy": policy_name,
            "candidate_found": False,
            "qualified": False,
            "candidate_selection_uses_outcome": False,
            "reason": "NO_FRESH_EMA13_HOLD4_IN_POLICY_WINDOW",
        }

    generation = build_fast_generation(
        original=original,
        acceptance=acceptance,
        full_frames=full_frames,
        config=config,
        policy_name=policy_name,
    )
    evaluated = REPLAY.r4.evaluate_generation(
        baseline={"symbol": symbol},
        generation=generation,
        full_frames=full_frames,
        client=client,
        config=config,
        calc_atr=calc_atr,
        calc_ema_stack=calc_ema_stack,
        detect_hhll=detect_hhll,
        extract_smc_confluence=extract_smc_confluence,
        extract_support_resistance=extract_support_resistance,
        replay_horizon_hours=max(1.0, float(replay_horizon_hours)),
    )
    plan = compact_plan(evaluated)
    candidate_at = ts(acceptance.get("accepted_at"))
    return {
        "policy": policy_name,
        "candidate_found": True,
        "qualified": bool(plan.get("qualified")),
        "candidate_at": candidate_at.isoformat() if candidate_at else None,
        "structural_trigger_at": ts(original.get("trigger_at")).isoformat() if ts(original.get("trigger_at")) else None,
        "lead_vs_rc1_ready_minutes": (
            round((ready_at - candidate_at).total_seconds() / 60.0, 6) if candidate_at else None
        ),
        "fast_acceptance": acceptance,
        "fast_gate_components": generation.get("fast_gate_components"),
        "plan": plan,
        "candidate_selection_uses_outcome": False,
        "historical_microstructure_exact": False,
    }


def choose_earliest_qualified(candidates: Iterable[Mapping[str, Any]]) -> Optional[dict[str, Any]]:
    """Choose by candidate timestamp only; never by TP/SL outcome."""
    rows: list[tuple[datetime, dict[str, Any]]] = []
    for raw in candidates:
        if not bool(raw.get("qualified")):
            continue
        stamp = ts(raw.get("candidate_at"))
        if stamp is None:
            continue
        rows.append((stamp, dict(raw)))
    if not rows:
        return None
    rows.sort(key=lambda item: item[0])
    chosen = rows[0][1]
    chosen["combined_selected"] = True
    chosen["combined_selection_rule"] = "EARLIEST_QUALIFIED_TIMESTAMP_NO_OUTCOME_SELECTION"
    return chosen


def summarize_policy(rows: list[Mapping[str, Any]], policy_name: str) -> dict[str, Any]:
    outcomes = Counter()
    candidate_found = 0
    qualified = 0
    baseline_winners = 0
    winner_takeovers = 0
    winner_regression_stop = 0
    winner_fast_tp1 = 0
    repair_controls = 0
    repair_takeovers = 0
    repair_converted_tp1 = 0

    for row in rows:
        baseline = amap(row.get("baseline"))
        baseline_outcome = str(baseline.get("canonical_outcome") or "")
        classification = str(row.get("v1_classification") or "")
        if policy_name == COMBINED_POLICY:
            candidate = amap(row.get("combined_fast_candidate"))
        else:
            candidate = amap(amap(row.get("fast_candidates")).get(policy_name))

        if candidate.get("candidate_found"):
            candidate_found += 1
        if candidate.get("qualified"):
            qualified += 1
            fast_outcome = str(amap(candidate.get("plan")).get("canonical_outcome") or "NO_REPLAY")
            outcomes[fast_outcome] += 1
        else:
            fast_outcome = "NO_TAKEOVER"

        if baseline_outcome == "TP1_FIRST":
            baseline_winners += 1
            if candidate.get("qualified"):
                winner_takeovers += 1
                if fast_outcome == "STOP_FIRST":
                    winner_regression_stop += 1
                if fast_outcome == "TP1_FIRST":
                    winner_fast_tp1 += 1

        if classification == REPAIR_LATE_OR_TIGHT_EXECUTION:
            repair_controls += 1
            if candidate.get("qualified"):
                repair_takeovers += 1
                if fast_outcome == "TP1_FIRST":
                    repair_converted_tp1 += 1

    if winner_regression_stop > 0:
        verdict = "REJECT_FAST_POLICY_WINNER_REGRESSION"
    elif repair_converted_tp1 > 0:
        verdict = "PROMISING_REPAIR_WITHOUT_OBSERVED_WINNER_STOP_REGRESSION"
    elif qualified == 0:
        verdict = "NO_QUALIFIED_FAST_CANDIDATES"
    else:
        verdict = "INSUFFICIENT_REPAIR_EVIDENCE"

    return {
        "policy": policy_name,
        "candidate_found_count": candidate_found,
        "qualified_count": qualified,
        "fast_outcome_counts": dict(sorted(outcomes.items())),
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


def build_report(
    *,
    git_root: Path,
    runtime_root: Path,
    v1_report_path: Path,
    as_of: datetime,
    symbols: set[str] | None,
    structure_lookback_hours: float,
    replay_horizon_hours: float,
) -> dict[str, Any]:
    git_root = git_root.resolve()
    runtime_root = runtime_root.resolve()
    v1_report_path = v1_report_path.resolve()
    root = str(git_root)
    if root not in sys.path:
        sys.path.insert(0, root)

    from screener_v33.indicators import calc_atr, calc_ema_stack, detect_hhll  # type: ignore
    from screener_v33.smc import extract_smc_confluence  # type: ignore
    from screener_v33.support_resistance import extract_support_resistance  # type: ignore

    frozen = V1.load_frozen(runtime_root)
    settlements = V1.load_settlement_map(runtime_root)
    if not v1_report_path.is_file():
        raise RuntimeError(f"V1_FORENSIC_REPORT_REQUIRED:{v1_report_path}")
    v1_report = V1._read_json(v1_report_path, None)
    if not isinstance(v1_report, Mapping) or str(v1_report.get("model") or "") != "SPOT_V4_ENTRY_TIMING_FORENSIC_V1":
        raise RuntimeError(f"V1_FORENSIC_REPORT_INVALID:{v1_report_path}")
    v1_class_by_snapshot = {
        str(row.get("snapshot_id") or ""): str(amap(row.get("classification")).get("classification") or "")
        for row in alist(v1_report.get("rows"))
        if isinstance(row, Mapping)
    }
    if symbols:
        frozen = [row for row in frozen if str(row.get("symbol") or "").upper() in symbols]
    if not frozen:
        raise RuntimeError(f"FROZEN_COHORT_EMPTY:{runtime_root}")

    core = REPLAY.v6.v5.v4._load_core(git_root)
    client = core["BinancePublicClient"]()
    config = core["CONFIG"]
    rows: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []

    for snapshot in frozen:
        sid = str(snapshot.get("snapshot_id") or "")
        symbol = str(snapshot.get("symbol") or "").upper()
        ready_at = ts(snapshot.get("trigger_at"))
        settlement = settlements.get(sid, {})
        if not symbol or ready_at is None:
            errors.append({"snapshot_id": sid, "symbol": symbol, "error": "IDENTITY_OR_READY_AT_INVALID"})
            continue

        scan_start = ready_at - timedelta(hours=max(0.25, float(structure_lookback_hours)))
        replay_end = min(as_of, ready_at + timedelta(hours=max(1.0, float(replay_horizon_hours))))
        try:
            full_frames, frame_errors = REPLAY.v6._fetch_frames(client, symbol, scan_start, replay_end)
            errors.extend(frame_errors)
            detections = REPLAY.r2.detect_generation_triggers_full_horizon(
                full_frames.get("5m"),
                full_frames.get("15m"),
                start_at=scan_start,
                config=config,
                max_generations=12,
            )
            original = latest_structural_generation_before(
                detections,
                ready_at=ready_at,
                max_age_hours=structure_lookback_hours,
            )
            baseline_outcome = parse_outcome(settlement)
            baseline = {
                "ready_at": ready_at.isoformat(),
                "entry_reference": fnum(snapshot.get("entry_reference")),
                "invalid_below": fnum(snapshot.get("invalid_below")),
                "canonical_tp1": fnum(snapshot.get("canonical_tp1")),
                "canonical_outcome": baseline_outcome,
            }
            row: dict[str, Any] = {
                "symbol": symbol,
                "signal_id": snapshot.get("signal_id"),
                "snapshot_id": sid,
                "generation_id": snapshot.get("generation_id"),
                "v1_classification": v1_class_by_snapshot.get(sid),
                "baseline": baseline,
                "raw_generation_count": len(detections),
                "selected_structural_generation": None,
                "fast_candidates": {},
                "combined_fast_candidate": None,
            }
            if original is None:
                row["structural_selection_error"] = "NO_USABLE_HIGHER_LOW_RAW_TRIGGER_BEFORE_RC1_READY"
                rows.append(row)
                continue

            row["selected_structural_generation"] = {
                "trigger_at": original.get("trigger_at"),
                "breakout_level": original.get("breakout_level"),
                "higher_low": original.get("higher_low"),
                "selection_rule": "LATEST_RAW_TRIGGER_WITH_HIGHER_LOW_BEFORE_RC1_READY_NO_OUTCOME_SELECTION",
            }

            fast_frames: dict[str, Any] = {}
            trigger_at = ts(original.get("trigger_at")) or scan_start
            fetch_start = trigger_at - timedelta(minutes=30)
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

            candidates: list[dict[str, Any]] = []
            for policy_name, spec in POLICIES.items():
                candidate = evaluate_policy_candidate(
                    symbol=symbol,
                    policy_name=policy_name,
                    policy=spec,
                    original=original,
                    ready_at=ready_at,
                    full_frames=full_frames,
                    fast_frame=fast_frames.get(str(spec["timeframe"])),
                    client=client,
                    config=config,
                    replay_horizon_hours=replay_horizon_hours,
                    calc_atr=calc_atr,
                    calc_ema_stack=calc_ema_stack,
                    detect_hhll=detect_hhll,
                    extract_smc_confluence=extract_smc_confluence,
                    extract_support_resistance=extract_support_resistance,
                )
                row["fast_candidates"][policy_name] = candidate
                candidates.append(candidate)

            row["combined_fast_candidate"] = choose_earliest_qualified(candidates)
            rows.append(row)
            full_frames.clear()
            REPLAY.v6.v5._clear_client_kline_cache(client)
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
        "as_of": as_of.isoformat(),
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
            "policies": POLICIES,
            "combined_policy": COMBINED_POLICY,
        },
        "methodology": {
            "structural_generation_selection": "LATEST_RAW_TRIGGER_WITH_HIGHER_LOW_BEFORE_RC1_READY_NO_OUTCOME_SELECTION",
            "fast_candidate_selection": "EARLIEST_EMA13_HOLD4_INSIDE_SAME_TRIGGER_BOUNDED_WINDOW",
            "combined_selection": "EARLIEST_QUALIFIED_TIMESTAMP_NO_OUTCOME_SELECTION",
            "safety_recompute": "EXISTING_POINT_IN_TIME_SPOT_SNR_SUPPORT_STOP_RISK_SMC_ANTI_CHASE_RESEARCH_EVALUATOR",
            "legacy_5m_15m_hold_required_for_fast_candidate": False,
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
            "fast_policy_must_not_be_promoted_if_it_creates_observed_winner_stop_regression": True,
            "repair_controls_should_improve_without_outcome_based_selection": True,
            "direction_failure_gate_is_separate_from_fast_timing": True,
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
        print(f"  CANDIDATE_FOUND_COUNT={summary.get('candidate_found_count', 0)}")
        print(f"  QUALIFIED_COUNT={summary.get('qualified_count', 0)}")
        print("  FAST_OUTCOME_COUNTS=" + json.dumps(summary.get("fast_outcome_counts") or {}, sort_keys=True))
        print(f"  WINNER_TAKEOVER_COUNT={summary.get('winner_takeover_count', 0)}")
        print(f"  WINNER_REGRESSION_STOP_COUNT={summary.get('winner_regression_stop_count', 0)}")
        print(f"  REPAIR_CONTROL_COUNT={summary.get('repair_control_count', 0)}")
        print(f"  REPAIR_CONVERTED_TO_TP1_COUNT={summary.get('repair_converted_to_tp1_count', 0)}")
        print(f"  RESEARCH_VERDICT={summary.get('research_verdict')}")
    print(f"FRAME_OR_SYMBOL_ERROR_COUNT={report.get('frame_or_symbol_error_count', 0)}")
    print("STRATEGY_CHANGE=NO")
    print("COHORT_RESET=NO")
    print("LIVE_ORDER_CHANGE=NO")
    print("PRODUCTION_GATE_CHANGE=NO")


def main() -> int:
    parser = argparse.ArgumentParser(description="Replay bounded 1m/3m fast-entry candidates against frozen RC1 READY controls")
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
