from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from typing import Any, Mapping

from .focused_position_state import (
    SHADOW_THRESHOLDS,
    _closed_candles,
    _external_features,
    _immediate_flow_5m,
    _market_rs,
    _reservoir_features,
    _sonar_features,
    _structure_15m,
    _structure_1h,
)
from .focused_position_watch_contract import WATCH_ONLY_STATES

MODEL = "SPOT_V4_FOCUSED_POSITION_WATCH_STATE_SHADOW_V1"
SCHEMA_VERSION = "1.0.0"
STATE_SET = set(WATCH_ONLY_STATES)

WATCH_THRESHOLDS = {
    "flow_strong_3bar_return_pct": SHADOW_THRESHOLDS["flow_strong_3bar_return_pct"],
    "flow_collapse_3bar_return_pct": SHADOW_THRESHOLDS["flow_collapse_3bar_return_pct"],
    "flow_strong_volume_ratio": SHADOW_THRESHOLDS["flow_strong_volume_ratio"],
    "rs_delta_improving_pp": SHADOW_THRESHOLDS["rs_delta_improving_pp"],
    "rs_delta_deteriorating_pp": SHADOW_THRESHOLDS["rs_delta_deteriorating_pp"],
    "ignition_requires_rs_confirmation": True,
    "external_is_amplifier_only": True,
    "reservoir_is_secondary_only": True,
}


class FocusedPositionWatchStateError(ValueError):
    pass


def _base(now: datetime) -> dict[str, Any]:
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "engine_status": "EVALUATED",
        "shadow_only": True,
        "automatic_promotion": False,
        "evaluated_at": now.isoformat().replace("+00:00", "Z"),
        "state": None,
        "confidence": "LOW",
        "reason_codes": [],
        "missing_features": [],
        "features": {},
        "thresholds": deepcopy(WATCH_THRESHOLDS),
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


def _assert_watch_truth(position_truth: Mapping[str, Any]) -> None:
    if str(position_truth.get("position_type") or "").upper() != "WATCH_ONLY":
        raise FocusedPositionWatchStateError("WATCH_ENGINE_POSITION_TYPE_INVALID")
    forbidden_non_null = (
        "actual_entry",
        "entry_at",
        "current_return_pct",
        "mfe_pct",
        "mae_pct",
        "profit_giveback_pp",
        "unrealized_pnl_quote",
        "position_age",
    )
    if any(position_truth.get(key) not in (None, "", [], {}) for key in forbidden_non_null):
        raise FocusedPositionWatchStateError("WATCH_ENGINE_HOLDER_TRUTH_NOT_ALLOWED")


def evaluate_watch_state(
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
        raise FocusedPositionWatchStateError("NOW_TIMEZONE_REQUIRED")
    now = now.astimezone(timezone.utc)
    _assert_watch_truth(position_truth)
    base = _base(now)

    if data_quality == "DATA_STALE":
        base["state"] = "DATA_STALE"
        base["confidence"] = "HIGH"
        base["reason_codes"] = [
            "WATCH_EVIDENCE_STALE",
            "NO_IGNITION_CLASSIFICATION_WHILE_STALE",
        ]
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

    base["features"] = {
        "structure_1h_shadow_proxy": structure_1h,
        "setup_15m_shadow_proxy": structure_15m,
        "immediate_flow_5m": flow_5m,
        "relative_strength": rs,
        "internal_sonar": sonar_features,
        "external_amplifier": external,
        "reservoir_flow": reservoir,
        "major_mover_candidate": sonar_features.get("major_mover_candidate", False),
    }

    missing = []
    if structure_1h.get("state") == "UNAVAILABLE":
        missing.append("STRUCTURE_1H")
    if structure_15m.get("state") == "UNAVAILABLE":
        missing.append("STRUCTURE_15M")
    if flow_5m.get("state") == "UNAVAILABLE":
        missing.append("FLOW_5M")
    if not rs.get("available"):
        missing.append("RELATIVE_STRENGTH")
    if not sonar_features.get("available"):
        missing.append("INTERNAL_SONAR")
    base["missing_features"] = missing

    one_h = str(structure_1h.get("state") or "")
    fifteen = str(structure_15m.get("state") or "")
    flow = str(flow_5m.get("state") or "")

    htf_valid = one_h in {"HEALTHY", "NEUTRAL"}
    structure_accepted = (
        one_h == "HEALTHY"
        and fifteen in {"HEALTHY", "RECLAIMED", "WICK_RECLAIMED"}
    )
    setup_15m_acceptable = fifteen in {
        "HEALTHY",
        "RECLAIMED",
        "WICK_RECLAIMED",
        "NEUTRAL",
    }
    flow_strong = flow == "STRONG"
    flow_recovering = flow in {"STRONG", "RECOVERING"}
    flow_weak = flow in {"WEAK", "COLLAPSE"}
    flow_collapse = flow == "COLLAPSE"
    rs_confirmed = bool(rs.get("available") and rs.get("stable_or_improving"))
    rs_weak = bool(rs.get("available") and (rs.get("weak") or rs.get("deteriorating")))
    sonar_supportive = bool(sonar_features.get("supportive"))
    sonar_reaccel = bool(sonar_features.get("reacceleration"))

    severe_structure_degradation = one_h == "BROKEN"
    setup_degraded = bool(
        severe_structure_degradation
        or (
            one_h == "DEGRADED"
            and (fifteen in {"FAILED_RECLAIM", "BROKEN_PENDING_RECLAIM"} or flow_weak)
        )
        or (
            fifteen == "FAILED_RECLAIM"
            and flow_weak
            and rs_weak
        )
        or (
            flow_collapse
            and rs_weak
            and not structure_accepted
        )
    )
    if setup_degraded:
        base["state"] = "SETUP_DEGRADED"
        base["confidence"] = "HIGH" if severe_structure_degradation else "MEDIUM"
        reasons = ["WATCH_SETUP_DEGRADATION"]
        if severe_structure_degradation:
            reasons += ["1H_SHADOW_STRUCTURE_BROKEN", "NOT_CANONICAL_INVALIDATION"]
        if one_h == "DEGRADED":
            reasons.append("1H_SHADOW_STRUCTURE_DEGRADED")
        if fifteen == "FAILED_RECLAIM":
            reasons.append("15M_FAILED_RECLAIM")
        elif fifteen == "BROKEN_PENDING_RECLAIM":
            reasons.append("15M_PENDING_RECLAIM")
        if flow_weak:
            reasons.append("IMMEDIATE_FLOW_WEAK")
        if rs_weak:
            reasons.append("RELATIVE_STRENGTH_WEAK")
        if reservoir.get("weakening"):
            reasons.append("RESERVOIR_WEAKENING_SECONDARY")
        base["reason_codes"] = reasons
        return base

    ignition_active = bool(
        structure_accepted
        and flow_strong
        and rs_confirmed
        and sonar_supportive
        and sonar_reaccel
    )
    if ignition_active:
        base["state"] = "IGNITION_ACTIVE"
        base["confidence"] = "MEDIUM"
        base["reason_codes"] = [
            "1H_15M_STRUCTURE_ACCEPTED",
            "5M_FLOW_STRONG",
            "RS_STABLE_OR_IMPROVING",
            "INTERNAL_SONAR_REACCELERATION",
            "WATCH_ADVISORY_NOT_ENTRY_AUTHORITY",
        ]
        if external.get("supportive"):
            base["reason_codes"].append("EXTERNAL_AMPLIFIER_SUPPORTIVE")
        if reservoir.get("supportive"):
            base["reason_codes"].append("RESERVOIR_SUPPORTIVE_SECONDARY")
        return base

    ignition_ready = bool(
        structure_accepted
        and flow_recovering
        and rs_confirmed
        and sonar_supportive
    )
    if ignition_ready:
        base["state"] = "IGNITION_READY"
        base["confidence"] = "MEDIUM"
        base["reason_codes"] = [
            "1H_15M_STRUCTURE_ACCEPTED",
            "5M_FLOW_RECOVERING_OR_STRONG",
            "RS_STABLE_OR_IMPROVING",
            "INTERNAL_SONAR_SUPPORTIVE",
            "REACCELERATION_NOT_YET_CONFIRMED",
            "WATCH_ADVISORY_NOT_ENTRY_AUTHORITY",
        ]
        return base

    building_votes = sum(
        (
            bool(htf_valid and setup_15m_acceptable),
            bool(flow_recovering),
            bool(rs_confirmed),
            bool(sonar_supportive),
        )
    )
    setup_building = bool(
        htf_valid
        and setup_15m_acceptable
        and not flow_collapse
        and not rs_weak
        and building_votes >= 2
    )
    if setup_building:
        base["state"] = "SETUP_BUILDING"
        base["confidence"] = "MEDIUM" if not missing else "LOW"
        reasons = ["WATCH_SETUP_BUILDING"]
        if htf_valid and setup_15m_acceptable:
            reasons.append("STRUCTURE_NOT_BROKEN")
        if flow_recovering:
            reasons.append("5M_FLOW_RECOVERING")
        if rs_confirmed:
            reasons.append("RS_STABLE_OR_IMPROVING")
        if sonar_supportive:
            reasons.append("INTERNAL_SONAR_SUPPORTIVE")
        if missing:
            reasons.append("CORE_FEATURES_PARTIAL")
        base["reason_codes"] = reasons
        return base

    base["state"] = "WATCHING"
    base["confidence"] = "LOW" if missing else "MEDIUM"
    base["reason_codes"] = ["NO_MATERIAL_WATCH_TRANSITION"]
    if missing:
        base["reason_codes"].append("CORE_FEATURES_PARTIAL")
    if one_h in {"HEALTHY", "NEUTRAL"}:
        base["reason_codes"].append("HTF_NOT_BROKEN")
    if fifteen == "BROKEN_PENDING_RECLAIM":
        base["reason_codes"].append("WAITING_15M_RECLAIM")
    return base


__all__ = [
    "FocusedPositionWatchStateError",
    "MODEL",
    "SCHEMA_VERSION",
    "STATE_SET",
    "WATCH_THRESHOLDS",
    "evaluate_watch_state",
]
