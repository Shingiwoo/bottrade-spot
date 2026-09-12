from __future__ import annotations

"""Causal 15m-primary / 30m-secondary early-W3 research profile.

The profile is intentionally non-authoritative.  It reuses the already-fetched
15m Binance Spot klines from the initial-detection snapshot, derives 30m context
locally, and therefore adds no market-data network request to DETEKSI AWAL.

Pipeline under research:

    15m early LL/LH transition
      -> LH reclaim / W1 impulse
      -> 30m W2 context (closed or provisional)
      -> 15m refinement
      -> W3 candidate

FVG, terminal-demand overlap and volume are observability/confluence fields;
they never create READY, alter strategy/risk/room, or place an order.
"""

from typing import Any

import pandas as pd

from screener_v33 import smc
from screener_v33.spot_v4 import initial_detection_elliott_wave_profile_v1 as elliott

MODEL = "SPOT_V4_INITIAL_DETECTION_MTF_EARLY_W3_PROFILE_V1"
SCHEMA_VERSION = "1.0.0"
AUTHORITY = "RESEARCH_SHADOW_ONLY"
EXECUTION_EFFECT = "NONE"
READY_MUTATION = False
STRATEGY_MUTATION = False
RISK_MUTATION = False
ROOM_MUTATION = False
LIVE_ORDER_CHANGE = False

EARLY_STRUCTURE_DETECTED = "EARLY_STRUCTURE_DETECTED"
LH_RECLAIM_PENDING = "LH_RECLAIM_PENDING"
LH_RECLAIMED = "LH_RECLAIMED"
W1_IMPULSE_CONFIRMED = "W1_IMPULSE_CONFIRMED"
W2_30M_PULLBACK = "W2_30M_PULLBACK"
W2_30M_FIB_ZONE = "W2_30M_FIB_ZONE"
W2_30M_FIB_ZONE_PROVISIONAL = "W2_30M_FIB_ZONE_PROVISIONAL"
ENTRY_REFINEMENT_15M = "ENTRY_REFINEMENT_15M"
W3_ENTRY_CANDIDATE = "W3_ENTRY_CANDIDATE"
INVALID = "INVALID"
NO_SETUP = "NO_SETUP"

_W2_STAGES = {elliott.EW_W2_FIB_0383, elliott.EW_W2_FIB_0500}


def _round(value: Any) -> float | None:
    try:
        return round(float(value), 10)
    except (TypeError, ValueError):
        return None


def _safe_elliott(frame: pd.DataFrame, timeframe: str) -> dict[str, Any]:
    if frame is None or frame.empty:
        return {
            "model": elliott.MODEL,
            "stage": elliott.EW_NO_SETUP,
            "reason": "INSUFFICIENT_FRAME",
            "timeframe": timeframe,
        }
    out = dict(elliott.classify_frame(frame))
    out["timeframe"] = timeframe
    return out


def _resample_30m(frame15: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any] | None]:
    """Return fully closed 30m bars plus one optional causal provisional bar.

    Binance kline buckets are UTC-aligned.  A full 30m candle requires both
    constituent 15m candles.  A single closed 15m constituent is exposed only
    as PROVISIONAL secondary context and is never promoted to closed context.
    """
    if frame15 is None or frame15.empty:
        return pd.DataFrame(), None
    frame = frame15.copy()
    frame["open_time"] = pd.to_datetime(frame["open_time"], utc=True)
    frame["close_time"] = pd.to_datetime(frame["close_time"], utc=True)
    frame["bucket30"] = frame["open_time"].dt.floor("30min")
    groups: list[dict[str, Any]] = []
    provisional: dict[str, Any] | None = None
    for bucket, group in frame.groupby("bucket30", sort=True):
        group = group.sort_values("open_time")
        row = {
            "open_time": bucket,
            "open": float(group.iloc[0]["open"]),
            "high": float(group["high"].astype(float).max()),
            "low": float(group["low"].astype(float).min()),
            "close": float(group.iloc[-1]["close"]),
            "volume": float(group["volume"].astype(float).sum()),
            "close_time": group.iloc[-1]["close_time"],
            "constituent_15m_count": int(len(group)),
        }
        if len(group) >= 2:
            groups.append(row)
        else:
            provisional = row
    return pd.DataFrame(groups), provisional


def _append_provisional(frame30: pd.DataFrame, provisional: dict[str, Any] | None) -> pd.DataFrame:
    if provisional is None:
        return frame30.copy()
    row = dict(provisional)
    row.pop("constituent_15m_count", None)
    return pd.concat([frame30, pd.DataFrame([row])], ignore_index=True)


def _latest_bullish_fvg(frame: pd.DataFrame, lookback: int = 16) -> dict[str, Any] | None:
    """Classic three-candle bullish imbalance: candle[i].low > candle[i-2].high."""
    if frame is None or len(frame) < 3:
        return None
    start = max(2, len(frame) - max(3, int(lookback)))
    found: dict[str, Any] | None = None
    for i in range(start, len(frame)):
        left_high = float(frame.iloc[i - 2]["high"])
        right_low = float(frame.iloc[i]["low"])
        if right_low <= left_high:
            continue
        found = {
            "lower": _round(left_high),
            "upper": _round(right_low),
            "formed_at": getattr(frame.iloc[i].get("close_time"), "isoformat", lambda: frame.iloc[i].get("close_time"))(),
            "index": int(i),
        }
    return found


def _terminal_demand_zone(frame: pd.DataFrame, origin_ll: Any) -> dict[str, Any] | None:
    origin = _round(origin_ll)
    if origin is None or frame is None or frame.empty:
        return None
    tolerance = max(abs(origin) * 1e-8, 1e-12)
    matches = frame[(frame["low"].astype(float) - origin).abs() <= tolerance]
    if matches.empty:
        # Pivot prices can be represented with tiny float differences; choose
        # the closest causal candle only when it is effectively the same low.
        distances = (frame["low"].astype(float) - origin).abs()
        idx = distances.idxmin()
        if float(distances.loc[idx]) > max(abs(origin) * 1e-5, 1e-10):
            return None
        candle = frame.loc[idx]
    else:
        candle = matches.iloc[-1]
    body_top = max(float(candle["open"]), float(candle["close"]))
    return {
        "lower": origin,
        "upper": _round(body_top),
        "formed_at": getattr(candle.get("close_time"), "isoformat", lambda: candle.get("close_time"))(),
    }


def _overlaps(zone_a: dict[str, Any] | None, lower: Any, upper: Any) -> bool:
    if not zone_a:
        return False
    a0, a1 = _round(zone_a.get("lower")), _round(zone_a.get("upper"))
    b0, b1 = _round(lower), _round(upper)
    if None in {a0, a1, b0, b1}:
        return False
    lo_a, hi_a = min(a0, a1), max(a0, a1)
    lo_b, hi_b = min(b0, b1), max(b0, b1)
    return max(lo_a, lo_b) <= min(hi_a, hi_b)


def _volume_context(frame: pd.DataFrame) -> dict[str, Any]:
    if frame is None or frame.empty:
        return {"last_ratio_20": None, "expansion": False}
    volumes = frame["volume"].astype(float)
    baseline = volumes.iloc[-21:-1]
    mean = float(baseline.mean()) if not baseline.empty else 0.0
    last = float(volumes.iloc[-1])
    ratio = last / mean if mean > 0 else None
    return {
        "last_ratio_20": round(ratio, 6) if ratio is not None else None,
        "expansion": bool(ratio is not None and ratio >= 1.25),
    }


def classify_mtf(frame15: pd.DataFrame) -> dict[str, Any]:
    base: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "authority": AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "ready_mutation": READY_MUTATION,
        "strategy_mutation": STRATEGY_MUTATION,
        "risk_mutation": RISK_MUTATION,
        "room_mutation": ROOM_MUTATION,
        "live_order_change": LIVE_ORDER_CHANGE,
        "primary_timeframe": "15m",
        "secondary_timeframe": "30m",
        "latency_guard": "NO_ADDITIONAL_NETWORK_CALLS_RESAMPLE_15M_ONLY",
    }
    if frame15 is None or frame15.empty or len(frame15) < 8:
        return {**base, "stage": NO_SETUP, "reason": "INSUFFICIENT_15M_FRAME"}

    ew15 = _safe_elliott(frame15, "15m")
    frame30, provisional = _resample_30m(frame15)
    ew30 = _safe_elliott(frame30, "30m")
    ew30_provisional = None
    if provisional is not None:
        ew30_provisional = _safe_elliott(_append_provisional(frame30, provisional), "30m_PROVISIONAL")

    fib_lower = ew30.get("fib_0500")
    fib_upper = ew30.get("fib_0383")
    if fib_lower is None or fib_upper is None:
        source30 = ew30_provisional or {}
        fib_lower = source30.get("fib_0500")
        fib_upper = source30.get("fib_0383")

    fvg = _latest_bullish_fvg(frame15)
    demand = _terminal_demand_zone(frame15, ew15.get("origin_ll"))
    volume = _volume_context(frame15)
    fvg_fib_overlap = _overlaps(fvg, fib_lower, fib_upper)
    demand_fib_overlap = _overlaps(demand, fib_lower, fib_upper)

    stage15 = ew15.get("stage")
    stage30 = ew30.get("stage")
    stage30p = (ew30_provisional or {}).get("stage")

    stage = EARLY_STRUCTURE_DETECTED
    reason = "15M_CAUSAL_STRUCTURE_PRESENT"
    if stage15 == elliott.EW_INVALID or stage30 == elliott.EW_INVALID:
        stage, reason = INVALID, "ELLIOTT_ORIGIN_INVALIDATED"
    elif stage30 in _W2_STAGES:
        stage, reason = W2_30M_FIB_ZONE, "CLOSED_30M_W2_IN_0383_0500_FAMILY"
    elif stage30p in _W2_STAGES:
        stage, reason = W2_30M_FIB_ZONE_PROVISIONAL, "PROVISIONAL_30M_W2_IN_0383_0500_FAMILY"
    elif stage30 in {elliott.EW_W2_DEEP, elliott.EW_W3_CANDIDATE}:
        stage, reason = W2_30M_PULLBACK, "30M_W2_OR_POST_W2_CONTEXT"
    elif stage15 == elliott.EW_PRE_RECLAIM:
        stage, reason = LH_RECLAIM_PENDING, "15M_LH_NOT_RECLAIMED"
    elif stage15 == elliott.EW_W1_RECLAIM:
        stage, reason = W1_IMPULSE_CONFIRMED, "15M_W1_RECLAIM_CONFIRMED"
    elif stage15 in _W2_STAGES:
        stage, reason = ENTRY_REFINEMENT_15M, "15M_W2_REFINEMENT_ACTIVE"
    elif stage15 == elliott.EW_W3_CANDIDATE:
        stage, reason = W3_ENTRY_CANDIDATE, "15M_POST_W2_REBOUND_CONFIRMED"

    # 15m remains primary.  A closed 30m W2 zone upgrades context but cannot
    # delay DETEKSI AWAL.  W3 remains a candidate only, never trading authority.
    confluence_score = 0
    confluence_score += 30 if stage15 not in {elliott.EW_NO_SETUP, elliott.EW_PRE_RECLAIM, elliott.EW_INVALID} else 0
    confluence_score += 20 if stage30 in _W2_STAGES else (10 if stage30p in _W2_STAGES else 0)
    confluence_score += 20 if stage15 in _W2_STAGES | {elliott.EW_W3_CANDIDATE} else 0
    confluence_score += 10 if fvg_fib_overlap else 0
    confluence_score += 10 if demand_fib_overlap else 0
    confluence_score += 10 if volume.get("expansion") else 0

    return {
        **base,
        "stage": stage,
        "reason": reason,
        "elliott_15m": ew15,
        "elliott_30m_closed": ew30,
        "elliott_30m_provisional": ew30_provisional,
        "closed_30m_bars": int(len(frame30)),
        "has_30m_provisional_bar": provisional is not None,
        "fib_30m_zone": {
            "lower_0500": _round(fib_lower),
            "upper_0383": _round(fib_upper),
        },
        "bullish_fvg_15m": fvg,
        "terminal_demand_15m": demand,
        "fvg_overlaps_30m_fib": fvg_fib_overlap,
        "demand_overlaps_30m_fib": demand_fib_overlap,
        "volume_15m": volume,
        "confluence_score_research": int(confluence_score),
        "entry_authority": "NO",
    }


__all__ = ["MODEL", "SCHEMA_VERSION", "classify_mtf"]
