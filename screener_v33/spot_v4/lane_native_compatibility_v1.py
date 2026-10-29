from __future__ import annotations

"""Lane-native HTF compatibility gate for the existing Phase-6 Lane owner.

This module does not choose a Lane independently. It receives the candidate
Lane already selected by the frozen Arbitrator-V2 Strategy Matrix owner and
fails MEDIUM/SWING closed unless the S2 native HTF packet proves compatible
closed-candle structure on the Lane's required thesis timeframes.
"""

from datetime import UTC, datetime
from typing import Any, Mapping


MODEL = "SPOT_V4_LANE_NATIVE_COMPATIBILITY_V1"
SCHEMA_VERSION = "2.0.0"
POLICY = "EXISTING_ARBITRATOR_OWNER_PLUS_LANE_ROLE_GATE_V2"

ROLE_TIMEFRAMES = {
    "FAST": {"bias": "15m", "confirmation": "5m", "entry_trigger": "1m"},
    "MEDIUM": {"bias": "4h", "confirmation": "1h", "entry_trigger": "15m"},
    "SWING": {"bias": "1w", "confirmation": "1d", "entry_trigger": "4h"},
}

# S3 activation remains lane-scoped. SWING compatibility owns the 1D
# confirmation; its 1W regime is exact-candidate/bounded in QIN and its 4H
# trigger is owned by canonical lane entry timing.
REQUIRED_TIMEFRAMES = {
    "FAST": (),
    "MEDIUM": ("4h", "1h"),
    "SWING": ("1d",),
}


def _normalize_side(side: Any) -> str:
    value = str(side or "").upper().strip()
    if value in {"BUY", "LONG"}:
        return "LONG"
    if value in {"SELL", "SHORT"}:
        return "SHORT"
    return value


def _structure_state(snapshot: Mapping[str, Any], *, side: str) -> dict[str, Any]:
    base = {
        "state": "UNAVAILABLE",
        "supportive": False,
        "trend_pair_supportive": False,
        "break_supportive": False,
        "trend_pair_opposing": False,
        "break_opposing": False,
        "high_label": None,
        "low_label": None,
        "bias": None,
        "last_event_direction": None,
        "last_event_kind": None,
    }
    if (
        snapshot.get("status") != "PASS"
        or snapshot.get("available") is not True
        or snapshot.get("causal_boundary_verified") is not True
    ):
        return base

    structure = (
        snapshot.get("structure")
        if isinstance(snapshot.get("structure"), Mapping)
        else {}
    )
    event = (
        structure.get("last_event")
        if isinstance(structure.get("last_event"), Mapping)
        else {}
    )
    high_label = str(structure.get("latest_high_label") or "").upper() or None
    low_label = str(structure.get("latest_low_label") or "").upper() or None
    bias = str(structure.get("bias") or "").upper() or None
    event_direction = str(event.get("direction") or "").upper() or None
    event_kind = str(event.get("kind") or "").upper() or None

    if side == "LONG":
        trend_pair_supportive = high_label == "HH" and low_label == "HL"
        break_supportive = bias == "BULLISH" and event_direction == "BULLISH"
        trend_pair_opposing = high_label == "LH" and low_label == "LL"
        break_opposing = bias == "BEARISH" and event_direction == "BEARISH"
    elif side == "SHORT":
        trend_pair_supportive = high_label == "LH" and low_label == "LL"
        break_supportive = bias == "BEARISH" and event_direction == "BEARISH"
        trend_pair_opposing = high_label == "HH" and low_label == "HL"
        break_opposing = bias == "BULLISH" and event_direction == "BULLISH"
    else:
        return {
            **base,
            "state": "SIDE_UNSUPPORTED",
            "high_label": high_label,
            "low_label": low_label,
            "bias": bias,
            "last_event_direction": event_direction,
            "last_event_kind": event_kind,
        }

    supportive = bool(trend_pair_supportive or break_supportive)
    opposing = bool(trend_pair_opposing or break_opposing)

    if supportive and not opposing:
        state = "SUPPORTIVE"
    elif opposing and not supportive:
        state = "OPPOSING"
    elif supportive and opposing:
        state = "CONFLICT"
    else:
        state = "MIXED"

    return {
        "state": state,
        "supportive": supportive and not opposing,
        "trend_pair_supportive": trend_pair_supportive,
        "break_supportive": break_supportive,
        "trend_pair_opposing": trend_pair_opposing,
        "break_opposing": break_opposing,
        "high_label": high_label,
        "low_label": low_label,
        "bias": bias,
        "last_event_direction": event_direction,
        "last_event_kind": event_kind,
    }


def _parse_dt(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        dt = value
    else:
        try:
            dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except (TypeError, ValueError):
            return None
    if dt.tzinfo is None or dt.utcoffset() is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _closed_bar_role_source(snapshot: Mapping[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    latest = snapshot.get("latest_closed_bar")
    previous = snapshot.get("previous_closed_bar")
    return (
        dict(latest) if isinstance(latest, Mapping) else {},
        dict(previous) if isinstance(previous, Mapping) else {},
    )


def evaluate_bias_regime(snapshot: Mapping[str, Any] | None, *, side: Any) -> dict[str, Any]:
    """Bias TF is regime context, not an all-timeframes directional gate."""
    snap = snapshot if isinstance(snapshot, Mapping) else {}
    normalized_side = _normalize_side(side)
    out = {
        "role": "BIAS",
        "gate_pass": False,
        "status": "WAIT_BIAS_SOURCE",
        "mode": None,
        "trend_reinforcement": False,
        "adverse_continuation_active": None,
        "side": normalized_side or None,
        "timeframe": snap.get("timeframe"),
    }
    if (
        snap.get("status") != "PASS"
        or snap.get("available") is not True
        or snap.get("causal_boundary_verified") is not True
        or normalized_side not in {"LONG", "SHORT"}
    ):
        return out
    structure = snap.get("structure") if isinstance(snap.get("structure"), Mapping) else {}
    cont = (
        snap.get("structure_continuation")
        if isinstance(snap.get("structure_continuation"), Mapping)
        else {}
    )
    if cont.get("available") is not True:
        out["status"] = "WAIT_BIAS_CONTINUATION_SOURCE"
        return out
    high = str(structure.get("latest_high_label") or "").upper()
    low = str(structure.get("latest_low_label") or "").upper()
    bias = str(structure.get("bias") or "").upper()
    if normalized_side == "LONG":
        adverse = cont.get("downside_extension_active") is True
        reinforced = bool(
            bias == "BULLISH"
            and high == "HH"
            and low == "HL"
            and cont.get("latest_confirmed_low_broken_after") is False
        )
    else:
        adverse = cont.get("upside_extension_active") is True
        reinforced = bool(
            bias == "BEARISH"
            and high == "LH"
            and low == "LL"
            and cont.get("latest_confirmed_high_broken_after") is False
        )
    out.update({
        "bias": bias or None,
        "high_label": high or None,
        "low_label": low or None,
        "continuation": dict(cont),
        "adverse_continuation_active": adverse,
        "trend_reinforcement": reinforced,
        "closed_bar_cutoff": snap.get("closed_bar_cutoff"),
    })
    if adverse:
        out["status"] = "WAIT_ADVERSE_BIAS_CONTINUATION"
        out["mode"] = "ADVERSE_CONTINUATION_ACTIVE"
        return out
    out["gate_pass"] = True
    out["status"] = "PASS"
    out["mode"] = "TREND_REINFORCEMENT" if reinforced else "REVERSAL_OR_TRANSITION_REGIME_ALLOWED"
    return out


def evaluate_confirmation_role(
    snapshot: Mapping[str, Any] | None, *, side: Any
) -> dict[str, Any]:
    """Closed-candle confirmation without requiring the bias TF to flip first."""
    snap = snapshot if isinstance(snapshot, Mapping) else {}
    normalized_side = _normalize_side(side)
    out = {
        "role": "CONFIRMATION",
        "confirmed": False,
        "status": "WAIT_CONFIRMATION_SOURCE",
        "side": normalized_side or None,
        "timeframe": snap.get("timeframe"),
        "confirmed_at": None,
    }
    if (
        snap.get("status") != "PASS"
        or snap.get("available") is not True
        or snap.get("causal_boundary_verified") is not True
        or normalized_side not in {"LONG", "SHORT"}
    ):
        return out
    latest, previous = _closed_bar_role_source(snap)
    structure = snap.get("structure") if isinstance(snap.get("structure"), Mapping) else {}
    event = structure.get("last_event") if isinstance(structure.get("last_event"), Mapping) else {}
    cont = (
        snap.get("structure_continuation")
        if isinstance(snap.get("structure_continuation"), Mapping)
        else {}
    )
    if not latest or not previous or cont.get("available") is not True:
        out["status"] = "WAIT_CONFIRMATION_CLOSED_BAR_SOURCE"
        return out
    try:
        op = float(latest["open"]); close = float(latest["close"])
        prev_high = float(previous["high"]); prev_low = float(previous["low"])
    except (TypeError, ValueError, KeyError):
        out["status"] = "WAIT_CONFIRMATION_CLOSED_BAR_SOURCE"
        return out
    high = str(structure.get("latest_high_label") or "").upper()
    low = str(structure.get("latest_low_label") or "").upper()
    cutoff = _parse_dt(snap.get("closed_bar_cutoff"))
    event_at = _parse_dt(event.get("event_at"))
    event_direction = str(event.get("direction") or "").upper()
    event_kind = str(event.get("kind") or "").upper()
    current_event = bool(
        cutoff is not None and event_at == cutoff
        and event_kind in {"CHOCH", "BOS"}
        and (
            (normalized_side == "LONG" and event_direction == "BULLISH")
            or (normalized_side == "SHORT" and event_direction == "BEARISH")
        )
    )
    if normalized_side == "LONG":
        adverse = cont.get("downside_extension_active") is True
        close_break = close > prev_high
        trend_intact = bool(
            high == "HH" and low == "HL"
            and cont.get("latest_confirmed_low_broken_after") is False
        )
        directional_body = close > op
    else:
        adverse = cont.get("upside_extension_active") is True
        close_break = close < prev_low
        trend_intact = bool(
            high == "LH" and low == "LL"
            and cont.get("latest_confirmed_high_broken_after") is False
        )
        directional_body = close < op
    confirmed = bool(
        not adverse
        and (close_break or current_event or (trend_intact and directional_body))
    )
    out.update({
        "confirmed": confirmed,
        "status": "PASS" if confirmed else "WAIT_CONFIRMATION_CLOSE",
        "confirmed_at": snap.get("closed_bar_cutoff") if confirmed else None,
        "closed_bar_break": close_break,
        "current_structure_event": current_event,
        "trend_intact": trend_intact,
        "directional_body": directional_body,
        "high_label": high or None,
        "low_label": low or None,
        "adverse_continuation_active": adverse,
    })
    return out


def evaluate_trigger_role(
    snapshot: Mapping[str, Any] | None, *, side: Any, after: Any
) -> dict[str, Any]:
    """Entry trigger must be a fresh closed candle after the confirmation TF."""
    snap = snapshot if isinstance(snapshot, Mapping) else {}
    normalized_side = _normalize_side(side)
    after_dt = _parse_dt(after)
    cutoff = _parse_dt(snap.get("closed_bar_cutoff"))
    out = {
        "role": "ENTRY_TRIGGER",
        "triggered": False,
        "status": "WAIT_TRIGGER_SOURCE",
        "side": normalized_side or None,
        "timeframe": snap.get("timeframe"),
        "triggered_at": None,
        "confirmation_cutoff": after,
    }
    if (
        snap.get("status") != "PASS"
        or snap.get("available") is not True
        or snap.get("causal_boundary_verified") is not True
        or normalized_side not in {"LONG", "SHORT"}
        or after_dt is None or cutoff is None
    ):
        return out
    if cutoff <= after_dt:
        out["status"] = "WAIT_TRIGGER_AFTER_CONFIRMATION"
        return out
    latest, previous = _closed_bar_role_source(snap)
    structure = snap.get("structure") if isinstance(snap.get("structure"), Mapping) else {}
    event = structure.get("last_event") if isinstance(structure.get("last_event"), Mapping) else {}
    cont = (
        snap.get("structure_continuation")
        if isinstance(snap.get("structure_continuation"), Mapping)
        else {}
    )
    if not latest or not previous or cont.get("available") is not True:
        out["status"] = "WAIT_TRIGGER_CLOSED_BAR_SOURCE"
        return out
    try:
        close = float(latest["close"])
        prev_high = float(previous["high"]); prev_low = float(previous["low"])
    except (TypeError, ValueError, KeyError):
        out["status"] = "WAIT_TRIGGER_CLOSED_BAR_SOURCE"
        return out
    event_at = _parse_dt(event.get("event_at"))
    event_direction = str(event.get("direction") or "").upper()
    event_kind = str(event.get("kind") or "").upper()
    current_event = bool(
        event_at == cutoff and event_kind in {"CHOCH", "BOS"}
        and (
            (normalized_side == "LONG" and event_direction == "BULLISH")
            or (normalized_side == "SHORT" and event_direction == "BEARISH")
        )
    )
    if normalized_side == "LONG":
        adverse = cont.get("downside_extension_active") is True
        close_break = close > prev_high
    else:
        adverse = cont.get("upside_extension_active") is True
        close_break = close < prev_low
    triggered = bool(not adverse and (close_break or current_event))
    out.update({
        "triggered": triggered,
        "status": "PASS" if triggered else "WAIT_TRIGGER_CLOSE",
        "triggered_at": snap.get("closed_bar_cutoff") if triggered else None,
        "closed_bar_break": close_break,
        "current_structure_event": current_event,
        "adverse_continuation_active": adverse,
    })
    return out


def evaluate_lane_native_compatibility(
    *,
    candidate_lane: Any,
    side: Any,
    native_htf_structure: Mapping[str, Any] | None,
) -> dict[str, Any]:
    lane = str(candidate_lane or "").upper().strip()
    normalized_side = _normalize_side(side)
    required = REQUIRED_TIMEFRAMES.get(lane)

    base: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "policy": POLICY,
        "candidate_lane": lane or None,
        "side": normalized_side or None,
        "required_timeframes": list(required or ()),
        "timeframe_states": {},
        "compatible": False,
        "status": "WAIT_LANE_OWNER",
        "reason_codes": [],
        "lane_owner_created": False,
        "existing_arbitrator_owner_gated": True,
    }

    if required is None:
        base["status"] = "WAIT_LANE_OWNER"
        base["reason_codes"] = ["LANE_NOT_RECOGNIZED"]
        return base
    if normalized_side not in {"LONG", "SHORT"}:
        base["status"] = "WAIT_LANE_STRUCTURE"
        base["reason_codes"] = ["LANE_SIDE_UNSUPPORTED"]
        return base

    # FAST remains governed by its existing 1H/15M/5M contract. S3 is only the
    # MEDIUM/SWING foundation repair and must not add a new FAST HTF blocker.
    if lane == "FAST":
        base["compatible"] = True
        base["status"] = "PASS_NOT_REQUIRED_FAST"
        base["reason_codes"] = ["FAST_NATIVE_HTF_GATE_NOT_REQUIRED"]
        return base

    packet = native_htf_structure if isinstance(native_htf_structure, Mapping) else {}
    if (
        packet.get("status") != "PASS"
        or packet.get("complete") is not True
        or packet.get("causal_boundary_verified") is not True
    ):
        base["status"] = "WAIT_LANE_STRUCTURE"
        base["reason_codes"] = [f"{lane}_NATIVE_HTF_PACKET_INCOMPLETE"]
        return base

    timeframes = (
        packet.get("timeframes")
        if isinstance(packet.get("timeframes"), Mapping)
        else {}
    )
    if lane == "SWING":
        confirmation = evaluate_confirmation_role(
            timeframes.get("1d") if isinstance(timeframes.get("1d"), Mapping) else None,
            side=normalized_side,
        )
        base["timeframe_states"] = {"1d": confirmation}
        base["role_contract"] = dict(ROLE_TIMEFRAMES["SWING"])
        if confirmation.get("confirmed") is not True:
            base["status"] = "WAIT_LANE_STRUCTURE"
            base["reason_codes"] = ["SWING_1D_CLOSED_CANDLE_CONFIRMATION_REQUIRED"]
            return base
        base["compatible"] = True
        base["status"] = "PASS"
        base["reason_codes"] = ["SWING_1D_CLOSED_CANDLE_CONFIRMATION_PASS"]
        return base

    states: dict[str, Any] = {}
    for timeframe in required:
        snapshot = timeframes.get(timeframe)
        if not isinstance(snapshot, Mapping):
            states[timeframe] = {
                "state": "UNAVAILABLE",
                "supportive": False,
            }
            continue
        states[timeframe] = _structure_state(snapshot, side=normalized_side)

    base["timeframe_states"] = states
    missing = [
        timeframe
        for timeframe in required
        if states.get(timeframe, {}).get("state") == "UNAVAILABLE"
    ]
    opposing = [
        timeframe
        for timeframe in required
        if states.get(timeframe, {}).get("state") in {"OPPOSING", "CONFLICT"}
    ]
    mixed = [
        timeframe
        for timeframe in required
        if states.get(timeframe, {}).get("state") == "MIXED"
    ]

    if missing:
        base["status"] = "WAIT_LANE_STRUCTURE"
        base["reason_codes"] = [
            f"{lane}_NATIVE_HTF_REQUIRED_TIMEFRAME_UNAVAILABLE",
            *[f"MISSING_{tf.upper()}" for tf in missing],
        ]
        return base
    if opposing:
        base["status"] = "WAIT_LANE_STRUCTURE"
        base["reason_codes"] = [
            f"{lane}_NATIVE_HTF_THESIS_OPPOSED",
            *[f"OPPOSED_{tf.upper()}" for tf in opposing],
        ]
        return base
    if mixed:
        base["status"] = "WAIT_LANE_STRUCTURE"
        base["reason_codes"] = [
            f"{lane}_NATIVE_HTF_THESIS_NOT_CONFIRMED",
            *[f"MIXED_{tf.upper()}" for tf in mixed],
        ]
        return base

    if not all(states[timeframe].get("supportive") is True for timeframe in required):
        base["status"] = "WAIT_LANE_STRUCTURE"
        base["reason_codes"] = [f"{lane}_NATIVE_HTF_THESIS_NOT_SUPPORTIVE"]
        return base

    base["compatible"] = True
    base["status"] = "PASS"
    base["reason_codes"] = [
        f"{lane}_NATIVE_HTF_THESIS_COMPATIBLE",
        *[f"SUPPORTIVE_{tf.upper()}" for tf in required],
    ]
    return base


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "POLICY",
    "ROLE_TIMEFRAMES",
    "REQUIRED_TIMEFRAMES",
    "evaluate_bias_regime",
    "evaluate_confirmation_role",
    "evaluate_trigger_role",
    "evaluate_lane_native_compatibility",
]
