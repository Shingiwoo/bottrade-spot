from __future__ import annotations

"""Causal TP1 feature freeze for profile-specific exit research.

The snapshot is built only from evidence timestamped at or before the first TP1
hit.  It deliberately separates detection/decision context from TP1 event-time
context so older macro facts cannot masquerade as current BTC/USDT.D evidence.
"""

from datetime import UTC, datetime
import hashlib
import json
import math
import statistics
from typing import Any, Iterable, Mapping

MODEL = "SPOT_V4_TP1_CAUSAL_FEATURE_SNAPSHOT_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"
PRODUCTION_MUTATION = False
STRATEGY_MUTATION = False
READY_MUTATION = False
PAPER_EXECUTION_MUTATION = False
TELEGRAM_MUTATION = False
LIVE_ORDER_CHANGE = False
POLICY_SELECTION_ENABLED = False


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    try:
        parsed = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _iso(value: Any) -> str | None:
    stamp = _ts(value)
    return stamp.isoformat().replace("+00:00", "Z") if stamp is not None else None


def _bar_time(row: Mapping[str, Any]) -> datetime | None:
    return _ts(row.get("open_time") or row.get("timestamp") or row.get("time") or row.get("close_time"))


def _bars_before(rows: Iterable[Mapping[str, Any]], cutoff: datetime) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for raw in rows:
        at = _bar_time(raw)
        if at is None or at > cutoff:
            continue
        op = _float(raw.get("open")); high = _float(raw.get("high")); low = _float(raw.get("low")); close = _float(raw.get("close")); volume = _float(raw.get("volume"))
        if None in (op, high, low, close):
            continue
        result.append({"at": at, "open": op, "high": high, "low": low, "close": close, "volume": volume or 0.0})
    result.sort(key=lambda row: row["at"])
    return result


def _ema(values: list[float], period: int = 13) -> list[float]:
    if not values:
        return []
    alpha = 2.0 / (period + 1.0)
    out = [values[0]]
    for value in values[1:]:
        out.append(alpha * value + (1.0 - alpha) * out[-1])
    return out


def _consecutive_ema_acceptance(rows: list[dict[str, Any]]) -> tuple[int, float | None, float | None]:
    if not rows:
        return 0, None, None
    closes = [float(row["close"]) for row in rows]
    averages = _ema(closes, 13)
    count = 0
    for close, average in zip(reversed(closes), reversed(averages)):
        if close >= average:
            count += 1
        else:
            break
    latest = averages[-1]
    distance = ((closes[-1] / latest) - 1.0) * 100.0 if latest else None
    slope = None
    if len(averages) >= 4 and averages[-4] != 0:
        slope = ((averages[-1] / averages[-4]) - 1.0) * 100.0
    return count, distance, slope


def _path_efficiency(entry: float, tp1: float, rows: list[dict[str, Any]]) -> float | None:
    points = [entry] + [float(row["close"]) for row in rows] + [tp1]
    if len(points) < 2:
        return None
    travelled = sum(abs(b - a) for a, b in zip(points, points[1:]))
    return round(abs(tp1 - entry) / travelled, 8) if travelled > 0 else None


def _volume_features(rows: list[dict[str, Any]]) -> dict[str, Any]:
    volumes = [float(row["volume"]) for row in rows if row["volume"] is not None]
    if len(volumes) < 6:
        return {"available": False, "bar_count": len(volumes)}
    recent3 = statistics.fmean(volumes[-3:])
    baseline_pool = volumes[-23:-3] if len(volumes) >= 23 else volumes[:-3]
    baseline = statistics.median(baseline_pool) if baseline_pool else None
    previous3 = statistics.fmean(volumes[-6:-3])
    return {
        "available": bool(baseline and baseline > 0),
        "bar_count": len(volumes),
        "recent3_vs_prior_median": round(recent3 / baseline, 8) if baseline and baseline > 0 else None,
        "recent3_vs_previous3": round(recent3 / previous3, 8) if previous3 > 0 else None,
        "volume_decay": bool(previous3 > 0 and recent3 < previous3),
    }


def _momentum_features(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if len(rows) < 7:
        return {"available": False, "bar_count": len(rows)}
    closes = [float(row["close"]) for row in rows]
    def ret(a: float, b: float) -> float:
        return ((b / a) - 1.0) * 100.0 if a else 0.0
    recent = ret(closes[-4], closes[-1])
    prior = ret(closes[-7], closes[-4])
    last3 = rows[-3:]
    body = statistics.fmean(abs(row["close"] - row["open"]) / max(row["high"] - row["low"], 1e-18) for row in last3)
    upper = statistics.fmean((row["high"] - max(row["open"], row["close"])) / max(row["high"] - row["low"], 1e-18) for row in last3)
    return {
        "available": True,
        "velocity_recent3_pct": round(recent, 8),
        "velocity_prior3_pct": round(prior, 8),
        "velocity_change_pct_points": round(recent - prior, 8),
        "momentum_decay": bool(recent < prior),
        "mean_body_ratio_last3": round(body, 8),
        "mean_upper_wick_ratio_last3": round(upper, 8),
    }


def _context_timestamp(payload: Mapping[str, Any]) -> datetime | None:
    for field in (
        "observed_at", "snapshot_as_of", "market_cutoff_at", "registered_at",
        "macro_observer_registered_at", "source_observer_registered_at", "sample_at",
    ):
        stamp = _ts(payload.get(field))
        if stamp is not None:
            return stamp
    # Macro context has nested source timestamps; use latest causal source time,
    # never the later file-write/observer registration as market evidence.
    candidates: list[datetime] = []
    for nested, field in (("btc", "btc_closed_bar_cutoff_at"), ("relative_strength", "coin_closed_bar_cutoff_at"), ("usdt_d", "usdt_d_sample_at")):
        child = payload.get(nested)
        if isinstance(child, Mapping):
            stamp = _ts(child.get(field))
            if stamp is not None:
                candidates.append(stamp)
    return max(candidates) if candidates else None


def _causal_context(payload: Any, *, tp1_at: datetime, label: str, errors: list[str]) -> dict[str, Any] | None:
    if not isinstance(payload, Mapping) or not payload:
        return None
    stamp = _context_timestamp(payload)
    if stamp is None:
        errors.append(f"{label}_TIMESTAMP_MISSING")
        return None
    if stamp > tp1_at:
        errors.append(f"{label}_AFTER_TP1")
        return None
    return {"source_at": _iso(stamp), "payload": dict(payload)}


def _sr_features(payload: Mapping[str, Any] | None, tp1_price: float) -> dict[str, Any]:
    sr = payload if isinstance(payload, Mapping) else {}
    nearest = sr.get("nearest_resistance") if isinstance(sr.get("nearest_resistance"), Mapping) else {}
    price = _float(nearest.get("bottom") or nearest.get("base_price") or nearest.get("price") or sr.get("nearest_resistance_price"))
    room = _float(sr.get("nearest_resistance_room_pct"))
    if room is None and price is not None and tp1_price > 0:
        room = (price / tp1_price - 1.0) * 100.0
    return {
        "available": bool(price is not None or room is not None),
        "next_resistance_price": price,
        "next_resistance_tf": nearest.get("timeframe"),
        "remaining_room_pct": round(room, 8) if room is not None else None,
        "room_state": sr.get("room_state"),
    }


def _identity(signal: Mapping[str, Any], identity_context: Mapping[str, Any] | None) -> dict[str, Any]:
    extra = identity_context if isinstance(identity_context, Mapping) else {}
    provenance = signal.get("provenance") if isinstance(signal.get("provenance"), Mapping) else {}
    return {
        "signal_id": signal.get("signal_id"),
        "symbol": signal.get("symbol"),
        "detection_id": signal.get("detection_id") or extra.get("detection_id"),
        "generation_id": signal.get("generation_id") or extra.get("generation_id"),
        "lane": extra.get("lane") or signal.get("lane") or provenance.get("lane"),
        "strategy_id": signal.get("strategy_id") or extra.get("strategy_id"),
        "strategy_family": extra.get("strategy_family"),
        "entry_type": extra.get("entry_type") or signal.get("entry_type") or provenance.get("entry_type"),
        "rise_profile": extra.get("rise_profile"),
        "rise_profile_confidence": extra.get("rise_profile_confidence"),
        "target_count": signal.get("target_count"),
    }


def build_tp1_causal_snapshot(
    *,
    signal: Mapping[str, Any],
    bars_1m: Iterable[Mapping[str, Any]],
    bars_5m: Iterable[Mapping[str, Any]] = (),
    bars_15m: Iterable[Mapping[str, Any]] = (),
    structure_provenance: Mapping[str, Any] | None = None,
    identity_context: Mapping[str, Any] | None = None,
    decision_context: Mapping[str, Any] | None = None,
    tp1_event_context: Mapping[str, Any] | None = None,
    support_resistance_at_tp1: Mapping[str, Any] | None = None,
    snapshot_mode: str = "CAUSAL_RECONSTRUCTION",
) -> dict[str, Any]:
    first_hit = signal.get("first_hit_at") if isinstance(signal.get("first_hit_at"), Mapping) else {}
    tp1_at = _ts(first_hit.get("TP1") or signal.get("tp1_at"))
    fill_at = _ts(signal.get("fill_at"))
    entry = _float(signal.get("fill_price") or signal.get("entry_reference"))
    invalid = _float(signal.get("invalid_below"))
    targets = signal.get("targets") if isinstance(signal.get("targets"), list) else []
    tp1 = _float((targets[0] or {}).get("price")) if targets and isinstance(targets[0], Mapping) else None
    if tp1_at is None:
        raise ValueError("TP1_TIMESTAMP_REQUIRED")
    if fill_at is None or fill_at >= tp1_at:
        raise ValueError("FILL_BEFORE_TP1_REQUIRED")
    if None in (entry, invalid, tp1) or not (0 < float(invalid) < float(entry) < float(tp1)):
        raise ValueError("FROZEN_GEOMETRY_INVALID")

    errors: list[str] = []
    one_all = _bars_before(bars_1m, tp1_at)
    one_pre = [row for row in one_all if fill_at < row["at"] < tp1_at]
    five = _bars_before(bars_5m, tp1_at)
    fifteen = _bars_before(bars_15m, tp1_at)

    risk = float(entry) - float(invalid)
    pre_high = max((row["high"] for row in one_pre), default=float(entry))
    pre_low = min((row["low"] for row in one_pre), default=float(entry))
    mfe_pct = (pre_high / float(entry) - 1.0) * 100.0
    mae_pct = (pre_low / float(entry) - 1.0) * 100.0
    mfe_r = (pre_high - float(entry)) / risk if risk > 0 else None
    mae_r = (float(entry) - pre_low) / risk if risk > 0 else None
    time_to_tp1 = (tp1_at - fill_at).total_seconds() / 60.0

    ema5_count, ema5_dist, ema5_slope = _consecutive_ema_acceptance(five)
    ema15_count, ema15_dist, ema15_slope = _consecutive_ema_acceptance(fifteen)
    volume = _volume_features(five or one_pre)
    momentum = _momentum_features(five or one_pre)

    structure = None
    if isinstance(structure_provenance, Mapping):
        structure_decision = _ts(structure_provenance.get("decision_at"))
        if structure_decision is None:
            errors.append("STRUCTURE_PROVENANCE_TIMESTAMP_MISSING")
        elif structure_decision > tp1_at:
            errors.append("STRUCTURE_PROVENANCE_AFTER_TP1")
        else:
            # The structure block is already point-in-time serialized. Preserve
            # it unchanged; do not recalculate CHoCH/BOS in this layer.
            structure = dict(structure_provenance)

    decision_ctx = _causal_context(decision_context, tp1_at=tp1_at, label="DECISION_CONTEXT", errors=errors)
    tp1_ctx = _causal_context(tp1_event_context, tp1_at=tp1_at, label="TP1_EVENT_CONTEXT", errors=errors)

    sr = _sr_features(support_resistance_at_tp1, float(tp1))
    identity = _identity(signal, identity_context)

    missing_groups: list[str] = []
    if not identity.get("lane"): missing_groups.append("LANE")
    if not identity.get("strategy_id"): missing_groups.append("STRATEGY")
    if not identity.get("entry_type"): missing_groups.append("ENTRY_TYPE")
    if not identity.get("rise_profile"): missing_groups.append("RISE_PROFILE")
    if structure is None: missing_groups.append("STRUCTURE_PROVENANCE")
    if not volume.get("available"): missing_groups.append("VOLUME_PERSISTENCE")
    if not five: missing_groups.append("EMA_5M")
    if not fifteen: missing_groups.append("EMA_15M")
    if decision_ctx is None: missing_groups.append("DECISION_CONTEXT")
    if tp1_ctx is None: missing_groups.append("TP1_EVENT_CONTEXT")
    if not sr.get("available"): missing_groups.append("REMAINING_ROOM")

    future_leakage = any(error.endswith("AFTER_TP1") for error in errors)
    core_complete = bool(one_pre and not future_leakage)
    rich_complete = bool(core_complete and not missing_groups and not errors)

    output: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "production_mutation": PRODUCTION_MUTATION,
        "strategy_mutation": STRATEGY_MUTATION,
        "ready_mutation": READY_MUTATION,
        "paper_execution_mutation": PAPER_EXECUTION_MUTATION,
        "telegram_mutation": TELEGRAM_MUTATION,
        "live_order_change": LIVE_ORDER_CHANGE,
        "policy_selection_enabled": POLICY_SELECTION_ENABLED,
        "snapshot_mode": str(snapshot_mode).upper(),
        "identity": identity,
        "fill_at": _iso(fill_at),
        "tp1_at": _iso(tp1_at),
        "entry_price": float(entry),
        "invalid_below": float(invalid),
        "tp1_price": float(tp1),
        "causal_cutoff_at": _iso(tp1_at),
        "future_bars_used": False,
        "tp1_bar_excluded_from_pre_tp1_extrema": True,
        "path": {
            "time_to_tp1_minutes": round(time_to_tp1, 8),
            "pre_tp1_bar_count_1m": len(one_pre),
            "pre_tp1_mfe_pct": round(mfe_pct, 8),
            "pre_tp1_mae_pct": round(mae_pct, 8),
            "pre_tp1_mfe_r": round(mfe_r, 8) if mfe_r is not None else None,
            "pre_tp1_mae_r": round(mae_r, 8) if mae_r is not None else None,
            "path_efficiency": _path_efficiency(float(entry), float(tp1), one_pre),
        },
        "volume_persistence": volume,
        "ema_acceptance": {
            "5m": {"consecutive_closes_above_ema13": ema5_count, "price_vs_ema13_pct": ema5_dist, "ema13_slope_3bars_pct": ema5_slope},
            "15m": {"consecutive_closes_above_ema13": ema15_count, "price_vs_ema13_pct": ema15_dist, "ema13_slope_3bars_pct": ema15_slope},
        },
        "momentum": momentum,
        "structure_provenance": structure,
        "decision_context": decision_ctx,
        "tp1_event_context": tp1_ctx,
        "remaining_room": sr,
        "core_causal_complete": core_complete,
        "rich_feature_complete": rich_complete,
        "missing_feature_groups": sorted(set(missing_groups)),
        "causal_errors": sorted(set(errors)),
        "future_leakage_detected": future_leakage,
    }
    canonical = json.dumps(output, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    output["snapshot_sha256"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return output


__all__ = [
    "MODEL",
    "build_tp1_causal_snapshot",
]
