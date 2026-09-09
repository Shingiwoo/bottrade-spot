#!/usr/bin/env python3
"""Persistent Opportunity + Dynamic Requalification research engine.

Research-only. Keeps opportunity lineage persistent across time and generation
changes while recomputing structural state from current causal evidence.
It never creates canonical READY, paper trades, Telegram messages, or orders.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Iterable, Mapping

MODEL = "SPOT_V4_PERSISTENT_OPPORTUNITY_ENGINE_V1"
SCHEMA_VERSION = "1.0.0"
RESEARCH_ONLY = True


class State(str, Enum):
    DETECTED = "DETECTED"
    OPPORTUNITY_ACTIVE = "OPPORTUNITY_ACTIVE"
    DORMANT = "DORMANT"
    BASE_FORMING = "BASE_FORMING"
    REACCUMULATION = "REACCUMULATION"
    PRE_IGNITION = "PRE_IGNITION"
    STRUCTURE_FORMING = "STRUCTURE_FORMING"
    ENTRY_WINDOW = "ENTRY_WINDOW"
    INVALIDATED = "INVALIDATED"


HARD_INVALIDATION = {
    "STRUCTURAL_INVALIDATION",
    "DELISTED",
    "MARKET_UNAVAILABLE",
    "HARD_PROVENANCE_RESET",
}
HARD_EXECUTION_BLOCKERS = {
    "LIQUIDITY",
    "RISK_CAP",
    "SEVERE_CHASE",
    "DATA_FRESHNESS",
    "MARKET_HARD_RISK",
}
SOFT_EVIDENCE_BLOCKERS = {
    "PERSISTENT_ACCEPTANCE_NOT_YET_CONFIRMED",
    "TRIGGER_CONFIRMATION_REQUIRED",
    "SUPPORT_MATURITY",
    "SMC_CONFIRMATION_REQUIRED",
}


def _dt(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def _iso(value: Any) -> str:
    stamp = _dt(value)
    if stamp is None:
        raise ValueError(f"TIMESTAMP_INVALID:{value}")
    return stamp.isoformat().replace("+00:00", "Z")


def _norm(items: Iterable[Any] | None) -> tuple[str, ...]:
    return tuple(
        sorted({str(item).upper() for item in (items or []) if item not in (None, "")})
    )


@dataclass
class Opportunity:
    opportunity_id: str
    symbol: str
    side: str
    first_detected_at: str
    first_detected_price: float | None = None
    lineage_id: str | None = None
    state: str = State.DETECTED.value
    state_changed_at: str | None = None
    last_observed_at: str | None = None
    generation_ids: list[str] = field(default_factory=list)
    first_pre_ignition_at: str | None = None
    first_structure_at: str | None = None
    first_entry_window_at: str | None = None
    first_5m_execution_at: str | None = None
    first_15m_structure_at: str | None = None
    first_1h_confirmation_at: str | None = None
    invalidated_at: str | None = None
    invalidation_reason: str | None = None
    active_execution_blockers: list[str] = field(default_factory=list)
    soft_evidence_blockers: list[str] = field(default_factory=list)
    transition_history: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        output = asdict(self)
        output["model"] = MODEL
        output["schema_version"] = SCHEMA_VERSION
        output["research_only"] = RESEARCH_ONLY
        output["mutation_contract"] = {
            "ready_mutation": False,
            "strategy_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "live_order_change": False,
        }
        return output


def new_opportunity(
    *,
    opportunity_id: str,
    symbol: str,
    side: str = "LONG",
    detected_at: Any,
    detected_price: Any = None,
    lineage_id: str | None = None,
    generation_id: str | None = None,
) -> Opportunity:
    at = _iso(detected_at)
    opportunity = Opportunity(
        opportunity_id=str(opportunity_id),
        symbol=str(symbol).upper(),
        side=str(side).upper(),
        first_detected_at=at,
        first_detected_price=(float(detected_price) if detected_price is not None else None),
        lineage_id=lineage_id or str(opportunity_id),
        state=State.OPPORTUNITY_ACTIVE.value,
        state_changed_at=at,
        last_observed_at=at,
    )
    if generation_id:
        opportunity.generation_ids.append(str(generation_id))
    opportunity.transition_history.append(
        {
            "from": State.DETECTED.value,
            "to": State.OPPORTUNITY_ACTIVE.value,
            "at": at,
            "reason": "DETECTION_REGISTERED",
        }
    )
    return opportunity


def _transition(opportunity: Opportunity, target: State, at: str, reason: str) -> None:
    if opportunity.state == target.value:
        return
    previous = opportunity.state
    opportunity.state = target.value
    opportunity.state_changed_at = at
    opportunity.transition_history.append(
        {"from": previous, "to": target.value, "at": at, "reason": reason}
    )


def requalify(opportunity: Opportunity, observation: Mapping[str, Any]) -> Opportunity:
    if opportunity.state == State.INVALIDATED.value:
        return opportunity

    observed_at = _iso(observation.get("observed_at"))
    if _dt(observed_at) < _dt(opportunity.first_detected_at):
        raise ValueError("OBSERVED_BEFORE_DETECTION")
    if opportunity.last_observed_at and _dt(observed_at) < _dt(opportunity.last_observed_at):
        raise ValueError("OBSERVATION_TIME_REGRESSION")
    opportunity.last_observed_at = observed_at

    generation_id = observation.get("generation_id")
    if generation_id is not None and str(generation_id) not in opportunity.generation_ids:
        opportunity.generation_ids.append(str(generation_id))

    blockers = set(_norm(observation.get("blockers")))
    invalidation = sorted(blockers & HARD_INVALIDATION)
    if observation.get("structural_invalidated") or invalidation:
        reason = invalidation[0] if invalidation else "STRUCTURAL_INVALIDATION"
        opportunity.invalidated_at = observed_at
        opportunity.invalidation_reason = reason
        _transition(opportunity, State.INVALIDATED, observed_at, reason)
        return opportunity

    execution_blockers = sorted(blockers & HARD_EXECUTION_BLOCKERS)
    soft_evidence = sorted(blockers & SOFT_EVIDENCE_BLOCKERS)
    opportunity.active_execution_blockers = execution_blockers
    opportunity.soft_evidence_blockers = soft_evidence

    # 1H is confidence/context only for FAST/MEDIUM research. It never moves
    # the first entry-window timestamp forward.
    if observation.get("confirmation_1h") and opportunity.first_1h_confirmation_at is None:
        opportunity.first_1h_confirmation_at = observed_at

    structure_15m = bool(
        observation.get("structure_15m")
        or observation.get("bos_15m")
        or observation.get("reclaim_15m")
    )
    execution_5m = bool(
        observation.get("execution_5m")
        or observation.get("retest_5m")
        or observation.get("micro_reclaim_5m")
    )
    if structure_15m and opportunity.first_15m_structure_at is None:
        opportunity.first_15m_structure_at = observed_at
    if execution_5m and opportunity.first_5m_execution_at is None:
        opportunity.first_5m_execution_at = observed_at

    if structure_15m:
        if opportunity.first_structure_at is None:
            opportunity.first_structure_at = observed_at
        if execution_5m and not execution_blockers:
            if opportunity.first_entry_window_at is None:
                opportunity.first_entry_window_at = observed_at
            _transition(
                opportunity,
                State.ENTRY_WINDOW,
                observed_at,
                "15M_STRUCTURE_PLUS_5M_EXECUTION",
            )
        else:
            _transition(
                opportunity,
                State.STRUCTURE_FORMING,
                observed_at,
                "15M_STRUCTURE_CONFIRMED",
            )
        return opportunity

    pre_ignition = bool(
        observation.get("pre_ignition")
        or observation.get("momentum_accelerating")
        or observation.get("volume_accelerating")
    )
    if pre_ignition:
        if opportunity.first_pre_ignition_at is None:
            opportunity.first_pre_ignition_at = observed_at
        _transition(
            opportunity,
            State.PRE_IGNITION,
            observed_at,
            "PRE_IGNITION_EVIDENCE",
        )
    elif observation.get("reaccumulation"):
        _transition(
            opportunity,
            State.REACCUMULATION,
            observed_at,
            "REACCUMULATION_EVIDENCE",
        )
    elif observation.get("base_forming"):
        _transition(
            opportunity,
            State.BASE_FORMING,
            observed_at,
            "BASE_FORMING_EVIDENCE",
        )
    elif observation.get("dormant", True):
        _transition(
            opportunity,
            State.DORMANT,
            observed_at,
            "NO_CURRENT_ENTRY_STRUCTURE",
        )
    return opportunity


def engine_contract() -> dict[str, Any]:
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "research_only": True,
        "lineage_persistent_across_time": True,
        "generation_change_splits_opportunity": False,
        "structure_recomputed_each_observation": True,
        "primary_structure_tf": "15m",
        "execution_precision_tf": "5m",
        "secondary_confirmation_tf": "1h",
        "secondary_confirmation_blocks_entry": False,
        "persistent_acceptance_is_universal_hard_blocker": False,
        "hard_invalidation_blockers": sorted(HARD_INVALIDATION),
        "hard_execution_blockers": sorted(HARD_EXECUTION_BLOCKERS),
        "soft_evidence_blockers": sorted(SOFT_EVIDENCE_BLOCKERS),
        "mutation_contract": {
            "ready_mutation": False,
            "strategy_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "live_order_change": False,
        },
    }


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "State",
    "Opportunity",
    "new_opportunity",
    "requalify",
    "engine_contract",
]
