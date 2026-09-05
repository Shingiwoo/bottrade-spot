from __future__ import annotations

"""Research-only rise-profile classifier for Spot V4.

Decision profile assignment is strictly point-in-time. Post-detection MFE/MAE
is accepted only by the realized-outcome helpers used for evaluation and never
enters ``classify_decision_profile``.
"""

from collections import Counter
import math
from typing import Any, Mapping

from screener_v33.spot_v4.strategy_matrix_shadow import evaluate_matrix

MODEL = "SPOT_V4_RISE_PROFILE_SHADOW_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"
POLICY_BASIS = "POINT_IN_TIME_STRATEGY_MATRIX_PROFILE_HYPOTHESIS_V1"

PROFILES = (
    "FAST_EXPLOSIVE",
    "PULLBACK_EXPANSION",
    "CONTINUATION_TREND",
    "SWING_EXPANSION",
    "MAJOR_MOVER_CANDIDATE",
    "NO_EDGE_UNCLASSIFIED",
)

# Primary-profile precedence resolves intentional Strategy Matrix overlap.
# Persistent/swing evidence outranks short-horizon profiles. On a FAST
# momentum/breakout + pullback overlap without higher-timeframe persistence,
# FAST_EXPLOSIVE is primary because the execution model must not wait for a
# deeper pullback and miss the fresh impulse. The pullback profile remains in
# candidate_profiles as secondary evidence.
PROFILE_PRECEDENCE = (
    "MAJOR_MOVER_CANDIDATE",
    "SWING_EXPANSION",
    "CONTINUATION_TREND",
    "FAST_EXPLOSIVE",
    "PULLBACK_EXPANSION",
)

PROFILE_ENTRY_MODEL = {
    "FAST_EXPLOSIVE": "CURRENT_OR_SHALLOW_RETEST",
    "PULLBACK_EXPANSION": "PENDING_PULLBACK_OR_RECLAIM",
    "CONTINUATION_TREND": "RETEST_OR_EMA_ACCEPTANCE",
    "SWING_EXPANSION": "PERSISTENT_HTF_PULLBACK_OR_RETEST",
    "MAJOR_MOVER_CANDIDATE": "BASE_BREAK_RETEST_WITH_RUNNER",
    "NO_EDGE_UNCLASSIFIED": "NO_SIGNAL",
}

REALIZED_BUCKETS = (
    "LT_2",
    "MOVE_2_4",
    "MOVE_4_8",
    "MOVE_8_20",
    "MOVE_20_50",
    "MOVE_50_PLUS",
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


def _matched_cells(matrix: Mapping[str, Mapping[str, Any]]) -> list[str]:
    return sorted(
        str(cell)
        for cell, result in matrix.items()
        if isinstance(result, Mapping) and bool(result.get("matched"))
    )


def _add_candidate(
    candidates: dict[str, dict[str, Any]],
    profile: str,
    *,
    support: list[str],
    overlays: list[str] | None = None,
) -> None:
    candidates[profile] = {
        "profile": profile,
        "entry_model": PROFILE_ENTRY_MODEL[profile],
        "support": sorted(set(support)),
        "overlays": sorted(set(overlays or [])),
    }


def classify_decision_profile(facts: Mapping[str, Any]) -> dict[str, Any]:
    """Classify a candidate without any outcome fields or future market data."""

    matrix = evaluate_matrix(facts)
    matched = _matched_cells(matrix)
    matched_set = set(matched)
    candidates: dict[str, dict[str, Any]] = {}

    rs1h = _float(facts.get("rs_1h_vs_btc_pp"))
    rs4h = _float(facts.get("rs_4h_vs_btc_pp"))
    ema15 = _int(facts.get("ema15_hold"))
    fill_move = _float(facts.get("fill_move_pct"))
    macro_regime = str(facts.get("macro_regime") or "")

    common_overlays: list[str] = []
    if macro_regime == "BTC_NEUTRAL_USDTD_FALLING":
        common_overlays.append("MACRO_FAVORABLE_USDTD_FALLING")
    if rs4h is not None and rs4h >= 4.0:
        common_overlays.append("RS4H_STRONG")
    if ema15 is not None and ema15 >= 8:
        common_overlays.append("EMA15_PERSISTENT")
    if fill_move is not None and fill_move > 4.0:
        common_overlays.append("MOVE_ALREADY_CONSUMED_GT4")

    if {"FAST_MOMENTUM", "FAST_BREAKOUT"} & matched_set:
        support = sorted({"FAST_MOMENTUM", "FAST_BREAKOUT"} & matched_set)
        if rs1h is not None and rs1h >= 3.0:
            support.append("RS1H_GE_3")
        if rs4h is not None and rs4h >= 3.0:
            support.append("RS4H_GE_3")
        _add_candidate(
            candidates,
            "FAST_EXPLOSIVE",
            support=support,
            overlays=common_overlays,
        )

    pullback_cells = {
        "FAST_PULLBACK",
        "MEDIUM_PULLBACK",
        "SWING_PULLBACK",
    } & matched_set
    if pullback_cells:
        support = sorted(pullback_cells)
        if facts.get("above_ema13_5m") is True:
            support.append("ABOVE_EMA13_5M")
        if ema15 is not None and ema15 >= 4:
            support.append("EMA15_HOLD_GE_4")
        _add_candidate(
            candidates,
            "PULLBACK_EXPANSION",
            support=support,
            overlays=common_overlays,
        )

    trend_cells = {
        "MEDIUM_TREND_FOLLOWING",
        "SWING_TREND_FOLLOWING",
    } & matched_set
    if trend_cells:
        support = sorted(trend_cells)
        if ema15 is not None and ema15 >= 8:
            support.append("EMA15_HOLD_GE_8")
        if rs4h is not None and rs4h >= 3.0:
            support.append("RS4H_GE_3")
        _add_candidate(
            candidates,
            "CONTINUATION_TREND",
            support=support,
            overlays=common_overlays,
        )

    swing_cells = {
        "SWING_BREAKOUT",
        "SWING_PULLBACK",
        "SWING_MOMENTUM",
        "SWING_TREND_FOLLOWING",
    } & matched_set
    if swing_cells:
        support = sorted(swing_cells)
        if ema15 is not None and ema15 >= 8:
            support.append("EMA15_HOLD_GE_8")
        if rs4h is not None and rs4h >= 4.0:
            support.append("RS4H_GE_4")
        _add_candidate(
            candidates,
            "SWING_EXPANSION",
            support=support,
            overlays=common_overlays,
        )

    major_required_cells = {"SWING_MOMENTUM", "SWING_TREND_FOLLOWING"}
    if (
        major_required_cells.issubset(matched_set)
        and rs4h is not None
        and rs4h >= 5.0
        and ema15 is not None
        and ema15 >= 8
    ):
        support = [
            "SWING_MOMENTUM",
            "SWING_TREND_FOLLOWING",
            "RS4H_GE_5",
            "EMA15_HOLD_GE_8",
        ]
        if _float(facts.get("coin_ret_4h_pct")) is not None and float(facts["coin_ret_4h_pct"]) > 0:
            support.append("COIN_RET_4H_POSITIVE")
        _add_candidate(
            candidates,
            "MAJOR_MOVER_CANDIDATE",
            support=support,
            overlays=common_overlays,
        )

    ordered = [profile for profile in PROFILE_PRECEDENCE if profile in candidates]
    primary = ordered[0] if ordered else "NO_EDGE_UNCLASSIFIED"
    if primary == "NO_EDGE_UNCLASSIFIED":
        primary_payload = {
            "profile": primary,
            "entry_model": PROFILE_ENTRY_MODEL[primary],
            "support": [],
            "overlays": common_overlays,
        }
    else:
        primary_payload = candidates[primary]

    support_count = len(primary_payload.get("support") or [])
    if primary == "MAJOR_MOVER_CANDIDATE" or support_count >= 4:
        confidence = "HIGH"
    elif support_count >= 2:
        confidence = "MEDIUM"
    elif primary == "NO_EDGE_UNCLASSIFIED":
        confidence = "NONE"
    else:
        confidence = "LOW"

    return {
        "model": MODEL,
        "policy_basis": POLICY_BASIS,
        "primary_profile": primary,
        "profile_confidence": confidence,
        "entry_model": PROFILE_ENTRY_MODEL[primary],
        "candidate_profiles": [candidates[name] for name in ordered],
        "matched_strategy_cells": matched,
        "profile_support": list(primary_payload.get("support") or []),
        "overlays": list(primary_payload.get("overlays") or []),
        "selection_uses_outcome": False,
        "market_fetch": "NO",
    }


def realized_move_bucket(mfe_pct: Any) -> str | None:
    mfe = _float(mfe_pct)
    if mfe is None:
        return None
    if mfe < 2.0:
        return "LT_2"
    if mfe < 4.0:
        return "MOVE_2_4"
    if mfe < 8.0:
        return "MOVE_4_8"
    if mfe < 20.0:
        return "MOVE_8_20"
    if mfe < 50.0:
        return "MOVE_20_50"
    return "MOVE_50_PLUS"


def realized_outcome_profile(outcome: Mapping[str, Any]) -> dict[str, Any]:
    """Outcome-only truth labels for evaluation; never call from selection."""

    mfe = _float(outcome.get("mfe_pct"))
    mae = _float(outcome.get("mae_pct"))
    if mfe is None or mae is None:
        dominance = "UNKNOWN"
    elif mfe > abs(mae):
        dominance = "UPSIDE_DOMINANT"
    elif mfe < abs(mae):
        dominance = "DOWNSIDE_DOMINANT"
    else:
        dominance = "BALANCED"
    return {
        "realized_move_bucket": realized_move_bucket(mfe),
        "mfe_pct": mfe,
        "mae_pct": mae,
        "excursion_dominance": dominance,
        "hit_2": bool(mfe is not None and mfe >= 2.0),
        "hit_4": bool(mfe is not None and mfe >= 4.0),
        "hit_8": bool(mfe is not None and mfe >= 8.0),
        "hit_20": bool(mfe is not None and mfe >= 20.0),
        "hit_50": bool(mfe is not None and mfe >= 50.0),
        "terminal": bool(outcome.get("terminal")),
        "age_min": _float(outcome.get("age_min")),
        "evaluation_only": True,
    }


def profile_contract() -> dict[str, Any]:
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "policy_basis": POLICY_BASIS,
        "profiles": list(PROFILES),
        "profile_precedence": list(PROFILE_PRECEDENCE),
        "entry_model_mapping": dict(PROFILE_ENTRY_MODEL),
        "realized_move_buckets": list(REALIZED_BUCKETS),
        "profile_assignment_uses_outcome": False,
        "realized_profile_role": "EVALUATION_ONLY",
        "market_fetch": "NO",
        "ready_mutation": False,
        "strategy_mutation": False,
        "telegram_mutation": False,
        "paper_mutation": False,
        "live_order_change": False,
    }


def bucket_counts(rows: list[Mapping[str, Any]]) -> dict[str, int]:
    counts = Counter(
        str(row.get("realized_move_bucket"))
        for row in rows
        if row.get("realized_move_bucket") is not None
    )
    return {bucket: int(counts.get(bucket, 0)) for bucket in REALIZED_BUCKETS}


__all__ = [
    "EXECUTION_EFFECT",
    "MODEL",
    "POLICY_BASIS",
    "PROFILES",
    "PROFILE_ENTRY_MODEL",
    "REALIZED_BUCKETS",
    "SCHEMA_VERSION",
    "bucket_counts",
    "classify_decision_profile",
    "profile_contract",
    "realized_move_bucket",
    "realized_outcome_profile",
]