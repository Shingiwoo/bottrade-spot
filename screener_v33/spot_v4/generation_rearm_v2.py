from __future__ import annotations

"""SPOT V4 generation-scoped recovery/re-arm contracts.

The v3.3.35 forward evidence showed a recurring failure mode: a macro thesis can
remain useful after one trade-plan generation is blocked, but mutable blocker
state and stale room geometry can make the whole lineage look permanently
blocked.  V4 fixes that semantically by scoping blockers to one generation and
requiring a *new* generation to revalidate every execution-critical gate.

This module is deliberately shadow-only.  It never creates canonical READY,
never changes v3.3.35 thresholds, and never mutates runtime state.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
import hashlib
import json
import math
from typing import Any, Iterable, Mapping

from .contracts import blocker_group, continuation_acceptance_proxy

VERSION = "SPOT_V4_GENERATION_REARM_V2"
BLOCKER_SNAPSHOT_VERSION = "SPOT_V4_IMMUTABLE_BLOCKER_SNAPSHOT_V2"
ROOM_RECOMPUTE_VERSION = "SPOT_V4_FRESH_ROOM_RECOMPUTE_V2"
CVD_CONFIRMATION_VERSION = "SPOT_V4_CVD_RECOVERY_CONFIRMATION_V1"
EXECUTION_EFFECT = "NONE"
MIN_ROOM_PCT = 4.0  # legacy finite-room reference; observational only
ROOM_GATE_POLICY = "INSIDE_ACTIVE_RESISTANCE_ONLY"
ROOM_DISTANCE_HARD_GATE = False
MIN_EMA13_HOLD_BARS = 4

V4_READY_CANDIDATE_SHADOW = "V4_READY_CANDIDATE_SHADOW"
V4_ARMED_SHADOW = "V4_ARMED_SHADOW"
V4_WATCH_CONFIRMATION = "V4_WATCH_CONFIRMATION"
V4_BLOCKED_CURRENT_GENERATION = "V4_BLOCKED_CURRENT_GENERATION"
V4_WAIT_FRESH_GENERATION = "V4_WAIT_FRESH_GENERATION"
V4_REARM_NOT_APPLICABLE = "V4_REARM_NOT_APPLICABLE"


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


def _bool(row: Mapping[str, Any], *keys: str, default: bool = False) -> bool:
    for key in keys:
        if key in row:
            return bool(row.get(key))
    return default


def _tuple_text(value: Any) -> tuple[str, ...]:
    if value is None:
        return ()
    if isinstance(value, (list, tuple, set, frozenset)):
        return tuple(str(item) for item in value if str(item))
    return (str(value),) if str(value) else ()


def _hash(prefix: str, payload: Mapping[str, Any], length: int = 20) -> str:
    raw = json.dumps(dict(payload), sort_keys=True, separators=(",", ":"), default=str)
    return prefix + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:length]


@dataclass(frozen=True)
class BlockerSnapshot:
    snapshot_id: str
    generation_id: str
    stage: str
    observed_at: str
    blockers: tuple[str, ...]
    blocker_groups: tuple[str, ...]
    primary_blocker: str | None
    version: str = BLOCKER_SNAPSHOT_VERSION
    execution_effect: str = EXECUTION_EFFECT

    def as_dict(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "execution_effect": self.execution_effect,
            "snapshot_id": self.snapshot_id,
            "generation_id": self.generation_id,
            "stage": self.stage,
            "observed_at": self.observed_at,
            "blockers": list(self.blockers),
            "blocker_groups": list(self.blocker_groups),
            "primary_blocker": self.primary_blocker,
        }


def make_blocker_snapshot(
    *,
    generation_id: str,
    stage: str,
    observed_at: Any,
    blockers: Iterable[Any] = (),
    primary_blocker: Any = None,
) -> BlockerSnapshot:
    """Freeze blocker attribution for one generation/stage.

    A later observation cannot rewrite this snapshot.  The caller can append a
    new snapshot for the same generation at a later stage, or start a new
    generation after fresh structure forms.
    """
    stamp = _ts(observed_at)
    if not generation_id:
        raise ValueError("GENERATION_ID_REQUIRED")
    if not stage:
        raise ValueError("STAGE_REQUIRED")
    if stamp is None:
        raise ValueError("OBSERVED_AT_REQUIRED")
    normalized = tuple(dict.fromkeys(str(item) for item in blockers if str(item)))
    primary = str(primary_blocker) if primary_blocker not in (None, "") else (normalized[0] if normalized else None)
    groups = tuple(dict.fromkeys(blocker_group(item) for item in normalized))
    snapshot_id = _hash(
        "BS-",
        {
            "version": BLOCKER_SNAPSHOT_VERSION,
            "generation_id": generation_id,
            "stage": str(stage).upper(),
            "observed_at": stamp.isoformat(),
            "blockers": normalized,
            "primary_blocker": primary,
        },
    )
    return BlockerSnapshot(
        snapshot_id=snapshot_id,
        generation_id=str(generation_id),
        stage=str(stage).upper(),
        observed_at=stamp.isoformat(),
        blockers=normalized,
        blocker_groups=groups,
        primary_blocker=primary,
    )


def append_blocker_snapshot(
    history: Iterable[Mapping[str, Any]],
    snapshot: BlockerSnapshot,
) -> tuple[dict[str, Any], ...]:
    """Append without mutating or replacing historical snapshots."""
    rows = [dict(row) for row in history if isinstance(row, Mapping)]
    if any(str(row.get("snapshot_id") or "") == snapshot.snapshot_id for row in rows):
        return tuple(rows)
    rows.append(snapshot.as_dict())
    return tuple(rows)


def _prior_blocked(prior: Mapping[str, Any]) -> bool:
    status = str(prior.get("state") or prior.get("status") or prior.get("execution_state") or "").upper()
    if any(token in status for token in ("BLOCK", "WAIT", "STOP", "INVALID", "NO_FILL", "EXPIRED", "TERMINAL")):
        return True
    return bool(_tuple_text(prior.get("blockers")) or _tuple_text(prior.get("safety_blockers")))


def _prior_block_at(prior: Mapping[str, Any]) -> datetime | None:
    return _ts(
        prior.get("blocked_at")
        or prior.get("observed_at")
        or prior.get("evaluated_at")
        or prior.get("trigger_at")
    )


def _current_at(current: Mapping[str, Any]) -> datetime | None:
    return _ts(current.get("evaluated_at") or current.get("observed_at") or current.get("trigger_at"))


def _room_recompute(
    prior: Mapping[str, Any],
    current: Mapping[str, Any],
    *,
    min_room_pct: float,
) -> tuple[bool, tuple[str, ...], dict[str, Any]]:
    """Require fresh S/R evidence while hard-gating only active-resistance containment.

    ``min_room_pct`` is retained as a compatibility/observability reference. A
    finite distance below that value, or a missing finite distance in otherwise
    valid S/R evidence, is not an admission blocker.  The generation still fails
    closed when S/R was not recomputed for this generation, evidence is stale or
    cross-generation, or the entry is inside active resistance.
    """
    blockers: list[str] = []
    prior_groups = {blocker_group(item) for item in _tuple_text(prior.get("blockers"))}
    prior_room_blocked = "ROOM" in prior_groups
    current_generation = str(current.get("generation_id") or current.get("spot_v4_generation_id") or "")
    trigger_at = _ts(current.get("trigger_at"))
    room_at = _ts(current.get("room_evidence_at") or current.get("room_recomputed_at"))
    recomputed = _bool(current, "room_recomputed", "room_recomputed_after_breakout")
    room_generation = str(current.get("room_generation_id") or current.get("room_reference_generation_id") or "")
    room_valid = _bool(current, "room_valid", default=False)
    room_pct = _float(current.get("room_pct") or current.get("room_to_resistance_pct"))
    room_state = str(current.get("room_state") or "").upper()
    inside_marker_present = "inside_active_resistance" in current or bool(room_state)
    inside_active_resistance = bool(current.get("inside_active_resistance")) or room_state == "BLOCKED_INSIDE_ACTIVE_RESISTANCE"
    open_room = bool(current.get("open_room_no_active_resistance")) or room_state == "OPEN_ROOM_NO_ACTIVE_RESISTANCE"

    if not recomputed:
        blockers.append("ROOM_RECOMPUTE_REQUIRED")
    if current_generation and room_generation and room_generation != current_generation:
        blockers.append("ROOM_EVIDENCE_GENERATION_MISMATCH")
    if trigger_at is not None and room_at is not None and room_at < trigger_at:
        blockers.append("ROOM_EVIDENCE_PREDATES_TRIGGER")
    if inside_active_resistance:
        blockers.append("ROOM_INSIDE_ACTIVE_RESISTANCE")
    elif not inside_marker_present and not room_valid:
        # Legacy materializers encoded finite-room distance failures as
        # ``room_valid=False`` without carrying the explicit containment flag.
        # Forward evidence shows true inside-resistance snapshots carry zero room,
        # while finite-distance legacy failures carry a positive room value. A
        # positive finite value is therefore compatibility-observational; zero or
        # missing room without an explicit containment marker remains fail-closed.
        if room_pct is None or room_pct <= 1e-12:
            blockers.append("ROOM_STATE_UNVERIFIED_CURRENT_GENERATION")

    if inside_active_resistance:
        finite_room_observation = "INSIDE_ACTIVE_RESISTANCE"
    elif open_room:
        finite_room_observation = "OPEN_ROOM_NO_ACTIVE_RESISTANCE"
    elif room_pct is None:
        finite_room_observation = "FINITE_ROOM_MISSING_OBSERVATIONAL"
    elif room_pct + 1e-9 < min_room_pct:
        finite_room_observation = "FINITE_ROOM_BELOW_LEGACY_MINIMUM_OBSERVATIONAL"
    else:
        finite_room_observation = "FINITE_ROOM_AT_OR_ABOVE_LEGACY_MINIMUM"

    return (
        not blockers,
        tuple(blockers),
        {
            "version": ROOM_RECOMPUTE_VERSION,
            "prior_generation_room_blocked": prior_room_blocked,
            "recomputed": recomputed,
            "room_valid_legacy": room_valid,
            "inside_active_resistance": inside_active_resistance,
            "room_pct": room_pct,
            "min_room_pct_observational": min_room_pct,
            "finite_room_observation": finite_room_observation,
            "room_gate_policy": ROOM_GATE_POLICY,
            "room_distance_hard_gate": ROOM_DISTANCE_HARD_GATE,
            "room_evidence_at": room_at.isoformat() if room_at else None,
            "trigger_at": trigger_at.isoformat() if trigger_at else None,
            "room_generation_id": room_generation or None,
            "current_generation_id": current_generation or None,
        },
    )


def _cvd_confirmation(current: Mapping[str, Any]) -> tuple[bool, tuple[str, ...], tuple[str, ...], dict[str, Any]]:
    """CVD divergence is generation-scoped and recoverable with fresh evidence.

    V4 does not ignore bearish divergence.  A current-generation divergence
    remains a confirmation blocker unless either explicit CVD recovery exists or
    buy-volume acceleration is confirmed together with price acceptance.
    """
    bearish = _bool(current, "cvd_bearish_divergence", "current_cvd_bearish_divergence")
    recovered = _bool(current, "cvd_recovered", "cvd_recovery_confirmed")
    buy_accel = _bool(current, "buy_volume_acceleration", "aggressive_buy_acceleration")
    price_accept = _bool(current, "price_acceptance", "fresh_price_acceptance", "role_reversal_accepted")
    override_confirmed = bool(recovered or (buy_accel and price_accept))
    blockers: list[str] = []
    warnings: list[str] = []
    if bearish and not override_confirmed:
        blockers.append("CVD_RECOVERY_CONFIRMATION_REQUIRED")
    elif bearish and override_confirmed:
        warnings.append("CVD_DIVERGENCE_RECOVERED_CURRENT_GENERATION")
    return (
        not blockers,
        tuple(blockers),
        tuple(warnings),
        {
            "version": CVD_CONFIRMATION_VERSION,
            "bearish_divergence": bearish,
            "cvd_recovered": recovered,
            "buy_volume_acceleration": buy_accel,
            "price_acceptance": price_accept,
            "recovery_confirmation": override_confirmed,
        },
    )


@dataclass(frozen=True)
class FreshGenerationDecision:
    applicable: bool
    qualified: bool
    state: str
    prior_generation_id: str | None
    current_generation_id: str | None
    blockers: tuple[str, ...]
    confirmation_blockers: tuple[str, ...]
    safety_blockers: tuple[str, ...]
    warnings: tuple[str, ...]
    cleared_prior_blockers: tuple[str, ...]
    acceptance: Mapping[str, Any]
    room_recompute: Mapping[str, Any]
    cvd_confirmation: Mapping[str, Any]
    canonical_ready_created: bool = False
    execution_effect: str = EXECUTION_EFFECT
    version: str = VERSION

    def as_dict(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "execution_effect": self.execution_effect,
            "applicable": self.applicable,
            "qualified": self.qualified,
            "state": self.state,
            "prior_generation_id": self.prior_generation_id,
            "current_generation_id": self.current_generation_id,
            "blockers": list(self.blockers),
            "confirmation_blockers": list(self.confirmation_blockers),
            "safety_blockers": list(self.safety_blockers),
            "warnings": list(self.warnings),
            "cleared_prior_blockers": list(self.cleared_prior_blockers),
            "acceptance": dict(self.acceptance),
            "room_recompute": dict(self.room_recompute),
            "cvd_confirmation": dict(self.cvd_confirmation),
            "canonical_ready_created": False,
        }


def evaluate_fresh_generation_rearm(
    prior: Mapping[str, Any],
    current: Mapping[str, Any],
    *,
    min_room_pct: float = MIN_ROOM_PCT,
    min_ema13_hold_bars: int = MIN_EMA13_HOLD_BARS,
) -> FreshGenerationDecision:
    """Evaluate a fresh generation after a prior blocked/terminal generation.

    The prior generation's blockers are historical evidence, not inherited vetoes.
    Every safety/confirmation gate is recomputed on the new generation.  A fully
    qualified result is only ``V4_READY_CANDIDATE_SHADOW``; canonical READY remains
    owned by the unchanged production pipeline.
    """
    prior_id = str(prior.get("generation_id") or prior.get("spot_v4_generation_id") or "") or None
    current_id = str(current.get("generation_id") or current.get("spot_v4_generation_id") or "") or None
    prior_blockers = _tuple_text(prior.get("blockers"))
    acceptance = continuation_acceptance_proxy(current)
    empty_room: dict[str, Any] = {"version": ROOM_RECOMPUTE_VERSION}
    empty_cvd: dict[str, Any] = {"version": CVD_CONFIRMATION_VERSION}

    if not _prior_blocked(prior):
        return FreshGenerationDecision(
            applicable=False,
            qualified=False,
            state=V4_REARM_NOT_APPLICABLE,
            prior_generation_id=prior_id,
            current_generation_id=current_id,
            blockers=(),
            confirmation_blockers=(),
            safety_blockers=(),
            warnings=(),
            cleared_prior_blockers=(),
            acceptance=acceptance,
            room_recompute=empty_room,
            cvd_confirmation=empty_cvd,
        )

    blockers: list[str] = []
    warnings: list[str] = []
    if not prior_id or not current_id or prior_id == current_id:
        blockers.append("NEW_GENERATION_REQUIRED")

    prior_at = _prior_block_at(prior)
    current_at = _current_at(current)
    if current_at is None:
        blockers.append("CURRENT_EVIDENCE_TIMESTAMP_REQUIRED")
    elif prior_at is not None and current_at <= prior_at:
        blockers.append("CURRENT_EVIDENCE_NOT_NEWER_THAN_PRIOR_BLOCK")

    fresh_structure = _bool(current, "fresh_structure", "structural_reset")
    fresh_base = _bool(current, "fresh_base", "higher_low", "structural_pullback", "accepted_retest")
    hold_5m = int(current.get("ema13_hold_5m") or 0)
    hold_15m = int(current.get("ema13_hold_15m") or 0)
    ema_hold = max(hold_5m, hold_15m)
    if not fresh_structure:
        blockers.append("FRESH_STRUCTURE_REQUIRED")
    if not fresh_base:
        blockers.append("FRESH_BASE_OR_HIGHER_LOW_REQUIRED")
    if ema_hold < max(1, int(min_ema13_hold_bars)):
        blockers.append(f"EMA13_HOLD_REQUIRED:{ema_hold}<{max(1, int(min_ema13_hold_bars))}")
    if not acceptance.get("accepted_for_rearm_shadow"):
        blockers.append("CONTINUATION_ACCEPTANCE_REQUIRED")

    room_ok, room_blockers, room_detail = _room_recompute(
        prior,
        current,
        min_room_pct=max(0.0, float(min_room_pct)),
    )
    blockers.extend(room_blockers)

    trigger_valid = _bool(current, "trigger_valid", "canonical_trigger_valid")
    if not trigger_valid:
        blockers.append("TRIGGER_CONFIRMATION_REQUIRED")
    if not _bool(current, "support_valid", "execution_support_valid"):
        blockers.append("SUPPORT_REVALIDATION_REQUIRED")
    if not _bool(current, "support_mature", "support_maturity_valid"):
        blockers.append("SUPPORT_MATURITY_REQUIRED")
    if not _bool(current, "risk_valid", "geometry_valid"):
        blockers.append("RISK_GEOMETRY_REVALIDATION_REQUIRED")
    if not _bool(current, "stop_safety_valid"):
        blockers.append("STOP_SAFETY_REVALIDATION_REQUIRED")
    if not _bool(current, "smc_valid", "smc_direction_valid"):
        blockers.append("SMC_DIRECTION_REVALIDATION_REQUIRED")
    if not _bool(current, "market_guard_valid", default=True):
        blockers.append("MARKET_GUARD_REVALIDATION_REQUIRED")
    if not _bool(current, "data_fresh", default=True):
        blockers.append("FRESH_DATA_REQUIRED")
    if not _bool(current, "chase_valid", default=False) or _bool(current, "late_chase"):
        blockers.append("ANTI_CHASE_REVALIDATION_REQUIRED")

    cvd_ok, cvd_blockers, cvd_warnings, cvd_detail = _cvd_confirmation(current)
    blockers.extend(cvd_blockers)
    warnings.extend(cvd_warnings)

    blockers = list(dict.fromkeys(blockers))
    safety_tokens = (
        "ROOM_", "ROOM_BELOW", "SUPPORT_", "RISK_", "STOP_",
        "ANTI_CHASE", "MARKET_GUARD", "FRESH_DATA",
    )
    confirmation_tokens = (
        "TRIGGER_", "SMC_", "CVD_", "CONTINUATION_ACCEPTANCE",
        "EMA13_", "FRESH_STRUCTURE", "FRESH_BASE",
    )
    safety = tuple(item for item in blockers if item.startswith(safety_tokens))
    confirmation = tuple(item for item in blockers if item.startswith(confirmation_tokens))
    qualified = not blockers

    if qualified:
        state = V4_READY_CANDIDATE_SHADOW
    elif set(blockers) == {"TRIGGER_CONFIRMATION_REQUIRED"}:
        state = V4_ARMED_SHADOW
    elif blockers and not safety and all(item in confirmation for item in blockers):
        state = V4_WATCH_CONFIRMATION
    elif any(item in blockers for item in ("NEW_GENERATION_REQUIRED", "CURRENT_EVIDENCE_NOT_NEWER_THAN_PRIOR_BLOCK")):
        state = V4_WAIT_FRESH_GENERATION
    else:
        state = V4_BLOCKED_CURRENT_GENERATION

    cleared = prior_blockers if current_id and prior_id and current_id != prior_id else ()
    if cleared:
        warnings.append("PRIOR_GENERATION_BLOCKERS_SCOPED_HISTORICALLY")
    if room_ok and "ROOM" in {blocker_group(item) for item in prior_blockers}:
        warnings.append("PRIOR_ROOM_BLOCK_RECOMPUTED_ON_NEW_GENERATION")
    if cvd_ok and any("CVD" in item.upper() for item in prior_blockers):
        warnings.append("PRIOR_CVD_BLOCK_NOT_INHERITED_WITH_FRESH_CONFIRMATION")

    return FreshGenerationDecision(
        applicable=True,
        qualified=qualified,
        state=state,
        prior_generation_id=prior_id,
        current_generation_id=current_id,
        blockers=tuple(blockers),
        confirmation_blockers=confirmation,
        safety_blockers=safety,
        warnings=tuple(dict.fromkeys(warnings)),
        cleared_prior_blockers=tuple(cleared),
        acceptance=acceptance,
        room_recompute=room_detail,
        cvd_confirmation=cvd_detail,
    )


__all__ = [
    "VERSION",
    "BLOCKER_SNAPSHOT_VERSION",
    "ROOM_RECOMPUTE_VERSION",
    "CVD_CONFIRMATION_VERSION",
    "EXECUTION_EFFECT",
    "MIN_ROOM_PCT",
    "ROOM_GATE_POLICY",
    "ROOM_DISTANCE_HARD_GATE",
    "MIN_EMA13_HOLD_BARS",
    "V4_READY_CANDIDATE_SHADOW",
    "V4_ARMED_SHADOW",
    "V4_WATCH_CONFIRMATION",
    "V4_BLOCKED_CURRENT_GENERATION",
    "V4_WAIT_FRESH_GENERATION",
    "V4_REARM_NOT_APPLICABLE",
    "BlockerSnapshot",
    "FreshGenerationDecision",
    "make_blocker_snapshot",
    "append_blocker_snapshot",
    "evaluate_fresh_generation_rearm",
]
