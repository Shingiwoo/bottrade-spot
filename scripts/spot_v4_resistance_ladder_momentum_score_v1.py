#!/usr/bin/env python3
from __future__ import annotations

"""Read-only Spot V4 resistance-ladder + pre-decision momentum score forensic.

The source ladder report already established that TARGET4_FIRST and
INVALIDATION_FIRST generations differ in resistance burden and post-acceptance
clearance.  This study asks a stricter question: can a fully point-in-time
feature set available *before* the decision separate those outcomes?

No active gate, room threshold, risk, SMC, anti-chase, paper or live execution
policy is changed.  Future outcome is used only as a post-hoc evaluation label.
"""

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timedelta
import json
import math
from pathlib import Path
from statistics import median
from typing import Any, Mapping, Optional

import pandas as pd

from screener_v33.client import BinancePublicClient
from screener_v33.config import CONFIG
from screener_v33 import support_resistance as snr
from scripts import spot_v4_resistance_ladder_clearance_forensic_v1 as ladder

MODEL = "SPOT_V4_RESISTANCE_LADDER_MOMENTUM_SCORE_V1"
SCHEMA_VERSION = "1.0.0"
SOURCE_MODEL = "SPOT_V4_RESISTANCE_LADDER_CLEARANCE_FORENSIC_V1"
READ_ONLY = True
EXECUTION_EFFECT = "NONE"
PRODUCTION_GATE_CHANGE = "NO"
THRESHOLD_CHANGE = "NO"
ACTIVE_ROOM_MIN_PCT = float(CONFIG.get("SNR_MIN_ROOM_TO_RESISTANCE_PCT", 4.0))
CANONICAL_TIMEFRAMES = ("5m", "15m", "1h", "4h")
CONTEXT_TIMEFRAMES = ("6h", "8h", "12h", "1d", "1w")
PREDECISION_LOOKBACK_MINUTES = 120
CALIBRATION_FRACTION = 0.70
TARGET_PRECISION_PCT = 65.0
MIN_CALIBRATION_SELECTED = 5
MIN_OOS_SELECTED_FOR_SUPPORT = 5
EMA_PERIOD = int(CONFIG.get("EMA_FAST", 13))
EMA_HOLD_BARS = int(CONFIG.get("MAIN_CONTINUATION_HOLD_BARS", 6))
EMA_TOLERANCE_PCT = float(CONFIG.get("MAIN_CONTINUATION_EMA13_TOLERANCE_PCT", 0.35))
ATR_PERIOD = int(CONFIG.get("SNR_ATR_PERIOD", 50))
RESOLVED_STATES = ("TARGET4_FIRST", "INVALIDATION_FIRST")

BURDEN_DENOMINATORS = {
    "raw_zone_count_within_4pct": 10.0,
    "cluster_count_within_4pct": 5.0,
    "overlap_excess_zone_count": 8.0,
    "max_strength": 100.0,
    "htf_zone_count": 6.0,
    "multi_timeframe_cluster_count": 4.0,
}

CAPACITY_COMPONENTS = (
    "pre_zone_clearance_ratio",
    "pre_cluster_clearance_ratio",
    "pre_clearance_velocity_component",
    "ema13_hold_ratio_last6",
    "positive_close_ratio_last6",
    "displacement_3bar_atr_component",
    "displacement_6bar_atr_component",
    "volume_accel_component",
)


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
    try:
        stamp = pd.Timestamp(value)
    except Exception:
        return None
    if stamp.tzinfo is None:
        stamp = stamp.tz_localize("UTC")
    else:
        stamp = stamp.tz_convert("UTC")
    return stamp.to_pydatetime()


def clip01(value: Any) -> float:
    number = fnum(value)
    if number is None:
        return 0.0
    return max(0.0, min(1.0, number))


def _median(values: list[float]) -> Optional[float]:
    finite = [float(value) for value in values if math.isfinite(float(value))]
    return round(float(median(finite)), 6) if finite else None


def load_source(path: Path) -> Mapping[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, Mapping):
        raise RuntimeError("SOURCE_REPORT_INVALID_ROOT")
    if payload.get("model") != SOURCE_MODEL:
        raise RuntimeError(f"SOURCE_MODEL_MISMATCH:{payload.get('model')}!=${SOURCE_MODEL}")
    summary = amap(payload.get("summary"))
    if int(summary.get("fetch_error_count") or 0) != 0:
        raise RuntimeError("SOURCE_FETCH_ERRORS_PRESENT")
    if int(summary.get("row_error_count") or 0) != 0:
        raise RuntimeError("SOURCE_ROW_ERRORS_PRESENT")
    methodology = amap(payload.get("methodology"))
    if methodology.get("initial_features_are_point_in_time") is not True:
        raise RuntimeError("SOURCE_INITIAL_FEATURES_NOT_POINT_IN_TIME")
    if methodology.get("no_lookahead_for_initial_ladder") is not True:
        raise RuntimeError("SOURCE_INITIAL_LADDER_LOOKAHEAD_CONTRACT_INVALID")
    return payload


def _numeric_frame(frame: pd.DataFrame) -> pd.DataFrame:
    if frame is None or frame.empty:
        return pd.DataFrame()
    work = frame.copy()
    for column in ("open", "high", "low", "close", "volume"):
        if column in work.columns:
            work[column] = pd.to_numeric(work[column], errors="coerce")
    required = [column for column in ("high", "low", "close") if column in work.columns]
    if len(required) < 3:
        return pd.DataFrame()
    work = work.dropna(subset=["high", "low", "close"])
    if "close_time" in work.columns:
        work = work.sort_values("close_time")
    return work.reset_index(drop=True)


def _latest_close(frame: pd.DataFrame) -> Optional[float]:
    work = _numeric_frame(frame)
    if work.empty:
        return None
    return fnum(work["close"].iloc[-1])


def _consecutive_true_from_end(values: list[bool]) -> int:
    count = 0
    for value in reversed(values):
        if not value:
            break
        count += 1
    return count


def momentum_features(frame: pd.DataFrame) -> dict[str, Any]:
    work = _numeric_frame(frame)
    if len(work) < max(EMA_PERIOD + 2, 20):
        return {
            "available": False,
            "reason": f"INSUFFICIENT_5M_BARS:{len(work)}",
        }

    close = work["close"].astype(float)
    ema13 = close.ewm(span=EMA_PERIOD, adjust=False).mean()
    atr_series = snr._atr(work, ATR_PERIOD)
    atr = fnum(atr_series.iloc[-1]) if len(atr_series) else None
    latest_close = fnum(close.iloc[-1])
    latest_ema = fnum(ema13.iloc[-1])
    if latest_close is None or latest_ema is None or atr is None or atr <= 0:
        return {"available": False, "reason": "EMA_OR_ATR_UNAVAILABLE"}

    hold_n = min(EMA_HOLD_BARS, len(work))
    hold_close = close.tail(hold_n).tolist()
    hold_ema = ema13.tail(hold_n).tolist()
    tolerance = EMA_TOLERANCE_PCT / 100.0
    hold_flags = [
        float(c) + 1e-15 >= float(e) * (1.0 - tolerance)
        for c, e in zip(hold_close, hold_ema)
    ]
    hold_ratio = sum(hold_flags) / max(1, len(hold_flags))
    consecutive_hold = _consecutive_true_from_end(hold_flags)

    diffs = close.diff().tail(hold_n)
    valid_diffs = [fnum(value) for value in diffs.tolist()]
    valid_diffs = [value for value in valid_diffs if value is not None]
    positive_close_ratio = (
        sum(value > 0 for value in valid_diffs) / len(valid_diffs)
        if valid_diffs else 0.0
    )

    def displacement_atr(intervals: int) -> Optional[float]:
        if len(close) <= intervals:
            return None
        prior = fnum(close.iloc[-(intervals + 1)])
        if prior is None:
            return None
        return (latest_close - prior) / atr

    displacement_3 = displacement_atr(3)
    displacement_6 = displacement_atr(6)
    close_vs_ema_pct = (latest_close / latest_ema - 1.0) * 100.0

    volume_accel = None
    if "volume" in work.columns and len(work) >= 10:
        volume = pd.to_numeric(work["volume"], errors="coerce")
        current_volume = fnum(volume.iloc[-1])
        baseline_values = [
            fnum(value) for value in volume.iloc[-9:-1].tolist()
        ]
        baseline_values = [value for value in baseline_values if value is not None and value >= 0]
        baseline = float(median(baseline_values)) if baseline_values else None
        if current_volume is not None and baseline is not None and baseline > 0:
            volume_accel = current_volume / baseline

    return {
        "available": True,
        "latest_close": latest_close,
        "ema13": latest_ema,
        "atr": atr,
        "close_vs_ema13_pct": round(close_vs_ema_pct, 6),
        "ema13_hold_bars_evaluated": hold_n,
        "ema13_hold_count_last6": int(sum(hold_flags)),
        "ema13_consecutive_hold_bars": int(consecutive_hold),
        "ema13_hold_ratio_last6": round(float(hold_ratio), 6),
        "positive_close_ratio_last6": round(float(positive_close_ratio), 6),
        "displacement_3bar_atr": round(displacement_3, 6) if displacement_3 is not None else None,
        "displacement_6bar_atr": round(displacement_6, 6) if displacement_6 is not None else None,
        "volume_accel_vs_prior8_median": round(volume_accel, 6) if volume_accel is not None else None,
        "closed_candle_only": True,
    }


def predecision_clearance(
    client: BinancePublicClient,
    *,
    symbol: str,
    accepted_at: datetime,
    decision_frames: Mapping[str, pd.DataFrame],
    lookback_minutes: int,
) -> dict[str, Any]:
    lookback_at = accepted_at - timedelta(minutes=int(lookback_minutes))
    snapshot, frames, errors = ladder.fetch_snapshot(
        client,
        symbol=symbol,
        at=lookback_at,
        timeframes=CANONICAL_TIMEFRAMES,
    )
    lookback_reference = _latest_close(frames.get("5m", pd.DataFrame()))
    if lookback_reference is None or lookback_reference <= 0:
        return {
            "available": False,
            "reason": "LOOKBACK_REFERENCE_MISSING",
            "lookback_at": lookback_at.isoformat(),
            "fetch_errors": errors,
        }

    zones = ladder.active_resistance_zones_within_band(
        snapshot,
        entry_reference=lookback_reference,
    )
    clusters = ladder.cluster_resistance_zones(
        zones,
        entry_reference=lookback_reference,
    )
    clearance = ladder.replay_initial_ladder_clearance(
        zones,
        clusters,
        dict(decision_frames),
        accepted_at=lookback_at,
        end_at=accepted_at,
    )

    zone_count = len(zones)
    cluster_count = len(clusters)
    zone_ratio = fnum(clearance.get("zone_clearance_ratio"))
    cluster_ratio = fnum(clearance.get("cluster_clearance_ratio"))
    velocity = fnum(clearance.get("clearance_velocity_zones_per_hour"))

    if zone_count == 0:
        zone_ratio = 1.0
    if cluster_count == 0:
        cluster_ratio = 1.0
    if velocity is None:
        velocity = 0.0

    return {
        "available": len(errors) == 0,
        "lookback_minutes": int(lookback_minutes),
        "lookback_at": lookback_at.isoformat(),
        "accepted_at": accepted_at.isoformat(),
        "lookback_reference": round(float(lookback_reference), 12),
        "initial_zone_count": zone_count,
        "initial_cluster_count": cluster_count,
        "broken_zone_count": int(clearance.get("broken_zone_count") or 0),
        "cleared_cluster_count": int(clearance.get("cleared_cluster_count") or 0),
        "zone_clearance_ratio": round(float(zone_ratio or 0.0), 6),
        "cluster_clearance_ratio": round(float(cluster_ratio or 0.0), 6),
        "clearance_velocity_zones_per_hour": round(float(velocity), 6),
        "first_break_at": clearance.get("first_break_at"),
        "last_break_at": clearance.get("last_break_at"),
        "fetch_errors": errors,
        "uses_only_data_at_or_before_acceptance": True,
        "closed_candle_only": True,
    }


def burden_components(features: Mapping[str, Any]) -> dict[str, float]:
    output: dict[str, float] = {}
    for key, denominator in BURDEN_DENOMINATORS.items():
        value = fnum(features.get(key))
        if value is None:
            value = 0.0
        output[key] = round(clip01(value / denominator), 6)
    return output


def capacity_components(
    clearance: Mapping[str, Any],
    momentum: Mapping[str, Any],
) -> dict[str, float]:
    zone_ratio = clip01(clearance.get("zone_clearance_ratio"))
    cluster_ratio = clip01(clearance.get("cluster_clearance_ratio"))
    velocity = max(0.0, fnum(clearance.get("clearance_velocity_zones_per_hour")) or 0.0)
    hold_ratio = clip01(momentum.get("ema13_hold_ratio_last6"))
    positive_ratio = clip01(momentum.get("positive_close_ratio_last6"))
    displacement_3 = max(0.0, fnum(momentum.get("displacement_3bar_atr")) or 0.0)
    displacement_6 = max(0.0, fnum(momentum.get("displacement_6bar_atr")) or 0.0)
    volume_accel = fnum(momentum.get("volume_accel_vs_prior8_median"))
    if volume_accel is None:
        volume_component = 0.0
    else:
        volume_component = clip01((volume_accel - 0.8) / 1.2)

    return {
        "pre_zone_clearance_ratio": round(zone_ratio, 6),
        "pre_cluster_clearance_ratio": round(cluster_ratio, 6),
        "pre_clearance_velocity_component": round(clip01(velocity / 2.0), 6),
        "ema13_hold_ratio_last6": round(hold_ratio, 6),
        "positive_close_ratio_last6": round(positive_ratio, 6),
        "displacement_3bar_atr_component": round(clip01(displacement_3 / 2.0), 6),
        "displacement_6bar_atr_component": round(clip01(displacement_6 / 3.0), 6),
        "volume_accel_component": round(volume_component, 6),
    }


def score_components(
    burden: Mapping[str, float],
    capacity: Mapping[str, float],
) -> dict[str, float]:
    burden_values = [float(value) for value in burden.values()]
    capacity_values = [float(capacity[key]) for key in CAPACITY_COMPONENTS]
    burden_index = sum(burden_values) / len(burden_values)
    capacity_index = sum(capacity_values) / len(capacity_values)
    net_edge = capacity_index - burden_index
    score = max(0.0, min(100.0, 50.0 + 50.0 * net_edge))
    return {
        "resistance_burden_index": round(burden_index, 6),
        "predecision_clearance_capacity_index": round(capacity_index, 6),
        "capacity_minus_burden": round(net_edge, 6),
        "ladder_momentum_score": round(score, 6),
    }


def build_feature_row(
    client: BinancePublicClient,
    source_row: Mapping[str, Any],
    *,
    lookback_minutes: int,
) -> dict[str, Any]:
    accepted_at = ts(source_row.get("accepted_at"))
    symbol = str(source_row.get("symbol") or "")
    if accepted_at is None:
        return {
            "symbol": symbol,
            "generation_number": source_row.get("generation_number"),
            "error": "ACCEPTED_AT_MISSING",
        }

    decision_results, decision_frames, errors = ladder.fetch_snapshot(
        client,
        symbol=symbol,
        at=accepted_at,
        timeframes=CANONICAL_TIMEFRAMES,
    )
    del decision_results

    momentum = momentum_features(decision_frames.get("5m", pd.DataFrame()))
    clearance = predecision_clearance(
        client,
        symbol=symbol,
        accepted_at=accepted_at,
        decision_frames=decision_frames,
        lookback_minutes=lookback_minutes,
    )
    errors.extend(alist(clearance.get("fetch_errors")))

    if momentum.get("available") is not True:
        return {
            "symbol": symbol,
            "cohort": source_row.get("cohort"),
            "generation_number": source_row.get("generation_number"),
            "accepted_at": accepted_at.isoformat(),
            "error": f"MOMENTUM_UNAVAILABLE:{momentum.get('reason')}",
            "fetch_errors": errors,
        }
    if clearance.get("available") is not True:
        return {
            "symbol": symbol,
            "cohort": source_row.get("cohort"),
            "generation_number": source_row.get("generation_number"),
            "accepted_at": accepted_at.isoformat(),
            "error": f"PREDECISION_CLEARANCE_UNAVAILABLE:{clearance.get('reason')}",
            "fetch_errors": errors,
        }

    initial_features = amap(source_row.get("initial_ladder_features"))
    burden = burden_components(initial_features)
    capacity = capacity_components(clearance, momentum)
    score = score_components(burden, capacity)
    outcome_state = str(amap(source_row.get("outcome_proxy")).get("state") or "UNKNOWN")

    context = amap(source_row.get("context_at_acceptance"))
    context_diag = {
        timeframe: {
            "state": amap(context.get(timeframe)).get("state"),
            "room_pct": fnum(amap(context.get(timeframe)).get("room_pct")),
            "within_4pct": bool(amap(context.get(timeframe)).get("within_4pct")),
            "gate_effect": "NONE",
        }
        for timeframe in CONTEXT_TIMEFRAMES
    }

    return {
        "symbol": symbol,
        "cohort": source_row.get("cohort"),
        "observation_id": source_row.get("observation_id"),
        "generation_number": source_row.get("generation_number"),
        "accepted_at": accepted_at.isoformat(),
        "entry_reference": fnum(source_row.get("entry_reference")),
        "outcome_state": outcome_state,
        "binary_outcome_resolved": outcome_state in RESOLVED_STATES,
        "target4_label": 1 if outcome_state == "TARGET4_FIRST" else 0 if outcome_state == "INVALIDATION_FIRST" else None,
        "source_outcome_proxy_canonical_tp1": bool(source_row.get("outcome_proxy_canonical_tp1")),
        "initial_ladder_features": dict(initial_features),
        "burden_components": burden,
        "predecision_clearance": clearance,
        "momentum_features": momentum,
        "capacity_components": capacity,
        "score_components": score,
        "context_diagnostic": context_diag,
        "fetch_errors": errors,
        "error": None,
        "feature_timestamp": accepted_at.isoformat(),
        "features_use_future_outcome": False,
        "future_outcome_used_only_as_label": True,
        "closed_candle_only": True,
    }


def assign_per_symbol_chronological_split(
    rows: list[dict[str, Any]],
    *,
    calibration_fraction: float,
) -> dict[str, Any]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        if row.get("error") or row.get("binary_outcome_resolved") is not True:
            row["evaluation_split"] = "UNRESOLVED_OR_ERROR"
            continue
        grouped[str(row.get("symbol") or "")].append(row)

    split_meta: dict[str, Any] = {}
    for symbol, items in grouped.items():
        items.sort(key=lambda row: str(row.get("accepted_at") or ""))
        count = len(items)
        if count <= 1:
            calibration_count = count
        else:
            calibration_count = int(math.ceil(count * float(calibration_fraction)))
            calibration_count = max(1, min(count - 1, calibration_count))
        for index, row in enumerate(items):
            row["evaluation_split"] = "CALIBRATION" if index < calibration_count else "OOS"
        split_meta[symbol] = {
            "resolved_count": count,
            "calibration_count": calibration_count,
            "oos_count": count - calibration_count,
            "calibration_last_at": items[calibration_count - 1].get("accepted_at") if calibration_count else None,
            "oos_first_at": items[calibration_count].get("accepted_at") if calibration_count < count else None,
        }
    return split_meta


def auc_pairwise(rows: list[Mapping[str, Any]], score_key: str) -> Optional[float]:
    winners = [
        fnum(amap(row.get("score_components")).get(score_key))
        for row in rows
        if row.get("target4_label") == 1
    ]
    losers = [
        fnum(amap(row.get("score_components")).get(score_key))
        for row in rows
        if row.get("target4_label") == 0
    ]
    winners = [value for value in winners if value is not None]
    losers = [value for value in losers if value is not None]
    if not winners or not losers:
        return None
    wins = 0.0
    total = 0
    for winner in winners:
        for loser in losers:
            total += 1
            if winner > loser:
                wins += 1.0
            elif winner == loser:
                wins += 0.5
    return round(wins / total, 6) if total else None


def auc_direct(rows: list[Mapping[str, Any]], value_path: tuple[str, str], *, higher_is_better: bool) -> Optional[float]:
    section, key = value_path
    values: list[dict[str, Any]] = []
    for row in rows:
        label = row.get("target4_label")
        value = fnum(amap(row.get(section)).get(key))
        if label in (0, 1) and value is not None:
            values.append({"label": label, "value": value})
    winners = [item["value"] for item in values if item["label"] == 1]
    losers = [item["value"] for item in values if item["label"] == 0]
    if not winners or not losers:
        return None
    wins = 0.0
    total = 0
    for winner in winners:
        for loser in losers:
            total += 1
            if (winner > loser and higher_is_better) or (winner < loser and not higher_is_better):
                wins += 1.0
            elif winner == loser:
                wins += 0.5
    return round(wins / total, 6) if total else None


def binary_metrics(rows: list[Mapping[str, Any]], *, threshold: Optional[float] = None) -> dict[str, Any]:
    resolved = [row for row in rows if row.get("target4_label") in (0, 1)]
    positives = sum(int(row.get("target4_label") or 0) for row in resolved)
    if threshold is None:
        selected = list(resolved)
    else:
        selected = [
            row for row in resolved
            if (fnum(amap(row.get("score_components")).get("ladder_momentum_score")) or -1.0) >= threshold
        ]
    tp = sum(row.get("target4_label") == 1 for row in selected)
    fp = sum(row.get("target4_label") == 0 for row in selected)
    precision = tp / len(selected) if selected else None
    recall = tp / positives if positives else None
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision is not None and recall is not None and precision + recall > 0
        else None
    )
    return {
        "resolved_count": len(resolved),
        "target4_count": positives,
        "invalidation_count": len(resolved) - positives,
        "selected_count": len(selected),
        "selected_target4_count": tp,
        "selected_invalidation_count": fp,
        "precision_pct": round(precision * 100.0, 3) if precision is not None else None,
        "recall_pct": round(recall * 100.0, 3) if recall is not None else None,
        "f1": round(f1, 6) if f1 is not None else None,
    }


def calibrate_threshold(rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    resolved = [row for row in rows if row.get("target4_label") in (0, 1)]
    thresholds = sorted({
        float(amap(row.get("score_components")).get("ladder_momentum_score"))
        for row in resolved
        if fnum(amap(row.get("score_components")).get("ladder_momentum_score")) is not None
    })
    min_selected = max(MIN_CALIBRATION_SELECTED, int(math.ceil(len(resolved) * 0.15)))
    candidates: list[dict[str, Any]] = []
    for threshold in thresholds:
        metrics = binary_metrics(resolved, threshold=threshold)
        if int(metrics.get("selected_count") or 0) < min_selected:
            continue
        candidates.append({"threshold": threshold, **metrics})

    if not candidates:
        return {
            "available": False,
            "reason": "NO_THRESHOLD_WITH_MIN_SELECTED",
            "minimum_selected": min_selected,
        }

    target = [
        item for item in candidates
        if (fnum(item.get("precision_pct")) or 0.0) + 1e-9 >= TARGET_PRECISION_PCT
    ]
    if target:
        chosen = max(
            target,
            key=lambda item: (
                fnum(item.get("recall_pct")) or -1.0,
                fnum(item.get("precision_pct")) or -1.0,
                int(item.get("selected_count") or 0),
                -float(item["threshold"]),
            ),
        )
        basis = "MAX_RECALL_SUBJECT_TO_CALIBRATION_PRECISION_GE_65"
    else:
        chosen = max(
            candidates,
            key=lambda item: (
                fnum(item.get("f1")) or -1.0,
                fnum(item.get("precision_pct")) or -1.0,
                fnum(item.get("recall_pct")) or -1.0,
                int(item.get("selected_count") or 0),
            ),
        )
        basis = "FALLBACK_MAX_F1_NO_CALIBRATION_THRESHOLD_REACHED_65"

    return {
        "available": True,
        "selection_basis": basis,
        "target_precision_pct": TARGET_PRECISION_PCT,
        "minimum_selected": min_selected,
        "threshold": round(float(chosen["threshold"]), 6),
        "calibration_metrics": {key: value for key, value in chosen.items() if key != "threshold"},
        "candidate_threshold_count": len(candidates),
        "oos_data_used_for_threshold_selection": False,
    }


def score_bins(rows: list[Mapping[str, Any]]) -> list[dict[str, Any]]:
    bins = [(0.0, 20.0), (20.0, 40.0), (40.0, 60.0), (60.0, 80.0), (80.0, 100.000001)]
    output: list[dict[str, Any]] = []
    for lower, upper in bins:
        selected = []
        for row in rows:
            if row.get("target4_label") not in (0, 1):
                continue
            score = fnum(amap(row.get("score_components")).get("ladder_momentum_score"))
            if score is not None and lower <= score < upper:
                selected.append(row)
        target4 = sum(row.get("target4_label") == 1 for row in selected)
        output.append({
            "score_min_inclusive": lower,
            "score_max_exclusive": upper,
            "count": len(selected),
            "target4_count": target4,
            "invalidation_count": len(selected) - target4,
            "target4_rate_pct": round(target4 / len(selected) * 100.0, 3) if selected else None,
        })
    return output


def group_summary(rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    valid = [row for row in rows if not row.get("error")]
    resolved = [row for row in valid if row.get("target4_label") in (0, 1)]

    def values(section: str, key: str) -> list[float]:
        result = []
        for row in valid:
            value = fnum(amap(row.get(section)).get(key))
            if value is not None:
                result.append(value)
        return result

    outcomes = Counter(str(row.get("outcome_state") or "UNKNOWN") for row in valid)
    return {
        "generation_count": len(valid),
        "resolved_count": len(resolved),
        "symbol_count": len({str(row.get("symbol") or "") for row in valid}),
        "outcomes": dict(outcomes),
        "median_burden_index": _median(values("score_components", "resistance_burden_index")),
        "median_capacity_index": _median(values("score_components", "predecision_clearance_capacity_index")),
        "median_capacity_minus_burden": _median(values("score_components", "capacity_minus_burden")),
        "median_ladder_momentum_score": _median(values("score_components", "ladder_momentum_score")),
        "median_pre_zone_clearance_ratio": _median(values("predecision_clearance", "zone_clearance_ratio")),
        "median_pre_cluster_clearance_ratio": _median(values("predecision_clearance", "cluster_clearance_ratio")),
        "median_pre_clearance_velocity": _median(values("predecision_clearance", "clearance_velocity_zones_per_hour")),
        "median_ema13_hold_ratio": _median(values("momentum_features", "ema13_hold_ratio_last6")),
        "median_displacement_3bar_atr": _median(values("momentum_features", "displacement_3bar_atr")),
        "median_displacement_6bar_atr": _median(values("momentum_features", "displacement_6bar_atr")),
        "median_volume_accel": _median(values("momentum_features", "volume_accel_vs_prior8_median")),
    }


def build_report(
    source: Mapping[str, Any],
    *,
    lookback_minutes: int,
    calibration_fraction: float,
) -> dict[str, Any]:
    client = BinancePublicClient()
    rows: list[dict[str, Any]] = []
    for source_row in alist(source.get("rows")):
        if not isinstance(source_row, Mapping):
            continue
        rows.append(
            build_feature_row(
                client,
                source_row,
                lookback_minutes=lookback_minutes,
            )
        )

    split_meta = assign_per_symbol_chronological_split(
        rows,
        calibration_fraction=calibration_fraction,
    )
    calibration = [row for row in rows if row.get("evaluation_split") == "CALIBRATION"]
    oos = [row for row in rows if row.get("evaluation_split") == "OOS"]
    resolved_all = [row for row in rows if row.get("target4_label") in (0, 1)]

    calibration_threshold = calibrate_threshold(calibration)
    threshold = fnum(calibration_threshold.get("threshold")) if calibration_threshold.get("available") else None
    calibration_selected = binary_metrics(calibration, threshold=threshold) if threshold is not None else None
    oos_selected = binary_metrics(oos, threshold=threshold) if threshold is not None else None
    overall_selected = binary_metrics(resolved_all, threshold=threshold) if threshold is not None else None

    oos_precision = fnum(amap(oos_selected).get("precision_pct")) if oos_selected else None
    oos_selected_count = int(amap(oos_selected).get("selected_count") or 0) if oos_selected else 0
    if oos_precision is not None and oos_selected_count >= MIN_OOS_SELECTED_FOR_SUPPORT and oos_precision >= 65.0:
        research_decision = "PROMISING_FOR_LARGER_FORWARD_VALIDATION"
    elif oos_precision is not None and oos_selected_count >= MIN_OOS_SELECTED_FOR_SUPPORT and oos_precision >= 60.0:
        research_decision = "PROMISING_BUT_BELOW_65PCT_TARGET"
    elif oos_selected_count < MIN_OOS_SELECTED_FOR_SUPPORT:
        research_decision = "OOS_SAMPLE_TOO_SMALL_FOR_SUPPORT"
    else:
        research_decision = "NOT_SUPPORTED_BY_OOS"

    row_errors = [row for row in rows if row.get("error")]
    fetch_errors = [
        error
        for row in rows
        for error in alist(row.get("fetch_errors"))
    ]

    by_outcome = {
        state: group_summary([row for row in rows if row.get("outcome_state") == state])
        for state in sorted({str(row.get("outcome_state") or "UNKNOWN") for row in rows if not row.get("error")})
    }
    by_cohort = {
        cohort: group_summary([row for row in rows if str(row.get("cohort") or "") == cohort])
        for cohort in sorted({str(row.get("cohort") or "") for row in rows if not row.get("error")})
    }
    by_symbol = {
        symbol: group_summary([row for row in rows if str(row.get("symbol") or "") == symbol])
        for symbol in sorted({str(row.get("symbol") or "") for row in rows if not row.get("error")})
    }

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "read_only": READ_ONLY,
        "execution_effect": EXECUTION_EFFECT,
        "production_gate_change": PRODUCTION_GATE_CHANGE,
        "threshold_change": THRESHOLD_CHANGE,
        "active_room_min_pct": ACTIVE_ROOM_MIN_PCT,
        "source_model": SOURCE_MODEL,
        "methodology": {
            "source_ladder_report_is_pinned_input": True,
            "canonical_timeframes": list(CANONICAL_TIMEFRAMES),
            "context_timeframes": list(CONTEXT_TIMEFRAMES),
            "context_timeframes_gate_effect": "NONE",
            "predecision_lookback_minutes": int(lookback_minutes),
            "predecision_window_ends_at_acceptance": True,
            "predecision_clearance_uses_only_closed_candles": True,
            "momentum_features_use_only_closed_5m_candles": True,
            "ema_period": EMA_PERIOD,
            "ema_hold_bars": EMA_HOLD_BARS,
            "ema_tolerance_pct": EMA_TOLERANCE_PCT,
            "atr_period": ATR_PERIOD,
            "burden_component_weights": "EQUAL_FIXED",
            "capacity_component_weights": "EQUAL_FIXED",
            "burden_denominators_fixed_before_outcome_evaluation": dict(BURDEN_DENOMINATORS),
            "capacity_component_names": list(CAPACITY_COMPONENTS),
            "score_formula": "50+50*(mean(capacity_components)-mean(burden_components)) clipped 0..100",
            "score_weights_trained_on_outcome": False,
            "outcome_used_only_as_posthoc_label": True,
            "outcome_proxy_is_canonical_tp1": False,
            "resolved_states": list(RESOLVED_STATES),
            "per_symbol_chronological_calibration_fraction": float(calibration_fraction),
            "per_symbol_oos_split": True,
            "oos_data_used_for_threshold_selection": False,
            "target_calibration_precision_pct": TARGET_PRECISION_PCT,
            "production_policy_created": False,
            "canonical_ready_created": False,
            "full_ready_claimed": False,
            "active_room_threshold_changed": False,
            "risk_policy_changed": False,
            "smc_policy_changed": False,
            "anti_chase_policy_changed": False,
        },
        "summary": {
            "input_generation_count": len(alist(source.get("rows"))),
            "resolved_feature_generation_count": len(rows) - len(row_errors),
            "binary_resolved_generation_count": len(resolved_all),
            "calibration_generation_count": len(calibration),
            "oos_generation_count": len(oos),
            "row_error_count": len(row_errors),
            "fetch_error_count": len(fetch_errors),
            "baseline_overall": binary_metrics(resolved_all),
            "baseline_calibration": binary_metrics(calibration),
            "baseline_oos": binary_metrics(oos),
            "combined_score_auc_overall": auc_pairwise(resolved_all, "ladder_momentum_score"),
            "combined_score_auc_calibration": auc_pairwise(calibration, "ladder_momentum_score"),
            "combined_score_auc_oos": auc_pairwise(oos, "ladder_momentum_score"),
            "burden_auc_overall": auc_direct(resolved_all, ("score_components", "resistance_burden_index"), higher_is_better=False),
            "burden_auc_oos": auc_direct(oos, ("score_components", "resistance_burden_index"), higher_is_better=False),
            "capacity_auc_overall": auc_direct(resolved_all, ("score_components", "predecision_clearance_capacity_index"), higher_is_better=True),
            "capacity_auc_oos": auc_direct(oos, ("score_components", "predecision_clearance_capacity_index"), higher_is_better=True),
            "calibrated_threshold": calibration_threshold,
            "calibration_selected": calibration_selected,
            "oos_selected": oos_selected,
            "overall_selected": overall_selected,
            "score_bins_overall": score_bins(resolved_all),
            "score_bins_oos": score_bins(oos),
            "research_decision": research_decision,
            "minimum_oos_selected_for_support": MIN_OOS_SELECTED_FOR_SUPPORT,
            "production_change_recommendation": "NO",
            "next_step_if_supported": "LARGER_FORWARD_OR_SHADOW_COUNTERFACTUAL_VALIDATION_ONLY",
            "split_by_symbol": split_meta,
            "by_outcome": by_outcome,
            "by_cohort": by_cohort,
            "by_symbol": by_symbol,
        },
        "rows": rows,
        "row_errors": row_errors,
        "fetch_errors": fetch_errors,
    }


def print_compact(report: Mapping[str, Any]) -> None:
    summary = amap(report.get("summary"))
    print(MODEL)
    print("READ_ONLY=TRUE")
    print("PRODUCTION_GATE_CHANGE=NO")
    print("THRESHOLD_CHANGE=NO")
    print(f"ACTIVE_ROOM_MIN_PCT={report.get('active_room_min_pct')}")
    print(f"INPUT_GENERATION_COUNT={summary.get('input_generation_count')}")
    print(f"RESOLVED_FEATURE_GENERATION_COUNT={summary.get('resolved_feature_generation_count')}")
    print(f"BINARY_RESOLVED_GENERATION_COUNT={summary.get('binary_resolved_generation_count')}")
    print(f"CALIBRATION_GENERATION_COUNT={summary.get('calibration_generation_count')}")
    print(f"OOS_GENERATION_COUNT={summary.get('oos_generation_count')}")
    print(f"ROW_ERROR_COUNT={summary.get('row_error_count')}")
    print(f"FETCH_ERROR_COUNT={summary.get('fetch_error_count')}")
    print("BASELINE_OOS=" + json.dumps(summary.get("baseline_oos"), sort_keys=True))
    print(f"BURDEN_AUC_OOS={summary.get('burden_auc_oos')}")
    print(f"CAPACITY_AUC_OOS={summary.get('capacity_auc_oos')}")
    print(f"COMBINED_SCORE_AUC_OOS={summary.get('combined_score_auc_oos')}")
    print("CALIBRATED_THRESHOLD=" + json.dumps(summary.get("calibrated_threshold"), sort_keys=True))
    print("OOS_SELECTED=" + json.dumps(summary.get("oos_selected"), sort_keys=True))
    print(f"RESEARCH_DECISION={summary.get('research_decision')}")
    for state, item in amap(summary.get("by_outcome")).items():
        print("OUTCOME_GROUP=" + json.dumps({"state": state, **amap(item)}, sort_keys=True))


def main() -> int:
    parser = argparse.ArgumentParser(description="Spot V4 resistance ladder + predecision momentum score forensic")
    parser.add_argument("--ladder-report", type=Path, required=True)
    parser.add_argument("--json-out", type=Path, required=True)
    parser.add_argument("--lookback-minutes", type=int, default=PREDECISION_LOOKBACK_MINUTES)
    parser.add_argument("--calibration-fraction", type=float, default=CALIBRATION_FRACTION)
    args = parser.parse_args()

    if args.lookback_minutes < 30 or args.lookback_minutes > 720:
        raise SystemExit("LOOKBACK_MINUTES_OUT_OF_RANGE")
    if not (0.50 <= args.calibration_fraction <= 0.90):
        raise SystemExit("CALIBRATION_FRACTION_OUT_OF_RANGE")

    source = load_source(args.ladder_report)
    report = build_report(
        source,
        lookback_minutes=args.lookback_minutes,
        calibration_fraction=args.calibration_fraction,
    )
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False), encoding="utf-8")
    print(f"FULL_REPORT={args.json_out}")
    print_compact(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
