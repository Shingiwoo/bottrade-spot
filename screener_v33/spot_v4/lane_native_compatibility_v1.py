from __future__ import annotations

"""Lane-native HTF compatibility gate for the existing Phase-6 Lane owner.

This module does not choose a Lane independently. It receives the candidate
Lane already selected by the frozen Arbitrator-V2 Strategy Matrix owner and
fails MEDIUM/SWING closed unless the S2 native HTF packet proves compatible
closed-candle structure on the Lane's required thesis timeframes.
"""

from typing import Any, Mapping


MODEL = "SPOT_V4_LANE_NATIVE_COMPATIBILITY_V1"
SCHEMA_VERSION = "1.0.0"
POLICY = "EXISTING_ARBITRATOR_OWNER_PLUS_NATIVE_HTF_THESIS_GATE_V1"

REQUIRED_TIMEFRAMES = {
    "FAST": (),
    "MEDIUM": ("4h", "1h"),
    "SWING": ("1d", "4h"),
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
    "REQUIRED_TIMEFRAMES",
    "evaluate_lane_native_compatibility",
]
