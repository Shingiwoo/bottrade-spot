from __future__ import annotations

"""Pure V4 promotion/re-arm contracts adapted from the validated R3.4.1 research.

Nothing in this module opens trades, mutates canonical blockers, or creates
READY_SIGNAL.  It provides deterministic identities and shadow decisions so the
Spot cohort can be evaluated before a separate canonical promotion change.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
import hashlib
import json
import math
from typing import Any, Iterable, Mapping

VERSION = "SPOT_V4_PROMOTION_REARM_CONTRACTS_V1"
LINEAGE_VERSION = "SPOT_V4_REARM_LINEAGE_ID_V1"
GENERATION_VERSION = "SPOT_V4_REARM_GENERATION_ID_V1"
PLAN_VERSION = "SPOT_V4_PLAN_SNAPSHOT_ID_V1"
ACCEPTANCE_VERSION = "SPOT_V4_CONTINUATION_ACCEPTANCE_PROXY_V1"
REARM_VERSION = "SPOT_V4_POST_TERMINAL_REARM_V1"
ATTRIBUTION_VERSION = "SPOT_V4_READY_EXECUTABILITY_ATTRIBUTION_V1"
FAMILY_VERSION = "SPOT_V4_ACTIVE_GENERATION_ARBITRATION_V1"


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    text = str(value).strip().replace("Z", "+00:00")
    if text.endswith(" UTC"):
        text = text[:-4] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _hash(prefix: str, payload: Mapping[str, Any], length: int = 20) -> str:
    raw = json.dumps(dict(payload), sort_keys=True, separators=(",", ":"), default=str)
    return prefix + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:length]


def stable_lineage_id(
    *,
    symbol: str,
    side: str = "LONG",
    origin_id: Any = None,
    origin_at: Any = None,
) -> str:
    """Identity for one continuous macro thesis.

    Raw scanner episode IDs are intentionally excluded.  An event provenance
    upgrade (for example composite -> BOS) must not split a continuous thesis.
    """
    return _hash(
        "SL-",
        {
            "version": LINEAGE_VERSION,
            "symbol": str(symbol).upper(),
            "side": str(side).upper(),
            "origin_id": origin_id,
            "origin_at": _ts(origin_at).isoformat() if _ts(origin_at) else str(origin_at or ""),
        },
    )


def stable_generation_id(
    *,
    lineage_id: str,
    trigger_at: Any,
    event: str | None,
    breakout_level: Any = None,
    structural_pivot: Any = None,
) -> str:
    stamp = _ts(trigger_at)
    return _hash(
        "SG-",
        {
            "version": GENERATION_VERSION,
            "lineage_id": lineage_id,
            "trigger_at": stamp.isoformat() if stamp else str(trigger_at or ""),
            "event": str(event or "NO_EVENT").upper(),
            "breakout": round(float(breakout_level), 10) if _float(breakout_level) is not None else None,
            "pivot": round(float(structural_pivot), 10) if _float(structural_pivot) is not None else None,
        },
    )


def stable_plan_snapshot_id(
    *,
    generation_id: str,
    entry: Any,
    invalid: Any,
    tp1: Any = None,
    support_source: str | None = None,
) -> str:
    def q(value: Any) -> float | None:
        number = _float(value)
        return round(number, 10) if number is not None else None

    return _hash(
        "SP-",
        {
            "version": PLAN_VERSION,
            "generation_id": generation_id,
            "entry": q(entry),
            "invalid": q(invalid),
            "tp1": q(tp1),
            "support_source": str(support_source or "NONE").upper(),
        },
    )


def continuation_acceptance_proxy(evidence: Mapping[str, Any]) -> dict[str, Any]:
    """Closed-candle continuation acceptance with a fail-closed proxy.

    Proxy qualification mirrors the useful Futures contract but retains the
    user's Spot continuation rule: a fresh continuation trigger, structural
    pullback/HL context, EMA13 hold for >=4 closed bars on 5M or 15M, and
    contracting opposing volume.
    """
    canonical_present = "acceptance_confirmed" in evidence
    canonical = bool(evidence.get("acceptance_confirmed"))
    continuation_trigger = bool(
        evidence.get("continuation_trigger_v2")
        or evidence.get("continuation_trigger")
        or evidence.get("fresh_continuation_trigger")
    )
    structural_pullback = bool(
        evidence.get("structural_pullback")
        or evidence.get("higher_low")
        or evidence.get("accepted_retest")
        or evidence.get("role_reversal_accepted")
    )
    hold_5m = int(evidence.get("ema13_hold_5m") or 0)
    hold_15m = int(evidence.get("ema13_hold_15m") or 0)
    ema_hold = hold_5m >= 4 or hold_15m >= 4
    opposing_contracting = bool(
        evidence.get("opposing_volume_contracting")
        or evidence.get("sell_volume_contracting")
        or evidence.get("bearish_volume_contracting")
    )
    proxy = bool(continuation_trigger and structural_pullback and ema_hold and opposing_contracting)
    accepted = bool(canonical or proxy)
    source = (
        "CANONICAL_ACCEPTANCE_CONFIRMED"
        if canonical
        else "CONTINUATION_ACCEPTANCE_PROXY"
        if proxy
        else "NO_ACCEPTANCE_EVIDENCE"
    )
    return {
        "version": ACCEPTANCE_VERSION,
        "execution_effect": "NONE",
        "canonical_present": canonical_present,
        "canonical_acceptance_confirmed": canonical,
        "proxy_qualified": proxy,
        "accepted_for_rearm_shadow": accepted,
        "source": source,
        "continuation_trigger": continuation_trigger,
        "structural_pullback": structural_pullback,
        "ema13_hold_5m": hold_5m,
        "ema13_hold_15m": hold_15m,
        "ema13_hold": ema_hold,
        "opposing_volume_contracting": opposing_contracting,
    }


@dataclass(frozen=True)
class RearmDecision:
    applicable: bool
    qualified: bool
    state: str
    blockers: tuple[str, ...]
    seconds_since_terminal: float | None
    cooldown_seconds: int
    acceptance: dict[str, Any]
    version: str = REARM_VERSION
    execution_effect: str = "NONE"


def evaluate_post_terminal_rearm(
    *,
    side: str,
    prior_terminal_at: Any,
    evaluated_at: Any,
    prior_generation_id: str | None,
    new_generation_id: str | None,
    acceptance_evidence: Mapping[str, Any],
    fresh_structure: bool,
    structural_reset: bool,
    room_valid: bool,
    geometry_valid: bool,
    stop_safety_valid: bool,
    late_chase: bool,
    cooldown_seconds: int = 900,
    current_execution_state: str = "WATCH_BASE",
    executable_shadow: bool = False,
) -> RearmDecision:
    terminal = _ts(prior_terminal_at)
    current = _ts(evaluated_at)
    acceptance = continuation_acceptance_proxy(acceptance_evidence)
    blockers: list[str] = []
    side = str(side or "").upper()
    if side not in {"LONG", "SHORT"}:
        blockers.append("INVALID_SIDE")
    if terminal is None:
        return RearmDecision(
            applicable=False,
            qualified=False,
            state="NO_PRIOR_TERMINAL",
            blockers=(),
            seconds_since_terminal=None,
            cooldown_seconds=max(0, int(cooldown_seconds)),
            acceptance=acceptance,
        )
    age = (current - terminal).total_seconds() if current is not None else None
    cooldown_seconds = max(0, int(cooldown_seconds))
    generation_changed = bool(new_generation_id and new_generation_id != prior_generation_id)
    if not generation_changed:
        blockers.append("NEW_PLAN_GENERATION_REQUIRED")
    if age is None or age < cooldown_seconds:
        blockers.append("REARM_COOLDOWN_ACTIVE")
    if not fresh_structure:
        blockers.append("FRESH_STRUCTURE_AFTER_TERMINAL_REQUIRED")
    if not structural_reset:
        blockers.append("STRUCTURAL_RESET_EVIDENCE_REQUIRED")
    if not acceptance["accepted_for_rearm_shadow"]:
        blockers.append("ENTRY_ACCEPTANCE_REQUIRED")
    if not room_valid:
        blockers.append("ROOM_REVALIDATION_REQUIRED")
    if not geometry_valid:
        blockers.append("GEOMETRY_REVALIDATION_REQUIRED")
    if not stop_safety_valid:
        blockers.append("STOP_SAFETY_REVALIDATION_REQUIRED")
    if late_chase:
        blockers.append("SECOND_IMPULSE_ALREADY_LATE")
    blockers = list(dict.fromkeys(blockers))
    qualified = not blockers
    execution_state = str(current_execution_state or "UNKNOWN").upper()
    if qualified and execution_state in {"READY", "READY_SIGNAL"} and executable_shadow:
        state = "SECOND_IMPULSE_READY_EXECUTABLE"
    elif qualified and execution_state in {"READY", "READY_SIGNAL"}:
        state = "SECOND_IMPULSE_READY_SHADOW"
    elif qualified:
        state = "SECOND_IMPULSE_ARMED"
    elif "SECOND_IMPULSE_ALREADY_LATE" in blockers:
        state = "SECOND_IMPULSE_LATE"
    elif fresh_structure or structural_reset:
        state = "RESET_DETECTED_WAIT_CONFIRMATION"
    else:
        state = "WAIT_NEW_STRUCTURE"
    return RearmDecision(
        applicable=True,
        qualified=qualified,
        state=state,
        blockers=tuple(blockers),
        seconds_since_terminal=round(age, 3) if age is not None else None,
        cooldown_seconds=cooldown_seconds,
        acceptance=acceptance,
    )


_BLOCKER_GROUPS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("SAFETY", ("STOP_", "INVALID", "EXHAUSTION_HARD_BLOCK", "MARKET_GUARD")),
    ("ROOM", ("ROOM", "NO_VALID_TARGET_ROOM", "RESISTANCE_ROOM", "TARGET_ROOM")),
    ("STRUCTURE", ("STRUCTURE", "TRIGGER", "RETEST", "RECLAIM", "BOS", "CHOCH", "EMA13")),
    ("SMC", ("SMC",)),
    ("EXTENSION", ("CHASE", "LATE", "MOVE_CONSUMED", "POST_PUMP")),
    ("DATA", ("STALE", "MISSING", "UNAVAILABLE", "DATA_")),
    ("QUALITY", ("QUALITY", "SCORE", "VOLUME")),
)


def blocker_group(blocker: Any) -> str:
    text = str(blocker or "").upper()
    for group, tokens in _BLOCKER_GROUPS:
        if any(token in text for token in tokens):
            return group
    return "OTHER"


def ready_to_executable_attribution(row: Mapping[str, Any]) -> dict[str, Any]:
    blockers = [str(item) for item in (row.get("blockers") or []) if str(item)]
    groups: dict[str, list[str]] = {}
    for item in blockers:
        groups.setdefault(blocker_group(item), []).append(item)
    execution = str(row.get("execution_state") or row.get("status") or "").upper()
    ready = execution in {"READY", "READY_SIGNAL"}
    executable_present = "executable_shadow" in row or "paper_executable" in row
    executable = bool(row.get("executable_shadow", row.get("paper_executable", False)))
    if ready and executable:
        classification = "READY_EXECUTABLE"
    elif ready and "SAFETY" in groups:
        classification = "READY_BLOCKED_SAFETY"
    elif ready and "DATA" in groups:
        classification = "READY_BLOCKED_DATA"
    elif ready and blockers:
        classification = "READY_BLOCKED_RULES"
    elif ready:
        classification = "READY_NOT_EXECUTABLE_UNEXPLAINED"
    elif blockers:
        classification = "NOT_READY_BLOCKED"
    else:
        classification = "NOT_READY_UNATTRIBUTED"
    return {
        "version": ATTRIBUTION_VERSION,
        "execution_effect": "NONE",
        "ready": ready,
        "executable_shadow_present": executable_present,
        "executable_shadow": executable,
        "classification": classification,
        "blocker_groups": groups,
        "blocker_count": len(blockers),
        "fail_one_gate_only": len(groups) == 1,
        "fail_two_gate_groups": len(groups) == 2,
        "fail_three_plus_gate_groups": len(groups) >= 3,
    }


def arbitrate_active_generation(rows: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """Keep all generations but expose at most one effective active generation.

    The latest highest-state generation wins.  Historical rows remain visible,
    which avoids Telegram spam without deleting opportunity provenance.
    """
    material = [dict(row) for row in rows if isinstance(row, Mapping)]
    rank = {
        "SECOND_IMPULSE_READY_EXECUTABLE": 6,
        "SECOND_IMPULSE_READY_SHADOW": 5,
        "SECOND_IMPULSE_ARMED": 4,
        "RESET_DETECTED_WAIT_CONFIRMATION": 3,
        "WAIT_NEW_STRUCTURE": 2,
        "SECOND_IMPULSE_LATE": 1,
    }

    def key(row: Mapping[str, Any]) -> tuple[int, float]:
        state = str(row.get("state") or "WAIT_NEW_STRUCTURE").upper()
        stamp = _ts(row.get("observed_at") or row.get("evaluated_at") or row.get("trigger_at"))
        return rank.get(state, 0), stamp.timestamp() if stamp else 0.0

    active = max(material, key=key) if material else None
    active_id = active.get("generation_id") if active else None
    generations: list[dict[str, Any]] = []
    for row in material:
        item = dict(row)
        is_active = bool(active is row or (active_id and row.get("generation_id") == active_id))
        item["effective_active_generation"] = is_active
        item["generation_status"] = "ACTIVE_CURRENT" if is_active else "HISTORICAL_SUPERSEDED"
        generations.append(item)
    return {
        "version": FAMILY_VERSION,
        "execution_effect": "NONE",
        "generation_count": len(generations),
        "active_generation_id": active_id,
        "effective_active_generation_count": 1 if active else 0,
        "generations": generations,
    }


__all__ = [
    "stable_lineage_id",
    "stable_generation_id",
    "stable_plan_snapshot_id",
    "continuation_acceptance_proxy",
    "evaluate_post_terminal_rearm",
    "ready_to_executable_attribution",
    "blocker_group",
    "arbitrate_active_generation",
    "RearmDecision",
]
