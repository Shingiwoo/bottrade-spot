#!/usr/bin/env python3
from __future__ import annotations

"""Read-only resistance-break -> retest/hold -> room-rearm forensic.

This replay starts from the exact R2 primary cohort. For each accepted generation,
it recomputes canonical 5m/15m/1h/4h room at accepted_at, freezes the nearest
active resistance, and asks whether that exact resistance is later broken with a
closed candle beyond the production ATR breakout buffer before the episode's
first +4% milestone / structural invalidation.

After a confirmed break, the replay requires either:
* a 5m retest of the former resistance zone that closes back above its top; or
* the existing MAIN_CONTINUATION_HOLD_MIN number of consecutive closed 5m bars
  above the former resistance top.

Only then is canonical room recomputed to the next resistance. A research
room-rearm candidate requires the unchanged 4% room policy. This script never
creates canonical READY and never changes production/runtime/PAPER state.
"""

import argparse
from collections import Counter
from datetime import datetime, timedelta
import json
import math
from pathlib import Path
from typing import Any, Mapping, Optional

import pandas as pd

from screener_v33.client import BinancePublicClient
from screener_v33.config import CONFIG
import screener_v33.support_resistance as snr
from screener_v33.support_resistance import (
    build_zones_for_frame,
    recompute_support_resistance,
)

MODEL = "SPOT_V4_RESISTANCE_BREAK_REARM_V1"
SCHEMA_VERSION = "1.0.0"
SOURCE_MODEL = "SPOT_V4_PROMOTION_BOTTLENECK_FORENSIC_V3_R2"
EXECUTION_EFFECT = "NONE"
PRODUCTION_GATE_CHANGE = "NO"
THRESHOLD_CHANGE = "NO"
ACTIVE_ROOM_MIN_PCT = 4.0

PRIMARY = ("TUTUSDT", "REDUSDT", "LAUSDT", "XAIUSDT")
CANONICAL_TIMEFRAMES = ("5m", "15m", "1h", "4h")
CONTEXT_TIMEFRAMES = ("6h", "8h", "12h", "1d", "1w")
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
REARM_HOLD_BARS_5M = max(1, int(CONFIG.get("MAIN_CONTINUATION_HOLD_MIN", 4)))
BREAK_BUFFER_ATR_MULT = float(CONFIG.get("SNR_BREAK_BUFFER_ATR_MULT", 0.10))
ATR_PERIOD = int(CONFIG.get("SNR_ATR_PERIOD", 50))
DEFAULT_OUTCOME_HORIZON_HOURS = 24.0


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
    return stamp.isoformat() if stamp is not None else None


def load_r2(path: Path) -> Mapping[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, Mapping):
        raise RuntimeError("R2_REPORT_INVALID_ROOT")
    if payload.get("model") != SOURCE_MODEL:
        raise RuntimeError(f"R2_REPORT_MODEL_MISMATCH:{payload.get('model')}")
    if not amap(payload.get("summary")).get("primary_identity_integrity_pass"):
        raise RuntimeError("R2_PRIMARY_IDENTITY_NOT_VALID")
    return payload


def is_room_blocker(value: Any) -> bool:
    text = str(value or "")
    return text.startswith(
        (
            "ROOM_INVALID_CURRENT_GENERATION",
            "ROOM_PCT_REQUIRED",
            "ROOM_BELOW_MIN:",
            "ROOM_RECOMPUTE_REQUIRED",
            "ROOM_EVIDENCE_GENERATION_MISMATCH",
            "ROOM_EVIDENCE_PREDATES_TRIGGER",
        )
    )


def _usable_zone_evidence(recomputed: Mapping[str, Any]) -> bool:
    for payload in amap(recomputed.get("by_timeframe")).values():
        if not isinstance(payload, Mapping):
            continue
        if payload.get("available") is True or alist(payload.get("zones")):
            return True
    return False


def classify_room_semantics(
    recomputed: Mapping[str, Any],
    *,
    minimum_room_pct: float = ACTIVE_ROOM_MIN_PCT,
) -> dict[str, Any]:
    usable = _usable_zone_evidence(recomputed)
    nearest = amap(recomputed.get("nearest_resistance"))
    room_pct = fnum(recomputed.get("nearest_resistance_room_pct"))
    inside = bool(recomputed.get("inside_active_resistance"))

    if not usable:
        state, passed = "ROOM_EVIDENCE_UNAVAILABLE", False
    elif inside:
        state, passed = "INSIDE_ACTIVE_RESISTANCE", False
    elif not nearest:
        state, passed = "OPEN_ROOM_NO_ACTIVE_RESISTANCE", True
        room_pct = None
    elif room_pct is None:
        state, passed = "ROOM_EVIDENCE_UNAVAILABLE", False
    elif room_pct + 1e-9 >= float(minimum_room_pct):
        state, passed = "NUMERIC_ROOM_PASS", True
    else:
        state, passed = "NUMERIC_ROOM_FAIL", False

    return {
        "room_state": state,
        "room_gate_pass": passed,
        "room_pct": room_pct,
        "minimum_room_pct": float(minimum_room_pct),
        "usable_zone_evidence": usable,
        "inside_active_resistance": inside,
        "nearest_resistance": dict(nearest) if nearest else None,
        "nearest_support": dict(amap(recomputed.get("nearest_support"))) or None,
        "structural_invalid": fnum(recomputed.get("structural_invalid")),
        "active_zone_count": recomputed.get("active_zone_count"),
        "active_resistance_count": recomputed.get("active_resistance_count"),
    }


def _build_tf_result(frame: pd.DataFrame, timeframe: str, *, overlay: bool = False) -> dict[str, Any]:
    result = build_zones_for_frame(
        frame,
        timeframe=timeframe,
        include_pivots=True,
        include_donchian=(not overlay and timeframe in set(CONFIG.get("SNR_DONCHIAN_TIMEFRAMES", ()))),
    )
    result = dict(result)
    result["bar_count"] = int(len(frame))
    result["closed_candle_only"] = True
    result["overlay_only"] = bool(overlay)
    return result


def _fetch_as_of(
    client: BinancePublicClient,
    symbol: str,
    timeframe: str,
    at: datetime,
) -> pd.DataFrame:
    return client.get_klines(
        symbol,
        timeframe,
        KLINE_LIMITS[timeframe],
        as_of=pd.Timestamp(at),
    )


def canonical_room_at(
    client: BinancePublicClient,
    *,
    symbol: str,
    at: datetime,
    entry_reference: float,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, pd.DataFrame]]:
    by_tf: dict[str, dict[str, Any]] = {}
    frames: dict[str, pd.DataFrame] = {}
    for timeframe in CANONICAL_TIMEFRAMES:
        frame = _fetch_as_of(client, symbol, timeframe, at)
        frames[timeframe] = frame
        by_tf[timeframe] = _build_tf_result(frame, timeframe)
    recomputed = recompute_support_resistance(
        by_tf,
        entry_reference=float(entry_reference),
    )
    return dict(recomputed), classify_room_semantics(recomputed), frames


def compare_resistance_overlay(
    result: Mapping[str, Any],
    *,
    entry_reference: float,
    timeframe: str,
) -> dict[str, Any]:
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

    active.sort(
        key=lambda z: (
            max(float(z.get("bottom") or 0.0), entry_reference),
            -float(z.get("strength_score") or 0.0),
        )
    )
    nearest = active[0] if active else None
    if nearest is None:
        return {
            "timeframe": timeframe,
            "gate_effect": "NONE",
            "state": "NO_ACTIVE_RESISTANCE",
            "room_pct": None,
            "within_4pct": False,
            "nearest_resistance": None,
            "bar_count": result.get("bar_count"),
        }

    bottom = float(nearest.get("bottom") or 0.0)
    top = float(nearest.get("top") or 0.0)
    inside = bottom <= entry_reference <= top
    boundary = max(entry_reference, bottom)
    room_pct = max(0.0, (boundary / entry_reference - 1.0) * 100.0)
    return {
        "timeframe": timeframe,
        "gate_effect": "NONE",
        "state": "INSIDE_ACTIVE_RESISTANCE" if inside else "ACTIVE_RESISTANCE_ABOVE",
        "room_pct": round(room_pct, 6),
        "within_4pct": bool(room_pct < ACTIVE_ROOM_MIN_PCT),
        "nearest_resistance": dict(nearest),
        "bar_count": result.get("bar_count"),
    }


def context_at(
    client: BinancePublicClient,
    *,
    symbol: str,
    at: datetime,
    entry_reference: float,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    result: dict[str, Any] = {}
    errors: list[dict[str, Any]] = []
    for timeframe in CONTEXT_TIMEFRAMES:
        try:
            frame = _fetch_as_of(client, symbol, timeframe, at)
            zones = _build_tf_result(frame, timeframe, overlay=True)
            result[timeframe] = compare_resistance_overlay(
                zones,
                entry_reference=entry_reference,
                timeframe=timeframe,
            )
        except Exception as exc:
            errors.append(
                {
                    "timeframe": timeframe,
                    "error": f"{type(exc).__name__}:{exc}",
                }
            )
            result[timeframe] = {
                "timeframe": timeframe,
                "gate_effect": "NONE",
                "state": "FETCH_ERROR",
                "room_pct": None,
                "within_4pct": False,
                "nearest_resistance": None,
                "bar_count": 0,
            }
    return result, errors


def _extended_frame(
    client: BinancePublicClient,
    *,
    symbol: str,
    timeframe: str,
    accepted_at: datetime,
    end_at: datetime,
    base_frame: Optional[pd.DataFrame] = None,
) -> pd.DataFrame:
    if end_at <= accepted_at:
        return pd.DataFrame()
    base = base_frame
    if base is None:
        base = _fetch_as_of(client, symbol, timeframe, accepted_at)
    if base is None or base.empty or "open_time" not in base.columns:
        return pd.DataFrame()
    start_at = pd.Timestamp(base["open_time"].iloc[0])
    start_at = start_at.tz_localize("UTC") if start_at.tzinfo is None else start_at.tz_convert("UTC")
    frame = client.get_klines_between(
        symbol,
        timeframe,
        start_at,
        pd.Timestamp(end_at),
        limit=1000,
    )
    return frame.sort_values("close_time").reset_index(drop=True)


def first_invalidation_at(
    frame5: pd.DataFrame,
    *,
    accepted_at: datetime,
    end_at: datetime,
    structural_invalid: Optional[float],
) -> Optional[dict[str, Any]]:
    invalid = fnum(structural_invalid)
    if invalid is None or invalid <= 0 or frame5 is None or frame5.empty:
        return None
    for _, row in frame5.iterrows():
        at = ts(row.get("close_time"))
        low = fnum(row.get("low"))
        if at is None or low is None or at <= accepted_at or at > end_at:
            continue
        if low <= invalid:
            return {
                "at": at.isoformat(),
                "structural_invalid": invalid,
                "bar_low": low,
            }
    return None


def first_zone_break(
    frame: pd.DataFrame,
    *,
    zone: Mapping[str, Any],
    accepted_at: datetime,
    end_at: datetime,
) -> Optional[dict[str, Any]]:
    """Find first closed candle that breaks the frozen resistance with production buffer."""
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
        breakout_buffer = max(
            atr_value * BREAK_BUFFER_ATR_MULT,
            close * 1e-8,
        )
        threshold = top + breakout_buffer
        if close > threshold:
            return {
                "break_at": at.isoformat(),
                "close": close,
                "zone_top": top,
                "atr": atr_value,
                "break_buffer": breakout_buffer,
                "break_threshold": threshold,
                "closed_candle_only": True,
            }
    return None


def first_retest_or_hold(
    frame5: pd.DataFrame,
    *,
    zone: Mapping[str, Any],
    break_at: datetime,
    end_at: datetime,
    hold_bars: int = REARM_HOLD_BARS_5M,
) -> Optional[dict[str, Any]]:
    """Accept either a successful retest or a bounded persistent 5m hold."""
    if frame5 is None or frame5.empty:
        return None
    top = fnum(zone.get("top"))
    bottom = fnum(zone.get("bottom"))
    if top is None or bottom is None:
        return None

    hold = 0
    for _, row in frame5.sort_values("close_time").iterrows():
        at = ts(row.get("close_time"))
        close = fnum(row.get("close"))
        high = fnum(row.get("high"))
        low = fnum(row.get("low"))
        if at is None or close is None or high is None or low is None:
            continue
        if at <= break_at or at > end_at:
            continue

        above = close > top
        hold = hold + 1 if above else 0
        intersects_former_zone = high >= bottom and low <= top
        retest_accepted = bool(intersects_former_zone and close > top)

        if retest_accepted:
            return {
                "accepted_at": at.isoformat(),
                "entry_reference": close,
                "mode": "RETEST_ACCEPTED_ABOVE_FORMER_RESISTANCE",
                "hold_bars": hold,
                "retest_intersection": True,
                "closed_candle_only": True,
            }
        if hold >= max(1, int(hold_bars)):
            return {
                "accepted_at": at.isoformat(),
                "entry_reference": close,
                "mode": f"PERSISTENT_HOLD_{max(1, int(hold_bars))}X5M",
                "hold_bars": hold,
                "retest_intersection": False,
                "closed_candle_only": True,
            }
    return None


def _zone_same_identity(candidate: Mapping[str, Any], frozen: Mapping[str, Any]) -> bool:
    if str(candidate.get("direction") or "") != str(frozen.get("direction") or ""):
        return False
    cbase = fnum(candidate.get("base_price"))
    fbase = fnum(frozen.get("base_price"))
    if cbase is None or fbase is None or fbase <= 0:
        return False
    if abs(cbase / fbase - 1.0) > 0.005:
        return False
    candidate_origin = str(candidate.get("origin_at") or "")
    frozen_origin = str(frozen.get("origin_at") or "")
    candidate_available = str(candidate.get("available_at") or "")
    frozen_available = str(frozen.get("available_at") or "")
    return bool(
        (candidate_origin and frozen_origin and candidate_origin == frozen_origin)
        or (
            candidate_available
            and frozen_available
            and candidate_available == frozen_available
        )
    )


def frozen_zone_status(
    recomputed: Mapping[str, Any],
    *,
    frozen_zone: Mapping[str, Any],
    timeframe: str,
) -> dict[str, Any]:
    payload = amap(amap(recomputed.get("by_timeframe")).get(timeframe))
    matches = [
        amap(raw)
        for raw in alist(payload.get("zones"))
        if _zone_same_identity(amap(raw), frozen_zone)
    ]
    if not matches:
        return {
            "status": "NOT_FOUND_IN_RECOMPUTE",
            "matched_zone": None,
            "active": False,
        }
    matches.sort(key=lambda row: str(row.get("available_at") or ""))
    selected = matches[-1]
    return {
        "status": str(selected.get("state") or "UNKNOWN"),
        "matched_zone": dict(selected),
        "active": selected.get("state") == "ACTIVE",
    }


def first_time(*values: Optional[datetime]) -> Optional[datetime]:
    resolved = [value for value in values if value is not None]
    return min(resolved) if resolved else None


def next_generation_trigger(
    generations: list[Mapping[str, Any]],
    *,
    index: int,
    accepted_at: datetime,
) -> Optional[datetime]:
    candidates: list[datetime] = []
    for raw in generations[index + 1 :]:
        stamp = ts(amap(raw).get("original_trigger_at"))
        if stamp is not None and stamp > accepted_at:
            candidates.append(stamp)
    return min(candidates) if candidates else None


def ordered_4pct_vs_structural_invalid(
    client: BinancePublicClient,
    *,
    symbol: str,
    entry_at: datetime,
    entry_reference: float,
    structural_invalid: Optional[float],
    horizon_hours: float,
) -> dict[str, Any]:
    """Research outcome only; this is not canonical TP1."""
    invalid = fnum(structural_invalid)
    target = float(entry_reference) * 1.04
    if invalid is None or invalid <= 0 or invalid >= entry_reference:
        return {
            "state": "STRUCTURAL_INVALIDATION_UNAVAILABLE",
            "target_4pct": target,
            "structural_invalid": invalid,
            "canonical_tp1": False,
        }

    end_at = entry_at + timedelta(hours=max(1.0, float(horizon_hours)))
    frame = client.get_klines_between(
        symbol,
        "5m",
        pd.Timestamp(entry_at),
        pd.Timestamp(end_at),
        limit=min(1000, max(20, int(horizon_hours * 12) + 4)),
    )
    for _, row in frame.sort_values("close_time").iterrows():
        at = ts(row.get("close_time"))
        high = fnum(row.get("high"))
        low = fnum(row.get("low"))
        if at is None or high is None or low is None or at <= entry_at:
            continue
        hit_target = high >= target
        hit_invalid = low <= invalid
        if hit_target and hit_invalid:
            return {
                "state": "AMBIGUOUS_SAME_5M_BAR",
                "event_at": at.isoformat(),
                "target_4pct": target,
                "structural_invalid": invalid,
                "canonical_tp1": False,
            }
        if hit_target:
            return {
                "state": "TARGET4_FIRST",
                "event_at": at.isoformat(),
                "target_4pct": target,
                "structural_invalid": invalid,
                "canonical_tp1": False,
            }
        if hit_invalid:
            return {
                "state": "INVALIDATION_FIRST",
                "event_at": at.isoformat(),
                "target_4pct": target,
                "structural_invalid": invalid,
                "canonical_tp1": False,
            }
    return {
        "state": "NO_EVENT_WITHIN_HORIZON",
        "target_4pct": target,
        "structural_invalid": invalid,
        "horizon_hours": max(1.0, float(horizon_hours)),
        "canonical_tp1": False,
    }


def analyze_generation(
    client: BinancePublicClient,
    *,
    symbol: str,
    source_symbol: Mapping[str, Any],
    generations: list[Mapping[str, Any]],
    index: int,
    outcome_horizon_hours: float,
) -> dict[str, Any]:
    generation = amap(generations[index])
    current = amap(generation.get("current"))
    accepted_at = ts(current.get("accepted_at"))
    entry = fnum(current.get("entry_reference"))
    first_4 = ts(source_symbol.get("first_4pct_at"))

    base = {
        "symbol": symbol,
        "generation_number": generation.get("generation_number"),
        "original_trigger_at": generation.get("original_trigger_at"),
        "accepted_at": iso(current.get("accepted_at")),
        "source_blockers": [str(item) for item in alist(current.get("blockers"))],
        "source_room": dict(amap(current.get("room"))),
        "source_ordered_tp1_replay": current.get("ordered_tp1_replay"),
    }

    if accepted_at is None or entry is None or entry <= 0:
        return {**base, "error": "ACCEPTED_AT_OR_ENTRY_MISSING"}
    if first_4 is None:
        return {**base, "error": "FIRST_4PCT_BOUNDARY_REQUIRED"}
    if accepted_at > first_4:
        return {**base, "error": "ACCEPTANCE_AFTER_FIRST_4_EXCLUDED"}

    fetch_errors: list[dict[str, Any]] = []
    try:
        accepted_recomputed, accepted_room, accepted_frames = canonical_room_at(
            client,
            symbol=symbol,
            at=accepted_at,
            entry_reference=entry,
        )
    except Exception as exc:
        return {
            **base,
            "error": f"ACCEPTED_ROOM_RECOMPUTE_FAILED:{type(exc).__name__}:{exc}",
        }

    frozen_zone = amap(accepted_room.get("nearest_resistance"))
    if accepted_room.get("room_gate_pass") is True or not frozen_zone:
        return {
            **base,
            "applicable": False,
            "reason": "ACCEPTED_ROOM_NOT_BLOCKED_BY_ACTIVE_RESISTANCE",
            "accepted_room": accepted_room,
            "first_4pct_at": first_4.isoformat(),
            "fetch_errors": fetch_errors,
        }

    zone_tf = str(frozen_zone.get("timeframe") or "")
    if zone_tf not in CANONICAL_TIMEFRAMES:
        return {
            **base,
            "applicable": False,
            "reason": f"FROZEN_RESISTANCE_TIMEFRAME_UNSUPPORTED:{zone_tf}",
            "accepted_room": accepted_room,
            "first_4pct_at": first_4.isoformat(),
            "fetch_errors": fetch_errors,
        }

    next_trigger = next_generation_trigger(
        generations,
        index=index,
        accepted_at=accepted_at,
    )

    try:
        frame5 = _extended_frame(
            client,
            symbol=symbol,
            timeframe="5m",
            accepted_at=accepted_at,
            end_at=first_4,
            base_frame=accepted_frames.get("5m"),
        )
    except Exception as exc:
        frame5 = pd.DataFrame()
        fetch_errors.append(
            {"timeframe": "5m", "stage": "FUTURE_WINDOW", "error": f"{type(exc).__name__}:{exc}"}
        )

    invalidation = first_invalidation_at(
        frame5,
        accepted_at=accepted_at,
        end_at=first_4,
        structural_invalid=accepted_room.get("structural_invalid"),
    )
    invalidation_at = ts(amap(invalidation).get("at"))

    lineage_end = first_time(first_4, invalidation_at)
    assert lineage_end is not None
    same_generation_end = first_time(lineage_end, next_trigger)
    assert same_generation_end is not None

    try:
        zone_frame = (
            frame5
            if zone_tf == "5m"
            else _extended_frame(
                client,
                symbol=symbol,
                timeframe=zone_tf,
                accepted_at=accepted_at,
                end_at=lineage_end,
                base_frame=accepted_frames.get(zone_tf),
            )
        )
    except Exception as exc:
        zone_frame = pd.DataFrame()
        fetch_errors.append(
            {"timeframe": zone_tf, "stage": "BREAK_WINDOW", "error": f"{type(exc).__name__}:{exc}"}
        )

    break_event = first_zone_break(
        zone_frame,
        zone=frozen_zone,
        accepted_at=accepted_at,
        end_at=lineage_end,
    )
    if not break_event:
        return {
            **base,
            "applicable": True,
            "accepted_room": accepted_room,
            "frozen_resistance": dict(frozen_zone),
            "first_4pct_at": first_4.isoformat(),
            "next_generation_trigger_at": iso(next_trigger),
            "structural_invalidation_at": invalidation,
            "same_generation_end_at": same_generation_end.isoformat(),
            "lineage_end_at": lineage_end.isoformat(),
            "break_confirmed": False,
            "room_rearm_candidate": False,
            "fetch_errors": fetch_errors,
        }

    break_at = ts(break_event.get("break_at"))
    assert break_at is not None
    acceptance = first_retest_or_hold(
        frame5,
        zone=frozen_zone,
        break_at=break_at,
        end_at=lineage_end,
    )
    if not acceptance:
        return {
            **base,
            "applicable": True,
            "accepted_room": accepted_room,
            "frozen_resistance": dict(frozen_zone),
            "first_4pct_at": first_4.isoformat(),
            "next_generation_trigger_at": iso(next_trigger),
            "structural_invalidation_at": invalidation,
            "same_generation_end_at": same_generation_end.isoformat(),
            "lineage_end_at": lineage_end.isoformat(),
            "break_confirmed": True,
            "break_event": break_event,
            "break_before_next_generation": bool(break_at <= same_generation_end),
            "retest_or_hold_accepted": False,
            "room_rearm_candidate": False,
            "fetch_errors": fetch_errors,
        }

    rearm_at = ts(acceptance.get("accepted_at"))
    rearm_entry = fnum(acceptance.get("entry_reference"))
    assert rearm_at is not None and rearm_entry is not None

    try:
        rearm_recomputed, rearm_room, _ = canonical_room_at(
            client,
            symbol=symbol,
            at=rearm_at,
            entry_reference=rearm_entry,
        )
    except Exception as exc:
        return {
            **base,
            "applicable": True,
            "accepted_room": accepted_room,
            "frozen_resistance": dict(frozen_zone),
            "first_4pct_at": first_4.isoformat(),
            "next_generation_trigger_at": iso(next_trigger),
            "structural_invalidation_at": invalidation,
            "same_generation_end_at": same_generation_end.isoformat(),
            "lineage_end_at": lineage_end.isoformat(),
            "break_confirmed": True,
            "break_event": break_event,
            "retest_or_hold_accepted": True,
            "retest_or_hold": acceptance,
            "room_rearm_candidate": False,
            "error": f"REARM_ROOM_RECOMPUTE_FAILED:{type(exc).__name__}:{exc}",
            "fetch_errors": fetch_errors,
        }

    frozen_status = frozen_zone_status(
        rearm_recomputed,
        frozen_zone=frozen_zone,
        timeframe=zone_tf,
    )
    room_candidate = bool(rearm_room.get("room_gate_pass"))
    scope = (
        "SAME_GENERATION"
        if rearm_at <= same_generation_end
        else "LINEAGE_AFTER_GENERATION_ROLL"
    )

    context: dict[str, Any] = {}
    if room_candidate:
        context, context_errors = context_at(
            client,
            symbol=symbol,
            at=rearm_at,
            entry_reference=rearm_entry,
        )
        fetch_errors.extend(
            {"stage": "REARM_CONTEXT", **error} for error in context_errors
        )

    outcome = None
    if room_candidate:
        try:
            outcome = ordered_4pct_vs_structural_invalid(
                client,
                symbol=symbol,
                entry_at=rearm_at,
                entry_reference=rearm_entry,
                structural_invalid=rearm_room.get("structural_invalid"),
                horizon_hours=outcome_horizon_hours,
            )
        except Exception as exc:
            outcome = {
                "state": "OUTCOME_FETCH_ERROR",
                "error": f"{type(exc).__name__}:{exc}",
                "canonical_tp1": False,
            }

    return {
        **base,
        "applicable": True,
        "accepted_room": accepted_room,
        "frozen_resistance": dict(frozen_zone),
        "first_4pct_at": first_4.isoformat(),
        "next_generation_trigger_at": iso(next_trigger),
        "structural_invalidation_at": invalidation,
        "same_generation_end_at": same_generation_end.isoformat(),
        "lineage_end_at": lineage_end.isoformat(),
        "break_confirmed": True,
        "break_event": break_event,
        "break_before_next_generation": bool(break_at <= same_generation_end),
        "retest_or_hold_accepted": True,
        "retest_or_hold": acceptance,
        "frozen_zone_status_at_rearm": frozen_status,
        "rearm_at": rearm_at.isoformat(),
        "rearm_entry_reference": rearm_entry,
        "rearm_scope": scope,
        "rearm_room": rearm_room,
        "room_rearm_candidate": room_candidate,
        "full_ready_claimed": False,
        "other_execution_gates_recomputed": False,
        "htf_context_at_rearm": context,
        "ordered_4pct_vs_structural_invalid": outcome,
        "fetch_errors": fetch_errors,
        "closed_candle_only": True,
        "no_lookahead": True,
    }


def _earliest_candidates(rows: list[Mapping[str, Any]]) -> list[dict[str, Any]]:
    candidates = [
        row
        for row in rows
        if row.get("room_rearm_candidate") is True and ts(row.get("rearm_at")) is not None
    ]
    selected: list[dict[str, Any]] = []
    for symbol in PRIMARY:
        cohort = [row for row in candidates if str(row.get("symbol")) == symbol]
        cohort.sort(key=lambda row: ts(row.get("rearm_at")) or ts("9999-12-31T00:00:00+00:00"))
        if cohort:
            row = cohort[0]
            outcome = amap(row.get("ordered_4pct_vs_structural_invalid"))
            selected.append(
                {
                    "symbol": symbol,
                    "generation_number": row.get("generation_number"),
                    "rearm_at": row.get("rearm_at"),
                    "rearm_scope": row.get("rearm_scope"),
                    "rearm_entry_reference": row.get("rearm_entry_reference"),
                    "rearm_room_state": amap(row.get("rearm_room")).get("room_state"),
                    "rearm_room_pct": amap(row.get("rearm_room")).get("room_pct"),
                    "outcome_state": outcome.get("state"),
                }
            )
    return selected


def summarize(rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    resolved = [row for row in rows if not row.get("error")]
    applicable = [row for row in rows if row.get("applicable") is True]
    breaks = [row for row in applicable if row.get("break_confirmed") is True]
    accepts = [row for row in breaks if row.get("retest_or_hold_accepted") is True]
    candidates = [row for row in accepts if row.get("room_rearm_candidate") is True]
    earliest = _earliest_candidates(rows)
    outcomes = Counter(str(row.get("outcome_state") or "NONE") for row in earliest)
    target = outcomes.get("TARGET4_FIRST", 0)
    invalid = outcomes.get("INVALIDATION_FIRST", 0)
    resolved_outcome = target + invalid
    target_rate = round(target / resolved_outcome * 100.0, 3) if resolved_outcome else None

    return {
        "input_generation_count": len(rows),
        "resolved_generation_count": len(resolved),
        "applicable_room_blocked_generation_count": len(applicable),
        "break_confirmed_generation_count": len(breaks),
        "break_confirmed_symbol_count": len({str(row.get("symbol")) for row in breaks}),
        "retest_or_hold_generation_count": len(accepts),
        "room_rearm_candidate_generation_count": len(candidates),
        "room_rearm_candidate_symbol_count": len({str(row.get("symbol")) for row in candidates}),
        "same_generation_rearm_count": sum(
            row.get("rearm_scope") == "SAME_GENERATION" for row in candidates
        ),
        "lineage_after_generation_roll_rearm_count": sum(
            row.get("rearm_scope") == "LINEAGE_AFTER_GENERATION_ROLL" for row in candidates
        ),
        "earliest_candidate_per_symbol": earliest,
        "earliest_candidate_outcomes": dict(outcomes),
        "earliest_candidate_resolved_target4_vs_invalid_count": resolved_outcome,
        "earliest_candidate_target4_first_count": target,
        "earliest_candidate_invalidation_first_count": invalid,
        "earliest_candidate_target4_first_rate_pct": target_rate,
        "fetch_error_count": sum(
            len(alist(row.get("fetch_errors"))) for row in rows
        ),
    }


def build_report(
    r2: Mapping[str, Any],
    *,
    outcome_horizon_hours: float,
) -> dict[str, Any]:
    client = BinancePublicClient()
    source_rows = {
        str(row.get("symbol")): row
        for row in alist(r2.get("symbols"))
        if isinstance(row, Mapping)
    }
    rows: list[dict[str, Any]] = []

    for symbol in PRIMARY:
        source = amap(source_rows.get(symbol))
        if not amap(source.get("identity_integrity")).get("passed"):
            rows.append({"symbol": symbol, "error": "SOURCE_IDENTITY_NOT_VALID"})
            continue
        generations = [
            amap(row)
            for row in alist(source.get("generations"))
            if isinstance(row, Mapping)
            and amap(row.get("current")).get("acceptance_found")
        ]
        for index in range(len(generations)):
            rows.append(
                analyze_generation(
                    client,
                    symbol=symbol,
                    source_symbol=source,
                    generations=generations,
                    index=index,
                    outcome_horizon_hours=outcome_horizon_hours,
                )
            )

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
            "source_primary_identity_reused_from_r2": True,
            "canonical_room_timeframes": list(CANONICAL_TIMEFRAMES),
            "context_timeframes": list(CONTEXT_TIMEFRAMES),
            "context_timeframes_gate_effect": "NONE",
            "resistance_break_rule": "CLOSED_TF_CANDLE_ABOVE_FROZEN_ZONE_TOP_PLUS_EXISTING_ATR_BREAK_BUFFER",
            "break_buffer_atr_mult": BREAK_BUFFER_ATR_MULT,
            "rearm_acceptance_rule": "5M_RETEST_CLOSE_ABOVE_FORMER_RESISTANCE_OR_EXISTING_CONTINUATION_HOLD_MIN",
            "rearm_hold_bars_5m": REARM_HOLD_BARS_5M,
            "room_recomputed_after_break_acceptance": True,
            "room_threshold_changed": False,
            "room_threshold_pct": ACTIVE_ROOM_MIN_PCT,
            "same_generation_and_lineage_windows_reported_separately": True,
            "first_4pct_is_hard_lineage_boundary": True,
            "structural_invalidation_is_hard_lineage_boundary_when_available": True,
            "next_generation_is_same_generation_boundary_not_lineage_boundary": True,
            "candidate_selection_uses_future_outcome": False,
            "ordered_outcome_is_canonical_tp1": False,
            "ordered_outcome_definition": "PLUS_4PCT_VS_REARM_STRUCTURAL_INVALIDATION",
            "risk_policy_changed": False,
            "smc_policy_changed": False,
            "anti_chase_policy_changed": False,
            "canonical_ready_created": False,
            "full_ready_claimed": False,
            "other_execution_gates_recomputed": False,
            "closed_candle_only": True,
            "no_lookahead": True,
        },
        "summary": summarize(rows),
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
    print(f"APPLICABLE_ROOM_BLOCKED_GENERATION_COUNT={summary.get('applicable_room_blocked_generation_count')}")
    print(f"BREAK_CONFIRMED_GENERATION_COUNT={summary.get('break_confirmed_generation_count')}")
    print(f"BREAK_CONFIRMED_SYMBOL_COUNT={summary.get('break_confirmed_symbol_count')}")
    print(f"RETEST_OR_HOLD_GENERATION_COUNT={summary.get('retest_or_hold_generation_count')}")
    print(f"ROOM_REARM_CANDIDATE_GENERATION_COUNT={summary.get('room_rearm_candidate_generation_count')}")
    print(f"ROOM_REARM_CANDIDATE_SYMBOL_COUNT={summary.get('room_rearm_candidate_symbol_count')}")
    print(f"SAME_GENERATION_REARM_COUNT={summary.get('same_generation_rearm_count')}")
    print(f"LINEAGE_AFTER_GENERATION_ROLL_REARM_COUNT={summary.get('lineage_after_generation_roll_rearm_count')}")
    print("EARLIEST_CANDIDATES=" + json.dumps(summary.get("earliest_candidate_per_symbol"), sort_keys=True))
    print("EARLIEST_OUTCOMES=" + json.dumps(summary.get("earliest_candidate_outcomes"), sort_keys=True))
    print(f"EARLIEST_TARGET4_FIRST_RATE_PCT={summary.get('earliest_candidate_target4_first_rate_pct')}")
    print(f"FETCH_ERROR_COUNT={summary.get('fetch_error_count')}")

    for row in alist(report.get("rows")):
        if not isinstance(row, Mapping):
            continue
        print(
            "GENERATION="
            + json.dumps(
                {
                    "symbol": row.get("symbol"),
                    "generation_number": row.get("generation_number"),
                    "accepted_at": row.get("accepted_at"),
                    "applicable": row.get("applicable"),
                    "error": row.get("error"),
                    "accepted_room": row.get("accepted_room"),
                    "frozen_resistance": row.get("frozen_resistance"),
                    "first_4pct_at": row.get("first_4pct_at"),
                    "next_generation_trigger_at": row.get("next_generation_trigger_at"),
                    "structural_invalidation_at": row.get("structural_invalidation_at"),
                    "break_confirmed": row.get("break_confirmed"),
                    "break_event": row.get("break_event"),
                    "break_before_next_generation": row.get("break_before_next_generation"),
                    "retest_or_hold_accepted": row.get("retest_or_hold_accepted"),
                    "retest_or_hold": row.get("retest_or_hold"),
                    "rearm_at": row.get("rearm_at"),
                    "rearm_scope": row.get("rearm_scope"),
                    "frozen_zone_status_at_rearm": row.get("frozen_zone_status_at_rearm"),
                    "rearm_room": row.get("rearm_room"),
                    "room_rearm_candidate": row.get("room_rearm_candidate"),
                    "htf_context_at_rearm": row.get("htf_context_at_rearm"),
                    "ordered_4pct_vs_structural_invalid": row.get("ordered_4pct_vs_structural_invalid"),
                    "fetch_errors": row.get("fetch_errors"),
                },
                sort_keys=True,
                default=str,
            )
        )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Read-only Spot V4 resistance break/retest/room-rearm forensic"
    )
    parser.add_argument("--r2-report", type=Path, required=True)
    parser.add_argument("--json-out", type=Path, required=True)
    parser.add_argument(
        "--outcome-horizon-hours",
        type=float,
        default=DEFAULT_OUTCOME_HORIZON_HOURS,
    )
    args = parser.parse_args()

    r2 = load_r2(args.r2_report.resolve())
    report = build_report(
        r2,
        outcome_horizon_hours=max(1.0, float(args.outcome_horizon_hours)),
    )
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(
        json.dumps(report, indent=2, sort_keys=True, default=str) + "\n",
        encoding="utf-8",
    )
    print(f"FULL_REPORT={args.json_out}")
    print_compact(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
