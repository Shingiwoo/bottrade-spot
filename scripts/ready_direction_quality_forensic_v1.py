#!/usr/bin/env python3
from __future__ import annotations

"""Read-only pre-READY direction-quality forensic for the frozen V4 RC1 cohort.

The audit compares a frozen primary cohort of canonical TP1 winners against
confirmed direction-failure controls. Every feature is computed from immutable
READY snapshots, V4 stage events observed no later than READY, and closed
candles no later than READY. Outcome labels are attached only after feature
extraction and are never used to compute the features.

Nothing here mutates runtime state, creates READY, changes thresholds, or
reconstructs unavailable historical order-book / trade-flow evidence.
"""

import argparse
from collections.abc import Iterable, Mapping
from datetime import UTC, datetime, timedelta
import itertools
import json
import math
from pathlib import Path
import sys
from typing import Any, Optional

import pandas as pd

MODEL = "SPOT_V4_READY_DIRECTION_QUALITY_FORENSIC_V1"
SCHEMA_VERSION = "1.0.1"
EXECUTION_EFFECT = "NONE"
STRATEGY_CHANGE = "NO"
COHORT_RESET = "NO"
LIVE_ORDER_CHANGE = "NO"
PRODUCTION_GATE_CHANGE = "NO"

DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_V1_REPORT = Path("/mnt/spot/ext/replay/spot_v4_entry_timing_forensic_v1.json")
DEFAULT_OUTPUT = Path("/mnt/spot/ext/replay/spot_v4_ready_direction_quality_forensic_v1.json")
DEFAULT_FRAME_LOOKBACK_HOURS = 96.0
TIMEFRAMES = ("5m", "15m", "1h", "4h")
PAGINATED_TIMEFRAMES = frozenset({"1m", "3m", "5m", "15m", "1h"})

WINNER_CLASS = "KEEP_RC1_WINNER_PATH"
DIRECTION_FAILURE_CLASS = "DIRECTION_FAILURE_CANDIDATE"

FROZEN_WINNER_SIGNAL_IDS = frozenset({
    "V4R1-bba752108fd334ef29",
    "V4R1-37346a082d360ee9ba",
    "V4R1-6f3d2061e58de9cf99",
    "V4R1-1f3af301c7e67ea19f",
    "V4R1-f6a27afab64208f244",
    "V4R1-81a92f983c015f61c9",
    "V4R1-36d150d8d21d28330f",
    "V4R1-c4601c91f4a87d8af2",
    "V4R1-64e5fdca0afca5021b",
    "V4R1-9557c4d3e6c48e1228",
})
FROZEN_DIRECTION_FAILURE_SIGNAL_IDS = frozenset({
    "V4R1-8fe18d102229c50384",
    "V4R1-0f19d982f1a3e9ee12",
    "V4R1-7d260158e3a8bb6f0a",
    "V4R1-aaf94e90221e4a0f61",
})


def _ts(value: Any) -> Optional[datetime]:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    try:
        stamp = pd.Timestamp(value)
    except Exception:
        return None
    if pd.isna(stamp):
        return None
    stamp = stamp.tz_localize("UTC") if stamp.tzinfo is None else stamp.tz_convert("UTC")
    return stamp.to_pydatetime()


def _fnum(value: Any) -> Optional[float]:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _list(value: Any) -> list[Any]:
    if isinstance(value, list):
        return value
    if isinstance(value, (tuple, set, frozenset)):
        return list(value)
    return []


def _read_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for line_no, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        text = raw.strip()
        if not text:
            continue
        try:
            payload = json.loads(text)
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"JSONL_INVALID:{path}:{line_no}:{exc}") from exc
        if isinstance(payload, Mapping):
            rows.append(dict(payload))
    return rows


def _classification_name(row: Mapping[str, Any]) -> str:
    classification = row.get("classification")
    if isinstance(classification, Mapping):
        return str(classification.get("classification") or "")
    return str(classification or "")


def load_frozen_map(runtime_root: Path) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for path in sorted((runtime_root / "paper" / "frozen").glob("P4F-*.json")):
        payload = _read_json(path, None)
        if isinstance(payload, Mapping):
            sid = str(payload.get("snapshot_id") or path.stem)
            out[sid] = dict(payload)
    return out


def load_stage_events(runtime_root: Path) -> list[dict[str, Any]]:
    return _read_jsonl(runtime_root / "paper" / "events.jsonl")


def select_primary_cohort(
    report: Mapping[str, Any], *, strict_freeze: bool = True
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    rows = [dict(row) for row in _list(report.get("rows")) if isinstance(row, Mapping)]
    selected = [
        row for row in rows
        if _classification_name(row) in {WINNER_CLASS, DIRECTION_FAILURE_CLASS}
    ]
    winners = {
        str(row.get("signal_id") or "")
        for row in selected
        if _classification_name(row) == WINNER_CLASS
    }
    failures = {
        str(row.get("signal_id") or "")
        for row in selected
        if _classification_name(row) == DIRECTION_FAILURE_CLASS
    }
    mismatch = {
        "winner_missing": sorted(FROZEN_WINNER_SIGNAL_IDS - winners),
        "winner_unexpected": sorted(winners - FROZEN_WINNER_SIGNAL_IDS),
        "direction_failure_missing": sorted(FROZEN_DIRECTION_FAILURE_SIGNAL_IDS - failures),
        "direction_failure_unexpected": sorted(failures - FROZEN_DIRECTION_FAILURE_SIGNAL_IDS),
    }
    exact = not any(mismatch.values())
    if strict_freeze and not exact:
        raise RuntimeError(
            "PRIMARY_COHORT_FREEZE_MISMATCH:" + json.dumps(mismatch, sort_keys=True)
        )
    return selected, {
        "strict_freeze": strict_freeze,
        "exact_match": exact,
        "winner_count": len(winners),
        "direction_failure_count": len(failures),
        "winner_signal_ids": sorted(winners),
        "direction_failure_signal_ids": sorted(failures),
        "mismatch": mismatch,
    }


def _normalized_frame(frame: Any, *, ready_at: Any = None) -> pd.DataFrame:
    if frame is None or getattr(frame, "empty", True):
        return pd.DataFrame()
    data = frame.copy()
    time_col = "close_time" if "close_time" in data.columns else "open_time"
    required = {time_col, "open", "high", "low", "close", "volume"}
    if not required.issubset(data.columns):
        return pd.DataFrame()
    data[time_col] = pd.to_datetime(data[time_col], utc=True, errors="coerce")
    for column in ("open", "high", "low", "close", "volume"):
        data[column] = pd.to_numeric(data[column], errors="coerce")
    data = data.dropna(subset=list(required)).sort_values(time_col).reset_index(drop=True)
    cutoff = _ts(ready_at)
    if cutoff is not None:
        data = data[data[time_col] <= pd.Timestamp(cutoff)].copy().reset_index(drop=True)
    data.attrs["time_col"] = time_col
    return data


def _atr14(data: pd.DataFrame) -> pd.Series:
    prev_close = data["close"].shift(1)
    tr = pd.concat([
        data["high"] - data["low"],
        (data["high"] - prev_close).abs(),
        (data["low"] - prev_close).abs(),
    ], axis=1).max(axis=1)
    return tr.rolling(14, min_periods=14).mean()


def _mean_selected_volume(data: pd.DataFrame, mask: pd.Series) -> Optional[float]:
    values = data.loc[mask, "volume"].dropna()
    return float(values.mean()) if not values.empty else None


def frame_quality_features(frame: Any, *, ready_at: Any) -> dict[str, Any]:
    """Extract closed-candle-only direction features available by READY."""
    data = _normalized_frame(frame, ready_at=ready_at)
    if len(data) < 16:
        return {"available": False, "closed_candle_only": True, "bar_count": len(data)}

    close = data["close"].astype(float)
    ema13 = close.ewm(span=13, min_periods=13, adjust=False).mean()
    atr = _atr14(data)
    idx = len(data) - 1
    row = data.iloc[idx]
    current_close = float(row["close"])
    current_open = float(row["open"])
    current_high = float(row["high"])
    current_low = float(row["low"])
    current_ema = _fnum(ema13.iloc[idx])
    prev_ema = _fnum(ema13.iloc[idx - 1])
    current_atr = _fnum(atr.iloc[idx])
    candle_range = max(0.0, current_high - current_low)
    body = abs(current_close - current_open)
    close_location = (current_close - current_low) / candle_range if candle_range > 0 else None
    body_ratio = body / candle_range if candle_range > 0 else None

    hold = 0
    for pos in range(idx, -1, -1):
        e = _fnum(ema13.iloc[pos])
        c = _fnum(close.iloc[pos])
        if e is None or c is None or c <= e:
            break
        hold += 1

    return_3bar = None
    if len(data) >= 4:
        base = float(close.iloc[-4])
        if base > 0:
            return_3bar = (current_close / base - 1.0) * 100.0

    recent6 = data.iloc[-6:]
    recent12 = data.iloc[-12:]
    recent48 = data.iloc[-48:] if len(data) >= 48 else data
    recent_low = float(recent6["low"].min())
    base_low = float(recent48["low"].min())
    recent_high = float(recent12["high"].max())

    hl_recovery_atr = pullback_span_atr = displacement_atr = range_atr = None
    if current_atr is not None and current_atr > 0:
        hl_recovery_atr = (current_close - recent_low) / current_atr
        pullback_span_atr = (recent_high - recent_low) / current_atr
        displacement_atr = (current_close - current_open) / current_atr
        range_atr = candle_range / current_atr

    ema_distance_pct = None
    if current_ema is not None and current_ema > 0:
        ema_distance_pct = (current_close / current_ema - 1.0) * 100.0
    move_from_base_pct = (current_close / base_low - 1.0) * 100.0 if base_low > 0 else None

    last3 = data.iloc[-3:]
    prev6 = data.iloc[-9:-3] if len(data) >= 9 else pd.DataFrame(columns=data.columns)
    vol_ratio = None
    if not prev6.empty and float(prev6["volume"].mean()) > 0:
        vol_ratio = float(last3["volume"].mean()) / float(prev6["volume"].mean())

    last3_bull = _mean_selected_volume(last3, last3["close"] > last3["open"])
    prev6_bull = _mean_selected_volume(prev6, prev6["close"] > prev6["open"]) if not prev6.empty else None
    bull_reaccel = (
        last3_bull / prev6_bull
        if last3_bull is not None and prev6_bull is not None and prev6_bull > 0
        else None
    )

    last3_opp = _mean_selected_volume(last3, last3["close"] < last3["open"])
    prev6_opp = _mean_selected_volume(prev6, prev6["close"] < prev6["open"]) if not prev6.empty else None
    opposing_contracting = (
        last3_opp < prev6_opp
        if last3_opp is not None and prev6_opp is not None
        else None
    )

    trend_bullish = bool(
        current_ema is not None
        and prev_ema is not None
        and current_close > current_ema
        and current_ema > prev_ema
    )

    flags: list[str] = []
    if current_close <= current_open:
        flags.append("READY_CANDLE_NOT_BULLISH")
    if close_location is not None and close_location < 0.5:
        flags.append("READY_CLOSE_NOT_UPPER_HALF")
    if current_ema is not None and current_close <= current_ema:
        flags.append("CLOSE_NOT_ABOVE_EMA13")
    if current_ema is not None and prev_ema is not None and current_ema <= prev_ema:
        flags.append("EMA13_NOT_RISING")
    if hold < 4:
        flags.append("EMA13_HOLD_LT4")
    if return_3bar is not None and return_3bar <= 0:
        flags.append("THREE_BAR_MOMENTUM_NON_POSITIVE")
    if opposing_contracting is False:
        flags.append("OPPOSING_VOLUME_NOT_CONTRACTING")
    if bull_reaccel is not None and bull_reaccel <= 1.0:
        flags.append("BULL_VOLUME_NOT_REACCELERATING")

    time_col = str(data.attrs.get("time_col") or "close_time")
    last_at = _ts(row[time_col])
    return {
        "available": True,
        "closed_candle_only": True,
        "bar_count": len(data),
        "last_closed_at": last_at.isoformat() if last_at else None,
        "close": round(current_close, 12),
        "bullish_candle": current_close > current_open,
        "body_ratio": round(body_ratio, 6) if body_ratio is not None else None,
        "close_location": round(close_location, 6) if close_location is not None else None,
        "ema13": round(current_ema, 12) if current_ema is not None else None,
        "ema13_rising": bool(
            current_ema is not None and prev_ema is not None and current_ema > prev_ema
        ),
        "ema13_hold_bars": hold,
        "ema13_distance_pct": round(ema_distance_pct, 6) if ema_distance_pct is not None else None,
        "atr14": round(current_atr, 12) if current_atr is not None else None,
        "atr14_pct": round(current_atr / current_close * 100.0, 6)
        if current_atr and current_close > 0 else None,
        "displacement_atr": round(displacement_atr, 6) if displacement_atr is not None else None,
        "range_atr": round(range_atr, 6) if range_atr is not None else None,
        "return_3bar_pct": round(return_3bar, 6) if return_3bar is not None else None,
        "hl_recovery_atr": round(hl_recovery_atr, 6) if hl_recovery_atr is not None else None,
        "pullback_span_atr": round(pullback_span_atr, 6) if pullback_span_atr is not None else None,
        "move_from_lookback_low_pct": round(move_from_base_pct, 6)
        if move_from_base_pct is not None else None,
        "volume_ratio_last3_vs_prev6": round(vol_ratio, 6) if vol_ratio is not None else None,
        "bull_volume_reaccel_ratio": round(bull_reaccel, 6) if bull_reaccel is not None else None,
        "opposing_volume_contracting": opposing_contracting,
        "trend_bullish": trend_bullish,
        "flags": sorted(set(flags)),
    }


def _event_at(event: Mapping[str, Any]) -> Optional[datetime]:
    return _ts(event.get("trigger_at") or event.get("observed_at") or event.get("evaluated_at"))


def _event_generation(event: Mapping[str, Any]) -> str:
    return str(event.get("generation_id") or event.get("spot_v4_generation_id") or "")


def _event_blockers(event: Mapping[str, Any]) -> tuple[str, ...]:
    raw = event.get("blockers") or event.get("safety_blockers") or []
    if isinstance(raw, (list, tuple, set, frozenset)):
        return tuple(str(item) for item in raw if str(item))
    return (str(raw),) if raw else ()


def _structural_signature(event: Mapping[str, Any]) -> tuple[Any, ...]:
    higher_low = event.get("higher_low")
    if isinstance(higher_low, Mapping):
        higher_low = higher_low.get("price") or higher_low.get("low")
    support = event.get("execution_support") or event.get("support")
    if isinstance(support, Mapping):
        support = support.get("price") or support.get("invalid_below") or support.get("state")
    return (
        str(event.get("event") or event.get("structure_event") or event.get("trigger_source") or ""),
        _fnum(event.get("breakout_level")),
        _fnum(higher_low),
        str(support or ""),
        bool(event.get("accepted_retest") or event.get("role_reversal_accepted")),
        bool(event.get("continuation_trigger") or event.get("fresh_continuation_trigger")),
    )


def blocker_transition_features(
    events: Iterable[Mapping[str, Any]],
    *,
    symbol: str,
    generation_id: str,
    ready_at: Any,
    current_blockers: Iterable[Any] = (),
    lookback_hours: float = 4.0,
) -> dict[str, Any]:
    ready = _ts(ready_at)
    if ready is None:
        return {"available": False, "reason": "READY_AT_INVALID", "flags": []}
    lower = ready - timedelta(hours=max(0.25, float(lookback_hours)))
    material: list[dict[str, Any]] = []
    for raw in events:
        if str(raw.get("symbol") or "").upper() != symbol.upper():
            continue
        at = _event_at(raw)
        if at is None or at < lower or at > ready:
            continue
        material.append(dict(raw))
    material.sort(key=lambda item: _event_at(item) or datetime.min.replace(tzinfo=UTC))

    same_generation = [
        row for row in material
        if generation_id and _event_generation(row) == generation_id
    ]
    blocked_rows = [row for row in same_generation if _event_blockers(row)]
    last_blocked = blocked_rows[-1] if blocked_rows else None
    current = tuple(str(item) for item in current_blockers if str(item))
    flags: list[str] = []
    out: dict[str, Any] = {
        "available": bool(material),
        "event_count": len(material),
        "same_generation_event_count": len(same_generation),
        "generation_id": generation_id or None,
        "had_same_generation_blocker": bool(last_blocked),
        "current_blockers": list(current),
        "last_blocked_at": None,
        "last_blockers": [],
        "cleared_blockers": [],
        "fresh_structural_evidence_after_last_block": None,
        "flags": flags,
    }
    if not last_blocked:
        return out

    blocked_at = _event_at(last_blocked)
    blocked = _event_blockers(last_blocked)
    later = [
        row for row in same_generation
        if (_event_at(row) or ready) > (blocked_at or ready)
    ]
    base_signature = _structural_signature(last_blocked)
    fresh_after = any(_structural_signature(row) != base_signature for row in later)
    cleared = tuple(item for item in blocked if item not in current)
    out.update({
        "last_blocked_at": blocked_at.isoformat() if blocked_at else None,
        "last_blockers": list(blocked),
        "cleared_blockers": list(cleared),
        "fresh_structural_evidence_after_last_block": fresh_after,
    })
    if cleared:
        flags.append("SAME_GENERATION_BLOCKER_CLEARED")
    if cleared and not fresh_after:
        flags.append("BLOCKER_CLEARED_WITHOUT_NEW_STRUCTURAL_EVIDENCE")
    return out


def _extract_event_context(row: Mapping[str, Any], frozen: Mapping[str, Any]) -> dict[str, Any]:
    anchor = _map(row.get("structure_anchor"))
    ready_at = _ts(_map(row.get("baseline")).get("ready_at"))
    anchor_at = _ts(anchor.get("trigger_at"))
    age_minutes = (
        (ready_at - anchor_at).total_seconds() / 60.0
        if ready_at is not None and anchor_at is not None else None
    )
    raw_smc = _map(frozen.get("smc")) or _map(frozen.get("smc_confluence"))
    direction = _map(raw_smc.get("ready_direction_gate"))
    return {
        "anchor_state": anchor.get("state"),
        "anchor_at": anchor_at.isoformat() if anchor_at else None,
        "anchor_age_minutes": round(age_minutes, 6) if age_minutes is not None else None,
        "anchor_blockers": list(_list(anchor.get("blockers"))),
        "mode": frozen.get("best_mode") or frozen.get("mode"),
        "trigger_source": frozen.get("trigger_source"),
        "smc_direction_pass": direction.get("passed")
        if "passed" in direction else frozen.get("smc_direction_pass"),
        "smc_event": (
            raw_smc.get("event")
            or raw_smc.get("event_type")
            or raw_smc.get("structure_event")
        ),
        "smc_score": raw_smc.get("score") or frozen.get("smc_score"),
        "historical_microstructure_exact": False,
    }


def _collect_flags(row: Mapping[str, Any]) -> list[str]:
    flags: list[str] = []
    event_context = _map(row.get("event_context"))
    state = str(event_context.get("anchor_state") or "").upper()
    if "BLOCKED" in state:
        flags.append("ANCHOR_STATE_BLOCKED")
    if _list(event_context.get("anchor_blockers")):
        flags.append("ANCHOR_HAS_BLOCKERS")

    transition = _map(row.get("blocker_transition"))
    flags.extend(str(item) for item in _list(transition.get("flags")))

    frames = _map(row.get("frames"))
    for tf in TIMEFRAMES:
        feature = _map(frames.get(tf))
        for item in _list(feature.get("flags")):
            flags.append(f"{tf.upper()}_{item}")
        if tf in {"1h", "4h"} and feature.get("available") and not bool(feature.get("trend_bullish")):
            flags.append(f"HTF_{tf.upper()}_NOT_BULLISH")
    return sorted(set(flags))


def feature_matrix(rows: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    material = [dict(row) for row in rows]
    flags = sorted({flag for row in material for flag in _list(row.get("flags"))})
    winner_total = sum(row.get("label") == WINNER_CLASS for row in material)
    failure_total = sum(row.get("label") == DIRECTION_FAILURE_CLASS for row in material)
    out: list[dict[str, Any]] = []
    for flag in flags:
        winners = sum(
            row.get("label") == WINNER_CLASS and flag in _list(row.get("flags"))
            for row in material
        )
        failures = sum(
            row.get("label") == DIRECTION_FAILURE_CLASS and flag in _list(row.get("flags"))
            for row in material
        )
        out.append({
            "flag": flag,
            "winner_present_count": winners,
            "direction_failure_present_count": failures,
            "winner_total": winner_total,
            "direction_failure_total": failure_total,
        })
    out.sort(
        key=lambda row: (
            -int(row["direction_failure_present_count"]),
            int(row["winner_present_count"]),
            str(row["flag"]),
        )
    )
    return out


def candidate_rule_audit(rows: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Evaluate transparent single/pair flags; never promote them automatically."""
    material = [dict(row) for row in rows]
    winner_total = sum(row.get("label") == WINNER_CLASS for row in material)
    failure_total = sum(row.get("label") == DIRECTION_FAILURE_CLASS for row in material)
    all_flags = sorted({flag for row in material for flag in _list(row.get("flags"))})
    failure_occurrence = {
        flag: sum(
            row.get("label") == DIRECTION_FAILURE_CLASS
            and flag in _list(row.get("flags"))
            for row in material
        )
        for flag in all_flags
    }
    eligible = [flag for flag in all_flags if failure_occurrence.get(flag, 0) >= 2]
    rules: list[tuple[str, ...]] = [(flag,) for flag in eligible]
    rules.extend(tuple(pair) for pair in itertools.combinations(eligible, 2))

    out: list[dict[str, Any]] = []
    for rule in rules:
        def hit(row: Mapping[str, Any]) -> bool:
            row_flags = set(str(item) for item in _list(row.get("flags")))
            return all(item in row_flags for item in rule)

        false_reject = sum(
            row.get("label") == WINNER_CLASS and hit(row) for row in material
        )
        failure_reject = sum(
            row.get("label") == DIRECTION_FAILURE_CLASS and hit(row)
            for row in material
        )
        if failure_reject == 0:
            continue
        out.append({
            "rule": list(rule),
            "rule_type": "SINGLE_FLAG" if len(rule) == 1 else "PAIR_CONJUNCTION",
            "direction_failure_rejected": failure_reject,
            "direction_failure_total": failure_total,
            "winner_false_rejected": false_reject,
            "winner_total": winner_total,
            "zero_winner_false_reject": false_reject == 0,
            "research_only": True,
        })
    out.sort(key=lambda row: (
        0 if row["zero_winner_false_reject"] else 1,
        -int(row["direction_failure_rejected"]),
        int(row["winner_false_rejected"]),
        len(row["rule"]),
        "+".join(row["rule"]),
    ))
    return out


def research_verdict(rules: Iterable[Mapping[str, Any]]) -> str:
    clean = [row for row in rules if bool(row.get("zero_winner_false_reject"))]
    best = max(
        (int(row.get("direction_failure_rejected") or 0) for row in clean),
        default=0,
    )
    if best >= 3:
        return "PROMISING_PRE_READY_DIRECTION_DISCRIMINATOR"
    if best >= 2:
        return "PARTIAL_PRE_READY_DIRECTION_DISCRIMINATOR"
    return "NO_CLEAN_PRE_READY_DIRECTION_DISCRIMINATOR_IN_V1"


def _load_client(git_root: Path):
    root = str(git_root.resolve())
    if root not in sys.path:
        sys.path.insert(0, root)
    from screener_v33.client import BinancePublicClient  # type: ignore
    return BinancePublicClient()


def _fetch_frame(
    client: Any,
    symbol: str,
    timeframe: str,
    start: datetime,
    end: datetime,
) -> pd.DataFrame:
    """Use pagination where the canonical client supports it; 4H is bounded.

    `get_klines_between_paginated()` intentionally supports only 1m/3m/5m/15m/1h.
    A 96h 4H window needs ~24 bars, so the canonical bounded method is complete
    and still passes through `klines_to_frame()`, which excludes non-closed bars.
    """
    if timeframe in PAGINATED_TIMEFRAMES:
        return client.get_klines_between_paginated(
            symbol, timeframe, start, end, max_rows=10000
        )
    return client.get_klines_between(
        symbol, timeframe, start, end, limit=1000
    )


def build_report(
    *,
    git_root: Path,
    runtime_root: Path,
    v1_report_path: Path,
    frame_lookback_hours: float,
    strict_freeze: bool,
) -> dict[str, Any]:
    v1 = _read_json(v1_report_path, None)
    if not isinstance(v1, Mapping):
        raise RuntimeError(f"V1_REPORT_INVALID:{v1_report_path}")
    primary, freeze = select_primary_cohort(v1, strict_freeze=strict_freeze)
    frozen_map = load_frozen_map(runtime_root)
    events = load_stage_events(runtime_root)
    client = _load_client(git_root)

    rows: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    for base_row in primary:
        baseline = _map(base_row.get("baseline"))
        symbol = str(base_row.get("symbol") or "").upper()
        signal_id = str(base_row.get("signal_id") or "")
        snapshot_id = str(base_row.get("snapshot_id") or "")
        generation_id = str(base_row.get("generation_id") or "")
        ready_at = _ts(baseline.get("ready_at"))
        frozen = frozen_map.get(snapshot_id, {})
        if not symbol or ready_at is None or not frozen:
            errors.append({
                "signal_id": signal_id,
                "snapshot_id": snapshot_id,
                "symbol": symbol,
                "error": "IDENTITY_READY_OR_FROZEN_SNAPSHOT_MISSING",
            })
            continue

        start = ready_at - timedelta(hours=max(24.0, frame_lookback_hours))
        try:
            frames_raw = {
                tf: _fetch_frame(client, symbol, tf, start, ready_at)
                for tf in TIMEFRAMES
            }
            frames = {
                tf: frame_quality_features(frames_raw.get(tf), ready_at=ready_at)
                for tf in TIMEFRAMES
            }
            transition = blocker_transition_features(
                events,
                symbol=symbol,
                generation_id=generation_id,
                ready_at=ready_at,
                current_blockers=_list(frozen.get("blockers")),
            )
            event_context = _extract_event_context(base_row, frozen)
            feature_row = {
                "symbol": symbol,
                "signal_id": signal_id,
                "snapshot_id": snapshot_id,
                "generation_id": generation_id,
                "ready_at": ready_at.isoformat(),
                "entry_reference": baseline.get("entry_reference"),
                "invalid_below": baseline.get("invalid_below"),
                "canonical_tp1": baseline.get("canonical_tp1"),
                "event_context": event_context,
                "blocker_transition": transition,
                "frames": frames,
                "feature_provenance": {
                    "frozen_snapshot_only": True,
                    "stage_events_cutoff_at_ready": True,
                    "closed_candles_cutoff_at_ready": True,
                    "outcome_used_to_compute_features": False,
                    "historical_orderbook_tradeflow_reconstructed": False,
                },
            }
            feature_row["flags"] = _collect_flags(feature_row)
            # Attach the future-known outcome label only after all features exist.
            feature_row["label"] = _classification_name(base_row)
            rows.append(feature_row)
        except Exception as exc:
            errors.append({
                "signal_id": signal_id,
                "snapshot_id": snapshot_id,
                "symbol": symbol,
                "error": f"{type(exc).__name__}:{exc}",
            })

    matrix = feature_matrix(rows)
    rules = candidate_rule_audit(rows)
    winner_count = sum(row.get("label") == WINNER_CLASS for row in rows)
    failure_count = sum(row.get("label") == DIRECTION_FAILURE_CLASS for row in rows)
    clean_rules = [row for row in rules if bool(row.get("zero_winner_false_reject"))]
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "generated_at": datetime.now(UTC).isoformat(),
        "read_only": True,
        "execution_effect": EXECUTION_EFFECT,
        "strategy_change": STRATEGY_CHANGE,
        "cohort_reset": COHORT_RESET,
        "live_order_change": LIVE_ORDER_CHANGE,
        "production_gate_change": PRODUCTION_GATE_CHANGE,
        "source_v1_report": str(v1_report_path),
        "runtime_root": str(runtime_root),
        "source_git_root": str(git_root),
        "primary_cohort_freeze": freeze,
        "parameters": {
            "frame_lookback_hours": float(frame_lookback_hours),
            "timeframes": list(TIMEFRAMES),
            "paginated_timeframes": sorted(PAGINATED_TIMEFRAMES),
            "bounded_timeframes": ["4h"],
            "winner_false_reject_discovery_gate": 0,
            "candidate_rules_are_research_only": True,
        },
        "summary": {
            "audited_primary_count": len(rows),
            "winner_count": winner_count,
            "direction_failure_count": failure_count,
            "feature_flag_count": len(matrix),
            "candidate_rule_count": len(rules),
            "zero_winner_false_reject_rule_count": len(clean_rules),
            "best_clean_direction_failure_reject_count": max(
                (int(row.get("direction_failure_rejected") or 0) for row in clean_rules),
                default=0,
            ),
            "research_verdict": research_verdict(rules),
        },
        "feature_matrix": matrix,
        "candidate_rules": rules,
        "rows": rows,
        "errors": errors,
        "frame_or_symbol_error_count": len(errors),
        "safety": {
            "active_rc1_mutated": False,
            "canonical_ready_mutated": False,
            "thresholds_changed": False,
            "candidate_rule_promoted": False,
            "outcome_used_as_feature": False,
            "microstructure_history_invented": False,
        },
    }


def print_compact(report: Mapping[str, Any]) -> None:
    summary = _map(report.get("summary"))
    freeze = _map(report.get("primary_cohort_freeze"))
    print(MODEL)
    print("READ_ONLY=TRUE")
    print(f"PRIMARY_COHORT_EXACT_MATCH={str(bool(freeze.get('exact_match'))).upper()}")
    print(f"WINNER_COUNT={summary.get('winner_count', 0)}")
    print(f"DIRECTION_FAILURE_COUNT={summary.get('direction_failure_count', 0)}")
    print(f"FEATURE_FLAG_COUNT={summary.get('feature_flag_count', 0)}")
    print(f"CANDIDATE_RULE_COUNT={summary.get('candidate_rule_count', 0)}")
    print(
        "ZERO_WINNER_FALSE_REJECT_RULE_COUNT="
        f"{summary.get('zero_winner_false_reject_rule_count', 0)}"
    )
    print(
        "BEST_CLEAN_DIRECTION_FAILURE_REJECT_COUNT="
        f"{summary.get('best_clean_direction_failure_reject_count', 0)}"
    )
    print(f"RESEARCH_VERDICT={summary.get('research_verdict')}")
    print(f"FRAME_OR_SYMBOL_ERROR_COUNT={report.get('frame_or_symbol_error_count', 0)}")
    print("STRATEGY_CHANGE=NO")
    print("COHORT_RESET=NO")
    print("LIVE_ORDER_CHANGE=NO")
    print("PRODUCTION_GATE_CHANGE=NO")
    print()
    print("TOP_ZERO_WINNER_FALSE_REJECT_RULES")
    clean = [
        row for row in _list(report.get("candidate_rules"))
        if isinstance(row, Mapping) and row.get("zero_winner_false_reject")
    ]
    for row in clean[:10]:
        print(
            "RULE=" + "+".join(str(item) for item in _list(row.get("rule")))
            + f" DIR_FAIL_REJECTED={row.get('direction_failure_rejected')}"
            + f" WINNER_FALSE_REJECTED={row.get('winner_false_rejected')}"
        )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Compare pre-READY direction quality for frozen V4 winners vs direction failures"
    )
    parser.add_argument("--git-root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--runtime-root", type=Path, default=DEFAULT_RUNTIME_ROOT)
    parser.add_argument("--v1-report", type=Path, default=DEFAULT_V1_REPORT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--frame-lookback-hours", type=float, default=DEFAULT_FRAME_LOOKBACK_HOURS)
    parser.add_argument("--allow-cohort-drift", action="store_true")
    args = parser.parse_args()

    report = build_report(
        git_root=args.git_root.resolve(),
        runtime_root=args.runtime_root.resolve(),
        v1_report_path=args.v1_report.resolve(),
        frame_lookback_hours=max(24.0, float(args.frame_lookback_hours)),
        strict_freeze=not bool(args.allow_cohort_drift),
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True, default=str) + "\n",
        encoding="utf-8",
    )
    print_compact(report)
    print(f"FULL_REPORT={args.output}")
    return 0 if int(report.get("frame_or_symbol_error_count") or 0) == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
