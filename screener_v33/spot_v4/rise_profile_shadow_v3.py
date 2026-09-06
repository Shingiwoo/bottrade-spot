from __future__ import annotations

"""Research-only companion classifier for Spot V4 Rise Profile Shadow V3.

V3 preserves every non-NO_EDGE V2 decision and only re-examines V2
NO_EDGE rows. The new EARLY_BASE_IGNITION profile is a forward-research
candidate derived from point-in-time forensic evidence. Outcome/MFE/MAE
fields are never consumed by selection.
"""

import math
from typing import Any, Mapping

from screener_v33.spot_v4.rise_profile_shadow_v2 import (
    DECISION_CLASSES as V2_DECISION_CLASSES,
    PROFILE_ENTRY_MODEL as V2_ENTRY_MODEL,
    classify_decision_profile_v2,
)

MODEL = "SPOT_V4_RISE_PROFILE_SHADOW_V3"
SCHEMA_VERSION = "3.0.0"
EXECUTION_EFFECT = "NONE"
POLICY_BASIS = "V2_CONTROL_PLUS_CONTEXT_LAG_RECOVERY_AND_BASE_IGNITION_FORENSIC_V3"

NEW_PROFILES = ("EARLY_BASE_IGNITION",)

PROFILE_ENTRY_MODEL = {
    **dict(V2_ENTRY_MODEL),
    "EARLY_BASE_IGNITION": "PERSISTENT_BASE_WATCH_MICRO_RECLAIM_BOS_RETEST",
}

DECISION_CLASSES = tuple(
    list(V2_DECISION_CLASSES[:-2])
    + ["EARLY_BASE_IGNITION"]
    + list(V2_DECISION_CLASSES[-2:])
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


def _payload(
    *,
    profile: str,
    subtype: str,
    support: list[str],
    confidence: str,
    inherited_v2: Mapping[str, Any],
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
        "matched_strategy_cells": sorted(
            set(str(x) for x in (inherited_v2.get("matched_strategy_cells") or []))
        ),
        "candidate_profiles": [],
        "selection_uses_outcome": False,
        "market_fetch": "NO",
        "v1_primary_profile": inherited_v2.get("v1_primary_profile"),
        "v2_primary_profile": inherited_v2.get("primary_profile"),
        "v3_reclassified_from_v2_no_edge": bool(
            inherited_v2.get("primary_profile") == "NO_EDGE_UNCLASSIFIED"
            and profile != "NO_EDGE_UNCLASSIFIED"
        ),
    }


def classify_decision_profile_v3(facts: Mapping[str, Any]) -> dict[str, Any]:
    """Overlay V3 classification, strictly point-in-time and no-lookahead."""

    v2 = classify_decision_profile_v2(facts)
    v2_primary = str(v2.get("primary_profile") or "NO_EDGE_UNCLASSIFIED")

    # V3 never rewrites a completed V2 profile or V2 DATA_INCOMPLETE state.
    # Context-lag recovery is handled by the V3 runner before freezing.
    if v2_primary != "NO_EDGE_UNCLASSIFIED":
        result = dict(v2)
        result.update(
            {
                "model": MODEL,
                "schema_version": SCHEMA_VERSION,
                "policy_basis": POLICY_BASIS,
                "profile_subtype": "V2_PRESERVED",
                "v2_primary_profile": v2_primary,
                "v3_reclassified_from_v2_no_edge": False,
                "selection_uses_outcome": False,
            }
        )
        return result

    above = facts.get("above_ema13_5m") is True
    ema5 = _int(facts.get("ema5_hold"))
    ema15 = _int(facts.get("ema15_hold"))
    fill_move = _float(facts.get("fill_move_pct"))
    prev1h = _float(facts.get("vs_prev1h_high_pct"))
    ret1 = _float(facts.get("coin_ret_1h_pct"))
    rs4 = _float(facts.get("rs_4h_vs_btc_pp"))

    # New profile candidate: the local EMA trend has not started yet, the
    # detection is still early, 1H return is weak/resetting, while 4H relative
    # strength is non-negative. Historical forensic seed was 3/3 +4 hits and
    # 0/3 +8 hits; therefore this remains LOW-confidence forward research and
    # is never executable at detection. Entry requires future causal reclaim,
    # BOS and retest geometry.
    early_base_ignition = bool(
        not above
        and ema5 is not None
        and ema5 <= 1
        and ema15 is not None
        and ema15 <= 1
        and fill_move is not None
        and -1.0 <= fill_move <= 2.0
        and prev1h is not None
        and -5.0 <= prev1h <= -1.0
        and ret1 is not None
        and -3.0 <= ret1 <= 0.0
        and rs4 is not None
        and 0.0 <= rs4 <= 1.0
    )
    if early_base_ignition:
        return _payload(
            profile="EARLY_BASE_IGNITION",
            subtype="WEAK_LTF_BASE_WITH_NONNEGATIVE_HTF_RS",
            support=[
                "BELOW_EMA13_5M",
                "EMA5_HOLD_LE_1",
                "EMA15_HOLD_LE_1",
                "FILL_MOVE_-1_TO_2",
                "PREV1H_ROOM_1_TO_5",
                "RET1H_-3_TO_0",
                "RS4H_0_TO_1",
                "ENTRY_REQUIRES_FUTURE_RECLAIM_BOS",
            ],
            confidence="LOW",
            inherited_v2=v2,
        )

    result = dict(v2)
    result.update(
        {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "policy_basis": POLICY_BASIS,
            "profile_subtype": "V3_STILL_NO_EDGE",
            "v2_primary_profile": "NO_EDGE_UNCLASSIFIED",
            "v3_reclassified_from_v2_no_edge": False,
            "selection_uses_outcome": False,
        }
    )
    return result


def profile_contract_v3() -> dict[str, Any]:
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "policy_basis": POLICY_BASIS,
        "v2_non_no_edge_profiles_preserved": True,
        "v2_no_edge_only_reclassification": True,
        "new_profiles": list(NEW_PROFILES),
        "decision_classes": list(DECISION_CLASSES),
        "early_base_ignition_status": "FORWARD_RESEARCH_ONLY_WAIT_SAMPLE",
        "early_base_ignition_historical_seed_n": 3,
        "early_base_ignition_historical_seed_plus4_hits": 3,
        "early_base_ignition_historical_seed_plus8_hits": 0,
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
    "classify_decision_profile_v3",
    "profile_contract_v3",
]
