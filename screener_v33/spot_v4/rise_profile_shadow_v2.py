from __future__ import annotations

"""Research-only companion classifier for Spot V4 Rise Profile Shadow V2.

V2 never mutates a valid V1 profile. It only re-examines V1 NO_EDGE rows using
point-in-time evidence. Outcome/MFE/MAE fields are never consumed by selection.
"""

import math
from typing import Any, Mapping

from screener_v33.spot_v4.rise_profile_shadow import (
    PROFILE_ENTRY_MODEL as V1_ENTRY_MODEL,
    classify_decision_profile as classify_v1,
)

MODEL = "SPOT_V4_RISE_PROFILE_SHADOW_V2"
SCHEMA_VERSION = "2.0.0"
EXECUTION_EFFECT = "NONE"
POLICY_BASIS = "V1_CONTROL_PLUS_FALSE_NEGATIVE_FORENSIC_OVERLAY_V2"

NEW_PROFILES = (
    "REVERSAL_IGNITION",
    "DELAYED_IGNITION",
)

PROFILE_ENTRY_MODEL = {
    **dict(V1_ENTRY_MODEL),
    "REVERSAL_IGNITION": "MICRO_RECLAIM_BOS_SHALLOW_RETEST",
    "DELAYED_IGNITION": "PERSISTENT_WATCH_ACCELERATION_RECLAIM_BOS_NEW_GEOMETRY",
    "DATA_INCOMPLETE": "NO_SIGNAL_DATA_INCOMPLETE",
}

DECISION_CLASSES = (
    "FAST_EXPLOSIVE",
    "PULLBACK_EXPANSION",
    "CONTINUATION_TREND",
    "SWING_EXPANSION",
    "MAJOR_MOVER_CANDIDATE",
    "REVERSAL_IGNITION",
    "DELAYED_IGNITION",
    "DATA_INCOMPLETE",
    "NO_EDGE_UNCLASSIFIED",
)

CORE_COMPLETENESS_FIELDS = (
    "above_ema13_5m",
    "ema5_hold",
    "ema15_hold",
    "rs_1h_vs_btc_pp",
    "rs_4h_vs_btc_pp",
)


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _int(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _missing_core(facts: Mapping[str, Any]) -> list[str]:
    return [field for field in CORE_COMPLETENESS_FIELDS if facts.get(field) is None]


def _payload(
    *,
    profile: str,
    subtype: str,
    support: list[str],
    confidence: str = "MEDIUM",
    matched_cells: list[str] | None = None,
    inherited_v1: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "policy_basis": POLICY_BASIS,
        "primary_profile": profile,
        "profile_subtype": subtype,
        "profile_confidence": confidence,
        "entry_model": PROFILE_ENTRY_MODEL[profile],
        "profile_support": sorted(set(support)),
        "matched_strategy_cells": sorted(set(matched_cells or [])),
        "candidate_profiles": [],
        "selection_uses_outcome": False,
        "market_fetch": "NO",
        "v1_primary_profile": (
            inherited_v1.get("primary_profile") if isinstance(inherited_v1, Mapping) else None
        ),
        "v2_reclassified_from_v1_no_edge": bool(
            isinstance(inherited_v1, Mapping)
            and inherited_v1.get("primary_profile") == "NO_EDGE_UNCLASSIFIED"
            and profile != "NO_EDGE_UNCLASSIFIED"
        ),
    }


def classify_decision_profile_v2(facts: Mapping[str, Any]) -> dict[str, Any]:
    """Overlay V2 classification, strictly point-in-time and no-lookahead."""

    v1 = classify_v1(facts)
    v1_primary = str(v1.get("primary_profile") or "NO_EDGE_UNCLASSIFIED")
    matched_cells = [str(x) for x in (v1.get("matched_strategy_cells") or [])]

    # Preserve every valid V1 decision. V2 is an A/B companion, not a rewrite.
    if v1_primary != "NO_EDGE_UNCLASSIFIED":
        result = dict(v1)
        result.update(
            {
                "model": MODEL,
                "schema_version": SCHEMA_VERSION,
                "policy_basis": POLICY_BASIS,
                "profile_subtype": "V1_PRESERVED",
                "v1_primary_profile": v1_primary,
                "v2_reclassified_from_v1_no_edge": False,
                "selection_uses_outcome": False,
            }
        )
        return result

    # Missing point-in-time context is not NO_EDGE. Freeze the missingness itself.
    missing = _missing_core(facts)
    if missing:
        return _payload(
            profile="DATA_INCOMPLETE",
            subtype="MISSING_CORE_POINT_IN_TIME_FEATURES",
            support=[f"MISSING:{field}" for field in missing],
            confidence="NONE",
            matched_cells=matched_cells,
            inherited_v1=v1,
        )

    above = facts.get("above_ema13_5m") is True
    hl = facts.get("higher_low_5m") is True
    ema5 = _int(facts.get("ema5_hold"))
    ema15 = _int(facts.get("ema15_hold"))
    fill_move = _float(facts.get("fill_move_pct"))
    dist = _float(facts.get("dist_ema13_5m_pct"))
    prev1h = _float(facts.get("vs_prev1h_high_pct"))
    ret1 = _float(facts.get("coin_ret_1h_pct"))
    ret4 = _float(facts.get("coin_ret_4h_pct"))
    rs1 = _float(facts.get("rs_1h_vs_btc_pp"))
    rs4 = _float(facts.get("rs_4h_vs_btc_pp"))

    # Proven mapping hole from forensic: MEDIUM_MOMENTUM matched Strategy Matrix
    # but had no V1 Rise Profile mapping. Entry semantics remain momentum-style.
    if "MEDIUM_MOMENTUM" in matched_cells:
        return _payload(
            profile="FAST_EXPLOSIVE",
            subtype="MEDIUM_MOMENTUM_DIRECT_MAP",
            support=["MEDIUM_MOMENTUM", "V1_MAPPING_HOLE_CLOSED"],
            confidence="MEDIUM",
            matched_cells=matched_cells,
            inherited_v1=v1,
        )

    # New profile 1: deep reset / capitulation state. This is only a research
    # candidate; actual entry still requires future causal reclaim/BOS geometry.
    extreme_reset = bool(
        (fill_move is not None and fill_move <= -8.0)
        or (ret1 is not None and ret1 <= -8.0)
        or (ret4 is not None and ret4 <= -8.0)
    )
    weak_structure = bool((ema5 or 0) <= 1 and (ema15 or 0) <= 1)
    if extreme_reset and weak_structure:
        support = ["EXTREME_RESET", "EMA_PERSISTENCE_WEAK"]
        if not above:
            support.append("BELOW_EMA13_5M")
        if fill_move is not None and fill_move <= -8.0:
            support.append("FILL_MOVE_LE_-8")
        if ret1 is not None and ret1 <= -8.0:
            support.append("RET1H_LE_-8")
        if ret4 is not None and ret4 <= -8.0:
            support.append("RET4H_LE_-8")
        return _payload(
            profile="REVERSAL_IGNITION",
            subtype="DEEP_RESET_CAPITULATION",
            support=support,
            confidence="MEDIUM",
            matched_cells=matched_cells,
            inherited_v1=v1,
        )

    # Existing-profile bridge: persistent trend structure with positive HTF
    # return but RS just below the V1 threshold. This does not create a new
    # profile; it tags the false-negative subtype for forward comparison.
    if (
        above
        and ema15 is not None
        and ema15 >= 8
        and ret4 is not None
        and ret4 > 0.0
        and rs4 is not None
        and 1.5 <= rs4 < 3.0
    ):
        return _payload(
            profile="CONTINUATION_TREND",
            subtype="PERSISTENT_STRUCTURE_SUBTHRESHOLD_RS",
            support=["EMA15_HOLD_GE_8", "RET4H_POSITIVE", "RS4H_1P5_TO_LT3"],
            confidence="MEDIUM",
            matched_cells=matched_cells,
            inherited_v1=v1,
        )

    # Existing-profile bridge: clean short-horizon momentum with RS narrowly
    # below the old hard threshold.
    if (
        above
        and hl
        and ema5 is not None
        and ema5 >= 3
        and rs1 is not None
        and rs1 >= 2.0
        and rs4 is not None
        and 2.0 <= rs4 < 3.0
    ):
        return _payload(
            profile="FAST_EXPLOSIVE",
            subtype="SUBTHRESHOLD_RELATIVE_STRENGTH",
            support=["ABOVE_EMA13_5M", "HIGHER_LOW_5M", "RS1H_GE_2", "RS4H_2_TO_LT3"],
            confidence="MEDIUM",
            matched_cells=matched_cells,
            inherited_v1=v1,
        )

    # Existing-profile bridge: deeper pullback than V1 geometry allowed, while
    # short-term structure is already constructive. Entry remains pullback/reclaim.
    if (
        above
        and ema5 is not None
        and ema5 >= 4
        and ret1 is not None
        and ret1 > 0.0
        and dist is not None
        and -5.0 <= dist <= 1.5
        and (hl or (ema15 is not None and ema15 >= 4))
    ):
        return _payload(
            profile="PULLBACK_EXPANSION",
            subtype="DEEP_OR_DELAYED_PULLBACK",
            support=["ABOVE_EMA13_5M", "EMA5_HOLD_GE_4", "RET1H_POSITIVE", "DEEP_PULLBACK_GEOMETRY"],
            confidence="MEDIUM",
            matched_cells=matched_cells,
            inherited_v1=v1,
        )

    # New profile 2: early discovery before momentum is mature. The candidate
    # is deliberately not executable at detection; it must remain persistent
    # until acceleration/reclaim/BOS produces new geometry.
    if (
        prev1h is not None
        and prev1h <= -4.0
        and rs4 is not None
        and 0.5 <= rs4 < 3.0
        and ret4 is not None
        and ret4 > 0.0
        and (hl or above or (ema15 is not None and ema15 >= 1))
    ):
        support = ["FAR_BELOW_PREV1H_HIGH", "RS4H_POSITIVE_SUBTHRESHOLD", "RET4H_POSITIVE"]
        if hl:
            support.append("HIGHER_LOW_5M")
        if above:
            support.append("ABOVE_EMA13_5M")
        if ema15 is not None and ema15 >= 1:
            support.append("EMA15_STRUCTURE_SEED")
        return _payload(
            profile="DELAYED_IGNITION",
            subtype="EARLY_DISCOVERY_PRE_ACCELERATION",
            support=support,
            confidence="MEDIUM",
            matched_cells=matched_cells,
            inherited_v1=v1,
        )

    result = dict(v1)
    result.update(
        {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "policy_basis": POLICY_BASIS,
            "profile_subtype": "V2_STILL_NO_EDGE",
            "v1_primary_profile": "NO_EDGE_UNCLASSIFIED",
            "v2_reclassified_from_v1_no_edge": False,
            "selection_uses_outcome": False,
        }
    )
    return result


def profile_contract_v2() -> dict[str, Any]:
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "policy_basis": POLICY_BASIS,
        "v1_valid_profiles_preserved": True,
        "v1_no_edge_only_reclassification": True,
        "new_profiles": list(NEW_PROFILES),
        "decision_classes": list(DECISION_CLASSES),
        "data_incomplete_is_rise_profile": False,
        "profile_assignment_uses_outcome": False,
        "outcome_feedback": "FORBIDDEN",
        "forward_registration_immutable": True,
        "historical_backfill": False,
        "market_fetch": "NO",
        "ready_mutation": False,
        "strategy_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "entry_model_mapping": dict(PROFILE_ENTRY_MODEL),
    }


__all__ = [
    "DECISION_CLASSES",
    "EXECUTION_EFFECT",
    "MODEL",
    "NEW_PROFILES",
    "POLICY_BASIS",
    "PROFILE_ENTRY_MODEL",
    "SCHEMA_VERSION",
    "classify_decision_profile_v2",
    "profile_contract_v2",
]
