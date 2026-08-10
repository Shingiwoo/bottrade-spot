from __future__ import annotations

"""SPOT V4 persistent promotion policy.

This module converts the research findings from V4 promotion/re-arm V1-V4 into
an explicit policy contract:

- persistent continuation acceptance may keep an opportunity alive;
- acceptance alone can never create READY;
- canonical trigger, room, structural stop/risk, SMC direction and anti-chase
  remain mandatory for READY;
- a candidate with all safety geometry valid but no final trigger can be exposed
  as ARMED_WAIT_FINAL_TRIGGER;
- candidates with risk/room/support/chase failures remain WATCH/BLOCKED;
- canonical READY always wins family arbitration and is never displaced by a
  later shadow acceptance timestamp.

The implementation is pure/read-only. It has no executor or runtime-state side
effects and is intended to become the semantic basis for a later canonical V4
integration after the current v3.3.35 acceptance completes.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
import math
from typing import Any, Iterable, Mapping

VERSION = "SPOT_V4_PERSISTENT_PROMOTION_POLICY_V1"

CANONICAL_READY = "CANONICAL_READY"
ARMED_WAIT_FINAL_TRIGGER = "ARMED_WAIT_FINAL_TRIGGER"
WATCH_ACCEPTED_CONFIRMATION_PENDING = "WATCH_ACCEPTED_CONFIRMATION_PENDING"
WATCH_BLOCKED_SAFETY_GEOMETRY = "WATCH_BLOCKED_SAFETY_GEOMETRY"
WATCH_STRUCTURE_FORMING = "WATCH_STRUCTURE_FORMING"
TERMINAL_WAIT_REARM = "TERMINAL_WAIT_REARM"

SAFETY_BLOCKERS = frozenset({"RISK", "ROOM", "SUPPORT", "SUPPORT_MATURITY", "CHASE"})
CONFIRMATION_BLOCKERS = frozenset({"TRIGGER", "SMC"})


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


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


def _plan_failures(row: Mapping[str, Any]) -> tuple[str, ...]:
    raw = _map(row.get("research_plan")).get("failures")
    if isinstance(raw, list):
        return tuple(str(item).upper() for item in raw)
    if raw:
        return (str(raw).upper(),)
    return ()


def _canonical_ready(row: Mapping[str, Any]) -> bool:
    status = str(row.get("status") or row.get("execution_state") or "").upper()
    if status in {"READY", "READY_SIGNAL"}:
        return True
    return bool(row.get("canonical_ready") or row.get("canonical_ready_signal"))


def _terminal(row: Mapping[str, Any]) -> bool:
    status = str(row.get("status") or row.get("execution_state") or "").upper()
    if status in {
        "STOP_FIRST", "TP1_FIRST", "TP1_THEN_BE", "INVALIDATED", "EXPIRED",
        "NO_FILL", "INVALID_BEFORE_FILL", "TERMINAL",
    }:
        return True
    outcome = str(_map(row.get("ordered_tp1_replay")).get("state") or "").upper()
    return outcome in {"STOP_FIRST", "TP1_FIRST", "TP1_THEN_BE"} and bool(row.get("terminal_observed"))


def _persistent_acceptance(row: Mapping[str, Any]) -> bool:
    raw = row.get("persistent_acceptance")
    if isinstance(raw, Mapping):
        return bool(raw)
    if raw:
        return True
    acceptance = _map(row.get("continuation_acceptance"))
    return bool(
        row.get("accepted_for_rearm_shadow")
        or acceptance.get("accepted_for_rearm_shadow")
        or acceptance.get("canonical_acceptance_confirmed")
    )


def _trigger_valid(row: Mapping[str, Any]) -> bool:
    if "trigger_valid" in row:
        return bool(row.get("trigger_valid"))
    if "canonical_trigger_valid" in row:
        return bool(row.get("canonical_trigger_valid"))
    failures = _plan_failures(row)
    return not any("TRIGGER" in item for item in failures)


def _room_valid(row: Mapping[str, Any]) -> bool:
    if "room_valid" in row:
        return bool(row.get("room_valid"))
    snr = _map(row.get("support_resistance"))
    if "room_gate_pass" in snr:
        return bool(snr.get("room_gate_pass"))
    room_state = str(_map(row.get("research_plan")).get("room_state") or "").upper()
    if room_state:
        return room_state in {"PASS", "OPEN_ROOM_NO_ACTIVE_RESISTANCE"}
    failures = _plan_failures(row)
    return not any("ROOM" in item or "RESISTANCE" in item for item in failures)


def _support_state(row: Mapping[str, Any]) -> tuple[bool, bool]:
    support = _map(row.get("execution_support"))
    state = str(support.get("state") or "").upper()
    selected = _map(support.get("selected"))
    if state == "EXECUTION_SUPPORT_SELECTED":
        maturity = bool(selected.get("maturity_pass", True))
        return bool(selected), maturity
    if state in {"EXECUTION_SUPPORT_OUTSIDE_RISK_CAP", "EXECUTION_SUPPORT_UNAVAILABLE"}:
        return False, False
    plan = _map(row.get("research_plan"))
    if plan.get("invalid_below") is not None:
        failures = _plan_failures(row)
        maturity = not any("MATUR" in item for item in failures)
        return True, maturity
    if _canonical_ready(row):
        return True, True
    return False, False


def _risk_valid(row: Mapping[str, Any]) -> bool:
    if "risk_valid" in row:
        return bool(row.get("risk_valid"))
    support = _map(row.get("execution_support"))
    state = str(support.get("state") or "").upper()
    selected = _map(support.get("selected"))
    if state == "EXECUTION_SUPPORT_OUTSIDE_RISK_CAP":
        return False
    if selected:
        if "within_mode_risk_cap" in selected:
            return bool(selected.get("within_mode_risk_cap"))
        risk = _float(selected.get("risk_pct"))
        cap = _float(selected.get("mode_risk_cap_pct") or support.get("mode_risk_cap_pct"))
        if risk is not None and cap is not None:
            return risk <= cap + 1e-9
    failures = _plan_failures(row)
    if any(token in item for item in failures for token in ("RISK", "STOP_OUTSIDE", "RISK_CAP", "TP1_FLOOR_ABOVE_MODE_CAP")):
        return False
    return bool(_canonical_ready(row) or _map(row.get("research_plan")).get("invalid_below") is not None)


def _smc_valid(row: Mapping[str, Any]) -> bool:
    if "smc_valid" in row:
        return bool(row.get("smc_valid"))
    smc = _map(row.get("smc")) or _map(row.get("smc_confluence"))
    direction = _map(smc.get("ready_direction_gate"))
    if "passed" in direction:
        return bool(direction.get("passed"))
    failures = _plan_failures(row)
    return not any("SMC" in item or "DIRECTION" in item for item in failures)


def _chase_valid(row: Mapping[str, Any]) -> bool:
    if "chase_valid" in row:
        return bool(row.get("chase_valid"))
    chase = _float(row.get("local_chase_pct"))
    limit = _float(row.get("local_chase_limit_pct"))
    if chase is not None and limit is not None:
        return chase <= limit + 1e-9
    failures = _plan_failures(row)
    return not any("CHASE" in item or "LATE" in item for item in failures)


@dataclass(frozen=True)
class PromotionDecision:
    state: str
    canonical_ready: bool
    persistent_acceptance: bool
    blockers: tuple[str, ...]
    safety_blockers: tuple[str, ...]
    confirmation_blockers: tuple[str, ...]
    ready_created_by_acceptance: bool
    execution_effect: str = "NONE"
    version: str = VERSION

    @property
    def armed(self) -> bool:
        return self.state == ARMED_WAIT_FINAL_TRIGGER


def evaluate_promotion(row: Mapping[str, Any]) -> PromotionDecision:
    """Classify one generation without allowing shadow acceptance to create READY."""
    canonical = _canonical_ready(row)
    accepted = _persistent_acceptance(row)
    if canonical:
        return PromotionDecision(
            state=CANONICAL_READY,
            canonical_ready=True,
            persistent_acceptance=accepted,
            blockers=(),
            safety_blockers=(),
            confirmation_blockers=(),
            ready_created_by_acceptance=False,
        )
    if _terminal(row):
        return PromotionDecision(
            state=TERMINAL_WAIT_REARM,
            canonical_ready=False,
            persistent_acceptance=accepted,
            blockers=(),
            safety_blockers=(),
            confirmation_blockers=(),
            ready_created_by_acceptance=False,
        )
    if not accepted:
        return PromotionDecision(
            state=WATCH_STRUCTURE_FORMING,
            canonical_ready=False,
            persistent_acceptance=False,
            blockers=(),
            safety_blockers=(),
            confirmation_blockers=(),
            ready_created_by_acceptance=False,
        )

    blockers: list[str] = []
    support_valid, support_mature = _support_state(row)
    if not _risk_valid(row):
        blockers.append("RISK")
    if not _room_valid(row):
        blockers.append("ROOM")
    if not support_valid:
        blockers.append("SUPPORT")
    elif not support_mature:
        blockers.append("SUPPORT_MATURITY")
    if not _chase_valid(row):
        blockers.append("CHASE")
    if not _smc_valid(row):
        blockers.append("SMC")
    if not _trigger_valid(row):
        blockers.append("TRIGGER")
    blockers = list(dict.fromkeys(blockers))
    safety = tuple(item for item in blockers if item in SAFETY_BLOCKERS)
    confirmation = tuple(item for item in blockers if item in CONFIRMATION_BLOCKERS)

    if safety:
        state = WATCH_BLOCKED_SAFETY_GEOMETRY
    elif blockers == ["TRIGGER"] or set(blockers) == {"TRIGGER"}:
        state = ARMED_WAIT_FINAL_TRIGGER
    else:
        state = WATCH_ACCEPTED_CONFIRMATION_PENDING

    return PromotionDecision(
        state=state,
        canonical_ready=False,
        persistent_acceptance=True,
        blockers=tuple(blockers),
        safety_blockers=safety,
        confirmation_blockers=confirmation,
        ready_created_by_acceptance=False,
    )


_STATE_RANK = {
    CANONICAL_READY: 60,
    ARMED_WAIT_FINAL_TRIGGER: 50,
    WATCH_ACCEPTED_CONFIRMATION_PENDING: 40,
    WATCH_BLOCKED_SAFETY_GEOMETRY: 30,
    WATCH_STRUCTURE_FORMING: 20,
    TERMINAL_WAIT_REARM: 10,
}


def arbitrate_family(rows: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """Expose one active generation while retaining every generation historically."""
    material: list[dict[str, Any]] = []
    for raw in rows:
        if not isinstance(raw, Mapping):
            continue
        row = dict(raw)
        decision = evaluate_promotion(row)
        row["spot_v4_promotion"] = {
            "state": decision.state,
            "canonical_ready": decision.canonical_ready,
            "persistent_acceptance": decision.persistent_acceptance,
            "blockers": list(decision.blockers),
            "safety_blockers": list(decision.safety_blockers),
            "confirmation_blockers": list(decision.confirmation_blockers),
            "ready_created_by_acceptance": False,
            "execution_effect": "NONE",
            "version": VERSION,
        }
        material.append(row)

    def key(row: Mapping[str, Any]) -> tuple[int, int, float]:
        decision = _map(row.get("spot_v4_promotion"))
        state = str(decision.get("state") or WATCH_STRUCTURE_FORMING)
        blockers = _list(decision.get("blockers"))
        stamp = _ts(row.get("accepted_at") or row.get("trigger_at") or row.get("observed_at") or row.get("evaluated_at"))
        # Higher lifecycle state, fewer blockers, then newest evidence.
        return _STATE_RANK.get(state, 0), -len(blockers), stamp.timestamp() if stamp else 0.0

    active = max(material, key=key) if material else None
    active_generation = None
    if active is not None:
        active_generation = active.get("generation_id") or active.get("spot_v4_generation_id") or active.get("generation_number")

    out: list[dict[str, Any]] = []
    for row in material:
        identity = row.get("generation_id") or row.get("spot_v4_generation_id") or row.get("generation_number")
        item = dict(row)
        item["effective_active_generation"] = bool(active is row or (active_generation is not None and identity == active_generation))
        out.append(item)

    return {
        "version": VERSION,
        "execution_effect": "NONE",
        "active_generation": active,
        "active_generation_identity": active_generation,
        "generation_count": len(out),
        "generations": out,
        "canonical_ready_count": sum(bool(_map(row.get("spot_v4_promotion")).get("canonical_ready")) for row in out),
        "acceptance_created_ready_count": 0,
    }
