from __future__ import annotations

"""R4: ONLY horizontal/ascending/descending local ranges; FAST 15m->5m->1m.

Non-authoritative snapshot. Parent 15m is never overwritten by local TF.
Missing/not-valid range is NO_VALID_RANGE, *not* a reason to skip trading.
"""

from dataclasses import replace
from datetime import timedelta
from hashlib import sha256
from math import isfinite
from typing import Any, Mapping, Sequence
import json

import pandas as pd

from research.bs_coin_structure_regime_s6 import (
    ResearchGeometryProfile, _closed, _time, classify_coin_structure,
)
from research.tv_hhll_5x5_pine_state_comparator_v2 import compare_hhll

MODEL = "BS_R4_FAST_THREE_RANGING_HIERARCHICAL_V1"
OWNER_TF = "15m"
TF_ORDER = ("15m", "5m", "1m")
TF_MIN = {"15m": 15, "5m": 5, "1m": 1}
RANGES = frozenset(("HORIZONTAL_RANGE", "ASCENDING_CHANNEL", "DESCENDING_CHANNEL"))
SAFETY = {
    "research_only": True, "ready_mutation": False, "paper_mutation": False,
    "telegram_mutation": False, "be_mutation": False,
    "live_order_change": False, "stop_widening": False,
    "macro_owner_change": False, "canonical_parent_replacement": False,
    "micro_1m_ready_authority": False, "selection_uses_outcome": False,
    "no_valid_range_is_trade_veto": False,
}


def asof_spot_klines(
    raw: Sequence[Sequence[Any]], *, timeframe: str,
    decision_cutoff: Any, generation_id: str,
) -> pd.DataFrame:
    """Binance Spot OHLC: strictly closed as-of T0, no future price contamination."""
    if timeframe not in TF_MIN:
        raise ValueError("UNSUPPORTED_R4_TIMEFRAME")
    if not generation_id:
        raise ValueError("GENERATION_REQUIRED")
    cutoff = _time(decision_cutoff)
    step = TF_MIN[timeframe] * 60_000
    frames = []
    for bar in raw:
        if not isinstance(bar, (tuple, list)) or len(bar) < 7:
            raise ValueError("INVALID_SPOT_KLINE_SOURCE")
        open_ms, close_ms = int(bar[0]), int(bar[6])
        if close_ms != open_ms + step - 1:
            raise ValueError("SOURCE_KLINE_CLOSE_TIME_MISMATCH")
        if pd.Timestamp(close_ms, unit="ms", tz="UTC") > cutoff:
            continue
        frames.append({
            "open_time": pd.Timestamp(open_ms, unit="ms", tz="UTC"),
            "close_time": pd.Timestamp(close_ms, unit="ms", tz="UTC"),
            "open": float(bar[1]), "high": float(bar[2]),
            "low": float(bar[3]), "close": float(bar[4]),
            "generation_id": generation_id,
            "source_version": "PUBLIC_BINANCE_SPOT_CLOSED_R4",
            "is_closed": True,
        })
    if len(frames) < 65:
        raise ValueError("INSUFFICIENT_65_CLOSED_BARS")
    return _closed(pd.DataFrame(frames), cutoff, generation_id, timeframe)


def _profile_for_tf(original: ResearchGeometryProfile, tf: str) -> ResearchGeometryProfile:
    original.checked()
    if tf not in TF_MIN:
        raise ValueError("INVALID_CHILD_TIMEFRAME")
    # Preserve a constant slope tolerance per 15 minutes, not a raw
    # percent-per-candle tolerance (which would favor 1m slopes).
    scale = TF_MIN[tf] / TF_MIN[OWNER_TF]
    return replace(
        original, profile_id=original.profile_id + "_R4_" + tf,
        flat_slope_pct_per_bar=original.flat_slope_pct_per_bar * scale,
        parallel_tolerance_pct_per_bar=original.parallel_tolerance_pct_per_bar * scale,
    )


def _tf_observation(
    *, tf: str, symbol: str, generation: str, cutoff: pd.Timestamp,
    source: pd.DataFrame, base_profile: ResearchGeometryProfile,
) -> dict[str, Any]:
    df = _closed(source, cutoff, generation, tf)
    if len(df) < 65:
        return {
            "timeframe": tf, "valid": False, "reason": "INSUFFICIENT_CLOSED_BARS",
            "ranging_candidate": None,
        }
    last_close = df.iloc[-1]["close_time"]
    if (cutoff - last_close).total_seconds() > TF_MIN[tf] * 60:
        return {
            "timeframe": tf, "valid": False, "reason": "STALE_CLOSED_BAR_AT_T0",
            "ranging_candidate": None,
            "last_closed_at": last_close.isoformat(),
        }
    hhll = compare_hhll(df, decision_cutoff=cutoff)
    receipts = [{
        "kind": p["kind"], "price": p["price"],
        "pivot_time": p["pivot_time"], "available_at": p["available_at"],
        "source_tf": tf, "generation_id": generation,
        "source_version": "TV_HHLL_S3_PARTIAL_PINE_PARITY_R4",
        "right_bars": 5, "confirmation": "CONFIRMED_5X5",
    } for p in hhll["points"]]
    p = _profile_for_tf(base_profile, tf)
    geometry = classify_coin_structure(
        symbol=symbol, timeframe=tf, generation_id=generation,
        decision_cutoff=cutoff, closed_bars=df,
        confirmed_anchors=receipts, profile=p,
        event_receipts=[],
    )
    label = geometry["primary_regime"]
    out: dict[str, Any] = {
        "timeframe": tf, "valid": False, "reason": None,
        "ranging_candidate": label if label in RANGES else None,
        "original_structure_label": label,
        "last_closed_at": last_close.isoformat(),
        "closed_bars": len(df),
        "confirmed_pivot_receipts": len(receipts),
        "flat_threshold_pct_per_bar": p.flat_slope_pct_per_bar,
        "parallel_threshold_pct_per_bar": p.parallel_tolerance_pct_per_bar,
        "threshold_profile": p.profile_id,
        "parity_status": hhll["parity_status"],
        "upper_at_t0": None, "lower_at_t0": None,
        "position_fraction": None,
        "post_confirmation_closed_bars": 0, "breach_count": 0,
        "last_both_boundaries_known_at": None,
    }
    if label not in RANGES:
        out["reason"] = "NO_THREE_RANGE_GEOMETRIC_CANDIDATE"
        return out
    g = geometry["geometry"]
    if not g or g["intersection_or_degenerate"] or not g["residual_fit_valid"]:
        out["reason"] = "INVALID_GEOMETRY"
        return out
    upper, lower = g["upper"], g["lower"]
    last_both = max(
        _time(upper["anchors"][-1]["available_at"]),
        _time(lower["anchors"][-1]["available_at"]),
    )
    if last_both > cutoff:
        raise ValueError("FUTURE_PIVOT_BOUNDARY_CONFIRMATION")
    up = float(g["upper_now"]); lo = float(g["lower_now"])
    if not all(isfinite(v) for v in (up, lo)) or up <= lo or lo <= 0:
        out["reason"] = "INVALID_PROJECTED_CORRIDOR"
        return out
    last_price = float(df.iloc[-1]["close"])
    fraction = (last_price - lo) / (up - lo)
    out.update({
        "upper_at_t0": up, "lower_at_t0": lo,
        "position_fraction": round(fraction, 7),
        "last_both_boundaries_known_at": last_both.isoformat(),
    })
    observed = df.loc[df["close_time"] > last_both]
    out["post_confirmation_closed_bars"] = len(observed)
    breaches = 0
    for i, row in observed.iterrows():
        line_up = upper["intercept_price"] + upper["slope_price_per_bar"] * int(i)
        line_down = lower["intercept_price"] + lower["slope_price_per_bar"] * int(i)
        if (line_up <= line_down or float(row["close"]) > line_up
                or float(row["close"]) < line_down):
            breaches += 1
    out["breach_count"] = breaches
    if len(observed) == 0:
        out["reason"] = "NO_CLOSED_BAR_AFTER_PIVOT_CONFIRMATION"
    elif not (0 <= fraction <= 1):
        out["reason"] = "LATEST_PRICE_OUTSIDE_LOCAL_CORRIDOR"
    elif breaches:
        out["reason"] = "CLOSED_CORRIDOR_BREACHED_AFTER_CONFIRMATION"
    else:
        out["reason"] = "CLOSED_CORRIDOR_CONSISTENT_AT_T0"
        out["valid"] = True
    return out


def scan_fast_three_ranges(
    *, symbol: str, generation_id: str, decision_cutoff: Any,
    closed_by_tf: Mapping[str, pd.DataFrame],
    profile: ResearchGeometryProfile,
) -> dict[str, Any]:
    """Larger context first, then smaller valid *local* corridor.

    No valid range anywhere -> NO_VALID_RANGE (not BUY, WAIT or SKIP).
    Corrupted provided data raises; missing TF has an explicit result.
    """
    cutoff = _time(decision_cutoff)
    if not symbol.endswith("USDT") or not generation_id:
        raise ValueError("SPOT_SYMBOL_AND_GENERATION_REQUIRED")
    if not isinstance(closed_by_tf, Mapping):
        raise ValueError("FRAME_MAPPING_REQUIRED")
    if any(k not in TF_ORDER for k in closed_by_tf):
        raise ValueError("UNEXPECTED_TIMEFRAME_SOURCE")
    profile.checked()
    audit = []
    found = None
    for tf in TF_ORDER:
        if tf not in closed_by_tf or closed_by_tf[tf] is None:
            audit.append({"timeframe": tf, "valid": False, "reason": "SOURCE_NOT_SUPPLIED"})
            continue
        item = _tf_observation(
            tf=tf, symbol=symbol, generation=generation_id,
            cutoff=cutoff, source=closed_by_tf[tf], base_profile=profile,
        )
        audit.append(item)
        if item["valid"]:
            found = item
            break
    return {
        "model": MODEL, "authority": "RESEARCH_ONLY",
        "safety": dict(SAFETY), "symbol": symbol,
        "generation_id": generation_id, "decision_cutoff": cutoff.isoformat(),
        "owner_tf_structure": OWNER_TF,
        "owner_tf_overridden": False,
        "range_found": found is not None,
        "range_type": found["ranging_candidate"] if found else None,
        "range_source_tf": found["timeframe"] if found else None,
        "range_is_local_child": bool(found and found["timeframe"] != OWNER_TF),
        "range_validity_status": "VALID" if found else "NO_VALID_RANGE",
        "no_valid_range_trade_action": "NONE",
        "checked_timeframes": audit,
        "unchecked_after_first_valid_tf": list(TF_ORDER[len(audit):]),
        "reference_thresholds_calibrated": False,
        "tv_parity_certified": False,
        "canonical_ready_allowed": False,
    }
