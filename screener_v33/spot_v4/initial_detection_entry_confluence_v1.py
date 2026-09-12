from __future__ import annotations

"""Research-only early-entry confluence for initial detection.

The model freezes the first confirmed HH after an LL/LH bearish anchor,
then evaluates the first post-W1 pullback against Fib 0.383/0.500/0.618.
Existing project SMC owns pivot, BOS/CHoCH, FVG and order-block semantics.
30m context is derived only from complete pairs of causal 15m candles.
It never creates READY or execution intent.
"""

from typing import Any
import math
import pandas as pd

from screener_v33 import smc
from screener_v33.indicators import calc_rsi

MODEL = "SPOT_V4_INITIAL_DETECTION_ENTRY_CONFLUENCE_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"
READY_MUTATION = False
STRATEGY_MUTATION = False
RISK_MUTATION = False
ROOM_MUTATION = False
LIVE_ORDER_CHANGE = False

NO_SETUP = "NO_SETUP"
W1_RECLAIM = "W1_RECLAIM"
W2_STRICT = "W2_STRICT_0383_0500"
W2_RELAXED = "W2_RELAXED_0500_0618"
W2_DEEP = "W2_DEEP_GT_0618"
W3_CANDIDATE = "W3_EARLY_CANDIDATE"
INVALID = "INVALID_ORIGIN_BREAK"


def _r(value: Any, digits: int = 10) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return round(number, digits) if math.isfinite(number) else None


def _labelled_pivots(frame: pd.DataFrame) -> list[dict[str, Any]]:
    highs, lows = smc.confirmed_pivots(frame, left=1, right=1)
    pivots = sorted([*highs, *lows], key=lambda p: (p.index, p.kind))
    previous_high = None
    previous_low = None
    out: list[dict[str, Any]] = []
    for pivot in pivots:
        label = None
        if pivot.kind == "HIGH":
            if previous_high is not None:
                label = "HH" if pivot.price > previous_high else "LH"
            previous_high = pivot.price
        else:
            if previous_low is not None:
                label = "HL" if pivot.price > previous_low else "LL"
            previous_low = pivot.price
        if label:
            out.append({
                "kind": pivot.kind,
                "label": label,
                "index": int(pivot.index),
                "confirmed_index": int(pivot.confirmed_index),
                "price": float(pivot.price),
                "pivot_at": pivot.time,
                "confirmed_at": pivot.confirmed_at,
            })
    return out


def _first_complete_episode(frame: pd.DataFrame) -> dict[str, Any] | None:
    """Return latest LL/LH -> first-HH episode, never a later max-high."""
    pivots = _labelled_pivots(frame)
    episodes: list[dict[str, Any]] = []
    for pos, origin in enumerate(pivots):
        if origin["kind"] != "LOW" or origin["label"] != "LL":
            continue
        prior_highs = [p for p in pivots[:pos] if p["kind"] == "HIGH" and p["label"] == "LH"]
        if not prior_highs:
            continue
        target = prior_highs[-1]
        if target["index"] >= origin["index"] or target["price"] <= origin["price"]:
            continue
        highs_after = [
            p for p in pivots[pos + 1:]
            if p["kind"] == "HIGH" and p["index"] > origin["index"] and p["price"] > target["price"]
        ]
        if not highs_after:
            continue
        wave1 = highs_after[0]
        episodes.append({"origin": origin, "target": target, "wave1": wave1})
    return episodes[-1] if episodes else None


def _complete_30m(frame15: pd.DataFrame) -> pd.DataFrame:
    if frame15 is None or frame15.empty or len(frame15) < 2:
        return pd.DataFrame()
    data = frame15.copy().sort_values("open_time").reset_index(drop=True)
    data["bucket"] = pd.to_datetime(data["open_time"], utc=True).dt.floor("30min")
    rows: list[dict[str, Any]] = []
    for bucket, group in data.groupby("bucket", sort=True):
        group = group.sort_values("open_time")
        if len(group) != 2:
            continue
        opens = list(pd.to_datetime(group["open_time"], utc=True))
        if opens[1] - opens[0] != pd.Timedelta(minutes=15):
            continue
        rows.append({
            "open_time": bucket,
            "open": float(group.iloc[0]["open"]),
            "high": float(group["high"].max()),
            "low": float(group["low"].min()),
            "close": float(group.iloc[-1]["close"]),
            "volume": float(group["volume"].sum()),
            "close_time": group.iloc[-1]["close_time"],
        })
    return pd.DataFrame(rows)


def _overlap(zone_low: float, zone_high: float, evidence: Any) -> dict[str, Any]:
    if not isinstance(evidence, dict):
        return {"overlap": False, "overlap_pct_of_fib_zone": 0.0}
    try:
        low = float(evidence["low"])
        high = float(evidence["high"])
    except (KeyError, TypeError, ValueError):
        return {"overlap": False, "overlap_pct_of_fib_zone": 0.0}
    intersection = max(0.0, min(zone_high, high) - max(zone_low, low))
    width = max(0.0, zone_high - zone_low)
    return {
        "overlap": intersection > 0,
        "overlap_pct_of_fib_zone": round(intersection / width * 100.0, 4) if width > 0 else 0.0,
    }


def classify_frame(frame15: pd.DataFrame) -> dict[str, Any]:
    base = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "authority": "RESEARCH_SHADOW_ONLY",
        "execution_effect": EXECUTION_EFFECT,
        "ready_mutation": READY_MUTATION,
        "strategy_mutation": STRATEGY_MUTATION,
        "risk_mutation": RISK_MUTATION,
        "room_mutation": ROOM_MUTATION,
        "live_order_change": LIVE_ORDER_CHANGE,
    }
    if frame15 is None or frame15.empty or len(frame15) < 8:
        return {**base, "stage": NO_SETUP, "reason": "INSUFFICIENT_15M_FRAME"}

    frame = frame15.copy().reset_index(drop=True)
    episode = _first_complete_episode(frame)
    if episode is None:
        return {**base, "stage": NO_SETUP, "reason": "NO_CONFIRMED_LL_LH_TO_FIRST_HH_EPISODE"}
    origin = episode["origin"]
    target = episode["target"]
    wave1 = episode["wave1"]
    impulse = wave1["price"] - origin["price"]
    if impulse <= 0:
        return {**base, "stage": NO_SETUP, "reason": "IMPULSE_RANGE_INVALID"}

    fib383 = wave1["price"] - 0.383 * impulse
    fib500 = wave1["price"] - 0.500 * impulse
    fib618 = wave1["price"] - 0.618 * impulse
    strict_low, strict_high = fib500, fib383
    relaxed_low, relaxed_high = fib618, fib383

    structure15 = smc.structure_events(frame, left=1, right=1)
    wave1_known_index = min(int(wave1["confirmed_index"]), len(frame) - 1)
    wave1_frame = frame.iloc[: wave1_known_index + 1].copy()
    wave1_fvg = smc.latest_fvg(wave1_frame).get("bullish")
    order_block = smc.order_block_from_bos(frame, structure15).get("bullish")
    fvg_strict = _overlap(strict_low, strict_high, wave1_fvg)
    fvg_relaxed = _overlap(relaxed_low, relaxed_high, wave1_fvg)
    ob_strict = _overlap(strict_low, strict_high, order_block)
    ob_relaxed = _overlap(relaxed_low, relaxed_high, order_block)

    post = frame.iloc[int(wave1["index"]) + 1:].copy()
    pullback_low = None
    pullback_at = None
    retracement = None
    first_zone_index = None
    stage = W1_RECLAIM
    reason = "FIRST_HH_CONFIRMED_AFTER_LH"
    if not post.empty:
        for index, row in post.iterrows():
            low = float(row["low"])
            ratio = (wave1["price"] - low) / impulse
            if low < origin["price"]:
                stage = INVALID
                reason = "ORIGIN_LL_BROKEN"
                pullback_low, retracement, first_zone_index = low, ratio, int(index)
                pullback_at = row.get("close_time")
                break
            if ratio >= 0.383:
                pullback_low, retracement, first_zone_index = low, ratio, int(index)
                pullback_at = row.get("close_time")
                if ratio <= 0.500:
                    stage, reason = W2_STRICT, "FIRST_PULLBACK_REACHED_0383_0500"
                elif ratio <= 0.618:
                    stage, reason = W2_RELAXED, "FIRST_PULLBACK_REACHED_0500_0618"
                else:
                    stage, reason = W2_DEEP, "FIRST_PULLBACK_DEEPER_THAN_0618"
                break

    frame30 = _complete_30m(frame)
    structure30 = smc.structure_events(frame30, left=1, right=1) if not frame30.empty else {}
    close30 = float(frame30.iloc[-1]["close"]) if not frame30.empty else None
    ema30 = float(frame30["close"].astype(float).ewm(span=20, adjust=False).mean().iloc[-1]) if not frame30.empty else None
    last30_event = structure30.get("last_event") if isinstance(structure30, dict) else None
    support_votes = 0
    support_votes += int(structure30.get("bias") == "BULLISH") if isinstance(structure30, dict) else 0
    support_votes += int(isinstance(last30_event, dict) and last30_event.get("direction") == "BULLISH")
    support_votes += int(close30 is not None and ema30 is not None and close30 >= ema30)
    supportive30 = support_votes >= 2

    closes = frame["close"].astype(float)
    ema15 = float(closes.ewm(span=20, adjust=False).mean().iloc[-1])
    rsi_series = calc_rsi(closes, 14)
    rsi15 = _r(rsi_series.iloc[-1], 6) if not rsi_series.empty else None
    volume = frame["volume"].astype(float)
    rolling = volume.shift(1).rolling(20, min_periods=5).mean()
    ratios = volume / rolling.replace(0, float("nan"))
    impulse_slice = ratios.iloc[max(0, int(origin["index"])): wave1_known_index + 1]
    impulse_volume_expansion = bool(not impulse_slice.dropna().empty and float(impulse_slice.max()) >= 1.5)
    pullback_volume_ratio = None
    if first_zone_index is not None and first_zone_index < len(ratios) and pd.notna(ratios.iloc[first_zone_index]):
        pullback_volume_ratio = float(ratios.iloc[first_zone_index])
    pullback_volume_contraction = bool(pullback_volume_ratio is not None and pullback_volume_ratio <= 1.0)
    momentum_supportive = bool(rsi15 is not None and 45.0 <= rsi15 <= 75.0 and float(closes.iloc[-1]) >= ema15)

    has_zone = stage in {W2_STRICT, W2_RELAXED}
    fib_overlap_strict = bool(fvg_strict["overlap"] or ob_strict["overlap"])
    fib_overlap_relaxed = bool(fvg_relaxed["overlap"] or ob_relaxed["overlap"])
    strict_qualified = bool(stage == W2_STRICT and fib_overlap_strict and supportive30)
    relaxed_qualified = bool(stage in {W2_STRICT, W2_RELAXED} and fib_overlap_relaxed and supportive30)

    score = 0
    score += 2 if structure15.get("bias") == "BULLISH" else 0
    score += 1 if bool(structure15.get("fresh_bullish_choch_then_bos")) else 0
    score += 2 if has_zone else 0
    score += 1 if fib_overlap_relaxed else 0
    score += 1 if supportive30 else 0
    score += 1 if impulse_volume_expansion else 0
    score += 1 if pullback_volume_contraction else 0
    score += 1 if momentum_supportive else 0
    tier = "A" if score >= 8 else ("B" if score >= 6 else ("C" if score >= 4 else "WATCH"))

    if first_zone_index is not None and stage in {W2_STRICT, W2_RELAXED}:
        after_zone = frame.iloc[first_zone_index + 1:]
        if not after_zone.empty and bool((after_zone["close"].astype(float) > wave1["price"]).any()):
            stage = W3_CANDIDATE
            reason = "POST_W2_CLOSE_ABOVE_FIRST_W1_HIGH"

    return {
        **base,
        "stage": stage,
        "reason": reason,
        "candidate_tier": tier,
        "confluence_score": score,
        "origin_ll": _r(origin["price"]),
        "origin_ll_at": origin["pivot_at"],
        "target_lh": _r(target["price"]),
        "target_lh_at": target["pivot_at"],
        "wave1_first_hh": _r(wave1["price"]),
        "wave1_first_hh_at": wave1["pivot_at"],
        "wave1_confirmed_at": wave1["confirmed_at"],
        "fib_0383": _r(fib383),
        "fib_0500": _r(fib500),
        "fib_0618": _r(fib618),
        "strict_zone": {"low": _r(strict_low), "high": _r(strict_high)},
        "relaxed_zone": {"low": _r(relaxed_low), "high": _r(relaxed_high)},
        "pullback_low": _r(pullback_low),
        "pullback_at": str(pullback_at) if pullback_at is not None else None,
        "wave2_retracement_ratio": _r(retracement, 6),
        "wave1_fvg": wave1_fvg,
        "wave1_fvg_strict_overlap": fvg_strict,
        "wave1_fvg_relaxed_overlap": fvg_relaxed,
        "bullish_order_block": order_block,
        "order_block_strict_overlap": ob_strict,
        "order_block_relaxed_overlap": ob_relaxed,
        "strict_qualified": strict_qualified,
        "relaxed_qualified": relaxed_qualified,
        "context_15m": {
            "bias": structure15.get("bias"),
            "fresh_bullish_choch_then_bos": bool(structure15.get("fresh_bullish_choch_then_bos")),
            "last_event": structure15.get("last_event"),
            "ema20": _r(ema15),
            "rsi14": rsi15,
        },
        "context_30m": {
            "bars": int(len(frame30)),
            "bias": structure30.get("bias") if isinstance(structure30, dict) else None,
            "last_event": last30_event,
            "close": _r(close30),
            "ema20": _r(ema30),
            "support_votes": support_votes,
            "supportive": supportive30,
        },
        "volume": {
            "impulse_expansion_ge_1_5x": impulse_volume_expansion,
            "pullback_ratio20": _r(pullback_volume_ratio, 6),
            "pullback_contraction_le_1x": pullback_volume_contraction,
        },
        "momentum_supportive": momentum_supportive,
        "policy_note": "STRICT_0383_0500_AND_RELAXED_0383_0618_ARE_RESEARCHED_SEPARATELY",
    }


__all__ = ["MODEL", "SCHEMA_VERSION", "classify_frame"]
