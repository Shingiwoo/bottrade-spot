#!/usr/bin/env python3
from __future__ import annotations

"""SPOT V4 Promotion Bottleneck Forensic V3.

Read-only replay for two narrow promotion hypotheses:

H1 DYNAMIC HIGHER-LOW ACCEPTANCE
    Compare the existing persistent-acceptance implementation, which freezes
    structural pullback from the original generation, with a counterfactual
    implementation that recomputes the latest higher-low on every closed 5m
    candle inside the unchanged acceptance window.

H2 FINAL TRIGGER ATTRIBUTION
    Decompose trigger_valid into the exact four components used by the current
    V4 promotion code: higher-low, persistent acceptance, volume acceleration,
    and local anti-chase.

The script never changes canonical READY, thresholds, runtime state, Telegram,
executor, or the running FAIR/live V4 collectors.  It is retrospective forensic
research only.  All counterfactual candidates are selected point-in-time from
closed candles before their outcome is inspected.
"""

import argparse
from collections import Counter
from datetime import UTC, datetime, timedelta
import importlib.util
import json
import math
from pathlib import Path
import sys
from typing import Any, Callable, Mapping, Optional

import pandas as pd

MODEL = "SPOT_V4_PROMOTION_BOTTLENECK_FORENSIC_V3"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"
PRODUCTION_GATE_CHANGE = "NO"
THRESHOLD_CHANGE = "NO"
COHORT_RESET = "NO"

DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_ACCEPTANCE_WINDOW_MINUTES = 180
DEFAULT_REPLAY_HORIZON_HOURS = 72.0
DEFAULT_MAX_GENERATIONS = 12

PRIMARY_FALSE_NEGATIVE = ("TUTUSDT", "REDUSDT", "LAUSDT", "XAIUSDT")
MIXED_CONTROLS = ("ACEUSDT", "EDENUSDT", "GPSUSDT")
ROOM_CONTROL = ("ONGUSDT",)
LATE_READY_CONTROL = ("OPNUSDT",)
DEFAULT_SYMBOLS = PRIMARY_FALSE_NEGATIVE + MIXED_CONTROLS + ROOM_CONTROL + LATE_READY_CONTROL

ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = Path(__file__).resolve().parent


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"DEPENDENCY_LOAD_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


PERSIST = _load(
    SCRIPT_DIR / "spot_v4_promotion_rearm_shadow_v1.py",
    "spot_v4_promotion_bottleneck_v3_persist_dep",
)
ARMED = _load(
    SCRIPT_DIR / "spot_v4_armed_miss_generation_rearm_replay_v1.py",
    "spot_v4_promotion_bottleneck_v3_armed_dep",
)


def amap(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def alist(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def fnum(value: Any) -> Optional[float]:
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) else None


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


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for lineno, raw in enumerate(handle, start=1):
            text = raw.strip()
            if not text:
                continue
            try:
                payload = json.loads(text)
            except json.JSONDecodeError as exc:
                raise RuntimeError(f"JSONL_INVALID:{path}:{lineno}") from exc
            if isinstance(payload, Mapping):
                rows.append(dict(payload))
    return rows


def tracker_anchors(rows: list[Mapping[str, Any]], symbols: tuple[str, ...]) -> dict[str, dict[str, Any]]:
    wanted = {symbol.upper() for symbol in symbols}
    grouped: dict[str, list[Mapping[str, Any]]] = {symbol: [] for symbol in wanted}
    for raw in rows:
        symbol = str(raw.get("symbol") or "").upper()
        if symbol in grouped:
            grouped[symbol].append(raw)

    result: dict[str, dict[str, Any]] = {}
    for symbol in sorted(wanted):
        cohort = grouped.get(symbol) or []
        if not cohort:
            continue
        times_discovered = [ts(row.get("first_discovered_at")) for row in cohort]
        times_watch = [ts(row.get("first_watch_at")) for row in cohort]
        times_armed = [ts(row.get("first_armed_at")) for row in cohort]
        times_ready = [ts(row.get("first_ready_at")) for row in cohort]
        times_4 = [ts(row.get("first_4pct_at")) for row in cohort]
        discovered = min((x for x in times_discovered if x is not None), default=None)
        watch = min((x for x in times_watch if x is not None), default=None)
        armed = min((x for x in times_armed if x is not None), default=None)
        ready = min((x for x in times_ready if x is not None), default=None)
        first_4 = min((x for x in times_4 if x is not None), default=None)
        checkpoint_times = [ts(row.get("checkpoint_at")) for row in cohort]
        checkpoint = min((x for x in checkpoint_times if x is not None), default=None)
        anchor = discovered or watch or armed or checkpoint
        max_move = max((fnum(row.get("max_forward_return_pct")) or 0.0) for row in cohort)
        result[symbol] = {
            "symbol": symbol,
            "anchor_at": anchor.isoformat() if anchor else None,
            "first_discovered_at": discovered.isoformat() if discovered else None,
            "first_watch_at": watch.isoformat() if watch else None,
            "first_armed_at": armed.isoformat() if armed else None,
            "first_ready_at": ready.isoformat() if ready else None,
            "first_4pct_at": first_4.isoformat() if first_4 else None,
            "max_forward_return_pct": round(max_move, 6),
            "observation_count": len(cohort),
        }
    return result


def _hl_timestamp(hl: Mapping[str, Any]) -> Optional[datetime]:
    for key in ("at", "pivot_at", "timestamp", "time", "close_time", "open_time"):
        stamp = ts(hl.get(key))
        if stamp is not None:
            return stamp
    return None


def dynamic_higher_low_acceptance(
    frame5: Any,
    frame15: Any,
    *,
    trigger_at: datetime,
    next_generation_at: datetime | None,
    acceptance_window_minutes: int,
    continuation_acceptance_proxy: Callable[[Mapping[str, Any]], Mapping[str, Any]],
    higher_low_detector: Callable[[Any], Mapping[str, Any] | None],
) -> dict[str, Any] | None:
    """Counterfactual acceptance with point-in-time dynamic HL recomputation.

    Only closed candles at or before the candidate timestamp are supplied to the
    detector.  If the detector exposes a pivot timestamp, a pivot older than the
    original trigger is not accepted as the newly-developed structural pullback.
    If no pivot timestamp is available, presence is retained for semantic parity
    with the current V4 evaluator and the limitation is recorded explicitly.
    """
    if frame5 is None or getattr(frame5, "empty", True):
        return None
    data = frame5.copy().sort_values("close_time").reset_index(drop=True)
    start = pd.Timestamp(trigger_at)
    start = start.tz_localize("UTC") if start.tzinfo is None else start.tz_convert("UTC")
    hard_end = start + pd.to_timedelta(max(20, int(acceptance_window_minutes)), unit="min")
    if next_generation_at is not None:
        nxt = pd.Timestamp(next_generation_at)
        nxt = nxt.tz_localize("UTC") if nxt.tzinfo is None else nxt.tz_convert("UTC")
        hard_end = min(hard_end, nxt)

    for _, row in data.iterrows():
        at = pd.Timestamp(row["close_time"])
        at = at.tz_localize("UTC") if at.tzinfo is None else at.tz_convert("UTC")
        if at <= start or at > hard_end:
            continue
        hist5 = PERSIST._closed(frame5, at)
        hist15 = PERSIST._closed(frame15, at)
        hl_raw = higher_low_detector(hist5)
        hl = dict(hl_raw) if isinstance(hl_raw, Mapping) else {}
        hl_at = _hl_timestamp(hl)
        timestamp_available = hl_at is not None
        structural_pullback = bool(hl)
        if hl_at is not None and hl_at < trigger_at:
            structural_pullback = False

        hold5 = PERSIST.consecutive_ema13_hold(hist5)
        hold15 = PERSIST.consecutive_ema13_hold(hist15)
        volume = PERSIST.opposing_volume_contracting(hist5)
        evidence = {
            "continuation_trigger_v2": True,
            "structural_pullback": structural_pullback,
            "higher_low": structural_pullback,
            "ema13_hold_5m": int(hold5.get("bars") or 0),
            "ema13_hold_15m": int(hold15.get("bars") or 0),
            "opposing_volume_contracting": bool(volume.get("contracting")),
        }
        acceptance = dict(continuation_acceptance_proxy(evidence))
        if not bool(acceptance.get("accepted_for_rearm_shadow")):
            continue
        close_price = fnum(row.get("close"))
        if close_price is None:
            continue
        return {
            "accepted_at": at.isoformat(),
            "entry_reference": round(close_price, 10),
            "acceptance": acceptance,
            "hold_5m": dict(hold5),
            "hold_15m": dict(hold15),
            "opposing_volume": dict(volume),
            "higher_low": hl,
            "higher_low_recomputed_each_closed_candle": True,
            "higher_low_timestamp_available": timestamp_available,
            "higher_low_at": hl_at.isoformat() if hl_at else None,
            "closed_candle_only": True,
            "no_lookahead": True,
        }
    return None


def trigger_confirmation_attribution(
    evaluated: Mapping[str, Any], acceptance: Mapping[str, Any] | None
) -> dict[str, Any]:
    """Expose the four exact components embedded in _generation_at_acceptance."""
    hl_pass = bool(evaluated.get("higher_low"))
    acceptance_pass = bool(
        acceptance
        and amap(acceptance.get("acceptance")).get("accepted_for_rearm_shadow")
    )
    volume = fnum(evaluated.get("volume_accel"))
    volume_min = fnum(evaluated.get("volume_accel_min"))
    volume_pass = bool(
        volume is not None
        and volume_min is not None
        and volume + 1e-12 >= volume_min
    )
    chase = fnum(evaluated.get("local_chase_pct"))
    chase_limit = fnum(evaluated.get("local_chase_limit_pct"))
    chase_pass = bool(
        chase is not None
        and chase_limit is not None
        and chase <= chase_limit + 1e-9
    )
    recomputed = bool(hl_pass and acceptance_pass and volume_pass and chase_pass)
    stored = bool(evaluated.get("trigger_valid"))
    failures = [
        name
        for name, passed in (
            ("higher_low", hl_pass),
            ("acceptance", acceptance_pass),
            ("volume_accel", volume_pass),
            ("chase", chase_pass),
        )
        if not passed
    ]
    return {
        "higher_low": {"pass": hl_pass, "evidence": evaluated.get("higher_low")},
        "acceptance": {"pass": acceptance_pass},
        "volume_accel": {"pass": volume_pass, "value": volume, "minimum": volume_min},
        "chase": {"pass": chase_pass, "value_pct": chase, "limit_pct": chase_limit},
        "stored_trigger_valid": stored,
        "recomputed_trigger_valid": recomputed,
        "trigger_formula_match": stored == recomputed,
        "failed_components": failures,
    }


def candidate_before_first_4(candidate_at: Any, first_4_at: Any) -> Optional[bool]:
    candidate = ts(candidate_at)
    first_4 = ts(first_4_at)
    if candidate is None or first_4 is None:
        return None
    return candidate <= first_4


def _evaluate_acceptance(
    *,
    original: Mapping[str, Any],
    acceptance: Mapping[str, Any] | None,
    frames: Mapping[str, Any],
    config: Mapping[str, Any],
    symbol: str,
    lineage_id: str,
    index: int,
    calc_atr,
    calc_ema_stack,
    detect_hhll,
    extract_smc_confluence,
    extract_support_resistance,
    evaluate_fresh_generation_rearm,
    stable_generation_id,
    replay_horizon_hours: float,
) -> dict[str, Any]:
    if acceptance is None:
        return {
            "acceptance_found": False,
            "accepted_at": None,
            "strategy_ready_executable_shadow": False,
            "generation_rearm_qualified": False,
            "counterfactual_ready": False,
            "trigger_attribution": None,
            "blockers": ["PERSISTENT_ACCEPTANCE_NOT_FOUND"],
            "ordered_tp1_replay": None,
        }

    generation = PERSIST._generation_at_acceptance(
        original,
        acceptance,
        frames.get("5m"),
        frames.get("15m"),
        config=config,
    )
    generation["generation_number"] = index + 1
    evaluated = PERSIST.r4.evaluate_generation(
        baseline={"symbol": symbol},
        generation=generation,
        full_frames=frames,
        client=None,
        config=config,
        calc_atr=calc_atr,
        calc_ema_stack=calc_ema_stack,
        detect_hhll=detect_hhll,
        extract_smc_confluence=extract_smc_confluence,
        extract_support_resistance=extract_support_resistance,
        replay_horizon_hours=max(1.0, float(replay_horizon_hours)),
    )
    generation_id = stable_generation_id(
        lineage_id=lineage_id,
        trigger_at=evaluated.get("trigger_at"),
        event="CONTINUATION_ACCEPTANCE_FORENSIC_V3",
        breakout_level=evaluated.get("breakout_level"),
        structural_pivot=amap(evaluated.get("higher_low")).get("price"),
    )
    current = ARMED.build_rearm_current(
        evaluated,
        generation_id=generation_id,
        acceptance=acceptance,
    )
    accepted_at = ts(acceptance.get("accepted_at"))
    prior = {
        "generation_id": f"FORENSIC-PRIOR-{symbol}-{index + 1}",
        "state": "BLOCKED_BASELINE_FOR_FORENSIC",
        "blocked_at": (accepted_at - timedelta(seconds=1)).isoformat() if accepted_at else original.get("trigger_at"),
        "blockers": [],
    }
    decision = evaluate_fresh_generation_rearm(prior, current).as_dict()
    strategy_ready = bool(evaluated.get("strategy_ready_executable_shadow"))
    rearm_qualified = bool(decision.get("qualified"))
    return {
        "acceptance_found": True,
        "accepted_at": acceptance.get("accepted_at"),
        "entry_reference": evaluated.get("entry_reference"),
        "higher_low": evaluated.get("higher_low"),
        "strategy_ready_executable_shadow": strategy_ready,
        "generation_rearm_qualified": rearm_qualified,
        "counterfactual_ready": bool(strategy_ready and rearm_qualified),
        "trigger_attribution": trigger_confirmation_attribution(evaluated, acceptance),
        "blockers": list(decision.get("blockers") or []),
        "room": ARMED._room_for_rearm(evaluated),
        "risk_valid": bool(amap(amap(evaluated.get("execution_support")).get("selected")).get("within_mode_risk_cap", False)),
        "smc_pass": bool(amap(amap(evaluated.get("smc")).get("ready_direction_gate")).get("passed", False)),
        "ordered_tp1_replay": dict(amap(evaluated.get("ordered_tp1_replay"))) or None,
    }


def _component_counts(generations: list[Mapping[str, Any]], lane: str) -> dict[str, Any]:
    counts: dict[str, dict[str, int]] = {
        key: {"pass": 0, "fail": 0}
        for key in ("higher_low", "acceptance", "volume_accel", "chase")
    }
    total = 0
    mismatch = 0
    for row in generations:
        detail = amap(amap(row.get(lane)).get("trigger_attribution"))
        if not detail:
            continue
        total += 1
        if detail.get("trigger_formula_match") is False:
            mismatch += 1
        for key in counts:
            passed = bool(amap(detail.get(key)).get("pass"))
            counts[key]["pass" if passed else "fail"] += 1
    return {"attributed_generations": total, "formula_mismatch_count": mismatch, "components": counts}


def build_report(
    *,
    target: Path,
    journal: Path,
    symbols: tuple[str, ...],
    acceptance_window_minutes: int,
    replay_horizon_hours: float,
    max_generations: int,
    as_of: datetime,
) -> dict[str, Any]:
    rows = load_jsonl(journal)
    anchors = tracker_anchors(rows, symbols)

    core = PERSIST.v6.v5.v4._load_core(target)
    checkout_root = str(ROOT.resolve())
    runtime_root = str(target.resolve())
    if checkout_root in sys.path:
        sys.path.remove(checkout_root)
    sys.path.insert(0, checkout_root)
    if runtime_root not in sys.path:
        sys.path.append(runtime_root)

    from screener_v33.indicators import calc_atr, calc_ema_stack, detect_hhll  # type: ignore
    from screener_v33.smc import extract_smc_confluence  # type: ignore
    from screener_v33.spot_v4.contracts import (  # type: ignore
        continuation_acceptance_proxy,
        stable_generation_id,
        stable_lineage_id,
    )
    from screener_v33.spot_v4.generation_rearm_v2 import evaluate_fresh_generation_rearm  # type: ignore
    from screener_v33.support_resistance import extract_support_resistance  # type: ignore

    client = core["BinancePublicClient"]()
    config = core["CONFIG"]
    symbol_rows: list[dict[str, Any]] = []
    frame_errors: list[dict[str, Any]] = []

    for symbol in symbols:
        anchor = anchors.get(symbol)
        if not anchor:
            symbol_rows.append({"symbol": symbol, "error": "TRACKER_ANCHOR_NOT_FOUND"})
            continue
        start_at = ts(anchor.get("anchor_at"))
        first_4 = ts(anchor.get("first_4pct_at"))
        if start_at is None:
            symbol_rows.append({"symbol": symbol, **anchor, "error": "ANCHOR_AT_NOT_FOUND"})
            continue
        desired_end = start_at + timedelta(hours=max(1.0, float(replay_horizon_hours)))
        if first_4 is not None:
            desired_end = max(desired_end, first_4 + timedelta(hours=24))
        end_at = min(as_of, desired_end)
        frames, errors = PERSIST.v6._fetch_frames(client, symbol, start_at, end_at)
        frame_errors.extend(errors)
        detections = PERSIST.r2.detect_generation_triggers_full_horizon(
            frames.get("5m"),
            frames.get("15m"),
            start_at=start_at,
            config=config,
            max_generations=max(1, int(max_generations)),
        )
        lineage_id = stable_lineage_id(
            symbol=symbol,
            origin_id=anchor.get("first_discovered_at") or symbol,
            origin_at=anchor.get("first_discovered_at") or start_at,
        )

        generation_rows: list[dict[str, Any]] = []
        for index, original in enumerate(detections):
            trigger_at = ts(original.get("trigger_at"))
            if trigger_at is None:
                continue
            next_at = ts(detections[index + 1].get("trigger_at")) if index + 1 < len(detections) else None
            current_acceptance = PERSIST.find_persistent_acceptance(
                frames.get("5m"),
                frames.get("15m"),
                trigger_at=trigger_at,
                next_generation_at=next_at,
                higher_low_evidence=amap(original.get("higher_low")),
                acceptance_window_minutes=max(20, int(acceptance_window_minutes)),
                continuation_acceptance_proxy=continuation_acceptance_proxy,
            )

            def hl_detector(hist5):
                return PERSIST.v6._latest_higher_low(
                    hist5,
                    left=int(config.get("SMC_INTERNAL_PIVOT_LEFT", 2)),
                    right=int(config.get("SMC_INTERNAL_PIVOT_RIGHT", 2)),
                )

            dynamic_acceptance = dynamic_higher_low_acceptance(
                frames.get("5m"),
                frames.get("15m"),
                trigger_at=trigger_at,
                next_generation_at=next_at,
                acceptance_window_minutes=max(20, int(acceptance_window_minutes)),
                continuation_acceptance_proxy=continuation_acceptance_proxy,
                higher_low_detector=hl_detector,
            )
            current = _evaluate_acceptance(
                original=original,
                acceptance=current_acceptance,
                frames=frames,
                config=config,
                symbol=symbol,
                lineage_id=lineage_id,
                index=index,
                calc_atr=calc_atr,
                calc_ema_stack=calc_ema_stack,
                detect_hhll=detect_hhll,
                extract_smc_confluence=extract_smc_confluence,
                extract_support_resistance=extract_support_resistance,
                evaluate_fresh_generation_rearm=evaluate_fresh_generation_rearm,
                stable_generation_id=stable_generation_id,
                replay_horizon_hours=replay_horizon_hours,
            )
            dynamic = _evaluate_acceptance(
                original=original,
                acceptance=dynamic_acceptance,
                frames=frames,
                config=config,
                symbol=symbol,
                lineage_id=lineage_id,
                index=index,
                calc_atr=calc_atr,
                calc_ema_stack=calc_ema_stack,
                detect_hhll=detect_hhll,
                extract_smc_confluence=extract_smc_confluence,
                extract_support_resistance=extract_support_resistance,
                evaluate_fresh_generation_rearm=evaluate_fresh_generation_rearm,
                stable_generation_id=stable_generation_id,
                replay_horizon_hours=replay_horizon_hours,
            )
            dynamic["dynamic_acceptance_evidence"] = dict(dynamic_acceptance) if dynamic_acceptance else None
            generation_rows.append({
                "generation_number": index + 1,
                "original_trigger_at": trigger_at.isoformat(),
                "original_higher_low_present": bool(original.get("higher_low")),
                "current": current,
                "dynamic_hl": dynamic,
            })

        current_ready = [row for row in generation_rows if amap(row.get("current")).get("counterfactual_ready")]
        dynamic_ready = [row for row in generation_rows if amap(row.get("dynamic_hl")).get("counterfactual_ready")]
        current_accepts = [row for row in generation_rows if amap(row.get("current")).get("acceptance_found")]
        dynamic_accepts = [row for row in generation_rows if amap(row.get("dynamic_hl")).get("acceptance_found")]
        rescued_accepts = [
            row for row in generation_rows
            if not amap(row.get("current")).get("acceptance_found")
            and amap(row.get("dynamic_hl")).get("acceptance_found")
        ]

        earliest_dynamic_ready = dynamic_ready[0] if dynamic_ready else None
        earliest_dynamic_at = amap(earliest_dynamic_ready.get("dynamic_hl")).get("accepted_at") if earliest_dynamic_ready else None
        symbol_rows.append({
            **anchor,
            "generation_count": len(generation_rows),
            "current_acceptance_found_count": len(current_accepts),
            "dynamic_hl_acceptance_found_count": len(dynamic_accepts),
            "dynamic_hl_acceptance_rescue_count": len(rescued_accepts),
            "current_ready_count": len(current_ready),
            "dynamic_hl_ready_count": len(dynamic_ready),
            "earliest_dynamic_hl_ready_at": earliest_dynamic_at,
            "earliest_dynamic_hl_ready_before_first_4pct": candidate_before_first_4(earliest_dynamic_at, anchor.get("first_4pct_at")),
            "current_trigger_attribution": _component_counts(generation_rows, "current"),
            "dynamic_hl_trigger_attribution": _component_counts(generation_rows, "dynamic_hl"),
            "generations": generation_rows,
        })
        frames.clear()
        PERSIST.v6.v5._clear_client_kline_cache(client)

    by_symbol = {row.get("symbol"): row for row in symbol_rows}
    tut = amap(by_symbol.get("TUTUSDT"))
    h1_rescued = sum(int(row.get("dynamic_hl_acceptance_rescue_count") or 0) for row in symbol_rows)
    h1_ready = sum(int(row.get("dynamic_hl_ready_count") or 0) for row in symbol_rows)
    h1_early = sum(row.get("earliest_dynamic_hl_ready_before_first_4pct") is True for row in symbol_rows)
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "read_only": True,
        "execution_effect": EXECUTION_EFFECT,
        "production_gate_change": PRODUCTION_GATE_CHANGE,
        "threshold_change": THRESHOLD_CHANGE,
        "cohort_reset": COHORT_RESET,
        "methodology": {
            "h1": "CURRENT_STATIC_ORIGINAL_HL_VS_DYNAMIC_RECOMPUTED_HL_EACH_CLOSED_CANDLE",
            "h2": "TRIGGER_EQUALS_HL_AND_ACCEPTANCE_AND_VOLUME_ACCEL_AND_CHASE",
            "closed_candle_only": True,
            "no_lookahead": True,
            "room_minimum_changed": False,
            "risk_policy_changed": False,
            "smc_policy_changed": False,
            "anti_chase_policy_changed": False,
        },
        "scope": {
            "primary_false_negative": list(PRIMARY_FALSE_NEGATIVE),
            "mixed_controls": list(MIXED_CONTROLS),
            "room_control": list(ROOM_CONTROL),
            "late_ready_control": list(LATE_READY_CONTROL),
        },
        "summary": {
            "requested_symbol_count": len(symbols),
            "resolved_symbol_count": sum("error" not in row for row in symbol_rows),
            "dynamic_hl_acceptance_rescue_count": h1_rescued,
            "dynamic_hl_ready_generation_count": h1_ready,
            "dynamic_hl_early_ready_symbol_count": h1_early,
            "tut_current_trigger_attribution": tut.get("current_trigger_attribution"),
        },
        "symbols": symbol_rows,
        "frame_errors": frame_errors,
    }


def print_compact(report: Mapping[str, Any]) -> None:
    summary = amap(report.get("summary"))
    print(MODEL)
    print("READ_ONLY=TRUE")
    print("PRODUCTION_GATE_CHANGE=NO")
    print("THRESHOLD_CHANGE=NO")
    print("COHORT_RESET=NO")
    print(f"REQUESTED_SYMBOL_COUNT={summary.get('requested_symbol_count')}")
    print(f"RESOLVED_SYMBOL_COUNT={summary.get('resolved_symbol_count')}")
    print(f"DYNAMIC_HL_ACCEPTANCE_RESCUE_COUNT={summary.get('dynamic_hl_acceptance_rescue_count')}")
    print(f"DYNAMIC_HL_READY_GENERATION_COUNT={summary.get('dynamic_hl_ready_generation_count')}")
    print(f"DYNAMIC_HL_EARLY_READY_SYMBOL_COUNT={summary.get('dynamic_hl_early_ready_symbol_count')}")
    for row in alist(report.get("symbols")):
        if not isinstance(row, Mapping):
            continue
        print("SYMBOL=" + json.dumps({
            "symbol": row.get("symbol"),
            "max_move": row.get("max_forward_return_pct"),
            "generations": row.get("generation_count"),
            "current_acceptance": row.get("current_acceptance_found_count"),
            "dynamic_acceptance": row.get("dynamic_hl_acceptance_found_count"),
            "rescued_acceptance": row.get("dynamic_hl_acceptance_rescue_count"),
            "dynamic_ready": row.get("dynamic_hl_ready_count"),
            "dynamic_ready_before_4": row.get("earliest_dynamic_hl_ready_before_first_4pct"),
            "trigger": row.get("current_trigger_attribution"),
        }, sort_keys=True))


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only Spot V4 promotion bottleneck forensic V3")
    parser.add_argument("--target", type=Path, default=DEFAULT_RUNTIME_ROOT)
    parser.add_argument("--journal", type=Path, required=True)
    parser.add_argument("--json-out", type=Path, required=True)
    parser.add_argument("--symbols", default=",".join(DEFAULT_SYMBOLS))
    parser.add_argument("--acceptance-window-minutes", type=int, default=DEFAULT_ACCEPTANCE_WINDOW_MINUTES)
    parser.add_argument("--replay-horizon-hours", type=float, default=DEFAULT_REPLAY_HORIZON_HOURS)
    parser.add_argument("--max-generations", type=int, default=DEFAULT_MAX_GENERATIONS)
    parser.add_argument("--as-of", default="")
    args = parser.parse_args()

    target = args.target.resolve()
    journal = args.journal.resolve()
    if not target.is_dir():
        raise RuntimeError(f"TARGET_NOT_FOUND:{target}")
    if not journal.is_file():
        raise RuntimeError(f"JOURNAL_NOT_FOUND:{journal}")
    as_of = ts(args.as_of) if args.as_of else datetime.now(UTC)
    if as_of is None:
        raise RuntimeError(f"AS_OF_INVALID:{args.as_of}")
    symbols = tuple(dict.fromkeys(
        token.strip().upper()
        for token in str(args.symbols).split(",")
        if token.strip()
    ))
    report = build_report(
        target=target,
        journal=journal,
        symbols=symbols,
        acceptance_window_minutes=args.acceptance_window_minutes,
        replay_horizon_hours=args.replay_horizon_hours,
        max_generations=args.max_generations,
        as_of=as_of,
    )
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(report, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
    print(f"FULL_REPORT={args.json_out}")
    print_compact(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
