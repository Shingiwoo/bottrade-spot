from __future__ import annotations

"""Research-only Phase 7 Final Target / Exit Plan for the Unified BS spine.

Consumes Phase-6 qualification state.  It creates a generation-scoped,
point-in-time target/exit research plan without mutating canonical READY,
Paper, Telegram, BE, or live orders.

Phase-7 V1 intentionally fails closed on advanced runner routing.  Existing
Rise Profile labels are not accepted as a hard selector for 1H/HTF runner
management.  In the absence of exact, causal exit-policy evidence the
conservative research policy is FULL_TP1_V1.
"""

from collections import Counter
from datetime import UTC, datetime
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR, InvalidOperation
import hashlib
import math
from typing import Any, Mapping

from .canonical_medium_swing_admission_v1 import (
    evaluate_admission,
    prepare_admission_dependencies,
)

MODEL = "SPOT_V4_FINAL_TARGET_EXIT_PLAN_RESEARCH_V1"
SCHEMA_VERSION = "2.1.0"
UPSTREAM_MODEL = "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1"
EVIDENCE_MODEL = "SPOT_V4_FINAL_TARGET_EXIT_EVIDENCE_V1"

EXECUTION_EFFECT = "NONE"
DECISION_AUTHORITY = "RESEARCH_ONLY"
MIN_TP1_PCT = None  # no global gross TP1 percentage floor
MIN_RR = None  # no global RR-based target-distance floor
MIN_NET_TP1_RETURN_PCT = 1.0
MARKET_BUY_TAKER_FEE_RATE = 0.001
MARKET_SELL_TAKER_FEE_RATE = 0.001
MAX_TARGETS = None  # actual causal line count determines targets
MIN_LATER_TARGET_SPACING_PCT = 1.0
DEFAULT_LANE = "FAST"
LANE_TARGET_CAPACITY = {"FAST": None, "MEDIUM": None, "SWING": None}
DEFAULT_NEXT_TARGET_SPACING_PCT = 4.0

RUNNER_EXIT_POLICY_ID = "FRESH_STRUCTURE_RATCHET_MAX_HOLD_V2"
RUNNER_LANE_RULES: dict[str, dict[str, Any]] = {
    "FAST": {
        "runner_structure_timeframe": "5m",
        "runner_higher_timeframe_guard": None,
        "runner_max_hold_mode": "ELAPSED",
        "runner_max_hold_seconds": 4 * 60 * 60,
    },
    "MEDIUM": {
        "runner_structure_timeframe": "1h",
        "runner_higher_timeframe_guard": None,
        "runner_max_hold_mode": "SAME_WIB_DAY",
        "runner_max_hold_seconds": None,
    },
    "SWING": {
        "runner_structure_timeframe": "4h",
        "runner_higher_timeframe_guard": "1d",
        "runner_max_hold_mode": "ELAPSED",
        "runner_max_hold_seconds": 30 * 24 * 60 * 60,
    },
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

ALLOWED_EXIT_POLICIES = {
    "FULL_TP1_V1",
    "PARTIAL_NO_RUNNER_V1",
    "STANDARD_60_20_20_REFERENCE_V1",
}
FORBIDDEN_ADVANCED_RUNNER_POLICIES = {
    "RUNNER_BIASED",
    "MAJOR_MOVER_1H_STRUCTURAL_RUNNER",
    "NORMAL_CONTINUATION_5M_TRAIL",
}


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


def _decimal(value: Any) -> Decimal | None:
    if value in (None, ""):
        return None
    try:
        out = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return None
    return out if out.is_finite() else None


def _plan_id(opportunity_id: str, generation_id: str | None) -> str:
    raw = f"{MODEL}|{opportunity_id}|{generation_id or 'WAIT'}".encode()
    return "TE-" + hashlib.sha256(raw).hexdigest()[:20]


def _tick_normalize(price: float, tick_size: float, *, mode: str) -> float | None:
    price_d = _decimal(price)
    tick_d = _decimal(tick_size)
    if price_d is None or tick_d is None or price_d <= 0 or tick_d <= 0:
        return None
    units = price_d / tick_d
    rounding = ROUND_CEILING if mode == "ceil" else ROUND_FLOOR
    normalized = units.to_integral_value(rounding=rounding) * tick_d
    if normalized <= 0:
        return None
    return float(normalized)


def _invalidation_price(row: Mapping[str, Any]) -> float | None:
    payload = row.get("candidate_invalidation")
    if not isinstance(payload, Mapping):
        return None
    anchor = payload.get("anchor")
    if not isinstance(anchor, Mapping):
        return None
    return _float(anchor.get("price"))


def _evidence_index(state: Mapping[str, Any] | None) -> dict[tuple[str, str], dict[str, Any]]:
    if not isinstance(state, Mapping):
        return {}
    if state.get("model") not in (None, EVIDENCE_MODEL):
        return {}
    result: dict[tuple[str, str], dict[str, Any]] = {}
    for row in state.get("contexts") or []:
        if not isinstance(row, Mapping):
            continue
        oid = str(row.get("opportunity_id") or "")
        gid = str(row.get("generation_id") or "")
        if oid and gid:
            result[(oid, gid)] = dict(row)
    return result


def _qualified_structural_line_targets(
    row: Mapping[str, Any], evidence: Mapping[str, Any] | None,
    *, entry: float, invalid: float, tick_size: float, evaluated_at: datetime,
) -> list[dict[str, Any]]:
    """Use observed causal resistance levels, never manufactured percentage targets.

    The available point-in-time resistance zone contributes actual bottom/base/top
    line prices. Identity-bound structural evidence may contribute further lines.
    No FAST/MEDIUM/SWING target count cap: available real levels determine depth.
    """
    lines: list[dict[str, Any]] = []
    snapshot = row.get("entry_support_resistance_geometry")
    if isinstance(snapshot, Mapping) and snapshot.get("available") is True and snapshot.get("causal_boundary_verified") is True:
        sampled_at = _parse_dt(snapshot.get("market_data_as_of"))
        if sampled_at is not None and sampled_at <= evaluated_at:
            zone = snapshot.get("nearest_resistance")
            if isinstance(zone, Mapping) and str(zone.get("direction") or "") == "RESISTANCE" and str(zone.get("state") or "") == "ACTIVE":
                available_at = _parse_dt(zone.get("available_at"))
                if available_at is not None and available_at <= sampled_at:
                    for field in ("bottom", "base_price", "top"):
                        lines.append({
                            "price": zone.get(field), "source": "CAUSAL_RESISTANCE_ZONE_" + field.upper(),
                            "timeframe": zone.get("timeframe"), "known_at": zone.get("available_at"),
                            "kind": "STRUCTURAL", "zone_id": zone.get("zone_id"),
                        })
    if isinstance(evidence, Mapping) and evidence.get("causal_identity_verified") is True:
        evidence_at = _parse_dt(evidence.get("evidence_as_of"))
        if evidence_at is None or evidence_at > evaluated_at:
            evidence = None
    else:
        evidence = None
    if isinstance(evidence, Mapping):
        for item in evidence.get("structural_targets") or []:
            if not isinstance(item, Mapping):
                continue
            known = _parse_dt(item.get("known_at"))
            if known is None or known > evaluated_at:
                continue
            lines.append({
                "price": item.get("price"), "source": str(item.get("source") or "IDENTITY_BOUND_STRUCTURAL_LINE"),
                "timeframe": item.get("timeframe"), "known_at": item.get("known_at"),
                "kind": "STRUCTURAL",
            })
    valid: list[dict[str, Any]] = []
    for item in lines:
        price = _float(item.get("price"))
        if price is None or price <= entry:
            continue
        normalized = _tick_normalize(price, tick_size, mode="floor")
        if normalized is None or normalized <= entry:
            continue
        valid.append({**item, "price": normalized})
    valid.sort(key=lambda x: float(x["price"]))
    result: list[dict[str, Any]] = []
    for item in valid:
        if result and float(item["price"]) <= float(result[-1]["price"]):
            continue
        price = float(item["price"])
        result.append({
            **item, "level": len(result) + 1,
            "return_pct": round((price / entry - 1) * 100, 6),
            "rr": round((price - entry) / (entry - invalid), 6),
        })
    return result


def _select_economic_structural_target_ladder(
    targets: list[dict[str, Any]],
    *,
    entry: float,
    min_net_tp1_return_pct: float = MIN_NET_TP1_RETURN_PCT,
    market_buy_fee_rate: float = MARKET_BUY_TAKER_FEE_RATE,
    market_sell_fee_rate: float = MARKET_SELL_TAKER_FEE_RATE,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Promote the first causal structural line that remains net-profitable enough.

    Raw structural evidence is never fabricated or moved.  Lines below the
    execution-economics floor remain auditable as skipped pre-TP1 lines; the
    first qualifying line becomes TP1 and every higher causal line remains in
    the ladder with contiguous target levels.
    """
    if entry <= 0:
        return [], []
    buy_fee = float(market_buy_fee_rate)
    sell_fee = float(market_sell_fee_rate)
    min_net = float(min_net_tp1_return_pct)
    if not (0 <= buy_fee < 1 and 0 <= sell_fee < 1 and min_net >= 0):
        return [], []

    enriched: list[dict[str, Any]] = []
    raw_net_returns: list[float] = []
    for item in targets:
        price = _float(item.get("price"))
        if price is None or price <= entry:
            continue
        gross_ratio = price / entry
        net_pct = (gross_ratio * (1.0 - sell_fee) - 1.0 - buy_fee) * 100.0
        total_fee_pct = (buy_fee + gross_ratio * sell_fee) * 100.0
        raw_net_returns.append(net_pct)
        enriched.append({
            **item,
            "structural_line_rank": item.get("level"),
            "gross_return_pct": round((gross_ratio - 1.0) * 100.0, 6),
            "net_return_pct": round(net_pct, 6),
            "estimated_total_market_fee_pct": round(total_fee_pct, 6),
        })

    first_index = next(
        (
            index for index, net_pct in enumerate(raw_net_returns)
            if net_pct + 1e-9 >= min_net
        ),
        None,
    )
    if first_index is None:
        skipped = [
            {
                **item,
                "economic_selection": "SKIPPED_PRE_TP1",
                "skip_reason": "NET_TP1_BELOW_MINIMUM",
            }
            for item in enriched
        ]
        return [], skipped

    skipped = [
        {
            **item,
            "economic_selection": "SKIPPED_PRE_TP1",
            "skip_reason": "NET_TP1_BELOW_MINIMUM",
        }
        for item in enriched[:first_index]
    ]
    selected: list[dict[str, Any]] = []
    for level, item in enumerate(enriched[first_index:], 1):
        selected.append({
            **item,
            "level": level,
            "economic_selection": (
                "TP1_FIRST_NET_VALID_STRUCTURAL_LINE"
                if level == 1
                else "HIGHER_CAUSAL_STRUCTURAL_TARGET"
            ),
        })
    return selected, skipped



# Hybrid Fib is research evidence, not a replacement for M20 structural authority.
FIB_HYBRID_SHADOW_LEVELS = (.382, .5, .618, .786, .85, 1., 1.272, 1.414, 1.618, 2., 2.272, 2.618)


def _hybrid_target_preview(*, entry: float, invalid: float, tick_size: float,
                           evaluated_at: datetime, structural_lines: list[dict[str, Any]],
                           packet: Mapping[str, Any]) -> dict[str, Any]:
    """Causal, exact-generation preview; does not alter a canonical target."""
    out: dict[str, Any] = {
        "status": "UNAVAILABLE", "decision_authority": "NONE",
        "execution_effect": "NONE", "production_target_mutation": False,
        "execution_recheck_required": True, "targets": [],
    }
    swing = packet.get("swing")
    if not isinstance(swing, Mapping):
        return {**out, "reason": "M10_CAUSAL_SWING_MISSING"}
    count = _float(swing.get("closed_15m_candle_count"))
    if not (swing.get("source_model") == "M10_CONFIRMED_SMC_SWING"
            and swing.get("timeframe") == "15m"
            and swing.get("bos_confirmed") is True
            and swing.get("causal_boundary_verified") is True
            and count is not None and count >= 300):
        return {**out, "reason": "M10_SWING_UNVERIFIED"}
    low, high = _float(swing.get("low")), _float(swing.get("high"))
    low_at, high_at = _parse_dt(swing.get("low_at")), _parse_dt(swing.get("high_at"))
    bos_at, known_at = _parse_dt(swing.get("bos_at")), _parse_dt(swing.get("market_data_as_of"))
    if not (low is not None and high is not None and 0 < low < high
            and low_at is not None and high_at is not None and bos_at is not None
            and known_at is not None and low_at < high_at <= bos_at <= known_at <= evaluated_at
            and 0 < invalid < entry and tick_size > 0):
        return {**out, "reason": "FIB_ANCHOR_CHRONOLOGY_INVALID"}

    zones: list[dict[str, Any]] = []
    for z in packet.get("resistance_zones") or []:
        if not isinstance(z, Mapping):
            continue
        t = _parse_dt(z.get("available_at"))
        bottom, base = _float(z.get("bottom")), _float(z.get("base_price"))
        # The research evidence envelope may omit "top" for a compact zone.
        # Fall back to base, but never silently discard a mature supply level.
        top = _float(z.get("top"))
        if top is None:
            top = base
        if not (z.get("direction") == "RESISTANCE" and z.get("state") == "ACTIVE"
                and z.get("maturity_pass") is True and str(z.get("zone_id") or "")
                and t is not None and t <= evaluated_at
                and bottom is not None and base is not None and top is not None
                and bottom <= base <= top and top > entry):
            continue
        if bottom <= entry <= top:
            return {**out, "reason": "ENTRY_INSIDE_MATURE_HTF_RESISTANCE",
                    "blocking_zone_id": str(z["zone_id"])}
        for value in (bottom, base):
            p = _tick_normalize(value, tick_size, mode="floor")
            if p is not None and p > entry:
                zones.append({"price": p, "kind": "STRUCTURAL", "zone_id": str(z["zone_id"]),
                              "source": "MATURE_CAUSAL_RESISTANCE", "timeframe": z.get("timeframe"),
                              "known_at": _iso(t)})
    barriers = sorted({z["price"] for z in zones})
    candidates = list(structural_lines) + zones
    for ratio in FIB_HYBRID_SHADOW_LEVELS:
        p = _tick_normalize(low + ratio * (high - low), tick_size, mode="floor")
        if p is None or p <= entry:
            continue
        if any(entry < b < p - tick_size / 2 for b in barriers):
            continue  # Never jump across mature S/R without proof of breakout.
        candidates.append({"price": p, "kind": "FIB_PROJECTION", "zone_id": None,
                           "source": "FIB_15M_SHADOW", "fib_ratio": ratio,
                           "known_at": _iso(known_at)})
    candidates.sort(key=lambda x: (
        float(_float(x.get("price")) or 0), x.get("kind") != "STRUCTURAL",
    ))
    valid: list[dict[str, Any]] = []
    seen: set[float] = set()
    for c in candidates:
        p, ts = _float(c.get("price")), _parse_dt(c.get("known_at"))
        # 5m causal S/R can arrive after the latest closed 15m swing
        # but still before the exact M20 plan evaluation.
        if p is None or p <= entry or ts is None or ts > evaluated_at:
            continue
        price = _tick_normalize(p, tick_size, mode="floor")
        if price is None or price <= entry or price in seen:
            continue
        net = ((price / entry) * (1 - MARKET_SELL_TAKER_FEE_RATE)
               - 1 - MARKET_BUY_TAKER_FEE_RATE) * 100
        if net < MIN_NET_TP1_RETURN_PCT - 1e-9:
            continue
        seen.add(price)
        valid.append({**c, "price": price, "net_at_entry_pct": round(net, 6)})
    if not valid:
        return {**out, "reason": "NO_CAUSAL_ECONOMIC_TARGET"}
    first = valid[0]
    # A second edge of the same resistance zone is not an independent TP2.
    gap = max(MIN_LATER_TARGET_SPACING_PCT / 100, 3 * tick_size / first["price"])
    second = next((c for c in valid[1:]
                   if c["price"] >= first["price"] * (1 + gap) - 1e-12
                   and not (first.get("zone_id") and c.get("zone_id")
                            and first["zone_id"] == c["zone_id"])), None)
    if second is None:
        return {**out, "reason": "NO_INDEPENDENT_TP2", "tp1_preview": first,
                "fib_position_ratio": round((entry - low) / (high - low), 6)}
    max_fill = first["price"] * (1 - MARKET_SELL_TAKER_FEE_RATE) / (
        1 + MARKET_BUY_TAKER_FEE_RATE + MIN_NET_TP1_RETURN_PCT / 100
    )
    # Existing structural paths remain the primary research baseline.
    # A structural/structural re-ranking is NOT a Fibonacci enhancement and
    # can cut off strong winners by activating Runner after an early TP2.
    # This is a non-authoritative research discriminator, never an LL veto.
    fib_additive = (
        first.get("kind") == "FIB_PROJECTION"
        or second.get("kind") == "FIB_PROJECTION"
    )
    return {**out, "status": "SHADOW_CANDIDATE",
            "reason": "NATIVE_BOS_AND_M22_EXECUTION_REPLAY_PENDING",
            "targets": [{**first, "level": 1}, {**second, "level": 2}],
            "research_comparison_policy": (
                "COMPARE_FIB_ADDITIVE_WITH_STRUCTURAL_BASELINE"
                if fib_additive else "PRESERVE_CANONICAL_STRUCTURAL_PATH"
            ),
            "shadow_switch_research_candidate": fib_additive,
            "fib_position_ratio": round((entry - low) / (high - low), 6),
            "max_tp1_economic_fill_price": round(max_fill, 12),
            "tp1_fill_headroom_pct": round((max_fill / entry - 1) * 100, 6)}



def _exit_policy(
    evidence: Mapping[str, Any] | None,
    *,
    target_count: int,
    lane: str,
) -> dict[str, Any]:
    """Return the promoted 60/20/runner20 exit intent using existing primitives."""
    del evidence  # Exit allocation is canonical owner policy, not outcome-selected evidence.

    normalized_lane = str(lane or DEFAULT_LANE).upper()
    runner_rule = RUNNER_LANE_RULES.get(normalized_lane)
    if runner_rule is None:
        runner_rule = RUNNER_LANE_RULES[DEFAULT_LANE]

    policy = "STANDARD_60_20_20_REFERENCE_V1"
    runner_fraction = 0.20
    allocations = [
        {"target_level": 1, "fraction": 0.60},
    ]
    complete = target_count >= 2
    reason = None
    if complete:
        allocations.append({"target_level": 2, "fraction": 0.20})
    else:
        reason = "STANDARD_60_20_RUNNER20_REQUIRES_TP2"

    target_fraction = sum(float(x["fraction"]) for x in allocations)
    allocation_sum = target_fraction + runner_fraction

    return {
        "exit_policy_id": policy,
        "policy_source": "P5B_CANONICAL_PROMOTION_EXISTING_REFERENCE_POLICY",
        "policy_complete": complete,
        "policy_incomplete_reason": reason,
        "allocations": allocations,
        "target_allocation_sum": round(target_fraction, 12),
        "runner_fraction": runner_fraction,
        "allocation_sum": round(allocation_sum, 12),
        "runner_allowed": True,
        "runner_activation_after_target_level": 2,
        "runner_exit_policy_id": RUNNER_EXIT_POLICY_ID,
        "runner_target_role": "TP3_PLUS_STRUCTURAL_OBJECTIVES_OBSERVATION_ONLY",
        "runner_structure_timeframe": runner_rule["runner_structure_timeframe"],
        "runner_higher_timeframe_guard": runner_rule["runner_higher_timeframe_guard"],
        "runner_invalidation_floor_target_level": 2,
        "runner_invalidation_fresh_after_activation": True,
        "runner_invalidation_ratchet": "NON_DECREASING_LONG",
        "runner_close_confirmation": "CLOSED_RUNNER_TIMEFRAME_BAR",
        "runner_max_hold_mode": runner_rule["runner_max_hold_mode"],
        "runner_max_hold_seconds": runner_rule["runner_max_hold_seconds"],
        "runner_timezone": "Asia/Jakarta",
        "trailing_allowed": False,
        "break_even_auto_move_allowed": False,
        "advanced_runner_router": "LANE_FRESH_STRUCTURE_EXISTING_SNR_V2",
        "stop_management_policy_id": "RUNNER_FRESH_STRUCTURE_RATCHET_V2",
        "forbidden_auto_stop_widening": True,
    }


def _wait(base: dict[str, Any], status: str, reason: str) -> dict[str, Any]:
    base.update({
        "target_exit_status": status,
        "target_exit_complete": False,
        "reason_codes": [reason],
    })
    return base


def _classify(
    row: Mapping[str, Any],
    *,
    now: datetime,
    activation: datetime,
    tick_size: float | None,
    evidence: Mapping[str, Any] | None,
    evidence_max_age_minutes: float,
    pre_activation_qualified_keys: set[str],
    admission_dependencies: Mapping[str, Any],
) -> dict[str, Any]:
    oid = str(row.get("opportunity_id") or "")
    gid = str(row.get("generation_id") or "")
    base: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "target_exit_plan_id": _plan_id(oid, gid or None),
        "qualification_id": row.get("qualification_id"),
        "opportunity_id": oid,
        "generation_id": gid or None,
        "generation_seq": row.get("generation_seq"),
        "generation_source": row.get("generation_source"),
        "sonar_request_id": row.get("sonar_request_id"),
        "sonar_decision_id": row.get("sonar_decision_id"),
        "fast_strength_episode_id": row.get("fast_strength_episode_id"),
        "sonar_action": row.get("sonar_action"),
        "sonar_decision_at": row.get("sonar_decision_at"),
        "sonar_evaluated_at": row.get("sonar_evaluated_at"),
        "sonar_lineage_decision_authority": "NONE",
        "sonar_lineage_used_for_target_exit": False,
        "market_context_id": row.get("market_context_id"),
        "symbol": row.get("symbol"),
        "side": row.get("side"),
        "lane": row.get("lane"),
        "strategy_id": row.get("strategy_id"),
        "profile_id": row.get("profile_id"),
        "evaluated_at": _iso(now),
        "upstream_evaluated_at": row.get("evaluated_at"),
        "candidate_entry_reference": row.get("candidate_entry_reference"),
        "candidate_invalidation": row.get("candidate_invalidation"),
        "generation_risk_pct": row.get("generation_risk_pct"),
        "selected_structural_risk_pct": row.get("selected_structural_risk_pct"),
        "invalidation_selection": row.get("invalidation_selection"),
        "room_evidence": row.get("room_evidence"),
        "target_plan": None,
        "exit_plan": None,
        "canonical_admission": None,
        "canonical_parent_thesis_id": None,
        "canonical_lane_entry_timing_id": None,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "shadow_only": True,
        "future_source_read": False,
        "outcome_source_read": False,
        "retrospective_join": False,
        "symbol_only_join": False,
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
        "canonical_ready_deferred_to_phase8": True,
        "research_annotations": {
            "target_exit_evidence_available": isinstance(evidence, Mapping),
            "used_for_decision": False,
            "authority": "RESEARCH_ANNOTATION",
        },
    }

    if str(row.get("qualification_status") or "") != "QUALIFIED_RESEARCH_CANDIDATE":
        return _wait(base, "WAIT_FINAL_QUALIFICATION", "PHASE6_NOT_QUALIFIED")

    evaluated = _parse_dt(row.get("evaluated_at"))
    if evaluated is None:
        return _wait(base, "WAIT_INTEGRITY", "PHASE6_EVALUATED_AT_MISSING")
    qualification_key = f"{oid}|{gid}"
    if qualification_key in pre_activation_qualified_keys:
        return _wait(
            base,
            "OBSERVE_PRE_ACTIVATION_QUALIFIED_CANDIDATE",
            "PRE_PHASE7_QUALIFICATION_NO_RETROACTIVE_TARGET_PLAN",
        )

    admission = evaluate_admission(row, admission_dependencies)
    base["canonical_admission"] = admission
    identity = admission.get("identity") if isinstance(admission.get("identity"), Mapping) else {}
    base["canonical_parent_thesis_id"] = identity.get("parent_thesis_id")
    base["canonical_lane_entry_timing_id"] = identity.get("lane_entry_timing_id")
    if admission.get("eligible") is not True:
        return _wait(
            base,
            "WAIT_CANONICAL_ADMISSION_DEPENDENCY",
            str(admission.get("reason_code") or "CANONICAL_ADMISSION_NOT_ELIGIBLE"),
        )

    entry = _float(row.get("candidate_entry_reference"))
    invalid = _invalidation_price(row)
    if entry is None or invalid is None or not (0 < invalid < entry):
        return _wait(base, "WAIT_TARGET_GEOMETRY", "ENTRY_OR_STRUCTURAL_INVALIDATION_INVALID")

    risk_pct = (entry - invalid) / entry * 100.0
    supplied_risk = _float(row.get("selected_structural_risk_pct"))
    if supplied_risk is None or abs(supplied_risk - risk_pct) > 1e-6:
        return _wait(base, "WAIT_TARGET_GEOMETRY", "STRUCTURAL_RISK_GEOMETRY_MISMATCH")

    room_payload = row.get("room_evidence")
    room = _float(room_payload.get("room_pct")) if isinstance(room_payload, Mapping) else None

    if tick_size is None or tick_size <= 0:
        return _wait(base, "WAIT_TARGET_EXECUTABILITY_METADATA", "PRICE_FILTER_TICK_SIZE_MISSING")

    # Structural lines alone own target prices.  P5 only chooses which
    # existing line can serve as TP1 after the same two-market fee baseline
    # used by PAPER; it never manufactures a percentage target.
    causal_evidence = evidence if isinstance(evidence, Mapping) else None
    structural_lines = _qualified_structural_line_targets(
        row, causal_evidence, entry=entry, invalid=invalid,
        tick_size=tick_size, evaluated_at=now,
    )
    if not structural_lines:
        return _wait(base, "WAIT_STRUCTURAL_TARGET_LEVEL", "CAUSAL_RESISTANCE_LINE_UNAVAILABLE")

    targets, skipped_pre_tp1 = _select_economic_structural_target_ladder(
        structural_lines,
        entry=entry,
    )

    # Optional SHADOW-only preview.  M20 and M21 retain P5-A structural
    # target authority regardless of whether this research packet exists.
    shadow = (causal_evidence.get("fib15m_shadow")
              if isinstance(causal_evidence, Mapping) else None)
    evidence_at = _parse_dt(causal_evidence.get("evidence_as_of")) if isinstance(causal_evidence, Mapping) else None
    shadow_at = _parse_dt(shadow.get("market_data_as_of")) if isinstance(shadow, Mapping) else None
    if (
        isinstance(shadow, Mapping)
        and shadow.get("model") == "SPOT_V4_M10_FIB15M_SHADOW_EVIDENCE_V1"
        and shadow.get("status") == "AVAILABLE"
        and shadow.get("opportunity_id") == oid
        and shadow.get("generation_id") == gid
        and shadow.get("symbol") == row.get("symbol")
        and shadow.get("market_context_id") == row.get("market_context_id")
        and causal_evidence.get("causal_identity_verified") is True
        and shadow_at is not None and evidence_at is not None
        and shadow_at <= evidence_at <= now and shadow_at <= evaluated
    ):
        base["research_annotations"]["hybrid_target_preview"] = _hybrid_target_preview(
            entry=entry, invalid=invalid, tick_size=tick_size,
            evaluated_at=evaluated, structural_lines=structural_lines, packet=shadow,
        )
    base["target_economics"] = {
        "policy_id": "FIRST_CAUSAL_STRUCTURAL_LINE_NET_1PCT_AFTER_TWO_MARKET_FEES_V1",
        "minimum_net_tp1_return_pct": MIN_NET_TP1_RETURN_PCT,
        "market_buy_fee_rate": MARKET_BUY_TAKER_FEE_RATE,
        "market_sell_fee_rate": MARKET_SELL_TAKER_FEE_RATE,
        "structural_line_count": len(structural_lines),
        "skipped_pre_tp1_count": len(skipped_pre_tp1),
        "skipped_pre_tp1_structural_lines": skipped_pre_tp1,
        "target_price_mutation": False,
        "synthetic_target_generation": False,
    }
    if not targets:
        return _wait(
            base,
            "WAIT_TARGET_ECONOMICS",
            "NO_CAUSAL_STRUCTURAL_LINE_MEETS_MINIMUM_NET_TP1_RETURN",
        )

    tp1 = float(targets[0]["price"])
    normalized_tp1_pct = float(targets[0]["return_pct"])
    min_tp1_pct = None
    evidence_used = True
    lane_policy = {
        "requested_lane": row.get("lane"),
        "effective_lane": row.get("lane"),
        "max_targets": None,
        "policy_id": "ALL_CAUSAL_STRUCTURAL_LINES_NO_COUNT_CAP_V1",
    }
    max_targets = None

    # Evidence can supply observed levels, not silently promote an exit-allocation policy.
    exit_plan = _exit_policy(None, target_count=len(targets), lane=str(row.get("lane") or DEFAULT_LANE))
    if exit_plan.get("policy_complete") is not True:
        return _wait(
            base,
            "WAIT_EXIT_POLICY",
            str(exit_plan.get("policy_incomplete_reason") or "EXIT_POLICY_INCOMPLETE"),
        )
    if abs(float(exit_plan["allocation_sum"]) - 1.0) > 1e-9:
        return _wait(base, "WAIT_EXIT_POLICY", "EXIT_ALLOCATION_SUM_INVALID")

    base.update({
        "target_exit_status": "TARGET_EXIT_PLAN_RESEARCH_CANDIDATE",
        "target_exit_complete": True,
        "target_plan": {
            "entry_reference": entry,
            "structural_invalidation": invalid,
            "structural_invalidation_selection": dict(row.get("invalidation_selection") or {}),
            "risk_pct": round(risk_pct, 6),
            "minimum_tp1_pct": None,
            "minimum_net_tp1_return_pct": MIN_NET_TP1_RETURN_PCT,
            "market_buy_fee_rate": MARKET_BUY_TAKER_FEE_RATE,
            "market_sell_fee_rate": MARKET_SELL_TAKER_FEE_RATE,
            "room_pct": round(room, 6) if room is not None else None,
            "room_used_for_decision": False,
            "tick_size": tick_size,
            "tick_policy": {
                "tp1": "FLOOR_OBSERVED_LINE",
                "later_targets": "FLOOR_EXISTING_LEVEL",
            },
            "target_count": len(targets),
            "structural_line_count": len(structural_lines),
            "skipped_pre_tp1_count": len(skipped_pre_tp1),
            "skipped_pre_tp1_structural_lines": skipped_pre_tp1,
            "max_targets_for_lane": max_targets,
            "lane_target_policy": lane_policy,
            "default_ladder_policy": {
                "policy_id": "DISABLED_SYNTHETIC_TARGET_LADDER",
                "formula": None,
                "tp1_contract": "FIRST_CAUSAL_STRUCTURAL_LINE_NET_1PCT_AFTER_TWO_MARKET_FEES",
                "strategy_required": False,
                "profile_required": False,
                "tick_rounding": "FLOOR_OBSERVED_LINE",
            },
            "targets": targets,
            "structural_target_evidence_used": evidence_used,
            "default_lane_ladder_used": False,
        },
        "exit_plan": exit_plan,
        "reason_codes": [
            "PHASE6_QUALIFIED",
            "POST_PHASE7_ACTIVATION",
            "TARGET_GEOMETRY_FROM_QUALIFIED_ENTRY_AND_STRUCTURAL_INVALIDATION",
            "TP_LEVELS_FROM_CAUSAL_STRUCTURAL_LINES_ONLY",
            "TP1_FIRST_STRUCTURAL_LINE_MEETING_NET_1PCT_AFTER_TWO_MARKET_FEES",
            "RESEARCH_ROOM_RESISTANCE_EXCLUDED_FROM_DECISION_DEPENDENCY",
            "BINANCE_PRICE_FILTER_TICK_NORMALIZED",
            "STRUCTURAL_TARGET_DEPTH_NOT_CAPPED",
            "STRATEGY_PROFILE_NULL_DO_NOT_BLOCK_TARGET_LADDER",
            "DEFAULT_RISK_SPACING_LADDER_FORWARD_ONLY",
            "EXIT_STANDARD_60_TP1_20_TP2_20_RUNNER_FRESH_STRUCTURE_RATCHET_MAX_HOLD",
            str(admission.get("reason_code") or "FAST_PARENT_TIMING_BYPASS"),
        ],
    })
    return base


def build_target_exit_registry(
    *,
    qualification_state: Mapping[str, Any],
    tick_size_by_symbol: Mapping[str, Any] | None = None,
    target_exit_evidence_state: Mapping[str, Any] | None = None,
    parent_thesis_state: Mapping[str, Any] | None = None,
    lane_entry_timing_state: Mapping[str, Any] | None = None,
    prior_state: Mapping[str, Any] | None = None,
    evaluated_at: Any = None,
    activation_watermark: Any = None,
    upstream_max_age_minutes: float = 15.0,
    evidence_max_age_minutes: float = 15.0,
    dependency_max_age_minutes: float = 15.0,
) -> dict[str, Any]:
    if str(qualification_state.get("model") or "") != UPSTREAM_MODEL:
        raise ValueError("PHASE7_QUALIFICATION_MODEL_MISMATCH")

    source_time = _parse_dt(qualification_state.get("evaluated_at"))
    if source_time is None:
        raise ValueError("PHASE7_UPSTREAM_TIME_INVALID")
    now = _parse_dt(evaluated_at) or datetime.now(UTC)
    age = (now - source_time).total_seconds()
    if age < -1.0:
        raise ValueError("PHASE7_UPSTREAM_FROM_FUTURE")
    if age > float(upstream_max_age_minutes) * 60.0:
        raise ValueError("PHASE7_UPSTREAM_STALE")

    inherited = _parse_dt((prior_state or {}).get("activation_watermark"))
    activation = _parse_dt(activation_watermark) or inherited or now

    admission_dependencies = prepare_admission_dependencies(
        parent_thesis_state=parent_thesis_state,
        lane_entry_timing_state=lane_entry_timing_state,
        evaluated_at=now,
        max_age_minutes=dependency_max_age_minutes,
    )

    evidence = _evidence_index(target_exit_evidence_state)
    tick_size_by_symbol = tick_size_by_symbol or {}

    upstream_rows = [
        row for row in qualification_state.get("contexts") or []
        if isinstance(row, Mapping)
    ]
    inherited_pre_activation = {
        str(value)
        for value in (prior_state or {}).get("pre_activation_qualified_keys") or []
        if value
    }
    if prior_state is None:
        inherited_pre_activation = {
            f"{str(row.get('opportunity_id') or '')}|{str(row.get('generation_id') or '')}"
            for row in upstream_rows
            if str(row.get("qualification_status") or "") == "QUALIFIED_RESEARCH_CANDIDATE"
        }

    ids = [str(row.get("opportunity_id") or "") for row in upstream_rows]
    if any(not oid for oid in ids):
        raise ValueError("PHASE7_OPPORTUNITY_ID_MISSING")
    if len(ids) != len(set(ids)):
        raise ValueError("PHASE7_OPPORTUNITY_ID_DUPLICATE")

    contexts: list[dict[str, Any]] = []
    for row in upstream_rows:
        oid = str(row.get("opportunity_id") or "")
        gid = str(row.get("generation_id") or "")
        symbol = str(row.get("symbol") or "")
        contexts.append(_classify(
            row,
            now=now,
            activation=activation,
            tick_size=_float(tick_size_by_symbol.get(symbol)),
            evidence=evidence.get((oid, gid)),
            evidence_max_age_minutes=evidence_max_age_minutes,
            pre_activation_qualified_keys=inherited_pre_activation,
            admission_dependencies=admission_dependencies,
        ))

    contexts.sort(key=lambda row: (str(row.get("symbol") or ""), str(row.get("opportunity_id") or "")))
    statuses = Counter(str(row.get("target_exit_status") or "UNKNOWN") for row in contexts)

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(now),
        "activation_watermark": _iso(activation),
        "pre_activation_qualified_keys": sorted(inherited_pre_activation),
        "upstream": {
            "model": UPSTREAM_MODEL,
            "schema_version": qualification_state.get("schema_version"),
            "evaluated_at": _iso(source_time),
            "source_snapshot_age_seconds": age,
            "opportunity_count": len(upstream_rows),
            "evidence_model": (
                target_exit_evidence_state.get("model")
                if isinstance(target_exit_evidence_state, Mapping)
                else None
            ),
            "parent_thesis_model": (
                parent_thesis_state.get("model")
                if isinstance(parent_thesis_state, Mapping)
                else None
            ),
            "parent_thesis_status": admission_dependencies.get("parent_status"),
            "lane_entry_timing_model": (
                lane_entry_timing_state.get("model")
                if isinstance(lane_entry_timing_state, Mapping)
                else None
            ),
            "lane_entry_timing_status": admission_dependencies.get("timing_status"),
        },
        "counts": {
            "opportunities": len(contexts),
            "target_exit_research_candidates": sum(
                row.get("target_exit_status") == "TARGET_EXIT_PLAN_RESEARCH_CANDIDATE"
                for row in contexts
            ),
            "target_exit_statuses": dict(sorted(statuses.items())),
            "canonical_admission_pass": sum(
                isinstance(row.get("canonical_admission"), Mapping)
                and row["canonical_admission"].get("eligible") is True
                for row in contexts
            ),
        },
        "target_exit_semantics": {
            "tp1_minimum_pct": None,
            "minimum_rr": None,
            "minimum_net_tp1_return_pct": MIN_NET_TP1_RETURN_PCT,
            "market_buy_fee_rate": MARKET_BUY_TAKER_FEE_RATE,
            "market_sell_fee_rate": MARKET_SELL_TAKER_FEE_RATE,
            "tp1_contract": "FIRST_CAUSAL_STRUCTURAL_LINE_NET_1PCT_AFTER_TWO_MARKET_FEES",
            "tp1_tick_rounding": "FLOOR",
            "later_target_tick_rounding": "FLOOR",
            "target_count": "ALL_AVAILABLE_DISTINCT_CAUSAL_LINES_NO_FIXED_COUNT_CAP",
            "lane_null_fallback": "FAST",
            "default_ladder_formula": None,
            "strategy_profile_required_for_default_ladder": None,
            "target_evidence_join": "EXACT_OPPORTUNITY_ID_PLUS_GENERATION_ID_ONLY",
            "advanced_runner_router": "DEFERRED_POST_TP2_RUNNER_HORIZON_SELECTOR",
            "default_exit_policy": "STANDARD_60_20_20_REFERENCE_V1_PROMOTED_P5B",
            "canonical_ready": "DEFER_PHASE8",
            "medium_swing_admission": "REQUIRE_CANONICAL_PARENT_PLUS_TIMING_FAST_BYPASS",
        },
        "opportunity_identity_preserved": True,
        "generation_identity_preserved": True,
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
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "shadow_only": True,
        "contexts": contexts,
    }


def _signature(row: Mapping[str, Any]) -> tuple[Any, ...]:
    target_plan = row.get("target_plan")
    targets = target_plan.get("targets") if isinstance(target_plan, Mapping) else []
    exit_plan = row.get("exit_plan")
    return (
        row.get("target_exit_status"),
        row.get("generation_id"),
        tuple((item.get("level"), item.get("price")) for item in targets or [] if isinstance(item, Mapping)),
        exit_plan.get("exit_policy_id") if isinstance(exit_plan, Mapping) else None,
        tuple(row.get("reason_codes") or []),
    )


def classify_target_exit_changes(
    prior_state: Mapping[str, Any] | None,
    current_state: Mapping[str, Any],
) -> list[dict[str, Any]]:
    prior = {
        str(row.get("opportunity_id") or ""): row
        for row in (prior_state or {}).get("contexts") or []
        if isinstance(row, Mapping) and row.get("opportunity_id")
    }
    events: list[dict[str, Any]] = []
    for row in current_state.get("contexts") or []:
        if not isinstance(row, Mapping):
            continue
        oid = str(row.get("opportunity_id") or "")
        before = prior.get(oid)
        if before is None:
            event_type = "FINAL_TARGET_EXIT_INITIALIZED"
        elif _signature(before) != _signature(row):
            event_type = "FINAL_TARGET_EXIT_STATE_CHANGED"
        else:
            continue
        events.append({
            "event_type": event_type,
            "observed_at": current_state.get("evaluated_at"),
            "opportunity_id": oid,
            "generation_id": row.get("generation_id"),
            "symbol": row.get("symbol"),
            "target_exit_status": row.get("target_exit_status"),
            "target_exit_plan_id": row.get("target_exit_plan_id"),
            "execution_effect": "NONE",
            "ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        })
    return events


__all__ = [
    "ALLOWED_EXIT_POLICIES",
    "DECISION_AUTHORITY",
    "EVIDENCE_MODEL",
    "EXECUTION_EFFECT",
    "DEFAULT_LANE",
    "LANE_TARGET_CAPACITY",
    "MAX_TARGETS",
    "MIN_RR",
    "MIN_TP1_PCT",
    "MODEL",
    "SCHEMA_VERSION",
    "UPSTREAM_MODEL",
    "build_target_exit_registry",
    "classify_target_exit_changes",
]
