from __future__ import annotations

import copy
import os
import hashlib
import json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Optional

import pandas as pd

from .client import BinancePublicClient
from .config import CONFIG, LOGGER
from .indicators import recent_impulse_phase
from .lifecycle_store import claim_ready_plan, latest_terminal_plan_for, suppress_new_plan
from .smc import extract_smc_confluence
from .market_guard import (
    evaluate_frame_freshness,
    evaluate_live_ticker_guard,
)
from .support_resistance import (
    extract_support_resistance,
    merge_support_resistance,
)
from .trigger_contracts import (
    main_trigger_contract,
    pump_phase_freshness_contract,
    pump_trigger_contract,
)





def _pump_positive_control_pass() -> bool:
    configured = os.environ.get("SCREENER_EPISODE_CONTROL_RESULT")
    candidates = [
        Path(configured) if configured else None,
        Path("acceptance_v3332_EPISODE_CONTROLS/episode_controls_v3332.json"),
        Path("acceptance_v3331_EPISODE_CONTROLS/episode_controls_v3331.json"),
        Path("acceptance_v3329_EPISODE_CONTROLS/episode_controls_v3329.json"),
    ]
    payload = None
    for candidate in candidates:
        if candidate is None:
            continue
        try:
            payload = json.loads(candidate.read_text(encoding="utf-8"))
            break
        except (OSError, json.JSONDecodeError):
            continue
    if not isinstance(payload, dict):
        return False
    return bool(payload.get("pump_squeeze_production_control_pass", False))

def trigger_interval_for_record(
    record: dict[str, Any],
    source_lane: str,
) -> str:
    """Return the canonical trigger timeframe for one strategy lane."""
    if source_lane == "MAIN":
        mode = str(record.get("best_mode", ""))
        mapping = CONFIG["TRIGGER_INTERVALS_MAIN"]
    else:
        mode = str(record.get("watch_lane", ""))
        mapping = CONFIG["TRIGGER_INTERVALS_PUMP"]
    return str(mapping.get(
        mode,
        CONFIG["HISTORICAL_TRIGGER_DEFAULT_INTERVAL"],
    ))


def _record_mode(
    record: dict[str, Any],
    source_lane: Optional[str] = None,
) -> str:
    if source_lane == "PUMP":
        return str(record.get("watch_lane", "PUMP"))
    return str(
        record.get(
            "best_mode",
            record.get("watch_lane", source_lane or "UNKNOWN"),
        )
    )


def _entry_zone_for_trigger(trigger: float) -> list[float]:
    zone_fraction = CONFIG["ENTRY_ZONE_PCT"] / 100.0
    return [
        round(trigger * (1.0 - zone_fraction), 10),
        round(trigger * (1.0 + zone_fraction), 10),
    ]


def _plan_from_record(
    record: dict[str, Any],
) -> tuple[list[float], float, list[dict[str, Any]], float]:
    if "trade_reference" in record:
        source = record["trade_reference"]
    else:
        source = record.get("trade_plan", record)

    zone = [float(value) for value in source["entry_zone"]]
    invalid = float(source["invalid_below"])
    targets = [
        {
            "price": float(item["price"]),
            "source": str(item.get("source", "SOURCE_PLAN")),
        }
        for item in source["targets"]
    ]
    trigger = float(source.get(
        "entry_reference",
        record.get("entry_reference", sum(zone) / 2.0),
    ))

    if str(record.get("best_mode", "")) == "CONTINUATION_RECLAIM":
        continuation = record.get("continuation_reclaim", {})
        micro_lh = float(continuation.get("micro_lh", 0.0) or 0.0)
        if micro_lh > 0:
            trigger = micro_lh
            zone = _entry_zone_for_trigger(trigger)

    return zone, invalid, targets, trigger

def _execution_price(ticker: dict[str, Any]) -> tuple[float, float, float]:
    """Return the real live book values without synthesizing bid/ask.

    Historical replay has its own execution-price path.  A live market with
    zero bid/ask must fail the executable-book gate rather than inheriting the
    last traded price.
    """
    last = float(ticker.get("lastPrice", 0) or 0)
    bid = float(ticker.get("bidPrice", 0) or 0)
    ask = float(ticker.get("askPrice", 0) or 0)
    return last, bid, ask

def _pre_pump_risk_geometry(
    *,
    mode: str,
    entry: float,
    lower: float,
    original_invalid: float,
    spread: float,
    support_resistance: dict[str, Any],
) -> dict[str, Any]:
    if mode != "PRE_PUMP_STRUCTURE_ARMED":
        return {
            "applicable": False,
            "passed": True,
            "recommended_invalid": original_invalid,
            "reason": "NOT_PRE_PUMP_MODE",
        }
    support = support_resistance.get("nearest_support")
    candidate = support_resistance.get("nearest_support_candidate") or support
    maturity_pass = bool(support_resistance.get("support_maturity_gate_pass", False))
    if not isinstance(support, dict) or not maturity_pass:
        return {
            "applicable": True,
            "passed": False,
            "recommended_invalid": original_invalid,
            "reason": "MATURE_SUPPORT_REQUIRED",
            "support_candidate": candidate,
        }
    support_bottom = float(support.get("bottom", 0.0) or 0.0)
    timeframe = str(support.get("timeframe", "5m"))
    atr = float(
        ((support_resistance.get("by_timeframe") or {}).get(timeframe) or {}).get("atr", 0.0)
        or 0.0
    )
    minimum_stop_pct = float(CONFIG.get("PRE_PUMP_MIN_STOP_FROM_ENTRY_LOW_PCT", 0.20))
    atr_buffer = atr * float(CONFIG.get("PRE_PUMP_MIN_STOP_ATR_MULT", 0.35))
    spread_buffer = spread * float(CONFIG.get("PRE_PUMP_MIN_STOP_SPREAD_MULT", 3.0))
    percentage_buffer = support_bottom * minimum_stop_pct / 100.0
    required_support_buffer = max(atr_buffer, spread_buffer, percentage_buffer)
    recommended = min(
        original_invalid,
        support_bottom - required_support_buffer,
        lower * (1.0 - minimum_stop_pct / 100.0),
    )
    stop_from_lower_pct = (
        (lower - recommended) / lower * 100.0 if lower > 0 else 0.0
    )
    risk_pct = (
        (entry - recommended) / entry * 100.0 if entry > 0 else 999.0
    )
    max_risk = float(
        CONFIG.get("MAIN_MODE_RISK_MAX_PCT", {}).get(mode, 4.0)
    )
    passed = bool(
        0 < recommended < lower <= entry
        and stop_from_lower_pct + 1e-9 >= minimum_stop_pct
        and risk_pct <= max_risk
    )
    if risk_pct > max_risk:
        reason = "REQUIRED_INVALIDATION_RISK_TOO_LARGE"
    elif stop_from_lower_pct < minimum_stop_pct:
        reason = "INVALIDATION_TOO_TIGHT"
    elif not (0 < recommended < lower <= entry):
        reason = "INVALIDATION_GEOMETRY_INVALID"
    else:
        reason = "ATR_SPREAD_SUPPORT_GEOMETRY_PASS"
    return {
        "applicable": True,
        "passed": passed,
        "reason": reason,
        "original_invalid": round(original_invalid, 10),
        "recommended_invalid": round(recommended, 10),
        "support_bottom": round(support_bottom, 10),
        "support_timeframe": timeframe,
        "atr": round(atr, 10),
        "atr_buffer": round(atr_buffer, 10),
        "spread_buffer": round(spread_buffer, 10),
        "percentage_buffer": round(percentage_buffer, 10),
        "required_support_buffer": round(required_support_buffer, 10),
        "stop_from_entry_low_pct": round(stop_from_lower_pct, 6),
        "risk_pct": round(risk_pct, 6),
        "maximum_risk_pct": max_risk,
        "support": support,
    }


def _tp1_cap_pct(
    record: dict[str, Any],
    source_lane: str,
) -> float:
    if source_lane == "MAIN":
        mode = str(record.get("best_mode", ""))
        return float(
            CONFIG["MAIN_MODE_TP1_MAX_PCT"].get(
                mode,
                CONFIG["TP1_MAX_PCT"],
            )
        )
    return float(CONFIG["PUMP_TP1_MAX_PCT"])


def _risk_cap_pct(
    record: dict[str, Any],
    source_lane: str,
) -> Optional[float]:
    if source_lane != "MAIN":
        return None
    mode = str(record.get("best_mode", ""))
    value = CONFIG["MAIN_MODE_RISK_MAX_PCT"].get(mode)
    return float(value) if value is not None else None


def _pullback_recovery_reclaim(
    *,
    record: dict[str, Any],
    source_lane: str,
    trigger_interval: str,
    strategy_contract: dict[str, Any],
    phase: dict[str, Any],
    ask: float,
    lower: float,
    upper: float,
) -> dict[str, Any]:
    """Allow one tightly-scoped recovery reclaim after a prior impulse.

    This is intentionally narrower than a generic post-pump exception.  It
    only applies to a Main Pullback plan whose immutable higher-timeframe
    context remains constructive and whose closed 5m execution trigger has
    reclaimed EMA13 or the local micro-LH while price is still inside the
    original entry zone.  ZKC-style late retraces therefore remain blocked.
    """
    mode = str(record.get("best_mode", ""))
    alignment = str(record.get("ema_4h", {}).get("alignment", ""))
    structure = str(record.get("hhll_4h", {}).get("structure", ""))
    reason = str(strategy_contract.get("reason", ""))
    evidence = strategy_contract.get("evidence", {})
    if not isinstance(evidence, dict):
        evidence = {}
    drawdown = float(phase.get("drawdown_from_peak_pct", 0.0) or 0.0)
    max_drawdown = float(CONFIG["PULLBACK_RECOVERY_MAX_DRAWDOWN_PCT"])
    trigger_owned = bool(
        strategy_contract.get("passed", False)
        and reason in {
            "PULLBACK_5M_EMA13_RECLAIM",
            "PULLBACK_5M_MICRO_LH_RECLAIM",
            "PULLBACK_5M_EMA13_ACCEPTANCE",
        }
        and (
            bool(evidence.get("ema_reclaim"))
            or bool(evidence.get("micro_lh_reclaim"))
            or bool(evidence.get("ema_acceptance"))
        )
    )
    checks = {
        "main_pullback": source_lane == "MAIN" and mode == "PULLBACK",
        "trigger_interval_5m": trigger_interval == "5m",
        "post_pump_retrace_observed": (
            phase.get("phase") == "POST_PUMP_RETRACE"
        ),
        "episode_active": bool(phase.get("episode_active", False)),
        "drawdown_within_recovery_cap": 0.0 < drawdown <= max_drawdown,
        "constructive_4h_alignment": alignment in {
            "FULL_BULL",
            "BULL_PARTIAL",
        },
        "constructive_4h_structure": structure in {
            "UPTREND",
            "UPTREND_WEAK",
            "ACCUMULATION",
        },
        "price_inside_original_entry_zone": lower <= ask <= upper,
        "owned_5m_reclaim": trigger_owned,
    }
    return {
        "passed": all(checks.values()),
        "reason": (
            "PULLBACK_RECOVERY_RECLAIM_ACCEPTED"
            if all(checks.values())
            else "PULLBACK_RECOVERY_RECLAIM_REJECTED"
        ),
        "checks": checks,
        "drawdown_from_peak_pct": drawdown,
        "max_drawdown_pct": max_drawdown,
        "strategy_trigger_reason": reason,
    }



def _pullback_recovery_ready_gate(
    *,
    record: dict[str, Any],
    source_lane: str,
    phase: dict[str, Any],
    recovery_reclaim: dict[str, Any],
) -> dict[str, Any]:
    """Apply recovery reclaim only to MAIN PULLBACK post-pump recovery.

    `_pullback_recovery_reclaim()` is intentionally a narrow exception for a
    PULLBACK whose current phase is POST_PUMP_RETRACE.  Other lanes/modes must
    not be forced to satisfy that exception as a generic READY prerequisite.
    They remain protected by their own trigger contracts and by the independent
    `not_post_pump_retrace` check.
    """
    mode = _record_mode(record, source_lane)
    required = bool(
        source_lane == "MAIN"
        and mode == "PULLBACK"
        and str(phase.get("phase", "")) == "POST_PUMP_RETRACE"
    )
    recovery_passed = bool(recovery_reclaim.get("passed", False))
    return {
        "applicable": required,
        "required": required,
        "passed": recovery_passed if required else True,
        "reason": (
            "PULLBACK_POST_PUMP_RECOVERY_RECLAIM_REQUIRED"
            if required
            else "NOT_APPLICABLE"
        ),
        "recovery_reclaim_passed": recovery_passed,
        "recovery_reclaim_reason": recovery_reclaim.get("reason"),
    }


def _next_strict_target(
    *,
    candidates: list[float],
    floor: float,
    previous: float,
    source_default: str,
    existing_targets: list[dict[str, Any]],
) -> dict[str, Any]:
    eligible = [
        price
        for price in candidates
        if price >= floor and price > previous
    ]
    price = eligible[0] if eligible else max(floor, previous * 1.04)
    source_lookup = {
        round(float(item["price"]), 10): str(
            item.get("source", source_default)
        )
        for item in existing_targets
    }
    return {
        "price": round(price, 10),
        "source": source_lookup.get(
            round(price, 10),
            source_default,
        ),
    }


def _canonical_targets(
    entry: float,
    invalid: float,
    existing_targets: list[dict[str, Any]],
    record: dict[str, Any],
    source_lane: str,
) -> list[dict[str, Any]]:
    risk = entry - invalid
    if risk <= 0:
        return []

    risk_pct = risk / entry * 100.0
    risk_cap = _risk_cap_pct(record, source_lane)
    if risk_cap is not None and risk_pct > risk_cap:
        return []

    unique_candidates = sorted({
        round(float(item["price"]), 10)
        for item in existing_targets
        if float(item["price"]) > entry
    })
    tp1_floor = max(
        entry * (
            1.0 + CONFIG["PUMP_TP1_MIN_PCT"] / 100.0
        ),
        entry + risk * CONFIG["PUMP_MIN_RR"],
    )
    tp1_cap = entry * (
        1.0 + _tp1_cap_pct(record, source_lane) / 100.0
    )
    if tp1_floor > tp1_cap:
        return []

    candidates = [
        price
        for price in unique_candidates
        if tp1_floor <= price <= tp1_cap
    ]
    tp1_price = candidates[0] if candidates else tp1_floor
    tp1_source = next(
        (
            str(item.get("source", "SOURCE_PLAN"))
            for item in existing_targets
            if round(float(item["price"]), 10)
            == round(tp1_price, 10)
        ),
        "REVALIDATED_MIN_4PCT_OR_2R",
    )
    tp1 = {
        "price": round(tp1_price, 10),
        "source": tp1_source,
    }
    tp2 = _next_strict_target(
        candidates=unique_candidates,
        floor=max(tp1_price * 1.04, entry + risk * 3.0),
        previous=tp1_price,
        source_default="REVALIDATED_3R_OR_4PCT",
        existing_targets=existing_targets,
    )
    tp3 = _next_strict_target(
        candidates=unique_candidates,
        floor=max(
            float(tp2["price"]) * 1.04,
            entry + risk * 4.0,
        ),
        previous=float(tp2["price"]),
        source_default="REVALIDATED_4R_OR_4PCT",
        existing_targets=existing_targets,
    )
    if not (
        float(tp1["price"])
        < float(tp2["price"])
        < float(tp3["price"])
    ):
        return []
    return [tp1, tp2, tp3]

def _signal_id(
    symbol: str,
    lane: str,
    plan_generation_id: str,
) -> str:
    payload = f"{symbol}|{lane}|{plan_generation_id}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:24]


def _canonicalize_pre_pump_ready_state(
    pre_pump: dict[str, Any],
    *,
    strategy_evidence: dict[str, Any],
    support_resistance: dict[str, Any],
    validated_at: pd.Timestamp,
) -> dict[str, Any]:
    finalized = copy.deepcopy(pre_pump or {})
    original_blockers = list(finalized.get("blockers", []) or [])
    finalized.update({
        "status": "READY_SIGNAL",
        "room_pct": support_resistance.get("nearest_resistance_room_pct"),
        "room_gate_pass": bool(support_resistance.get("room_gate_pass", False)),
        "nearest_resistance": support_resistance.get("nearest_resistance"),
        "nearest_support": support_resistance.get("nearest_support"),
        "support_maturity_gate_pass": bool(
            support_resistance.get("support_maturity_gate_pass", False)
        ),
        "retest_accepted": bool(strategy_evidence.get("retest_accepted", False)),
        "retest_acceptance_pass": bool(strategy_evidence.get("retest_accepted", False)),
        "canonicalized_at": validated_at.isoformat(),
        "blockers": [
            blocker
            for blocker in original_blockers
            if blocker not in {
                "PREMIUM_ZONE_RETEST_REQUIRED",
                "PREMIUM_ZONE_TWO_STAGE_RETEST_REQUIRED",
                "ROLE_REVERSAL_SUPPORT_NOT_MATURE",
                "INSUFFICIENT_ROOM",
                "CANONICAL_ROOM_UNAVAILABLE",
            }
        ],
    })
    return finalized


def revalidate_candidate(
    record: dict[str, Any],
    ticker: dict[str, Any],
    trigger_frame: pd.DataFrame,
    validated_at: pd.Timestamp,
    source_lane: str,
    trigger_interval: Optional[str] = None,
    phase_frame: Optional[pd.DataFrame] = None,
) -> dict[str, Any]:
    updated = copy.deepcopy(record)
    resolved_trigger_interval = str(
        trigger_interval
        or trigger_interval_for_record(updated, source_lane)
    )
    original_status = str(updated.get("status", "UNKNOWN"))
    mode = _record_mode(updated, source_lane)
    updated["pre_revalidation_status"] = original_status
    updated["revalidated_at"] = validated_at.isoformat()

    eligible_for_ready = (
        original_status in {"WAIT_TRIGGER", "WAIT_RETEST", "ARMED", "READY_CANDIDATE"}
        and (
            source_lane == "MAIN"
            or bool(updated.get("sendable", False))
        )
    )
    if not eligible_for_ready:
        updated["signal_status"] = original_status
        updated["revalidation"] = {
            "performed": False,
            "reason": "STATUS_NOT_READY_ELIGIBLE",
        }
        return updated

    market_guard = evaluate_live_ticker_guard(
        ticker,
        validated_at=validated_at,
        quote_asset=str(CONFIG.get("QUOTE_ASSET", "USDT")),
    )
    updated["market_guard"] = market_guard
    if market_guard.get("applicable") and not market_guard.get("passed", False):
        failure_status = str(
            market_guard.get("failure_status") or "NON_EXECUTABLE_MARKET"
        )
        updated["status"] = failure_status
        updated["signal_status"] = failure_status
        updated["sendable"] = False
        updated["revalidation"] = {
            "performed": True,
            "success": False,
            "reason": market_guard.get("reason"),
            "market_guard": market_guard,
        }
        return updated

    zone, invalid, existing_targets, trigger = _plan_from_record(updated)
    last, bid, ask = _execution_price(ticker)
    if ask <= 0 or len(zone) != 2:
        updated["status"] = "DATA_CORRUPT"
        updated["signal_status"] = "DATA_CORRUPT"
        updated["sendable"] = False
        return updated

    lower, upper = sorted(zone)

    # A canonical invalidation must be below the entire executable entry
    # zone. If it sits inside the zone, a fill near the lower edge would be
    # invalid immediately and the advertised R:R would be mathematically
    # misleading.
    if invalid >= lower and mode != "PRE_PUMP_STRUCTURE_ARMED":
        updated["status"] = "INVALID_TRADE_PLAN"
        updated["signal_status"] = "INVALID_TRADE_PLAN"
        updated["sendable"] = False
        updated["revalidation"] = {
            "performed": True,
            "success": False,
            "reason": "INVALIDATION_NOT_BELOW_ENTRY_ZONE",
            "entry_zone": [lower, upper],
            "invalid_below": invalid,
        }
        return updated

    spread = max(0.0, ask - bid)
    zone_width = max(0.0, upper - lower)
    spread_pass = spread <= zone_width
    latest_close: Optional[float] = None
    latest_close_time: Optional[str] = None
    if not trigger_frame.empty:
        latest_close = float(trigger_frame["close"].iloc[-1])
        latest_close_time = trigger_frame["close_time"].iloc[-1].isoformat()

    trigger_freshness = (
        evaluate_frame_freshness(
            trigger_frame,
            interval=resolved_trigger_interval,
            as_of=validated_at,
        )
        if market_guard.get("applicable")
        else {
            "interval": resolved_trigger_interval,
            "passed": True,
            "reason": "MARKET_GUARD_NOT_APPLICABLE",
        }
    )
    if not trigger_freshness.get("passed", False):
        updated["status"] = "STALE_MARKET_DATA"
        updated["signal_status"] = "STALE_MARKET_DATA"
        updated["sendable"] = False
        updated["market_data_freshness"] = {
            "passed": False,
            "trigger": trigger_freshness,
        }
        updated["revalidation"] = {
            "performed": True,
            "success": False,
            "reason": "STALE_TRIGGER_CANDLE",
            "market_guard": market_guard,
            "market_data_freshness": updated["market_data_freshness"],
        }
        return updated

    closed_trigger_confirmed = (
        latest_close is not None and latest_close >= trigger
    )
    closed_trigger_hold = (
        latest_close is not None and latest_close >= lower
    )
    continuation_reclaim_required = (
        source_lane == "MAIN"
        and str(updated.get("best_mode", ""))
        == "CONTINUATION_RECLAIM"
    )
    continuation_micro_lh = (
        float(
            updated.get("continuation_reclaim", {})
            .get("micro_lh", 0.0)
            or 0.0
        )
        if continuation_reclaim_required else None
    )
    continuation_reclaim_confirmed = (
        True
        if not continuation_reclaim_required
        else (
            continuation_micro_lh is not None
            and continuation_micro_lh > 0
            and latest_close is not None
            and latest_close >= continuation_micro_lh
        )
    )

    strategy_contract = (
        main_trigger_contract(updated, trigger_frame)
        if source_lane == "MAIN"
        else pump_trigger_contract(updated, trigger_frame)
    )
    phase = (
        recent_impulse_phase(phase_frame)
        if phase_frame is not None and not phase_frame.empty
        else dict(updated.get("recent_impulse_phase", {
            "phase": "UNKNOWN",
            "available": False,
        }))
    )
    phase_freshness = (
        evaluate_frame_freshness(
            phase_frame,
            interval="15m",
            as_of=validated_at,
        )
        if (
            market_guard.get("applicable")
            and phase_frame is not None
            and not phase_frame.empty
        )
        else {
            "interval": "15m",
            "passed": True,
            "reason": (
                "MARKET_GUARD_NOT_APPLICABLE"
                if not market_guard.get("applicable")
                else "PHASE_FRAME_NOT_PROVIDED"
            ),
        }
    )
    if not phase_freshness.get("passed", False):
        updated["status"] = "STALE_MARKET_DATA"
        updated["signal_status"] = "STALE_MARKET_DATA"
        updated["sendable"] = False
        updated["market_data_freshness"] = {
            "passed": False,
            "trigger": trigger_freshness,
            "phase": phase_freshness,
        }
        updated["revalidation"] = {
            "performed": True,
            "success": False,
            "reason": "STALE_PHASE_CANDLE",
            "market_guard": market_guard,
            "market_data_freshness": updated["market_data_freshness"],
        }
        return updated

    recovery_reclaim = _pullback_recovery_reclaim(
        record=updated,
        source_lane=source_lane,
        trigger_interval=resolved_trigger_interval,
        strategy_contract=strategy_contract,
        phase=phase,
        ask=ask,
        lower=lower,
        upper=upper,
    )
    recovery_ready_gate = _pullback_recovery_ready_gate(
        record=updated,
        source_lane=source_lane,
        phase=phase,
        recovery_reclaim=recovery_reclaim,
    )
    recovery_reclaim["ready_gate_applicable"] = bool(
        recovery_ready_gate["applicable"]
    )
    recovery_reclaim["ready_gate_pass"] = bool(
        recovery_ready_gate["passed"]
    )
    smc_confluence = extract_smc_confluence(
        updated,
        trigger_frame,
        phase_frame,
    )
    updated["smc_confluence"] = smc_confluence
    sr_frames: dict[str, pd.DataFrame] = {
        resolved_trigger_interval: trigger_frame,
    }
    if phase_frame is not None and not phase_frame.empty:
        sr_frames["15m"] = phase_frame
    current_support_resistance = extract_support_resistance(
        sr_frames,
        entry_reference=ask,
    )
    existing_sr = updated.get("support_resistance")
    support_resistance = merge_support_resistance(
        current_support_resistance,
        existing_sr if isinstance(existing_sr, dict) else None,
        refreshed_timeframes=sr_frames.keys(),
        entry_reference=ask,
    )
    snr_room_gate_applicable = bool(
        support_resistance.get("available")
        and support_resistance.get("nearest_resistance")
    )
    canonical_room_available = bool(
        isinstance(support_resistance.get("nearest_resistance"), dict)
        and support_resistance.get("nearest_resistance_room_pct") is not None
    )
    support_resistance["room_gate_applicable"] = snr_room_gate_applicable
    support_resistance["canonical_room_available"] = canonical_room_available
    risk_geometry = _pre_pump_risk_geometry(
        mode=mode,
        entry=ask,
        lower=lower,
        original_invalid=invalid,
        spread=spread,
        support_resistance=support_resistance,
    )
    if risk_geometry.get("applicable"):
        invalid = float(risk_geometry.get("recommended_invalid", invalid))
        trade_source = updated.get("trade_reference")
        if isinstance(trade_source, dict):
            trade_source["invalid_below"] = round(invalid, 10)
            trade_source["pre_pump_risk_geometry"] = risk_geometry
    support_resistance["pre_pump_risk_geometry"] = risk_geometry
    updated["pre_pump_risk_geometry"] = risk_geometry
    updated["support_resistance"] = support_resistance
    pump_phase_freshness = (
        pump_phase_freshness_contract(
            updated,
            phase,
            validated_at,
        )
        if source_lane == "PUMP"
        else {
            "mode": None,
            "passed": True,
            "reason": "NOT_PUMP_SOURCE_LANE",
            "evidence": {},
        }
    )
    post_pump_retrace = (
        phase.get("phase") == "POST_PUMP_RETRACE"
        and not recovery_reclaim["passed"]
    )
    market_data_freshness = {
        "passed": True,
        "trigger": trigger_freshness,
        "phase": phase_freshness,
    }
    updated["market_data_freshness"] = market_data_freshness
    checks = {
        "market_guard": bool(market_guard.get("passed", False)),
        "trigger_data_freshness": bool(trigger_freshness.get("passed", False)),
        "phase_data_freshness": bool(phase_freshness.get("passed", False)),
        "price_above_invalid": ask > invalid,
        "price_not_chasing": ask <= upper,
        "price_in_or_above_entry_zone": ask >= lower,
        "closed_trigger_confirmed": closed_trigger_confirmed,
        "closed_trigger_hold": closed_trigger_hold,
        "spread_within_entry_zone": spread_pass,
        "continuation_reclaim_confirmed": (
            continuation_reclaim_confirmed
        ),
        "strategy_trigger_contract": bool(
            strategy_contract.get("passed", False)
        ),
        "pump_phase_freshness": bool(
            pump_phase_freshness.get("passed", False)
        ),
        "pullback_recovery_reclaim": bool(
            recovery_ready_gate["passed"]
        ),
        "not_post_pump_retrace": not post_pump_retrace,
        "smc_direction_consistency": bool(
            not CONFIG.get("SMC_FINAL_DIRECTION_GATE_ENABLED", True)
            or (smc_confluence.get("ready_direction_gate") or {}).get("passed", True)
        ),
        "canonical_room_available": bool(
            mode != "PRE_PUMP_STRUCTURE_ARMED"
            or not market_guard.get("applicable")
            or canonical_room_available
        ),
        "snr_room_gate": bool(
            not CONFIG.get("SNR_READY_ROOM_GATE_ENABLED", True)
            or (
                # Live pre-pump READY is fail-closed: a missing nearest
                # resistance is unknown room, not unlimited room.
                mode == "PRE_PUMP_STRUCTURE_ARMED"
                and market_guard.get("applicable")
                and canonical_room_available
                and support_resistance.get("room_gate_pass", False)
            )
            or (
                mode != "PRE_PUMP_STRUCTURE_ARMED"
                and (
                    not snr_room_gate_applicable
                    or support_resistance.get("room_gate_pass", True)
                    or (
                        not market_guard.get("applicable")
                        and support_resistance.get("inside_active_resistance", False)
                    )
                )
            )
        ),
        "support_maturity_gate": bool(
            mode != "PRE_PUMP_STRUCTURE_ARMED"
            or support_resistance.get("support_maturity_gate_pass", False)
        ),
        "pre_pump_risk_geometry": bool(risk_geometry.get("passed", True)),
        "pre_pump_retest_acceptance": bool(
            mode != "PRE_PUMP_STRUCTURE_ARMED"
            or not (updated.get("pre_pump_structure") or {}).get("retest_required", False)
            or (strategy_contract.get("evidence") or {}).get("retest_accepted", False)
        ),
        # Backward-compatible aliases. They are meaningful only for 15m.
        "closed_15m_trigger": (
            closed_trigger_confirmed
            if resolved_trigger_interval == "15m" else False
        ),
        "closed_15m_hold": (
            closed_trigger_hold
            if resolved_trigger_interval == "15m" else False
        ),
    }

    revalidation = {
        "performed": True,
        "validated_at": validated_at.isoformat(),
        "trigger_timeframe": resolved_trigger_interval,
        "last_price": round(last, 10),
        "bid": round(bid, 10),
        "ask": round(ask, 10),
        "spread": round(spread, 10),
        "entry_trigger": round(trigger, 10),
        "trigger_source": (
            "MICRO_LH_RECLAIM"
            if continuation_reclaim_required
            else "TRADE_PLAN_ENTRY_REFERENCE"
        ),
        "continuation_micro_lh": (
            round(continuation_micro_lh, 10)
            if continuation_micro_lh is not None
            else None
        ),
        "strategy_trigger_contract": strategy_contract,
        "pump_phase_freshness": pump_phase_freshness,
        "pullback_recovery_reclaim": recovery_reclaim,
        "pullback_recovery_ready_gate": recovery_ready_gate,
        "recent_impulse_phase": phase,
        "smc_confluence": smc_confluence,
        "support_resistance": support_resistance,
        "market_guard": market_guard,
        "market_data_freshness": market_data_freshness,
        "latest_closed_trigger_close": (
            round(latest_close, 10)
            if latest_close is not None else None
        ),
        "latest_closed_trigger_time": latest_close_time,
        "latest_closed_15m_close": (
            round(latest_close, 10)
            if latest_close is not None
            and resolved_trigger_interval == "15m"
            else None
        ),
        "latest_closed_15m_time": (
            latest_close_time
            if resolved_trigger_interval == "15m" else None
        ),
        "checks": checks,
    }
    updated["revalidation"] = revalidation

    if post_pump_retrace:
        updated["status"] = "POST_PUMP_RETRACE"
        updated["signal_status"] = "POST_PUMP_RETRACE"
        updated["sendable"] = False
        updated["recent_impulse_phase"] = phase
        return updated

    if not checks["price_above_invalid"]:
        updated["status"] = "INVALIDATED"
        updated["signal_status"] = "INVALIDATED"
        updated["sendable"] = False
        return updated

    if not checks["price_not_chasing"]:
        updated["status"] = "AVOID_CHASE"
        updated["signal_status"] = "AVOID_CHASE"
        updated["sendable"] = False
        updated["risk_flags"] = sorted(set(
            list(updated.get("risk_flags", [])) + ["SEVERE_CHASE"]
        ))
        return updated

    if not checks["spread_within_entry_zone"]:
        updated["status"] = "WAIT_SPREAD"
        updated["signal_status"] = "WAIT_SPREAD"
        updated["sendable"] = False
        return updated

    base_trigger_confirmed = (
        checks["market_guard"]
        and checks["trigger_data_freshness"]
        and checks["phase_data_freshness"]
        and checks["price_in_or_above_entry_zone"]
        and checks["closed_trigger_confirmed"]
        and checks["closed_trigger_hold"]
        and checks["continuation_reclaim_confirmed"]
        and checks["strategy_trigger_contract"]
        and checks["pump_phase_freshness"]
        and checks["not_post_pump_retrace"]
        and checks["support_maturity_gate"]
        and checks["pre_pump_risk_geometry"]
        and checks["pre_pump_retest_acceptance"]
    )
    if mode == "PRE_PUMP_STRUCTURE_ARMED" and not checks["support_maturity_gate"]:
        updated["status"] = "WAIT_RETEST"
        updated["signal_status"] = "WAIT_RETEST"
        updated["sendable"] = True
        updated["retest_block"] = {
            "reason": "ROLE_REVERSAL_SUPPORT_NOT_MATURE",
            "nearest_support_candidate": support_resistance.get("nearest_support_candidate"),
        }
        return updated
    if mode == "PRE_PUMP_STRUCTURE_ARMED" and not checks["pre_pump_retest_acceptance"]:
        retest_evidence = strategy_contract.get("evidence", {}) or {}
        confirmation = retest_evidence.get("premium_retest_confirmation") or {}
        pending_retest_status = (
            "ARMED"
            if str(confirmation.get("stage", "")).upper() == "ARMED"
            or original_status == "ARMED"
            else "WAIT_RETEST"
        )
        updated["status"] = pending_retest_status
        updated["signal_status"] = pending_retest_status
        updated["sendable"] = True
        updated["retest_block"] = {
            "reason": strategy_contract.get("reason", "PRE_PUMP_RETEST_NOT_ACCEPTED"),
            "evidence": retest_evidence,
        }
        return updated
    if mode == "PRE_PUMP_STRUCTURE_ARMED" and not checks["pre_pump_risk_geometry"]:
        updated["status"] = "BLOCKED_TRADE_PLAN"
        updated["signal_status"] = "BLOCKED_TRADE_PLAN"
        updated["sendable"] = False
        updated["plan_blockers"] = list(dict.fromkeys(
            list(updated.get("plan_blockers", []))
            + [str(risk_geometry.get("reason", "PRE_PUMP_RISK_GEOMETRY_FAILED"))]
        ))
        return updated

    if base_trigger_confirmed and not checks["smc_direction_consistency"]:
        conflict_status = str(CONFIG.get(
            "SMC_CONFLICT_STATUS",
            "WAIT_FRESH_BULLISH_STRUCTURE",
        ))
        updated["status"] = conflict_status
        updated["signal_status"] = conflict_status
        updated["sendable"] = False
        updated["smc_direction_conflict"] = (
            smc_confluence.get("ready_direction_gate") or {}
        )
        return updated
    if base_trigger_confirmed and not checks["snr_room_gate"]:
        room_status = (
            "WAIT_ROOM_REVALIDATION"
            if support_resistance.get("nearest_resistance_room_pct") is None
            else "WAIT_RESISTANCE_BREAK_RETEST"
        )
        updated["status"] = room_status
        updated["signal_status"] = room_status
        updated["sendable"] = False
        updated["snr_room_block"] = {
            "reason": (
                "CANONICAL_ROOM_UNAVAILABLE"
                if room_status == "WAIT_ROOM_REVALIDATION"
                else (
                    "INSIDE_ACTIVE_RESISTANCE"
                    if support_resistance.get("inside_active_resistance", False)
                    else "ROOM_CONTEXT_NOT_ELIGIBLE"
                )
            ),
            "room_pct": support_resistance.get("nearest_resistance_room_pct"),
            "minimum_room_pct": support_resistance.get("minimum_room_pct"),
            "nearest_resistance": support_resistance.get("nearest_resistance"),
        }
        return updated
    trigger_confirmed = (
        base_trigger_confirmed
        and checks["smc_direction_consistency"]
        and checks["snr_room_gate"]
    )
    if not trigger_confirmed:
        pending_status = (
            "ARMED"
            if original_status == "ARMED"
            else (
                "WAIT_RETEST"
                if original_status == "WAIT_RETEST"
                or "RETEST" in str(strategy_contract.get("reason", ""))
                else "WAIT_TRIGGER"
            )
        )
        updated["status"] = pending_status
        updated["signal_status"] = pending_status
        updated["sendable"] = True
        return updated

    entry = ask
    nearest_resistance = support_resistance.get("nearest_resistance")
    if isinstance(nearest_resistance, dict):
        try:
            nearest_price = float(nearest_resistance.get("bottom"))
        except (TypeError, ValueError):
            nearest_price = 0.0
        if nearest_price > entry:
            existing_targets = list(existing_targets) + [{
                "price": nearest_price,
                "source": "SNR_NEAREST_RESISTANCE",
            }]
    targets = _canonical_targets(
        entry,
        invalid,
        existing_targets,
        updated,
        source_lane,
    )
    if not targets:
        updated["status"] = "INVALID_TRADE_PLAN"
        updated["signal_status"] = "INVALID_TRADE_PLAN"
        updated["sendable"] = False
        return updated

    risk_pct = (entry - invalid) / entry * 100.0
    tp1_pct = (targets[0]["price"] / entry - 1.0) * 100.0
    rr = tp1_pct / risk_pct if risk_pct > 0 else 0.0
    complete = (
        invalid < lower <= entry <= upper < targets[0]["price"]
        and tp1_pct >= CONFIG["PUMP_TP1_MIN_PCT"]
        and rr >= CONFIG["PUMP_MIN_RR"]
    )
    if not complete:
        updated["status"] = "INVALID_TRADE_PLAN"
        updated["signal_status"] = "INVALID_TRADE_PLAN"
        updated["sendable"] = False
        return updated

    lane = str(updated.get(
        "watch_lane",
        updated.get("best_mode", source_lane),
    ))
    mode = str(updated.get("best_mode") or updated.get("watch_lane") or lane)
    enforce_quarantine = os.environ.get("SCREENER_ENFORCE_MODE_QUARANTINE") == "1"
    shadow_mode = os.environ.get("SCREENER_SHADOW_MODE") == "1"
    if (
        enforce_quarantine
        and mode == "CONTINUATION_RECLAIM"
        and bool(CONFIG.get("QUARANTINE_CONTINUATION_RECLAIM", True))
        and not shadow_mode
    ):
        updated["status"] = "SHADOW_QUARANTINE"
        updated["signal_status"] = "SHADOW_QUARANTINE"
        updated["sendable"] = False
        updated["production_quarantine"] = {
            "mode": mode,
            "reason": "NO_REAL_MARKET_TARGET_FIRST_CONTROL",
        }
        return updated

    if (
        enforce_quarantine
        and mode == "PUMP_SQUEEZE"
        and bool(CONFIG.get("QUARANTINE_PUMP_SQUEEZE_UNTIL_CONTROL_PASS", True))
        and not shadow_mode
        and not _pump_positive_control_pass()
    ):
        updated["status"] = "SHADOW_QUARANTINE"
        updated["signal_status"] = "SHADOW_QUARANTINE"
        updated["sendable"] = False
        updated["production_quarantine"] = {
            "mode": mode,
            "reason": "PUMP_POSITIVE_EPISODE_CONTROLS_NOT_PASSED",
        }
        return updated

    prior_terminal = latest_terminal_plan_for(str(updated.get("symbol", "")))
    if (
        mode == "PRE_PUMP_STRUCTURE_ARMED"
        and isinstance(prior_terminal, dict)
        and str(prior_terminal.get("plan_generation_id", ""))
        != str(updated.get("plan_generation_id", ""))
        and not bool((strategy_contract.get("evidence") or {}).get("rearm_structure_pass", False))
    ):
        updated["status"] = "WAIT_REARM_STRUCTURE"
        updated["signal_status"] = "WAIT_REARM_STRUCTURE"
        updated["sendable"] = True
        updated["rearm_block"] = {
            "reason": "FRESH_BASE_HIGHER_LOW_EMA13_HOLD_REQUIRED",
            "parent_plan_generation_id": prior_terminal.get("plan_generation_id"),
            "parent_outcome": prior_terminal.get("outcome"),
            "trigger_evidence": strategy_contract.get("evidence", {}),
        }
        return updated

    lifecycle = suppress_new_plan(
        str(updated.get("symbol", "")),
        str(updated.get("plan_generation_id", "")),
    )
    updated["lifecycle_suppression"] = lifecycle
    if lifecycle.get("suppressed"):
        updated["status"] = "ACTIVE_PLAN_SUPPRESSED"
        updated["signal_status"] = "ACTIVE_PLAN_SUPPRESSED"
        updated["sendable"] = False
        return updated
    ready_at = validated_at
    final_pre_pump = copy.deepcopy(updated.get("pre_pump_structure") or {})
    if mode == "PRE_PUMP_STRUCTURE_ARMED":
        final_pre_pump = _canonicalize_pre_pump_ready_state(
            final_pre_pump,
            strategy_evidence=strategy_contract.get("evidence") or {},
            support_resistance=support_resistance,
            validated_at=validated_at,
        )
        final_pre_pump["retest_acceptance_pass"] = bool(
            checks["pre_pump_retest_acceptance"]
        )
        updated["pre_pump_structure"] = final_pre_pump

    final_ready_invariants = {
        "market_status_trading": bool(
            not market_guard.get("applicable")
            or (market_guard.get("checks") or {}).get("exchange_status_trading", False)
        ),
        "live_book_executable": bool(
            not market_guard.get("applicable")
            or market_guard.get("book_executable", False)
        ),
        "ticker_fresh": bool(
            not market_guard.get("applicable")
            or (market_guard.get("checks") or {}).get("ticker_fresh", False)
        ),
        "trigger_candle_fresh": bool(trigger_freshness.get("passed", False)),
        "phase_candle_fresh": bool(phase_freshness.get("passed", False)),
        "no_final_blockers": not bool(final_pre_pump.get("blockers", [])),
        "retest_accepted_if_required": bool(checks["pre_pump_retest_acceptance"]),
        "canonical_room_available": bool(checks["canonical_room_available"]),
        "canonical_room_gate_pass": bool(checks["snr_room_gate"]),
    }
    if not all(final_ready_invariants.values()):
        updated["status"] = "FINAL_READY_INVARIANT_FAILED"
        updated["signal_status"] = "FINAL_READY_INVARIANT_FAILED"
        updated["sendable"] = False
        updated["final_ready_invariants"] = final_ready_invariants
        return updated

    lifecycle_claim = claim_ready_plan(
        updated,
        ready_at.isoformat(),
    )
    updated["lifecycle_claim"] = lifecycle_claim
    if not lifecycle_claim.get("claimed", False):
        claim_reason = str(lifecycle_claim.get("reason", "ACTIVE_PLAN_SUPPRESSED"))
        if claim_reason == "REARM_COOLDOWN_ACTIVE":
            claim_status = "WAIT_REARM_COOLDOWN"
        elif claim_reason in {
            "TERMINAL_PLAN_RESURRECTION_BLOCKED",
            "REARM_GENERATION_LIMIT_REACHED",
        }:
            claim_status = "TERMINAL_PLAN_SUPPRESSED"
        else:
            claim_status = "ACTIVE_PLAN_SUPPRESSED"
        updated["status"] = claim_status
        updated["signal_status"] = claim_status
        updated["sendable"] = False
        return updated

    canonical = {
        "signal_id": _signal_id(
            str(updated["symbol"]),
            lane,
            str(updated.get("plan_generation_id", "")),
        ),
        "event_type": "READY_SIGNAL",
        "symbol": updated["symbol"],
        "lane": lane,
        "best_mode": mode,
        "ready_at": ready_at.isoformat(),
        "plan_generation_id": updated.get("plan_generation_id"),
        "plan_generation_number": int(updated.get("plan_generation_number", 1) or 1),
        "signal_generation": int(updated.get("plan_generation_number", 1) or 1),
        "parent_plan_generation_id": updated.get("parent_plan_generation_id"),
        "episode_id": updated.get("episode_id"),
        "state_key": f"{updated.get('symbol')}::{updated.get('plan_generation_id')}",
        "entry_reference": round(entry, 10),
        "entry_zone": [round(lower, 10), round(upper, 10)],
        "invalid_below": round(invalid, 10),
        "targets": targets,
        "risk_pct": round(risk_pct, 4),
        "tp1_pct": round(tp1_pct, 4),
        "rr": round(rr, 4),
        "planned_rr": round(rr, 4),
        "entry_reference_type": "REVALIDATED_ASK",
        "tp1": targets[0]["price"],
        "tp2": targets[1]["price"],
        "tp3": targets[2]["price"],
        "anti_chase_pass": True,
        "before_pump_complete": None,
        "before_pump_proof_status": "UNPROVEN_LIVE",
        "recent_impulse_phase": phase,
        "smc_confluence": smc_confluence,
        "support_resistance": support_resistance,
        "pre_pump_structure": final_pre_pump,
        "market_guard": market_guard,
        "market_data_freshness": market_data_freshness,
        "final_ready_invariants": final_ready_invariants,
        "exchange_status": market_guard.get("exchange_status"),
        "ticker_close_time": market_guard.get("ticker_close_time"),
        "ticker_age_seconds": market_guard.get("ticker_age_seconds"),
        "book_executable": market_guard.get("book_executable"),
        "market_freshness_pass": bool(
            market_guard.get("passed", False)
            and market_data_freshness.get("passed", False)
        ),
        "trigger_age_seconds": trigger_freshness.get("age_seconds"),
        "trigger_timeframe": resolved_trigger_interval,
        "trigger_close": round(float(latest_close), 10),
        "trigger_closed_at": latest_close_time,
        "source_snapshot_as_of": updated.get("snapshot_as_of"),
    }
    updated["status"] = "READY_SIGNAL"
    updated["signal_status"] = "READY_SIGNAL"
    updated["sendable"] = True
    updated["watchlist_only"] = False
    updated["entry_reference"] = canonical["entry_reference"]
    updated["entry_zone"] = canonical["entry_zone"]
    updated["invalid_below"] = canonical["invalid_below"]
    updated["targets"] = canonical["targets"]
    updated["tp1"] = canonical["tp1"]
    updated["tp2"] = canonical["tp2"]
    updated["tp3"] = canonical["tp3"]
    updated["signal_id"] = canonical["signal_id"]
    updated["state_key"] = canonical["state_key"]
    updated["final_ready_invariants"] = final_ready_invariants
    updated["exchange_status"] = canonical["exchange_status"]
    updated["ticker_close_time"] = canonical["ticker_close_time"]
    updated["ticker_age_seconds"] = canonical["ticker_age_seconds"]
    updated["book_executable"] = canonical["book_executable"]
    updated["market_freshness_pass"] = canonical["market_freshness_pass"]
    updated["trigger_age_seconds"] = canonical["trigger_age_seconds"]
    updated["canonical_signal"] = canonical
    if shadow_mode and mode == "CONTINUATION_RECLAIM":
        updated["production_quarantined"] = True
        updated["production_quarantine_reason"] = "SHADOW_ONLY_UNTIL_TARGET_FIRST_CONTROL"
    return updated



def is_revalidation_candidate(
    record: Optional[dict[str, Any]],
    source_lane: str,
) -> bool:
    if not record:
        return False
    if bool(record.get("diagnostic_only", False)):
        return False
    status = str(record.get("status", "UNKNOWN"))
    if status not in {
        "WAIT_TRIGGER",
        "WAIT_RETEST",
        "ARMED",
        "READY_CANDIDATE",
    }:
        return False
    if source_lane == "MAIN":
        return status != "BLOCKED_RR"
    return bool(record.get("sendable", False))


def _failed_revalidation(
    record: Optional[dict[str, Any]],
    reason: str,
) -> Optional[dict[str, Any]]:
    if record is None:
        return None
    failed = copy.deepcopy(record)
    failed["pre_revalidation_status"] = str(
        failed.get("status", "UNKNOWN")
    )
    failed["status"] = "REVALIDATION_ERROR"
    failed["signal_status"] = "REVALIDATION_ERROR"
    failed["sendable"] = False
    failed["revalidation"] = {
        "performed": True,
        "success": False,
        "reason": reason,
    }
    return failed


def revalidate_symbol_records(
    client: BinancePublicClient,
    symbol: str,
    main_record: Optional[dict[str, Any]],
    pump_record: Optional[dict[str, Any]],
) -> tuple[
    Optional[dict[str, Any]],
    Optional[dict[str, Any]],
    dict[str, Any],
]:
    """Revalidate both lanes with one ticker and deduplicated frames."""
    main_eligible = is_revalidation_candidate(
        main_record,
        "MAIN",
    )
    pump_eligible = is_revalidation_candidate(
        pump_record,
        "PUMP",
    )
    candidate_count = int(main_eligible) + int(pump_eligible)
    started = pd.Timestamp.now(tz="UTC")

    if candidate_count == 0:
        return (
            copy.deepcopy(main_record),
            copy.deepcopy(pump_record),
            {
                "symbol": symbol,
                "performed": False,
                "candidate_count": 0,
                "ready_signal_count": 0,
                "elapsed_seconds": 0.0,
                "trigger_intervals": [],
                "trigger_frame_fetch_count": 0,
            },
        )

    try:
        ticker = client.get_ticker(symbol)
        validated_at = pd.Timestamp.now(tz="UTC")
        interval_by_lane: dict[str, str] = {}
        if main_eligible and main_record is not None:
            interval_by_lane["MAIN"] = trigger_interval_for_record(
                main_record,
                "MAIN",
            )
        if pump_eligible and pump_record is not None:
            interval_by_lane["PUMP"] = trigger_interval_for_record(
                pump_record,
                "PUMP",
            )
        required_intervals = set(interval_by_lane.values())
        if main_eligible:
            required_intervals.add("15m")
        pump_phase_required = bool(
            pump_eligible
            and pump_record is not None
            and str(pump_record.get("schema_version", "")) >= "3.3.27"
            and str(pump_record.get("watch_lane", ""))
            in {"PUMP_SQUEEZE", "REVERSAL_WATCH"}
        )
        if pump_phase_required:
            required_intervals.add("15m")
        trigger_frames = {
            interval: client.get_klines(
                symbol,
                interval,
                int(
                    CONFIG["TRIGGER_REVALIDATION_LIMITS"].get(
                        interval,
                        CONFIG["TRIGGER_REVALIDATION_LIMIT"],
                    )
                ),
                validated_at,
            )
            for interval in sorted(required_intervals)
        }

        updated_main = (
            revalidate_candidate(
                main_record,
                ticker,
                trigger_frames[interval_by_lane["MAIN"]],
                validated_at,
                "MAIN",
                trigger_interval=interval_by_lane["MAIN"],
                phase_frame=trigger_frames.get("15m"),
            )
            if main_eligible and main_record is not None
            else copy.deepcopy(main_record)
        )
        updated_pump = (
            revalidate_candidate(
                pump_record,
                ticker,
                trigger_frames[interval_by_lane["PUMP"]],
                validated_at,
                "PUMP",
                trigger_interval=interval_by_lane["PUMP"],
                phase_frame=(
                    trigger_frames.get("15m")
                    if pump_phase_required else None
                ),
            )
            if pump_eligible and pump_record is not None
            else copy.deepcopy(pump_record)
        )
        success = True
        reason = None
    except Exception as exc:
        LOGGER.exception(
            "Revalidasi streaming gagal untuk %s: %s",
            symbol,
            exc,
        )
        interval_by_lane = {}
        trigger_frames = {}
        updated_main = (
            _failed_revalidation(main_record, str(exc))
            if main_eligible
            else copy.deepcopy(main_record)
        )
        updated_pump = (
            _failed_revalidation(pump_record, str(exc))
            if pump_eligible
            else copy.deepcopy(pump_record)
        )
        success = False
        reason = str(exc)

    finished = pd.Timestamp.now(tz="UTC")
    ready_count = sum(
        1
        for record in (updated_main, updated_pump)
        if record
        and record.get("status") == "READY_SIGNAL"
    )
    trigger_intervals = sorted(set(interval_by_lane.values()))
    metadata = {
        "symbol": symbol,
        "performed": True,
        "success": success,
        "reason": reason,
        "candidate_count": candidate_count,
        "ready_signal_count": ready_count,
        "started_at": started.isoformat(),
        "finished_at": finished.isoformat(),
        "elapsed_seconds": round(
            (finished - started).total_seconds(),
            3,
        ),
        "ticker_fetch_count": 1 if success else 0,
        "trigger_intervals": trigger_intervals,
        "trigger_frame_fetch_count": len(trigger_frames),
        "deduplicated_trigger_fetches": True,
        "shared_trigger_frame_fetch": len(trigger_intervals) <= 1,
    }
    for record in (updated_main, updated_pump):
        if record is not None:
            record["stream_revalidation"] = metadata
    return updated_main, updated_pump, metadata

def revalidate_scan_results(
    client: BinancePublicClient,
    main_results: list[dict[str, Any]],
    pump_results: list[dict[str, Any]],
    max_workers: Optional[int] = None,
) -> tuple[
    list[dict[str, Any]],
    list[dict[str, Any]],
    dict[str, Any],
]:
    """Fallback post-batch revalidation used by live single-symbol mode."""
    started = pd.Timestamp.now(tz="UTC")
    main_index = {
        str(record["symbol"]): index
        for index, record in enumerate(main_results)
    }
    pump_index = {
        str(record["symbol"]): index
        for index, record in enumerate(pump_results)
    }
    symbols = sorted(
        {
            symbol
            for symbol, index in main_index.items()
            if is_revalidation_candidate(
                main_results[index],
                "MAIN",
            )
        }
        | {
            symbol
            for symbol, index in pump_index.items()
            if is_revalidation_candidate(
                pump_results[index],
                "PUMP",
            )
        }
    )

    updated_main = [copy.deepcopy(item) for item in main_results]
    updated_pump = [copy.deepcopy(item) for item in pump_results]
    worker_count = max(
        1,
        int(max_workers or CONFIG["REVALIDATION_WORKERS"]),
    )
    metadata_rows: list[dict[str, Any]] = []

    def execute(symbol: str):
        main_record = (
            main_results[main_index[symbol]]
            if symbol in main_index else None
        )
        pump_record = (
            pump_results[pump_index[symbol]]
            if symbol in pump_index else None
        )
        return revalidate_symbol_records(
            client,
            symbol,
            main_record,
            pump_record,
        )

    with ThreadPoolExecutor(max_workers=worker_count) as executor:
        future_map = {
            executor.submit(execute, symbol): symbol
            for symbol in symbols
        }
        for completed, future in enumerate(
            as_completed(future_map),
            1,
        ):
            symbol = future_map[future]
            main_record, pump_record, metadata = future.result()
            metadata_rows.append(metadata)
            if symbol in main_index and main_record is not None:
                updated_main[main_index[symbol]] = main_record
            if symbol in pump_index and pump_record is not None:
                updated_pump[pump_index[symbol]] = pump_record
            print(
                f"[REVALIDATE {completed:3d}/{len(symbols)}] "
                f"{symbol:<15}",
                end="\r",
            )
    if symbols:
        print()

    finished = pd.Timestamp.now(tz="UTC")
    ready_count = sum(
        1
        for record in (updated_main + updated_pump)
        if record.get("status") == "READY_SIGNAL"
    )
    return updated_main, updated_pump, {
        "mode": "post_batch",
        "started_at": started.isoformat(),
        "finished_at": finished.isoformat(),
        "elapsed_seconds": round(
            (finished - started).total_seconds(),
            3,
        ),
        "symbol_count": len(symbols),
        "candidate_count": sum(
            row["candidate_count"]
            for row in metadata_rows
        ),
        "ready_signal_count": ready_count,
    }
