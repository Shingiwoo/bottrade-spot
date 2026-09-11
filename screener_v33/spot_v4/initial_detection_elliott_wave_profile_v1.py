from __future__ import annotations

"""Deterministic Elliott-style context for Spot V4 initial detection.

This module is research/observability only. It does not claim discretionary
Elliott Wave interpretation. Instead it projects the already-causal 15m price
structure into a bounded state machine that is useful for replay:

    bearish LL/LH structure
        -> W1 reclaim of the latest LH
        -> W2 retracement of the LL->W1-high impulse
        -> W3 continuation candidate after the pullback

The only Fibonacci levels owned by V1 are 0.383 and 0.500 because those are the
levels under current research. No READY, strategy, risk, room or order decision
may depend on this module.
"""

from dataclasses import dataclass
from typing import Any

import pandas as pd

from screener_v33 import smc

MODEL = "SPOT_V4_INITIAL_DETECTION_ELLIOTT_WAVE_PROFILE_V1"
SCHEMA_VERSION = "1.0.0"
TIMEFRAME = "15m"
EXECUTION_EFFECT = "NONE"
READY_MUTATION = False
STRATEGY_MUTATION = False
RISK_MUTATION = False
ROOM_MUTATION = False
LIVE_ORDER_CHANGE = False

EW_PRE_RECLAIM = "EW_PRE_RECLAIM"
EW_W1_RECLAIM = "EW_W1_RECLAIM"
EW_W2_FIB_0383 = "EW_W2_FIB_0383"
EW_W2_FIB_0500 = "EW_W2_FIB_0500"
EW_W2_DEEP = "EW_W2_DEEP"
EW_W3_CANDIDATE = "EW_W3_CANDIDATE"
EW_INVALID = "EW_INVALID"
EW_NO_SETUP = "EW_NO_SETUP"

PROFILE_DOUBLE_LL = "EARLY_RECLAIM_DOUBLE_LL"
PROFILE_DELAYED = "EARLY_RECLAIM_DELAYED"
PROFILE_COMPRESSED = "EARLY_RECLAIM_COMPRESSED"
PROFILE_CONFIRMED_FLIP = "BULLISH_FLIP_HH_HL"
PROFILE_GENERIC = "EARLY_RECLAIM_GENERIC"


@dataclass(frozen=True)
class BearishAnchor:
    origin_low_index: int
    origin_low: float
    origin_confirmed_at: Any
    target_lh_index: int
    target_lh: float
    target_lh_confirmed_at: Any
    previous_low: float
    previous_high: float


def _round(value: float | None) -> float | None:
    return round(float(value), 10) if value is not None else None


def _serial_time(value: Any) -> Any:
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return value


def _labelled_pivots(frame: pd.DataFrame) -> list[dict[str, Any]]:
    highs, lows = smc.confirmed_pivots(frame, left=1, right=1)
    pivots = sorted([*highs, *lows], key=lambda pivot: (pivot.index, pivot.kind))
    previous_high: float | None = None
    previous_low: float | None = None
    labelled: list[dict[str, Any]] = []
    for pivot in pivots:
        label: str | None = None
        if pivot.kind == "HIGH":
            if previous_high is not None:
                label = "HH" if pivot.price > previous_high else "LH"
            previous_high = float(pivot.price)
        else:
            if previous_low is not None:
                label = "HL" if pivot.price > previous_low else "LL"
            previous_low = float(pivot.price)
        labelled.append({
            "index": int(pivot.index),
            "kind": pivot.kind,
            "price": float(pivot.price),
            "label": label,
            "time": pivot.time,
            "confirmed_at": pivot.confirmed_at,
        })
    return labelled


def _latest_bearish_anchor(frame: pd.DataFrame) -> BearishAnchor | None:
    labelled = _labelled_pivots(frame)
    lows = [row for row in labelled if row["kind"] == "LOW"]
    highs = [row for row in labelled if row["kind"] == "HIGH"]
    for origin in reversed(lows):
        prior_lows = [row for row in lows if row["index"] < origin["index"]]
        prior_highs = [row for row in highs if row["index"] < origin["index"]]
        if not prior_lows or len(prior_highs) < 2:
            continue
        previous_low = prior_lows[-1]
        target_lh = prior_highs[-1]
        previous_high = prior_highs[-2]
        is_ll = float(origin["price"]) <= float(previous_low["price"])
        is_lh = float(target_lh["price"]) < float(previous_high["price"])
        if not (is_ll and is_lh):
            continue
        return BearishAnchor(
            origin_low_index=int(origin["index"]),
            origin_low=float(origin["price"]),
            origin_confirmed_at=origin["confirmed_at"],
            target_lh_index=int(target_lh["index"]),
            target_lh=float(target_lh["price"]),
            target_lh_confirmed_at=target_lh["confirmed_at"],
            previous_low=float(previous_low["price"]),
            previous_high=float(previous_high["price"]),
        )
    return None


def _structure_profile(frame: pd.DataFrame, anchor: BearishAnchor, reclaim_index: int | None) -> str:
    labels = [
        row["label"]
        for row in _labelled_pivots(frame)
        if row["label"] and row["index"] <= (reclaim_index if reclaim_index is not None else len(frame) - 1)
    ]
    tail = labels[-8:]
    joined = ">".join(tail)
    if "LL>LH>LL>HH>HL" in joined:
        return PROFILE_CONFIRMED_FLIP
    if "LL>LH>LL>LH>LL" in joined:
        return PROFILE_COMPRESSED
    if tail[-4:] == ["LL", "LH", "LL", "LL"]:
        return PROFILE_DOUBLE_LL
    if reclaim_index is not None and reclaim_index - anchor.origin_low_index >= 3:
        return PROFILE_DELAYED
    return PROFILE_GENERIC


def classify_geometry(
    *,
    origin_low: float,
    target_lh: float,
    wave1_high: float | None,
    pullback_low: float | None,
    rebound_high_close: float | None = None,
) -> dict[str, Any]:
    """Pure geometry classifier used by tests and the frame adapter.

    ``wave1_high`` must be the high reached only after the latest LH was touched.
    ``pullback_low`` must be measured only after that high.
    """
    origin = float(origin_low)
    lh = float(target_lh)
    if origin <= 0 or lh <= origin:
        return {"stage": EW_NO_SETUP, "reason": "ANCHOR_GEOMETRY_INVALID"}
    if wave1_high is None or float(wave1_high) < lh:
        return {
            "stage": EW_PRE_RECLAIM,
            "reason": "LH_NOT_RECLAIMED",
            "origin_low": _round(origin),
            "target_lh": _round(lh),
        }
    high = float(wave1_high)
    impulse = high - origin
    if impulse <= 0:
        return {"stage": EW_NO_SETUP, "reason": "IMPULSE_RANGE_INVALID"}
    fib_0383 = high - 0.383 * impulse
    fib_0500 = high - 0.500 * impulse
    out: dict[str, Any] = {
        "stage": EW_W1_RECLAIM,
        "reason": "W1_RECLAIM_CONFIRMED",
        "origin_low": _round(origin),
        "target_lh": _round(lh),
        "wave1_high": _round(high),
        "fib_0383": _round(fib_0383),
        "fib_0500": _round(fib_0500),
        "pullback_low": _round(pullback_low),
        "wave2_retracement_ratio": None,
        "rebound_ratio": None,
    }
    if pullback_low is None:
        return out
    low = float(pullback_low)
    if low < origin:
        out["stage"] = EW_INVALID
        out["reason"] = "WAVE1_ORIGIN_INVALIDATED"
        out["wave2_retracement_ratio"] = round((high - low) / impulse, 6)
        return out
    retracement = (high - low) / impulse
    out["wave2_retracement_ratio"] = round(retracement, 6)
    if retracement < 0.383:
        out["stage"] = EW_W1_RECLAIM
        out["reason"] = "PULLBACK_SHALLOWER_THAN_0383"
    elif retracement < 0.500:
        out["stage"] = EW_W2_FIB_0383
        out["reason"] = "W2_REACHED_0383_ZONE"
    elif retracement <= 0.618:
        out["stage"] = EW_W2_FIB_0500
        out["reason"] = "W2_REACHED_0500_ZONE"
    else:
        out["stage"] = EW_W2_DEEP
        out["reason"] = "W2_RETRACEMENT_DEEPER_THAN_0618"

    if rebound_high_close is not None and high > low and out["stage"] in {
        EW_W2_FIB_0383,
        EW_W2_FIB_0500,
        EW_W2_DEEP,
    }:
        rebound_ratio = (float(rebound_high_close) - low) / (high - low)
        out["rebound_ratio"] = round(rebound_ratio, 6)
        if rebound_ratio >= 0.500:
            out["stage"] = EW_W3_CANDIDATE
            out["reason"] = "POST_W2_REBOUND_GE_50PCT"
    return out


def classify_frame(frame: pd.DataFrame) -> dict[str, Any]:
    base: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "timeframe": TIMEFRAME,
        "execution_effect": EXECUTION_EFFECT,
        "ready_mutation": READY_MUTATION,
        "strategy_mutation": STRATEGY_MUTATION,
        "risk_mutation": RISK_MUTATION,
        "room_mutation": ROOM_MUTATION,
        "live_order_change": LIVE_ORDER_CHANGE,
        "authority": "RESEARCH_SHADOW_ONLY",
    }
    if frame is None or frame.empty or len(frame) < 8:
        return {**base, "stage": EW_NO_SETUP, "reason": "INSUFFICIENT_FRAME"}

    anchor = _latest_bearish_anchor(frame)
    if anchor is None:
        return {**base, "stage": EW_NO_SETUP, "reason": "NO_CAUSAL_LL_LH_ANCHOR"}

    post_origin = frame.iloc[anchor.origin_low_index:].copy()
    touched = post_origin[post_origin["high"].astype(float) >= anchor.target_lh]
    reclaim_index: int | None = None
    reclaim_at = None
    if not touched.empty:
        reclaim_index = int(touched.index[0]) if isinstance(touched.index[0], int) else frame.index.get_loc(touched.index[0])
        if reclaim_index < anchor.origin_low_index:
            reclaim_index = anchor.origin_low_index + int(post_origin.index.get_loc(touched.index[0]))
        reclaim_at = frame.iloc[reclaim_index].get("close_time")

    profile = _structure_profile(frame, anchor, reclaim_index)
    result: dict[str, Any] = {
        **base,
        "structure_profile": profile,
        "origin_ll": _round(anchor.origin_low),
        "origin_ll_confirmed_at": _serial_time(anchor.origin_confirmed_at),
        "target_lh": _round(anchor.target_lh),
        "target_lh_confirmed_at": _serial_time(anchor.target_lh_confirmed_at),
        "lh_touch_at": _serial_time(reclaim_at),
        "lh_touch_confirmed": reclaim_index is not None,
    }
    if reclaim_index is None:
        return {**result, **classify_geometry(
            origin_low=anchor.origin_low,
            target_lh=anchor.target_lh,
            wave1_high=None,
            pullback_low=None,
        )}

    after_reclaim = frame.iloc[reclaim_index:]
    high_values = after_reclaim["high"].astype(float)
    high_position = int(high_values.values.argmax())
    wave1_index = reclaim_index + high_position
    wave1_high = float(frame.iloc[wave1_index]["high"])
    wave1_high_at = frame.iloc[wave1_index].get("close_time")

    after_high = frame.iloc[wave1_index + 1:]
    pullback_low: float | None = None
    pullback_index: int | None = None
    rebound_high_close: float | None = None
    if not after_high.empty:
        lows = after_high["low"].astype(float)
        low_position = int(lows.values.argmin())
        pullback_index = wave1_index + 1 + low_position
        pullback_low = float(frame.iloc[pullback_index]["low"])
        after_pullback = frame.iloc[pullback_index + 1:]
        if not after_pullback.empty:
            rebound_high_close = float(after_pullback["close"].astype(float).max())

    geometry = classify_geometry(
        origin_low=anchor.origin_low,
        target_lh=anchor.target_lh,
        wave1_high=wave1_high,
        pullback_low=pullback_low,
        rebound_high_close=rebound_high_close,
    )
    result.update(geometry)
    result["wave1_high_at"] = _serial_time(wave1_high_at)
    result["pullback_low_at"] = (
        _serial_time(frame.iloc[pullback_index].get("close_time"))
        if pullback_index is not None else None
    )
    result["wave1_reclaim_close_confirmed"] = bool(
        (frame.iloc[reclaim_index:]["close"].astype(float) > anchor.target_lh).any()
    )
    return result


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "classify_frame",
    "classify_geometry",
]
