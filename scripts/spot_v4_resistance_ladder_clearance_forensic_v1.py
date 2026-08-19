#!/usr/bin/env python3
from __future__ import annotations

"""Read-only Spot V4 resistance-ladder clearance forensic.

The study keeps the active 4% room policy unchanged.  It compares primary
false-negative movers with controls using the whole canonical resistance stack
inside entry..entry+4%, rather than only the nearest resistance.  It also
measures how much of the frozen stack is cleared and which new resistance zones
emerge before a fixed +4% target, structural invalidation, or a bounded horizon.

Future outcome and emergent-zone information are post-hoc labels only.  They are
never used to select a candidate or create canonical READY.
"""

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
import json
import math
from pathlib import Path
from statistics import median
from typing import Any, Iterable, Mapping, Optional

import pandas as pd

from screener_v33.client import BinancePublicClient
from screener_v33.config import CONFIG
import screener_v33.support_resistance as snr
from screener_v33.support_resistance import build_zones_for_frame, recompute_support_resistance

MODEL = "SPOT_V4_RESISTANCE_LADDER_CLEARANCE_FORENSIC_V1"
SCHEMA_VERSION = "1.0.0"
SOURCE_MODEL = "SPOT_V4_PROMOTION_BOTTLENECK_FORENSIC_V3_R2"
EXECUTION_EFFECT = "NONE"
PRODUCTION_GATE_CHANGE = "NO"
THRESHOLD_CHANGE = "NO"
ACTIVE_ROOM_MIN_PCT = 4.0
TARGET_PCT = 4.0
DEFAULT_HORIZON_HOURS = 24.0
DIAGNOSTIC_STRONG_STRENGTH = 50.0

PRIMARY = ("TUTUSDT", "REDUSDT", "LAUSDT", "XAIUSDT")
CONTROLS = ("ACEUSDT", "EDENUSDT", "GPSUSDT", "ONGUSDT", "OPNUSDT")
CANONICAL_TIMEFRAMES = ("5m", "15m", "1h", "4h")
CONTEXT_TIMEFRAMES = ("6h", "8h", "12h", "1d", "1w")
LTF_TIMEFRAMES = frozenset(("5m", "15m"))
HTF_TIMEFRAMES = frozenset(("1h", "4h"))

KLINE_LIMITS = {
    "5m": 320,
    "15m": 320,
    "1h": 320,
    "4h": 320,
    "6h": 320,
    "8h": 320,
    "12h": 320,
    "1d": 365,
    "1w": 156,
}
FUTURE_LIMITS = {
    "5m": 1000,
    "15m": 600,
    "1h": 400,
    "4h": 320,
}
ATR_PERIOD = int(CONFIG.get("SNR_ATR_PERIOD", 50))
BREAK_BUFFER_ATR_MULT = float(CONFIG.get("SNR_BREAK_BUFFER_ATR_MULT", 0.10))
MIN_ACTIONABLE_STRENGTH = float(CONFIG.get("SNR_MIN_ACTIONABLE_STRENGTH", 5.0))


def amap(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def alist(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def fnum(value: Any) -> Optional[float]:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def ts(value: Any) -> Optional[datetime]:
    if value in (None, ""):
        return None
    stamp = pd.Timestamp(value)
    if pd.isna(stamp):
        return None
    stamp = stamp.tz_localize("UTC") if stamp.tzinfo is None else stamp.tz_convert("UTC")
    return stamp.to_pydatetime()


def iso(value: Any) -> Optional[str]:
    stamp = ts(value)
    return stamp.isoformat() if stamp else None


def load_r2(path: Path) -> Mapping[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, Mapping):
        raise RuntimeError("R2_REPORT_INVALID_ROOT")
    if payload.get("model") != SOURCE_MODEL:
        raise RuntimeError(f"R2_REPORT_MODEL_MISMATCH:{payload.get('model')}")
    summary = amap(payload.get("summary"))
    if summary.get("primary_identity_integrity_pass") is not True:
        raise RuntimeError("R2_PRIMARY_IDENTITY_NOT_VALID")
    if alist(payload.get("frame_errors")):
        raise RuntimeError("R2_FRAME_ERRORS_PRESENT")
    return payload


def _build_tf_result(frame: pd.DataFrame, timeframe: str, *, context: bool = False) -> dict[str, Any]:
    result = build_zones_for_frame(
        frame,
        timeframe=timeframe,
        include_pivots=True,
        include_donchian=(not context and timeframe in set(CONFIG.get("SNR_DONCHIAN_TIMEFRAMES", ()))),
    )
    result = dict(result)
    result["bar_count"] = int(len(frame))
    result["closed_candle_only"] = True
    result["context_only"] = bool(context)
    return result


def _fetch_as_of(
    client: BinancePublicClient,
    symbol: str,
    timeframe: str,
    at: datetime,
    *,
    future: bool = False,
) -> pd.DataFrame:
    limits = FUTURE_LIMITS if future else KLINE_LIMITS
    return client.get_klines(
        symbol,
        timeframe,
        limits[timeframe],
        as_of=pd.Timestamp(at),
    )


def fetch_snapshot(
    client: BinancePublicClient,
    *,
    symbol: str,
    at: datetime,
    timeframes: Iterable[str],
    context: bool = False,
) -> tuple[dict[str, dict[str, Any]], dict[str, pd.DataFrame], list[dict[str, Any]]]:
    results: dict[str, dict[str, Any]] = {}
    frames: dict[str, pd.DataFrame] = {}
    errors: list[dict[str, Any]] = []
    for timeframe in timeframes:
        try:
            frame = _fetch_as_of(client, symbol, timeframe, at)
            frames[timeframe] = frame
            results[timeframe] = _build_tf_result(frame, timeframe, context=context)
        except Exception as exc:
            errors.append({"timeframe": timeframe, "error": f"{type(exc).__name__}:{exc}"})
            frames[timeframe] = pd.DataFrame()
            results[timeframe] = {
                "available": False,
                "timeframe": timeframe,
                "zones": [],
                "bar_count": 0,
                "closed_candle_only": True,
                "context_only": bool(context),
            }
    return results, frames, errors


def resolve_entry_reference(
    lane: Mapping[str, Any],
    source_row: Mapping[str, Any],
    frame5: pd.DataFrame,
) -> Optional[float]:
    for mapping in (lane, amap(lane.get("room")), source_row):
        for key in ("entry_reference", "reference_price", "evaluation_price", "price", "current_price"):
            value = fnum(mapping.get(key))
            if value is not None and value > 0:
                return value
    if frame5 is not None and not frame5.empty and "close" in frame5.columns:
        value = fnum(frame5["close"].iloc[-1])
        if value is not None and value > 0:
            return value
    return None


def active_resistance_zones_within_band(
    by_timeframe: Mapping[str, Mapping[str, Any]],
    *,
    entry_reference: float,
    target_pct: float = TARGET_PCT,
) -> list[dict[str, Any]]:
    """Return actionable active resistance touching entry..entry+target_pct."""
    target = float(entry_reference) * (1.0 + float(target_pct) / 100.0)
    zones: list[dict[str, Any]] = []
    for timeframe in CANONICAL_TIMEFRAMES:
        result = amap(by_timeframe.get(timeframe))
        for raw in alist(result.get("zones")):
            zone = amap(raw)
            if zone.get("state") != "ACTIVE" or zone.get("direction") != "RESISTANCE":
                continue
            strength = fnum(zone.get("strength_score")) or 0.0
            if strength + 1e-9 < MIN_ACTIONABLE_STRENGTH:
                continue
            bottom = fnum(zone.get("bottom"))
            top = fnum(zone.get("top"))
            if bottom is None or top is None:
                continue
            if top <= entry_reference or bottom > target:
                continue
            item = dict(zone)
            item["timeframe"] = str(zone.get("timeframe") or timeframe)
            item["distance_to_zone_pct"] = round(max(0.0, (bottom / entry_reference - 1.0) * 100.0), 6)
            item["zone_width_pct"] = round(max(0.0, (top - bottom) / entry_reference * 100.0), 6)
            item["inside_at_entry"] = bool(bottom <= entry_reference <= top)
            item["within_target_band"] = True
            zones.append(item)
    zones.sort(
        key=lambda zone: (
            max(float(zone.get("bottom") or 0.0), entry_reference),
            -float(zone.get("strength_score") or 0.0),
            str(zone.get("timeframe") or ""),
        )
    )
    return zones


def cluster_resistance_zones(zones: list[Mapping[str, Any]], *, entry_reference: float) -> list[dict[str, Any]]:
    """Merge price-overlapping zones for a non-duplicative ladder view."""
    ordered = sorted(
        [dict(zone) for zone in zones],
        key=lambda z: (float(z.get("bottom") or 0.0), float(z.get("top") or 0.0)),
    )
    clusters: list[dict[str, Any]] = []
    for zone in ordered:
        bottom = float(zone.get("bottom") or 0.0)
        top = float(zone.get("top") or 0.0)
        if not clusters or bottom > float(clusters[-1]["top"]):
            clusters.append({
                "cluster_number": len(clusters) + 1,
                "bottom": bottom,
                "top": top,
                "zones": [zone],
            })
        else:
            cluster = clusters[-1]
            cluster["bottom"] = min(float(cluster["bottom"]), bottom)
            cluster["top"] = max(float(cluster["top"]), top)
            cluster["zones"].append(zone)

    for cluster in clusters:
        members = alist(cluster.get("zones"))
        strengths = [fnum(amap(z).get("strength_score")) or 0.0 for z in members]
        timeframes = sorted({str(amap(z).get("timeframe") or "") for z in members})
        cluster["zone_count"] = len(members)
        cluster["timeframes"] = timeframes
        cluster["multi_timeframe"] = len(timeframes) > 1
        cluster["max_strength"] = round(max(strengths), 6) if strengths else None
        cluster["median_strength"] = round(float(median(strengths)), 6) if strengths else None
        cluster["distance_pct"] = round(max(0.0, (float(cluster["bottom"]) / entry_reference - 1.0) * 100.0), 6)
        cluster["width_pct"] = round(max(0.0, (float(cluster["top"]) - float(cluster["bottom"])) / entry_reference * 100.0), 6)
        cluster["zone_ids"] = [str(amap(z).get("zone_id") or "") for z in members]
    return clusters


def ladder_features(zones: list[Mapping[str, Any]], clusters: list[Mapping[str, Any]], *, entry_reference: float) -> dict[str, Any]:
    strengths = [fnum(amap(z).get("strength_score")) or 0.0 for z in zones]
    role_reversal = [z for z in zones if amap(z).get("role_reversed_from")]
    ltf = [z for z in zones if str(amap(z).get("timeframe") or "") in LTF_TIMEFRAMES]
    htf = [z for z in zones if str(amap(z).get("timeframe") or "") in HTF_TIMEFRAMES]
    strong = [z for z in zones if (fnum(amap(z).get("strength_score")) or 0.0) >= DIAGNOSTIC_STRONG_STRENGTH]
    first = zones[0] if zones else None
    first_strong = next((z for z in zones if (fnum(amap(z).get("strength_score")) or 0.0) >= DIAGNOSTIC_STRONG_STRENGTH), None)
    return {
        "raw_zone_count_within_4pct": len(zones),
        "cluster_count_within_4pct": len(clusters),
        "overlap_excess_zone_count": max(0, len(zones) - len(clusters)),
        "multi_timeframe_cluster_count": sum(bool(amap(c).get("multi_timeframe")) for c in clusters),
        "ltf_zone_count": len(ltf),
        "htf_zone_count": len(htf),
        "role_reversal_zone_count": len(role_reversal),
        "diagnostic_strength_ge_50_zone_count": len(strong),
        "max_strength": round(max(strengths), 6) if strengths else None,
        "median_strength": round(float(median(strengths)), 6) if strengths else None,
        "total_zone_width_pct": round(sum(fnum(amap(z).get("zone_width_pct")) or 0.0 for z in zones), 6),
        "first_resistance_distance_pct": fnum(amap(first).get("distance_to_zone_pct")) if first else None,
        "first_resistance_strength": fnum(amap(first).get("strength_score")) if first else None,
        "first_resistance_timeframe": str(amap(first).get("timeframe") or "") if first else None,
        "first_strong_resistance_distance_pct": fnum(amap(first_strong).get("distance_to_zone_pct")) if first_strong else None,
        "first_strong_resistance_timeframe": str(amap(first_strong).get("timeframe") or "") if first_strong else None,
        "entry_reference": entry_reference,
        "target4_reference": round(entry_reference * 1.04, 12),
        "diagnostic_strong_strength_threshold": DIAGNOSTIC_STRONG_STRENGTH,
    }


def context_resistance_overlay(result: Mapping[str, Any], *, entry_reference: float, timeframe: str) -> dict[str, Any]:
    active: list[Mapping[str, Any]] = []
    for raw in alist(result.get("zones")):
        zone = amap(raw)
        if zone.get("state") != "ACTIVE" or zone.get("direction") != "RESISTANCE":
            continue
        top = fnum(zone.get("top"))
        bottom = fnum(zone.get("bottom"))
        if top is None or bottom is None or top <= entry_reference:
            continue
        active.append(zone)
    active.sort(key=lambda z: (max(float(z.get("bottom") or 0.0), entry_reference), -float(z.get("strength_score") or 0.0)))
    nearest = active[0] if active else None
    if nearest is None:
        return {
            "timeframe": timeframe,
            "gate_effect": "NONE",
            "state": "NO_ACTIVE_RESISTANCE",
            "room_pct": None,
            "within_4pct": False,
            "nearest_resistance": None,
        }
    bottom = float(nearest.get("bottom") or 0.0)
    top = float(nearest.get("top") or 0.0)
    room_pct = max(0.0, (max(bottom, entry_reference) / entry_reference - 1.0) * 100.0)
    return {
        "timeframe": timeframe,
        "gate_effect": "NONE",
        "state": "INSIDE_ACTIVE_RESISTANCE" if bottom <= entry_reference <= top else "ACTIVE_RESISTANCE_ABOVE",
        "room_pct": round(room_pct, 6),
        "within_4pct": bool(room_pct < TARGET_PCT),
        "nearest_resistance": dict(nearest),
    }


def ordered_target4_vs_invalid(
    frame5: pd.DataFrame,
    *,
    accepted_at: datetime,
    end_at: datetime,
    entry_reference: float,
    structural_invalid: Optional[float],
) -> dict[str, Any]:
    target = float(entry_reference) * 1.04
    invalid = fnum(structural_invalid)
    if frame5 is None or frame5.empty:
        return {
            "state": "NO_DATA",
            "event_at": None,
            "target4_reference": target,
            "structural_invalid": invalid,
            "canonical_tp1": False,
        }
    for _, row in frame5.sort_values("close_time").iterrows():
        at = ts(row.get("close_time"))
        if at is None or at <= accepted_at or at > end_at:
            continue
        high = fnum(row.get("high"))
        low = fnum(row.get("low"))
        hit_target = bool(high is not None and high >= target)
        hit_invalid = bool(invalid is not None and low is not None and low <= invalid)
        if hit_target and hit_invalid:
            state = "BOTH_SAME_BAR"
        elif hit_target:
            state = "TARGET4_FIRST"
        elif hit_invalid:
            state = "INVALIDATION_FIRST"
        else:
            continue
        return {
            "state": state,
            "event_at": at.isoformat(),
            "target4_reference": target,
            "structural_invalid": invalid,
            "bar_high": high,
            "bar_low": low,
            "canonical_tp1": False,
        }
    return {
        "state": "HORIZON",
        "event_at": end_at.isoformat(),
        "target4_reference": target,
        "structural_invalid": invalid,
        "canonical_tp1": False,
    }


def first_frozen_zone_break(
    frame: pd.DataFrame,
    *,
    zone: Mapping[str, Any],
    accepted_at: datetime,
    end_at: datetime,
) -> Optional[dict[str, Any]]:
    if frame is None or frame.empty:
        return None
    top = fnum(zone.get("top"))
    if top is None or top <= 0:
        return None
    data = frame.sort_values("close_time").reset_index(drop=True)
    atr = snr._atr(data, ATR_PERIOD)
    for index, row in data.iterrows():
        at = ts(row.get("close_time"))
        close = fnum(row.get("close"))
        if at is None or close is None or at <= accepted_at or at > end_at:
            continue
        atr_value = fnum(atr.iloc[index]) or 0.0
        buffer = max(atr_value * BREAK_BUFFER_ATR_MULT, close * 1e-8)
        threshold = top + buffer
        if close > threshold:
            return {
                "break_at": at.isoformat(),
                "close": close,
                "zone_top": top,
                "atr": atr_value,
                "break_buffer": buffer,
                "break_threshold": threshold,
                "closed_candle_only": True,
            }
    return None


def replay_initial_ladder_clearance(
    zones: list[Mapping[str, Any]],
    clusters: list[Mapping[str, Any]],
    future_frames: Mapping[str, pd.DataFrame],
    *,
    accepted_at: datetime,
    end_at: datetime,
) -> dict[str, Any]:
    zone_breaks: dict[str, Optional[dict[str, Any]]] = {}
    for zone in zones:
        timeframe = str(amap(zone).get("timeframe") or "")
        zone_id = str(amap(zone).get("zone_id") or "")
        zone_breaks[zone_id] = first_frozen_zone_break(
            future_frames.get(timeframe, pd.DataFrame()),
            zone=zone,
            accepted_at=accepted_at,
            end_at=end_at,
        )

    cluster_rows: list[dict[str, Any]] = []
    for cluster in clusters:
        ids = [str(item) for item in alist(cluster.get("zone_ids"))]
        events = [zone_breaks.get(zone_id) for zone_id in ids]
        cleared = bool(ids and all(event is not None for event in events))
        cleared_at = None
        if cleared:
            stamps = [ts(amap(event).get("break_at")) for event in events if event]
            stamps = [stamp for stamp in stamps if stamp is not None]
            cleared_at = max(stamps).isoformat() if stamps else None
        cluster_rows.append({
            "cluster_number": cluster.get("cluster_number"),
            "zone_ids": ids,
            "timeframes": cluster.get("timeframes"),
            "cleared": cleared,
            "cleared_at": cleared_at,
        })

    broken_events = [event for event in zone_breaks.values() if event]
    broken_stamps = [ts(amap(event).get("break_at")) for event in broken_events]
    broken_stamps = [stamp for stamp in broken_stamps if stamp is not None]
    cleared_clusters = [row for row in cluster_rows if row.get("cleared")]
    elapsed_hours = max((end_at - accepted_at).total_seconds() / 3600.0, 1e-9)
    return {
        "initial_zone_count": len(zones),
        "initial_cluster_count": len(clusters),
        "broken_zone_count": len(broken_events),
        "cleared_cluster_count": len(cleared_clusters),
        "zone_clearance_ratio": round(len(broken_events) / len(zones), 6) if zones else None,
        "cluster_clearance_ratio": round(len(cleared_clusters) / len(clusters), 6) if clusters else None,
        "all_initial_clusters_cleared": bool(clusters and len(cleared_clusters) == len(clusters)),
        "first_break_at": min(broken_stamps).isoformat() if broken_stamps else None,
        "last_break_at": max(broken_stamps).isoformat() if broken_stamps else None,
        "clearance_velocity_zones_per_hour": round(len(broken_events) / elapsed_hours, 6),
        "observation_hours": round(elapsed_hours, 6),
        "zone_breaks": zone_breaks,
        "cluster_clearance": cluster_rows,
    }


def posthoc_emergent_resistance(
    future_results: Mapping[str, Mapping[str, Any]],
    *,
    accepted_at: datetime,
    entry_reference: float,
) -> dict[str, Any]:
    target = float(entry_reference) * 1.04
    zones: list[dict[str, Any]] = []
    for timeframe in CANONICAL_TIMEFRAMES:
        result = amap(future_results.get(timeframe))
        for raw in alist(result.get("zones")):
            zone = amap(raw)
            if zone.get("direction") != "RESISTANCE":
                continue
            available_at = ts(zone.get("available_at"))
            bottom = fnum(zone.get("bottom"))
            top = fnum(zone.get("top"))
            if available_at is None or available_at <= accepted_at:
                continue
            if bottom is None or top is None or top <= entry_reference or bottom > target:
                continue
            item = dict(zone)
            item["timeframe"] = str(zone.get("timeframe") or timeframe)
            item["distance_to_zone_pct"] = round(max(0.0, (bottom / entry_reference - 1.0) * 100.0), 6)
            zones.append(item)
    zones.sort(key=lambda z: (str(z.get("available_at") or ""), float(z.get("bottom") or 0.0)))
    clusters = cluster_resistance_zones(zones, entry_reference=entry_reference)
    return {
        "posthoc_only": True,
        "future_outcome_selection_effect": "NONE",
        "emergent_zone_count_within_4pct": len(zones),
        "emergent_cluster_count_within_4pct": len(clusters),
        "emergent_broken_zone_count": sum(str(z.get("state") or "") == "BROKEN" for z in zones),
        "emergent_role_reversal_zone_count": sum(bool(z.get("role_reversed_from")) for z in zones),
        "zones": zones,
        "clusters": clusters,
    }


def _numeric_values(rows: list[Mapping[str, Any]], path: tuple[str, ...]) -> list[float]:
    values: list[float] = []
    for row in rows:
        current: Any = row
        for key in path:
            current = amap(current).get(key) if isinstance(current, Mapping) else None
        value = fnum(current)
        if value is not None:
            values.append(value)
    return values


def _median(rows: list[Mapping[str, Any]], path: tuple[str, ...]) -> Optional[float]:
    values = _numeric_values(rows, path)
    return round(float(median(values)), 6) if values else None


def summarize_group(rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    outcomes = Counter(str(amap(row.get("outcome_proxy")).get("state") or "UNKNOWN") for row in rows)
    return {
        "generation_count": len(rows),
        "symbol_count": len({str(row.get("symbol") or "") for row in rows}),
        "outcomes": dict(outcomes),
        "median_initial_raw_zone_count": _median(rows, ("initial_ladder_features", "raw_zone_count_within_4pct")),
        "median_initial_cluster_count": _median(rows, ("initial_ladder_features", "cluster_count_within_4pct")),
        "median_overlap_excess_zone_count": _median(rows, ("initial_ladder_features", "overlap_excess_zone_count")),
        "median_ltf_zone_count": _median(rows, ("initial_ladder_features", "ltf_zone_count")),
        "median_htf_zone_count": _median(rows, ("initial_ladder_features", "htf_zone_count")),
        "median_role_reversal_zone_count": _median(rows, ("initial_ladder_features", "role_reversal_zone_count")),
        "median_max_strength": _median(rows, ("initial_ladder_features", "max_strength")),
        "median_first_resistance_distance_pct": _median(rows, ("initial_ladder_features", "first_resistance_distance_pct")),
        "median_zone_clearance_ratio": _median(rows, ("initial_clearance", "zone_clearance_ratio")),
        "median_cluster_clearance_ratio": _median(rows, ("initial_clearance", "cluster_clearance_ratio")),
        "median_clearance_velocity_zones_per_hour": _median(rows, ("initial_clearance", "clearance_velocity_zones_per_hour")),
        "all_initial_clusters_cleared_count": sum(bool(amap(row.get("initial_clearance")).get("all_initial_clusters_cleared")) for row in rows),
        "median_emergent_zone_count": _median(rows, ("emergent_resistance", "emergent_zone_count_within_4pct")),
        "median_emergent_cluster_count": _median(rows, ("emergent_resistance", "emergent_cluster_count_within_4pct")),
    }


def build_row(
    client: BinancePublicClient,
    *,
    symbol: str,
    cohort: str,
    source_row: Mapping[str, Any],
    generation: Mapping[str, Any],
    horizon_hours: float,
) -> dict[str, Any]:
    lane = amap(generation.get("current"))
    accepted_at = ts(lane.get("accepted_at"))
    if accepted_at is None:
        return {
            "symbol": symbol,
            "cohort": cohort,
            "generation_number": generation.get("generation_number"),
            "error": "ACCEPTED_AT_MISSING",
        }

    canonical, canonical_frames, errors = fetch_snapshot(
        client,
        symbol=symbol,
        at=accepted_at,
        timeframes=CANONICAL_TIMEFRAMES,
    )
    entry = resolve_entry_reference(lane, source_row, canonical_frames.get("5m", pd.DataFrame()))
    if entry is None or entry <= 0:
        return {
            "symbol": symbol,
            "cohort": cohort,
            "generation_number": generation.get("generation_number"),
            "accepted_at": accepted_at.isoformat(),
            "fetch_errors": errors,
            "error": "ENTRY_REFERENCE_MISSING",
        }

    recomputed = recompute_support_resistance(canonical, entry_reference=entry)
    structural_invalid = fnum(recomputed.get("structural_invalid"))
    initial_zones = active_resistance_zones_within_band(canonical, entry_reference=entry)
    initial_clusters = cluster_resistance_zones(initial_zones, entry_reference=entry)
    features = ladder_features(initial_zones, initial_clusters, entry_reference=entry)

    context_results, _, context_errors = fetch_snapshot(
        client,
        symbol=symbol,
        at=accepted_at,
        timeframes=CONTEXT_TIMEFRAMES,
        context=True,
    )
    errors.extend(context_errors)
    context = {
        timeframe: context_resistance_overlay(
            amap(context_results.get(timeframe)),
            entry_reference=entry,
            timeframe=timeframe,
        )
        for timeframe in CONTEXT_TIMEFRAMES
    }

    horizon_at = accepted_at + timedelta(hours=float(horizon_hours))
    future_frames: dict[str, pd.DataFrame] = {}
    future_results: dict[str, dict[str, Any]] = {}
    for timeframe in CANONICAL_TIMEFRAMES:
        try:
            frame = _fetch_as_of(client, symbol, timeframe, horizon_at, future=True)
            future_frames[timeframe] = frame
            future_results[timeframe] = _build_tf_result(frame, timeframe)
        except Exception as exc:
            errors.append({"timeframe": f"future:{timeframe}", "error": f"{type(exc).__name__}:{exc}"})
            future_frames[timeframe] = pd.DataFrame()
            future_results[timeframe] = {
                "available": False,
                "timeframe": timeframe,
                "zones": [],
                "bar_count": 0,
            }

    outcome = ordered_target4_vs_invalid(
        future_frames.get("5m", pd.DataFrame()),
        accepted_at=accepted_at,
        end_at=horizon_at,
        entry_reference=entry,
        structural_invalid=structural_invalid,
    )
    event_at = ts(outcome.get("event_at")) or horizon_at
    observation_end = min(event_at, horizon_at)

    clearance = replay_initial_ladder_clearance(
        initial_zones,
        initial_clusters,
        future_frames,
        accepted_at=accepted_at,
        end_at=observation_end,
    )
    emergent = posthoc_emergent_resistance(
        future_results,
        accepted_at=accepted_at,
        entry_reference=entry,
    )

    return {
        "symbol": symbol,
        "cohort": cohort,
        "observation_id": source_row.get("observation_id"),
        "generation_number": generation.get("generation_number"),
        "trigger_at": generation.get("original_trigger_at"),
        "accepted_at": accepted_at.isoformat(),
        "source_first_4pct_at": source_row.get("first_4pct_at"),
        "entry_reference": entry,
        "structural_invalid": structural_invalid,
        "source_blockers": [str(item) for item in alist(lane.get("blockers"))],
        "source_ordered_tp1_replay_state": str(amap(lane.get("ordered_tp1_replay")).get("state") or "NO_REPLAY"),
        "canonical_room_at_acceptance": {
            "room_pct": fnum(recomputed.get("nearest_resistance_room_pct")),
            "room_gate_pass": recomputed.get("room_gate_pass"),
            "inside_active_resistance": bool(recomputed.get("inside_active_resistance")),
            "nearest_resistance": dict(amap(recomputed.get("nearest_resistance"))) if amap(recomputed.get("nearest_resistance")) else None,
        },
        "initial_ladder_features": features,
        "initial_resistance_zones": initial_zones,
        "initial_resistance_clusters": initial_clusters,
        "context_at_acceptance": context,
        "outcome_proxy": outcome,
        "outcome_proxy_canonical_tp1": False,
        "observation_end_at": observation_end.isoformat(),
        "initial_clearance": clearance,
        "emergent_resistance": emergent,
        "fetch_errors": errors,
        "error": None,
        "closed_candle_only": True,
        "no_lookahead_for_initial_features": True,
        "future_data_used_posthoc_only": True,
    }


def build_report(source: Mapping[str, Any], *, horizon_hours: float) -> dict[str, Any]:
    source_rows = {
        str(row.get("symbol") or ""): row
        for row in alist(source.get("symbols"))
        if isinstance(row, Mapping)
    }
    required = list(PRIMARY) + list(CONTROLS)
    missing = [symbol for symbol in required if symbol not in source_rows]
    if missing:
        raise RuntimeError("SOURCE_REQUIRED_SYMBOL_MISSING:" + ",".join(missing))

    client = BinancePublicClient()
    rows: list[dict[str, Any]] = []
    for symbol in required:
        source_row = amap(source_rows.get(symbol))
        if symbol in PRIMARY and amap(source_row.get("identity_integrity")).get("passed") is not True:
            rows.append({"symbol": symbol, "cohort": "PRIMARY", "error": "SOURCE_PRIMARY_IDENTITY_NOT_VALID"})
            continue
        cohort = "PRIMARY" if symbol in PRIMARY else "CONTROL"
        for generation in alist(source_row.get("generations")):
            if not isinstance(generation, Mapping):
                continue
            lane = amap(generation.get("current"))
            if lane.get("acceptance_found") is not True:
                continue
            rows.append(build_row(
                client,
                symbol=symbol,
                cohort=cohort,
                source_row=source_row,
                generation=generation,
                horizon_hours=horizon_hours,
            ))

    resolved = [row for row in rows if not row.get("error")]
    primary_rows = [row for row in resolved if row.get("cohort") == "PRIMARY"]
    control_rows = [row for row in resolved if row.get("cohort") == "CONTROL"]
    by_outcome: dict[str, Any] = {}
    outcome_groups: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for row in resolved:
        outcome_groups[str(amap(row.get("outcome_proxy")).get("state") or "UNKNOWN")].append(row)
    for state, group in sorted(outcome_groups.items()):
        by_outcome[state] = summarize_group(group)

    symbol_summary: dict[str, Any] = {}
    for symbol in required:
        group = [row for row in resolved if row.get("symbol") == symbol]
        symbol_summary[symbol] = summarize_group(group)

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "source_model": SOURCE_MODEL,
        "read_only": True,
        "execution_effect": EXECUTION_EFFECT,
        "production_gate_change": PRODUCTION_GATE_CHANGE,
        "threshold_change": THRESHOLD_CHANGE,
        "active_room_min_pct": ACTIVE_ROOM_MIN_PCT,
        "methodology": {
            "primary_identity_reused_from_r2": True,
            "primary_symbols": list(PRIMARY),
            "control_symbols": list(CONTROLS),
            "canonical_timeframes": list(CANONICAL_TIMEFRAMES),
            "context_timeframes": list(CONTEXT_TIMEFRAMES),
            "context_timeframes_gate_effect": "NONE",
            "target_band_pct": TARGET_PCT,
            "active_room_threshold_changed": False,
            "initial_features_are_point_in_time": True,
            "initial_features_use_future_outcome": False,
            "outcome_labels_used_for_posthoc_comparison_only": True,
            "emergent_resistance_is_posthoc_only": True,
            "candidate_selection_uses_future_outcome": False,
            "ordered_outcome_is_canonical_tp1": False,
            "diagnostic_strong_strength_threshold": DIAGNOSTIC_STRONG_STRENGTH,
            "overlapping_price_zones_clustered_for_nonduplicative_view": True,
            "raw_zone_counts_retained": True,
            "frozen_zone_break_uses_existing_atr_buffer": True,
            "closed_candle_only": True,
            "no_lookahead_for_initial_ladder": True,
            "risk_policy_changed": False,
            "smc_policy_changed": False,
            "anti_chase_policy_changed": False,
            "canonical_ready_created": False,
            "full_ready_claimed": False,
        },
        "summary": {
            "input_generation_count": len(rows),
            "resolved_generation_count": len(resolved),
            "primary_generation_count": len(primary_rows),
            "control_generation_count": len(control_rows),
            "primary": summarize_group(primary_rows),
            "control": summarize_group(control_rows),
            "by_outcome": by_outcome,
            "by_symbol": symbol_summary,
            "fetch_error_count": sum(len(alist(row.get("fetch_errors"))) for row in rows),
            "row_error_count": sum(bool(row.get("error")) for row in rows),
        },
        "rows": rows,
    }


def print_compact(report: Mapping[str, Any]) -> None:
    summary = amap(report.get("summary"))
    print(MODEL)
    print("READ_ONLY=TRUE")
    print("PRODUCTION_GATE_CHANGE=NO")
    print("THRESHOLD_CHANGE=NO")
    print("ACTIVE_ROOM_MIN_PCT=4.0")
    print(f"INPUT_GENERATION_COUNT={summary.get('input_generation_count')}")
    print(f"RESOLVED_GENERATION_COUNT={summary.get('resolved_generation_count')}")
    print(f"PRIMARY_GENERATION_COUNT={summary.get('primary_generation_count')}")
    print(f"CONTROL_GENERATION_COUNT={summary.get('control_generation_count')}")
    print(f"FETCH_ERROR_COUNT={summary.get('fetch_error_count')}")
    print(f"ROW_ERROR_COUNT={summary.get('row_error_count')}")
    print("PRIMARY_SUMMARY=" + json.dumps(summary.get("primary"), sort_keys=True))
    print("CONTROL_SUMMARY=" + json.dumps(summary.get("control"), sort_keys=True))
    for state, item in amap(summary.get("by_outcome")).items():
        print("OUTCOME_GROUP=" + json.dumps({"state": state, **dict(amap(item))}, sort_keys=True))
    for symbol, item in amap(summary.get("by_symbol")).items():
        print("SYMBOL_SUMMARY=" + json.dumps({"symbol": symbol, **dict(amap(item))}, sort_keys=True))
    for row in alist(report.get("rows")):
        if not isinstance(row, Mapping):
            continue
        print("GENERATION=" + json.dumps({
            "symbol": row.get("symbol"),
            "cohort": row.get("cohort"),
            "generation_number": row.get("generation_number"),
            "accepted_at": row.get("accepted_at"),
            "entry_reference": row.get("entry_reference"),
            "initial_ladder_features": row.get("initial_ladder_features"),
            "outcome_proxy": row.get("outcome_proxy"),
            "initial_clearance": {
                key: amap(row.get("initial_clearance")).get(key)
                for key in (
                    "initial_zone_count",
                    "initial_cluster_count",
                    "broken_zone_count",
                    "cleared_cluster_count",
                    "zone_clearance_ratio",
                    "cluster_clearance_ratio",
                    "all_initial_clusters_cleared",
                    "first_break_at",
                    "last_break_at",
                    "clearance_velocity_zones_per_hour",
                )
            },
            "emergent_resistance": {
                key: amap(row.get("emergent_resistance")).get(key)
                for key in (
                    "emergent_zone_count_within_4pct",
                    "emergent_cluster_count_within_4pct",
                    "emergent_broken_zone_count",
                    "emergent_role_reversal_zone_count",
                )
            },
            "context_at_acceptance": row.get("context_at_acceptance"),
            "fetch_errors": row.get("fetch_errors"),
            "error": row.get("error"),
        }, sort_keys=True, default=str))


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only Spot V4 resistance ladder clearance forensic")
    parser.add_argument("--r2-report", type=Path, required=True)
    parser.add_argument("--horizon-hours", type=float, default=DEFAULT_HORIZON_HOURS)
    parser.add_argument("--json-out", type=Path, required=True)
    args = parser.parse_args()

    if args.horizon_hours <= 0 or args.horizon_hours > 72:
        raise SystemExit("HORIZON_HOURS_OUT_OF_RANGE")
    source = load_r2(args.r2_report.resolve())
    report = build_report(source, horizon_hours=float(args.horizon_hours))
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(report, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
    print(f"FULL_REPORT={args.json_out}")
    print_compact(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
