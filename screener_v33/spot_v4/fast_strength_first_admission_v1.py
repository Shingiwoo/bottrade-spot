from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
import os
from typing import Any, Mapping

MODEL = "SPOT_V4_FAST_STRENGTH_FIRST_ADMISSION_V1"
SCHEMA_VERSION = "1.4.0"

MODE_OFF = "OFF"
MODE_SHADOW = "SHADOW"
MODE_PAPER_ENFORCE = "PAPER_ENFORCE"
VALID_MODES = {MODE_OFF, MODE_SHADOW, MODE_PAPER_ENFORCE}
ACTIONABLE_ACTIONS = {"DIRECT_ENTRY", "BREAKOUT_CONFIRMATION"}


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _float(value: Any) -> float | None:
    try:
        if value in (None, ""):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _bool_env(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _parse_ts(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC)


def _age_seconds(value: Any, now: datetime) -> float | None:
    stamp = _parse_ts(value)
    if stamp is None:
        return None
    return (now - stamp).total_seconds()


def ready_lane(row: Mapping[str, Any]) -> str:
    plan = _map(row.get("plan"))
    lane = str(plan.get("lane") or "").upper()
    if lane:
        return lane
    annotation = _map(_map(plan.get("research_annotations")).get("strategy_profile"))
    return str(annotation.get("lane") or "").upper()


@dataclass(frozen=True)
class FastStrengthFirstConfig:
    mode: str = MODE_OFF
    require_sonar_actionable: bool = True
    decision_max_age_seconds: int = 120
    fail_closed_on_decision_missing: bool = True

    @classmethod
    def from_env(cls) -> "FastStrengthFirstConfig":
        mode = str(os.environ.get("SPOT_V4_FAST_STRENGTH_FIRST_MODE", MODE_OFF)).strip().upper()
        if mode not in VALID_MODES:
            mode = MODE_OFF
        try:
            max_age = int(os.environ.get("SPOT_V4_FAST_DECISION_MAX_AGE_SECONDS", "120"))
        except ValueError:
            max_age = 120
        return cls(
            mode=mode,
            require_sonar_actionable=_bool_env(
                "SPOT_V4_FAST_REQUIRE_SONAR_ACTIONABLE", True
            ),
            decision_max_age_seconds=max(1, max_age),
            fail_closed_on_decision_missing=_bool_env(
                "SPOT_V4_FAST_FAIL_CLOSED_ON_DECISION_MISSING", True
            ),
        )


def decision_by_symbol(payload: Mapping[str, Any] | None) -> dict[str, Mapping[str, Any]]:
    return {
        str(_map(row).get("symbol") or "").upper(): _map(row)
        for row in (_map(payload).get("rows") or [])
        if str(_map(row).get("symbol") or "")
    }


def evaluate_fast_admission(
    ready_row: Mapping[str, Any],
    decision_payload: Mapping[str, Any] | None,
    *,
    fast_strength_payload: Mapping[str, Any] | None = None,
    now: datetime | None = None,
    config: FastStrengthFirstConfig | None = None,
) -> dict[str, Any]:
    cfg = config or FastStrengthFirstConfig.from_env()
    stamp = now or datetime.now(UTC)
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    stamp = stamp.astimezone(UTC)

    lane = ready_lane(ready_row)
    symbol = str(ready_row.get("symbol") or "").upper()
    plan = _map(ready_row.get("plan"))
    generation_id = str(ready_row.get("generation_id") or plan.get("generation_id") or "")
    opportunity_id = str(ready_row.get("opportunity_id") or plan.get("opportunity_id") or "")
    sonar_lineage = _map(plan.get("sonar_lineage"))
    sonar_lineage_required = (
        str(sonar_lineage.get("generation_source") or "")
        == "SONAR_ACTIONABLE_CANONICAL_BRIDGE"
    )
    lineage_opportunity_id = str(sonar_lineage.get("opportunity_id") or "")
    lineage_generation_id = str(sonar_lineage.get("generation_id") or "")
    lineage_episode_id = str(sonar_lineage.get("fast_strength_episode_id") or "")
    lineage_decision_id = str(sonar_lineage.get("sonar_decision_id") or "")
    is_fast = lane == "FAST"

    base = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "mode": cfg.mode,
        "symbol": symbol,
        "lane": lane or None,
        "generation_id": generation_id or None,
        "opportunity_id": opportunity_id or None,
        "source_generation_id": generation_id or None,
        "canonical_ready_signal_id": (
            ready_row.get("signal_id") or plan.get("signal_id")
        ),
        "canonical_plan_hash": ready_row.get("plan_hash"),
        "admission_evaluated_at": stamp.isoformat().replace("+00:00", "Z"),
        "sonar_lineage_required": sonar_lineage_required,
        "sonar_lineage": dict(sonar_lineage) if sonar_lineage else None,
        "legacy_would_admit": True,
        "is_fast": is_fast,
        "require_sonar_actionable": cfg.require_sonar_actionable,
        "decision_max_age_seconds": cfg.decision_max_age_seconds,
        "fail_closed_on_decision_missing": cfg.fail_closed_on_decision_missing,
        "live_order_change": False,
    }
    if not is_fast:
        return {
            **base,
            "gate_applies": False,
            "gate_admitted": True,
            "shadow_would_admit": True,
            "reason_codes": ["NON_FAST_UNCHANGED"],
            "decision_id": None,
            "episode_binding": None,
            "major_mover_fast": None,
        }
    if cfg.mode == MODE_OFF:
        return {
            **base,
            "gate_applies": False,
            "gate_admitted": True,
            "shadow_would_admit": None,
            "reason_codes": ["FAST_STRENGTH_FIRST_OFF_LEGACY_ADMIT"],
            "decision_id": None,
            "episode_binding": None,
            "major_mover_fast": None,
        }

    payload = _map(decision_payload)
    decisions = decision_by_symbol(payload)
    decision = decisions.get(symbol)
    lineage_reasons: list[str] = []
    if sonar_lineage_required:
        required_lineage = (
            opportunity_id,
            generation_id,
            lineage_opportunity_id,
            lineage_generation_id,
            lineage_episode_id,
            lineage_decision_id,
        )
        if not all(required_lineage):
            lineage_reasons.append("SONAR_LINEAGE_MISSING")
        elif lineage_opportunity_id != opportunity_id or lineage_generation_id != generation_id:
            lineage_reasons.append("SONAR_LINEAGE_IDENTITY_MISMATCH")
    strength_payload = _map(fast_strength_payload)
    strength_by_symbol = decision_by_symbol(strength_payload)
    current_strength = strength_by_symbol.get(symbol)
    current_strength_episode_id = str(_map(current_strength).get("episode_id") or "")
    ready_at = _parse_ts(
        ready_row.get("ready_at")
        or _map(ready_row.get("plan")).get("decision_at")
    )
    current_strength_episode_started_at = _parse_ts(
        _map(current_strength).get("episode_started_at")
    )
    ready_plan_age_seconds = (
        (stamp - ready_at).total_seconds()
        if ready_at is not None
        else None
    )
    fast_strength_payload_age = _age_seconds(strength_payload.get("evaluated_at"), stamp)
    reasons: list[str] = list(lineage_reasons)
    payload_age = _age_seconds(payload.get("evaluated_at"), stamp)
    if payload_age is None:
        reasons.append("SONAR_DECISION_SNAPSHOT_TIMESTAMP_MISSING")
    elif payload_age < -5:
        reasons.append("SONAR_DECISION_SNAPSHOT_FROM_FUTURE")
    elif payload_age > cfg.decision_max_age_seconds:
        reasons.append("SONAR_DECISION_SNAPSHOT_STALE")
        if sonar_lineage_required:
            reasons.append("SONAR_DECISION_STALE")

    if not decision:
        reasons.append("SONAR_DECISION_MISSING")
        if sonar_lineage_required and not lineage_reasons:
            reasons.append("SONAR_CURRENT_DECISION_MISSING")
        shadow_admit = not cfg.fail_closed_on_decision_missing
        gate_admit = shadow_admit if cfg.mode == MODE_PAPER_ENFORCE else True
        return {
            **base,
            "gate_applies": True,
            "gate_admitted": gate_admit,
            "shadow_would_admit": shadow_admit,
            "reason_codes": sorted(set(reasons)),
            "decision_id": None,
            "decision_action": None,
            "decision_snapshot_age_seconds": payload_age,
            "decision_episode_age_seconds": None,
            "episode_binding": None,
            "major_mover_fast": None,
            "fast_strength_episode_id": current_strength_episode_id or None,
            "decision_fast_strength_episode_id": None,
            "exact_lineage_binding": (
                f"{opportunity_id}|{generation_id}|{lineage_episode_id}|{lineage_decision_id}"
                if sonar_lineage_required and not lineage_reasons
                else None
            ),
            "lineage_match_mode": None,
            "decision_lookup_mode": (
                "SYMBOL_CANDIDATE_EXACT_LINEAGE_REQUIRED"
                if sonar_lineage_required
                else "SYMBOL_CURRENT_DECISION"
            ),
        }

    action = str(decision.get("action") or "")
    actionable = decision.get("actionable_entry_shadow") is True
    decision_lane = str(decision.get("decision_lane") or "")
    flow = _map(decision.get("flow"))
    relative_strength = _map(decision.get("relative_strength"))
    sonar_context = _map(decision.get("sonar_context"))
    major_mover_candidate = decision.get("major_mover_fast")
    major_mover_candidate = (
        _map(major_mover_candidate)
        if isinstance(major_mover_candidate, Mapping)
        else {}
    )
    normal_fresh_strength = bool(
        decision_lane == "FRESH"
        and str(sonar_context.get("micro_state") or "") == "EARLY_ARMED"
    )
    major_mover_strength = major_mover_candidate.get("eligible") is True
    strength_discovery_authority = bool(
        normal_fresh_strength or major_mover_strength
    )
    evaluated_age = _age_seconds(decision.get("evaluated_at"), stamp)
    episode_age = _age_seconds(decision.get("decision_at"), stamp)
    decision_id = str(decision.get("decision_id") or "")
    decision_fast_strength_episode_id = str(
        decision.get("fast_strength_episode_id")
        or _map(decision.get("fast_strength_context")).get("episode_id")
        or ""
    )
    decision_price = _float(_map(decision.get("decision_snapshot")).get("price_at_decision"))
    targets = plan.get("targets") if isinstance(plan.get("targets"), list) else []
    tp1_price = _float(_map(targets[0]).get("price")) if targets else None
    invalid_price = _float(_map(plan.get("invalidation")).get("structural_price"))

    if evaluated_age is None:
        reasons.append("SONAR_DECISION_EVALUATED_AT_MISSING")
    elif evaluated_age < -5:
        reasons.append("SONAR_DECISION_EVALUATED_AT_FROM_FUTURE")
    elif evaluated_age > cfg.decision_max_age_seconds:
        reasons.append("SONAR_DECISION_EVALUATION_STALE")
        if sonar_lineage_required:
            reasons.append("SONAR_DECISION_STALE")

    # decision_at identifies the stable Sonar episode. It may be older than
    # the freshness window while evaluated_at remains fresh. That alone does
    # not prove an immutable READY plan belongs to the current FAST-strength
    # episode. Causal membership is enforced below: the active strength episode
    # must have started no later than the READY freeze. A later episode requires
    # a fresh canonical generation/plan instead of rebinding old geometry.
    if episode_age is None:
        reasons.append("SONAR_DECISION_EPISODE_TIMESTAMP_MISSING")
    elif episode_age < -5:
        reasons.append("SONAR_DECISION_EPISODE_FROM_FUTURE")

    if not decision_id:
        reasons.append("SONAR_DECISION_ID_MISSING")
    if not generation_id:
        reasons.append("READY_GENERATION_ID_MISSING")
    lineage_match_mode = None
    if sonar_lineage_required:
        if (
            lineage_episode_id
            and current_strength_episode_id
            and current_strength_episode_id != lineage_episode_id
        ):
            reasons.extend(["SONAR_EPISODE_MISMATCH", "FAST_PLAN_REQUIRES_FRESH_GENERATION"])
        if lineage_episode_id and decision_fast_strength_episode_id != lineage_episode_id:
            reasons.append("SONAR_EPISODE_MISMATCH")
        if (
            lineage_episode_id
            and decision_fast_strength_episode_id == lineage_episode_id
            and decision_id
        ):
            lineage_match_mode = (
                "EXACT_DECISION"
                if decision_id == lineage_decision_id
                else "SAME_EPISODE_SUPERSEDING_DECISION"
            )

    if current_strength_episode_id:
        if fast_strength_payload_age is None:
            reasons.append("FAST_STRENGTH_INGRESS_TIMESTAMP_MISSING")
        elif fast_strength_payload_age < -5:
            reasons.append("FAST_STRENGTH_INGRESS_FROM_FUTURE")
        elif fast_strength_payload_age > cfg.decision_max_age_seconds:
            reasons.append("FAST_STRENGTH_INGRESS_SNAPSHOT_STALE")
        if ready_at is None:
            reasons.append("FAST_READY_TIMESTAMP_MISSING_FOR_EPISODE_CAUSALITY")
        if current_strength_episode_started_at is None:
            reasons.append("FAST_STRENGTH_EPISODE_STARTED_AT_MISSING")
        elif (
            ready_at is not None
            and current_strength_episode_started_at > ready_at
        ):
            reasons.append(
                "FAST_READY_PRECEDES_CURRENT_STRENGTH_EPISODE_REQUIRE_FRESH_PLAN"
            )
        if not decision_fast_strength_episode_id:
            reasons.append("FAST_STRENGTH_EPISODE_IDENTITY_MISSING")
        elif decision_fast_strength_episode_id != current_strength_episode_id:
            reasons.append("FAST_STRENGTH_EPISODE_IDENTITY_MISMATCH")
    elif decision_fast_strength_episode_id:
        reasons.append("FAST_STRENGTH_CURRENT_EPISODE_MISSING")
    if decision_price is not None and tp1_price is not None and decision_price >= tp1_price:
        reasons.append("FAST_PLAN_TP1_ALREADY_REACHED_BEFORE_ADMISSION")
    if decision_price is not None and invalid_price is not None and decision_price <= invalid_price:
        reasons.append("FAST_PLAN_INVALIDATION_ALREADY_BREACHED_BEFORE_ADMISSION")
    if cfg.require_sonar_actionable and not actionable:
        reasons.append("SONAR_NOT_ACTIONABLE")
        if sonar_lineage_required:
            reasons.append("SONAR_CURRENTLY_NOT_ACTIONABLE")
    if action not in ACTIONABLE_ACTIONS:
        reasons.append("SONAR_ACTION_NOT_ENTRY")
        if sonar_lineage_required:
            reasons.append("SONAR_CURRENTLY_NOT_ACTIONABLE")
    if flow.get("pass") is not True:
        reasons.append("FAST_IMMEDIATE_FLOW_NOT_ACTIVE")
    if str(relative_strength.get("verdict") or "") != "STRONG":
        reasons.append("FAST_RS_NOT_STRONG")
    if not strength_discovery_authority:
        reasons.append("FAST_CURRENT_LEADER_STRENGTH_MISSING")
    if str(decision.get("candidate_stage") or "") in {
        "VERTICAL_CHASE", "FAILED_RECLAIM", "POST_EXPANSION_RETEST"
    }:
        reasons.append("SONAR_STAGE_NOT_ENTRYABLE")

    episode_binding = None
    if generation_id and decision_id:
        episode_binding = (
            f"{generation_id}|{decision_fast_strength_episode_id}|{decision_id}"
            if decision_fast_strength_episode_id
            else f"{generation_id}|{decision_id}"
        )
    hard_fail = bool(reasons)
    shadow_admit = not hard_fail
    gate_admit = shadow_admit if cfg.mode == MODE_PAPER_ENFORCE else True
    if shadow_admit:
        reasons.append("FAST_STRENGTH_FIRST_ACTIONABLE_FRESH")
    elif cfg.mode == MODE_PAPER_ENFORCE:
        reasons.append("FAST_STRENGTH_FIRST_SUPPRESSED")

    major = decision.get("major_mover_fast")
    if not isinstance(major, Mapping) or not major.get("eligible"):
        major = None
    else:
        major = dict(major)

    return {
        **base,
        "gate_applies": True,
        "gate_admitted": gate_admit,
        "shadow_would_admit": shadow_admit,
        "reason_codes": sorted(set(reasons)),
        "decision_id": decision_id or None,
        "decision_action": action or None,
        "decision_actionable": actionable,
        "decision_lane": decision_lane or None,
        "strength_discovery_authority": strength_discovery_authority,
        "strength_discovery_path": (
            "MAJOR_MOVER"
            if major_mover_strength
            else "FRESH_MICRO_EARLY_ARMED"
            if normal_fresh_strength
            else None
        ),
        "immediate_flow_pass": flow.get("pass") is True,
        "relative_strength_verdict": relative_strength.get("verdict"),
        "decision_price": decision_price,
        "plan_tp1_price": tp1_price,
        "plan_invalidation_price": invalid_price,
        "decision_snapshot_age_seconds": (
            round(float(evaluated_age if evaluated_age is not None else payload_age), 3)
            if (evaluated_age is not None or payload_age is not None)
            else None
        ),
        "decision_episode_age_seconds": (
            round(float(episode_age), 3) if episode_age is not None else None
        ),
        "episode_binding": episode_binding,
        "exact_lineage_binding": (
            f"{opportunity_id}|{generation_id}|{lineage_episode_id}|{decision_id}"
            if sonar_lineage_required
            and opportunity_id
            and generation_id
            and lineage_episode_id
            and decision_id
            else None
        ),
        "lineage_match_mode": lineage_match_mode,
        "decision_lookup_mode": (
            "SYMBOL_CANDIDATE_EXACT_LINEAGE_VALIDATED"
            if sonar_lineage_required and lineage_match_mode
            else "SYMBOL_CANDIDATE_EXACT_LINEAGE_REQUIRED"
            if sonar_lineage_required
            else "SYMBOL_CURRENT_DECISION"
        ),
        "lineage_source_decision_id": lineage_decision_id or None,
        "lineage_fast_strength_episode_id": lineage_episode_id or None,
        "episode_binding_policy": (
            "READY_GENERATION_CAUSAL_FAST_STRENGTH_EPISODE_PLUS_FRESH_SONAR_DECISION_V3"
            if sonar_lineage_required
            else "READY_GENERATION_CAUSAL_FAST_STRENGTH_EPISODE_PLUS_FRESH_SONAR_DECISION_V2"
        ),
        "ready_at": (
            ready_at.isoformat().replace("+00:00", "Z")
            if ready_at is not None
            else None
        ),
        "ready_plan_age_seconds": (
            round(float(ready_plan_age_seconds), 3)
            if ready_plan_age_seconds is not None
            else None
        ),
        "fast_strength_episode_started_at": (
            current_strength_episode_started_at.isoformat().replace("+00:00", "Z")
            if current_strength_episode_started_at is not None
            else None
        ),
        "fast_strength_episode_id": current_strength_episode_id or None,
        "decision_fast_strength_episode_id": decision_fast_strength_episode_id or None,
        "fast_strength_snapshot_age_seconds": (
            round(float(fast_strength_payload_age), 3)
            if fast_strength_payload_age is not None
            else None
        ),
        "major_mover_fast": major,
    }
