from __future__ import annotations

"""Research-only evidence contract for Spot V4 confluence reconciliation.

Session-2 freezes schema/ownership semantics only.  This module does not fetch
market data, compute indicators, resolve a thesis, create READY, mutate PAPER,
send Telegram, touch Bottrade Execute, or place orders.
"""

from copy import deepcopy
from datetime import UTC, datetime
from typing import Any, Mapping, Sequence

MODEL = "SPOT_V4_CONFLUENCE_EVIDENCE_RECONCILIATION_CONTRACT_V1"
SCHEMA_VERSION = "1.0.0"
DECISION_AUTHORITY = "RESEARCH_SHADOW_ONLY"
EXECUTION_EFFECT = "NONE"
SHADOW_ONLY = True

EVIDENCE_STATES = frozenset({
    "CONFIRM",
    "CONTRADICT",
    "NEUTRAL",
    "DEVELOPING",
    "UNAVAILABLE",
})
EVIDENCE_ROLES = frozenset({
    "HARD_REQUIREMENT",
    "CONFIRMATION",
    "CONTEXT_RISK_MODIFIER",
})
FRESHNESS_STATES = frozenset({
    "FRESH",
    "STALE",
    "UNAVAILABLE",
    "NOT_APPLICABLE",
})
SUPPORTED_TIMEFRAMES = frozenset({
    "D1",
    "12H",
    "8H",
    "6H",
    "4H",
    "1H",
    "15M",
    "5M",
    "MARKET",
    "NA",
})
TIMEFRAME_ORDER = {
    "D1": 0,
    "12H": 1,
    "8H": 2,
    "6H": 3,
    "4H": 4,
    "1H": 5,
    "15M": 6,
    "5M": 7,
    "MARKET": 8,
    "NA": 9,
}

# This is ownership, not an "all timeframes must agree" rule.
TIMEFRAME_OWNERSHIP = {
    "FAST": {
        "setup_context": ("1H",),
        "parent_thesis": ("1H",),
        "confirmation": (),
        "entry_structure": ("15M",),
        "execution_precision": ("5M",),
        "execution_precision_optional": False,
        "one_hour_is_universal_timing_hard_blocker": False,
    },
    "MEDIUM": {
        "setup_context": ("4H",),
        "parent_thesis": ("1H",),
        "confirmation": (),
        "entry_structure": ("15M",),
        "execution_precision": ("5M",),
        "execution_precision_optional": True,
        "one_hour_is_universal_timing_hard_blocker": False,
    },
    "SWING": {
        "setup_context": ("D1", "4H"),
        "parent_thesis": ("D1", "4H"),
        "confirmation": ("1H",),
        "entry_structure": ("15M",),
        "execution_precision": ("5M",),
        "execution_precision_optional": True,
        "one_hour_is_universal_timing_hard_blocker": False,
    },
}

REQUIRED_IDENTITY_FIELDS = (
    "opportunity_id",
    "generation_id",
    "market_context_id",
    "symbol",
    "lane",
    "side",
)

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
        return None
    return dt.astimezone(UTC)


def _iso(value: Any) -> str | None:
    dt = _parse_dt(value)
    return dt.isoformat().replace("+00:00", "Z") if dt else None


def _required_text(value: Any, field: str) -> str:
    text = str(value or "").strip()
    if not text:
        raise ValueError(f"CONFLUENCE_CONTRACT_{field.upper()}_MISSING")
    return text


def validate_exact_identity(identity: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(identity, Mapping):
        raise ValueError("CONFLUENCE_CONTRACT_IDENTITY_NOT_MAPPING")

    row = dict(identity)
    for field in REQUIRED_IDENTITY_FIELDS:
        _required_text(row.get(field), field)

    lane = str(row["lane"]).upper().strip()
    if lane not in TIMEFRAME_OWNERSHIP:
        raise ValueError("CONFLUENCE_CONTRACT_LANE_UNSUPPORTED")
    side = str(row["side"]).upper().strip()
    if side == "BUY":
        side = "LONG"
    elif side == "SELL":
        side = "SHORT"
    if side not in {"LONG", "SHORT"}:
        raise ValueError("CONFLUENCE_CONTRACT_SIDE_UNSUPPORTED")

    normalized = {
        "opportunity_id": str(row["opportunity_id"]).strip(),
        "generation_id": str(row["generation_id"]).strip(),
        "market_context_id": str(row["market_context_id"]).strip(),
        "symbol": str(row["symbol"]).upper().strip(),
        "lane": lane,
        "side": side,
        # Stronger bridge/plan identities are preserved when their producers
        # expose them, but are not fabricated when canonical current state does
        # not have them.
        "generation_instance_id": row.get("generation_instance_id") or None,
        "entry_plan_id": row.get("entry_plan_id") or None,
        "parent_thesis_id": row.get("parent_thesis_id") or None,
        "lane_entry_timing_id": row.get("lane_entry_timing_id") or None,
    }
    return normalized


def classify_blocking_effect(
    *,
    state: str,
    role: str,
    freshness_status: str,
) -> str:
    state = str(state or "").upper()
    role = str(role or "").upper()
    freshness_status = str(freshness_status or "").upper()

    if state not in EVIDENCE_STATES:
        raise ValueError("CONFLUENCE_CONTRACT_EVIDENCE_STATE_UNSUPPORTED")
    if role not in EVIDENCE_ROLES:
        raise ValueError("CONFLUENCE_CONTRACT_EVIDENCE_ROLE_UNSUPPORTED")
    if freshness_status not in FRESHNESS_STATES:
        raise ValueError("CONFLUENCE_CONTRACT_FRESHNESS_UNSUPPORTED")

    if freshness_status == "STALE":
        return (
            "BLOCKING_STALE_REQUIRED_EVIDENCE"
            if role == "HARD_REQUIREMENT"
            else "NON_BLOCKING_STALE_RISK"
        )

    if state == "UNAVAILABLE":
        return (
            "BLOCKING_MISSING_REQUIRED_EVIDENCE"
            if role == "HARD_REQUIREMENT"
            else "NON_BLOCKING_UNAVAILABLE"
        )

    if state == "CONTRADICT":
        return (
            "BLOCKING_CONTRADICTION"
            if role == "HARD_REQUIREMENT"
            else "NON_BLOCKING_CONTRADICTION"
        )

    return "NONE"


def validate_evidence_item(item: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(item, Mapping):
        raise ValueError("CONFLUENCE_CONTRACT_EVIDENCE_NOT_MAPPING")

    row = dict(item)
    for field in (
        "evidence_name",
        "source_owner",
        "source_model",
        "source_schema_version",
        "timeframe",
        "state",
        "role",
        "freshness_status",
        "observed_at",
        "reason",
    ):
        _required_text(row.get(field), field)

    timeframe = str(row["timeframe"]).upper().strip()
    state = str(row["state"]).upper().strip()
    role = str(row["role"]).upper().strip()
    freshness = str(row["freshness_status"]).upper().strip()

    if timeframe not in SUPPORTED_TIMEFRAMES:
        raise ValueError("CONFLUENCE_CONTRACT_TIMEFRAME_UNSUPPORTED")
    if state not in EVIDENCE_STATES:
        raise ValueError("CONFLUENCE_CONTRACT_EVIDENCE_STATE_UNSUPPORTED")
    if role not in EVIDENCE_ROLES:
        raise ValueError("CONFLUENCE_CONTRACT_EVIDENCE_ROLE_UNSUPPORTED")
    if freshness not in FRESHNESS_STATES:
        raise ValueError("CONFLUENCE_CONTRACT_FRESHNESS_UNSUPPORTED")

    observed_at = _parse_dt(row["observed_at"])
    if observed_at is None:
        raise ValueError("CONFLUENCE_CONTRACT_OBSERVED_AT_INVALID")

    source_event_at = _parse_dt(row.get("source_event_at"))
    if state != "UNAVAILABLE" and source_event_at is None:
        raise ValueError("CONFLUENCE_CONTRACT_SOURCE_EVENT_AT_REQUIRED")
    if source_event_at is not None and source_event_at > observed_at:
        raise ValueError("CONFLUENCE_CONTRACT_FUTURE_SOURCE_EVENT_FORBIDDEN")

    if state == "UNAVAILABLE" and freshness != "UNAVAILABLE":
        raise ValueError("CONFLUENCE_CONTRACT_UNAVAILABLE_REQUIRES_UNAVAILABLE_FRESHNESS")
    if freshness == "UNAVAILABLE" and state != "UNAVAILABLE":
        raise ValueError("CONFLUENCE_CONTRACT_UNAVAILABLE_FRESHNESS_REQUIRES_UNAVAILABLE_STATE")

    causal = row.get("causal_boundary_verified")
    if causal not in {True, False}:
        raise ValueError("CONFLUENCE_CONTRACT_CAUSAL_BOUNDARY_REQUIRED")
    if causal is False and state != "UNAVAILABLE":
        raise ValueError("CONFLUENCE_CONTRACT_NONCAUSAL_EVIDENCE_CANNOT_ASSERT_STATE")

    if row.get("future_source_read") is not False:
        raise ValueError("CONFLUENCE_CONTRACT_FUTURE_SOURCE_READ_FORBIDDEN")
    if row.get("outcome_source_read") is not False:
        raise ValueError("CONFLUENCE_CONTRACT_OUTCOME_SOURCE_READ_FORBIDDEN")

    blocking_effect = classify_blocking_effect(
        state=state,
        role=role,
        freshness_status=freshness,
    )
    supplied_effect = row.get("blocking_effect")
    if supplied_effect not in (None, blocking_effect):
        raise ValueError("CONFLUENCE_CONTRACT_BLOCKING_EFFECT_MISMATCH")

    row.update({
        "evidence_name": str(row["evidence_name"]).strip(),
        "source_owner": str(row["source_owner"]).strip(),
        "source_model": str(row["source_model"]).strip(),
        "source_schema_version": str(row["source_schema_version"]).strip(),
        "timeframe": timeframe,
        "state": state,
        "role": role,
        "freshness_status": freshness,
        "observed_at": _iso(observed_at),
        "source_event_at": _iso(source_event_at),
        "causal_boundary_verified": bool(causal),
        "future_source_read": False,
        "outcome_source_read": False,
        "blocking_effect": blocking_effect,
        "reason": str(row["reason"]).strip(),
    })
    return row


def build_contract_snapshot(
    *,
    identity: Mapping[str, Any],
    evidence_items: Sequence[Mapping[str, Any]],
    evaluated_at: Any,
) -> dict[str, Any]:
    """Build a deterministic shadow contract envelope.

    This only validates/labels evidence semantics. It intentionally does not
    resolve a thesis, compute a score/vote, or authorize any trading action.
    """

    exact_identity = validate_exact_identity(identity)
    evaluated = _parse_dt(evaluated_at)
    if evaluated is None:
        raise ValueError("CONFLUENCE_CONTRACT_EVALUATED_AT_INVALID")

    validated = [validate_evidence_item(item) for item in evidence_items]
    seen: set[tuple[str, str, str]] = set()
    for item in validated:
        key = (
            str(item["evidence_name"]),
            str(item["timeframe"]),
            str(item["source_model"]),
        )
        if key in seen:
            raise ValueError("CONFLUENCE_CONTRACT_DUPLICATE_EVIDENCE_KEY")
        seen.add(key)

    validated.sort(
        key=lambda item: (
            TIMEFRAME_ORDER[str(item["timeframe"])],
            str(item["evidence_name"]),
            str(item["source_model"]),
            str(item["observed_at"]),
        )
    )

    blocking = [
        {
            "evidence_name": item["evidence_name"],
            "timeframe": item["timeframe"],
            "effect": item["blocking_effect"],
            "reason": item["reason"],
        }
        for item in validated
        if str(item["blocking_effect"]).startswith("BLOCKING_")
    ]
    non_blocking = [
        {
            "evidence_name": item["evidence_name"],
            "timeframe": item["timeframe"],
            "effect": item["blocking_effect"],
            "reason": item["reason"],
        }
        for item in validated
        if str(item["blocking_effect"]).startswith("NON_BLOCKING_")
    ]

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(evaluated),
        "identity": exact_identity,
        "timeframe_ownership": deepcopy(TIMEFRAME_OWNERSHIP[exact_identity["lane"]]),
        "evidence_items": validated,
        "blocking_conflicts": blocking,
        "non_blocking_risks": non_blocking,
        "decision_state": "SHADOW_CONTRACT_ONLY",
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "shadow_only": SHADOW_ONLY,
        **MUTATION_GUARDS,
    }
