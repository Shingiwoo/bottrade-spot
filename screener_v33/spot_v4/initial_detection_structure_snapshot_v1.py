from __future__ import annotations

"""Causal 15m market-structure snapshot for Spot V4 initial detection.

The snapshot is research/observability only. Binance Spot klines are
truncated strictly to candles whose close_time is earlier than the
immutable first_discovered_at timestamp. Existing SMC primitives own
CHoCH/BOS detection; this module does not redefine trading eligibility.

MTF context is derived locally from the same causal 15m frame.  No extra
Binance request is added for 30m context, so DETEKSI AWAL delivery is not made
dependent on waiting for an additional timeframe request.
"""

from datetime import UTC, datetime
from typing import Any, Callable

import pandas as pd
import requests

from screener_v33 import smc
from screener_v33.spot_v4 import initial_detection_elliott_wave_profile_v1 as elliott
from screener_v33.spot_v4 import initial_detection_mtf_early_w3_profile_v1 as mtf_w3

MODEL = "SPOT_V4_INITIAL_DETECTION_STRUCTURE_SNAPSHOT_V1"
SCHEMA_VERSION = "1.2.0"
KLINE_URL = "https://api.binance.com/api/v3/klines"
INTERVAL = "15m"
DEFAULT_LIMIT = 96
EXECUTION_EFFECT = "NONE"
READY_MUTATION = False
STRATEGY_MUTATION = False
LIVE_ORDER_CHANGE = False


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    try:
        stamp = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return stamp.astimezone(UTC) if stamp.tzinfo else stamp.replace(tzinfo=UTC)


def _iso(value: Any) -> str | None:
    stamp = _ts(value)
    return stamp.isoformat().replace("+00:00", "Z") if stamp is not None else None


def _frame_from_klines(rows: Any, detected_at: datetime) -> pd.DataFrame:
    cutoff_ms = int(detected_at.timestamp() * 1000)
    parsed: list[dict[str, Any]] = []
    if not isinstance(rows, list):
        return pd.DataFrame()
    for row in rows:
        if not isinstance(row, (list, tuple)) or len(row) < 12:
            continue
        try:
            close_ms = int(row[6])
            if close_ms >= cutoff_ms:
                continue
            parsed.append({
                "open_time": pd.to_datetime(int(row[0]), unit="ms", utc=True),
                "open": float(row[1]),
                "high": float(row[2]),
                "low": float(row[3]),
                "close": float(row[4]),
                "volume": float(row[5]),
                "close_time": pd.to_datetime(close_ms, unit="ms", utc=True),
            })
        except (TypeError, ValueError, OverflowError):
            continue
    return pd.DataFrame(parsed)


def _swing_sequence(frame: pd.DataFrame, *, left: int = 1, right: int = 1, limit: int = 8) -> list[dict[str, Any]]:
    highs, lows = smc.confirmed_pivots(frame, left=left, right=right)
    pivots = sorted([*highs, *lows], key=lambda pivot: (pivot.index, pivot.kind))
    previous_high: float | None = None
    previous_low: float | None = None
    labelled: list[dict[str, Any]] = []
    for pivot in pivots:
        label: str | None = None
        if pivot.kind == "HIGH":
            if previous_high is not None:
                label = "HH" if pivot.price > previous_high else "LH"
            previous_high = pivot.price
        else:
            if previous_low is not None:
                label = "HL" if pivot.price > previous_low else "LL"
            previous_low = pivot.price
        if label:
            labelled.append({
                "label": label,
                "kind": pivot.kind,
                "price": round(float(pivot.price), 10),
                "pivot_at": pivot.time,
                "confirmed_at": pivot.confirmed_at,
            })
    return labelled[-limit:]


def build_snapshot_from_klines(*, symbol: str, detected_at: Any, rows: Any) -> dict[str, Any]:
    detected = _ts(detected_at)
    if detected is None:
        return {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "capture_status": "FAILED",
            "error": "DETECTION_TIMESTAMP_INVALID",
            "symbol": str(symbol).upper(),
        }
    frame = _frame_from_klines(rows, detected)
    if frame.empty:
        return {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "capture_status": "FAILED",
            "error": "NO_CLOSED_15M_KLINES_BEFORE_DETECTION",
            "symbol": str(symbol).upper(),
            "detected_at": _iso(detected),
        }

    structure = smc.structure_events(frame, left=1, right=1)
    sequence = _swing_sequence(frame, left=1, right=1)
    elliott_wave = elliott.classify_frame(frame)
    mtf_profile = mtf_w3.classify_mtf(frame)
    closes = frame["close"].astype(float)
    ema20 = float(closes.ewm(span=20, adjust=False).mean().iloc[-1])
    last_close = float(closes.iloc[-1])
    baseline = frame["volume"].astype(float).iloc[-21:-1]
    volume_baseline = float(baseline.mean()) if not baseline.empty else None
    last_volume = float(frame["volume"].iloc[-1])
    volume_ratio = (
        last_volume / volume_baseline
        if volume_baseline is not None and volume_baseline > 0
        else None
    )
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "capture_status": "OK",
        "execution_effect": EXECUTION_EFFECT,
        "ready_mutation": READY_MUTATION,
        "strategy_mutation": STRATEGY_MUTATION,
        "live_order_change": LIVE_ORDER_CHANGE,
        "data_source": "BINANCE_SPOT_KLINES",
        "symbol": str(symbol).upper(),
        "timeframe": INTERVAL,
        "detected_at": _iso(detected),
        "causal_cutoff_rule": "KLINE_CLOSE_TIME_LT_FIRST_DISCOVERED_AT",
        "bars_used": int(len(frame)),
        "last_closed_at": _iso(frame.iloc[-1]["close_time"].to_pydatetime()),
        "swing_sequence": sequence,
        "swing_sequence_labels": [row["label"] for row in sequence],
        "last_confirmed_high": structure.get("last_confirmed_high"),
        "last_confirmed_low": structure.get("last_confirmed_low"),
        "smc_bias": structure.get("bias"),
        "last_structure_event": structure.get("last_event"),
        "bullish_choch": structure.get("bullish_choch"),
        "bullish_bos_after_choch": structure.get("bullish_bos_after_choch"),
        "fresh_bullish_choch_then_bos": bool(structure.get("fresh_bullish_choch_then_bos")),
        "elliott_wave": elliott_wave,
        "mtf_early_w3": mtf_profile,
        "ema20": round(ema20, 10),
        "last_close": round(last_close, 10),
        "close_vs_ema20_pct": round((last_close / ema20 - 1.0) * 100.0, 6) if ema20 > 0 else None,
        "last_closed_volume": round(last_volume, 8),
        "volume_ratio_20": round(volume_ratio, 6) if volume_ratio is not None else None,
    }


def capture_15m_snapshot(
    *,
    symbol: str,
    detected_at: Any,
    request_get: Callable[..., Any] = requests.get,
    timeout: float = 5.0,
    limit: int = DEFAULT_LIMIT,
) -> dict[str, Any]:
    detected = _ts(detected_at)
    if detected is None:
        return build_snapshot_from_klines(symbol=symbol, detected_at=detected_at, rows=[])
    end_ms = int(detected.timestamp() * 1000) - 1
    try:
        response = request_get(
            KLINE_URL,
            params={
                "symbol": str(symbol).upper(),
                "interval": INTERVAL,
                "endTime": end_ms,
                "limit": max(32, min(int(limit), 1000)),
            },
            timeout=timeout,
        )
        response.raise_for_status()
        rows = response.json()
        return build_snapshot_from_klines(symbol=symbol, detected_at=detected, rows=rows)
    except Exception as exc:
        return {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "capture_status": "FAILED",
            "error": f"{type(exc).__name__}:{exc}",
            "symbol": str(symbol).upper(),
            "detected_at": _iso(detected),
            "data_source": "BINANCE_SPOT_KLINES",
            "timeframe": INTERVAL,
            "causal_cutoff_rule": "KLINE_CLOSE_TIME_LT_FIRST_DISCOVERED_AT",
        }


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "build_snapshot_from_klines",
    "capture_15m_snapshot",
]
