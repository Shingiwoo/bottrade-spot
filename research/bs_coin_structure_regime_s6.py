from __future__ import annotations

"""Non-authoritative S6 coin geometry classifier; never a macro regime or READY engine.

Model consumes only 5/5-confirmed structure anchor receipts with causal
availability. It does NOT certify the upstream Pine comparator and it never
creates unobserved touches, retests, liquidity evidence or exchange orders.
"""
from dataclasses import dataclass, asdict
from datetime import timedelta
from math import isfinite
from typing import Any, Mapping
import pandas as pd

MODEL = "BS_COIN_STRUCTURE_GEOMETRY_S6_V1"
AUTHORITY = "RESEARCH_ONLY"
SAFETY = {
    "ready_mutation": False, "paper_mutation": False,
    "telegram_mutation": False, "be_mutation": False,
    "live_order_change": False, "macro_regime_mutation": False,
    "canonical_structure_replacement": False,
    "selection_uses_outcome": False,
}
TF_MINUTES = {"1m": 1, "5m": 5, "15m": 15, "1h": 60, "4h": 240, "1d": 1440, "1w": 10080}
TRANSITION_EVENTS = {"RESISTANCE_BREAK", "SUPPORT_BREAK", "BOS", "CHOCH"}


@dataclass(frozen=True)
class ResearchGeometryProfile:
    profile_id: str
    min_touch_per_side: int
    flat_slope_pct_per_bar: float
    parallel_tolerance_pct_per_bar: float
    max_anchor_residual_pct: float
    min_corridor_width_pct: float
    min_separation_bars: int
    event_freshness_bars: int

    def checked(self) -> None:
        if not self.profile_id.startswith("EXPERIMENTAL_"):
            raise ValueError("PROFILE_MUST_EXPLICITLY_BE_EXPERIMENTAL")
        if self.min_touch_per_side < 3 or self.min_separation_bars < 1:
            raise ValueError("INSUFFICIENT_GEOMETRIC_EVIDENCE_POLICY")
        if self.event_freshness_bars < 1:
            raise ValueError("INVALID_EVENT_WINDOW")
        for k in ("flat_slope_pct_per_bar", "parallel_tolerance_pct_per_bar",
                  "max_anchor_residual_pct", "min_corridor_width_pct"):
            v = getattr(self, k)
            if not isfinite(v) or v <= 0:
                raise ValueError("INVALID_RESEARCH_THRESHOLD")


def _time(raw: Any) -> pd.Timestamp:
    try:
        ts = pd.Timestamp(raw)
    except (ValueError, TypeError) as exc:
        raise ValueError("INVALID_TIME") from exc
    if pd.isna(ts) or ts.tzinfo is None:
        raise ValueError("UTC_AWARE_TIME_REQUIRED")
    return ts.tz_convert("UTC")


def _closed(frame: pd.DataFrame, cutoff: pd.Timestamp, generation: str, tf: str) -> pd.DataFrame:
    required = {"open_time", "close_time", "open", "high", "low", "close",
                "generation_id", "source_version"}
    if not isinstance(frame, pd.DataFrame) or not required <= set(frame.columns):
        raise ValueError("EXPLICIT_CLOSED_CANDLE_CONTRACT_REQUIRED")
    data = frame.copy()
    data["close_time"] = pd.to_datetime(data["close_time"], utc=True, errors="coerce")
    if data["close_time"].isna().any():
        raise ValueError("INVALID_CLOSE_TIME")
    data = data.loc[data["close_time"] <= cutoff].copy()
    data["open_time"] = pd.to_datetime(data["open_time"], utc=True, errors="coerce")
    for col in ("open", "high", "low", "close"):
        data[col] = pd.to_numeric(data[col], errors="coerce")
    if data[list(required)].isna().any().any():
        raise ValueError("INVALID_CLOSED_OHLCV")
    if not data["generation_id"].eq(generation).all():
        raise ValueError("CANDLE_GENERATION_MISMATCH")
    if (data["source_version"].astype(str).str.len() == 0).any():
        raise ValueError("CANDLE_SOURCE_VERSION_REQUIRED")
    if (data["close_time"].duplicated().any() or
            data["open_time"].duplicated().any() or
            not data["close_time"].is_monotonic_increasing):
        raise ValueError("NON_MONOTONIC_CLOSED_CANDLES")
    if (data["open_time"] >= data["close_time"]).any():
        raise ValueError("INVALID_BAR_DURATION")
    if (data["high"] < data[["open","close","low"]].max(axis=1)).any() or (
        data["low"] > data[["open","close","high"]].min(axis=1)
    ).any():
        raise ValueError("INVALID_OHLC_RANGE")
    if "is_closed" in data:
        flags = data["is_closed"].eq(True).tolist()
        first_open = next((i for i,v in enumerate(flags) if not v), len(flags))
        if any(flags[first_open:]):
            raise ValueError("INTERIOR_UNCLOSED_CANDLE")
        data = data.iloc[:first_open]
    interval = timedelta(minutes=TF_MINUTES[tf])
    if len(data) > 1 and (data["open_time"].diff().iloc[1:] != interval).any():
        raise ValueError("GAPPED_CANDLES_NEED_EXPLICIT_EVIDENCE")
    return data.reset_index(drop=True)


def _anchors(
    receipts: list[Mapping[str, Any]], data: pd.DataFrame, cutoff: pd.Timestamp,
    generation: str, tf: str, min_separation: int,
) -> tuple[list[dict], list[dict], list[dict]]:
    lookup = {p: i for i,p in enumerate(data["open_time"])}
    confirm_lookup = {p: i for i,p in enumerate(data["close_time"])}
    out: list[dict] = []
    excluded: list[dict] = []
    for pos, p in enumerate(receipts):
        available = _time(p.get("available_at"))
        if available > cutoff:
            # Later discovered anchors cannot appear in the point-in-time geometry.
            excluded.append({"receipt_index": pos, "reason": "NOT_YET_AVAILABLE_AT_T0"})
            continue
        if p.get("generation_id") != generation or p.get("source_tf") != tf:
            raise ValueError("ANCHOR_GENERATION_OR_TIMEFRAME_MISMATCH")
        if not p.get("source_version"):
            raise ValueError("ANCHOR_SOURCE_VERSION_REQUIRED")
        if p.get("kind") not in ("HIGH", "LOW"):
            raise ValueError("INVALID_ANCHOR_KIND")
        if p.get("right_bars") != 5 or p.get("confirmation") != "CONFIRMED_5X5":
            raise ValueError("UNCONFIRMED_PINE_5X5_ANCHOR")
        origin = _time(p.get("pivot_time"))
        if origin not in lookup or available not in confirm_lookup:
            raise ValueError("ANCHOR_NOT_BOUND_TO_CLOSED_BARS")
        idx, conf_idx = lookup[origin], confirm_lookup[available]
        if conf_idx != idx + 5:
            raise ValueError("FIFTH_RIGHT_CLOSED_CANDLE_REQUIRED")
        price = float(p.get("price"))
        if not isfinite(price) or price <= 0:
            raise ValueError("INVALID_ANCHOR_PRICE")
        bar_price = float(data.iloc[idx]["high" if p["kind"] == "HIGH" else "low"])
        if abs(price - bar_price) > max(1e-12, abs(price) * 1e-9):
            raise ValueError("ANCHOR_PRICE_NOT_BOUND_TO_CANDLE_WICK")
        out.append({
            "kind": p["kind"], "price": price, "origin_index": idx,
            "confirmation_index": conf_idx,
            "pivot_time": origin.isoformat(), "available_at": available.isoformat(),
            "source_version": p["source_version"], "source_tf": tf,
            "generation_id": generation,
        })
    grouped: dict[str, list[dict]] = {"HIGH": [], "LOW": []}
    for p in out:
        grouped[p["kind"]].append(p)
    for side in ("HIGH", "LOW"):
        items = sorted(grouped[side], key=lambda z: z["origin_index"])
        if len({p["origin_index"] for p in items}) != len(items):
            raise ValueError("DUPLICATE_STRUCTURE_ANCHOR")
        if any(b["origin_index"]-a["origin_index"] < min_separation
               for a,b in zip(items,items[1:])):
            raise ValueError("PIVOT_TOUCHES_NOT_INDEPENDENT")
        grouped[side] = items
    return grouped["HIGH"], grouped["LOW"], excluded


def _line(points: list[dict], price_ref: float) -> dict:
    """Ordinary least-squares y = intercept + slope * candle index."""
    x = [p["origin_index"] for p in points]
    y = [p["price"] for p in points]
    avg_x = sum(x) / len(x)
    avg_y = sum(y) / len(y)
    den = sum((v-avg_x)**2 for v in x)
    if den <= 0:
        raise ValueError("ZERO_DURATION_ANCHOR_LINE")
    slope = sum((v-avg_x)*(v1-avg_y) for v,v1 in zip(x,y)) / den
    intercept = avg_y - slope*avg_x
    residual = max(abs((intercept+slope*v)-v1) for v,v1 in zip(x,y)) / price_ref*100
    return {
        "intercept_price": intercept,
        "slope_price_per_bar": slope,
        "slope_pct_per_bar": slope/price_ref*100,
        "max_anchor_residual_pct": residual,
        "touch_count": len(points),
        "first_origin_index": x[0], "last_origin_index": x[-1],
        "touch_separation_bars": [b-a for a,b in zip(x,x[1:])],
        "anchors": points,
    }


def _projection(line: dict, index: int) -> float:
    return line["intercept_price"] + line["slope_price_per_bar"]*index


def _fresh_events(receipts: list[Mapping[str,Any]], data: pd.DataFrame,
                  cutoff: pd.Timestamp, generation: str, tf: str,
                  lookback: int) -> list[dict]:
    close_lookup = {t:i for i,t in enumerate(data["close_time"])}
    events = []
    for event in receipts:
        observed = _time(event.get("observed_at"))
        if observed > cutoff:
            continue
        if event.get("source_tf") != tf or event.get("generation_id") != generation:
            raise ValueError("EVENT_SCOPE_MISMATCH")
        if not event.get("source_version"):
            raise ValueError("EVENT_SOURCE_VERSION_REQUIRED")
        when = _time(event.get("candle_close_at"))
        if when > observed or when not in close_lookup:
            raise ValueError("EVENT_NOT_BOUND_TO_CLOSED_CANDLE")
        i = close_lookup[when]
        if len(data)-1-i > lookback:
            continue
        if event.get("event") not in TRANSITION_EVENTS:
            raise ValueError("UNSUPPORTED_GEOMETRY_EVENT")
        direction = event.get("direction")
        if direction not in ("UP","DOWN"):
            raise ValueError("EVENT_DIRECTION_REQUIRED")
        level = float(event.get("level"))
        if not isfinite(level) or level <= 0:
            raise ValueError("INVALID_EVENT_LEVEL")
        bar = data.iloc[i]
        accepted = float(bar["close"]) > level if direction=="UP" else float(bar["close"]) < level
        if not accepted:
            # A label alone is not a closed-bar accepted break.
            continue
        events.append({
            "event": event["event"], "direction": direction, "level": level,
            "observed_at": observed.isoformat(),
            "available_at": when.isoformat(), "source_version": event["source_version"],
            "event_index": i,
        })
    return events


def classify_coin_structure(
    *,
    symbol: str, timeframe: str, generation_id: str, decision_cutoff: Any,
    closed_bars: pd.DataFrame, confirmed_anchors: list[Mapping[str, Any]],
    profile: ResearchGeometryProfile,
    event_receipts: list[Mapping[str, Any]] | None = None,
    global_market_regime_ref: str | None = None,
) -> dict[str, Any]:
    """Return an observational coin-geometry snapshot, never an entry decision."""
    if timeframe not in TF_MINUTES:
        raise ValueError("UNSUPPORTED_STRUCTURE_TIMEFRAME")
    if not isinstance(symbol, str) or not symbol.isascii() or not symbol.endswith("USDT"):
        raise ValueError("SPOT_SYMBOL_REQUIRED")
    if not isinstance(generation_id, str) or not generation_id:
        raise ValueError("GENERATION_REQUIRED")
    profile.checked()
    cutoff = _time(decision_cutoff)
    data = _closed(closed_bars, cutoff, generation_id, timeframe)
    highs, lows, unavailable = _anchors(
        confirmed_anchors, data, cutoff, generation_id, timeframe,
        profile.min_separation_bars,
    )
    events = _fresh_events(event_receipts or [], data, cutoff, generation_id, timeframe,
                           profile.event_freshness_bars)
    result: dict[str, Any] = {
        "model": MODEL, "authority": AUTHORITY, "safety": dict(SAFETY),
        "symbol": symbol, "timeframe": timeframe, "generation_id": generation_id,
        "decision_cutoff": cutoff.isoformat(), "closed_bar_count": len(data),
        "source_versions": sorted(data["source_version"].dropna().unique().tolist()),
        "global_market_regime_ref": global_market_regime_ref,
        "global_market_regime_evaluated": False,
        "profile": asdict(profile),
        "preregistration": "SYNTHETIC_EXPERIMENT_ONLY_NOT_CALIBRATED_FOR_PRODUCTION",
        "primary_regime": "UNKNOWN", "secondary_pattern": None,
        "transition_state": "NONE", "confidence": "INSUFFICIENT_GEOMETRY",
        "geometry": None, "evidence": {
            "upper_touch_count": len(highs), "lower_touch_count": len(lows),
            "excluded_future_anchor_receipts": unavailable,
            "causal_closed_events": events,
            "verified_boundary_events": [],
            "rejected_events": [],
        },
        "does_not_set": ["READY","WAIT","SKIP","SL","TP","BUY","PAPER"],
    }
    if len(data) < 1:
        return result
    if len(highs) < profile.min_touch_per_side or len(lows) < profile.min_touch_per_side:
        result["evidence"]["rejected_events"] = [
            {"event": e["event"], "reason": "GEOMETRY_UNAVAILABLE"}
            for e in events
        ]
        return result

    # Use the most recent N independent HIGH/LOW touch receipts. Earlier
    # history is not silently co-mingled with a possibly superseded structure.
    hi = highs[-profile.min_touch_per_side:]
    lo = lows[-profile.min_touch_per_side:]
    ref_price = sum(p["price"] for p in hi+lo)/len(hi+lo)
    upper, lower = _line(hi,ref_price), _line(lo,ref_price)
    x0 = max(hi[0]["origin_index"],lo[0]["origin_index"])
    x_now = len(data)-1
    upper_first, lower_first = _projection(upper,x0),_projection(lower,x0)
    upper_now, lower_now = _projection(upper,x_now),_projection(lower,x_now)
    width_first_pct = (upper_first-lower_first)/ref_price*100
    width_now_pct = (upper_now-lower_now)/ref_price*100
    width_slope_pct_per_bar = upper["slope_pct_per_bar"]-lower["slope_pct_per_bar"]
    top_slope = upper["slope_pct_per_bar"]
    bottom_slope = lower["slope_pct_per_bar"]
    flat = profile.flat_slope_pct_per_bar
    parallel = profile.parallel_tolerance_pct_per_bar
    upper_flat, lower_flat = abs(top_slope)<=flat, abs(bottom_slope)<=flat
    upper_up, lower_up = top_slope>flat, bottom_slope>flat
    upper_down, lower_down = top_slope < -flat, bottom_slope < -flat
    residual_ok = max(upper["max_anchor_residual_pct"],lower["max_anchor_residual_pct"]) <= profile.max_anchor_residual_pct
    positive_geometry = (min(width_first_pct,width_now_pct) >= profile.min_corridor_width_pct
                         and upper_now>0 and lower_now>0)
    geom = {
        "upper": upper, "lower": lower, "upper_now": upper_now,
        "lower_now": lower_now, "width_start_pct": width_first_pct,
        "width_now_pct": width_now_pct, "width_slope_pct_per_bar": width_slope_pct_per_bar,
        "intersection_or_degenerate": not positive_geometry,
        "residual_fit_valid": residual_ok,
        "reference_price": ref_price, "price_unit": "QUOTE_PER_BASE",
        "slope_unit": "PCT_OF_MEAN_ANCHOR_PRICE_PER_TF_BAR",
        "current_close": float(data.iloc[-1]["close"]),
    }
    result["geometry"] = geom
    if positive_geometry and residual_ok:
        result["confidence"] = "OBSERVATIONAL_GEOMETRY_FIT_VALID_NOT_WIN_PROBABILITY"
        shrinking = width_slope_pct_per_bar < -flat
        growing = width_slope_pct_per_bar > flat
        if upper_flat and lower_flat:
            shape = "HORIZONTAL_RANGE"
        elif upper_up and lower_up:
            shape = ("ASCENDING_CHANNEL" if abs(top_slope-bottom_slope)<=parallel
                     else "ASCENDING_TREND")
        elif upper_down and lower_down:
            shape = ("DESCENDING_CHANNEL" if abs(top_slope-bottom_slope)<=parallel
                     else "DESCENDING_TREND")
        elif upper_flat and lower_up and shrinking:
            shape = "ASCENDING_TRIANGLE"
        elif lower_flat and upper_down and shrinking:
            shape = "DESCENDING_TRIANGLE"
        elif upper_down and lower_up and shrinking:
            shape = "SYMMETRICAL_COMPRESSION"
        elif upper_up and lower_down and growing:
            shape = "EXPANDING_STRUCTURE"
        else:
            shape = "UNKNOWN"
            result["confidence"] = "VALID_ANCHORS_UNRESOLVED_GEOMETRIC_CLASS"
        result["primary_regime"] = shape
    else:
        result["confidence"] = ("INVALID_CROSSED_OR_DEGENERATE_GEOMETRY"
                                if not positive_geometry else
                                "POOR_ANCHOR_FIT")

    # A claimed BOS/break against an unrelated price is not geometry
    # evidence. Require the T0-visible boundary and a genuine *cross* from
    # the preceding CLOSED candle, not merely a close already far beyond it.
    verified = []
    rejected = []
    for e in events:
        if not positive_geometry or not residual_ok:
            rejected.append({"event": e["event"], "reason": "GEOMETRY_UNAVAILABLE"})
            continue
        bound = upper if e["direction"] == "UP" else lower
        i = e["event_index"]
        boundary = _projection(bound, i)
        previous_boundary = _projection(bound, i-1)
        previous_close = float(data.iloc[i-1]["close"]) if i else None
        if abs(e["level"]-boundary)/ref_price*100 > profile.max_anchor_residual_pct:
            rejected.append({"event": e["event"], "reason": "LEVEL_NOT_COIN_BOUNDARY"})
            continue
        crosses = (previous_close <= previous_boundary and
                   float(data.iloc[i]["close"]) > boundary) if e["direction"] == "UP" else (
                   previous_close >= previous_boundary and
                   float(data.iloc[i]["close"]) < boundary)
        if not crosses:
            rejected.append({"event": e["event"], "reason": "NO_FIRST_CLOSED_BOUNDARY_CROSS"})
            continue
        verified.append(e)
    result["evidence"]["verified_boundary_events"] = verified
    result["evidence"]["rejected_events"] = rejected
    if verified:
        result["secondary_pattern"] = result["primary_regime"]
        result["primary_regime"] = "TRANSITION"
        result["transition_state"] = "CLOSED_BAR_BOUNDARY_CROSS_OBSERVED"
        result["confidence"] = "OBSERVATIONAL_TRANSITION_NOT_ACCEPTANCE_CONFIRMED"
    return result
