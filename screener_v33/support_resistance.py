from __future__ import annotations

import copy
"""Point-in-time Support & Resistance zone engine.

The implementation is an independent, deterministic reimplementation of
common S&R concepts.  It does not copy Pine source.  It provides:

* confirmed pivot and alternating Donchian level detection;
* ATR-normalized zones;
* unique touch episodes and sweep/reclaim tracking;
* buffered close mitigation and optional role reversal;
* overlap merging, strength ranking, nearest support/resistance selection;
* room-to-resistance and structural invalidation evidence.

All levels carry an ``available_at`` timestamp.  A pivot is unavailable until
its right-side confirmation candle has closed, so historical replay does not
leak future information.
"""

from dataclasses import dataclass, field
from typing import Any, Iterable, Optional

import numpy as np
import pandas as pd

from .config import CONFIG


REQUIRED_COLUMNS = {"open", "high", "low", "close"}


def _iso(value: Any) -> Optional[str]:
    if value is None or pd.isna(value):
        return None
    try:
        return pd.Timestamp(value).isoformat()
    except (TypeError, ValueError):
        return str(value)


def _valid_frame(frame: Optional[pd.DataFrame]) -> pd.DataFrame:
    if frame is None or frame.empty or not REQUIRED_COLUMNS.issubset(frame.columns):
        return pd.DataFrame()
    data = frame.copy().reset_index(drop=True)
    for column in REQUIRED_COLUMNS | {"quote_volume", "volume"}:
        if column in data.columns:
            data[column] = pd.to_numeric(data[column], errors="coerce")
    data = data.dropna(subset=list(REQUIRED_COLUMNS)).reset_index(drop=True)
    return data


def _atr(frame: pd.DataFrame, period: int) -> pd.Series:
    previous_close = frame["close"].shift(1)
    true_range = pd.concat(
        [
            frame["high"] - frame["low"],
            (frame["high"] - previous_close).abs(),
            (frame["low"] - previous_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    atr = true_range.rolling(period, min_periods=max(2, min(period, 5))).mean()
    fallback = true_range.expanding(min_periods=1).mean()
    return atr.fillna(fallback).fillna(0.0)


@dataclass(slots=True)
class LevelSeed:
    direction: str
    base_price: float
    origin_index: int
    available_index: int
    origin_at: Optional[str]
    available_at: Optional[str]
    method: str


@dataclass(slots=True)
class Zone:
    direction: str
    top: float
    bottom: float
    base_price: float
    timeframe: str
    method: str
    origin_index: int
    available_index: int
    origin_at: Optional[str]
    available_at: Optional[str]
    state: str = "ACTIVE"
    mitigated_at: Optional[str] = None
    role_reversed_from: Optional[str] = None
    touch_episodes: int = 0
    sweep_episodes: int = 0
    traded_quote_volume: float = 0.0
    duration_bars: int = 0
    last_touch_at: Optional[str] = None
    strength_score: float = 0.0
    _inside: bool = field(default=False, repr=False)
    _sweep_active: bool = field(default=False, repr=False)

    @property
    def is_support(self) -> bool:
        return self.direction == "SUPPORT"

    @property
    def zone_id(self) -> str:
        return (
            f"{self.timeframe}:{self.direction}:{self.method}:"
            f"{self.origin_index}:{self.base_price:.12g}"
        )

    def as_dict(self) -> dict[str, Any]:
        role_reversal = "ROLE_REVERSAL" in str(self.method)
        minimum_age = int(CONFIG.get("SNR_ROLE_REVERSAL_MIN_AGE_BARS", 1))
        minimum_touches = int(CONFIG.get("SNR_ROLE_REVERSAL_MIN_TOUCH_EPISODES", 1))
        accepted_retest = bool(self.touch_episodes >= minimum_touches)
        maturity_pass = bool(
            not role_reversal
            or (
                self.duration_bars >= minimum_age
                and accepted_retest
            )
        )
        if maturity_pass:
            maturity_reason = "MATURE"
        elif self.duration_bars < minimum_age:
            maturity_reason = "ROLE_REVERSAL_TOO_NEW"
        else:
            maturity_reason = "ROLE_REVERSAL_RETEST_MISSING"
        return {
            "zone_id": self.zone_id,
            "direction": self.direction,
            "top": round(self.top, 10),
            "bottom": round(self.bottom, 10),
            "base_price": round(self.base_price, 10),
            "timeframe": self.timeframe,
            "method": self.method,
            "origin_index": self.origin_index,
            "available_index": self.available_index,
            "origin_at": self.origin_at,
            "available_at": self.available_at,
            "state": self.state,
            "mitigated_at": self.mitigated_at,
            "role_reversed_from": self.role_reversed_from,
            "touch_episodes": self.touch_episodes,
            "sweep_episodes": self.sweep_episodes,
            "traded_quote_volume": round(self.traded_quote_volume, 4),
            "duration_bars": self.duration_bars,
            "last_touch_at": self.last_touch_at,
            "strength_score": round(self.strength_score, 3),
            "role_reversal": role_reversal,
            "accepted_retest": accepted_retest,
            "maturity_pass": maturity_pass,
            "maturity_reason": maturity_reason,
            "minimum_maturity_age_bars": minimum_age,
            "minimum_maturity_touch_episodes": minimum_touches,
        }


def confirmed_pivot_seeds(
    frame: pd.DataFrame,
    *,
    left: int,
    right: int,
) -> list[LevelSeed]:
    data = _valid_frame(frame)
    if data.empty or len(data) < left + right + 1:
        return []
    high = data["high"].to_numpy(float)
    low = data["low"].to_numpy(float)
    time_col = "close_time" if "close_time" in data.columns else "open_time"
    seeds: list[LevelSeed] = []
    for index in range(left, len(data) - right):
        high_window = high[index - left : index + right + 1]
        low_window = low[index - left : index + right + 1]
        confirmed_index = index + right
        if high[index] == np.max(high_window) and np.count_nonzero(high_window == high[index]) == 1:
            seeds.append(
                LevelSeed(
                    direction="RESISTANCE",
                    base_price=float(high[index]),
                    origin_index=index,
                    available_index=confirmed_index,
                    origin_at=_iso(data.iloc[index].get(time_col)),
                    available_at=_iso(data.iloc[confirmed_index].get(time_col)),
                    method="PIVOT",
                )
            )
        if low[index] == np.min(low_window) and np.count_nonzero(low_window == low[index]) == 1:
            seeds.append(
                LevelSeed(
                    direction="SUPPORT",
                    base_price=float(low[index]),
                    origin_index=index,
                    available_index=confirmed_index,
                    origin_at=_iso(data.iloc[index].get(time_col)),
                    available_at=_iso(data.iloc[confirmed_index].get(time_col)),
                    method="PIVOT",
                )
            )
    return sorted(seeds, key=lambda seed: (seed.available_index, seed.origin_index))


def alternating_donchian_seeds(frame: pd.DataFrame, *, lookback: int) -> list[LevelSeed]:
    """Emit a completed opposite swing whenever Donchian direction changes."""
    data = _valid_frame(frame)
    if data.empty or len(data) < max(3, lookback + 1):
        return []
    time_col = "close_time" if "close_time" in data.columns else "open_time"
    highs = data["high"].astype(float)
    lows = data["low"].astype(float)
    rolling_high = highs.rolling(lookback, min_periods=lookback).max()
    rolling_low = lows.rolling(lookback, min_periods=lookback).min()
    direction = 0
    extreme_price: Optional[float] = None
    extreme_index: Optional[int] = None
    seeds: list[LevelSeed] = []
    for index in range(lookback, len(data)):
        new_high = bool(
            pd.notna(rolling_high.iloc[index - 1])
            and rolling_high.iloc[index] > rolling_high.iloc[index - 1]
        )
        new_low = bool(
            pd.notna(rolling_low.iloc[index - 1])
            and rolling_low.iloc[index] < rolling_low.iloc[index - 1]
        )
        next_direction = 1 if new_high and not new_low else -1 if new_low and not new_high else direction
        if direction == 0:
            direction = next_direction or (1 if float(data.iloc[index]["close"]) >= float(data.iloc[index]["open"]) else -1)
            extreme_index = index
            extreme_price = float(highs.iloc[index] if direction == 1 else lows.iloc[index])
            continue
        if next_direction != direction and next_direction != 0 and extreme_index is not None and extreme_price is not None:
            # A completed rising leg ends in resistance; a falling leg ends in support.
            seeds.append(
                LevelSeed(
                    direction="RESISTANCE" if direction == 1 else "SUPPORT",
                    base_price=float(extreme_price),
                    origin_index=int(extreme_index),
                    available_index=index,
                    origin_at=_iso(data.iloc[extreme_index].get(time_col)),
                    available_at=_iso(data.iloc[index].get(time_col)),
                    method="DONCHIAN",
                )
            )
            direction = next_direction
            extreme_index = index
            extreme_price = float(highs.iloc[index] if direction == 1 else lows.iloc[index])
        elif direction == 1 and (extreme_price is None or float(highs.iloc[index]) >= extreme_price):
            extreme_price = float(highs.iloc[index])
            extreme_index = index
        elif direction == -1 and (extreme_price is None or float(lows.iloc[index]) <= extreme_price):
            extreme_price = float(lows.iloc[index])
            extreme_index = index
    return seeds


def _overlap(first: Zone, second: Zone) -> bool:
    return max(first.bottom, second.bottom) <= min(first.top, second.top)


def _timeframe_weight(timeframe: str) -> float:
    return float(
        CONFIG.get("SNR_TIMEFRAME_WEIGHTS", {}).get(
            timeframe,
            8.0,
        )
    )


def _score_zone(zone: Zone, latest_index: int, quote_volume_median: float) -> float:
    age = max(0, latest_index - zone.available_index)
    normalized_volume = (
        zone.traded_quote_volume / quote_volume_median
        if quote_volume_median > 0
        else 0.0
    )
    score = _timeframe_weight(zone.timeframe)
    score += min(20.0, zone.touch_episodes * 8.0)
    score += min(24.0, zone.sweep_episodes * 12.0)
    score += min(16.0, normalized_volume * 2.0)
    if zone.role_reversed_from:
        score += 10.0
    # The first two tests add evidence; repeated tests then weaken the level.
    if zone.touch_episodes > 3:
        score -= min(20.0, (zone.touch_episodes - 3) * 5.0)
    score -= min(20.0, age * float(CONFIG.get("SNR_AGE_DECAY_PER_BAR", 0.05)))
    if zone.state != "ACTIVE":
        score -= 40.0
    return max(0.0, min(100.0, score))


def build_zones_for_frame(
    frame: pd.DataFrame,
    *,
    timeframe: str,
    include_pivots: bool = True,
    include_donchian: bool = True,
) -> dict[str, Any]:
    data = _valid_frame(frame)
    if data.empty:
        return {"available": False, "timeframe": timeframe, "zones": []}
    atr_period = int(CONFIG.get("SNR_ATR_PERIOD", 50))
    atr = _atr(data, atr_period)
    pivot_settings = CONFIG.get("SNR_PIVOT_SETTINGS", {}).get(timeframe, (3, 2))
    left, right = int(pivot_settings[0]), int(pivot_settings[1])
    donchian_lookback = int(CONFIG.get("SNR_DONCHIAN_LOOKBACK", {}).get(timeframe, 10))
    seeds: list[LevelSeed] = []
    if include_pivots:
        seeds.extend(confirmed_pivot_seeds(data, left=left, right=right))
    if include_donchian:
        seeds.extend(alternating_donchian_seeds(data, lookback=donchian_lookback))
    seeds.sort(key=lambda item: (item.available_index, item.origin_index, item.method))

    depth_mult = float(CONFIG.get("SNR_ZONE_DEPTH_ATR_MULT", 0.35))
    break_mult = float(CONFIG.get("SNR_BREAK_BUFFER_ATR_MULT", 0.10))
    merge_enabled = bool(CONFIG.get("SNR_MERGE_OVERLAPPING", True))
    role_reversal = bool(CONFIG.get("SNR_ROLE_REVERSAL_ENABLED", True))
    time_col = "close_time" if "close_time" in data.columns else "open_time"
    active: list[Zone] = []
    all_zones: list[Zone] = []
    seed_cursor = 0

    def add_zone(seed: LevelSeed, *, reversed_from: Optional[str] = None) -> Optional[Zone]:
        atr_value = float(atr.iloc[min(seed.available_index, len(atr) - 1)])
        if atr_value <= 0:
            atr_value = max(seed.base_price * 0.0025, 1e-12)
        if seed.direction == "SUPPORT":
            top = seed.base_price + atr_value * depth_mult
            bottom = seed.base_price - atr_value * break_mult
        else:
            top = seed.base_price + atr_value * break_mult
            bottom = seed.base_price - atr_value * depth_mult
        candidate = Zone(
            direction=seed.direction,
            top=float(max(top, bottom)),
            bottom=float(min(top, bottom)),
            base_price=seed.base_price,
            timeframe=timeframe,
            method=seed.method,
            origin_index=seed.origin_index,
            available_index=seed.available_index,
            origin_at=seed.origin_at,
            available_at=seed.available_at,
            role_reversed_from=reversed_from,
        )
        if merge_enabled:
            for existing in active:
                if existing.state == "ACTIVE" and existing.direction == candidate.direction and _overlap(existing, candidate):
                    total_weight = max(1, existing.touch_episodes + 1)
                    existing.top = max(existing.top, candidate.top)
                    existing.bottom = min(existing.bottom, candidate.bottom)
                    existing.base_price = (
                        existing.base_price * total_weight + candidate.base_price
                    ) / (total_weight + 1)
                    existing.method = "+".join(sorted(set(existing.method.split("+") + candidate.method.split("+"))))
                    return None
        active.append(candidate)
        all_zones.append(candidate)
        return candidate

    quote_volume = (
        data["quote_volume"].astype(float)
        if "quote_volume" in data.columns
        else data.get("volume", pd.Series([0.0] * len(data))).astype(float)
    )
    quote_median = float(quote_volume.replace(0.0, np.nan).median() or 0.0)

    for index, row in data.iterrows():
        while seed_cursor < len(seeds) and seeds[seed_cursor].available_index <= index:
            add_zone(seeds[seed_cursor])
            seed_cursor += 1
        close = float(row["close"])
        open_ = float(row["open"])
        high = float(row["high"])
        low = float(row["low"])
        bar_time = _iso(row.get(time_col))
        atr_value = float(atr.iloc[index])
        breakout_buffer = max(atr_value * break_mult, close * 1e-8)
        reversals: list[tuple[Zone, str]] = []
        for zone in list(active):
            if zone.state != "ACTIVE" or zone.available_index > index:
                continue
            zone.duration_bars = index - zone.available_index
            broken = (
                close < zone.bottom - breakout_buffer
                if zone.is_support
                else close > zone.top + breakout_buffer
            )
            if broken:
                zone.state = "BROKEN"
                zone.mitigated_at = bar_time
                zone._inside = False
                zone._sweep_active = False
                if role_reversal and not zone.role_reversed_from:
                    reversals.append((zone, "RESISTANCE" if zone.is_support else "SUPPORT"))
                continue
            intersects = high >= zone.bottom and low <= zone.top
            eligible_retest_bar = index > zone.available_index
            if intersects and eligible_retest_bar:
                zone.traded_quote_volume += float(quote_volume.iloc[index] or 0.0)
            if intersects and eligible_retest_bar and not zone._inside:
                zone.touch_episodes += 1
                zone.last_touch_at = bar_time
            zone._inside = intersects if eligible_retest_bar else False
            if zone.is_support:
                swept = low < zone.bottom and min(close, open_) > zone.bottom
            else:
                swept = high > zone.top and max(close, open_) < zone.top
            if swept and eligible_retest_bar and not zone._sweep_active:
                zone.sweep_episodes += 1
                zone.last_touch_at = bar_time
            zone._sweep_active = swept if eligible_retest_bar else False
        for broken_zone, new_direction in reversals:
            seed = LevelSeed(
                direction=new_direction,
                base_price=broken_zone.base_price,
                origin_index=index,
                available_index=index,
                origin_at=bar_time,
                available_at=bar_time,
                method="ROLE_REVERSAL",
            )
            add_zone(seed, reversed_from=broken_zone.zone_id)

    latest_index = len(data) - 1
    for zone in all_zones:
        zone.strength_score = _score_zone(zone, latest_index, quote_median)
    return {
        "available": bool(all_zones),
        "timeframe": timeframe,
        "latest_close": round(float(data["close"].iloc[-1]), 10),
        "latest_at": _iso(data.iloc[-1].get(time_col)),
        "atr": round(float(atr.iloc[-1]), 10),
        "zones": [zone.as_dict() for zone in all_zones],
    }


def _active_zones(result: dict[str, Any]) -> Iterable[dict[str, Any]]:
    for zone in result.get("zones", []) if isinstance(result, dict) else []:
        if isinstance(zone, dict) and zone.get("state") == "ACTIVE":
            yield zone


def recompute_support_resistance(
    by_timeframe: dict[str, dict[str, Any]],
    *,
    entry_reference: float,
) -> dict[str, Any]:
    """Recompute authoritative S/R after merging all timeframe payloads.

    Revalidation may refresh only 5m/15m while the full scan already holds
    1h/4h zones.  The nearest resistance must be selected from the merged
    point-in-time set; otherwise an active HTF resistance can be skipped.
    """
    price = float(entry_reference)
    active: list[dict[str, Any]] = []
    minimum_strength = float(CONFIG.get("SNR_MIN_ACTIONABLE_STRENGTH", 5.0))
    for result in by_timeframe.values():
        active.extend(
            zone
            for zone in _active_zones(result)
            if float(zone.get("strength_score", 0.0) or 0.0)
            >= minimum_strength
        )

    if price <= 0:
        return {
            "schema_version": "1.2.0",
            "available": False,
            "policy": "MERGED_POINT_IN_TIME_ZONE_ENGINE",
            "by_timeframe": by_timeframe,
        }

    support_candidates = [
        zone
        for zone in active
        if zone.get("direction") == "SUPPORT"
        and float(zone.get("bottom", 0.0)) < price
    ]
    resistances = [
        zone
        for zone in active
        if zone.get("direction") == "RESISTANCE"
        and float(zone.get("top", 0.0)) > price
    ]
    support_candidates.sort(
        key=lambda zone: (
            -min(float(zone.get("top", 0.0)), price),
            -float(zone.get("strength_score", 0.0)),
        )
    )
    resistances.sort(
        key=lambda zone: (
            max(float(zone.get("bottom", 0.0)), price),
            -float(zone.get("strength_score", 0.0)),
        )
    )

    mature_supports = [
        zone
        for zone in support_candidates
        if bool(zone.get("maturity_pass", True))
    ]
    require_mature_support = bool(
        CONFIG.get("SNR_READY_REQUIRE_MATURE_SUPPORT", True)
    )
    supports = mature_supports if require_mature_support else support_candidates
    nearest_support_candidate = support_candidates[0] if support_candidates else None
    nearest_support = supports[0] if supports else None
    nearest_resistance = resistances[0] if resistances else None
    support_maturity_gate_pass = bool(
        nearest_support is not None
        or (not require_mature_support and nearest_support_candidate is not None)
    )

    inside_resistance = False
    room_pct: Optional[float] = None
    if nearest_resistance:
        bottom = float(nearest_resistance.get("bottom", 0.0) or 0.0)
        top = float(nearest_resistance.get("top", 0.0) or 0.0)
        inside_resistance = bottom <= price <= top
        boundary = max(price, bottom)
        room_pct = max(0.0, (boundary / price - 1.0) * 100.0)

    structural_invalid: Optional[float] = None
    invalidation_buffer: Optional[float] = None
    if nearest_support:
        tf = str(nearest_support.get("timeframe", "15m"))
        atr_value = float((by_timeframe.get(tf) or {}).get("atr", 0.0) or 0.0)
        invalidation_buffer = atr_value * float(
            CONFIG.get("SNR_INVALIDATION_BUFFER_ATR_MULT", 0.25)
        )
        structural_invalid = float(nearest_support["bottom"]) - invalidation_buffer

    # Room distance is observational only. A nearby resistance may be broken; it
    # must not redefine the canonical TP1 >=4% policy. The only hard S/R room
    # condition retained here is being inside an active resistance zone.
    minimum_room = float(
        CONFIG.get(
            "SNR_ROOM_DIAGNOSTIC_THRESHOLD_PCT",
            CONFIG.get("SNR_MIN_ROOM_TO_RESISTANCE_PCT", 4.0),
        )
    )
    room_threshold_pass = room_pct is None or room_pct >= minimum_room
    room_gate_pass = not inside_resistance

    return {
        "schema_version": "1.2.0",
        "available": bool(active),
        "policy": "MERGED_POINT_IN_TIME_ZONE_ENGINE",
        "entry_reference": round(price, 10),
        "nearest_support": nearest_support,
        "nearest_support_candidate": nearest_support_candidate,
        "support_maturity_gate_pass": support_maturity_gate_pass,
        "support_maturity_required": require_mature_support,
        "nearest_resistance": nearest_resistance,
        "inside_active_resistance": inside_resistance,
        "nearest_resistance_room_pct": (
            round(room_pct, 4) if room_pct is not None else None
        ),
        # minimum_room_pct is retained as a legacy diagnostic alias only.
        "minimum_room_pct": minimum_room,
        "room_threshold_pct": minimum_room,
        "room_threshold_pass": room_threshold_pass,
        "room_distance_hard_gate": False,
        "room_gate_policy": "INSIDE_ACTIVE_RESISTANCE_ONLY",
        "room_gate_pass": room_gate_pass,
        "structural_invalid": (
            round(structural_invalid, 10)
            if structural_invalid is not None else None
        ),
        "invalidation_buffer": (
            round(invalidation_buffer, 10)
            if invalidation_buffer is not None else None
        ),
        "active_zone_count": len(active),
        "active_support_count": len(support_candidates),
        "mature_support_count": len(mature_supports),
        "active_resistance_count": len(resistances),
        "by_timeframe": by_timeframe,
    }


def merge_support_resistance(
    current: dict[str, Any],
    existing: Optional[dict[str, Any]],
    *,
    refreshed_timeframes: Iterable[str],
    entry_reference: float,
) -> dict[str, Any]:
    """Merge refreshed LTF zones with full-scan HTF zones and recompute."""
    merged: dict[str, dict[str, Any]] = {}
    if isinstance(existing, dict):
        for timeframe, payload in (existing.get("by_timeframe") or {}).items():
            if isinstance(payload, dict):
                merged[str(timeframe)] = payload
    current_by_tf = current.get("by_timeframe") or {}
    for timeframe in refreshed_timeframes:
        payload = current_by_tf.get(timeframe)
        if isinstance(payload, dict):
            merged[str(timeframe)] = payload
    if not merged:
        # Compatibility/fail-soft fallback for synthetic tests and imported
        # legacy payloads that expose only top-level S/R fields. Production
        # extraction always includes by_timeframe and takes the recompute path.
        fallback = current if current.get("available") else existing
        if isinstance(fallback, dict):
            result = copy.deepcopy(fallback)
            result["entry_reference"] = float(entry_reference)
        else:
            result = recompute_support_resistance(
                {},
                entry_reference=entry_reference,
            )
    else:
        result = recompute_support_resistance(
            merged,
            entry_reference=entry_reference,
        )
    result["revalidation_merged_timeframes"] = sorted(merged)
    result["revalidation_refreshed_timeframes"] = sorted(
        {str(item) for item in refreshed_timeframes}
    )
    return result


def extract_support_resistance(
    frames: dict[str, pd.DataFrame],
    *,
    entry_reference: Optional[float] = None,
) -> dict[str, Any]:
    """Combine active zones across execution/setup/swing timeframes."""
    configured = tuple(CONFIG.get("SNR_TIMEFRAMES", ("15m", "1h", "4h")))
    by_timeframe: dict[str, dict[str, Any]] = {}
    latest_price: Optional[float] = entry_reference
    for timeframe in configured:
        frame = frames.get(timeframe)
        result = build_zones_for_frame(
            frame if frame is not None else pd.DataFrame(),
            timeframe=timeframe,
            include_pivots=True,
            include_donchian=timeframe
            in set(CONFIG.get("SNR_DONCHIAN_TIMEFRAMES", ("5m", "15m"))),
        )
        by_timeframe[timeframe] = result
        if latest_price is None and result.get("latest_close") is not None:
            latest_price = float(result["latest_close"])
    if latest_price is None or latest_price <= 0:
        return {
            "schema_version": "1.2.0",
            "available": False,
            "policy": "MERGED_POINT_IN_TIME_ZONE_ENGINE",
            "by_timeframe": by_timeframe,
        }
    return recompute_support_resistance(
        by_timeframe,
        entry_reference=float(latest_price),
    )


__all__ = [
    "build_zones_for_frame",
    "extract_support_resistance",
    "merge_support_resistance",
    "recompute_support_resistance",
]
