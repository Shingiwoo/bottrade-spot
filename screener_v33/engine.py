from __future__ import annotations

import copy
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Optional

import pandas as pd
from tabulate import tabulate

from .client import BinancePublicClient, ticker_from_history
from .config import (
    CONFIG, LOGGER, PUMP_BEARISH_FLOW_SIGNALS, PUMP_COMPRESSION_SIGNALS,
    PUMP_DISTRIBUTION_SIGNALS, SCORE_SCHEMA_VERSION, VERSION, EvaluationContext,
)
from .indicators import (
    analyze_volume, breakout_context, calc_bbw, calc_cvd, calc_ema_stack,
    calc_obv, calc_rsi, calc_stochrsi, calc_vwap, detect_fast_reload,
    detect_hhll, detect_range_compression, build_pump_trade_plan,
    detect_continuation_reclaim,
    detect_initial_impulse_15m,
    recent_impulse_phase,
    last_finite, pullback_trigger,
    structural_trade_reference, resolve_first_event, resolve_trade_sequence,
    resolve_watch_plan,
)
from .strategies import (
    check_breakout, check_pullback, check_vol_anomaly,
    check_continuation_reclaim,
    check_initial_impulse,
)
from .snapshot import (
    SymbolMarketSnapshot,
    augment_snapshot_for_main,
    load_symbol_snapshot,
)
from .admission import (
    MainAdmissionPolicy,
    admission_volume_threshold,
    build_main_admission_policy,
    core_admission_metadata,
    evaluate_pump_to_main_promotion,
    select_gainer_diagnostic_candidates,
    gainer_diagnostic_admission_metadata,
)
from .signals import (is_revalidation_candidate, revalidate_symbol_records)
from .smc import extract_smc_confluence
from .support_resistance import extract_support_resistance
from .market_guard import (
    evaluate_frame_freshness,
    evaluate_frame_set_freshness,
    evaluate_live_ticker_guard,
)
from .gainer_persistence import update_gainer_persistence
from .pre_pump_structure import (
    PRE_PUMP_MODE,
    PRE_PUMP_WATCH,
    PRE_PUMP_ARMED,
    evaluate_pre_pump_structure,
)
from .leader_rotation import (
    build_leader_rotation_candidates,
    leader_rotation_admission_metadata,
)
from .forward_high_mover import update_forward_high_mover_tracker
from .presentation import render_pump_results
from .historical import replay_record_to_historical_ready
from .trade_plan import ensure_plan_blockers, trade_plan_evidence
from .plan_lifecycle import attach_plan_generation
from .observability import (
    create_scan_metrics, main_result_reason, progress_lane_text,
    record_final_result, record_lane_evaluation,
    record_main_promotion_decision, write_scan_metrics,
)

def pump_universe_eligible(change_24h: float, volume_24h: float) -> bool:
    """Hard universe gate Pump Watch, including single-symbol mode."""
    return (
        volume_24h >= CONFIG["PUMP_VOL_MIN_USDT"]
        and CONFIG["PUMP_CHG24_MIN"] <= change_24h <= CONFIG["PUMP_CHG24_MAX"]
    )


def point_in_time_52w_low(
    df_1w: pd.DataFrame,
    df_1h: pd.DataFrame,
    as_of: pd.Timestamp,
) -> dict[str, Any]:
    """Combine closed weekly history with current-week closed 1H lows."""
    prior_closed_weekly_low = float(df_1w["low"].min())
    week_start = as_of.normalize() - pd.to_timedelta(int(as_of.weekday()), unit="D")
    current_week = df_1h[df_1h["open_time"] >= week_start]
    current_week_low = float(current_week["low"].min()) if not current_week.empty else prior_closed_weekly_low
    effective_low = min(prior_closed_weekly_low, current_week_low)
    current_price = float(df_1h["close"].iloc[-1])
    distance_pct = (current_price / effective_low - 1.0) * 100.0 if effective_low > 0 else 999.0
    return {
        "prior_closed_weekly_low": prior_closed_weekly_low,
        "current_week_low": current_week_low,
        "effective_52w_low": effective_low,
        "new_52w_low": current_week_low < prior_closed_weekly_low,
        "distance_pct": max(0.0, distance_pct),
        "provenance": "CLOSED_WEEKLY_PLUS_CLOSED_1H_CURRENT_WEEK",
    }





def apply_gainer_diagnostic_membership(
    record: dict[str, Any],
) -> dict[str, Any]:
    """Keep promoted diagnostics production-eligible while retaining cohort evidence."""
    record["gainer_diagnostic"] = True
    if bool(record.get("diagnostic_promoted", False)):
        record["diagnostic_only"] = False
        record["diagnostic_reason"] = "GAINER_DIAGNOSTIC_PROMOTED_TO_PRE_PUMP"
    else:
        record["diagnostic_only"] = True
        record["diagnostic_reason"] = "GAINER_DIAGNOSTIC_ADMISSION"
    return record


def _diagnostic_admission_metadata(ticker: dict[str, Any]) -> dict[str, Any]:
    if isinstance(ticker.get("_leader_rotation"), dict):
        return leader_rotation_admission_metadata(ticker)
    return gainer_diagnostic_admission_metadata(ticker)


def partition_main_results(
    results: list[dict[str, Any]],
) -> tuple[
    list[dict[str, Any]],
    list[dict[str, Any]],
    list[dict[str, Any]],
]:
    """Split operator-sendable, risk, and hard-blocked main candidates."""
    sendable_statuses = {
        "READY_SIGNAL", "READY_CANDIDATE", "WAIT_TRIGGER",
        "WAIT_RETEST", "WATCH_SETUP", PRE_PUMP_WATCH, PRE_PUMP_ARMED,
    }
    sendable: list[dict[str, Any]] = []
    risk: list[dict[str, Any]] = []
    blocked: list[dict[str, Any]] = []
    for item in results:
        if bool(item.get("diagnostic_only", False)):
            continue
        status = str(item.get("status", "UNKNOWN"))
        if status in {"BLOCKED_RR", "BLOCKED_TRADE_PLAN"}:
            blocked.append(item)
        elif status in sendable_statuses:
            sendable.append(item)
        else:
            risk.append(item)
    return sendable, risk, blocked


def partition_main_blocked_results(
    blocked_results: list[dict[str, Any]],
) -> tuple[
    list[dict[str, Any]],
    list[dict[str, Any]],
]:
    """Split hard-blocked Main records by exact blocker ownership."""
    blocked_rr = [
        item
        for item in blocked_results
        if str(item.get("status", "")) == "BLOCKED_RR"
    ]
    blocked_trade_plan = [
        item
        for item in blocked_results
        if str(item.get("status", ""))
        == "BLOCKED_TRADE_PLAN"
    ]
    return blocked_rr, blocked_trade_plan


def partition_pump_results(
    results: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    sendable = [item for item in results if item.get("sendable", False)]
    risk = [item for item in results if not item.get("sendable", False)]
    return sendable, risk



def _event_window(row: pd.Series) -> tuple[pd.Timestamp, pd.Timestamp]:
    open_time = pd.Timestamp(row["open_time"])
    close_time = pd.Timestamp(row["close_time"])
    return open_time, close_time


def resolve_watch_plan_exact_1m(
    client: BinancePublicClient,
    symbol: str,
    future: pd.DataFrame,
    entry_price: float,
    stop_price: float,
    target_price: float,
) -> dict[str, Any]:
    """Resolve a 1M replay and use ordered aggTrades on event candles."""
    filled_at: Optional[str] = None

    for _, row in future.iterrows():
        high = float(row["high"])
        low = float(row["low"])
        open_time, close_time = _event_window(row)

        if filled_at is None:
            if low <= stop_price and high < entry_price:
                return {
                    "outcome": "INVALID_BEFORE_FILL",
                    "entry_time": None,
                    "event_time": close_time.isoformat(),
                    "invalidated_at": close_time.isoformat(),
                    "resolution": "1m",
                    "event_candle_open": open_time.isoformat(),
                }
            if high < entry_price:
                continue
            trades = client.get_aggregate_trades_between_paginated(
                symbol=symbol,
                start=open_time,
                end=close_time,
            )
            exact = resolve_trade_sequence(
                trades=trades,
                entry_price=entry_price,
                stop_price=stop_price,
                target_price=target_price,
            )
            exact["resolution"] = "aggTrades"
            exact["event_candle_open"] = open_time.isoformat()
            if exact["outcome"] == "FILLED_NO_EVENT":
                filled_at = exact["entry_time"]
                continue
            if exact["outcome"] == "NO_FILL":
                return {
                    "outcome": "AMBIGUOUS_AGG_TRADES_GAP",
                    "entry_time": None,
                    "event_time": close_time.isoformat(),
                    "resolution": "aggTrades",
                    "event_candle_open": open_time.isoformat(),
                }
            return exact

        stop_hit = low <= stop_price
        target_hit = high >= target_price
        if not stop_hit and not target_hit:
            continue

        trades = client.get_aggregate_trades_between_paginated(
            symbol=symbol,
            start=open_time,
            end=close_time,
        )
        exact = resolve_trade_sequence(
            trades=trades,
            entry_price=entry_price,
            stop_price=stop_price,
            target_price=target_price,
            already_filled=True,
            initial_entry_time=filled_at,
        )
        exact["resolution"] = "aggTrades"
        exact["event_candle_open"] = open_time.isoformat()
        if exact["outcome"] in {"STOP_FIRST", "TARGET_FIRST"}:
            return exact

        # OHLC says an event occurred but aggregate-trade rows are incomplete.
        if stop_hit and target_hit:
            fallback = "AMBIGUOUS_AGG_TRADES_GAP"
        elif stop_hit:
            fallback = "STOP_FIRST"
        else:
            fallback = "TARGET_FIRST"
        return {
            "outcome": fallback,
            "entry_time": filled_at,
            "event_time": close_time.isoformat(),
            "resolution": "1m_fallback",
            "event_candle_open": open_time.isoformat(),
        }

    if filled_at is None:
        return {
            "outcome": "NO_FILL",
            "entry_time": None,
            "event_time": None,
            "resolution": "1m",
        }
    return {
        "outcome": "FILLED_NO_EVENT",
        "entry_time": filled_at,
        "event_time": None,
        "resolution": "1m",
    }


def resolve_watch_plan_adaptive(
    client: BinancePublicClient,
    symbol: str,
    start: pd.Timestamp,
    end: pd.Timestamp,
    entry_price: float,
    stop_price: float,
    target_price: float,
) -> dict[str, Any]:
    """Resolve at 1H/15M, then use 1M plus aggTrades when ambiguous."""
    last_result: dict[str, Any] = {
        "outcome": "NO_DATA",
        "entry_time": None,
        "event_time": None,
        "resolution": "none",
    }
    for interval in ("1h", "15m"):
        future = client.get_klines_between_paginated(
            symbol=symbol,
            interval=interval,
            start=start,
            end=end,
        )
        if future.empty:
            continue
        last_result = resolve_watch_plan(
            future,
            entry_price=entry_price,
            stop_price=stop_price,
            target_price=target_price,
        )
        last_result["resolution"] = interval
        if not str(last_result["outcome"]).startswith("AMBIGUOUS"):
            return last_result

    future_1m = client.get_klines_between_paginated(
        symbol=symbol,
        interval="1m",
        start=start,
        end=end,
    )
    if future_1m.empty:
        return last_result
    return resolve_watch_plan_exact_1m(
        client=client,
        symbol=symbol,
        future=future_1m,
        entry_price=entry_price,
        stop_price=stop_price,
        target_price=target_price,
    )

def _optional_execution_frame(
    client: BinancePublicClient,
    symbol: str,
    interval: str,
    context: EvaluationContext,
    snapshot: Optional[SymbolMarketSnapshot] = None,
) -> pd.DataFrame:
    """Load an execution frame fail-soft after a candidate merits deeper work."""
    if snapshot is not None:
        existing = snapshot.frames.get(interval)
        if isinstance(existing, pd.DataFrame) and not existing.empty:
            return existing
    try:
        frame = client.get_klines(
            symbol,
            interval,
            int(CONFIG.get("PREPLAN_EXECUTION_KLINE_LIMIT", 160)),
            context.as_of,
        )
        if isinstance(frame, pd.DataFrame):
            # The full live market gate is enforced by analyze_coin() and
            # revalidate_candidate(), where ticker exchange-status metadata is
            # available. Keep this helper fail-soft for historical/synthetic
            # callers that intentionally use fixed point-in-time frames.
            return frame
    except Exception as exc:
        LOGGER.debug(
            "Execution frame %s unavailable for %s: %s",
            interval,
            symbol,
            exc,
        )
    return pd.DataFrame()


def analyze_coin(
    client: BinancePublicClient,
    symbol: str,
    ticker: dict[str, Any],
    context: EvaluationContext,
    snapshot: Optional[SymbolMarketSnapshot] = None,
    admission: Optional[dict[str, Any]] = None,
    diagnostic: bool = False,
) -> Optional[dict[str, Any]]:
    diagnostic = bool(
        diagnostic
        or (admission or {}).get("diagnostic_requested", False)
    )
    quote_volume = float(ticker.get("quoteVolume", 0) or 0)
    change_24h = float(ticker.get("priceChangePercent", 0) or 0)
    base = symbol[: -len(CONFIG["QUOTE_ASSET"])]
    volume_threshold = admission_volume_threshold(admission)

    def reject(
        failed_stage: str,
        blockers: list[str],
        *,
        lane_results: Optional[dict[str, Any]] = None,
        feature_snapshot: Optional[dict[str, Any]] = None,
        extra: Optional[dict[str, Any]] = None,
    ) -> Optional[dict[str, Any]]:
        if not diagnostic:
            return None
        price = float(ticker.get("lastPrice", 0.0) or 0.0)
        return {
            "schema_version": VERSION,
            "score_schema_version": SCORE_SCHEMA_VERSION,
            "diagnostic_only": True,
            "diagnostic_reason": failed_stage,
            "status": "NO_CANDIDATE_AT_CHECKPOINT",
            "symbol": symbol,
            "best_mode": "NONE",
            "score": 0.0,
            "price": price,
            "change_24h": round(change_24h, 4),
            "vol_24h_m": round(quote_volume / 1e6, 6),
            "snapshot_as_of": context.as_of.isoformat(),
            "closed_candle_only": True,
            "failed_stage": failed_stage,
            "blockers": list(blockers),
            "lane_results": dict(lane_results or {}),
            "feature_snapshot": dict(feature_snapshot or {}),
            "main_admission_source": str(
                (admission or {}).get(
                    "source",
                    "LEGACY_STATIC_MAIN",
                )
            ),
            "smc_evaluated": False,
            "smc_confluence": {
                "enabled": bool(CONFIG.get("SMC_SHADOW_ENABLED", True)),
                "available": False,
                "reason": "NOT_EVALUATED_BEFORE_FAILED_STAGE",
            },
            "support_resistance": {
                "available": False,
                "reason": "NOT_EVALUATED_BEFORE_FAILED_STAGE",
            },
            **dict(extra or {}),
        }

    market_guard = (
        evaluate_live_ticker_guard(
            ticker,
            validated_at=context.as_of,
            quote_asset=str(CONFIG.get("QUOTE_ASSET", "USDT")),
        )
        if not context.historical
        else {
            "applicable": False,
            "passed": True,
            "reason": "HISTORICAL_CONTEXT",
            "checks": {},
        }
    )
    if market_guard.get("applicable") and not market_guard.get("passed", False):
        return reject(
            "SPOT_MARKET_GATE",
            [str(market_guard.get("reason", "SPOT_MARKET_GUARD_FAILED"))],
            extra={"market_guard": market_guard},
        )

    if quote_volume < volume_threshold or abs(change_24h) > 60:
        blockers = []
        if quote_volume < volume_threshold:
            blockers.append("QUOTE_VOLUME_BELOW_ADMISSION")
        if abs(change_24h) > 60:
            blockers.append("ABS_CHANGE_24H_ABOVE_60")
        return reject("UNIVERSE_GATE", blockers)
    if snapshot is None:
        frames = {
            "1d": client.get_klines(symbol, "1d", CONFIG["KLINE_1D_LIMIT"], context.as_of),
            "4h": client.get_klines(symbol, "4h", CONFIG["KLINE_4H_LIMIT"], context.as_of),
            "1h": client.get_klines(symbol, "1h", CONFIG["KLINE_1H_LIMIT"], context.as_of),
            "15m": client.get_klines(symbol, "15m", CONFIG["KLINE_15M_LIMIT"], context.as_of),
        }
    else:
        frames = {
            interval: snapshot.frame(interval)
            for interval in ("1d", "4h", "1h", "15m")
        }
    if any(len(frame) < 60 for frame in frames.values()):
        return reject(
            "MARKET_DATA_GATE",
            [
                (
                    f"INSUFFICIENT_{interval.upper()}_BARS="
                    f"{len(frame)}"
                )
                for interval, frame in frames.items()
                if len(frame) < 60
            ],
        )
    market_data_freshness = (
        evaluate_frame_set_freshness(frames, as_of=context.as_of)
        if (
            not context.historical
            and bool(market_guard.get("applicable"))
        )
        else {
            "passed": True,
            "failed_intervals": [],
            "frames": {},
            "reason": (
                "HISTORICAL_CONTEXT"
                if context.historical
                else "MARKET_GUARD_NOT_APPLICABLE"
            ),
        }
    )
    if not market_data_freshness.get("passed", False):
        return reject(
            "MARKET_DATA_FRESHNESS_GATE",
            [
                f"STALE_{interval.upper()}_CANDLE"
                for interval in market_data_freshness.get("failed_intervals", [])
            ],
            extra={
                "market_guard": market_guard,
                "market_data_freshness": market_data_freshness,
            },
        )
    df_1d, df_4h, df_1h, df_15m = frames["1d"], frames["4h"], frames["1h"], frames["15m"]
    latest_close = float(df_15m["close"].iloc[-1])
    closed_24h = df_1h.tail(25)
    if len(closed_24h) >= 25:
        first_24h_close = float(closed_24h["close"].iloc[0])
        change_24h = (float(closed_24h["close"].iloc[-1]) / first_24h_close - 1.0) * 100.0 if first_24h_close else 0.0
        quote_volume = float(closed_24h["quote_volume"].iloc[1:].sum())
    if quote_volume < volume_threshold:
        return reject(
            "CLOSED_VOLUME_GATE",
            ["CLOSED_QUOTE_VOLUME_BELOW_ADMISSION"],
        )
    rsi = {
        tf: last_finite(calc_rsi(frame["close"], CONFIG["RSI_PERIOD"]))
        for tf, frame in frames.items()
    }
    if any(value is None for value in rsi.values()):
        return reject(
            "INDICATOR_GATE",
            [
                f"RSI_UNAVAILABLE_{tf.upper()}"
                for tf, value in rsi.items()
                if value is None
            ],
        )
    k_1h, _ = calc_stochrsi(df_1h["close"])
    k_15m, _ = calc_stochrsi(df_15m["close"])
    stoch_1h, stoch_15m = last_finite(k_1h), last_finite(k_15m)
    if stoch_1h is None or stoch_15m is None:
        blockers = []
        if stoch_1h is None:
            blockers.append("STOCH_1H_UNAVAILABLE")
        if stoch_15m is None:
            blockers.append("STOCH_15M_UNAVAILABLE")
        return reject("INDICATOR_GATE", blockers)
    phase_15m = recent_impulse_phase(df_15m)
    features: dict[str, Any] = {
        "rsi_1d": float(rsi["1d"]), "rsi_4h": float(rsi["4h"]),
        "rsi_1h": float(rsi["1h"]), "rsi_15m": float(rsi["15m"]),
        "stoch_1h": stoch_1h, "stoch_15m": stoch_15m,
        "ema_4h": calc_ema_stack(df_4h), "ema_1h": calc_ema_stack(df_1h),
        "hhll_4h": detect_hhll(df_4h, 5, 3), "hhll_1h": detect_hhll(df_1h, 4, 3),
        "volume_4h": analyze_volume(df_4h),
        "vwap": calc_vwap(df_1h), "cvd": calc_cvd(df_4h),
        "bbw": calc_bbw(df_4h), "obv": calc_obv(df_4h),
        "pullback_trigger": pullback_trigger(df_15m),
        "breakout": breakout_context(df_4h),
        "continuation_reclaim": detect_continuation_reclaim(
            df_15m=df_15m,
            df_1h=df_1h,
            htf_structure=detect_hhll(df_4h, 5, 3)["structure"],
            htf_alignment=calc_ema_stack(df_4h)["alignment"],
            phase=phase_15m,
        ),
        "initial_impulse_15m": detect_initial_impulse_15m(
            df_15m=df_15m,
            htf_structure=detect_hhll(df_4h, 5, 3)["structure"],
            htf_alignment=calc_ema_stack(df_4h)["alignment"],
        ),
        "recent_impulse_phase": phase_15m,
        "gainer_persistence": dict(ticker.get("_gainer_persistence", {}) or {}),
        "quote_volume": quote_volume, "change_24h": change_24h,
    }
    lane_results = {
        "PULLBACK": check_pullback(features),
        "BREAKOUT": check_breakout(features),
        "VOL_ANOMALY": check_vol_anomaly(features),
        "CONTINUATION_RECLAIM": (
            check_continuation_reclaim(features)
        ),
        "INITIAL_IMPULSE_15M": (
            check_initial_impulse(features)
        ),
    }
    eligible = {name: result for name, result in lane_results.items() if result["eligible"]}
    if not eligible:
        execution_5m = _optional_execution_frame(
            client, symbol, "5m", context, snapshot
        ) if diagnostic else pd.DataFrame()
        internal_frame = execution_5m if not execution_5m.empty else df_15m
        diagnostic_smc = extract_smc_confluence(
            {
                "hhll_1h": features["hhll_1h"],
                "ema_1h": features["ema_1h"],
                "hhll_4h": features["hhll_4h"],
                "ema_4h": features["ema_4h"],
            },
            internal_frame,
            df_15m,
        )
        diagnostic_snr = extract_support_resistance(
            {
                "5m": execution_5m,
                "15m": df_15m,
                "1h": df_1h,
                "4h": df_4h,
            },
            entry_reference=latest_close,
        )
        pre_pump = evaluate_pre_pump_structure(
            current_price=latest_close,
            features=features,
            smc=diagnostic_smc,
            support_resistance=diagnostic_snr,
        )
        if pre_pump.get("eligible"):
            pre_pump_entry = latest_close
            trade_ref = ensure_plan_blockers(structural_trade_reference(
                entry=pre_pump_entry,
                base=base,
                df_1h=df_1h,
                df_4h=df_4h,
                df_1d=df_1d,
                df_15m=df_15m,
                fallback_target_pct=5.0,
                mode=PRE_PUMP_MODE,
                support_resistance=diagnostic_snr,
            ))
            zone_below = float(CONFIG["PRE_PUMP_ENTRY_ZONE_BELOW_PCT"]) / 100.0
            zone_above = float(CONFIG["PRE_PUMP_ENTRY_ZONE_ABOVE_PCT"]) / 100.0
            trade_ref["entry_zone"] = [
                round(pre_pump_entry * (1.0 - zone_below), 10),
                round(pre_pump_entry * (1.0 + zone_above), 10),
            ]
            trade_ref["entry_reference"] = round(pre_pump_entry, 10)
            trade_ref["trigger_source"] = "PRE_PUMP_FRESH_INTERNAL_BOS"
            trade_ref["pre_pump_trigger_reference"] = pre_pump.get(
                "trigger_reference"
            )
            trade_ref = ensure_plan_blockers(trade_ref)
            trade_ref["complete"] = bool(
                trade_ref.get("complete", False) and not trade_ref.get("plan_blockers")
            )
            status = str(pre_pump.get("status") or PRE_PUMP_WATCH)
            if status == "WAIT_TRIGGER" and not trade_ref.get("complete", False):
                status = PRE_PUMP_WATCH
            legacy_blockers = sorted({
                blocker
                for result in lane_results.values()
                for blocker in result.get("blockers", [])
            })
            return attach_plan_generation({
                "schema_version": VERSION,
                "score_schema_version": SCORE_SCHEMA_VERSION,
                "diagnostic_only": False,
                "diagnostic_promoted": True,
                "promotion_source": "GAINER_DIAGNOSTIC_PRE_PUMP_STRUCTURE",
                "main_admission_source": str(
                    (admission or {}).get("source", "GAINER_DIAGNOSTIC_ADMISSION")
                ),
                "main_admission": {
                    **dict(admission or {}),
                    "actual_closed_quote_volume_usdt": round(quote_volume, 8),
                    "actual_volume_pass": quote_volume >= volume_threshold,
                    "promoted_by": PRE_PUMP_MODE,
                },
                "snapshot_as_of": context.as_of.isoformat(),
                "closed_candle_only": True,
                "market_guard": market_guard,
                "market_data_freshness": market_data_freshness,
                "symbol": symbol,
                "modes": {PRE_PUMP_MODE: status},
                "best_mode": PRE_PUMP_MODE,
                "status": status,
                "score": round(
                    50.0
                    + float(diagnostic_smc.get("structure_score", 0) or 0) * 5.0
                    + float(diagnostic_smc.get("execution_readiness_score", 0) or 0) * 5.0,
                    3,
                ),
                "score_components": {
                    "smc_structure": diagnostic_smc.get("structure_score"),
                    "execution_readiness": diagnostic_smc.get(
                        "execution_readiness_score"
                    ),
                    "snr_room": diagnostic_snr.get(
                        "nearest_resistance_room_pct"
                    ),
                },
                "price": latest_close,
                "change_24h": round(change_24h, 3),
                "vol_24h_m": round(quote_volume / 1e6, 4),
                "rsi_1d": round(features["rsi_1d"], 2),
                "rsi_4h": round(features["rsi_4h"], 2),
                "rsi_1h": round(features["rsi_1h"], 2),
                "rsi_15m": round(features["rsi_15m"], 2),
                "stoch_1h": round(stoch_1h, 2),
                "stoch_15m": round(stoch_15m, 2),
                "ema_4h": features["ema_4h"],
                "ema_1h": features["ema_1h"],
                "hhll_4h": features["hhll_4h"],
                "hhll_1h": features["hhll_1h"],
                "volume_4h": features["volume_4h"],
                "vwap": features["vwap"],
                "cvd": features["cvd"],
                "bbw": features["bbw"],
                "obv": features["obv"],
                "pullback_trigger": features["pullback_trigger"],
                "breakout": features["breakout"],
                "continuation_reclaim": features["continuation_reclaim"],
                "initial_impulse_15m": features["initial_impulse_15m"],
                "recent_impulse_phase": features["recent_impulse_phase"],
                "gainer_persistence": features["gainer_persistence"],
                "pre_pump_structure": pre_pump,
                "legacy_lane_blockers": legacy_blockers,
                "smc_evaluated": True,
                "smc_confluence": diagnostic_smc,
                "support_resistance": diagnostic_snr,
                "execution_frame_source": (
                    "5m" if not execution_5m.empty else "15m_fallback"
                ),
                "trade_reference": trade_ref,
                "trade_plan_evidence": trade_plan_evidence({
                    "trade_reference": trade_ref,
                    "recent_impulse_phase": features["recent_impulse_phase"],
                }),
                "plan_blockers": list(trade_ref.get("plan_blockers", [])),
                "lane_results": {
                    **lane_results,
                    PRE_PUMP_MODE: {
                        "eligible": True,
                        "score": pre_pump.get("execution_readiness_score", 0),
                        "status": status,
                        "blockers": pre_pump.get("blockers", []),
                    },
                },
                "sendable": status in {
                    "WAIT_TRIGGER", "WAIT_RETEST", PRE_PUMP_WATCH, PRE_PUMP_ARMED,
                },
            })
        return reject(
            "LANE_ELIGIBILITY_GATE",
            sorted({
                blocker
                for result in lane_results.values()
                for blocker in result.get("blockers", [])
            }),
            lane_results={
                **lane_results,
                PRE_PUMP_MODE: {
                    "eligible": False,
                    "score": 0.0,
                    "status": "REJECT",
                    "blockers": pre_pump.get("blockers", []),
                },
            },
            feature_snapshot={
                "pullback_trigger": features["pullback_trigger"],
                "continuation_reclaim": features["continuation_reclaim"],
                "initial_impulse_15m": features["initial_impulse_15m"],
                "recent_impulse_phase": features["recent_impulse_phase"],
                "ema_4h": features["ema_4h"],
                "hhll_4h": features["hhll_4h"],
                "rsi_1d": features["rsi_1d"],
                "rsi_4h": features["rsi_4h"],
                "rsi_1h": features["rsi_1h"],
                "rsi_15m": features["rsi_15m"],
                "pre_pump_structure": pre_pump,
            },
            extra={
                "smc_evaluated": True,
                "smc_confluence": diagnostic_smc,
                "support_resistance": diagnostic_snr,
                "execution_frame_source": (
                    "5m" if not execution_5m.empty else "15m_fallback"
                ),
            },
        )
    best_lane, best = max(eligible.items(), key=lambda item: item[1]["score"])
    bonus = 10.0 if len(eligible) > 1 else 0.0
    if features["hhll_1h"]["structure"] == "UPTREND":
        bonus += 5.0
    elif features["hhll_1h"]["structure"] in {"DOWNTREND", "DISTRIBUTION"}:
        bonus -= 5.0
    breakout_level = features["breakout"].get("resistance") if best_lane == "BREAKOUT" else None
    strategy_entry_reference = latest_close
    if best_lane == "CONTINUATION_RECLAIM":
        strategy_entry_reference = float(
            features["continuation_reclaim"].get(
                "micro_lh",
                latest_close,
            )
        )
    elif best_lane == "INITIAL_IMPULSE_15M":
        strategy_entry_reference = float(
            features["initial_impulse_15m"].get(
                "trigger_reference",
                latest_close,
            )
        )
    preplan_context = {
        "hhll_1h": features["hhll_1h"],
        "ema_1h": features["ema_1h"],
        "hhll_4h": features["hhll_4h"],
        "ema_4h": features["ema_4h"],
    }
    execution_5m = _optional_execution_frame(
        client, symbol, "5m", context, snapshot
    )
    internal_frame = execution_5m if not execution_5m.empty else df_15m
    smc_confluence = extract_smc_confluence(
        preplan_context,
        internal_frame,
        df_15m,
    )
    support_resistance = extract_support_resistance(
        {
            "5m": execution_5m,
            "15m": df_15m,
            "1h": df_1h,
            "4h": df_4h,
        },
        entry_reference=strategy_entry_reference,
    )
    trade_ref = ensure_plan_blockers(structural_trade_reference(
        entry=strategy_entry_reference,
        base=base,
        df_1h=df_1h,
        df_4h=df_4h,
        df_1d=df_1d,
        df_15m=df_15m,
        breakout_level=breakout_level,
        fallback_target_pct=(
            7.0 if best_lane == "BREAKOUT" else 5.0
        ),
        mode=best_lane,
        support_resistance=support_resistance,
    ))
    if best_lane == "CONTINUATION_RECLAIM":
        trade_ref["trigger_source"] = "MICRO_LH_RECLAIM"
        trade_ref["micro_lh"] = round(
            strategy_entry_reference,
            10,
        )
    elif best_lane == "INITIAL_IMPULSE_15M":
        trade_ref["trigger_source"] = (
            "INITIAL_IMPULSE_15M_REFERENCE"
        )
        trade_ref["initial_impulse_trigger"] = round(
            strategy_entry_reference,
            10,
        )
    status = best["status"]
    if not trade_ref.get("complete", False):
        status = "BLOCKED_TRADE_PLAN"
    elif (
        float(trade_ref["rr"])
        + float(CONFIG["RR_COMPARISON_EPSILON"])
        < float(CONFIG["RR_MIN"])
    ):
        status = "BLOCKED_RR"
    return attach_plan_generation({
        "schema_version": VERSION,
        "score_schema_version": SCORE_SCHEMA_VERSION,
        "main_admission_source": str(
            (admission or {}).get("source", "LEGACY_STATIC_MAIN")
        ),
        "main_admission": {
            **dict(admission or {
                "source": "LEGACY_STATIC_MAIN",
                "volume_threshold_usdt": float(
                    CONFIG["MIN_VOLUME_USDT"]
                ),
            }),
            "actual_closed_quote_volume_usdt": round(
                quote_volume,
                8,
            ),
            "actual_volume_pass": quote_volume >= volume_threshold,
        },
        "snapshot_as_of": context.as_of.isoformat(),
        "closed_candle_only": True,
        "market_guard": market_guard,
        "market_data_freshness": market_data_freshness,
        "symbol": symbol,
        "modes": {name: value["status"] for name, value in eligible.items()},
        "best_mode": best_lane,
        "status": status,
        "score": round(best["score"] + bonus, 3),
        "score_components": best.get("score_components", {}),
        "price": latest_close,
        "change_24h": round(change_24h, 3),
        "vol_24h_m": round(quote_volume / 1e6, 4),
        "rsi_1d": round(features["rsi_1d"], 2),
        "rsi_4h": round(features["rsi_4h"], 2),
        "rsi_1h": round(features["rsi_1h"], 2),
        "rsi_15m": round(features["rsi_15m"], 2),
        "stoch_1h": round(stoch_1h, 2),
        "stoch_15m": round(stoch_15m, 2),
        "ema_4h": features["ema_4h"],
        "ema_1h": features["ema_1h"],
        "hhll_4h": features["hhll_4h"],
        "hhll_1h": features["hhll_1h"],
        "volume_4h": features["volume_4h"],
        "vwap": features["vwap"],
        "cvd": features["cvd"],
        "bbw": features["bbw"],
        "obv": features["obv"],
        "pullback_trigger": features["pullback_trigger"],
        "breakout": features["breakout"],
        "continuation_reclaim": (
            features["continuation_reclaim"]
        ),
        "initial_impulse_15m": (
            features["initial_impulse_15m"]
        ),
        "recent_impulse_phase": (
            features["recent_impulse_phase"]
        ),
        "smc_evaluated": True,
        "smc_confluence": smc_confluence,
        "support_resistance": support_resistance,
        "execution_frame_source": (
            "5m" if not execution_5m.empty else "15m_fallback"
        ),
        "trade_reference": trade_ref,
        "trade_plan_evidence": trade_plan_evidence({
            "trade_reference": trade_ref,
            "recent_impulse_phase": features["recent_impulse_phase"],
        }),
        "plan_blockers": list(trade_ref.get("plan_blockers", [])),
        "lane_results": lane_results,
    })


def analyze_pump_watch(
    client: BinancePublicClient,
    symbol: str,
    ticker: dict[str, Any],
    context: EvaluationContext,
    snapshot: Optional[SymbolMarketSnapshot] = None,
) -> Optional[dict[str, Any]]:
    current = float(ticker.get("lastPrice", 0) or 0)
    change_24h = float(ticker.get("priceChangePercent", 0) or 0)
    volume_24h = float(ticker.get("quoteVolume", 0) or 0)
    if current <= 0:
        return None
    market_guard = (
        evaluate_live_ticker_guard(
            ticker,
            validated_at=context.as_of,
            quote_asset=str(CONFIG.get("QUOTE_ASSET", "USDT")),
        )
        if not context.historical
        else {
            "applicable": False,
            "passed": True,
            "reason": "HISTORICAL_CONTEXT",
            "checks": {},
        }
    )
    if market_guard.get("applicable") and not market_guard.get("passed", False):
        return None
    try:
        if snapshot is None:
            frames = {
                "1w": client.get_klines(symbol, "1w", 52, context.as_of),
                "1d": client.get_klines(symbol, "1d", 120, context.as_of),
                "4h": client.get_klines(symbol, "4h", 260, context.as_of),
                "1h": client.get_klines(symbol, "1h", 160, context.as_of),
            }
        else:
            frames = {
                interval: snapshot.frame(interval)
                for interval in ("1w", "1d", "4h", "1h")
            }
        if any(len(frame) < 30 for frame in frames.values()):
            return None
        market_data_freshness = (
            evaluate_frame_set_freshness(frames, as_of=context.as_of)
            if not context.historical
            else {"passed": True, "failed_intervals": [], "frames": {}}
        )
        if not market_data_freshness.get("passed", False):
            return None
        df_1w, df_1d, df_4h, df_1h = frames["1w"], frames["1d"], frames["4h"], frames["1h"]
        current = float(df_1h["close"].iloc[-1])
        closed_24h = df_1h.tail(25)
        if len(closed_24h) >= 25:
            first_24h_close = float(closed_24h["close"].iloc[0])
            change_24h = (current / first_24h_close - 1.0) * 100.0 if first_24h_close else 0.0
            volume_24h = float(closed_24h["quote_volume"].iloc[1:].sum())
        if not pump_universe_eligible(change_24h, volume_24h):
            return None

        low_context = point_in_time_52w_low(df_1w, df_1h, context.as_of)
        low_52w = float(low_context["effective_52w_low"])
        high_52w = float(df_1w["high"].max())
        low_distance = float(low_context["distance_pct"])
        high_distance = (current / high_52w - 1.0) * 100.0 if high_52w > 0 else 0.0
        rsi_1d = last_finite(calc_rsi(df_1d["close"])) or 50.0
        rsi_4h = last_finite(calc_rsi(df_4h["close"])) or 50.0
        rsi_1h = last_finite(calc_rsi(df_1h["close"])) or 50.0
        k_1h, _ = calc_stochrsi(df_1h["close"])
        stoch_1h = last_finite(k_1h)
        structure_4h = detect_hhll(df_4h, 2, 3)
        structure_1h = detect_hhll(df_1h, 2, 3)
        volume = analyze_volume(df_4h)
        volume_trend_up = volume["vol_trend"] == "INCREASING"
        ema_4h = calc_ema_stack(df_4h)
        if ema_4h["e13"] is None or ema_4h["e50"] is None:
            return None
        squeeze_pct = abs(ema_4h["e13"] - ema_4h["e50"]) / current * 100.0
        ema_squeeze = squeeze_pct < 3.0
        compressed, compression_ratio = detect_range_compression(df_4h)
        recent_low = float(df_4h["low"].tail(6).min())
        low_bounce = recent_low <= low_52w * 1.05 and current > recent_low * 1.03
        cvd = calc_cvd(df_4h)
        bbw = calc_bbw(df_4h)
        obv = calc_obv(df_4h)
        fast_reload = detect_fast_reload(df_1h)

        structure_4h_name = structure_4h["structure"]
        structure_1h_name = structure_1h["structure"]
        cvd_signal = cvd["cvd_signal"]
        obv_signal = obv["obv_signal"]
        compression_confirmed = (
            ema_squeeze
            or compressed
            or bbw["bbw_signal"] in PUMP_COMPRESSION_SIGNALS
        )

        hard_blockers: list[str] = []
        risk_flags: list[str] = []
        warning_flags: list[str] = []
        fast_reload_detected = bool(fast_reload.get("detected", False))

        if low_distance > CONFIG["PUMP_LOW_52W_DIST_MAX"]:
            hard_blockers.append("OUTSIDE_52W_LOW_RADIUS")
        if structure_4h_name == "DISTRIBUTION":
            hard_blockers.append("HTF_DISTRIBUTION")
        flow_double_distribution = (
            cvd_signal in (PUMP_BEARISH_FLOW_SIGNALS | {"BEARISH_DIVERGENCE"})
            and obv_signal in PUMP_DISTRIBUTION_SIGNALS
        )
        if flow_double_distribution and fast_reload_detected:
            # A closed 4H impulse/retrace can leave lagging CVD/OBV negative
            # while 1H has already formed a tight reload. Keep it sendable only
            # as WAIT_TRIGGER; it is re-gated if price reaches the trigger.
            warning_flags.append("FLOW_DOUBLE_DISTRIBUTION_LAGGING_4H")
        elif flow_double_distribution:
            hard_blockers.append("FLOW_DOUBLE_DISTRIBUTION")
        elif fast_reload_detected:
            if cvd_signal in PUMP_BEARISH_FLOW_SIGNALS:
                warning_flags.append("CVD_SELL_PRESSURE_LAGGING_4H")
            if obv_signal in PUMP_DISTRIBUTION_SIGNALS:
                warning_flags.append("OBV_DISTRIBUTION_LAGGING_4H")
        else:
            if cvd_signal in PUMP_BEARISH_FLOW_SIGNALS:
                hard_blockers.append("CVD_SELL_PRESSURE")
            if obv_signal in PUMP_DISTRIBUTION_SIGNALS:
                hard_blockers.append("OBV_DISTRIBUTION")
        if not compression_confirmed and not fast_reload_detected:
            hard_blockers.append("NO_COMPRESSION_OR_FAST_RELOAD_PATTERN")

        watch_lane = "FAST_RELOAD" if fast_reload_detected else "PUMP_SQUEEZE"
        if structure_4h_name == "DOWNTREND":
            micro_reversal = structure_1h_name in {
                "UPTREND", "UPTREND_WEAK", "ACCUMULATION"
            }
            buyer_confirmation = (
                cvd_signal in {"BUY_PRESSURE", "STRONG_BUY_PRESSURE"}
                or obv_signal == "ACCUMULATION_PROXY"
                or low_bounce
            )
            reload_confirmation = bool(
                fast_reload_detected
                and fast_reload.get("ema13_hold", False)
                and float(fast_reload.get("volume_acceleration", 0.0) or 0.0)
                    >= CONFIG["PUMP_RELOAD_VOLUME_ACCEL_MIN"]
            )
            if not ((micro_reversal and buyer_confirmation) or reload_confirmation):
                hard_blockers.append("DOWNTREND_WITHOUT_REVERSAL_CONFIRMATION")
            watch_lane = "FAST_RELOAD" if reload_confirmation else "REVERSAL_WATCH"

        if cvd_signal == "BEARISH_DIVERGENCE":
            if fast_reload_detected:
                warning_flags.append("CVD_BEARISH_DIVERGENCE_LAGGING_4H")
            else:
                risk_flags.append("CVD_BEARISH_DIVERGENCE")
        if structure_4h_name == "CHOPPY":
            if fast_reload_detected:
                warning_flags.append("HTF_CHOPPY_RELOAD_CONTEXT")
            else:
                risk_flags.append("HTF_CHOPPY")

        if hard_blockers:
            return None

        score = 0
        signals: list[str] = []
        if low_distance <= CONFIG["PUMP_LOW_52W_DIST_MAX"]:
            score += 2; signals.append(f"LOW_52W_PROXIMITY={low_distance:.1f}%")
        if rsi_1d <= 35:
            score += 3; signals.append(f"RSI1D_EXTREME={rsi_1d:.1f}")
        elif rsi_1d <= 45:
            score += 1; signals.append(f"RSI1D_OVERSOLD={rsi_1d:.1f}")
        if volume["vol_ratio"] >= 2.0 and change_24h <= 15:
            score += 3; signals.append(f"VOL4H={volume['vol_ratio']}x")
        elif volume["vol_ratio"] >= 1.5:
            score += 1; signals.append(f"VOL4H={volume['vol_ratio']}x")
        if volume_trend_up:
            score += 2; signals.append("VOLUME_TREND_UP")
        valid_4h = structure_4h_name in {"UPTREND", "UPTREND_WEAK", "ACCUMULATION"}
        valid_1h = structure_1h_name in {"UPTREND", "UPTREND_WEAK", "ACCUMULATION"}
        if not valid_4h and valid_1h:
            score += 3; signals.append("STRUCTURE_DIVERGENCE_4H_TO_1H")
        elif not valid_4h and not valid_1h and rsi_1h < 40:
            score += 1; signals.append("BEARISH_BUT_1H_OVERSOLD")
        if ema_squeeze:
            score += 2; signals.append(f"EMA_SQUEEZE={squeeze_pct:.2f}%")
        if compressed:
            score += 2; signals.append(f"RANGE_COMPRESSION={compression_ratio}")
        if low_bounce:
            score += 3; signals.append("LOW_52W_BOUNCE")
        if rsi_4h <= 35:
            score += 2; signals.append(f"RSI4H_OVERSOLD={rsi_4h:.1f}")
        if stoch_1h is not None and stoch_1h < 25:
            score += 1; signals.append(f"STOCH1H_OVERSOLD={stoch_1h:.1f}")
        if fast_reload_detected:
            score += int(CONFIG["PUMP_RELOAD_SCORE_BONUS"])
            signals.extend([
                f"FAST_RELOAD_IMPULSE={fast_reload['impulse_pct']:.1f}%",
                f"FAST_RELOAD_PULLBACK={fast_reload['pullback_pct']:.1f}%",
                f"FAST_RELOAD_VOLUME_ACCEL={fast_reload['volume_acceleration']:.2f}x",
                f"FAST_RELOAD_ROOM={fast_reload['room_to_high_pct']:.1f}%",
            ])
        if score < CONFIG["PUMP_SCORE_MIN"]:
            return None
        supporting = {
            "cvd": cvd["cvd_signal"],
            "bbw": bbw["bbw_signal"],
            "obv": obv["obv_signal"],
        }
        trade_plan = build_pump_trade_plan(
            df_1h=df_1h,
            current=current,
            recent_high=(
                float(fast_reload["impulse_high"])
                if fast_reload_detected else None
            ),
        )
        if (
            trade_plan["status"] == "READY_CANDIDATE"
            and flow_double_distribution
        ):
            risk_flags.append("FLOW_CONFLICT_AT_TRIGGER")
        if trade_plan["status"] == "AVOID_CHASE":
            risk_flags.append("SEVERE_CHASE")
        entry_reference = float(trade_plan["entry_reference"])
        invalid_reference = float(trade_plan["invalid_below"])
        target_references = [float(item["price"]) for item in trade_plan["targets"]]
        pump_smc_context = {
            "hhll_1h": structure_1h,
            "ema_1h": calc_ema_stack(df_1h),
            "hhll_4h": structure_4h,
            "ema_4h": ema_4h,
        }
        pump_15m = _optional_execution_frame(
            client, symbol, "15m", context, snapshot
        )
        pump_5m = _optional_execution_frame(
            client, symbol, "5m", context, snapshot
        )
        pump_setup_frame = pump_15m if not pump_15m.empty else df_1h
        pump_internal_frame = (
            pump_5m if not pump_5m.empty else pump_setup_frame
        )
        smc_confluence = extract_smc_confluence(
            pump_smc_context,
            pump_internal_frame,
            pump_setup_frame,
        )
        support_resistance = extract_support_resistance(
            {
                "5m": pump_5m,
                "15m": pump_15m,
                "1h": df_1h,
                "4h": df_4h,
            },
            entry_reference=entry_reference,
        )
        return attach_plan_generation({
            "schema_version": VERSION,
            "symbol": symbol,
            "status": (
                "PUMP_WATCH_RISK" if risk_flags else trade_plan["status"]
            ),
            "watch_lane": watch_lane,
            "watchlist_only": True,
            "sendable": not risk_flags,
            "risk_flags": risk_flags,
            "warning_flags": warning_flags,
            "hard_blockers": [],
            "compression_confirmed": compression_confirmed,
            "snapshot_as_of": context.as_of.isoformat(),
            "closed_candle_only": True,
            "market_guard": market_guard,
            "market_data_freshness": market_data_freshness,
            "price": current,
            "change_24h": round(change_24h, 3),
            "vol_24h_m": round(volume_24h / 1e6, 4),
            "rsi_1d": round(rsi_1d, 2),
            "rsi_4h": round(rsi_4h, 2),
            "rsi_1h": round(rsi_1h, 2),
            "stoch_1h": round(stoch_1h, 2) if stoch_1h is not None else None,
            "low_52w": round(low_52w, 10),
            "prior_closed_weekly_low": round(float(low_context["prior_closed_weekly_low"]), 10),
            "current_week_low": round(float(low_context["current_week_low"]), 10),
            "new_52w_low": bool(low_context["new_52w_low"]),
            "low_52w_provenance": low_context["provenance"],
            "high_52w": round(high_52w, 10),
            "low_lookback_weeks": len(df_1w),
            "low_52w_distance_pct": round(low_distance, 3),
            "high_52w_distance_pct": round(high_distance, 3),
            "structure_4h": structure_4h["structure"],
            "structure_1h": structure_1h["structure"],
            "ema_squeeze": ema_squeeze,
            "ema_squeeze_pct": round(squeeze_pct, 3),
            "range_compression": compressed,
            "range_compression_ratio": compression_ratio,
            "low_52w_bounce": low_bounce,
            "core_score": score,
            "core_score_max": CONFIG["PUMP_SCORE_MAX"],
            "core_score_pct": round(score / CONFIG["PUMP_SCORE_MAX"] * 100.0, 2),
            "signals": signals,
            "supporting_features": supporting,
            "fast_reload": fast_reload,
            "detection_price": current,
            "entry_reference": round(entry_reference, 10),
            "alert_reference": round(entry_reference, 10),
            "invalid_reference": round(invalid_reference, 10),
            "target_references": [round(value, 10) for value in target_references],
            "entry_zone": trade_plan["entry_zone"],
            "invalid_below": trade_plan["invalid_below"],
            "targets": trade_plan["targets"],
            "trade_plan": trade_plan,
            "smc_evaluated": True,
            "smc_confluence": smc_confluence,
            "support_resistance": support_resistance,
            "execution_frame_source": (
                "5m" if not pump_5m.empty else (
                    "15m" if not pump_15m.empty else "1h_fallback"
                )
            ),
            "target_policy": "MIN_4PCT_OR_2R_STRUCTURAL_WATCH_PLAN",
        })
    except Exception as exc:  # explicit observability; no silent failure
        LOGGER.exception("Pump Watch gagal untuk %s: %s", symbol, exc)
        return None


def flatten_for_csv(record: dict[str, Any]) -> dict[str, Any]:
    flat: dict[str, Any] = {}
    for key, value in record.items():
        if isinstance(value, (dict, list, tuple)):
            flat[key] = json.dumps(value, ensure_ascii=False, sort_keys=True)
        else:
            flat[key] = value
    return flat





def _main_diagnostic_table(
    rows_source: list[dict[str, Any]],
    title: str,
) -> None:
    if not rows_source:
        return
    limit = int(CONFIG["MAIN_DIAGNOSTIC_TOP_N"])
    rows = []
    for item in rows_source[:limit]:
        ref = item.get("trade_reference", {})
        rows.append([
            item.get("symbol", "-"),
            item.get("best_mode", "-"),
            item.get("status", "-"),
            f"{float(item.get('score', 0) or 0):.1f}",
            f"1:{float(ref.get('rr', 0) or 0):.2f}",
            main_result_reason(item),
        ])
    print(f"\n{title}")
    print(tabulate(
        rows,
        headers=[
            "Symbol",
            "Mode",
            "Status",
            "Score",
            "R:R",
            "Reason",
        ],
        tablefmt="rounded_outline",
    ))
    if len(rows_source) > limit:
        print(
            f"... {len(rows_source) - limit} row tambahan "
            "tersimpan pada output JSON/CSV."
        )


def print_main_results(results: list[dict[str, Any]]) -> None:
    sendable, risk, blocked = partition_main_results(results)
    blocked_rr, blocked_trade_plan = (
        partition_main_blocked_results(blocked)
    )
    if not sendable:
        print("\nTidak ada kandidat Jalur 1-3 sendable.")
    else:
        rows = []
        for item in sendable[: CONFIG["TOP_N"]]:
            ref = item["trade_reference"]
            rows.append([
                item["symbol"], item["best_mode"], item["status"],
                f"{item['score']:.1f}", f"{item['price']:.8g}",
                f"{item['change_24h']:+.2f}%",
                item["hhll_4h"]["structure"],
                item["ema_4h"]["alignment"],
                item["cvd"]["cvd_signal"],
                item["bbw"]["bbw_signal"],
                f"1:{ref['rr']:.2f}",
            ])
        print("\n" + tabulate(rows, headers=[
            "Symbol", "Mode", "Status", "Score", "Price", "Chg24",
            "HHLL4H", "EMA4H", "CVD", "BBW", "R:R",
        ], tablefmt="rounded_outline"))

    _main_diagnostic_table(
        risk,
        f"MAIN RISK — {len(risk)} kandidat tidak sendable",
    )
    _main_diagnostic_table(
        blocked_trade_plan,
        (
            "MAIN BLOCKED TRADE PLAN — "
            f"{len(blocked_trade_plan)} kandidat"
        ),
    )
    _main_diagnostic_table(
        blocked_rr,
        f"MAIN BLOCKED R:R — {len(blocked_rr)} kandidat",
    )


def print_pump_results(
    results: list[dict[str, Any]],
    *,
    table_mode: Optional[str] = None,
    terminal_width: Optional[int] = None,
) -> None:
    sendable, risk = partition_pump_results(results)
    if not sendable:
        print("\nTidak ada kandidat Pump Watch sendable.")
    else:
        selected = sendable[: CONFIG["PUMP_TOP_N"]]
        rendered, resolved_mode, width = render_pump_results(
            selected,
            requested_mode=table_mode,
            explicit_width=terminal_width,
        )
        print(
            f"\nPump table mode={resolved_mode} "
            f"terminal_width={width}"
        )
        print(rendered)
        if len(sendable) > len(selected):
            print(
                f"... {len(sendable) - len(selected)} kandidat "
                "sendable tambahan tersimpan di output JSON/CSV."
            )
    if risk:
        print(
            f"pump_risk={len(risk)} "
            "(disimpan terpisah, tidak sendable)"
        )



def canonical_ready_payload(record: dict[str, Any]) -> dict[str, Any]:
    """Return one flat canonical READY object for output and streams.

    Full evaluator records may contain the canonical object as a nested field,
    but READY artifacts must contain exactly one representation per signal.
    """
    signal = copy.deepcopy(record.get("canonical_signal") or {})
    if not signal:
        return {}
    signal["status"] = "READY_SIGNAL"
    signal["signal_status"] = "READY_SIGNAL"
    signal["source_lane"] = (
        "PUMP" if record.get("watch_lane") else "MAIN"
    )
    signal.setdefault("best_mode", record.get("best_mode") or record.get("watch_lane"))
    signal.setdefault("plan_generation_id", record.get("plan_generation_id"))
    signal.setdefault("state_key", record.get("state_key"))
    signal.setdefault("episode_id", record.get("episode_id"))
    signal.setdefault("signal_generation", int(record.get("plan_generation_number", 1) or 1))
    signal.setdefault("gainer_persistence", record.get("gainer_persistence") or {})
    signal.setdefault("pre_pump_structure", record.get("pre_pump_structure") or {})
    return signal

def ready_signals(
    main_results: list[dict[str, Any]],
    pump_results: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    return [
        record
        for record in (main_results + pump_results)
        if record.get("status") == "READY_SIGNAL"
        and record.get("canonical_signal")
    ]


def print_ready_signals(
    main_results: list[dict[str, Any]],
    pump_results: list[dict[str, Any]],
) -> None:
    signals = ready_signals(main_results, pump_results)
    if not signals:
        print("\nTidak ada READY_SIGNAL yang lolos revalidasi.")
        return
    rows = []
    for record in signals:
        signal = record["canonical_signal"]
        rows.append([
            signal["symbol"],
            signal["lane"],
            f"{signal['entry_zone'][0]:.8g}–{signal['entry_zone'][1]:.8g}",
            f"{signal['invalid_below']:.8g}",
            f"{signal['targets'][0]['price']:.8g}",
            f"1:{signal['rr']:.2f}",
            signal["trigger_closed_at"],
        ])
    print("\n" + tabulate(
        rows,
        headers=[
            "Symbol", "Lane", "Entry Zone", "Invalid",
            "TP1", "R:R", "Trigger Closed",
        ],
        tablefmt="rounded_outline",
    ))



def scan_one_symbol(
    client: BinancePublicClient,
    symbol: str,
    context: EvaluationContext,
    run_main: bool,
    run_pump: bool,
    replay_hours: int = 0,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    ticker = ticker_from_history(client, symbol, context.as_of) if context.historical else next(
        (item for item in client.get_all_tickers(CONFIG["QUOTE_ASSET"]) if item["symbol"] == symbol), None
    )
    if ticker is None:
        raise RuntimeError(f"Ticker {symbol} tidak ditemukan")
    main_results: list[dict[str, Any]] = []
    pump_results: list[dict[str, Any]] = []
    expiry = (
        context.as_of + pd.to_timedelta(int(replay_hours), unit="h")
        if context.historical and replay_hours > 0
        else None
    )
    if run_main:
        result = analyze_coin(
            client,
            symbol,
            ticker,
            context,
            diagnostic=expiry is not None,
        )
        if result:
            if expiry is not None:
                result = replay_record_to_historical_ready(
                    client=client,
                    record=result,
                    source_lane="MAIN",
                    detection_at=context.as_of,
                    plan_valid_until=expiry,
                )
                result["replay_hours"] = replay_hours
            main_results.append(result)
    if run_pump:
        result = analyze_pump_watch(client, symbol, ticker, context)
        if result:
            if expiry is not None:
                result = replay_record_to_historical_ready(
                    client=client,
                    record=result,
                    source_lane="PUMP",
                    detection_at=context.as_of,
                    plan_valid_until=expiry,
                )
                result["replay_hours"] = replay_hours
            pump_results.append(result)
    return main_results, pump_results


def select_pump_candidates(
    candidates: list[dict[str, Any]],
    limit: Optional[int],
) -> list[dict[str, Any]]:
    """Select a diversified Pump Watch universe when an explicit cap is used.

    Production default is uncapped. A cap is split across liquidity, early
    gain, intraday reload-range and deterministic coverage lanes so low-volume
    early movers are not removed by a single quote-volume ranking.
    """
    if not limit or limit >= len(candidates):
        return sorted(
            candidates,
            key=lambda item: float(item.get("quoteVolume", 0) or 0),
            reverse=True,
        )

    limit = max(1, int(limit))
    quotas = {
        "liquid": max(1, round(limit * 0.40)),
        "early_gain": max(1, round(limit * 0.25)),
        "reload_range": max(1, round(limit * 0.25)),
    }

    def change(item: dict[str, Any]) -> float:
        return float(item.get("priceChangePercent", 0) or 0)

    def reload_range_score(item: dict[str, Any]) -> float:
        high = float(item.get("highPrice", 0) or 0)
        low = float(item.get("lowPrice", 0) or 0)
        current = float(item.get("lastPrice", 0) or 0)
        if low <= 0 or high <= 0 or current <= 0:
            return -999.0
        range_pct = (high / low - 1.0) * 100.0
        pullback_pct = max(0.0, (1.0 - current / high) * 100.0)
        # Prefer an already-observed impulse followed by a controlled reload.
        return range_pct + min(pullback_pct, 12.0)

    lanes = [
        sorted(
            candidates,
            key=lambda item: float(item.get("quoteVolume", 0) or 0),
            reverse=True,
        )[: quotas["liquid"]],
        sorted(
            [item for item in candidates if -2.0 <= change(item) <= 15.0],
            key=lambda item: change(item),
            reverse=True,
        )[: quotas["early_gain"]],
        sorted(candidates, key=reload_range_score, reverse=True)[: quotas["reload_range"]],
    ]
    selected: dict[str, dict[str, Any]] = {}
    for lane in lanes:
        for item in lane:
            selected.setdefault(str(item["symbol"]), item)

    # Deterministic fill prevents unstable membership across repeated scans.
    for item in sorted(candidates, key=lambda row: str(row["symbol"])):
        selected.setdefault(str(item["symbol"]), item)
        if len(selected) >= limit:
            break
    return list(selected.values())[:limit]




def _prepare_incremental_output(
    output_dir: Optional[Path],
) -> dict[str, Optional[Path]]:
    if output_dir is None:
        return {
            "screened": None,
            "finalized": None,
            "ready": None,
            "progress": None,
            "metrics": None,
        }
    output_dir.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Optional[Path]] = {
        "screened": output_dir / "scan_incremental_v3_3.jsonl",
        "finalized": output_dir / "signal_incremental_v3_3.jsonl",
        "ready": output_dir / "ready_signal_stream_v3_3.jsonl",
        "progress": output_dir / "scan_progress_v3_3.json",
        "metrics": output_dir / "hasil_scan_metrics_v3_3.json",
    }
    for path in paths.values():
        if path is not None:
            path.unlink(missing_ok=True)
    return paths


def _append_jsonl(
    path: Optional[Path],
    payload: dict[str, Any],
) -> None:
    if path is None:
        return
    with path.open("a", encoding="utf-8") as handle:
        handle.write(
            json.dumps(payload, ensure_ascii=False) + "\n"
        )


def _write_stream_progress(
    path: Optional[Path],
    *,
    scan_completed: int,
    scan_total: int,
    revalidation_submitted: int,
    revalidation_completed: int,
    ready_signal_count: int,
    started_at: pd.Timestamp,
    phase: str,
    scan_metrics: dict[str, Any],
) -> None:
    if path is None:
        return
    progress = {
        # Compatibility fields retained.
        "completed": scan_completed,
        "total": scan_total,
        "percent": (
            round(scan_completed / scan_total * 100.0, 2)
            if scan_total else 100.0
        ),
        "scan_completed": scan_completed,
        "scan_total": scan_total,
        "revalidation_submitted": revalidation_submitted,
        "revalidation_completed": revalidation_completed,
        "ready_signal_count": ready_signal_count,
        "phase": phase,
        "universe": dict(scan_metrics.get("universe", {})),
        "main": dict(scan_metrics["main"]),
        "pump": dict(scan_metrics["pump"]),
        "started_at": started_at.isoformat(),
        "updated_at": pd.Timestamp.now(tz="UTC").isoformat(),
    }
    temporary = path.with_suffix(".json.tmp")
    temporary.write_text(
        json.dumps(progress, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    temporary.replace(path)


def run_full_scan(
    client: BinancePublicClient,
    context: EvaluationContext,
    run_main: bool,
    run_pump: bool,
    max_symbols: Optional[int],
    max_pump_symbols: Optional[int] = None,
    max_workers: Optional[int] = None,
    output_dir: Optional[Path] = None,
    revalidation_workers: Optional[int] = None,
    stream_revalidate: bool = True,
    metrics_sink: Optional[dict[str, Any]] = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    if context.historical:
        raise ValueError(
            "Full-market historical scan tidak didukung; "
            "gunakan --symbol bersama --as-of"
        )

    tickers = client.get_all_tickers(CONFIG["QUOTE_ASSET"])
    admission_policy, main_candidates = build_main_admission_policy(
        tickers,
        max_symbols,
    )
    # Persist the complete active Spot universe so inter-scan acceleration can
    # reveal early rotation before a symbol becomes a top gainer.
    ranked_for_persistence = sorted(
        tickers,
        key=lambda row: float(row.get("priceChangePercent", 0.0) or 0.0),
        reverse=True,
    )
    gainer_persistence = (
        update_gainer_persistence(ranked_for_persistence)
        if run_main and ranked_for_persistence else {}
    )
    gainer_diagnostic_base = (
        select_gainer_diagnostic_candidates(tickers)
        if run_main else []
    )
    leader_rotation = (
        build_leader_rotation_candidates(tickers, gainer_persistence)
        if run_main else {
            "candidates": [], "source_counts": {},
            "top10_coverage": "0/0", "top10_gainers": [],
        }
    )
    merged_diagnostics: dict[str, dict[str, Any]] = {
        str(item.get("symbol", "")): dict(item)
        for item in gainer_diagnostic_base
        if str(item.get("symbol", ""))
    }
    for item in leader_rotation.get("candidates", []):
        symbol = str(item.get("symbol", ""))
        if not symbol:
            continue
        if symbol in merged_diagnostics:
            merged_diagnostics[symbol]["_leader_rotation"] = dict(
                item.get("_leader_rotation") or {}
            )
        else:
            merged_diagnostics[symbol] = dict(item)
    gainer_diagnostic_candidates = list(merged_diagnostics.values())
    for item in gainer_diagnostic_candidates:
        symbol = str(item.get("symbol", ""))
        if symbol in gainer_persistence:
            item["_gainer_persistence"] = gainer_persistence[symbol]
    pump_candidates = [
        item for item in tickers
        if pump_universe_eligible(
            float(item.get("priceChangePercent", 0) or 0),
            float(item.get("quoteVolume", 0) or 0),
        )
    ]
    pump_candidates = select_pump_candidates(
        pump_candidates,
        max_pump_symbols,
    )

    main_map = {
        str(item["symbol"]): item
        for item in main_candidates
    }
    main_admission_map = {
        symbol: core_admission_metadata(ticker, admission_policy)
        for symbol, ticker in main_map.items()
    }
    pump_map = {
        str(item["symbol"]): item
        for item in pump_candidates
    }
    gainer_diagnostic_all_map = {
        str(item["symbol"]): item
        for item in gainer_diagnostic_candidates
    }
    gainer_diagnostic_map = {
        symbol: item
        for symbol, item in gainer_diagnostic_all_map.items()
        if symbol not in main_map
    }
    symbols = sorted(
        set(main_map if run_main else {})
        | set(gainer_diagnostic_map if run_main else {})
        | set(pump_map if run_pump else {})
    )
    scan_worker_count = max(
        1,
        int(max_workers or CONFIG["MAX_WORKERS"]),
    )
    revalidation_worker_count = max(
        1,
        int(
            revalidation_workers
            or CONFIG["REVALIDATION_WORKERS"]
        ),
    )

    main_results: list[dict[str, Any]] = []
    pump_results: list[dict[str, Any]] = []
    universe_metrics = admission_policy.universe_metrics()
    universe_metrics["gainer_diagnostic_selected"] = len(gainer_diagnostic_all_map)
    universe_metrics["gainer_diagnostic_incremental_selected"] = len(gainer_diagnostic_map)
    universe_metrics["gainer_diagnostic_total"] = len(gainer_diagnostic_candidates)
    universe_metrics["leader_rotation_selected"] = len(
        leader_rotation.get("candidates", [])
    )
    universe_metrics["leader_rotation_source_counts"] = dict(
        leader_rotation.get("source_counts", {})
    )
    universe_metrics["leader_rotation_top10_coverage"] = (
        leader_rotation.get("top10_coverage", "0/0")
    )
    universe_metrics["leader_rotation_top10_gainers"] = list(
        leader_rotation.get("top10_gainers", [])
    )
    if not run_main:
        universe_metrics["main_core_admitted"] = 0
        universe_metrics["main_selected_total"] = 0
        universe_metrics["gainer_diagnostic_selected"] = 0
    scan_metrics = create_scan_metrics(
        main_selected=len(main_map) if run_main else 0,
        pump_selected=len(pump_map) if run_pump else 0,
        union_selected=len(symbols),
        universe=universe_metrics,
    )
    if metrics_sink is not None:
        metrics_sink.clear()
        metrics_sink.update(scan_metrics)
        scan_metrics = metrics_sink
    paths = _prepare_incremental_output(output_dir)
    started_at = pd.Timestamp.now(tz="UTC")
    scan_completed = 0
    revalidation_submitted = 0
    revalidation_completed = 0
    ready_signal_count = 0


    def scan_symbol(symbol: str) -> tuple[
        str,
        Optional[dict[str, Any]],
        Optional[dict[str, Any]],
        dict[str, Any],
    ]:
        diagnostic_candidate = run_main and symbol in gainer_diagnostic_map
        gainer_cohort_member = (
            run_main and symbol in gainer_diagnostic_all_map
        )
        need_pump = run_pump and symbol in pump_map
        # A leader-rotation diagnostic must never pre-empt the established
        # Pump->Main production promotion path.  When both apply, evaluate Pump
        # first; use production promotion when eligible and fall back to a
        # diagnostic-only Main evaluation otherwise.
        gainer_diagnostic = bool(diagnostic_candidate and not need_pump)
        need_main = run_main and (symbol in main_map or gainer_diagnostic)
        ticker = (
            main_map.get(symbol)
            or gainer_diagnostic_map.get(symbol)
            or pump_map[symbol]
        )
        evaluation = {
            "main": {
                "attempted": bool(need_main),
                "evaluated": False,
                "matched": False,
                "error": None,
                "promoted": False,
                "admission": (
                    _diagnostic_admission_metadata(ticker)
                    if gainer_diagnostic
                    else main_admission_map.get(symbol)
                ),
                "gainer_diagnostic": bool(gainer_diagnostic),
                "gainer_cohort_member": bool(gainer_cohort_member),
                "incremental_fetch_intervals": [],
            },
            "pump": {
                "attempted": bool(need_pump),
                "evaluated": False,
                "matched": False,
                "error": None,
            },
            "promotion": None,
        }

        try:
            snapshot = load_symbol_snapshot(
                client=client,
                symbol=symbol,
                ticker=ticker,
                context=context,
                need_main=need_main,
                need_pump=need_pump,
            )
        except Exception as exc:
            reason = f"SNAPSHOT_ERROR:{type(exc).__name__}:{exc}"
            if need_main:
                evaluation["main"]["error"] = reason
            if need_pump:
                evaluation["pump"]["error"] = reason
            return symbol, None, None, evaluation

        main_result: Optional[dict[str, Any]] = None
        pump_result: Optional[dict[str, Any]] = None

        if need_main:
            try:
                if gainer_diagnostic:
                    main_result = analyze_coin(
                        client,
                        symbol,
                        ticker,
                        context,
                        snapshot=snapshot,
                        admission=_diagnostic_admission_metadata(ticker),
                        diagnostic=True,
                    )
                else:
                    main_admission = dict(
                        main_admission_map.get(symbol) or {}
                    )
                    if gainer_cohort_member:
                        main_admission["diagnostic_requested"] = True
                        main_admission["gainer_diagnostic_member"] = True
                    main_result = analyze_coin(
                        client,
                        symbol,
                        ticker,
                        context,
                        snapshot=snapshot,
                        admission=main_admission,
                    )
                if main_result is not None and gainer_diagnostic:
                    main_result = apply_gainer_diagnostic_membership(
                        main_result
                    )
                    if isinstance(ticker.get("_leader_rotation"), dict):
                        main_result["leader_rotation"] = dict(
                            ticker.get("_leader_rotation") or {}
                        )
                        main_result["leader_rotation_member"] = True
                if main_result is not None and gainer_cohort_member:
                    cohort_ticker = gainer_diagnostic_all_map[symbol]
                    main_result["gainer_diagnostic_member"] = True
                    main_result["gainer_diagnostic_rank"] = (
                        list(gainer_diagnostic_all_map).index(symbol) + 1
                    )
                    main_result["gainer_diagnostic_change_24h_pct"] = (
                        float(cohort_ticker.get("priceChangePercent", 0) or 0)
                    )
                evaluation["main"]["evaluated"] = True
                evaluation["main"]["matched"] = (
                    main_result is not None
                )
            except Exception as exc:
                evaluation["main"]["error"] = (
                    f"EVALUATOR_ERROR:{type(exc).__name__}:{exc}"
                )
                LOGGER.exception(
                    "Main evaluator gagal untuk %s: %s",
                    symbol,
                    exc,
                )

        if need_pump:
            try:
                pump_result = analyze_pump_watch(
                    client,
                    symbol,
                    ticker,
                    context,
                    snapshot=snapshot,
                )
                evaluation["pump"]["evaluated"] = True
                evaluation["pump"]["matched"] = (
                    pump_result is not None
                )
            except Exception as exc:
                evaluation["pump"]["error"] = (
                    f"EVALUATOR_ERROR:{type(exc).__name__}:{exc}"
                )
                LOGGER.exception(
                    "Pump evaluator gagal untuk %s: %s",
                    symbol,
                    exc,
                )

        if run_main and not need_main and need_pump:
            promotion = evaluate_pump_to_main_promotion(
                ticker,
                pump_result,
                admission_policy,
            )
            evaluation["promotion"] = promotion
            use_diagnostic_fallback = bool(
                diagnostic_candidate and not promotion.get("eligible")
            )
            if promotion.get("eligible") or use_diagnostic_fallback:
                evaluation["main"]["attempted"] = True
                evaluation["main"]["promoted"] = bool(
                    promotion.get("eligible")
                )
                admission = (
                    promotion["admission"]
                    if promotion.get("eligible")
                    else _diagnostic_admission_metadata(ticker)
                )
                evaluation["main"]["admission"] = admission
                evaluation["main"]["gainer_diagnostic"] = bool(
                    use_diagnostic_fallback
                )
                try:
                    promoted_snapshot, fetched = (
                        augment_snapshot_for_main(
                            client,
                            snapshot,
                            context,
                        )
                    )
                    evaluation["main"][
                        "incremental_fetch_intervals"
                    ] = fetched
                    admission["incremental_fetch_intervals"] = list(fetched)
                    main_result = analyze_coin(
                        client,
                        symbol,
                        ticker,
                        context,
                        snapshot=promoted_snapshot,
                        admission=admission,
                        diagnostic=use_diagnostic_fallback,
                    )
                    if main_result is not None and use_diagnostic_fallback:
                        main_result = apply_gainer_diagnostic_membership(
                            main_result
                        )
                        if isinstance(ticker.get("_leader_rotation"), dict):
                            main_result["leader_rotation"] = dict(
                                ticker.get("_leader_rotation") or {}
                            )
                            main_result["leader_rotation_member"] = True
                    evaluation["main"]["evaluated"] = True
                    evaluation["main"]["matched"] = (
                        main_result is not None
                    )
                except Exception as exc:
                    label = (
                        "DIAGNOSTIC_FALLBACK_EVALUATOR_ERROR"
                        if use_diagnostic_fallback
                        else "PROMOTED_EVALUATOR_ERROR"
                    )
                    evaluation["main"]["error"] = (
                        f"{label}:{type(exc).__name__}:{exc}"
                    )
                    LOGGER.exception(
                        "Main promotion/diagnostic evaluator gagal untuk %s: %s",
                        symbol,
                        exc,
                    )

        return symbol, main_result, pump_result, evaluation


    def requires_revalidation(
        main_record: Optional[dict[str, Any]],
        pump_record: Optional[dict[str, Any]],
    ) -> bool:
        return (
            is_revalidation_candidate(
                main_record,
                "MAIN",
            )
            or is_revalidation_candidate(
                pump_record,
                "PUMP",
            )
        )

    def finalize_symbol(
        symbol: str,
        main_record: Optional[dict[str, Any]],
        pump_record: Optional[dict[str, Any]],
        metadata: dict[str, Any],
    ) -> None:
        nonlocal ready_signal_count
        if main_record is not None:
            main_results.append(main_record)
            record_final_result(
                scan_metrics,
                "main",
                main_record,
            )
        if pump_record is not None:
            pump_results.append(pump_record)
            record_final_result(
                scan_metrics,
                "pump",
                pump_record,
            )

        finalized_payload = {
            "phase": "FINALIZED",
            "symbol": symbol,
            "main": main_record,
            "pump": pump_record,
            "revalidation": metadata,
            "finalized_at": (
                pd.Timestamp.now(tz="UTC").isoformat()
            ),
        }
        _append_jsonl(
            paths["finalized"],
            finalized_payload,
        )

        for record in (main_record, pump_record):
            if (
                record is not None
                and record.get("status") == "READY_SIGNAL"
                and record.get("canonical_signal")
            ):
                ready_signal_count += 1
                _append_jsonl(
                    paths["ready"],
                    canonical_ready_payload(record),
                )

    def handle_revalidation_future(
        future,
        symbol: str,
    ) -> None:
        nonlocal revalidation_completed
        try:
            main_record, pump_record, metadata = (
                future.result()
            )
        except Exception as exc:
            LOGGER.exception(
                "Future revalidasi gagal untuk %s: %s",
                symbol,
                exc,
            )
            main_record = None
            pump_record = None
            metadata = {
                "symbol": symbol,
                "performed": True,
                "success": False,
                "reason": str(exc),
                "candidate_count": 0,
                "ready_signal_count": 0,
            }
        revalidation_completed += 1
        finalize_symbol(
            symbol,
            main_record,
            pump_record,
            metadata,
        )

    pending_revalidation: dict[Any, str] = {}

    with (
        ThreadPoolExecutor(
            max_workers=scan_worker_count
        ) as scan_executor,
        ThreadPoolExecutor(
            max_workers=revalidation_worker_count
        ) as revalidation_executor,
    ):
        scan_futures = {
            scan_executor.submit(scan_symbol, symbol): symbol
            for symbol in symbols
        }

        for scan_future in as_completed(scan_futures):
            symbol = scan_futures[scan_future]
            main_record: Optional[dict[str, Any]] = None
            pump_record: Optional[dict[str, Any]] = None
            try:
                (
                    _,
                    main_record,
                    pump_record,
                    evaluation,
                ) = scan_future.result()
                record_main_promotion_decision(
                    scan_metrics,
                    evaluation.get("promotion"),
                )
                for lane_name in ("main", "pump"):
                    lane_eval = evaluation[lane_name]
                    record_lane_evaluation(
                        scan_metrics,
                        lane_name,
                        attempted=lane_eval["attempted"],
                        evaluated=lane_eval["evaluated"],
                        matched=lane_eval["matched"],
                        error=lane_eval["error"],
                    )
            except Exception as exc:
                LOGGER.exception(
                    "Snapshot/evaluasi gagal untuk %s: %s",
                    symbol,
                    exc,
                )
                if run_main and symbol in main_map:
                    record_lane_evaluation(
                        scan_metrics,
                        "main",
                        attempted=True,
                        evaluated=False,
                        matched=False,
                        error=f"FUTURE_ERROR:{type(exc).__name__}:{exc}",
                    )
                if run_pump and symbol in pump_map:
                    record_lane_evaluation(
                        scan_metrics,
                        "pump",
                        attempted=True,
                        evaluated=False,
                        matched=False,
                        error=f"FUTURE_ERROR:{type(exc).__name__}:{exc}",
                    )

            scan_completed += 1
            scan_metrics["union_completed"] = scan_completed
            _append_jsonl(
                paths["screened"],
                {
                    "phase": "SCREENED",
                    "symbol": symbol,
                    "main": main_record,
                    "pump": pump_record,
                    "screened_at": (
                        pd.Timestamp.now(tz="UTC").isoformat()
                    ),
                },
            )

            if (
                stream_revalidate
                and requires_revalidation(
                    main_record,
                    pump_record,
                )
            ):
                revalidation_future = (
                    revalidation_executor.submit(
                        revalidate_symbol_records,
                        client,
                        symbol,
                        main_record,
                        pump_record,
                    )
                )
                pending_revalidation[
                    revalidation_future
                ] = symbol
                revalidation_submitted += 1
            else:
                finalize_symbol(
                    symbol,
                    main_record,
                    pump_record,
                    {
                        "symbol": symbol,
                        "performed": False,
                        "reason": (
                            "STREAM_REVALIDATION_DISABLED"
                            if not stream_revalidate
                            else "NO_READY_ELIGIBLE_CANDIDATE"
                        ),
                        "candidate_count": 0,
                        "ready_signal_count": 0,
                    },
                )

            # Drain completed revalidation without waiting for
            # the remaining market scan.
            done = [
                future
                for future in pending_revalidation
                if future.done()
            ]
            for future in done:
                revalidation_symbol = (
                    pending_revalidation.pop(future)
                )
                handle_revalidation_future(
                    future,
                    revalidation_symbol,
                )

            _write_stream_progress(
                paths["progress"],
                scan_completed=scan_completed,
                scan_total=len(symbols),
                revalidation_submitted=(
                    revalidation_submitted
                ),
                revalidation_completed=(
                    revalidation_completed
                ),
                ready_signal_count=ready_signal_count,
                started_at=started_at,
                phase="SCANNING",
                scan_metrics=scan_metrics,
            )
            print(
                f"[SCAN {scan_completed:3d}/{len(symbols)}] "
                f"{progress_lane_text(scan_metrics)} | "
                f"RV={revalidation_completed}/"
                f"{revalidation_submitted} "
                f"READY={ready_signal_count}",
                end="\r",
            )

        # Only the remaining candidate revalidations are awaited.
        for future in as_completed(
            list(pending_revalidation)
        ):
            symbol = pending_revalidation.pop(future)
            handle_revalidation_future(
                future,
                symbol,
            )
            _write_stream_progress(
                paths["progress"],
                scan_completed=scan_completed,
                scan_total=len(symbols),
                revalidation_submitted=(
                    revalidation_submitted
                ),
                revalidation_completed=(
                    revalidation_completed
                ),
                ready_signal_count=ready_signal_count,
                started_at=started_at,
                phase="FINALIZING",
                scan_metrics=scan_metrics,
            )
            print(
                f"[FINALIZE {revalidation_completed:3d}/"
                f"{revalidation_submitted}] "
                f"{symbol:<15} READY={ready_signal_count}",
                end="\r",
            )

    if pending_revalidation:
        raise RuntimeError(
            "REVALIDATION_PENDING_FUTURES_AFTER_DRAIN="
            + str(len(pending_revalidation))
        )
    if revalidation_completed != revalidation_submitted:
        raise RuntimeError(
            "REVALIDATION_ACCOUNTING_MISMATCH:"
            f"completed={revalidation_completed}:"
            f"submitted={revalidation_submitted}"
        )
    scan_metrics["revalidation_submitted"] = revalidation_submitted
    scan_metrics["revalidation_completed"] = revalidation_completed
    scan_metrics["revalidation_accounting_pass"] = True

    if symbols:
        print()
    print(
        "REVALIDATION_ACCOUNTING=PASS "
        f"completed={revalidation_completed} "
        f"submitted={revalidation_submitted}"
    )

    main_results.sort(
        key=lambda item: item["score"],
        reverse=True,
    )
    pump_results.sort(
        key=lambda item: item["core_score"],
        reverse=True,
    )
    forward_audit = update_forward_high_mover_tracker(
        tickers,
        main_results,
        pump_results,
        observed_at=pd.Timestamp.now(tz="UTC"),
    )
    scan_metrics["forward_high_mover"] = forward_audit
    _write_stream_progress(
        paths["progress"],
        scan_completed=scan_completed,
        scan_total=len(symbols),
        revalidation_submitted=revalidation_submitted,
        revalidation_completed=revalidation_completed,
        ready_signal_count=ready_signal_count,
        started_at=started_at,
        phase="COMPLETE",
        scan_metrics=scan_metrics,
    )
    if output_dir is not None:
        write_scan_metrics(output_dir, scan_metrics)
    return main_results, pump_results


def save_outputs(
    output_dir: Path,
    main_results: list[dict[str, Any]],
    pump_results: list[dict[str, Any]],
    scan_metrics: Optional[dict[str, Any]] = None,
    *,
    write_csv: bool = True,
    compact_json: bool = False,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    main_sendable, main_risk, main_blocked = partition_main_results(
        main_results
    )
    main_blocked_rr, main_blocked_trade_plan = (
        partition_main_blocked_results(main_blocked)
    )
    pump_sendable, pump_risk = partition_pump_results(pump_results)
    gainer_diagnostics = [
        item for item in main_results
        if bool(item.get("gainer_diagnostic_member", False))
        or (
            bool(item.get("diagnostic_only", False))
            and str(item.get("diagnostic_reason", "")).startswith(
                "GAINER_DIAGNOSTIC"
            )
        )
    ]
    leader_rotation_rows = [
        item for item in main_results
        if bool(item.get("leader_rotation_member", False))
        or isinstance(item.get("leader_rotation"), dict)
    ]

    def write_pair(
        stem: str,
        rows: list[dict[str, Any]],
        *,
        write_empty: bool = False,
    ) -> None:
        csv_path = output_dir / f"{stem}.csv"
        json_path = output_dir / f"{stem}.json"
        if not rows:
            if write_empty:
                if write_csv:
                    pd.DataFrame().to_csv(csv_path, index=False)
                else:
                    csv_path.unlink(missing_ok=True)
                json_path.write_text(
                    "[]",
                    encoding="utf-8",
                )
            else:
                csv_path.unlink(missing_ok=True)
                json_path.unlink(missing_ok=True)
            return
        if write_csv:
            pd.DataFrame([flatten_for_csv(item) for item in rows]).to_csv(
                csv_path, index=False
            )
        else:
            csv_path.unlink(missing_ok=True)
        json_path.write_text(
            json.dumps(
                rows, ensure_ascii=False,
                **({"separators": (",", ":")} if compact_json else {"indent": 2}),
            ),
            encoding="utf-8",
        )

    write_pair("hasil_screener_v3_3", main_sendable)
    write_pair("hasil_screener_risk_v3_3", main_risk)
    # Compatibility artifact containing all hard-blocked Main records.
    write_pair("hasil_screener_blocked_v3_3", main_blocked)
    write_pair(
        "hasil_screener_blocked_rr_v3_3",
        main_blocked_rr,
    )
    write_pair(
        "hasil_screener_blocked_trade_plan_v3_3",
        main_blocked_trade_plan,
    )
    write_pair("hasil_gainer_diagnostic_v3_3", gainer_diagnostics, write_empty=True)
    write_pair("hasil_leader_rotation_v3335", leader_rotation_rows, write_empty=True)
    write_pair("hasil_pump_watch_v3_3", pump_sendable)
    write_pair("hasil_pump_watch_risk_v3_3", pump_risk)
    write_pair(
        "hasil_ready_signal_v3_3",
        [
            canonical_ready_payload(record)
            for record in ready_signals(main_results, pump_results)
        ],
    )
    historical_rows = [
        item
        for item in (main_results + pump_results)
        if isinstance(item.get("historical_replay"), dict)
    ]
    write_pair(
        "hasil_historical_replay_v3_3",
        historical_rows,
        write_empty=True,
    )
    if scan_metrics:
        write_scan_metrics(output_dir, scan_metrics)
        universe = scan_metrics.get("universe", {})
        universe_path = output_dir / "hasil_main_universe_v3_3.json"
        universe_path.write_text(
            json.dumps(universe, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        forward_path = output_dir / "forward_high_mover_tracker_summary_v3335.json"
        forward_path.write_text(
            json.dumps(
                scan_metrics.get("forward_high_mover", {}),
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
