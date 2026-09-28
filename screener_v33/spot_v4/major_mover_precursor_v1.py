from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from typing import Any, Mapping

MODEL = "SPOT_V4_MAJOR_MOVER_PRECURSOR_V1"
SCHEMA_VERSION = "1.0.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"

STATES = (
    "NONE",
    "PRE_HYPER_WATCH",
    "HYPER_ARMED",
    "IGNITION_READY",
    "IGNITION_ACTIVE",
)

STATE_ORDER = {state: index for index, state in enumerate(STATES)}

OI_RESERVOIR_1H_MIN_PCT = 5.0
OI_RESERVOIR_8H_MIN_PCT = 10.0
OI_RESERVOIR_24H_MIN_PCT = 20.0
OI_RESERVOIR_SINCE_BASE_MIN_PCT = 30.0
FUNDING_NEGATIVE_ASYMMETRY_PCT = -0.01
ACCOUNT_SHORT_ASYMMETRY_PCT = 55.0
TOP_POSITION_LONG_CONFIRM_PCT = 50.0
TRIGGER_NEAR_PCT = 3.0
TRIGGER_VERY_NEAR_PCT = 1.5
CATALYST_FRESH_MAX_HOURS = 48.0


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _float(value: Any) -> float | None:
    try:
        if value in (None, ""):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().upper() in {
            "1", "TRUE", "YES", "PASS", "ACTIVE", "FRESH", "CONFIRMED"
        }
    return bool(value)


def _first_float(*values: Any) -> float | None:
    for value in values:
        parsed = _float(value)
        if parsed is not None:
            return parsed
    return None


def _iso(value: datetime | None = None) -> str:
    stamp = value or datetime.now(timezone.utc)
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    return stamp.astimezone(timezone.utc).isoformat()


def _state_at_least(value: Any, minimum: str) -> bool:
    return STATE_ORDER.get(str(value or "NONE"), 0) >= STATE_ORDER[minimum]


def classify_major_mover_precursor(
    *,
    symbol: str,
    sonar_row: Mapping[str, Any] | None = None,
    micro_row: Mapping[str, Any] | None = None,
    context_row: Mapping[str, Any] | None = None,
    observed_at: datetime | None = None,
) -> dict[str, Any]:
    """Research-only major-mover precursor classifier.

    This is an additive attention layer. Missing futures/OI/funding/catalyst
    evidence is explicit UNAVAILABLE and MUST NOT reject a normal Spot setup.
    """

    sonar = _map(sonar_row)
    micro = _map(micro_row)
    context = _map(context_row)
    features = _map(sonar.get("features"))
    derivatives = _map(context.get("derivatives"))
    derivatives_available = str(derivatives.get("availability") or "").upper() == "AVAILABLE"
    catalyst = _map(context.get("catalyst"))
    trigger = _map(context.get("trigger"))
    room = _map(context.get("room"))
    base = _map(context.get("base"))

    sonar_flags = {str(x) for x in (sonar.get("evidence_flags") or [])}
    micro_flags = {str(x) for x in (micro.get("evidence_flags") or [])}

    micro_state = str(
        micro.get("micro_state")
        or features.get("micro_state")
        or ""
    )
    early_state = str(
        context.get("early_spot_expansion_state")
        or features.get("early_spot_expansion_state")
        or ""
    )

    velocity_active = bool(
        micro_state in {"BUILDING", "EARLY_ARMED"}
        or "MICRO_RANK_ACCEL_1M" in sonar_flags
        or "EARLY_RANK_ACCELERATION" in sonar_flags
        or "RANK_ACCELERATION_1M" in micro_flags
        or "RELATIVE_VOLUME_GTE_2X" in micro_flags
        or "MICRO_RELATIVE_VOLUME_GTE_2X" in sonar_flags
    )

    structure_ready = bool(
        early_state in {"EARLY_HYPER_WATCH", "HYPER_ARMED"}
        or "BREAKOUT_HOLD" in sonar_flags
        or "EARLY_HYPER_WATCH" in sonar_flags
        or "HYPER_ARMED" in sonar_flags
        or str(sonar.get("sonar_state") or "") in {"ARMED", "IGNITION"}
    )

    rs_1h = _first_float(
        context.get("rs_1h_vs_btc_pp"),
        context.get("rs_1h_vs_btc_pct"),
        features.get("rs_1h_vs_btc_pct"),
    )
    rs_slope_1h = _float(context.get("rs_slope_1h_pp"))
    rs_strong = bool(
        "RS_1H_STRONG" in sonar_flags
        or (
            rs_1h is not None
            and rs_1h > 0.0
            and (rs_slope_1h is None or rs_slope_1h >= 0.0)
        )
    )

    oi_1h = _first_float(derivatives.get("oi_delta_1h_pct"), derivatives.get("oi_delta_1h"))
    oi_8h = _first_float(derivatives.get("oi_delta_8h_pct"), derivatives.get("oi_delta_8h"))
    oi_24h = _first_float(derivatives.get("oi_delta_24h_pct"), derivatives.get("oi_delta_24h"))
    oi_since_base = _first_float(
        derivatives.get("oi_since_base_pct"),
        derivatives.get("oi_delta_since_base_pct"),
    )
    reservoir_active = any(
        value is not None and value >= threshold
        for value, threshold in (
            (oi_1h, OI_RESERVOIR_1H_MIN_PCT),
            (oi_8h, OI_RESERVOIR_8H_MIN_PCT),
            (oi_24h, OI_RESERVOIR_24H_MIN_PCT),
            (oi_since_base, OI_RESERVOIR_SINCE_BASE_MIN_PCT),
        )
    )

    funding_pct = _first_float(
        derivatives.get("funding_rate_pct"),
        derivatives.get("last_funding_rate_pct"),
    )
    global_short_pct = _first_float(
        derivatives.get("global_short_pct"),
        derivatives.get("global_account_short_pct"),
    )
    top_position_long_pct = _first_float(
        derivatives.get("top_position_long_pct"),
        derivatives.get("top_trader_position_long_pct"),
    )
    positioning_asymmetry = bool(
        (funding_pct is not None and funding_pct <= FUNDING_NEGATIVE_ASYMMETRY_PCT)
        or (
            global_short_pct is not None
            and global_short_pct >= ACCOUNT_SHORT_ASYMMETRY_PCT
            and (
                top_position_long_pct is None
                or top_position_long_pct >= TOP_POSITION_LONG_CONFIRM_PCT
            )
        )
    )

    volume_ratio = _first_float(
        context.get("volume_ratio_5m"),
        context.get("volume_ratio_15m"),
        micro.get("volume_ratio_vs_prior_median"),
    )
    taker_ratio = _first_float(
        context.get("taker_buy_sell_ratio"),
        context.get("taker_ratio"),
        derivatives.get("taker_buy_sell_ratio") if derivatives_available else None,
    )
    immediate_active = bool(
        _bool(context.get("immediate_flow_pass"))
        or (volume_ratio is not None and volume_ratio >= 1.2)
        or (taker_ratio is not None and taker_ratio > 1.0)
        or "TAKER_BUY_DOMINANT" in sonar_flags
        or "VOLUME_ACCELERATION" in sonar_flags
        or "MICRO_PERSISTENCE_UP_5M" in sonar_flags
        or "PERSISTENCE_UP_5M" in micro_flags
    )

    trigger_distance = _first_float(
        trigger.get("trigger_distance_pct"),
        context.get("trigger_distance_pct"),
    )
    trigger_near = bool(
        trigger_distance is not None
        and 0.0 <= trigger_distance <= TRIGGER_NEAR_PCT
    )
    trigger_very_near = bool(
        trigger_distance is not None
        and 0.0 <= trigger_distance <= TRIGGER_VERY_NEAR_PCT
    )

    room_pct = _first_float(
        room.get("room_to_major_supply_pct"),
        room.get("room_pct"),
        context.get("room_to_major_supply_pct"),
    )
    room_blocked = bool(
        _bool(room.get("inside_active_resistance"))
        or _bool(room.get("room_blocked"))
    )
    room_family = bool(room_pct is not None and room_pct >= 4.0 and not room_blocked)
    room_ok_or_unknown = room_pct is None or room_pct >= 4.0

    catalyst_age_hours = _float(catalyst.get("age_hours"))
    catalyst_fresh = _bool(catalyst.get("fresh"))
    if catalyst_age_hours is not None:
        catalyst_fresh = catalyst_age_hours <= CATALYST_FRESH_MAX_HOURS
    catalyst_present = bool(
        catalyst_fresh
        or catalyst.get("type")
        or catalyst.get("headline")
        or catalyst.get("source")
    )

    breakout_accepted = bool(
        _bool(context.get("breakout_accepted"))
        or "BREAKOUT_HOLD" in sonar_flags
        or str(sonar.get("sonar_state") or "") == "IGNITION"
    )
    chase = bool(
        _bool(context.get("chase"))
        or str(sonar.get("activity_state") or "") in {"EXTENDED", "DECAY"}
        and _bool(context.get("vertical"))
    )

    families: list[str] = []
    for enabled, name in (
        (structure_ready, "STRUCTURE"),
        (velocity_active, "VELOCITY"),
        (rs_strong, "RELATIVE_STRENGTH"),
        (reservoir_active, "RESERVOIR_FLOW"),
        (positioning_asymmetry, "POSITIONING_ASYMMETRY"),
        (immediate_active, "IMMEDIATE_FLOW"),
        (trigger_near, "TRIGGER_PROXIMITY"),
        (catalyst_present, "CATALYST"),
        (room_family, "SUPPLY_ROOM"),
    ):
        if enabled:
            families.append(name)

    abnormal_activity = velocity_active or immediate_active
    precursor_support = reservoir_active or positioning_asymmetry or catalyst_present

    state = "NONE"
    if (
        not chase
        and breakout_accepted
        and structure_ready
        and rs_strong
        and immediate_active
    ):
        state = "IGNITION_ACTIVE"
    elif (
        not chase
        and (
            early_state == "HYPER_ARMED"
            or "HYPER_ARMED" in sonar_flags
        )
    ):
        state = "HYPER_ARMED"
    elif (
        not chase
        and structure_ready
        and rs_strong
        and immediate_active
        and trigger_near
        and room_ok_or_unknown
    ):
        state = "IGNITION_READY"
    elif (
        not chase
        and structure_ready
        and rs_strong
        and trigger_near
        and room_ok_or_unknown
        and precursor_support
        and len(families) >= 4
    ):
        state = "HYPER_ARMED"
    elif (
        not chase
        and (
            early_state == "EARLY_HYPER_WATCH"
            or "EARLY_HYPER_WATCH" in sonar_flags
            or (abnormal_activity and len(families) >= 3 and room_ok_or_unknown)
        )
    ):
        state = "PRE_HYPER_WATCH"

    reasons: list[str] = []
    if state != "NONE":
        reasons.append(f"MAJOR_MOVER_{state}")
    if reservoir_active:
        reasons.append("OI_RESERVOIR_PRESENT")
    if positioning_asymmetry:
        reasons.append("POSITIONING_ASYMMETRY_PRESENT")
    if catalyst_present:
        reasons.append("CATALYST_CONTEXT_PRESENT")
    if trigger_very_near:
        reasons.append("TRIGGER_VERY_NEAR")
    elif trigger_near:
        reasons.append("TRIGGER_NEAR")
    if chase:
        reasons.append("CHASE_CONTEXT_PRESENT_NON_BLOCKING")

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(observed_at),
        "symbol": str(symbol or "").upper(),
        "state": state,
        "feature_families": sorted(families),
        "family_count": len(families),
        "reservoir_flow": {
            "state": "ACTIVE" if reservoir_active else "NOT_CONFIRMED",
            "oi_delta_1h_pct": oi_1h,
            "oi_delta_8h_pct": oi_8h,
            "oi_delta_24h_pct": oi_24h,
            "oi_since_base_pct": oi_since_base,
        },
        "positioning": {
            "state": "ASYMMETRIC" if positioning_asymmetry else "NOT_CONFIRMED",
            "funding_rate_pct": funding_pct,
            "global_short_pct": global_short_pct,
            "top_position_long_pct": top_position_long_pct,
        },
        "immediate_flow": {
            "state": "ACTIVE" if immediate_active else "NOT_CONFIRMED",
            "volume_ratio": volume_ratio,
            "taker_buy_sell_ratio": taker_ratio,
        },
        "trigger": {
            "distance_pct": trigger_distance,
            "near": trigger_near,
            "very_near": trigger_very_near,
        },
        "room": {
            "room_pct": room_pct,
            "blocked": room_blocked,
            "sufficient_or_unknown": room_ok_or_unknown,
        },
        "catalyst": {
            "present": catalyst_present,
            "fresh": catalyst_fresh,
            "age_hours": catalyst_age_hours,
        },
        "base": dict(base),
        "availability": {
            "derivatives": "AVAILABLE" if derivatives_available else "UNAVAILABLE",
            "catalyst": "AVAILABLE" if catalyst else "UNAVAILABLE",
            "trigger": "AVAILABLE" if trigger_distance is not None else "UNAVAILABLE",
            "room": "AVAILABLE" if room_pct is not None or room_blocked else "UNAVAILABLE",
            "base": "AVAILABLE" if base else "UNAVAILABLE",
        },
        "reason_codes": reasons,
        "non_blocking_contract": {
            "major_mover_required_for_normal_ready": False,
            "missing_derivatives_policy": "FAIL_OPEN",
            "missing_catalyst_policy": "FAIL_OPEN",
            "normal_10_20_30pct_path_preserved": True,
            "changes_admission": False,
            "changes_score": False,
            "changes_ready": False,
            "changes_execution": False,
        },
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "shadow_only": True,
        "changes_admission": False,
        "changes_score": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }


def build_snapshot(
    sonar_payload: Mapping[str, Any],
    micro_payload: Mapping[str, Any],
    *,
    context_payload: Mapping[str, Any] | None = None,
    evaluated_at: datetime | None = None,
) -> dict[str, Any]:
    context_rows = {
        str(_map(row).get("symbol") or "").upper(): _map(row)
        for row in (_map(context_payload).get("rows") or [])
        if str(_map(row).get("symbol") or "")
    }
    sonar_rows = {
        str(_map(row).get("symbol") or "").upper(): _map(row)
        for row in (sonar_payload.get("rows") or [])
        if str(_map(row).get("symbol") or "")
    }
    micro_rows = {
        str(_map(row).get("symbol") or "").upper(): _map(row)
        for row in (micro_payload.get("rows") or [])
        if str(_map(row).get("symbol") or "")
    }
    symbols = sorted((set(sonar_rows) | set(micro_rows)) - {"BTCUSDT"})
    rows = [
        classify_major_mover_precursor(
            symbol=symbol,
            sonar_row=sonar_rows.get(symbol),
            micro_row=micro_rows.get(symbol),
            context_row=context_rows.get(symbol),
            observed_at=evaluated_at,
        )
        for symbol in symbols
    ]
    counts = Counter(str(row.get("state") or "NONE") for row in rows)
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(evaluated_at),
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "shadow_only": True,
        "automatic_promotion": False,
        "non_blocking_contract": {
            "major_mover_required_for_normal_ready": False,
            "missing_optional_context_policy": "FAIL_OPEN",
            "normal_10_20_30pct_path_preserved": True,
            "changes_admission": False,
            "changes_score": False,
            "changes_ready": False,
            "changes_execution": False,
        },
        "source_models": {
            "sonar": sonar_payload.get("model"),
            "micro": micro_payload.get("model"),
            "context": _map(context_payload).get("model") or None,
        },
        "counts": {
            "total": len(rows),
            "none": counts.get("NONE", 0),
            "pre_hyper_watch": counts.get("PRE_HYPER_WATCH", 0),
            "hyper_armed": counts.get("HYPER_ARMED", 0),
            "ignition_ready": counts.get("IGNITION_READY", 0),
            "ignition_active": counts.get("IGNITION_ACTIVE", 0),
        },
        "rows": rows,
    }


def state_rank(value: Any) -> int:
    return STATE_ORDER.get(str(value or "NONE"), 0)


def is_major_mover_candidate(value: Any) -> bool:
    return _state_at_least(value, "PRE_HYPER_WATCH")
