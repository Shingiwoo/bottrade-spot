from __future__ import annotations

"""Exact-generation causal evidence producer for Phase-6 Final Qualification.

This module closes the Phase-6 input gap without using symbol-only joins,
future outcomes, or legacy detection ownership.  For each *current* Phase-5
ENTRYABLE_RESEARCH_CANDIDATE it recomputes Strategy Matrix + Rise Profile
research evidence from closed Spot candles bounded by the exact Phase-2 market
context timestamp, then binds the result to:

    opportunity_id + generation_id + market_context_id

The output is research evidence only.  It has no READY, Paper, Telegram, BE, or
live-order authority.
"""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import UTC, datetime
import math
from typing import Any, Mapping

from screener_v33.spot_v4.dual_invalidation_v1 import build_native_htf_invalidation_candidates
from screener_v33.spot_v4.lane_native_compatibility_v1 import evaluate_lane_native_compatibility, evaluate_bias_regime, evaluate_confirmation_role, evaluate_trigger_role
from screener_v33.spot_v4.native_htf_structure_v1 import build_native_htf_structure, build_native_weekly_structure_v1
from screener_v33.spot_v4.strategy_matrix_shadow import evaluate_matrix

MODEL = "SPOT_V4_FINAL_QUALIFICATION_EVIDENCE_V1"
SCHEMA_VERSION = "2.0.0"
ENTRY_MODEL = "SPOT_V4_FINAL_ENTRY_POLICY_RESEARCH_V1"
MARKET_MODEL = "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1"

EXECUTION_EFFECT = "NONE"
DECISION_AUTHORITY = "RESEARCH_EVIDENCE_ONLY"
MIN_ROOM_PCT = 4.0
DEFAULT_EVIDENCE_WORKERS = 6
MAX_EVIDENCE_WORKERS = 8

# Research-reviewable Strategy Matrix coverage. The three reversal cells remain
# fail-closed because the current matrix contract marks their causal evidence
# under-specified. Reviewability here is NOT canonical promotion.
REVIEWABLE_CELLS = frozenset({
    "FAST_BREAKOUT",
    "FAST_PULLBACK",
    "FAST_MOMENTUM",
    "MEDIUM_BREAKOUT",
    "MEDIUM_PULLBACK",
    "MEDIUM_MOMENTUM",
    "MEDIUM_TREND_FOLLOWING",
    "SWING_BREAKOUT",
    "SWING_PULLBACK",
    "SWING_MOMENTUM",
    "SWING_TREND_FOLLOWING",
})
CELL_PRIORITY = {
    "FAST_MOMENTUM": 10,
    "FAST_BREAKOUT": 11,
    "FAST_PULLBACK": 12,
    "MEDIUM_MOMENTUM": 20,
    "MEDIUM_BREAKOUT": 21,
    "MEDIUM_PULLBACK": 22,
    "MEDIUM_TREND_FOLLOWING": 23,
    "SWING_MOMENTUM": 30,
    "SWING_BREAKOUT": 31,
    "SWING_PULLBACK": 32,
    "SWING_TREND_FOLLOWING": 33,
}
EXPANSION_CONTINUATION_FAMILIES = frozenset({
    "BREAKOUT",
    "MOMENTUM",
    "TREND_FOLLOWING",
})

# Research-only structural-risk ceilings. They are consumed by Phase 6 as
# identity-scoped evidence, not promoted canonical sizing/leverage policy.
LANE_RISK_MAX_PCT = {
    "FAST": 2.5,
    "MEDIUM": 3.5,
    "SWING": 5.0,
}

INVALID_PROFILE_IDS = frozenset({
    "",
    "NO_EDGE_UNCLASSIFIED",
    "DATA_INCOMPLETE",
})

PROFILE_PRECEDENCE = (
    "MAJOR_MOVER_CANDIDATE",
    "SWING_EXPANSION",
    "CONTINUATION_TREND",
    "FAST_EXPLOSIVE",
    "PULLBACK_EXPANSION",
)


def _classify_profile(matched_cells: list[str], facts: Mapping[str, Any]) -> dict[str, Any]:
    """Point-in-time Strategy-Matrix profile hypothesis.

    The policy consumes only current causal facts and already-matched strategy
    cells. Outcome fields are not accepted.
    """
    matched = set(str(cell) for cell in matched_cells)
    candidates: dict[str, list[str]] = {}

    if {"FAST_MOMENTUM", "FAST_BREAKOUT"} & matched:
        candidates["FAST_EXPLOSIVE"] = sorted(
            {"FAST_MOMENTUM", "FAST_BREAKOUT"} & matched
        )

    pullback = {"FAST_PULLBACK", "MEDIUM_PULLBACK", "SWING_PULLBACK"} & matched
    if pullback:
        candidates["PULLBACK_EXPANSION"] = sorted(pullback)

    trend = {"MEDIUM_TREND_FOLLOWING", "SWING_TREND_FOLLOWING"} & matched
    if trend:
        candidates["CONTINUATION_TREND"] = sorted(trend)

    swing = {
        "SWING_BREAKOUT",
        "SWING_PULLBACK",
        "SWING_MOMENTUM",
        "SWING_TREND_FOLLOWING",
    } & matched
    if swing:
        candidates["SWING_EXPANSION"] = sorted(swing)

    rs4 = _float(facts.get("rs_4h_vs_btc_pp"))
    ema15 = int(facts.get("ema15_hold") or 0)
    if (
        {"SWING_MOMENTUM", "SWING_TREND_FOLLOWING"}.issubset(matched)
        and rs4 is not None
        and rs4 >= 5.0
        and ema15 >= 8
    ):
        candidates["MAJOR_MOVER_CANDIDATE"] = [
            "SWING_MOMENTUM",
            "SWING_TREND_FOLLOWING",
            "RS4H_GE_5",
            "EMA15_HOLD_GE_8",
        ]

    primary = next(
        (profile for profile in PROFILE_PRECEDENCE if profile in candidates),
        "NO_EDGE_UNCLASSIFIED",
    )
    support = candidates.get(primary, [])
    confidence = (
        "HIGH"
        if primary == "MAJOR_MOVER_CANDIDATE" or len(support) >= 4
        else "MEDIUM"
        if len(support) >= 2
        else "LOW"
        if support
        else "NONE"
    )
    return {
        "primary_profile": primary,
        "profile_confidence": confidence,
        "profile_support": support,
        "candidate_profiles": [
            profile for profile in PROFILE_PRECEDENCE if profile in candidates
        ],
        "selection_uses_outcome": False,
        "policy_basis": "POINT_IN_TIME_STRATEGY_MATRIX_PROFILE_HYPOTHESIS_V1",
    }


OPPORTUNITY_MUTATION = False
MARKET_CONTEXT_MUTATION = False
STRATEGY_MUTATION = False
ENTRY_MUTATION = False
INVALIDATION_MUTATION = False
TARGET_MUTATION = False
READY_MUTATION = False
PAPER_MUTATION = False
TELEGRAM_MUTATION = False
BE_MUTATION = False
LIVE_ORDER_CHANGE = False


def _parse_dt(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        dt = value
    else:
        try:
            dt = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
        except (TypeError, ValueError):
            return None
    if dt.tzinfo is None or dt.utcoffset() is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _iso(value: Any) -> str | None:
    dt = _parse_dt(value)
    return dt.isoformat().replace("+00:00", "Z") if dt else None


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _ema(values: list[float], period: int = 13) -> list[float]:
    if not values:
        return []
    alpha = 2.0 / (period + 1.0)
    output = [float(values[0])]
    for value in values[1:]:
        output.append(alpha * float(value) + (1.0 - alpha) * output[-1])
    return output


def _hold_above_ema(closes: list[float], period: int = 13) -> tuple[int, float | None]:
    series = _ema(closes, period)
    if not series:
        return 0, None
    hold = 0
    for close, avg in zip(reversed(closes), reversed(series)):
        if close >= avg:
            hold += 1
        else:
            break
    return hold, series[-1]


def _frame_values(frame: Any, column: str) -> list[float]:
    if frame is None or getattr(frame, "empty", True):
        return []
    return [float(value) for value in frame[column].tolist()]


def _frame_latest_close_time(frame: Any) -> datetime | None:
    if frame is None or getattr(frame, "empty", True) or "close_time" not in frame:
        return None
    value = frame["close_time"].iloc[-1]
    if hasattr(value, "to_pydatetime"):
        value = value.to_pydatetime()
    return _parse_dt(value)


def _split_cell(cell: str) -> tuple[str, str]:
    value = str(cell or "").upper().strip()
    for lane in ("FAST", "MEDIUM", "SWING"):
        prefix = lane + "_"
        if value.startswith(prefix):
            return lane, value[len(prefix):]
    return "UNKNOWN", value


def _reviewable_owner(matched_cells: list[str]) -> dict[str, Any]:
    reviewable = sorted({cell for cell in matched_cells if cell in REVIEWABLE_CELLS})
    base = {
        "reviewable_matches": reviewable,
        "primary_cell": None,
        "lane": None,
        "strategy_id": None,
        "candidate_lane": None,
        "candidate_strategy_id": None,
        "lane_structure_compatibility": None,
        "owner_conflict": None,
        "owner_policy": "STRATEGY_MATRIX_PROMOTION_ARBITRATOR_V2_FROZEN_2026_09_10",
    }
    if not reviewable:
        base["owner_conflict"] = "NO_REVIEWABLE_MATCH"
        return base

    families = {_split_cell(cell)[1] for cell in reviewable}
    if (
        len(families) > 1
        and not families.issubset(EXPANSION_CONTINUATION_FAMILIES)
    ):
        base["owner_conflict"] = "INCOMPATIBLE_REVIEWABLE_STRATEGY_FAMILIES"
        return base

    unranked = [cell for cell in reviewable if cell not in CELL_PRIORITY]
    if unranked:
        base["owner_conflict"] = "REVIEWABLE_CELL_MISSING_STATIC_OWNER_PRIORITY"
        return base

    primary = min(reviewable, key=lambda cell: (CELL_PRIORITY[cell], cell))
    lane, strategy = _split_cell(primary)
    base.update({
        "primary_cell": primary,
        "lane": lane,
        "strategy_id": strategy,
        "owner_conflict": "NONE",
        "priority_rank": CELL_PRIORITY[primary],
    })
    return base


def _pre_arbitration_lane_native_diagnostics(
    *,
    matched_cells: list[str],
    side: Any,
    native_htf_structure: Mapping[str, Any] | None,
) -> dict[str, Any]:
    """Evaluate every matched Lane before global arbitration, research-only.

    This preserves each causal Lane hypothesis long enough to receive its
    existing native compatibility verdict.  It never creates a second owner,
    never selects READY, and does not extend SWING beyond the currently owned
    native gate: 1W bias and 4H trigger remain downstream selected-lane roles.
    """
    lanes: dict[str, Any] = {}
    for lane in ("FAST", "MEDIUM", "SWING"):
        lane_cells = sorted(
            cell for cell in matched_cells
            if cell in REVIEWABLE_CELLS and _split_cell(cell)[0] == lane
        )
        if not lane_cells:
            lanes[lane] = {
                "matched": False,
                "matched_cells": [],
                "lane_local_primary_cell": None,
                "lane_local_strategy_id": None,
                "lane_local_owner_conflict": "NO_REVIEWABLE_MATCH",
                "native_compatibility": None,
                "verdict": "NOT_MATCHED",
                "decision_authority": "NONE",
                "canonical_owner_mutation": False,
                "ready_mutation": False,
            }
            continue

        lane_owner = _reviewable_owner(lane_cells)
        compatibility = evaluate_lane_native_compatibility(
            candidate_lane=lane,
            side=side,
            native_htf_structure=native_htf_structure,
        )
        owner_conflict = str(lane_owner.get("owner_conflict") or "")
        if owner_conflict != "NONE":
            verdict = "WAIT_STRATEGY_FAMILY"
        elif compatibility.get("compatible") is True:
            verdict = (
                "MATRIX_HYPOTHESIS_VALID_NATIVE_GATE_NOT_REQUIRED"
                if lane == "FAST"
                else "NATIVE_COMPATIBLE"
            )
        else:
            verdict = str(compatibility.get("status") or "WAIT_LANE_STRUCTURE")

        row = {
            "matched": True,
            "matched_cells": lane_cells,
            "lane_local_primary_cell": lane_owner.get("primary_cell"),
            "lane_local_strategy_id": lane_owner.get("strategy_id"),
            "lane_local_owner_conflict": owner_conflict,
            "native_compatibility": compatibility,
            "verdict": verdict,
            "complete_trade_qualification": False,
            "decision_authority": "NONE",
            "canonical_owner_mutation": False,
            "ready_mutation": False,
        }
        if lane == "SWING":
            row.update({
                "weekly_bias_evaluated_here": False,
                "entry_trigger_4h_evaluated_here": False,
                "complete_swing_contract": False,
                "downstream_roles": ["1w_bias", "4h_entry_trigger"],
            })
        lanes[lane] = row

    return {
        "model": "SPOT_V4_PRE_ARBITRATION_LANE_NATIVE_DIAGNOSTICS_V1",
        "schema_version": "1.0.0",
        "scope": "QIN_EXISTING_OWNER_RESEARCH_DIAGNOSTIC_ONLY",
        "evaluated_before_global_arbitration": True,
        "full_lane_trade_qualification": False,
        "single_canonical_owner_preserved": True,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "canonical_owner_mutation": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "lanes": lanes,
    }


def _context_compatible(market: Mapping[str, Any]) -> tuple[bool, list[str]]:
    reasons: list[str] = []
    if market.get("context_complete") is not True or market.get("causal_boundary_verified") is not True:
        reasons.append("MARKET_CONTEXT_NOT_CAUSAL_COMPLETE")

    btc = market.get("btc") if isinstance(market.get("btc"), Mapping) else {}
    btc_state = str(btc.get("btc_stress_state") or "")
    if btc_state == "STRESS":
        reasons.append("BTC_STRESS")

    macro = str(market.get("macro_regime") or "")
    if macro.endswith("_USDTD_RISING"):
        reasons.append("USDTD_RISING")

    return not reasons, reasons


def _room_pct(market: Mapping[str, Any]) -> tuple[float | None, dict[str, Any]]:
    coin = market.get("coin_context") if isinstance(market.get("coin_context"), Mapping) else {}
    from_4h_high = _float(coin.get("from_4h_high_pct"))
    room_4h = max(0.0, -from_4h_high) if from_4h_high is not None else None
    return room_4h, {
        "policy": "CAUSAL_ROOM_TO_CURRENT_4H_HIGH_V1",
        "from_4h_high_pct": from_4h_high,
        "room_to_4h_high_pct": room_4h,
        "minimum_room_pct": MIN_ROOM_PCT,
        "room_gate_pass": bool(room_4h is not None and room_4h + 1e-12 >= MIN_ROOM_PCT),
    }


def _facts_from_closed_frames(
    *,
    client: Any,
    row: Mapping[str, Any],
    market: Mapping[str, Any],
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    symbol = str(row.get("symbol") or "").upper().strip()
    as_of = _parse_dt(market.get("market_data_as_of"))
    if not symbol or as_of is None:
        return None, {"status": "WAIT_FEATURES", "error": "SYMBOL_OR_MARKET_AS_OF_MISSING"}

    import pandas as pd

    try:
        frame5 = client.get_klines(symbol, "5m", 100, as_of=pd.Timestamp(as_of))
        frame15 = client.get_klines(symbol, "15m", 60, as_of=pd.Timestamp(as_of))
    except Exception as exc:
        return None, {
            "status": "WAIT_FEATURES",
            "error": f"{type(exc).__name__}:{exc}",
        }

    closes5 = _frame_values(frame5, "close")
    highs5 = _frame_values(frame5, "high")
    lows5 = _frame_values(frame5, "low")
    closes15 = _frame_values(frame15, "close")
    if len(closes5) < 48 or len(closes15) < 13:
        return None, {"status": "WAIT_FEATURES", "error": "INSUFFICIENT_CLOSED_BARS"}

    cutoff5 = _frame_latest_close_time(frame5)
    cutoff15 = _frame_latest_close_time(frame15)
    if cutoff5 is None or cutoff15 is None:
        return None, {"status": "WAIT_FEATURES", "error": "CLOSED_BAR_CUTOFF_MISSING"}
    if cutoff5 > as_of or cutoff15 > as_of:
        return None, {"status": "WAIT_INTEGRITY", "error": "FUTURE_CLOSED_BAR_SOURCE"}

    hold5, ema5 = _hold_above_ema(closes5)
    hold15, _ = _hold_above_ema(closes15)
    latest = closes5[-1]
    if ema5 in (None, 0):
        return None, {"status": "WAIT_FEATURES", "error": "EMA13_5M_MISSING"}

    rs = market.get("relative_strength") if isinstance(market.get("relative_strength"), Mapping) else {}
    btc = market.get("btc") if isinstance(market.get("btc"), Mapping) else {}
    usdt = market.get("usdt_d") if isinstance(market.get("usdt_d"), Mapping) else {}

    started = _parse_dt(row.get("generation_started_at"))
    age_min = (as_of - started).total_seconds() / 60.0 if started is not None else None

    facts = {
        "detection_id": row.get("opportunity_id"),
        "symbol": symbol,
        "detection_at": row.get("generation_started_at"),
        "observer_detection_age_min": age_min,
        "fill_move_pct": _float(row.get("entry_drift_pct_from_origin")),
        "ema5_hold": hold5,
        "ema15_hold": hold15,
        "higher_low_5m": bool(len(lows5) >= 3 and lows5[-1] > lows5[-2]),
        "above_ema13_5m": latest >= float(ema5),
        "dist_ema13_5m_pct": (latest / float(ema5) - 1.0) * 100.0,
        "vs_prev1h_high_pct": (latest / max(highs5[-12:]) - 1.0) * 100.0,
        "vs_prev4h_high_pct": (latest / max(highs5[-48:]) - 1.0) * 100.0,
        "macro_available": bool(market.get("context_complete")),
        "macro_regime": market.get("macro_regime"),
        "btc_stress_state": btc.get("btc_stress_state"),
        "coin_ret_15m_pct": _float(rs.get("coin_ret_15m_pct")),
        "coin_ret_1h_pct": _float(rs.get("coin_ret_1h_pct")),
        "coin_ret_4h_pct": _float(rs.get("coin_ret_4h_pct")),
        "rs_15m_vs_btc_pp": _float(rs.get("coin_vs_btc_15m_pct_points")),
        "rs_1h_vs_btc_pp": _float(rs.get("coin_vs_btc_1h_pct_points")),
        "rs_4h_vs_btc_pp": _float(rs.get("coin_vs_btc_4h_pct_points")),
        "usdt_d_delta_1h_pp": _float(usdt.get("usdt_d_delta_1h_pct_points")),
        "usdt_d_delta_4h_pp": _float(usdt.get("usdt_d_delta_4h_pct_points")),
    }
    return facts, {
        "status": "PASS",
        "error": None,
        "closed_bar_cutoff_5m": _iso(cutoff5),
        "closed_bar_cutoff_15m": _iso(cutoff15),
        "market_data_as_of": _iso(as_of),
    }


def _evidence_for_row(
    row: Mapping[str, Any],
    *,
    market: Mapping[str, Any] | None,
    client: Any,
) -> dict[str, Any]:
    oid = str(row.get("opportunity_id") or "")
    gid = str(row.get("generation_id") or "")
    base: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "opportunity_id": oid,
        "generation_id": gid or None,
        "entry_policy_id": row.get("entry_policy_id"),
        "market_context_id": row.get("market_context_id"),
        "symbol": row.get("symbol"),
        "side": row.get("side"),
        "evidence_as_of": None,
        "evidence_status": "WAIT_ENTRY_POLICY",
        "causal_identity_verified": False,
        "lane": None,
        "strategy_id": None,
        "profile_id": None,
        "strategy_profile_status": None,
        "market_context_compatible": None,
        "room_pct": None,
        "risk_max_pct": None,
        "matched_cells": [],
        "reviewable_matches": [],
        "lane_ingress_scope": None,
        "lane_conversion_diagnostics": None,
        "primary_cell": None,
        "profile_confidence": None,
        "room_policy": None,
        "risk_policy": None,
        "context_compatibility_reasons": [],
        "feature_status": None,
        "facts_snapshot": None,
        "native_htf_structure": None,
        "lane_native_invalidation_candidates": [],
        "identity_frozen": False,
        "identity_frozen_at": None,
        "identity_source_market_context_id": None,
        "future_source_read": False,
        "outcome_source_read": False,
        "retrospective_join": False,
        "symbol_only_join": False,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "shadow_only": True,
        "opportunity_mutation": False,
        "market_context_mutation": False,
        "strategy_mutation": False,
        "entry_mutation": False,
        "invalidation_mutation": False,
        "target_mutation": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "reason_codes": [],
    }

    if str(row.get("entry_policy_status") or "") != "ENTRYABLE_RESEARCH_CANDIDATE":
        base["reason_codes"] = ["PHASE5_NOT_ENTRYABLE"]
        return base
    if not oid or not gid:
        base["evidence_status"] = "WAIT_INTEGRITY"
        base["reason_codes"] = ["EXACT_IDENTITY_MISSING"]
        return base

    if not isinstance(market, Mapping):
        base["evidence_status"] = "WAIT_MARKET_CONTEXT"
        base["reason_codes"] = ["EXACT_MARKET_CONTEXT_MISSING"]
        return base
    if str(market.get("market_context_id") or "") != str(row.get("market_context_id") or ""):
        base["evidence_status"] = "WAIT_MARKET_CONTEXT"
        base["reason_codes"] = ["MARKET_CONTEXT_ID_MISMATCH"]
        return base

    as_of = _parse_dt(market.get("market_data_as_of"))
    base["evidence_as_of"] = _iso(as_of)

    facts, feature_meta = _facts_from_closed_frames(client=client, row=row, market=market)
    base["feature_status"] = feature_meta
    if facts is None:
        base["evidence_status"] = str(feature_meta.get("status") or "WAIT_FEATURES")
        base["reason_codes"] = [str(feature_meta.get("error") or "FEATURE_BUILD_FAILED")]
        return base

    # S2 native HTF structure is evidence-only. It is attached to the exact
    # generation but does not alter Lane ownership until S3 explicitly promotes
    # compatible 4H/1H or D1/4H thesis rules.
    native_htf_structure = build_native_htf_structure(
        client=client,
        symbol=str(row.get("symbol") or ""),
        as_of=as_of,
    )
    base["native_htf_structure"] = native_htf_structure
    base["lane_native_invalidation_candidates"] = build_native_htf_invalidation_candidates(
        native_htf_structure=native_htf_structure,
        side=row.get("side"),
    )

    matrix = evaluate_matrix(facts)
    matched = sorted(
        cell for cell, payload in matrix.items()
        if isinstance(payload, Mapping) and payload.get("matched") is True
    )
    matrix_all_matches = sorted(
        cell for cell, payload in matrix.items()
        if isinstance(payload, Mapping) and payload.get("matched") is True
    )
    source_set = {
        str(source or "").upper() for source in (row.get("sources") or [])
        if str(source or "").strip()
    }
    # FAST_STRENGTH_ONLY is FAST-native discovery/rearm. When PURE_BS or
    # FRESH_ROTATION independently co-sources the SAME opportunity, removing
    # MEDIUM/SWING cells would destroy a legitimate lane-native hypothesis.
    # Existing matrix priority and exact-generation lane arbitration still
    # choose only ONE canonical owner; this does not create a second owner.
    fast_strength_ingress = "FAST_STRENGTH" in source_set
    independent_lane_source = bool({"PURE_BS", "FRESH_ROTATION"} & source_set)
    declared_source_class = str(row.get("source_class") or "").upper()
    # Contradictory source-class metadata cannot bypass a FAST-only owner.
    # It must remain fail-closed until source provenance is reconciled.
    fast_strength_only = fast_strength_ingress and (
        not independent_lane_source or declared_source_class == "FAST_STRENGTH_ONLY"
    )
    lane_ingress_scope = (
        "FAST_STRENGTH_ONLY_FAST_CELLS"
        if fast_strength_only
        else "MULTI_SOURCE_FULL_MATRIX"
        if fast_strength_ingress and independent_lane_source
        else "NON_FAST_STRENGTH_FULL_MATRIX"
    )
    if fast_strength_only:
        matched = [cell for cell in matched if str(cell).startswith("FAST_")]
    # Research-only, frozen T0 explanation for why a MEDIUM/SWING cell did
    # not become owner. Uses this same closed-candle evaluate_matrix result;
    # never evaluates a later candle, target, outcome or alternative owner.
    lane_conversion_diagnostics = {
        "policy": "ASOF_LANE_NATIVE_CONVERSION_TRACE_C3",
        "evidence_as_of": base["evidence_as_of"],
        "source_ingress_scope": lane_ingress_scope,
        "all_matched_cells_before_ingress": matrix_all_matches,
        "matched_cells_after_ingress": list(matched),
        "suppressed_by_fast_only_ingress": sorted(set(matrix_all_matches) - set(matched)),
        "reviewable_unmatched_reasons": {
            cell: list(payload.get("reasons") or [])[:6]
            for cell, payload in sorted(matrix.items())
            if cell in REVIEWABLE_CELLS and isinstance(payload, Mapping)
            and payload.get("matched") is False
        },
        "under_specified_reversal_matches": sorted(
            cell for cell in matrix_all_matches if cell not in REVIEWABLE_CELLS
        ),
        "future_source_read": False,
        "outcome_source_read": False,
        "canonical_owner_mutation": False,
        "ready_mutation": False,
    }
    lane_conversion_diagnostics["pre_arbitration_lane_native_diagnostics"] = (
        _pre_arbitration_lane_native_diagnostics(
            matched_cells=matched,
            side=row.get("side"),
            native_htf_structure=native_htf_structure,
        )
    )
    owner = _reviewable_owner(matched)
    profile = _classify_profile(matched, facts)
    profile_id = str(profile.get("primary_profile") or "")

    compatible, compatibility_reasons = _context_compatible(market)
    room, room_policy = _room_pct(market)
    lane_structure_compatibility = evaluate_lane_native_compatibility(
        candidate_lane=owner.get("lane"),
        side=row.get("side"),
        native_htf_structure=native_htf_structure,
    )
    lane_structure_pass = lane_structure_compatibility.get("compatible") is True

    base.update({
        "matched_cells": matched,
        "reviewable_matches": list(owner.get("reviewable_matches") or []),
        "lane_ingress_scope": lane_ingress_scope,
        "lane_conversion_diagnostics": lane_conversion_diagnostics,
        "primary_cell": owner.get("primary_cell"),
        "candidate_lane": owner.get("lane"),
        "candidate_strategy_id": owner.get("strategy_id"),
        "lane": owner.get("lane") if lane_structure_pass else None,
        "strategy_id": owner.get("strategy_id") if lane_structure_pass else None,
        "lane_structure_compatibility": lane_structure_compatibility,
        "profile_id": profile_id or None,
        "strategy_profile_status": (
            "UNRESOLVED_RESEARCH"
            if profile_id in INVALID_PROFILE_IDS
            else "RESOLVED_RESEARCH"
        ),
        "profile_confidence": profile.get("profile_confidence"),
        "market_context_compatible": compatible,
        "room_pct": room,
        "risk_max_pct": LANE_RISK_MAX_PCT.get(str(owner.get("lane") or "")) if lane_structure_pass else None,
        "room_policy": room_policy,
        "risk_policy": {
            "policy": "LANE_STRUCTURAL_RISK_CAP_RESEARCH_V1",
            "lane_risk_max_pct": dict(LANE_RISK_MAX_PCT),
        },
        "context_compatibility_reasons": compatibility_reasons,
        "facts_snapshot": facts,
    })

    if owner.get("owner_conflict") != "NONE":
        base["evidence_status"] = "WAIT_STRATEGY_PROFILE"
        base["reason_codes"] = [str(owner.get("owner_conflict") or "STRATEGY_OWNER_UNRESOLVED")]
        return base
    # Profile remains an unpromoted research annotation. Once the frozen
    # Arbitrator-V2 owner has resolved a canonical Lane, an unresolved profile
    # must not erase that Lane or turn it into WAIT_LANE_EVIDENCE downstream.
    if not lane_structure_pass:
        base["evidence_status"] = "WAIT_LANE_STRUCTURE"
        base["reason_codes"] = list(
            lane_structure_compatibility.get("reason_codes")
            or ["LANE_NATIVE_HTF_COMPATIBILITY_NOT_PROVEN"]
        )
        return base
    if base["risk_max_pct"] is None:
        base["evidence_status"] = "WAIT_RISK_POLICY"
        base["reason_codes"] = ["LANE_RISK_POLICY_MISSING"]
        return base

    base["causal_identity_verified"] = True
    base["evidence_status"] = "IDENTITY_EVIDENCE_VERIFIED"
    base["identity_frozen"] = True
    base["identity_frozen_at"] = base.get("evidence_as_of")
    base["identity_source_market_context_id"] = base.get("market_context_id")
    base["reason_codes"] = [
        "EXACT_OPPORTUNITY_GENERATION_IDENTITY",
        "EXACT_MARKET_CONTEXT_ID",
        "CLOSED_CANDLE_STRATEGY_MATRIX_RECOMPUTE",
        "REVIEWABLE_RESEARCH_OWNER_RESOLVED",
        "LANE_NATIVE_HTF_COMPATIBILITY_PASS",
        "POINT_IN_TIME_PROFILE_RECOMPUTE",
        "OUTCOME_FEEDBACK_FORBIDDEN",
    ]
    if profile_id in INVALID_PROFILE_IDS:
        base["reason_codes"].append("PROFILE_RESEARCH_UNRESOLVED_NON_BLOCKING")
    return base


def _freeze_verified_identity(
    fresh: dict[str, Any],
    prior: Mapping[str, Any] | None,
) -> dict[str, Any]:
    """Preserve lane/strategy/profile identity for the same generation.

    Current room and market-context compatibility are intentionally refreshed.
    Strategy/profile identity and its supporting facts are immutable once the
    exact generation first reaches verified evidence.
    """
    if not isinstance(prior, Mapping) or prior.get("causal_identity_verified") is not True:
        return fresh

    same_binding = all(
        str(fresh.get(field) or "") == str(prior.get(field) or "")
        for field in ("opportunity_id", "generation_id", "entry_policy_id", "symbol", "side")
    )
    if not same_binding:
        fresh["evidence_status"] = "WAIT_INTEGRITY"
        fresh["causal_identity_verified"] = False
        fresh["identity_frozen"] = False
        fresh["reason_codes"] = ["FROZEN_IDENTITY_BINDING_MISMATCH"]
        return fresh

    feature = fresh.get("feature_status")
    if not isinstance(feature, Mapping) or feature.get("status") != "PASS":
        return fresh

    for field in (
        "lane",
        "strategy_id",
        "candidate_lane",
        "candidate_strategy_id",
        "lane_structure_compatibility",
        "lane_native_invalidation_candidates",
        "profile_id",
        "strategy_profile_status",
        "primary_cell",
        "profile_confidence",
        "matched_cells",
        "reviewable_matches",
        "lane_ingress_scope",
        "lane_conversion_diagnostics",
        "risk_max_pct",
        "risk_policy",
        "facts_snapshot",
    ):
        fresh[field] = deepcopy(prior.get(field))

    fresh["causal_identity_verified"] = True
    fresh["evidence_status"] = "IDENTITY_EVIDENCE_VERIFIED"
    fresh["identity_frozen"] = True
    fresh["identity_frozen_at"] = prior.get("identity_frozen_at") or prior.get("evidence_as_of")
    fresh["identity_source_market_context_id"] = (
        prior.get("identity_source_market_context_id")
        or prior.get("market_context_id")
    )
    fresh["reason_codes"] = list(prior.get("reason_codes") or [
        "EXACT_OPPORTUNITY_GENERATION_IDENTITY",
        "EXACT_MARKET_CONTEXT_ID",
        "CLOSED_CANDLE_STRATEGY_MATRIX_RECOMPUTE",
        "REVIEWABLE_RESEARCH_OWNER_RESOLVED",
        "POINT_IN_TIME_PROFILE_RECOMPUTE",
        "OUTCOME_FEEDBACK_FORBIDDEN",
    ])
    return fresh



def _identity_key(row: Mapping[str, Any]) -> tuple[str, str]:
    return (str(row.get("opportunity_id") or ""), str(row.get("generation_id") or ""))


def _retained_identities(
    prior_state: Mapping[str, Any] | None,
    active_keys: set[tuple[str, str]],
) -> dict[tuple[str, str], dict[str, Any]]:
    """Keep first verified identity only while its exact generation is present.

    The archive is not current qualifying evidence. Current integrity, room and
    market checks must still pass before identity is reused in contexts.
    Older 1.0.0 state can seed it from its currently verified contexts only.
    """
    prior = prior_state or {}
    source = prior.get("frozen_identities")
    if source is None:
        source = prior.get("contexts") or []
    retained: dict[tuple[str, str], dict[str, Any]] = {}
    for row in source:
        if not isinstance(row, Mapping) or row.get("causal_identity_verified") is not True:
            continue
        key = _identity_key(row)
        if key not in active_keys:
            continue
        if key in retained:
            raise ValueError("PHASE6_EVIDENCE_FROZEN_IDENTITY_DUPLICATE")
        retained[key] = deepcopy(dict(row))
    return retained


def _assess_swing_1w_1d_4h_shadow(
    *, weekly: Mapping[str, Any], native: Mapping[str, Any],
    symbol: str, source_as_of: Any,
) -> dict[str, Any]:
    """Exact-as-of SWING roles using the same canonical role semantics."""
    as_of = _parse_dt(source_as_of)
    out: dict[str, Any] = {
        "model": "SPOT_V4_SWING_1W_1D_4H_REFERENCE_SHADOW_V1",
        "roles": {"bias": "1w", "confirmation": "1d", "entry_trigger": "4h"},
        "status": "WAIT_SOURCE", "structure_observed": False,
        "source_as_of": _iso(as_of), "timeframe_states": {},
        "canonical_entry_authority": False,
        "risk_gates_checked": False, "trade_ready": False,
        "decision_authority": "NONE", "execution_effect": "NONE",
        "ready_mutation": False, "paper_mutation": False,
        "telegram_mutation": False, "be_mutation": False,
        "live_order_change": False,
    }
    if as_of is None or not symbol:
        return out
    if (
        weekly.get("model") != "SPOT_V4_NATIVE_WEEKLY_STRUCTURE_V1"
        or weekly.get("timeframe") != "1w"
        or weekly.get("symbol") != symbol
        or weekly.get("market_data_as_of") != _iso(as_of)
        or weekly.get("status") != "PASS"
        or weekly.get("available") is not True
        or weekly.get("causal_boundary_verified") is not True
    ):
        out["status"] = "WAIT_1W_SOURCE"
        return out
    if (
        native.get("model") != "SPOT_V4_NATIVE_HTF_STRUCTURE_V1"
        or native.get("status") != "PASS"
        or native.get("complete") is not True
        or native.get("causal_boundary_verified") is not True
        or native.get("symbol") != symbol
        or native.get("market_data_as_of") != _iso(as_of)
    ):
        out["status"] = "WAIT_NATIVE_HTF_SOURCE"
        return out
    frames = native.get("timeframes") if isinstance(native.get("timeframes"), Mapping) else {}
    cutoffs = (
        native.get("closed_bar_cutoffs")
        if isinstance(native.get("closed_bar_cutoffs"), Mapping)
        else {}
    )
    weekly_cutoff = _parse_dt(weekly.get("closed_bar_cutoff"))
    if weekly_cutoff is None or weekly_cutoff > as_of:
        out["status"] = "WAIT_1W_CAUSAL"
        return out
    for tf in ("1d", "4h"):
        snapshot = frames.get(tf)
        if not isinstance(snapshot, Mapping):
            out["status"] = f"WAIT_{tf.upper()}_MISSING"
            return out
        cutoff = _parse_dt(snapshot.get("closed_bar_cutoff"))
        declared = _parse_dt(cutoffs.get(tf)) if cutoffs.get(tf) else cutoff
        if (
            str(snapshot.get("timeframe") or tf).lower() != tf
            or snapshot.get("status") != "PASS"
            or snapshot.get("available") is not True
            or snapshot.get("causal_boundary_verified") is not True
            or cutoff is None
            or cutoff > as_of
            or declared != cutoff
        ):
            out["status"] = f"WAIT_{tf.upper()}_CAUSAL"
            return out

    bias = evaluate_bias_regime(weekly, side="LONG")
    confirmation = evaluate_confirmation_role(
        frames.get("1d") if isinstance(frames.get("1d"), Mapping) else None,
        side="LONG",
    )
    trigger = evaluate_trigger_role(
        frames.get("4h") if isinstance(frames.get("4h"), Mapping) else None,
        side="LONG",
        after=confirmation.get("confirmed_at"),
    )
    out["timeframe_states"] = {
        "1w": bias,
        "1d": confirmation,
        "4h": trigger,
    }
    if bias.get("gate_pass") is not True:
        out["status"] = "WAIT_1W_BIAS_REGIME"
        return out
    if confirmation.get("confirmed") is not True:
        out["status"] = "WAIT_1D_CONFIRMATION"
        return out
    if trigger.get("triggered") is not True:
        out["status"] = "WAIT_4H_TRIGGER"
        return out
    out["status"] = "OBSERVED_STRUCTURE_ONLY"
    out["structure_observed"] = True
    return out

def build_qualification_evidence_registry(
    *,
    entry_policy_state: Mapping[str, Any],
    market_context_state: Mapping[str, Any],
    client: Any,
    prior_state: Mapping[str, Any] | None = None,
    evaluated_at: Any = None,
    upstream_max_age_minutes: float = 15.0,
    max_workers: int = DEFAULT_EVIDENCE_WORKERS,
    swing_1w_shadow: bool = False,
) -> dict[str, Any]:
    if str(entry_policy_state.get("model") or "") != ENTRY_MODEL:
        raise ValueError("PHASE6_EVIDENCE_ENTRY_MODEL_MISMATCH")
    if str(market_context_state.get("model") or "") != MARKET_MODEL:
        raise ValueError("PHASE6_EVIDENCE_MARKET_MODEL_MISMATCH")
    if type(max_workers) is not int or not 1 <= max_workers <= MAX_EVIDENCE_WORKERS:
        raise ValueError("PHASE6_EVIDENCE_MAX_WORKERS_OUT_OF_RANGE")

    now = _parse_dt(evaluated_at) or datetime.now(UTC)
    entry_time = _parse_dt(entry_policy_state.get("evaluated_at"))
    market_time = _parse_dt(market_context_state.get("observed_at") or market_context_state.get("evaluated_at"))
    if entry_time is None or market_time is None:
        raise ValueError("PHASE6_EVIDENCE_UPSTREAM_TIME_MISSING")
    for label, stamp in (("ENTRY", entry_time), ("MARKET", market_time)):
        age = (now - stamp).total_seconds()
        if age < -1.0:
            raise ValueError(f"PHASE6_EVIDENCE_{label}_FROM_FUTURE")
        if age > float(upstream_max_age_minutes) * 60.0:
            raise ValueError(f"PHASE6_EVIDENCE_{label}_STALE")

    market_index: dict[str, dict[str, Any]] = {}
    for item in market_context_state.get("contexts") or []:
        if not isinstance(item, Mapping):
            continue
        oid = str(item.get("opportunity_id") or "")
        if not oid:
            raise ValueError("PHASE6_EVIDENCE_MARKET_OPPORTUNITY_ID_MISSING")
        if oid in market_index:
            raise ValueError("PHASE6_EVIDENCE_MARKET_OPPORTUNITY_ID_DUPLICATE")
        market_index[oid] = dict(item)

    entry_rows = [
        row for row in entry_policy_state.get("contexts") or []
        if isinstance(row, Mapping)
    ]
    active_keys: set[tuple[str, str]] = set()
    for row in entry_rows:
        key = _identity_key(row)
        if not all(key):
            continue  # Legitimate Phase-5 WAIT rows may not have a generation.
        if key in active_keys:
            raise ValueError("PHASE6_EVIDENCE_ENTRY_EXACT_IDENTITY_DUPLICATE")
        active_keys.add(key)
    entryable = [
        row for row in entry_rows
        if str(row.get("entry_policy_status") or "") == "ENTRYABLE_RESEARCH_CANDIDATE"
    ]
    frozen_index = _retained_identities(prior_state, active_keys)
    exact_keys: set[tuple[str, str]] = set()
    prepared: list[tuple[Mapping[str, Any], tuple[str, str], Mapping[str, Any] | None]] = []
    for row in entryable:
        oid = str(row.get("opportunity_id") or "")
        gid = str(row.get("generation_id") or "")
        key = (oid, gid)
        if not oid or not gid:
            raise ValueError("PHASE6_EVIDENCE_ENTRYABLE_EXACT_IDENTITY_MISSING")
        if key in exact_keys:
            raise ValueError("PHASE6_EVIDENCE_ENTRYABLE_EXACT_IDENTITY_DUPLICATE")
        exact_keys.add(key)
        prepared.append((row, key, market_index.get(oid)))

    def _build_fresh(
        item: tuple[Mapping[str, Any], tuple[str, str], Mapping[str, Any] | None],
    ) -> dict[str, Any]:
        row, _key, market = item
        return _evidence_for_row(row, market=market, client=client)

    worker_count = min(max_workers, len(prepared))
    if worker_count <= 1:
        fresh_rows = [_build_fresh(item) for item in prepared]
    else:
        with ThreadPoolExecutor(
            max_workers=worker_count,
            thread_name_prefix="spot-v4-fq-evidence",
        ) as pool:
            fresh_rows = list(pool.map(_build_fresh, prepared))

    # Identity freeze and publication order remain serial/deterministic.
    contexts: list[dict[str, Any]] = []
    for (_row, key, _market), fresh in zip(prepared, fresh_rows, strict=True):
        current = _freeze_verified_identity(fresh, frozen_index.get(key))
        contexts.append(current)
        if current.get("causal_identity_verified") is True and key not in frozen_index:
            frozen_index[key] = deepcopy(current)

    contexts.sort(key=lambda row: (
        str(row.get("symbol") or ""),
        str(row.get("opportunity_id") or ""),
        str(row.get("generation_id") or ""),
    ))
    # P1.3 canonical SWING bias role. Reuse the existing bounded weekly source:
    # one exact SWING candidate per cycle, never the full universe. The weekly
    # timeframe is regime/bias only and never becomes an economic stop.
    swing_weekly_context: dict[str, Any] | None = None
    for row in contexts:
        identity_keys = ("opportunity_id", "generation_id",
                         "market_context_id", "entry_policy_id", "symbol")
        if (
            row.get("lane") != "SWING"
            or str(row.get("side") or "").upper() not in {"BUY", "LONG", "SELL", "SHORT"}
            or row.get("causal_identity_verified") is not True
            or row.get("evidence_status") != "IDENTITY_EVIDENCE_VERIFIED"
            or any(not row.get(k) for k in identity_keys)
        ):
            continue
        source_asof = _parse_dt(row.get("evidence_as_of"))
        if source_asof is None or source_asof > now:
            row["swing_weekly_structure"] = None
            row["swing_bias_regime"] = {
                "role": "BIAS",
                "gate_pass": False,
                "status": "WAIT_1W_SOURCE_ASOF",
                "mode": None,
                "trend_reinforcement": False,
                "adverse_continuation_active": None,
                "side": row.get("side"),
                "timeframe": "1w",
            }
            break
        try:
            weekly = build_native_weekly_structure_v1(
                client=client, symbol=str(row["symbol"]), as_of=source_asof,
            )
        except Exception as exc:
            weekly = {
                "status": "WAIT_WEEKLY_BROKER_FAILURE",
                "available": False,
                "causal_boundary_verified": False,
                "error_type": type(exc).__name__,
            }
        if not isinstance(weekly, Mapping):
            weekly = {
                "status": "WAIT_WEEKLY_INVALID_PACKET",
                "available": False,
                "causal_boundary_verified": False,
            }
        bias = evaluate_bias_regime(weekly, side=row.get("side"))
        row["swing_weekly_structure"] = dict(weekly)
        row["swing_bias_regime"] = dict(bias)
        swing_weekly_context = {
            **{k: row[k] for k in identity_keys},
            "generation_seq": row.get("generation_seq"),
            "source_evidence_as_of": _iso(source_asof),
            "weekly": dict(weekly),
            "bias_regime": dict(bias),
        }
        break

    for row in contexts:
        if row.get("lane") == "SWING" and "swing_bias_regime" not in row:
            row["swing_bias_regime"] = {
                "role": "BIAS",
                "gate_pass": False,
                "status": "WAIT_1W_BOUNDED_REQUEST_BUDGET",
                "mode": None,
                "trend_reinforcement": False,
                "adverse_continuation_active": None,
                "side": row.get("side"),
                "timeframe": "1w",
            }

    # Existing observer output reuses the same canonical exact weekly packet.
    # No second Binance request is permitted.
    weekly_shadow = None
    if swing_1w_shadow:
        weekly_shadow = {
            "model": "SPOT_V4_SWING_CONDITIONAL_CLOSED_1W_STRUCTURE_V1",
            "status": "WAIT_NO_EXACT_SWING",
            "source_evidence_evaluated_at": _iso(now),
            "fetch_count": 0,
            "max_requests_per_run": 1,
            "contexts": [],
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "ready_mutation": False,
            "paper_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        }
        if swing_weekly_context is not None:
            row = next(
                (
                    item for item in contexts
                    if item.get("opportunity_id") == swing_weekly_context.get("opportunity_id")
                    and item.get("generation_id") == swing_weekly_context.get("generation_id")
                    and item.get("market_context_id") == swing_weekly_context.get("market_context_id")
                ),
                None,
            )
            weekly = swing_weekly_context["weekly"]
            alignment = _assess_swing_1w_1d_4h_shadow(
                weekly=weekly,
                native=(row or {}).get("native_htf_structure") or {},
                symbol=str(swing_weekly_context["symbol"]),
                source_as_of=swing_weekly_context["source_evidence_as_of"],
            )
            weekly_shadow["contexts"] = [{
                **swing_weekly_context,
                "reference_timeframe_alignment_v1": alignment,
            }]
            weekly_shadow["fetch_count"] = 1
            weekly_shadow["status"] = "PASS_OBSERVATION_ONLY"

    statuses = Counter(str(row.get("evidence_status") or "UNKNOWN") for row in contexts)
    verified = sum(row.get("causal_identity_verified") is True for row in contexts)

    return {
        **({"conditional_swing_1w": weekly_shadow} if weekly_shadow is not None else {}),
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(now),
        "upstream": {
            "entry_model": entry_policy_state.get("model"),
            "entry_schema_version": entry_policy_state.get("schema_version"),
            "entry_evaluated_at": _iso(entry_time),
            "market_model": market_context_state.get("model"),
            "market_schema_version": market_context_state.get("schema_version"),
            "market_observed_at": _iso(market_time),
        },
        "counts": {
            "entryable_candidates": len(contexts),
            "identity_evidence_verified": verified,
            "evidence_statuses": dict(sorted(statuses.items())),
        },
        "identity_contract": "EXACT_OPPORTUNITY_ID_PLUS_GENERATION_ID_ONLY",
        "identity_freeze_contract": "FIRST_VERIFIED_LANE_STRATEGY_PROFILE_AND_NATIVE_HTF_GATE_PER_GENERATION_IMMUTABLE",
        "market_join_contract": "EXACT_OPPORTUNITY_ID_PLUS_MARKET_CONTEXT_ID",
        "lane_policy": "STATIC_PRIORITY_OWNER_V2_PLUS_LANE_ROLE_GATE_V2",
        "strategy_policy": "STRATEGY_MATRIX_REVIEWABLE_OWNER_RESEARCH_V1",
        "profile_policy": "POINT_IN_TIME_STRATEGY_MATRIX_PROFILE_HYPOTHESIS_V1",
        "room_policy": "CAUSAL_ROOM_TO_CURRENT_4H_HIGH_V1",
        "risk_policy": "LANE_STRUCTURAL_RISK_CAP_RESEARCH_V1",
        "native_htf_structure_policy": "CAUSAL_1H_4H_D1_STRUCTURE_EVIDENCE_ONLY_V1",
        "native_htf_structure_decision_dependency": "MEDIUM_SWING_LANE_OWNER_GATE_ACTIVE_S3",
        "dual_invalidation_candidate_policy": "NATIVE_HTF_BUFFERED_STRUCTURE_CANDIDATES_V1",
        "future_source_read": False,
        "outcome_source_read": False,
        "retrospective_join": False,
        "symbol_only_join": False,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "shadow_only": True,
        "opportunity_mutation": OPPORTUNITY_MUTATION,
        "market_context_mutation": MARKET_CONTEXT_MUTATION,
        "strategy_mutation": STRATEGY_MUTATION,
        "entry_mutation": ENTRY_MUTATION,
        "invalidation_mutation": INVALIDATION_MUTATION,
        "target_mutation": TARGET_MUTATION,
        "ready_mutation": READY_MUTATION,
        "paper_mutation": PAPER_MUTATION,
        "telegram_mutation": TELEGRAM_MUTATION,
        "be_mutation": BE_MUTATION,
        "live_order_change": LIVE_ORDER_CHANGE,
        "frozen_identities": [frozen_index[key] for key in sorted(frozen_index)],
        "contexts": contexts,
    }


def _signature(row: Mapping[str, Any]) -> tuple[Any, ...]:
    room_policy = row.get("room_policy") if isinstance(row.get("room_policy"), Mapping) else {}
    native_htf = (
        row.get("native_htf_structure")
        if isinstance(row.get("native_htf_structure"), Mapping)
        else {}
    )
    lane_gate = (
        row.get("lane_structure_compatibility")
        if isinstance(row.get("lane_structure_compatibility"), Mapping)
        else {}
    )
    return (
        row.get("evidence_status"),
        row.get("causal_identity_verified"),
        row.get("lane"),
        row.get("lane_ingress_scope"),
        row.get("strategy_id"),
        row.get("profile_id"),
        row.get("market_context_compatible"),
        room_policy.get("room_gate_pass"),
        row.get("risk_max_pct"),
        native_htf.get("status"),
        tuple(native_htf.get("structure_signature") or []),
        lane_gate.get("status"),
        tuple(lane_gate.get("reason_codes") or []),
        tuple(row.get("reason_codes") or []),
    )


def classify_evidence_changes(
    prior_state: Mapping[str, Any] | None,
    current_state: Mapping[str, Any],
) -> list[dict[str, Any]]:
    prior = {
        (str(row.get("opportunity_id") or ""), str(row.get("generation_id") or "")): row
        for row in ((prior_state or {}).get("contexts") or [])
        if isinstance(row, Mapping)
    }
    events: list[dict[str, Any]] = []
    for row in current_state.get("contexts") or []:
        if not isinstance(row, Mapping):
            continue
        key = (str(row.get("opportunity_id") or ""), str(row.get("generation_id") or ""))
        before = prior.get(key)
        if before is None:
            event = "QUALIFICATION_EVIDENCE_INITIALIZED"
        elif _signature(before) != _signature(row):
            event = "QUALIFICATION_EVIDENCE_STATE_CHANGED"
        else:
            continue
        events.append({
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "event_type": event,
            "evaluated_at": current_state.get("evaluated_at"),
            "opportunity_id": row.get("opportunity_id"),
            "generation_id": row.get("generation_id"),
            "symbol": row.get("symbol"),
            "market_context_id": row.get("market_context_id"),
            "entry_policy_id": row.get("entry_policy_id"),
            "lane_ingress_scope": row.get("lane_ingress_scope"),
            "lane_conversion_diagnostics": row.get("lane_conversion_diagnostics"),
            "lane": row.get("lane"),
            "strategy_id": row.get("strategy_id"),
            "primary_cell": row.get("primary_cell"),
            "matched_cells": list(row.get("matched_cells") or []),
            "feature_closed_bar_cutoff_5m": (row.get("feature_status") or {}).get("closed_bar_cutoff_5m"),
            "feature_closed_bar_cutoff_15m": (row.get("feature_status") or {}).get("closed_bar_cutoff_15m"),
            "lane_htf_status": (row.get("lane_structure_compatibility") or {}).get("status"),
            "reason_codes": list(row.get("reason_codes") or []),
            "evidence_status": row.get("evidence_status"),
            "causal_identity_verified": row.get("causal_identity_verified"),
            "execution_effect": "NONE",
            "ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        })
    return events


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "build_qualification_evidence_registry",
    "classify_evidence_changes",
]
