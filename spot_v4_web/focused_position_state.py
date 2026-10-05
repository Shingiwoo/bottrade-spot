from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import math
from typing import Any, Mapping

MODEL = "SPOT_V4_FOCUSED_POSITION_STATE_SHADOW_V1"
SCHEMA_VERSION = "1.0.0"

STATE_SET = {
    "HOLD_HEALTHY",
    "HOLD_STALLED",
    "CONTINUATION_READY",
    "CONTINUATION_ACTIVE",
    "SECOND_IGNITION_READY",
    "SECOND_IGNITION_ACTIVE",
    "PROFIT_PROTECTION",
    "HOLD_DEGRADED",
    "EXIT_WARNING",
    "INVALID",
    "DATA_STALE",
}

SHADOW_THRESHOLDS = {
    "flow_strong_3bar_return_pct": 0.50,
    "flow_collapse_3bar_return_pct": -1.50,
    "flow_strong_volume_ratio": 1.20,
    "rs_delta_improving_pp": 0.15,
    "rs_delta_deteriorating_pp": -0.15,
    "protect_mfe_pct": 8.0,
    "protect_giveback_pp": 2.0,
    "protect_giveback_fraction_of_mfe": 0.25,
    "vertical_15m_extension_pct": 3.0,
    "vertical_fast_age_hours": 6.0,
    "stalled_min_age_minutes": 60.0,
    "stalled_max_abs_return_pct": 1.0,
    "stalled_max_mfe_pct": 2.0,
}

_INTERVAL_MS = {
    "5m": 5 * 60 * 1000,
    "15m": 15 * 60 * 1000,
    "1h": 60 * 60 * 1000,
}
_SONAR_RANK = {
    "NORMAL": 0,
    "WATCH": 1,
    "BUILDING": 2,
    "ARMED": 3,
    "IGNITION": 4,
    "SECOND_IGNITION": 5,
}


class FocusedPositionStateError(ValueError):
    pass


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _parse_time(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, (int, float)):
        number = float(value)
        if number > 10_000_000_000:
            number /= 1000.0
        try:
            return datetime.fromtimestamp(number, tz=timezone.utc)
        except (ValueError, OSError, OverflowError):
            return None
    raw = str(value).strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(raw)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(timezone.utc)


def _ema(values: list[float], period: int) -> float | None:
    if len(values) < period:
        return None
    alpha = 2.0 / (period + 1.0)
    value = sum(values[:period]) / period
    for item in values[period:]:
        value = item * alpha + value * (1.0 - alpha)
    return value


def _closed_candles(
    envelope: Mapping[str, Any] | None,
    *,
    now: datetime,
) -> list[dict[str, float | int]]:
    if not isinstance(envelope, Mapping) or envelope.get("status") != "FRESH":
        return []
    data = envelope.get("data")
    candles = data.get("candles") if isinstance(data, Mapping) else None
    if not isinstance(candles, list):
        return []
    now_ms = int(now.timestamp() * 1000)
    out = []
    for raw in candles:
        if not isinstance(raw, Mapping):
            continue
        try:
            open_ms = int(raw.get("open_time_ms"))
            close_ms = int(raw.get("close_time_ms"))
        except (TypeError, ValueError):
            continue
        if close_ms > now_ms:
            continue
        open_price = _float(raw.get("open"))
        high = _float(raw.get("high"))
        low = _float(raw.get("low"))
        close = _float(raw.get("close"))
        volume = _float(raw.get("volume"))
        if None in (open_price, high, low, close, volume):
            continue
        if min(open_price, high, low, close) <= 0 or volume < 0:
            continue
        out.append({
            "open_time_ms": open_ms,
            "close_time_ms": close_ms,
            "open": float(open_price),
            "high": float(high),
            "low": float(low),
            "close": float(close),
            "volume": float(volume),
        })
    out.sort(key=lambda row: row["open_time_ms"])
    return out


def _structure_1h(rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    if len(rows) < 21:
        return {
            "state": "UNAVAILABLE",
            "reason": "INSUFFICIENT_1H_BARS",
            "bar_count": len(rows),
        }
    closes = [float(row["close"]) for row in rows]
    ema13 = _ema(closes, 13)
    ema21 = _ema(closes, 21)
    last = rows[-1]
    prior = rows[-2]
    prior_swing_low = min(float(row["low"]) for row in rows[-7:-1])
    broken = bool(
        ema21 is not None
        and float(last["close"]) < ema21
        and float(prior["close"]) < ema21
        and float(last["close"]) < prior_swing_low
    )
    degraded = bool(
        not broken
        and ema13 is not None
        and ema21 is not None
        and (
            float(last["close"]) < ema21
            or (
                float(last["close"]) < ema13
                and float(prior["close"]) < ema13
            )
        )
    )
    healthy = bool(
        not broken
        and not degraded
        and ema13 is not None
        and ema21 is not None
        and float(last["close"]) >= ema13
        and ema13 >= ema21
    )
    state = "BROKEN" if broken else "DEGRADED" if degraded else "HEALTHY" if healthy else "NEUTRAL"
    return {
        "state": state,
        "bar_count": len(rows),
        "last_close": float(last["close"]),
        "ema13": ema13,
        "ema21": ema21,
        "prior_swing_low": prior_swing_low,
        "closed_bar_only": True,
        "canonical_structure_authority": False,
    }


def _structure_15m(rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    if len(rows) < 21:
        return {
            "state": "UNAVAILABLE",
            "reason": "INSUFFICIENT_15M_BARS",
            "bar_count": len(rows),
        }
    closes = [float(row["close"]) for row in rows]
    ema13 = _ema(closes, 13)
    ema21 = _ema(closes, 21)
    previous_ema13 = _ema(closes[:-1], 13)
    previous_ema21 = _ema(closes[:-1], 21)
    last = rows[-1]
    prior = rows[-2]
    last_close = float(last["close"])
    prior_close = float(prior["close"])
    last_low = float(last["low"])

    single_wick_reclaimed = bool(
        ema21 is not None
        and last_low < ema21
        and last_close >= ema21
    )
    reclaimed = bool(
        previous_ema21 is not None
        and ema13 is not None
        and prior_close < previous_ema21
        and last_close >= ema13
    )
    failed_reclaim = bool(
        ema21 is not None
        and previous_ema21 is not None
        and last_close < ema21
        and prior_close < previous_ema21
        and last_close <= prior_close
    )
    broken_pending = bool(
        not failed_reclaim
        and ema21 is not None
        and last_close < ema21
    )
    healthy = bool(
        not failed_reclaim
        and not broken_pending
        and ema13 is not None
        and last_close >= ema13
    )

    if single_wick_reclaimed:
        state = "WICK_RECLAIMED"
    elif reclaimed:
        state = "RECLAIMED"
    elif failed_reclaim:
        state = "FAILED_RECLAIM"
    elif broken_pending:
        state = "BROKEN_PENDING_RECLAIM"
    elif healthy:
        state = "HEALTHY"
    else:
        state = "NEUTRAL"

    return {
        "state": state,
        "bar_count": len(rows),
        "last_close": last_close,
        "last_low": last_low,
        "ema13": ema13,
        "ema21": ema21,
        "previous_ema13": previous_ema13,
        "previous_ema21": previous_ema21,
        "single_wick_reclaimed": single_wick_reclaimed,
        "closed_bar_only": True,
        "canonical_structure_authority": False,
    }


def _immediate_flow_5m(rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    if len(rows) < 13:
        return {
            "state": "UNAVAILABLE",
            "reason": "INSUFFICIENT_5M_BARS",
            "bar_count": len(rows),
        }
    closes = [float(row["close"]) for row in rows]
    ema13 = _ema(closes, 13)
    last_close = closes[-1]
    ret3 = (last_close / closes[-4] - 1.0) * 100.0 if closes[-4] > 0 else None

    recent_volumes = [float(row["volume"]) for row in rows[-3:]]
    previous_volumes = [float(row["volume"]) for row in rows[-9:-3]]
    recent_avg = sum(recent_volumes) / len(recent_volumes)
    prior_avg = sum(previous_volumes) / len(previous_volumes) if previous_volumes else 0.0
    volume_ratio = recent_avg / prior_avg if prior_avg > 0 else None

    strong = bool(
        ret3 is not None
        and ret3 >= SHADOW_THRESHOLDS["flow_strong_3bar_return_pct"]
        and ema13 is not None
        and last_close >= ema13
        and volume_ratio is not None
        and volume_ratio >= SHADOW_THRESHOLDS["flow_strong_volume_ratio"]
    )
    recovering = bool(
        not strong
        and ret3 is not None
        and ret3 > 0
        and ema13 is not None
        and last_close >= ema13
    )
    collapse = bool(
        ret3 is not None
        and ret3 <= SHADOW_THRESHOLDS["flow_collapse_3bar_return_pct"]
        and ema13 is not None
        and last_close < ema13
    )
    weak = bool(
        not collapse
        and ret3 is not None
        and ret3 < 0
        and ema13 is not None
        and last_close < ema13
    )

    state = "STRONG" if strong else "RECOVERING" if recovering else "COLLAPSE" if collapse else "WEAK" if weak else "NEUTRAL"
    return {
        "state": state,
        "bar_count": len(rows),
        "ret_3bar_pct": ret3,
        "volume_ratio_recent3_vs_prior6": volume_ratio,
        "last_close": last_close,
        "ema13": ema13,
        "closed_bar_only": True,
    }


def _market_rs(
    market_reference: Mapping[str, Any] | None,
    historical_fuel: Mapping[str, Any] | None,
) -> dict[str, Any]:
    if not isinstance(market_reference, Mapping) or market_reference.get("status") != "FRESH":
        return {
            "available": False,
            "state_5m": None,
            "state_15m": None,
            "state_1h": None,
            "coin_vs_btc_15m_pp": None,
            "prior_coin_vs_btc_15m_pp": None,
            "delta_15m_pp": None,
            "favorable": False,
            "stable_or_improving": False,
            "deteriorating": False,
            "weak": False,
        }
    current_data = market_reference.get("data")
    current_rs = (
        current_data.get("relative_strength")
        if isinstance(current_data, Mapping)
        and isinstance(current_data.get("relative_strength"), Mapping)
        else {}
    )
    state_5m = str(current_rs.get("state_5m") or "")
    state_15m = str(current_rs.get("state_15m") or "")
    state_1h = str(current_rs.get("state_1h") or "")
    current_pp = _float(current_rs.get("coin_vs_btc_15m_pp"))

    prior_pp = None
    history = (
        historical_fuel.get("data")
        if isinstance(historical_fuel, Mapping)
        and historical_fuel.get("status") == "FRESH"
        else None
    )
    if isinstance(history, list):
        for row in reversed(history):
            if not isinstance(row, Mapping):
                continue
            market = row.get("market_reference")
            rs = market.get("relative_strength") if isinstance(market, Mapping) else None
            if not isinstance(rs, Mapping):
                continue
            value = _float(rs.get("coin_vs_btc_15m_pp"))
            if value is not None:
                prior_pp = value
                break

    delta_pp = (
        current_pp - prior_pp
        if current_pp is not None and prior_pp is not None
        else None
    )
    improving = bool(
        delta_pp is not None
        and delta_pp >= SHADOW_THRESHOLDS["rs_delta_improving_pp"]
    )
    deteriorating = bool(
        delta_pp is not None
        and delta_pp <= SHADOW_THRESHOLDS["rs_delta_deteriorating_pp"]
    )
    favorable = (
        state_15m == "OUTPERFORMING"
        and state_1h == "OUTPERFORMING"
    )
    weak = (
        state_15m in {"UNDERPERFORMING", "WEAKENING"}
        and state_1h in {"UNDERPERFORMING", "WEAKENING"}
    )
    stable_or_improving = improving or (favorable and not deteriorating)
    return {
        "available": True,
        "state_5m": state_5m or None,
        "state_15m": state_15m or None,
        "state_1h": state_1h or None,
        "coin_vs_btc_15m_pp": current_pp,
        "prior_coin_vs_btc_15m_pp": prior_pp,
        "delta_15m_pp": delta_pp,
        "favorable": favorable,
        "stable_or_improving": stable_or_improving,
        "deteriorating": deteriorating,
        "weak": weak,
    }


def _sonar_features(
    sonar: Mapping[str, Any] | None,
    historical_fuel: Mapping[str, Any] | None,
) -> dict[str, Any]:
    if not isinstance(sonar, Mapping) or sonar.get("status") != "FRESH":
        return {
            "available": False,
            "source_status": (sonar or {}).get("status") if isinstance(sonar, Mapping) else "UNAVAILABLE",
            "supportive": False,
            "reacceleration": False,
            "major_mover_candidate": False,
        }
    data = sonar.get("data")
    if not isinstance(data, Mapping):
        return {
            "available": False,
            "source_status": sonar.get("status"),
            "supportive": False,
            "reacceleration": False,
            "major_mover_candidate": False,
        }
    current_state = str(data.get("sonar_state") or "NORMAL").upper()
    rank = _SONAR_RANK.get(current_state, 0)
    current_pulse = int(data.get("sonar_pulse_count") or 0)
    new_pulse = bool(data.get("new_pulse"))
    trigger_keys = list(data.get("new_trigger_keys") or [])
    motion_lane = str(data.get("motion_lane") or "")
    activity_state = str(data.get("activity_state") or "")
    features = data.get("features") if isinstance(data.get("features"), Mapping) else {}
    leader_memory = (
        features.get("leader_memory")
        if isinstance(features.get("leader_memory"), Mapping)
        else {}
    )

    prior_pulse = None
    prior_state = None
    history = (
        historical_fuel.get("data")
        if isinstance(historical_fuel, Mapping)
        and historical_fuel.get("status") == "FRESH"
        else None
    )
    if isinstance(history, list):
        for row in reversed(history):
            if not isinstance(row, Mapping):
                continue
            previous = row.get("sonar")
            if not isinstance(previous, Mapping):
                continue
            prior_pulse = int(previous.get("sonar_pulse_count") or 0)
            prior_state = str(previous.get("sonar_state") or "NORMAL").upper()
            break

    pulse_increased = prior_pulse is not None and current_pulse > prior_pulse
    state_escalated = (
        prior_state is not None
        and _SONAR_RANK.get(current_state, 0) > _SONAR_RANK.get(prior_state, 0)
    )
    supportive = bool(
        rank >= _SONAR_RANK["BUILDING"]
        or int(data.get("active_pulse_15m") or 0) > 0
    )
    reacceleration = bool(
        supportive
        and (
            new_pulse
            or bool(trigger_keys)
            or pulse_increased
            or state_escalated
            or motion_lane == "SECOND_LEG"
            or activity_state == "SECOND_LEG"
        )
    )
    major_mover_candidate = bool(
        leader_memory.get("ever_top10_leader")
        or leader_memory.get("prior_top10_leader")
        or motion_lane == "SECOND_LEG"
        or activity_state == "SECOND_LEG"
    )
    return {
        "available": True,
        "source_status": "FRESH",
        "current_state": current_state,
        "current_pulse_count": current_pulse,
        "prior_state": prior_state,
        "prior_pulse_count": prior_pulse,
        "new_pulse": new_pulse,
        "new_trigger_keys": trigger_keys,
        "pulse_increased": pulse_increased,
        "state_escalated": state_escalated,
        "supportive": supportive,
        "reacceleration": reacceleration,
        "major_mover_candidate": major_mover_candidate,
    }


def _external_features(external: Mapping[str, Any] | None) -> dict[str, Any]:
    if not isinstance(external, Mapping) or external.get("status") != "FRESH":
        return {"available": False, "supportive": False, "amplifier_only": True}
    data = external.get("data")
    if not isinstance(data, Mapping):
        return {"available": False, "supportive": False, "amplifier_only": True}
    event_type = str(data.get("latest_event_type") or "")
    direction = str(data.get("latest_direction") or "").upper()
    dominant = str(data.get("latest_dominant_side") or "").upper()
    supportive = bool(
        direction == "UP"
        and (
            event_type in {"MICRO_ACCELERATION", "MOVER", "MOVER_DERIVATIVES"}
            or dominant == "BUYS"
        )
    )
    return {
        "available": True,
        "supportive": supportive,
        "latest_event_type": event_type or None,
        "latest_direction": direction or None,
        "latest_dominant_side": dominant or None,
        "amplifier_only": True,
    }


def _reservoir_features(positioning: Mapping[str, Any] | None) -> dict[str, Any]:
    if not isinstance(positioning, Mapping) or positioning.get("status") != "FRESH":
        return {
            "available": False,
            "supportive": False,
            "weakening": False,
        }
    data = positioning.get("data")
    derivatives = data.get("derivatives") if isinstance(data, Mapping) else None
    if not isinstance(derivatives, Mapping):
        return {
            "available": False,
            "supportive": False,
            "weakening": False,
        }
    oi = _float(derivatives.get("oi_delta_1h_pct"))
    taker = _float(derivatives.get("taker_buy_sell_ratio"))
    funding = _float(derivatives.get("funding_rate_pct"))
    supportive = bool(
        oi is not None and oi > 0
        and taker is not None and taker >= 1.0
    )
    weakening = bool(
        oi is not None and oi < 0
        and taker is not None and taker < 1.0
    )
    return {
        "available": True,
        "oi_delta_1h_pct": oi,
        "taker_buy_sell_ratio": taker,
        "funding_rate_pct": funding,
        "supportive": supportive,
        "weakening": weakening,
        "decision_weight": "SECONDARY",
    }


def _vertical_features(
    truth: Mapping[str, Any],
    structure_15m: Mapping[str, Any],
) -> dict[str, Any]:
    mfe = _float(truth.get("mfe_pct"))
    giveback = _float(truth.get("profit_giveback_pp"))
    current = _float(truth.get("current_return_pct"))
    age = truth.get("position_age")
    age_hours = (
        _float(age.get("hours"))
        if isinstance(age, Mapping)
        else None
    )
    price = _float(truth.get("current_price"))
    ema13 = _float(structure_15m.get("ema13"))
    extension = (
        (price / ema13 - 1.0) * 100.0
        if price is not None and ema13 not in (None, 0.0)
        else None
    )
    vertical = bool(
        mfe is not None
        and mfe >= SHADOW_THRESHOLDS["protect_mfe_pct"]
        and (
            (
                age_hours is not None
                and age_hours <= SHADOW_THRESHOLDS["vertical_fast_age_hours"]
            )
            or (
                extension is not None
                and extension >= SHADOW_THRESHOLDS["vertical_15m_extension_pct"]
            )
        )
    )
    giveback_risk = bool(
        mfe is not None
        and mfe > 0
        and giveback is not None
        and giveback >= SHADOW_THRESHOLDS["protect_giveback_pp"]
        and giveback / mfe >= SHADOW_THRESHOLDS["protect_giveback_fraction_of_mfe"]
    )
    return {
        "mfe_pct": mfe,
        "current_return_pct": current,
        "profit_giveback_pp": giveback,
        "age_hours": age_hours,
        "current_vs_ema13_15m_pct": extension,
        "vertical": vertical,
        "giveback_risk": giveback_risk,
    }


def evaluate_shadow_state(
    *,
    position_truth: Mapping[str, Any],
    data_quality: str,
    candles: Mapping[str, Mapping[str, Any]] | None,
    sonar: Mapping[str, Any] | None,
    market_reference: Mapping[str, Any] | None,
    historical_fuel: Mapping[str, Any] | None,
    positioning: Mapping[str, Any] | None,
    external_intelligence: Mapping[str, Any] | None,
    now: datetime,
) -> dict[str, Any]:
    if now.tzinfo is None:
        raise FocusedPositionStateError("NOW_TIMEZONE_REQUIRED")
    now = now.astimezone(timezone.utc)

    base = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "shadow_only": True,
        "automatic_promotion": False,
        "evaluated_at": now.isoformat().replace("+00:00", "Z"),
        "state": None,
        "confidence": "LOW",
        "reason_codes": [],
        "missing_features": [],
        "features": {},
        "thresholds": deepcopy(SHADOW_THRESHOLDS),
        "recommendation": None,
        "user_visible_action": None,
        "decision_authority": "NONE_CANONICAL",
        "execution_effect": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "canonical_telegram_signal_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }

    if str(position_truth.get("position_type") or "").upper() == "WATCH_ONLY":
        base["engine_status"] = "NOT_APPLICABLE_WATCH_ONLY"
        base["reason_codes"] = ["WATCH_ONLY_HAS_NO_POSITION_TRUTH"]
        return base

    base["engine_status"] = "EVALUATED"

    if data_quality == "DATA_STALE":
        base["state"] = "DATA_STALE"
        base["confidence"] = "HIGH"
        base["reason_codes"] = ["PACKET_DATA_STALE", "NO_AGGRESSIVE_SHADOW_STATE"]
        return base

    rows_1h = _closed_candles((candles or {}).get("1h"), now=now)
    rows_15m = _closed_candles((candles or {}).get("15m"), now=now)
    rows_5m = _closed_candles((candles or {}).get("5m"), now=now)

    structure_1h = _structure_1h(rows_1h)
    structure_15m = _structure_15m(rows_15m)
    flow_5m = _immediate_flow_5m(rows_5m)
    rs = _market_rs(market_reference, historical_fuel)
    sonar_features = _sonar_features(sonar, historical_fuel)
    external = _external_features(external_intelligence)
    reservoir = _reservoir_features(positioning)
    vertical = _vertical_features(position_truth, structure_15m)

    base["features"] = {
        "structure_1h_shadow_proxy": structure_1h,
        "pullback_15m_shadow_proxy": structure_15m,
        "immediate_flow_5m": flow_5m,
        "relative_strength": rs,
        "internal_sonar": sonar_features,
        "external_amplifier": external,
        "reservoir_flow": reservoir,
        "profit_protection": vertical,
        "major_mover_candidate": sonar_features.get("major_mover_candidate", False),
    }

    missing = []
    if structure_1h.get("state") == "UNAVAILABLE":
        missing.append("STRUCTURE_1H")
    if structure_15m.get("state") == "UNAVAILABLE":
        missing.append("PULLBACK_15M")
    if flow_5m.get("state") == "UNAVAILABLE":
        missing.append("FLOW_5M")
    if not rs.get("state_15m") or not rs.get("state_1h"):
        missing.append("RELATIVE_STRENGTH")
    if not sonar_features.get("available"):
        missing.append("INTERNAL_SONAR")
    base["missing_features"] = missing

    current = _float(position_truth.get("current_price"))
    invalidation = _float(position_truth.get("user_invalidation"))
    hard_invalidation = bool(
        current is not None
        and invalidation is not None
        and current <= invalidation
    )

    if hard_invalidation:
        base["state"] = "INVALID"
        base["confidence"] = "HIGH"
        base["reason_codes"] = [
            "USER_HARD_INVALIDATION_TOUCHED_CURRENT_PRICE",
            "SINGLE_WICK_NOT_USED_FOR_INVALIDATION",
        ]
        return base

    if structure_1h.get("state") == "BROKEN":
        base["state"] = "INVALID"
        base["confidence"] = "MEDIUM"
        base["reason_codes"] = [
            "SHADOW_1H_THESIS_PROXY_BROKEN",
            "CLOSED_1H_CONFIRMATION_REQUIRED",
            "NOT_CANONICAL_STRUCTURE_AUTHORITY",
        ]
        return base

    structure_accepted = (
        structure_1h.get("state") == "HEALTHY"
        and structure_15m.get("state") in {
            "HEALTHY",
            "RECLAIMED",
            "WICK_RECLAIMED",
        }
    )
    flow_state = str(flow_5m.get("state") or "")
    flow_strong = flow_state == "STRONG"
    flow_recovering = flow_state in {"STRONG", "RECOVERING"}
    flow_weak = flow_state in {"WEAK", "COLLAPSE"}
    rs_ok = bool(rs.get("stable_or_improving"))
    rs_weak = bool(rs.get("weak") or rs.get("deteriorating"))
    sonar_supportive = bool(sonar_features.get("supportive"))
    sonar_reaccel = bool(sonar_features.get("reacceleration"))
    major_mover = bool(sonar_features.get("major_mover_candidate"))

    failed_reclaim = structure_15m.get("state") == "FAILED_RECLAIM"
    broken_pending = structure_15m.get("state") == "BROKEN_PENDING_RECLAIM"
    one_hour_degraded = structure_1h.get("state") == "DEGRADED"

    exit_warning = bool(
        (
            failed_reclaim
            and flow_weak
            and rs_weak
        )
        or (
            one_hour_degraded
            and failed_reclaim
            and flow_weak
        )
        or (
            reservoir.get("weakening")
            and failed_reclaim
            and flow_weak
        )
    )

    # Major-mover protection: 5M weakness alone can never create EXIT_WARNING,
    # and a healthy 1H context suppresses a warning unless 15M + RS + flow all
    # degrade together.
    if major_mover and structure_1h.get("state") == "HEALTHY":
        if not (failed_reclaim and flow_weak and rs_weak):
            exit_warning = False

    if exit_warning:
        base["state"] = "EXIT_WARNING"
        base["confidence"] = "MEDIUM"
        reasons = ["MULTI_FACTOR_DEGRADATION"]
        if failed_reclaim:
            reasons.append("15M_FAILED_RECLAIM")
        if flow_weak:
            reasons.append("IMMEDIATE_FLOW_WEAK")
        if rs_weak:
            reasons.append("RELATIVE_STRENGTH_DETERIORATING")
        if reservoir.get("weakening"):
            reasons.append("RESERVOIR_FLOW_WEAKENING_SECONDARY")
        base["reason_codes"] = reasons
        return base

    htf_valid = structure_1h.get("state") in {"HEALTHY", "NEUTRAL"}
    if (
        htf_valid
        and vertical.get("vertical")
        and vertical.get("giveback_risk")
        and (_float(position_truth.get("current_return_pct")) or 0.0) > 0
    ):
        base["state"] = "PROFIT_PROTECTION"
        base["confidence"] = "MEDIUM"
        base["reason_codes"] = [
            "LARGE_MFE",
            "VERTICAL_MOVE_SHADOW_PROXY",
            "PROFIT_GIVEBACK_RISK",
            "HTF_NOT_BROKEN",
            "NOT_AUTOMATIC_EXIT",
        ]
        return base

    second_ignition_confluence = bool(
        structure_accepted
        and flow_recovering
        and rs_ok
        and sonar_supportive
    )
    if second_ignition_confluence and sonar_reaccel and flow_strong:
        base["state"] = "SECOND_IGNITION_ACTIVE"
        base["confidence"] = "MEDIUM"
        base["reason_codes"] = [
            "STRUCTURE_ACCEPTED",
            "IMMEDIATE_FLOW_STRONG",
            "RS_STABLE_OR_IMPROVING",
            "INTERNAL_SONAR_REACCELERATION",
        ]
        if external.get("supportive"):
            base["reason_codes"].append("EXTERNAL_AMPLIFIER_SUPPORTIVE")
        return base

    if second_ignition_confluence:
        base["state"] = "SECOND_IGNITION_READY"
        base["confidence"] = "MEDIUM"
        base["reason_codes"] = [
            "STRUCTURE_ACCEPTED",
            "IMMEDIATE_FLOW_RECOVERING",
            "RS_STABLE_OR_IMPROVING",
            "INTERNAL_SONAR_SUPPORTIVE",
            "REACCELERATION_NOT_YET_ACTIVE",
        ]
        return base

    if (
        structure_accepted
        and flow_strong
        and sonar_supportive
    ):
        base["state"] = "CONTINUATION_ACTIVE"
        base["confidence"] = "MEDIUM"
        base["reason_codes"] = [
            "STRUCTURE_ACCEPTED",
            "IMMEDIATE_FLOW_STRONG",
            "INTERNAL_SONAR_SUPPORTIVE",
        ]
        return base

    if (
        structure_accepted
        and flow_recovering
        and not rs_weak
        and sonar_supportive
    ):
        base["state"] = "CONTINUATION_READY"
        base["confidence"] = "MEDIUM"
        base["reason_codes"] = [
            "STRUCTURE_ACCEPTED",
            "IMMEDIATE_FLOW_RECOVERING",
            "NO_CONFIRMED_RS_DEGRADATION",
        ]
        return base

    if (
        failed_reclaim
        or broken_pending
        or one_hour_degraded
        or rs_weak
    ):
        base["state"] = "HOLD_DEGRADED"
        base["confidence"] = "MEDIUM" if not missing else "LOW"
        reasons = []
        if failed_reclaim:
            reasons.append("15M_FAILED_RECLAIM_WITHOUT_EXIT_CONFLUENCE")
        if broken_pending:
            reasons.append("15M_BROKEN_PENDING_RECLAIM")
        if one_hour_degraded:
            reasons.append("1H_SHADOW_THESIS_DEGRADED")
        if rs_weak:
            reasons.append("RELATIVE_STRENGTH_WEAK")
        if major_mover:
            reasons.append("MAJOR_MOVER_PROTECTION_ACTIVE")
        base["reason_codes"] = reasons or ["DEGRADATION_PRESENT"]
        return base

    healthy_pullback = (
        structure_1h.get("state") in {"HEALTHY", "NEUTRAL"}
        and structure_15m.get("state") in {
            "HEALTHY",
            "RECLAIMED",
            "WICK_RECLAIMED",
            "NEUTRAL",
        }
        and not flow_weak
        and not rs_weak
    )
    if healthy_pullback:
        age = position_truth.get("position_age")
        age_minutes = _float(age.get("minutes")) if isinstance(age, Mapping) else None
        current_return = _float(position_truth.get("current_return_pct"))
        mfe = _float(position_truth.get("mfe_pct"))
        stalled = bool(
            age_minutes is not None
            and age_minutes >= SHADOW_THRESHOLDS["stalled_min_age_minutes"]
            and current_return is not None
            and abs(current_return) <= SHADOW_THRESHOLDS["stalled_max_abs_return_pct"]
            and mfe is not None
            and mfe <= SHADOW_THRESHOLDS["stalled_max_mfe_pct"]
            and flow_state in {"NEUTRAL", "WEAK", "RECOVERING"}
            and not sonar_supportive
        )
        if stalled:
            base["state"] = "HOLD_STALLED"
            base["confidence"] = "MEDIUM" if not missing else "LOW"
            base["reason_codes"] = [
                "THESIS_NOT_BROKEN",
                "LIMITED_PROGRESS",
                "NO_CONFIRMED_REACCELERATION",
            ]
            return base

        base["state"] = "HOLD_HEALTHY"
        base["confidence"] = "MEDIUM" if not missing else "LOW"
        base["reason_codes"] = [
            "HTF_NOT_BROKEN",
            "15M_PULLBACK_ACCEPTABLE",
            "NO_PERSISTENT_FLOW_COLLAPSE",
        ]
        if structure_15m.get("state") == "WICK_RECLAIMED":
            base["reason_codes"].append("SINGLE_WICK_RECLAIMED_NOT_EXIT")
        return base

    base["state"] = "HOLD_STALLED"
    base["confidence"] = "LOW"
    base["reason_codes"] = [
        "CORE_EVIDENCE_INSUFFICIENT_FOR_STRONGER_SHADOW_STATE",
    ]
    if missing:
        base["reason_codes"].append("MISSING_CORE_FEATURES")
    return base


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "SHADOW_THRESHOLDS",
    "STATE_SET",
    "FocusedPositionStateError",
    "evaluate_shadow_state",
]
