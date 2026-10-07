from __future__ import annotations

"""Shadow thesis/confluence reconciler for Spot V4.

This module consumes already-normalized Session-2 evidence items. It does not
fetch market data, compute indicators, mutate canonical READY, or execute orders.
Resolution is rule-based and precedence-based, never a score/vote counter.
"""

from datetime import UTC, datetime
from typing import Any, Mapping, Sequence

from screener_v33.spot_v4.confluence_evidence_contract_v1 import (
    build_contract_snapshot,
    validate_exact_identity,
)

MODEL = "SPOT_V4_CONFLUENCE_THESIS_RECONCILER_V1"
SCHEMA_VERSION = "1.0.0"
DECISION_AUTHORITY = "RESEARCH_SHADOW_ONLY"
EXECUTION_EFFECT = "NONE"

THESIS_STATES = frozenset({
    "TREND_CONTINUATION",
    "PULLBACK_HEALTHY",
    "BOUNCE_DEVELOPING",
    "BOUNCE_CONFIRMING",
    "REACCELERATION_CONFIRMED",
    "CORRECTION_RISK",
    "TRENDLINE_BREAK",
    "FAILED_RECLAIM",
    "STRUCTURE_REVERSAL",
    "RANGE_NO_EDGE",
})

PHASE_BY_THESIS = {
    "TREND_CONTINUATION": "CONTINUATION",
    "PULLBACK_HEALTHY": "PULLBACK",
    "BOUNCE_DEVELOPING": "BOUNCE",
    "BOUNCE_CONFIRMING": "BOUNCE",
    "REACCELERATION_CONFIRMED": "REACCELERATION",
    "CORRECTION_RISK": "CORRECTION",
    "TRENDLINE_BREAK": "BREAK",
    "FAILED_RECLAIM": "CORRECTION",
    "STRUCTURE_REVERSAL": "REVERSAL",
    "RANGE_NO_EDGE": "RANGE",
}

MUTATION_GUARDS = {
    "strategy_mutation": False,
    "profile_mutation": False,
    "entry_mutation": False,
    "invalidation_mutation": False,
    "target_mutation": False,
    "ready_mutation": False,
    "paper_mutation": False,
    "telegram_mutation": False,
    "be_mutation": False,
    "live_order_change": False,
}


def _parse_dt(value: Any) -> datetime:
    if isinstance(value, datetime):
        dt = value
    else:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError("CONFLUENCE_THESIS_EVALUATED_AT_INVALID")
    return dt.astimezone(UTC)


def _upper(value: Any) -> str:
    return str(value or "").upper().strip()


def _value(item: Mapping[str, Any]) -> Mapping[str, Any]:
    value = item.get("value")
    return value if isinstance(value, Mapping) else {}


def _name(item: Mapping[str, Any]) -> str:
    return _upper(item.get("evidence_name"))


def _is_structure(item: Mapping[str, Any]) -> bool:
    name = _name(item)
    return "STRUCTURE" in name or "PARENT_THESIS" in name or "LANE_ENTRY_TIMING" in name


def _is_flow(item: Mapping[str, Any]) -> bool:
    name = _name(item)
    return any(token in name for token in ("FLOW", "VOLUME", "RVOL", "TAKER"))


def _is_entry_quality(item: Mapping[str, Any]) -> bool:
    name = _name(item)
    return any(token in name for token in ("ENTRY_QUALITY", "ANTI_CHASE", "ROOM", "RESISTANCE"))


def _is_trendline(item: Mapping[str, Any]) -> bool:
    return _name(item) == "TRENDLINE20_DYNAMIC_GEOMETRY" or "TRENDLINE" in _name(item)


def _is_momentum(item: Mapping[str, Any]) -> bool:
    return _name(item) == "RSI_MACD_MOMENTUM" or "MOMENTUM" in _name(item)


def _tf(items: Sequence[Mapping[str, Any]], timeframe: str) -> list[Mapping[str, Any]]:
    wanted = _upper(timeframe)
    return [item for item in items if _upper(item.get("timeframe")) == wanted]


def _state(items: Sequence[Mapping[str, Any]], state: str) -> list[Mapping[str, Any]]:
    wanted = _upper(state)
    return [item for item in items if _upper(item.get("state")) == wanted]


def _structure_state(
    items: Sequence[Mapping[str, Any]],
    timeframe: str,
    state: str,
) -> bool:
    return any(
        _is_structure(item) and _upper(item.get("state")) == state
        for item in _tf(items, timeframe)
    )


def _structure_flag(
    items: Sequence[Mapping[str, Any]],
    timeframe: str,
    *flags: str,
) -> bool:
    for item in _tf(items, timeframe):
        if not _is_structure(item):
            continue
        value = _value(item)
        for flag in flags:
            if value.get(flag) is True:
                return True
            if _upper(value.get("structure_state")) == _upper(flag):
                return True
            if _upper(value.get("event")) == _upper(flag):
                return True
    return False


def _trendline_values(items: Sequence[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    return [_value(item) for item in items if _is_trendline(item)]


def _location_valid(items: Sequence[Mapping[str, Any]]) -> bool:
    return any(
        _upper(value.get("location_state")) in {"HOLD", "RECLAIM", "RETEST_HOLD"}
        and value.get("adverse") is not True
        for value in _trendline_values(items)
    )


def _trendline_break(items: Sequence[Mapping[str, Any]]) -> bool:
    return any(
        value.get("break_confirmed") is True
        and (
            value.get("adverse") is True
            or _upper(value.get("location_state")) == "BREAKDOWN"
        )
        for value in _trendline_values(items)
    )


def _failed_reclaim(items: Sequence[Mapping[str, Any]]) -> bool:
    for item in items:
        if not _is_trendline(item):
            continue
        value = _value(item)
        if _upper(value.get("location_state")) == "FAILED_RECLAIM":
            return True
        if value.get("failed_retest") is True:
            return True
        if "FAILED_RECLAIM" in _upper(item.get("reason")):
            return True
    return False


def _flow_semantic(items: Sequence[Mapping[str, Any]], semantic: str) -> bool:
    wanted = _upper(semantic)
    for item in items:
        if not _is_flow(item):
            continue
        value = _value(item)
        candidates = (
            value.get("participation_state"),
            value.get("flow_state"),
            value.get("flow_state_research"),
            value.get("volume_state"),
            value.get("semantic"),
        )
        if any(_upper(candidate) == wanted for candidate in candidates):
            return True
    return False


def _flow_confirm(items: Sequence[Mapping[str, Any]]) -> bool:
    return any(
        _is_flow(item) and _upper(item.get("state")) == "CONFIRM"
        for item in items
    )


def _flow_not_expanded(items: Sequence[Mapping[str, Any]]) -> bool:
    flow = [item for item in items if _is_flow(item)]
    if not flow:
        return True
    return not any(_upper(item.get("state")) == "CONFIRM" for item in flow)


def _momentum_state(items: Sequence[Mapping[str, Any]], timeframe: str, state: str) -> bool:
    return any(
        _is_momentum(item) and _upper(item.get("state")) == state
        for item in _tf(items, timeframe)
    )


def _entry_quality_pass(items: Sequence[Mapping[str, Any]]) -> bool:
    matches = [item for item in items if _is_entry_quality(item)]
    if not matches:
        return False
    for item in matches:
        value = _value(item)
        if _upper(item.get("state")) == "CONTRADICT":
            return False
        if value.get("anti_chase_pass") is False or value.get("room_pass") is False:
            return False
    return any(
        _upper(item.get("state")) == "CONFIRM"
        or _value(item).get("anti_chase_pass") is True
        or _value(item).get("room_pass") is True
        for item in matches
    )


def _entry_quality_missing(items: Sequence[Mapping[str, Any]]) -> list[str]:
    matches = [item for item in items if _is_entry_quality(item)]
    if not matches:
        return ["ANTI_CHASE_AND_ROOM_EVIDENCE"]
    missing = []
    if not any(
        _value(item).get("anti_chase_pass") is True
        or "ANTI_CHASE" in _name(item)
        for item in matches
    ):
        missing.append("ANTI_CHASE_PASS")
    if not any(
        _value(item).get("room_pass") is True
        or "ROOM" in _name(item)
        or "RESISTANCE" in _name(item)
        for item in matches
    ):
        missing.append("ROOM_AVAILABLE")
    return missing


def _summaries(items: Sequence[Mapping[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    out = {
        "confirmations": [],
        "contradictions": [],
        "developing": [],
        "neutral": [],
        "unavailable": [],
    }
    bucket = {
        "CONFIRM": "confirmations",
        "CONTRADICT": "contradictions",
        "DEVELOPING": "developing",
        "NEUTRAL": "neutral",
        "UNAVAILABLE": "unavailable",
    }
    for item in items:
        key = bucket[_upper(item.get("state"))]
        out[key].append({
            "evidence_name": item.get("evidence_name"),
            "timeframe": item.get("timeframe"),
            "role": item.get("role"),
            "reason": item.get("reason"),
            "blocking_effect": item.get("blocking_effect"),
        })
    return out


def _resolve_rule(items: Sequence[Mapping[str, Any]]) -> tuple[str, str, list[str], str]:
    htf_confirm = (
        _structure_state(items, "4H", "CONFIRM")
        or _structure_state(items, "1H", "CONFIRM")
        or _structure_state(items, "D1", "CONFIRM")
    )
    one_h_damage = _structure_state(items, "1H", "CONTRADICT")
    four_h_damage = _structure_state(items, "4H", "CONTRADICT")
    fifteen_damage = _structure_state(items, "15M", "CONTRADICT")
    fifteen_confirm = _structure_state(items, "15M", "CONFIRM")
    fifteen_developing = _structure_state(items, "15M", "DEVELOPING")
    five_confirm = _structure_state(items, "5M", "CONFIRM")

    reclaim_15m = _structure_flag(items, "15M", "RECLAIM", "RECLAIM_CONFIRMED")
    bos_15m = _structure_flag(items, "15M", "BOS", "BOS_CONFIRMED")
    choch_5m = _structure_flag(items, "5M", "CHOCH", "CHOCH_CONFIRMED")
    micro_hl_5m = _structure_flag(items, "5M", "MICRO_HL", "HIGHER_LOW")
    bos_5m = _structure_flag(items, "5M", "BOS", "BOS_CONFIRMED")

    location_valid = _location_valid(items)
    failed_reclaim = _failed_reclaim(items)
    trend_break = _trendline_break(items)
    sell_expansion = _flow_semantic(items, "SELL_EXPANDING") or _flow_semantic(items, "SELL_AGGRESSION_EXPANDING")
    pullback_contract = _flow_semantic(items, "CONTRACTING_ON_PULLBACK")
    flow_confirm = _flow_confirm(items)
    quality_pass = _entry_quality_pass(items)

    if failed_reclaim:
        return (
            "FAILED_RECLAIM",
            "FAILED_RECLAIM",
            ["FRESH_STRUCTURE_REVALIDATION"],
            "FAILED_RECLAIM_HAS_PRECEDENCE_OVER_CONTINUATION",
        )

    if (one_h_damage or four_h_damage) and fifteen_damage:
        return (
            "STRUCTURE_REVERSAL",
            "STRUCTURE_REVERSAL",
            ["NEW_PARENT_THESIS_REQUIRED"],
            "HTF_AND_ENTRY_STRUCTURE_BOTH_OPPOSE_CURRENT_SIDE",
        )

    if trend_break and (one_h_damage or fifteen_damage) and sell_expansion:
        return (
            "CORRECTION_RISK",
            "CORRECTION_ACTIVE",
            ["RECLAIM_OR_NEW_STRUCTURE_BASE"],
            "TRENDLINE_BREAK_PLUS_STRUCTURE_DAMAGE_PLUS_SELL_EXPANSION",
        )

    if trend_break:
        return (
            "TRENDLINE_BREAK",
            "TRENDLINE_BREAK",
            ["RECLAIM_CONFIRMATION", "SELLING_FLOW_STATE", "STRUCTURE_REVALIDATION"],
            "ADVERSE_TRENDLINE_BREAK_WITHOUT_FULL_REVERSAL_PROOF",
        )

    if (
        (reclaim_15m or bos_15m or fifteen_confirm)
        and (micro_hl_5m or bos_5m or five_confirm)
        and flow_confirm
        and quality_pass
    ):
        return (
            "REACCELERATION_CONFIRMED",
            "REACCELERATION",
            [],
            "15M_ACCEPTANCE_PLUS_5M_STRUCTURE_PLUS_FLOW_PLUS_ENTRY_QUALITY",
        )

    if location_valid and (reclaim_15m or fifteen_confirm) and (choch_5m or five_confirm):
        if flow_confirm:
            return (
                "BOUNCE_CONFIRMING",
                "BOUNCE_CONFIRMING",
                _entry_quality_missing(items),
                "LOCATION_PLUS_15M_RECLAIM_PLUS_5M_CONFIRMATION_WITH_FLOW",
            )
        return (
            "BOUNCE_DEVELOPING",
            "BOUNCE_DEVELOPING",
            ["FLOW_OR_RVOL_EXPANSION", *_entry_quality_missing(items)],
            "LOCATION_VALID_AND_MICRO_STRUCTURE_IMPROVING_BUT_PARTICIPATION_NOT_CONFIRMED",
        )

    if location_valid and fifteen_developing and choch_5m and _flow_not_expanded(items):
        return (
            "BOUNCE_DEVELOPING",
            "BOUNCE_DEVELOPING",
            ["15M_RECLAIM_CONFIRMATION", "FLOW_OR_RVOL_EXPANSION", *_entry_quality_missing(items)],
            "LOCATION_VALID_15M_RECLAIM_DEVELOPING_5M_CHOCH_FLOW_NOT_EXPANDED",
        )

    if (
        htf_confirm
        and not one_h_damage
        and not fifteen_damage
        and location_valid
        and (pullback_contract or _momentum_state(items, "15M", "DEVELOPING"))
    ):
        return (
            "PULLBACK_HEALTHY",
            "PULLBACK",
            ["15M_REACCELERATION_TRIGGER", "5M_PRECISION_CONFIRMATION"],
            "HTF_STRUCTURE_INTACT_LOCATION_HOLDS_AND_PULLBACK_IS_COOLING_NOT_BREAKING",
        )

    if htf_confirm and fifteen_confirm and (
        _momentum_state(items, "4H", "CONFIRM")
        or _momentum_state(items, "1H", "CONFIRM")
    ):
        return (
            "TREND_CONTINUATION",
            "CONTINUATION",
            ["ENTRY_QUALITY_IF_FRESH_ENTRY"],
            "HTF_AND_ENTRY_STRUCTURE_SUPPORTIVE_WITH_HEALTHY_MOMENTUM",
        )

    return (
        "RANGE_NO_EDGE",
        "RANGE_OR_UNRESOLVED",
        ["CLEAR_STRUCTURE_EDGE", "VALID_LOCATION", "MINIMUM_SUFFICIENT_TRIGGER"],
        "NO_HIGHER_PRECEDENCE_SEMANTIC_RULE_SATISFIED",
    )


def resolve_shadow_thesis(
    *,
    identity: Mapping[str, Any],
    evidence_items: Sequence[Mapping[str, Any]],
    evaluated_at: Any,
) -> dict[str, Any]:
    exact = validate_exact_identity(identity)
    evaluated = _parse_dt(evaluated_at)
    contract = build_contract_snapshot(
        identity=exact,
        evidence_items=evidence_items,
        evaluated_at=evaluated,
    )
    items = contract["evidence_items"]
    summaries = _summaries(items)

    if contract["blocking_conflicts"]:
        thesis = None
        phase = "UNRESOLVED"
        next_needed = [
            f"RESOLVE_{row['effect']}:{row['evidence_name']}:{row['timeframe']}"
            for row in contract["blocking_conflicts"]
        ]
        rule = "BLOCKING_CONFLICT_PRECEDENCE"
        status = "UNRESOLVED_BLOCKING_CONFLICT"
    else:
        thesis, phase, next_needed, rule = _resolve_rule(items)
        status = "RESOLVED_SHADOW"

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": evaluated.isoformat().replace("+00:00", "Z"),
        "identity": exact,
        "resolver_status": status,
        "thesis_state": thesis,
        "price_phase": phase,
        "rule_applied": rule,
        "confirmations": summaries["confirmations"],
        "contradictions": summaries["contradictions"],
        "developing_evidence": summaries["developing"],
        "neutral_evidence": summaries["neutral"],
        "unavailable_evidence": summaries["unavailable"],
        "blocking_conflicts": contract["blocking_conflicts"],
        "non_blocking_risks": contract["non_blocking_risks"],
        "next_evidence_needed": list(dict.fromkeys(next_needed)),
        "timeframe_ownership": contract["timeframe_ownership"],
        "minimum_sufficient_confirmation": True,
        "all_indicators_must_agree": False,
        "score": None,
        "vote": None,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "shadow_only": True,
        **MUTATION_GUARDS,
    }


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "THESIS_STATES",
    "resolve_shadow_thesis",
]
