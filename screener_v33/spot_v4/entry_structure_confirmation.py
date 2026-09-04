from __future__ import annotations

"""Causal structure-confirmation engine for Spot V4 entry/rearm shadow research.

This module is deliberately execution-neutral. It transforms already-closed
OHLCV bars into point-in-time structural facts that can be consumed by the
Entry Planner or post-invalid rearm research. It never creates READY, paper,
Telegram, or live orders.
"""

from datetime import UTC, datetime
import math
from typing import Any, Iterable, Mapping

MODEL = "SPOT_V4_ENTRY_STRUCTURE_CONFIRMATION_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"
PRODUCTION_MUTATION = False
READY_MUTATION = False
TELEGRAM_MUTATION = False
PAPER_MUTATION = False
LIVE_ORDER_CHANGE = False
SELECTION_USES_OUTCOME = False

TIMEFRAMES = ("5m", "15m", "1h")
BOS_LOOKBACK = {"5m": 6, "15m": 4, "1h": 3}
CORE_BOS_WINDOW_MINUTES = 120.0
CORE_ACCEPTANCE_WINDOW_MINUTES = 240.0
EMA_HOLD_PRIMARY = 4
EMA_HOLD_STRONG = 6


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    text = str(value).strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def utc_iso(value: Any) -> str:
    stamp = _ts(value)
    if stamp is None:
        raise ValueError(f"TIMESTAMP_INVALID:{value}")
    return stamp.isoformat().replace("+00:00", "Z")


def _bar_time(row: Mapping[str, Any]) -> datetime | None:
    return _ts(row.get("close_time") or row.get("closed_at") or row.get("open_time"))


def normalize_bars(
    rows: Iterable[Mapping[str, Any]], *, cutoff_at: Any | None = None
) -> list[dict[str, Any]]:
    cutoff = _ts(cutoff_at) if cutoff_at not in (None, "") else None
    result: list[dict[str, Any]] = []
    for raw in rows:
        at = _bar_time(raw)
        op = _float(raw.get("open"))
        high = _float(raw.get("high"))
        low = _float(raw.get("low"))
        close = _float(raw.get("close"))
        volume = _float(raw.get("volume"))
        if at is None or None in (op, high, low, close):
            continue
        if cutoff is not None and at > cutoff:
            continue
        result.append(
            {
                "open_time": utc_iso(raw.get("open_time") or at),
                "close_time": utc_iso(at),
                "open": float(op),
                "high": float(high),
                "low": float(low),
                "close": float(close),
                "volume": float(volume or 0.0),
            }
        )
    result.sort(key=lambda row: row["close_time"])
    return result


def aggregate_bars(
    rows_5m: Iterable[Mapping[str, Any]], *, minutes: int
) -> list[dict[str, Any]]:
    """Aggregate closed 5m bars using the Binance-compatible open-time bucket."""
    if minutes <= 0 or minutes % 5:
        raise ValueError("AGGREGATION_MINUTES_MUST_BE_POSITIVE_MULTIPLE_OF_5")
    rows = normalize_bars(rows_5m)
    buckets: dict[int, list[dict[str, Any]]] = {}
    width = minutes * 60
    expected = minutes // 5
    for row in rows:
        at = _ts(row["open_time"])
        if at is None:
            continue
        bucket = int(at.timestamp()) // width
        buckets.setdefault(bucket, []).append(row)
    result: list[dict[str, Any]] = []
    for key in sorted(buckets):
        group = buckets[key]
        if len(group) < expected:
            continue
        result.append(
            {
                "open_time": group[0]["open_time"],
                "close_time": group[-1]["close_time"],
                "open": group[0]["open"],
                "high": max(item["high"] for item in group),
                "low": min(item["low"] for item in group),
                "close": group[-1]["close"],
                "volume": sum(item["volume"] for item in group),
            }
        )
    return result


def ema(values: Iterable[float], period: int) -> list[float]:
    vals = [float(value) for value in values]
    if not vals:
        return []
    alpha = 2.0 / (float(period) + 1.0)
    result = [vals[0]]
    for value in vals[1:]:
        result.append(alpha * value + (1.0 - alpha) * result[-1])
    return result


def _minutes_after(anchor_at: datetime, value: Any) -> float | None:
    stamp = _ts(value)
    if stamp is None:
        return None
    return round((stamp - anchor_at).total_seconds() / 60.0, 6)


def _first_close_at_or_above(
    rows: list[dict[str, Any]], *, after: datetime, level: float | None
) -> str | None:
    if level is None:
        return None
    for row in rows:
        at = _ts(row["close_time"])
        if at is not None and at > after and row["close"] >= level:
            return row["close_time"]
    return None


def _first_bos(
    rows: list[dict[str, Any]], *, after: datetime, lookback: int
) -> tuple[str | None, float | None]:
    if lookback < 2:
        raise ValueError("BOS_LOOKBACK_TOO_SMALL")
    for index, row in enumerate(rows):
        at = _ts(row["close_time"])
        if at is None or at <= after or index < lookback:
            continue
        prior_high = max(item["high"] for item in rows[index - lookback : index])
        if row["close"] > prior_high:
            return row["close_time"], row["close"]
    return None, None


def _first_hold(
    rows: list[dict[str, Any]], *, after: datetime, period: int, hold_count: int
) -> tuple[str | None, float | None]:
    if not rows:
        return None, None
    closes = [row["close"] for row in rows]
    averages = ema(closes, period)
    consecutive = 0
    for index, row in enumerate(rows):
        at = _ts(row["close_time"])
        if at is None or at <= after:
            consecutive = 0
            continue
        if row["close"] >= averages[index]:
            consecutive += 1
        else:
            consecutive = 0
        if consecutive >= hold_count:
            return row["close_time"], row["close"]
    return None, None


def _volume_ratio_at(
    rows: list[dict[str, Any]], event_at: Any, *, lookback: int = 20
) -> float | None:
    stamp = _ts(event_at)
    if stamp is None:
        return None
    for index, row in enumerate(rows):
        if _ts(row["close_time"]) != stamp:
            continue
        history = [
            item["volume"]
            for item in rows[max(0, index - lookback) : index]
            if item["volume"] >= 0
        ]
        if not history:
            return None
        ordered = sorted(history)
        mid = len(ordered) // 2
        median = (
            ordered[mid]
            if len(ordered) % 2
            else (ordered[mid - 1] + ordered[mid]) / 2.0
        )
        if median <= 0:
            return None
        return round(row["volume"] / median, 6)
    return None


def _event_close(rows: list[dict[str, Any]], event_at: Any) -> float | None:
    stamp = _ts(event_at)
    if stamp is None:
        return None
    for row in rows:
        if _ts(row["close_time"]) == stamp:
            return row["close"]
    return None


def analyze_timeframe(
    rows: Iterable[Mapping[str, Any]],
    *,
    timeframe: str,
    anchor_at: Any,
    stop_price: Any | None = None,
    entry_price: Any | None = None,
) -> dict[str, Any]:
    tf = str(timeframe).lower()
    if tf not in BOS_LOOKBACK:
        raise ValueError(f"TIMEFRAME_UNSUPPORTED:{timeframe}")
    anchor = _ts(anchor_at)
    if anchor is None:
        raise ValueError("ANCHOR_TIMESTAMP_INVALID")
    normalized = normalize_bars(rows)
    stop = _float(stop_price)
    entry = _float(entry_price)
    reclaim_stop_at = _first_close_at_or_above(normalized, after=anchor, level=stop)
    reclaim_entry_at = _first_close_at_or_above(normalized, after=anchor, level=entry)
    bos_at, bos_price = _first_bos(
        normalized, after=anchor, lookback=BOS_LOOKBACK[tf]
    )
    hold4_at, hold4_price = _first_hold(
        normalized, after=anchor, period=13, hold_count=EMA_HOLD_PRIMARY
    )
    hold6_at, hold6_price = _first_hold(
        normalized, after=anchor, period=13, hold_count=EMA_HOLD_STRONG
    )
    return {
        "timeframe": tf,
        "bar_count": len(normalized),
        "reclaim_stop_at": reclaim_stop_at,
        "reclaim_stop_minutes": _minutes_after(anchor, reclaim_stop_at),
        "reclaim_entry_at": reclaim_entry_at,
        "reclaim_entry_minutes": _minutes_after(anchor, reclaim_entry_at),
        "bos_at": bos_at,
        "bos_minutes": _minutes_after(anchor, bos_at),
        "bos_price": bos_price,
        "bos_volume_ratio": _volume_ratio_at(normalized, bos_at),
        "ema13_hold4_at": hold4_at,
        "ema13_hold4_minutes": _minutes_after(anchor, hold4_at),
        "ema13_hold4_price": hold4_price,
        "ema13_hold4_volume_ratio": _volume_ratio_at(normalized, hold4_at),
        "ema13_hold6_at": hold6_at,
        "ema13_hold6_minutes": _minutes_after(anchor, hold6_at),
        "ema13_hold6_price": hold6_price,
        "ema13_hold6_volume_ratio": _volume_ratio_at(normalized, hold6_at),
    }


def _within(value: Any, limit: float) -> bool:
    number = _float(value)
    return bool(number is not None and 0.0 <= number <= limit)


def build_confirmation(
    *,
    context: str,
    anchor_at: Any,
    frames: Mapping[str, Iterable[Mapping[str, Any]]],
    stop_price: Any | None = None,
    entry_price: Any | None = None,
    support_context: Mapping[str, Any] | None = None,
    observed_at: Any | None = None,
) -> dict[str, Any]:
    anchor = _ts(anchor_at)
    if anchor is None:
        raise ValueError("ANCHOR_TIMESTAMP_INVALID")
    observed = _ts(observed_at) or datetime.now(UTC)
    if observed < anchor:
        raise ValueError("OBSERVED_BEFORE_ANCHOR")
    normalized_frames = {
        tf: normalize_bars(frames.get(tf, []), cutoff_at=observed) for tf in TIMEFRAMES
    }
    analysis = {
        tf: analyze_timeframe(
            normalized_frames[tf],
            timeframe=tf,
            anchor_at=anchor,
            stop_price=stop_price,
            entry_price=entry_price,
        )
        for tf in TIMEFRAMES
    }
    tf5 = analysis["5m"]
    tf15 = analysis["15m"]
    tf1h = analysis["1h"]

    bos15_120 = _within(tf15.get("bos_minutes"), CORE_BOS_WINDOW_MINUTES)
    hold4_15_240 = _within(
        tf15.get("ema13_hold4_minutes"), CORE_ACCEPTANCE_WINDOW_MINUTES
    )
    hold6_15_240 = _within(
        tf15.get("ema13_hold6_minutes"), CORE_ACCEPTANCE_WINDOW_MINUTES
    )
    reclaim_entry_15_240 = _within(
        tf15.get("reclaim_entry_minutes"), CORE_ACCEPTANCE_WINDOW_MINUTES
    )
    bos1h = tf1h.get("bos_at") is not None
    bos5_60 = _within(tf5.get("bos_minutes"), 60.0)
    hold4_5_60 = _within(tf5.get("ema13_hold4_minutes"), 60.0)

    core = bos15_120 and hold4_15_240
    core_with_reclaim = core and reclaim_entry_15_240
    high_confidence = core and bos1h
    early_recovery = (
        _within(tf5.get("reclaim_stop_minutes"), 60.0) or bos5_60 or hold4_5_60
    )

    if high_confidence:
        state = "HIGH_CONFIDENCE_SHADOW"
    elif core_with_reclaim:
        state = "CORE_RECLAIM_CONFIRMED_SHADOW"
    elif core:
        state = "CORE_CONFIRMED_SHADOW"
    elif early_recovery:
        state = "EARLY_RECOVERY_SHADOW"
    else:
        state = "WAIT_STRUCTURE_SHADOW"

    # Entry trigger remains a 15m event. The 1H BOS is a confidence overlay
    # only and must never move the entry trigger timestamp or price forward.
    primary_confirmation_events = [
        value
        for value in (
            tf15.get("bos_at"),
            tf15.get("ema13_hold4_at"),
            tf15.get("reclaim_entry_at") if core_with_reclaim else None,
        )
        if value
    ]
    trigger_at = max(primary_confirmation_events) if primary_confirmation_events and core else None
    trigger_price = _event_close(normalized_frames["15m"], trigger_at) if trigger_at else None

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "production_mutation": PRODUCTION_MUTATION,
        "ready_mutation": READY_MUTATION,
        "telegram_mutation": TELEGRAM_MUTATION,
        "paper_mutation": PAPER_MUTATION,
        "live_order_change": LIVE_ORDER_CHANGE,
        "selection_uses_outcome": SELECTION_USES_OUTCOME,
        "context": str(context).upper(),
        "anchor_at": utc_iso(anchor),
        "observed_at": utc_iso(observed),
        "stop_price": _float(stop_price),
        "entry_price": _float(entry_price),
        "support_context": dict(support_context or {}),
        "timeframes": analysis,
        "hypothesis": {
            "bos15_within_120m": bos15_120,
            "ema13_hold4_15m_within_240m": hold4_15_240,
            "ema13_hold6_15m_within_240m": hold6_15_240,
            "reclaim_entry_15m_within_240m": reclaim_entry_15_240,
            "bos1h_observed": bos1h,
            "early_5m_recovery": early_recovery,
        },
        "confirmation_state": state,
        "core_confirmed": core,
        "core_with_reclaim_confirmed": core_with_reclaim,
        "high_confidence_confirmed": high_confidence,
        "shadow_trigger_at": trigger_at,
        "shadow_trigger_price": trigger_price,
        "requires_geometry_rebuild": bool(core),
        "direct_entry_allowed": False,
        "canonical_ready_allowed": False,
        "forensic_thresholds_are_shadow_only": True,
    }


def confirmation_contract() -> dict[str, Any]:
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "timeframes": list(TIMEFRAMES),
        "htf_support_role": "CONTEXT_NOT_TRIGGER",
        "primary_confirmation_tf": "15m",
        "execution_precision_tf": "5m",
        "high_confidence_tf": "1h",
        "high_confidence_tf_changes_entry_trigger": False,
        "bos15_window_minutes": CORE_BOS_WINDOW_MINUTES,
        "ema13_acceptance_window_minutes": CORE_ACCEPTANCE_WINDOW_MINUTES,
        "ema13_hold_primary": EMA_HOLD_PRIMARY,
        "ema13_hold_strong": EMA_HOLD_STRONG,
        "forensic_thresholds_are_shadow_only": True,
        "initial_entry_supported": True,
        "post_invalid_supported": True,
        "direct_entry_allowed": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "selection_uses_outcome": False,
    }


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "EXECUTION_EFFECT",
    "TIMEFRAMES",
    "BOS_LOOKBACK",
    "CORE_BOS_WINDOW_MINUTES",
    "CORE_ACCEPTANCE_WINDOW_MINUTES",
    "normalize_bars",
    "aggregate_bars",
    "analyze_timeframe",
    "build_confirmation",
    "confirmation_contract",
]
