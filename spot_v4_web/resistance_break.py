"""Resistance-break timeframe detection for the SonarV2 page.

Presentation only: this module answers one question - on which timeframe did
the latest closed candle close above the resistance row that the existing
presentation S/R indicator already produced? It carries no trading authority
and is never an admission or READY input.

No new indicator and no new data source:

* resistance rows come from ``chart_overlays.build_presentation_overlays``
  (confirmed-pivot + cluster S/R, the same indicator already drawn on the
  candidate chart);
* candles come from the existing bounded Binance kline cache in ``chart_data``;
* 6h and 8h are aggregated from the existing 1h candles, so no new interval is
  enabled.
"""

from __future__ import annotations

from typing import Any, Iterable, Mapping, Sequence

from .chart_overlays import build_presentation_overlays

MODEL = "SPOT_V4_RESISTANCE_BREAK_V1"
SCHEMA_VERSION = "1.0.0"

INTERVAL_ORDER = ("15m", "1h", "4h", "6h", "8h", "1d")

# Interval -> source interval used to build it. 6h/8h come from 1h candles.
SOURCE_INTERVALS = {"15m": "15m", "1h": "1h", "4h": "4h", "6h": "1h", "8h": "1h", "1d": "1d"}
BUCKET_HOURS = {"6h": 6, "8h": 8}

# Minimum closed bars before the pivot/cluster indicator can be trusted.
MIN_BARS = {"15m": 60, "1h": 60, "4h": 48, "6h": 36, "8h": 30, "1d": 40}

HOUR_MS = 3_600_000


def _number(value: Any) -> float | None:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return None
    return parsed if parsed == parsed else None


def drop_unclosed_candles(
    candles: Sequence[Mapping[str, Any]], now_ms: int | float
) -> list[dict[str, Any]]:
    """Drop a trailing candle that has not closed yet (no partial-bar break)."""
    rows = [dict(row) for row in candles]
    limit = float(now_ms)
    while rows:
        close_time = _number(rows[-1].get("close_time_ms"))
        if close_time is None or close_time < limit:
            break
        rows.pop()
    return rows


def aggregate_candles(candles: Sequence[Mapping[str, Any]], bucket_hours: int) -> list[dict[str, Any]]:
    """Aggregate smaller candles into fixed hour buckets.

    Only complete buckets are returned; a trailing partial bucket is dropped so
    the detector never treats an unfinished candle as a closed breakout bar.
    """
    if bucket_hours <= 1:
        return [dict(row) for row in candles]
    size = bucket_hours * HOUR_MS
    buckets: dict[int, dict[str, Any]] = {}
    counts: dict[int, int] = {}
    order: list[int] = []
    for row in candles:
        open_time = _number(row.get("open_time_ms"))
        high = _number(row.get("high"))
        low = _number(row.get("low"))
        close = _number(row.get("close"))
        if open_time is None or high is None or low is None or close is None:
            continue
        key = int(open_time) // size
        current = buckets.get(key)
        if current is None:
            buckets[key] = {
                "open_time_ms": key * size,
                "open": _number(row.get("open")),
                "high": high,
                "low": low,
                "close": close,
                "volume": _number(row.get("volume")) or 0.0,
                "quote_volume": _number(row.get("quote_volume")) or 0.0,
            }
            counts[key] = 1
            order.append(key)
            continue
        current["high"] = max(current["high"], high)
        current["low"] = min(current["low"], low)
        current["close"] = close
        current["volume"] += _number(row.get("volume")) or 0.0
        current["quote_volume"] += _number(row.get("quote_volume")) or 0.0
        counts[key] += 1
    result = [buckets[key] for key in order]
    if result and counts[order[-1]] < bucket_hours:
        result = result[:-1]
    return result


def detect_interval(
    candles: Sequence[Mapping[str, Any]],
    interval: str,
    *,
    min_bars: int | None = None,
) -> dict[str, Any]:
    """Compare the last closed candle close with the prior resistance rows.

    Resistance rows are built from all bars except the last one, so the tested
    level never sees the candle that is being tested.
    """
    required = int(min_bars if min_bars is not None else MIN_BARS.get(interval, 60))
    row: dict[str, Any] = {
        "interval": interval,
        "state": "INSUFFICIENT_HISTORY",
        "breakout": False,
        "candle_count": len(candles),
        "min_bars": required,
        "resistance_price": None,
        "resistance_touch_count": None,
        "resistance_method": None,
        "close_price": None,
        "break_pct": None,
        "signal_bar_open_time_ms": None,
    }
    if len(candles) < required + 1:
        return row
    history = [dict(item) for item in candles[:-1]]
    signal = candles[-1]
    close = _number(signal.get("close"))
    overlays = build_presentation_overlays(history)
    resistances = [
        level for level in (overlays.get("snr_levels") or [])
        if level.get("side") == "RESISTANCE" and _number(level.get("price")) is not None
    ]
    row["candle_count"] = len(candles)
    row["signal_bar_open_time_ms"] = signal.get("open_time_ms")
    if close is None or close <= 0:
        row["state"] = "INVALID_SIGNAL_CLOSE"
        return row
    row["close_price"] = round(close, 10)
    if not resistances:
        # No resistance row left above the previous close: the structure has
        # already been cleared before this candle.
        row["state"] = "NO_ACTIVE_RESISTANCE"
        row["breakout"] = True
        return row
    nearest = min(resistances, key=lambda level: float(level["price"]))
    level_price = float(nearest["price"])
    breakout = close > level_price
    row.update({
        "state": "BREAKOUT" if breakout else "BELOW_RESISTANCE",
        "breakout": breakout,
        "resistance_price": round(level_price, 10),
        "resistance_touch_count": nearest.get("touch_count"),
        "resistance_method": "PRESENTATION_PIVOT_CLUSTER_SNR",
        "break_pct": round((close / level_price - 1.0) * 100.0, 4),
    })
    return row


def summarize(per_interval: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    rows = list(per_interval)
    broken = [
        str(row.get("interval"))
        for row in rows
        if bool(row.get("breakout")) and row.get("interval") in INTERVAL_ORDER
    ]
    broken.sort(key=INTERVAL_ORDER.index)
    if broken:
        label = "Break resistance " + ", ".join(name.upper() for name in broken)
    else:
        label = "Belum break resistance"
    return {
        "broken_timeframes": broken,
        "broken_count": len(broken),
        "highest_timeframe": broken[-1] if broken else None,
        "label": label,
    }


def build_resistance_break(
    symbol: str,
    candles_by_interval: Mapping[str, Sequence[Mapping[str, Any]]],
    *,
    errors: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Build the per-symbol resistance-break projection from cached candles."""
    errors = dict(errors or {})
    per_interval = []
    for interval in INTERVAL_ORDER:
        source_interval = SOURCE_INTERVALS[interval]
        source_candles = candles_by_interval.get(source_interval)
        if not source_candles:
            error = errors.get(source_interval) or "SOURCE_INTERVAL_UNAVAILABLE"
            per_interval.append({
                "interval": interval,
                "state": "UNAVAILABLE",
                "breakout": False,
                "error": error,
            })
            continue
        series = aggregate_candles(source_candles, BUCKET_HOURS.get(interval, 1))
        per_interval.append(detect_interval(series, interval))
    summary = summarize(per_interval)
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "symbol": str(symbol or "").strip().upper(),
        "indicator": "PRESENTATION_PIVOT_CLUSTER_SNR",
        "intervals": per_interval,
        **summary,
        "source_interval_errors": errors,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "presentation_only": True,
    }
