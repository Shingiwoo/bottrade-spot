from __future__ import annotations

import copy
from typing import Any, Optional

import pandas as pd

from .client import BinancePublicClient
from .config import CONFIG, ensure_utc_timestamp
from .indicators import resolve_trade_sequence
from .replay_forensics import (
    attach_forensics,
    initial_replay_forensics,
    observe_market_touch,
    observe_strategy_contract,
    observe_trigger_candidate,
)
from .trigger_contracts import main_trigger_contract
from .signals import (
    _plan_from_record,
    revalidate_candidate,
    trigger_interval_for_record,
)


READY_ELIGIBLE_STATUSES = {"WAIT_TRIGGER", "WAIT_RETEST", "READY_CANDIDATE"}
_INTERVAL_TO_PANDAS = {
    "1m": "1min",
    "3m": "3min",
    "5m": "5min",
    "15m": "15min",
    "1h": "1h",
}

# Integer nanoseconds prevent Pandas/NumPy from implicitly converting a
# generic timedelta string. Pandas 2.3.3 + NumPy 2.5.1 warns on the generic
# constructor, and verification intentionally treats that warning as error.
_INTERVAL_DURATION_NS = {
    "1m": 60_000_000_000,
    "3m": 180_000_000_000,
    "5m": 300_000_000_000,
    "15m": 900_000_000_000,
    "1h": 3_600_000_000_000,
}




TERMINAL_SUCCESS_OUTCOMES = frozenset({
    "TARGET_FIRST",
})

TERMINAL_FAILURE_OUTCOMES = frozenset({
    "STOP_FIRST",
    "INVALID_BEFORE_READY",
    "INVALID_AT_DETECTION",
    "PUMP_COMPLETED_BEFORE_READY",
    "EXPIRED_NO_READY",
    "EXPIRED_WAIT_RETEST",
})


def _outcome_name(outcome: dict[str, Any]) -> str:
    return str(outcome.get("outcome", "UNKNOWN"))


def _outcome_is_terminal(outcome: dict[str, Any]) -> bool:
    name = _outcome_name(outcome)
    return (
        name in TERMINAL_SUCCESS_OUTCOMES
        or name in TERMINAL_FAILURE_OUTCOMES
    )


def _outcome_is_pending(outcome: dict[str, Any]) -> bool:
    return _outcome_name(outcome) == "PENDING_INCOMPLETE_WINDOW"


def _available_data_end(
    frame: pd.DataFrame,
    fallback: pd.Timestamp,
) -> pd.Timestamp:
    if frame.empty or "close_time" not in frame:
        return fallback
    return ensure_utc_timestamp(frame["close_time"].max())


def _window_maturity(
    *,
    requested_end: pd.Timestamp,
    available_end: pd.Timestamp,
) -> dict[str, Any]:
    complete = available_end >= requested_end
    return {
        "requested_replay_end": requested_end.isoformat(),
        "available_data_end": available_end.isoformat(),
        "complete": bool(complete),
        "remaining_seconds": round(
            max(
                0.0,
                (requested_end - available_end).total_seconds(),
            ),
            3,
        ),
        "status": (
            "COMPLETE"
            if complete
            else "PENDING_INCOMPLETE_WINDOW"
        ),
    }


def _empty_replay(
    record: dict[str, Any],
    detection_at: pd.Timestamp,
    plan_valid_until: pd.Timestamp,
    status: str,
    reason: str,
) -> dict[str, Any]:
    updated = copy.deepcopy(record)
    updated["historical_signal_status"] = status
    updated["historical_replay"] = {
        "schema_version": "1.4.0",
        "status": status,
        "reason": reason,
        "detection_at": detection_at.isoformat(),
        "plan_valid_until": plan_valid_until.isoformat(),
        "ready_signal_produced": False,
        "before_pump_complete": False,
        "severe_chase": False,
        "replay_outcome": None,
        "plan_generation_id": record.get("plan_generation_id"),
        "plan_generation_number": record.get("plan_generation_number", 1),
        "parent_plan_generation_id": record.get("parent_plan_generation_id"),
        "rearmed_after_invalid_before_fill": record.get(
            "rearmed_after_invalid_before_fill", False
        ),
    }
    return updated


def _trigger_checkpoints(
    client: BinancePublicClient,
    symbol: str,
    detection_at: pd.Timestamp,
    plan_valid_until: pd.Timestamp,
    interval: str,
) -> pd.DataFrame:
    """Return latest closed trigger at detection plus future closes.

    The detection checkpoint is essential for live/replay parity. A live
    revalidation at 04:31 can legally use the 04:29:59 closed candle; replay
    must not discard it merely because its close precedes detection_at.
    """
    pandas_interval = _INTERVAL_TO_PANDAS.get(interval)
    if pandas_interval is None:
        raise ValueError(
            f"Interval trigger historis tidak didukung: {interval}"
        )
    duration_ns = _INTERVAL_DURATION_NS.get(interval)
    if duration_ns is None:
        raise ValueError(
            f"Durasi interval historis tidak didukung: {interval}"
        )
    duration = pd.to_timedelta(duration_ns, unit="ns")
    bucket = detection_at.floor(pandas_interval)
    history_bars = int(
        CONFIG["HISTORICAL_TRIGGER_CONTRACT_HISTORY_BARS"]
    )
    history_duration = pd.to_timedelta(
        duration_ns * history_bars,
        unit="ns",
    )
    start = bucket - history_duration
    rows = client.get_klines_between_paginated(
        symbol=symbol,
        interval=interval,
        start=start,
        end=plan_valid_until,
    )
    if rows.empty:
        return rows

    rows = rows[
        rows["close_time"] <= plan_valid_until
    ].sort_values("close_time").reset_index(drop=True)
    historical = rows[
        rows["close_time"] <= detection_at
    ].copy()
    if not historical.empty:
        historical["checkpoint_kind"] = "HISTORY"
        historical.loc[
            historical.index[-1],
            "checkpoint_kind",
        ] = "DETECTION"
    future = rows[rows["close_time"] > detection_at].copy()
    if not future.empty:
        future["checkpoint_kind"] = "FUTURE"
    return pd.concat(
        [historical, future],
        ignore_index=True,
    )


def _last_execution_price_at_detection(
    client: BinancePublicClient,
    record: dict[str, Any],
    detection_at: pd.Timestamp,
) -> dict[str, Any]:
    """Resolve deterministic historical execution price at detection.

    Ordered source priority:
    1. last Binance aggregate trade at or before detection;
    2. latest fully closed 1m candle at or before detection;
    3. immutable record detection price as explicit fallback.
    """
    symbol = str(record["symbol"])
    lookback = int(CONFIG["HISTORICAL_EXECUTION_LOOKBACK_SECONDS"])
    start = detection_at - pd.to_timedelta(lookback, unit="s")
    try:
        trades = client.get_aggregate_trades_between_paginated(
            symbol=symbol,
            start=start,
            end=detection_at,
        )
    except Exception:
        trades = pd.DataFrame()
    if not trades.empty:
        eligible = trades[
            pd.to_datetime(trades["time"], utc=True) <= detection_at
        ]
        if not eligible.empty:
            row = eligible.sort_values(["time", "agg_id"]).iloc[-1]
            return {
                "price": float(row["price"]),
                "observed_at": ensure_utc_timestamp(row["time"]).isoformat(),
                "provenance": "BINANCE_LAST_AGG_TRADE_AT_DETECTION",
            }

    minute_start = detection_at.floor("1min") - pd.to_timedelta(2, unit="min")
    try:
        minute = client.get_klines_between_paginated(
            symbol=symbol,
            interval="1m",
            start=minute_start,
            end=detection_at,
        )
    except Exception:
        minute = pd.DataFrame()
    if not minute.empty:
        eligible = minute[minute["close_time"] <= detection_at]
        if not eligible.empty:
            row = eligible.sort_values("close_time").iloc[-1]
            return {
                "price": float(row["close"]),
                "observed_at": ensure_utc_timestamp(row["close_time"]).isoformat(),
                "provenance": "BINANCE_LAST_CLOSED_1M_AT_DETECTION",
            }

    fallback = float(record.get(
        "detection_price",
        record.get("price", 0.0),
    ) or 0.0)
    return {
        "price": fallback,
        "observed_at": detection_at.isoformat(),
        "provenance": "IMMUTABLE_RECORD_DETECTION_PRICE_FALLBACK",
    }



def _post_detection_range_until_checkpoint(
    client: BinancePublicClient,
    symbol: str,
    detection_at: pd.Timestamp,
    checkpoint_close: pd.Timestamp,
) -> dict[str, Any]:
    """Resolve high/low strictly after a plan exists inside a partial candle.

    A trigger candle can open before ``detection_at`` and close afterwards.
    Its full OHLC range is not admissible evidence because the low/high may
    predate the plan. Aggregate trades are authoritative; fully post-detection
    1m candles are a conservative fallback. If neither is available the range
    remains unproven and cannot invalidate or complete the new plan.
    """
    detection = ensure_utc_timestamp(detection_at)
    close_time = ensure_utc_timestamp(checkpoint_close)
    try:
        trades = client.get_aggregate_trades_between_paginated(
            symbol=symbol,
            start=detection,
            end=close_time,
        )
    except Exception:
        trades = pd.DataFrame()
    if not trades.empty:
        eligible = trades[
            (pd.to_datetime(trades["time"], utc=True) >= detection)
            & (pd.to_datetime(trades["time"], utc=True) <= close_time)
        ].sort_values(["time", "agg_id"])
        if not eligible.empty:
            prices = eligible["price"].astype(float)
            return {
                "available": True,
                "provenance": "BINANCE_AGG_TRADES_AFTER_DETECTION",
                "low": float(prices.min()),
                "high": float(prices.max()),
                "close": float(prices.iloc[-1]),
                "trade_count": int(len(eligible)),
                "window_start": detection.isoformat(),
                "window_end": close_time.isoformat(),
            }

    minute_start = detection.ceil("1min")
    try:
        minute = client.get_klines_between_paginated(
            symbol=symbol,
            interval="1m",
            start=minute_start,
            end=close_time,
        )
    except Exception:
        minute = pd.DataFrame()
    if not minute.empty:
        eligible = minute[
            (pd.to_datetime(minute["open_time"], utc=True) >= minute_start)
            & (pd.to_datetime(minute["close_time"], utc=True) <= close_time)
        ].sort_values("open_time")
        if not eligible.empty:
            return {
                "available": True,
                "provenance": "FULLY_POST_DETECTION_1M_CANDLES",
                "low": float(eligible["low"].astype(float).min()),
                "high": float(eligible["high"].astype(float).max()),
                "close": float(eligible["close"].astype(float).iloc[-1]),
                "trade_count": None,
                "window_start": minute_start.isoformat(),
                "window_end": close_time.isoformat(),
            }

    return {
        "available": False,
        "provenance": "POST_DETECTION_RANGE_UNAVAILABLE",
        "low": None,
        "high": None,
        "close": None,
        "trade_count": 0,
        "window_start": detection.isoformat(),
        "window_end": close_time.isoformat(),
    }

def _candidate_checkpoint(
    record: dict[str, Any],
    execution_price: float,
    trigger_close: float,
    trigger_close_time: pd.Timestamp,
    validated_at: pd.Timestamp,
    source_lane: str,
    trigger_interval: str,
    trigger_frame: Optional[pd.DataFrame] = None,
    phase_frame: Optional[pd.DataFrame] = None,
) -> dict[str, Any]:
    frame = (
        trigger_frame.copy()
        if trigger_frame is not None
        else pd.DataFrame([{
            "close": float(trigger_close),
            "close_time": trigger_close_time,
        }])
    )
    ticker = {
        "symbol": record["symbol"],
        "lastPrice": str(float(execution_price)),
        "bidPrice": str(float(execution_price)),
        "askPrice": str(float(execution_price)),
    }
    return revalidate_candidate(
        record=record,
        ticker=ticker,
        trigger_frame=frame,
        validated_at=validated_at,
        source_lane=source_lane,
        trigger_interval=trigger_interval,
        phase_frame=phase_frame,
    )


def _trim_partial_ready_minute(
    client: BinancePublicClient,
    symbol: str,
    future_1m: pd.DataFrame,
    ready_at: pd.Timestamp,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    if future_1m.empty:
        return future_1m, {
            "partial_ready_minute": False,
            "resolution": "NONE",
        }

    frame = future_1m.copy().sort_values("open_time").reset_index(drop=True)
    first = frame.iloc[0]
    first_open = ensure_utc_timestamp(first["open_time"])
    first_close = ensure_utc_timestamp(first["close_time"])
    if not (first_open < ready_at <= first_close):
        return frame, {
            "partial_ready_minute": False,
            "resolution": "FULL_1M_CANDLES",
        }

    try:
        trades = client.get_aggregate_trades_between_paginated(
            symbol=symbol,
            start=ready_at,
            end=first_close,
        )
    except Exception:
        trades = pd.DataFrame()
    if trades.empty:
        return frame.iloc[1:].reset_index(drop=True), {
            "partial_ready_minute": True,
            "resolution": "DROPPED_NO_AGG_TRADES",
            "dropped_candle_open": first_open.isoformat(),
        }

    trades = trades[
        pd.to_datetime(trades["time"], utc=True) >= ready_at
    ].sort_values(["time", "agg_id"])
    if trades.empty:
        return frame.iloc[1:].reset_index(drop=True), {
            "partial_ready_minute": True,
            "resolution": "DROPPED_NO_POST_READY_TRADES",
            "dropped_candle_open": first_open.isoformat(),
        }

    prices = trades["price"].astype(float)
    replacement = first.copy()
    replacement["open_time"] = ready_at
    replacement["open"] = float(prices.iloc[0])
    replacement["high"] = float(prices.max())
    replacement["low"] = float(prices.min())
    replacement["close"] = float(prices.iloc[-1])
    replacement["volume"] = float(trades["quantity"].astype(float).sum())
    frame.iloc[0] = replacement
    return frame, {
        "partial_ready_minute": True,
        "resolution": "AGG_TRADES_AFTER_READY",
        "trade_count": int(len(trades)),
        "window_start": ready_at.isoformat(),
        "window_end": first_close.isoformat(),
    }


def _future_1m_after_ready(
    client: BinancePublicClient,
    symbol: str,
    ready_at: pd.Timestamp,
    expiry: pd.Timestamp,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    start = ready_at.floor("1min")
    rows = client.get_klines_between_paginated(
        symbol=symbol,
        interval=str(CONFIG["HISTORICAL_PEAK_INTERVAL"]),
        start=start,
        end=expiry,
    )
    if rows.empty:
        return rows, {
            "partial_ready_minute": False,
            "resolution": "NO_1M_DATA",
        }
    rows = rows[
        (rows["close_time"] >= ready_at)
        & (rows["close_time"] <= expiry)
    ].sort_values("open_time").reset_index(drop=True)
    return _trim_partial_ready_minute(
        client,
        symbol,
        rows,
        ready_at,
    )


def _resolve_filled_plan_1m(
    client: BinancePublicClient,
    symbol: str,
    future_1m: pd.DataFrame,
    ready_at: pd.Timestamp,
    entry_price: float,
    stop_price: float,
    target_price: float,
) -> dict[str, Any]:
    for _, row in future_1m.iterrows():
        low = float(row["low"])
        high = float(row["high"])
        stop_hit = low <= stop_price
        target_hit = high >= target_price
        if not stop_hit and not target_hit:
            continue

        open_time = ensure_utc_timestamp(row["open_time"])
        close_time = ensure_utc_timestamp(row["close_time"])
        if stop_hit and target_hit:
            trades = client.get_aggregate_trades_between_paginated(
                symbol=symbol,
                start=max(open_time, ready_at),
                end=close_time,
            )
            exact = resolve_trade_sequence(
                trades=trades,
                entry_price=entry_price,
                stop_price=stop_price,
                target_price=target_price,
                already_filled=True,
                initial_entry_time=ready_at.isoformat(),
            )
            if exact["outcome"] in {"STOP_FIRST", "TARGET_FIRST"}:
                exact["resolution"] = "aggTrades"
                exact["event_candle_open"] = open_time.isoformat()
                return exact
            return {
                "outcome": "AMBIGUOUS_AGG_TRADES_GAP",
                "entry_time": ready_at.isoformat(),
                "event_time": close_time.isoformat(),
                "resolution": "aggTrades",
                "event_candle_open": open_time.isoformat(),
            }

        return {
            "outcome": "STOP_FIRST" if stop_hit else "TARGET_FIRST",
            "entry_time": ready_at.isoformat(),
            "event_time": close_time.isoformat(),
            "resolution": "1m",
            "event_candle_open": open_time.isoformat(),
        }

    return {
        "outcome": "FILLED_NO_EVENT",
        "entry_time": ready_at.isoformat(),
        "event_time": None,
        "resolution": "1m",
    }




def _stop_recovery_proof(
    future_1m: pd.DataFrame,
    outcome: dict[str, Any],
    target_price: float,
) -> dict[str, Any]:
    """Prove whether a stopped trade later reached TP1.

    The primary outcome remains STOP_FIRST. This proof is diagnostic and
    must never rewrite a stopped trade into a win.
    """
    if outcome.get("outcome") != "STOP_FIRST":
        return {
            "available": False,
            "stop_then_target": False,
            "target_after_stop_time": None,
            "recovery_delay_seconds": None,
        }

    event_time_raw = outcome.get("event_time")
    if not event_time_raw or future_1m.empty:
        return {
            "available": False,
            "stop_then_target": False,
            "target_after_stop_time": None,
            "recovery_delay_seconds": None,
        }

    event_time = ensure_utc_timestamp(event_time_raw)
    after = future_1m[
        future_1m["close_time"].map(
            ensure_utc_timestamp
        ) > event_time
    ]
    if after.empty:
        return {
            "available": True,
            "stop_then_target": False,
            "target_after_stop_time": None,
            "recovery_delay_seconds": None,
        }

    reached = after[
        after["high"].astype(float) >= target_price
    ]
    if reached.empty:
        peak = float(after["high"].astype(float).max())
        return {
            "available": True,
            "stop_then_target": False,
            "target_after_stop_time": None,
            "recovery_delay_seconds": None,
            "post_stop_peak_price": round(peak, 10),
        }

    row = reached.iloc[0]
    target_time = ensure_utc_timestamp(row["close_time"])
    return {
        "available": True,
        "stop_then_target": True,
        "target_after_stop_time": target_time.isoformat(),
        "recovery_delay_seconds": round(
            (target_time - event_time).total_seconds(),
            3,
        ),
        "post_stop_peak_price": round(
            float(after["high"].astype(float).max()),
            10,
        ),
    }


def _peak_proof(
    future_1m: pd.DataFrame,
    ready_at: pd.Timestamp,
    entry_price: float,
    tp1: float,
) -> dict[str, Any]:
    if future_1m.empty:
        return {
            "available": False,
            "resolution": "none",
            "future_peak_price": None,
            "future_peak_candle_open": None,
            "future_peak_candle_close": None,
            "remaining_room_to_peak_pct": None,
            "tp1_reached_after_ready": False,
            "before_pump_complete": False,
        }

    peak_index = future_1m["high"].astype(float).idxmax()
    peak_row = future_1m.loc[peak_index]
    peak_price = float(peak_row["high"])
    peak_open = ensure_utc_timestamp(peak_row["open_time"])
    peak_close = ensure_utc_timestamp(peak_row["close_time"])
    room_pct = (
        (peak_price / entry_price - 1.0) * 100.0
        if entry_price > 0 else 0.0
    )
    tp1_reached = peak_price >= tp1
    peak_is_later = peak_close > ready_at
    return {
        "available": True,
        "resolution": "1m_post_ready",
        "future_peak_price": round(peak_price, 10),
        "future_peak_candle_open": peak_open.isoformat(),
        "future_peak_candle_close": peak_close.isoformat(),
        "remaining_room_to_peak_pct": round(room_pct, 4),
        "tp1_reached_after_ready": bool(tp1_reached and peak_is_later),
        "before_pump_complete": bool(tp1_reached and peak_is_later),
        "lead_time_to_peak_window_seconds": [
            max(0.0, round((peak_open - ready_at).total_seconds(), 3)),
            max(0.0, round((peak_close - ready_at).total_seconds(), 3)),
        ],
    }


def replay_record_to_historical_ready(
    client: BinancePublicClient,
    record: dict[str, Any],
    source_lane: str,
    detection_at: pd.Timestamp,
    plan_valid_until: pd.Timestamp,
) -> dict[str, Any]:
    """Replay one immutable candidate with live-equivalent checkpoints."""
    detection = ensure_utc_timestamp(detection_at)
    expiry = ensure_utc_timestamp(plan_valid_until)
    if expiry <= detection:
        raise ValueError("plan_valid_until harus setelah detection_at")

    original_status = str(record.get("status", "UNKNOWN"))
    if bool(record.get("diagnostic_only", False)):
        updated = _empty_replay(
            record,
            detection,
            expiry,
            original_status,
            str(record.get(
                "diagnostic_reason",
                record.get("failed_stage", "NO_CANDIDATE"),
            )),
        )
        updated["historical_replay"].update({
            "decision_artifact": {
                "failed_stage": record.get("failed_stage"),
                "blockers": record.get("blockers", []),
                "lane_results": record.get("lane_results", {}),
                "feature_snapshot": record.get(
                    "feature_snapshot",
                    {},
                ),
            },
            "explicit_no_candidate": True,
        })
        return updated
    if original_status not in READY_ELIGIBLE_STATUSES:
        return _empty_replay(
            record,
            detection,
            expiry,
            "NOT_READY_ELIGIBLE",
            f"STATUS={original_status}",
        )
    if source_lane == "PUMP" and not bool(record.get("sendable", False)):
        return _empty_replay(
            record,
            detection,
            expiry,
            "NOT_READY_ELIGIBLE",
            "PUMP_NOT_SENDABLE",
        )

    try:
        zone, invalid, targets, trigger = _plan_from_record(record)
    except Exception as exc:
        return _empty_replay(
            record,
            detection,
            expiry,
            "INVALID_TRADE_PLAN",
            f"PLAN_PARSE_ERROR:{exc}",
        )
    if len(zone) != 2 or not targets:
        return _empty_replay(
            record,
            detection,
            expiry,
            "INVALID_TRADE_PLAN",
            "PLAN_FIELDS_MISSING",
        )
    lower, upper = sorted(float(value) for value in zone)
    tp1_source = float(targets[0]["price"])
    if not (invalid < lower <= trigger <= upper < tp1_source):
        return _empty_replay(
            record,
            detection,
            expiry,
            "INVALID_TRADE_PLAN",
            "INVALID_PLAN_GEOMETRY",
        )

    trigger_interval = trigger_interval_for_record(record, source_lane)
    checkpoints = _trigger_checkpoints(
        client,
        str(record["symbol"]),
        detection,
        expiry,
        trigger_interval,
    )
    pump_phase_required = bool(
        source_lane == "PUMP"
        and str(record.get("schema_version", "")) >= "3.3.27"
        and str(record.get("watch_lane", ""))
        in {"PUMP_SQUEEZE", "REVERSAL_WATCH"}
    )
    phase_checkpoints = (
        _trigger_checkpoints(
            client,
            str(record["symbol"]),
            detection,
            expiry,
            "15m",
        )
        if (source_lane == "MAIN" or pump_phase_required)
        and trigger_interval != "15m"
        else checkpoints
    )
    detection_execution = _last_execution_price_at_detection(
        client,
        record,
        detection,
    )

    chase_observed_at: Optional[str] = None
    ready_record: Optional[dict[str, Any]] = None
    ready_at: Optional[pd.Timestamp] = None
    ready_checkpoint_kind: Optional[str] = None
    ready_execution: Optional[dict[str, Any]] = None
    trigger_closed_at: Optional[pd.Timestamp] = None
    forensics = initial_replay_forensics(
        record=record,
        detection_at=detection,
        trigger_interval=trigger_interval,
        trigger=trigger,
        entry_zone=[lower, upper],
        invalid_below=invalid,
        targets=targets,
    )

    for row_index, row in checkpoints.iterrows():
        close_time = ensure_utc_timestamp(row["close_time"])
        kind = str(row.get("checkpoint_kind", "FUTURE"))
        if kind == "HISTORY":
            continue
        raw_low = float(row["low"])
        raw_high = float(row["high"])
        trigger_close = float(row["close"])
        open_time = ensure_utc_timestamp(row["open_time"])
        effective_low: Optional[float] = raw_low
        effective_high: Optional[float] = raw_high
        boundary_evidence: Optional[dict[str, Any]] = None

        if kind == "DETECTION":
            # The latest closed trigger is pre-plan context. Its OHLC range
            # must not be recorded as an invalid/TP1 touch for the new plan.
            forensics["detection_checkpoint_high"] = raw_high
            forensics["detection_checkpoint_market_touch_ignored"] = True
            validated_at = detection
            execution = detection_execution
            execution_price = float(execution["price"])
            effective_low = None
            effective_high = None
            # A plan does not exist before detection. Only the execution
            # checkpoint itself can invalidate it at detection.
            if execution_price <= invalid:
                updated = _empty_replay(
                    record,
                    detection,
                    expiry,
                    "INVALID_AT_DETECTION",
                    "EXECUTION_PRICE_AT_OR_BELOW_INVALIDATION",
                )
                updated["historical_replay"].update({
                    "invalidated_at": detection.isoformat(),
                    "resolution": trigger_interval,
                    "checkpoint_kind": kind,
                    "execution_checkpoint": execution,
                })
                return attach_forensics(updated, forensics)
        else:
            validated_at = close_time
            execution_price = trigger_close
            execution = {
                "price": execution_price,
                "observed_at": close_time.isoformat(),
                "provenance": "BINANCE_TRIGGER_CANDLE_CLOSE",
            }
            if open_time <= detection < close_time:
                boundary_evidence = _post_detection_range_until_checkpoint(
                    client,
                    str(record["symbol"]),
                    detection,
                    close_time,
                )
                forensics["partial_detection_candle"] = boundary_evidence
                effective_low = (
                    float(boundary_evidence["low"])
                    if boundary_evidence.get("available")
                    and boundary_evidence.get("low") is not None
                    else None
                )
                effective_high = (
                    float(boundary_evidence["high"])
                    if boundary_evidence.get("available")
                    and boundary_evidence.get("high") is not None
                    else None
                )

            if effective_low is not None and effective_high is not None:
                effective_row = row.copy()
                effective_row["low"] = effective_low
                effective_row["high"] = effective_high
                observe_market_touch(
                    forensics,
                    row=effective_row,
                    invalid_below=invalid,
                    tp1=tp1_source,
                )

            if effective_low is not None and effective_low <= invalid:
                updated = _empty_replay(
                    record,
                    detection,
                    expiry,
                    "INVALID_BEFORE_READY",
                    "LOW_TOUCHED_INVALIDATION_AFTER_DETECTION",
                )
                updated["historical_replay"].update({
                    "invalidated_at": close_time.isoformat(),
                    "resolution": trigger_interval,
                    "checkpoint_kind": kind,
                    "chase_observed_at": chase_observed_at,
                    "partial_detection_candle": boundary_evidence,
                })
                return attach_forensics(updated, forensics)

        trigger_frame = (
            checkpoints.iloc[: row_index + 1]
            .drop(columns=["checkpoint_kind"], errors="ignore")
            .copy()
        )
        phase_frame = (
            phase_checkpoints[
                phase_checkpoints["close_time"] <= close_time
            ]
            .drop(columns=["checkpoint_kind"], errors="ignore")
            .copy()
            if not phase_checkpoints.empty
            else pd.DataFrame()
        )
        if source_lane == "MAIN":
            contract = main_trigger_contract(record, trigger_frame)
            observe_strategy_contract(
                forensics,
                contract=contract,
                validated_at=validated_at,
                trigger_interval=trigger_interval,
                trigger_close=trigger_close,
                execution_price=execution_price,
            )

        candidate: Optional[dict[str, Any]] = None
        if trigger_close >= trigger:
            if execution_price > upper:
                if chase_observed_at is None:
                    chase_observed_at = validated_at.isoformat()
            elif execution_price >= lower:
                candidate = _candidate_checkpoint(
                    record=record,
                    execution_price=execution_price,
                    trigger_close=trigger_close,
                    trigger_close_time=close_time,
                    validated_at=validated_at,
                    source_lane=source_lane,
                    trigger_interval=trigger_interval,
                    trigger_frame=trigger_frame,
                    phase_frame=phase_frame,
                )
                observe_trigger_candidate(
                    forensics,
                    candidate=candidate,
                    validated_at=validated_at,
                    trigger_interval=trigger_interval,
                    trigger_close=trigger_close,
                    execution_price=execution_price,
                )

        if candidate is not None and candidate.get("status") == "READY_SIGNAL":
            canonical_targets = candidate.get("canonical_signal", {}).get(
                "targets", []
            )
            canonical_tp1 = (
                float(canonical_targets[0]["price"])
                if canonical_targets else tp1_source
            )
            # Lateness must be checked against the canonical target generated
            # from the actual execution checkpoint, not a stale source-plan
            # target. This preserves anti-late behavior while avoiding false
            # PUMP_COMPLETED_BEFORE_READY classifications.
            if (
                effective_high is not None
                and effective_high >= canonical_tp1
            ):
                updated = _empty_replay(
                    record,
                    detection,
                    expiry,
                    "PUMP_COMPLETED_BEFORE_READY",
                    "CANONICAL_TP1_TOUCHED_BEFORE_READY",
                )
                updated["historical_replay"].update({
                    "pump_completed_at": close_time.isoformat(),
                    "resolution": trigger_interval,
                    "checkpoint_kind": kind,
                    "execution_checkpoint": execution,
                    "canonical_tp1_at_checkpoint": canonical_tp1,
                    "source_tp1_at_checkpoint": tp1_source,
                    "chase_observed_at": chase_observed_at,
                })
                return attach_forensics(updated, forensics)
            ready_record = candidate
            ready_at = validated_at
            ready_checkpoint_kind = kind
            ready_execution = execution
            trigger_closed_at = close_time
            break

        if effective_high is not None and effective_high >= tp1_source:
            updated = _empty_replay(
                record,
                detection,
                expiry,
                "PUMP_COMPLETED_BEFORE_READY",
                (
                    "TP1_SOURCE_TOUCHED_BEFORE_DETECTION"
                    if kind == "DETECTION"
                    else "TP1_SOURCE_TOUCHED_BEFORE_READY"
                ),
            )
            updated["historical_replay"].update({
                "pump_completed_at": close_time.isoformat(),
                "resolution": trigger_interval,
                "checkpoint_kind": kind,
                "execution_checkpoint": execution,
                "chase_observed_at": chase_observed_at,
            })
            return attach_forensics(updated, forensics)

    if ready_record is None or ready_at is None:
        checkpoint_end = _available_data_end(
            checkpoints,
            detection,
        )
        maturity = _window_maturity(
            requested_end=expiry,
            available_end=checkpoint_end,
        )
        if not maturity["complete"]:
            terminal = "PENDING_INCOMPLETE_WINDOW"
            reason = "TRIGGER_WINDOW_NOT_MATURE"
        else:
            terminal = (
                "EXPIRED_WAIT_RETEST"
                if chase_observed_at is not None
                else "EXPIRED_NO_READY"
            )
            reason = "PLAN_TTL_EXPIRED_FROM_CLI_REPLAY_HOURS"
        updated = _empty_replay(
            record,
            detection,
            expiry,
            terminal,
            reason,
        )
        updated["historical_replay"].update({
            "chase_observed_at": chase_observed_at,
            "trigger_checkpoint_count": int(len(checkpoints)),
            "detection_checkpoint_available": bool(
                not checkpoints.empty
                and (checkpoints["checkpoint_kind"] == "DETECTION").any()
            ),
            "resolution": trigger_interval,
            "execution_checkpoint": detection_execution,
            "replay_window": maturity,
            "pending": not maturity["complete"],
        })
        return attach_forensics(updated, forensics)

    canonical = ready_record["canonical_signal"]
    entry_price = float(canonical["entry_reference"])
    invalid_price = float(canonical["invalid_below"])
    tp1 = float(canonical["targets"][0]["price"])

    future_1m, partial_resolution = _future_1m_after_ready(
        client=client,
        symbol=str(record["symbol"]),
        ready_at=ready_at,
        expiry=expiry,
    )
    available_end = _available_data_end(
        future_1m,
        ready_at,
    )
    maturity = _window_maturity(
        requested_end=expiry,
        available_end=available_end,
    )
    outcome = _resolve_filled_plan_1m(
        client=client,
        symbol=str(record["symbol"]),
        future_1m=future_1m,
        ready_at=ready_at,
        entry_price=entry_price,
        stop_price=invalid_price,
        target_price=tp1,
    )
    if (
        outcome.get("outcome") == "FILLED_NO_EVENT"
        and not maturity["complete"]
    ):
        outcome["outcome"] = "PENDING_INCOMPLETE_WINDOW"
        outcome["terminal"] = False
        outcome["reason"] = "REQUESTED_REPLAY_WINDOW_NOT_AVAILABLE"
    proof = _peak_proof(
        future_1m=future_1m,
        ready_at=ready_at,
        entry_price=entry_price,
        tp1=tp1,
    )
    stop_recovery = _stop_recovery_proof(
        future_1m=future_1m,
        outcome=outcome,
        target_price=tp1,
    )
    outcome["stop_recovery"] = stop_recovery

    detection_checkpoint_ready = ready_checkpoint_kind == "DETECTION"
    parity = {
        "trigger_interval": trigger_interval,
        "checkpoint_kind": ready_checkpoint_kind,
        "detection_checkpoint_ready": detection_checkpoint_ready,
        "ready_at_equals_detection": bool(
            detection_checkpoint_ready and ready_at == detection
        ),
        "trigger_closed_at_or_before_detection": bool(
            trigger_closed_at is not None
            and trigger_closed_at <= detection
        ),
        "execution_checkpoint": ready_execution,
        "partial_ready_minute_resolution": partial_resolution,
    }
    fill_policy = (
        CONFIG["HISTORICAL_READY_FILL_POLICY_DETECTION"]
        if detection_checkpoint_ready
        else CONFIG["HISTORICAL_READY_FILL_POLICY_FUTURE"]
    )

    effective_before_pump = (
        None
        if outcome.get("outcome")
        == "PENDING_INCOMPLETE_WINDOW"
        else proof["before_pump_complete"]
    )

    canonical.update({
        "historical": True,
        "detection_at": detection.isoformat(),
        "plan_valid_until": expiry.isoformat(),
        "plan_ttl_policy": "CLI_REPLAY_HOURS",
        "readiness_resolution": trigger_interval,
        "entry_fill_policy": fill_policy,
        "execution_provenance": (
            ready_execution["provenance"]
            if ready_execution else "UNKNOWN"
        ),
        "historical_checkpoint": parity,
        "severe_chase": False,
        "chase_avoided": chase_observed_at is not None,
        "chase_observed_at": chase_observed_at,
        "before_pump_complete": effective_before_pump,
        "before_pump_proof": proof,
        "replay_window": maturity,
        "replay_outcome": outcome,
        "stop_recovery_proof": stop_recovery,
        "replay_forensics": forensics,
    })
    ready_record["historical_signal_status"] = "READY_SIGNAL"
    ready_record["historical_replay"] = {
        "schema_version": "1.4.0",
        "status": "READY_SIGNAL",
        "reason": "MODE_TRIGGER_AND_EXECUTION_ZONE_CONFIRMED",
        "detection_at": detection.isoformat(),
        "ready_at": ready_at.isoformat(),
        "trigger_closed_at": (
            trigger_closed_at.isoformat()
            if trigger_closed_at is not None else None
        ),
        "trigger_interval": trigger_interval,
        "checkpoint_kind": ready_checkpoint_kind,
        "plan_valid_until": expiry.isoformat(),
        "ready_signal_produced": True,
        "anti_chase_pass": True,
        "severe_chase": False,
        "chase_avoided": chase_observed_at is not None,
        "chase_observed_at": chase_observed_at,
        "execution_checkpoint": ready_execution,
        "historical_checkpoint": parity,
        "before_pump_complete": effective_before_pump,
        "before_pump_proof": proof,
        "replay_window": maturity,
        "pending": _outcome_is_pending(outcome),
        "replay_outcome": outcome,
        "stop_recovery_proof": stop_recovery,
        "forensics": forensics,
    }
    return ready_record


def historical_replay_summary(
    main_results: list[dict[str, Any]],
    pump_results: list[dict[str, Any]],
) -> dict[str, Any]:
    rows = main_results + pump_results
    historical = [
        row for row in rows
        if isinstance(row.get("historical_replay"), dict)
    ]
    ready = [
        row for row in historical
        if row["historical_replay"].get("ready_signal_produced")
    ]
    before = [
        row for row in ready
        if row["historical_replay"].get("before_pump_complete")
    ]
    no_chase = [
        row for row in ready
        if not row["historical_replay"].get("severe_chase", True)
    ]
    detection_ready = [
        row for row in ready
        if row["historical_replay"].get("checkpoint_kind") == "DETECTION"
    ]
    outcomes: dict[str, int] = {}
    stop_then_target_count = 0
    pending_count = 0
    statuses: dict[str, int] = {}
    intervals: dict[str, int] = {}
    for row in historical:
        replay = row["historical_replay"]
        status = str(replay.get("status", "UNKNOWN"))
        statuses[status] = statuses.get(status, 0) + 1
        interval = replay.get("trigger_interval") or replay.get("resolution")
        if interval:
            intervals[str(interval)] = intervals.get(str(interval), 0) + 1
        outcome = replay.get("replay_outcome") or {}
        name = outcome.get("outcome")
        if name:
            outcomes[str(name)] = outcomes.get(str(name), 0) + 1
        if (
            replay.get("status") == "PENDING_INCOMPLETE_WINDOW"
            or _outcome_is_pending(outcome)
        ):
            pending_count += 1
        recovery = outcome.get("stop_recovery") or {}
        if recovery.get("stop_then_target") is True:
            stop_then_target_count += 1
    return {
        "historical_record_count": len(historical),
        "ready_signal_count": len(ready),
        "detection_checkpoint_ready_count": len(detection_ready),
        "before_pump_complete_count": len(before),
        "no_severe_chase_count": len(no_chase),
        "trigger_intervals": intervals,
        "statuses": statuses,
        "outcomes": outcomes,
        "stop_then_target_count": stop_then_target_count,
        "pending_count": pending_count,
    }
