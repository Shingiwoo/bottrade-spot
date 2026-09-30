from __future__ import annotations

"""Forward-only research shadow for FAST plans consumed before admission.

The shadow never mutates canonical generation/READY/PAPER state.  It observes a
current FAST-strength episode whose immutable READY plan is already consumed
(e.g. TP1 is behind current price), waits for the existing Sonar qualification
and entry-decision gates to become actionable, then freezes a fresh research
plan from the current causal geometry.  Forward outcome is measured only after
that shadow plan is frozen.
"""

from collections import Counter
from copy import deepcopy
from datetime import UTC, datetime
import hashlib
import json
from typing import Any, Mapping

MODEL = "SPOT_V4_FAST_CONSUMED_PLAN_REQUALIFICATION_SHADOW_V1"
SCHEMA_VERSION = "1.1.0"

CONSUMED_REASON_CODES = {
    "FAST_PLAN_TP1_ALREADY_REACHED_BEFORE_ADMISSION",
    "FAST_PLAN_GEOMETRY_CONSUMED_BEFORE_ADMISSION",
}
ACTIONABLE_ACTIONS = {"DIRECT_ENTRY", "BREAKOUT_CONFIRMATION"}
ACTIONABLE_QUALIFICATION = {
    "EARLY_ENTRY_VALID",
    "BREAKOUT_CONFIRMATION",
    "SECOND_LEG_ARMED",
}
ACTIVE_LIFECYCLE_STATES = {"CURRENT_EVALUABLE", "TEMPORARY_WAIT"}
HORIZONS_MIN = (120, 360, 720)


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _float(value: Any) -> float | None:
    try:
        if value in (None, ""):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _parse(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC)


def _iso(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _hash(parts: Mapping[str, Any], n: int = 20) -> str:
    body = json.dumps(dict(parts), sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(body.encode("utf-8")).hexdigest()[:n]


def _candidate_index(rows: list[Mapping[str, Any]]) -> dict[str, Mapping[str, Any]]:
    return {
        str(row.get("signal_id") or ""): row
        for row in rows
        if isinstance(row, Mapping) and row.get("signal_id")
    }


def _symbol_index(payload: Mapping[str, Any] | None) -> dict[str, Mapping[str, Any]]:
    return {
        str(row.get("symbol") or "").upper(): row
        for row in (_map(payload).get("rows") or [])
        if isinstance(row, Mapping) and row.get("symbol")
    }


def _false_negative_index(payload: Mapping[str, Any] | None) -> dict[str, Mapping[str, Any]]:
    out: dict[str, Mapping[str, Any]] = {}
    for row in (_map(payload).get("rows") or []):
        if not isinstance(row, Mapping):
            continue
        generation = str(row.get("generation_id") or "")
        episode = str(row.get("fast_strength_episode_id") or "")
        if generation and episode:
            out[f"{generation}|{episode}"] = row
    return out


def _first_target(plan: Mapping[str, Any]) -> float | None:
    targets = plan.get("targets") or []
    if not isinstance(targets, list):
        return None
    for row in targets:
        price = _float(_map(row).get("price"))
        if price is not None and price > 0:
            return price
    return None


def _old_plan_snapshot(candidate: Mapping[str, Any]) -> dict[str, Any]:
    plan = _map(candidate.get("plan"))
    entry_plan = _map(plan.get("entry_plan"))
    invalidation = _map(plan.get("invalidation"))
    return {
        "signal_id": candidate.get("signal_id"),
        "plan_hash": candidate.get("plan_hash"),
        "generation_id": candidate.get("generation_id") or plan.get("generation_id"),
        "decision_at": candidate.get("decision_at") or plan.get("decision_at"),
        "entry_reference": _float(entry_plan.get("entry_reference")),
        "structural_invalidation": _float(invalidation.get("structural_price")),
        "tp1": _first_target(plan),
        "disposition": "SUPPRESSED_CONSUMED_PLAN",
        "scored_as_trade": False,
    }


def _qualification_matches_episode(
    qualification: Mapping[str, Any],
    episode_id: str,
) -> bool:
    ctx = _map(qualification.get("fast_strength_context"))
    observed = str(ctx.get("episode_id") or "")
    return bool(ctx.get("active") is True and observed and observed == episode_id)


def _decision_matches_episode(
    decision: Mapping[str, Any],
    episode_id: str,
) -> bool:
    observed = str(
        decision.get("fast_strength_episode_id")
        or _map(decision.get("fast_strength_context")).get("episode_id")
        or ""
    )
    return bool(observed and observed == episode_id)


def _fresh_plan(
    *,
    source: Mapping[str, Any],
    qualification: Mapping[str, Any],
    decision: Mapping[str, Any],
    now: datetime,
) -> tuple[dict[str, Any] | None, str, list[str]]:
    reasons: list[str] = []
    action = str(decision.get("action") or "")
    qstatus = str(qualification.get("qualification_status") or "")
    if action not in ACTIONABLE_ACTIONS or decision.get("actionable_entry_shadow") is not True:
        reasons.append("CURRENT_DECISION_NOT_ACTIONABLE")
    if qstatus not in ACTIONABLE_QUALIFICATION:
        reasons.append("CURRENT_QUALIFICATION_NOT_ACTIONABLE")

    rs = _map(qualification.get("relative_strength"))
    flow = _map(qualification.get("flow"))
    extension = _map(qualification.get("extension"))
    target = _map(qualification.get("target_feasibility"))
    support = _map(qualification.get("support_resistance"))
    btc = _map(qualification.get("btc_context"))
    decision_snapshot = _map(qualification.get("decision_snapshot"))

    if str(rs.get("verdict") or "") != "STRONG":
        reasons.append("CURRENT_RS_NOT_STRONG")
    if flow.get("pass") is not True:
        reasons.append("CURRENT_FLOW_NOT_ACTIVE")
    if extension.get("chase") is True:
        reasons.append("CURRENT_CHASE")
    if str(target.get("status") or "") == "BLOCKED_MATURE_ACTIVE_RESISTANCE":
        reasons.append("CURRENT_RESISTANCE_HARD_BLOCK")
    if str(btc.get("verdict") or "") == "FAIL":
        reasons.append("CURRENT_BTC_CONTEXT_FAIL")

    entry = _float(decision_snapshot.get("price_at_decision"))
    stop = _float(target.get("structural_invalidation"))
    risk_pct = _float(target.get("structural_risk_pct"))
    if entry is None or entry <= 0:
        reasons.append("CURRENT_ENTRY_GEOMETRY_MISSING")
    if stop is None or stop <= 0 or entry is None or stop >= entry:
        reasons.append("CURRENT_INVALIDATION_GEOMETRY_INVALID")
    if risk_pct is None and entry is not None and stop is not None and 0 < stop < entry:
        risk_pct = (entry - stop) / entry * 100.0
    if risk_pct is not None and risk_pct > 5.0:
        reasons.append("CURRENT_FAST_STRUCTURAL_RISK_GT_5PCT")

    if reasons:
        return None, "WAIT_CURRENT_QUALIFICATION", sorted(set(reasons))

    target_edge_pct = max(4.0, 2.0 * float(risk_pct or 0.0))
    tp1 = float(entry) * (1.0 + target_edge_pct / 100.0)
    shadow_generation_id = "FCPR-" + _hash(
        {
            "signal_id": source.get("signal_id"),
            "generation_id": source.get("generation_id"),
            "fast_strength_episode_id": source.get("fast_strength_episode_id"),
            "decision_id": decision.get("decision_id"),
            "qualification_at": qualification.get("evaluated_at"),
        }
    )
    geometry = {
        "setup_1h": deepcopy(dict(_map(qualification.get("setup_1h")))),
        "structure_15m": deepcopy(dict(_map(qualification.get("structure_15m")))),
        "execution_5m": deepcopy(dict(_map(qualification.get("execution_5m")))),
        "relative_strength": deepcopy(dict(rs)),
        "flow": deepcopy(dict(flow)),
        "extension": deepcopy(dict(extension)),
        "support_resistance": deepcopy(dict(support)),
        "target_feasibility": deepcopy(dict(target)),
        "btc_context": deepcopy(dict(btc)),
        "decision_snapshot": deepcopy(dict(decision_snapshot)),
    }
    plan = {
        "shadow_generation_id": shadow_generation_id,
        "frozen_at": _iso(now),
        "entry_reference": entry,
        "structural_invalidation": stop,
        "structural_risk_pct": risk_pct,
        "tp1_floor_pct": 4.0,
        "target_edge_pct": target_edge_pct,
        "tp1": tp1,
        "nearest_resistance_room_pct": _float(support.get("nearest_resistance_room_pct")),
        "target_feasibility_status": target.get("status"),
        "research_target_unrounded": True,
        "exchange_tick_execution_deferred": True,
        "qualification_status": qstatus,
        "decision_id": decision.get("decision_id"),
        "decision_action": action,
        "fast_strength_episode_id": source.get("fast_strength_episode_id"),
        "geometry": geometry,
        "immutable": True,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }
    plan["shadow_plan_sha256"] = hashlib.sha256(
        json.dumps(plan, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    ).hexdigest()
    return plan, "SHADOW_PLAN_FROZEN", []


def _update_outcome(
    registration: dict[str, Any],
    false_negative: Mapping[str, Any] | None,
    *,
    now: datetime,
) -> None:
    plan = _map(registration.get("shadow_plan"))
    if not plan:
        return
    price = _float(_map(false_negative).get("last_price"))
    if price is None or price <= 0:
        return

    entry = _float(plan.get("entry_reference"))
    tp1 = _float(plan.get("tp1"))
    stop = _float(plan.get("structural_invalidation"))
    frozen_at = _parse(plan.get("frozen_at"))
    observed_at = _parse(_map(false_negative).get("last_observed_at")) or now
    if entry is None or tp1 is None or stop is None or frozen_at is None:
        return
    if observed_at < frozen_at:
        return

    outcome = registration.setdefault(
        "forward_outcome",
        {
            "first_tp1_at": None,
            "first_stop_at": None,
            "current_return_pct": 0.0,
            "mfe_pct": 0.0,
            "mae_pct": 0.0,
            "state": "OPEN",
        },
    )
    ret = (price / entry - 1.0) * 100.0
    outcome["last_observed_at"] = _iso(observed_at)
    outcome["last_price"] = price
    outcome["current_return_pct"] = round(ret, 6)
    outcome["mfe_pct"] = round(max(_float(outcome.get("mfe_pct")) or 0.0, ret), 6)
    outcome["mae_pct"] = round(min(_float(outcome.get("mae_pct")) or 0.0, ret), 6)

    if outcome.get("first_tp1_at") is None and price >= tp1:
        outcome["first_tp1_at"] = _iso(observed_at)
    if outcome.get("first_stop_at") is None and price <= stop:
        outcome["first_stop_at"] = _iso(observed_at)

    tp_at = _parse(outcome.get("first_tp1_at"))
    sl_at = _parse(outcome.get("first_stop_at"))
    if tp_at and sl_at:
        outcome["state"] = "TP1_FIRST" if tp_at < sl_at else "STOP_FIRST" if sl_at < tp_at else "AMBIGUOUS"
    elif tp_at:
        outcome["state"] = "TP1_FIRST"
    elif sl_at:
        outcome["state"] = "STOP_FIRST"
    else:
        outcome["state"] = "OPEN"

    age_min = max(0.0, (observed_at - frozen_at).total_seconds() / 60.0)
    outcome["age_min"] = round(age_min, 4)
    for horizon in HORIZONS_MIN:
        key = f"snapshot_{horizon}m"
        if key not in outcome and age_min >= horizon:
            outcome[key] = {
                "observed_at": _iso(observed_at),
                "age_min": round(age_min, 4),
                "state": outcome["state"],
                "return_pct": outcome["current_return_pct"],
                "mfe_pct": outcome["mfe_pct"],
                "mae_pct": outcome["mae_pct"],
            }


def _summarize(registrations: Mapping[str, Any]) -> dict[str, Any]:
    rows = [r for r in registrations.values() if isinstance(r, Mapping)]
    frozen = [r for r in rows if isinstance(r.get("shadow_plan"), Mapping)]
    states = Counter(
        str(_map(r.get("forward_outcome")).get("state") or "WAIT")
        for r in frozen
    )
    decisive = states.get("TP1_FIRST", 0) + states.get("STOP_FIRST", 0)
    return {
        "registered": len(rows),
        "shadow_plan_frozen": len(frozen),
        "waiting_current_qualification": sum(
            r.get("state") == "WAIT_CURRENT_QUALIFICATION" for r in rows
        ),
        "superseded_before_requalification": sum(
            r.get("state") == "SUPERSEDED_BEFORE_REQUALIFICATION" for r in rows
        ),
        "tp1_first": states.get("TP1_FIRST", 0),
        "stop_first": states.get("STOP_FIRST", 0),
        "open": states.get("OPEN", 0),
        "decisive": decisive,
        "tp1_first_rate": round(100.0 * states.get("TP1_FIRST", 0) / decisive, 4)
        if decisive
        else None,
    }


def build_consumed_plan_requalification_shadow(
    ready_candidates: list[Mapping[str, Any]],
    lifecycle_payload: Mapping[str, Any],
    qualification_payload: Mapping[str, Any],
    decision_payload: Mapping[str, Any],
    false_negative_payload: Mapping[str, Any],
    *,
    prior_state: Mapping[str, Any] | None = None,
    evaluated_at: datetime | None = None,
) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    now = evaluated_at or datetime.now(UTC)
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)
    now = now.astimezone(UTC)

    state = deepcopy(dict(prior_state or {}))
    registrations: dict[str, Any] = dict(state.get("registrations") or {})
    candidate_idx = _candidate_index(ready_candidates)
    qual_idx = _symbol_index(qualification_payload)
    decision_idx = _symbol_index(decision_payload)
    fn_idx = _false_negative_index(false_negative_payload)
    events: list[dict[str, Any]] = []

    # Track the current latest FAST identity per symbol separately from the
    # consumed-plan eligibility loop.  This lets us close an older waiting
    # registration only when the source proves that the symbol has moved to a
    # different generation/strength episode.  A temporary source gap alone is
    # not treated as supersession.
    current_identity_by_symbol: dict[str, str] = {}
    for lifecycle in lifecycle_payload.get("rows") or []:
        if not isinstance(lifecycle, Mapping):
            continue
        if lifecycle.get("is_latest_generation_for_symbol") is not True:
            continue
        symbol = str(lifecycle.get("symbol") or "").upper()
        generation_id = str(lifecycle.get("generation_id") or "")
        episode_id = str(lifecycle.get("current_fast_strength_episode_id") or "")
        if symbol and generation_id and episode_id:
            current_identity_by_symbol[symbol] = f"{generation_id}|{episode_id}"

    for lifecycle in lifecycle_payload.get("rows") or []:
        if not isinstance(lifecycle, Mapping):
            continue
        if lifecycle.get("is_latest_generation_for_symbol") is not True:
            continue
        if str(lifecycle.get("lifecycle_state") or "") not in ACTIVE_LIFECYCLE_STATES:
            continue
        if lifecycle.get("gate_admitted") is True:
            continue
        reasons = {str(x) for x in lifecycle.get("gate_reason_codes") or []}
        if not CONSUMED_REASON_CODES.intersection(reasons):
            continue

        signal_id = str(lifecycle.get("signal_id") or "")
        generation_id = str(lifecycle.get("generation_id") or "")
        episode_id = str(lifecycle.get("current_fast_strength_episode_id") or "")
        symbol = str(lifecycle.get("symbol") or "").upper()
        candidate = candidate_idx.get(signal_id)
        if not signal_id or not generation_id or not episode_id or not symbol or candidate is None:
            continue

        key = f"{generation_id}|{episode_id}"
        registration = registrations.get(key)
        if not isinstance(registration, dict):
            registration = {
                "registration_id": key,
                "registered_at": _iso(now),
                "symbol": symbol,
                "signal_id": signal_id,
                "opportunity_id": lifecycle.get("opportunity_id"),
                "generation_id": generation_id,
                "fast_strength_episode_id": episode_id,
                "source_reason_codes": sorted(reasons),
                "baseline_plan": _old_plan_snapshot(candidate),
                "state": "WAIT_CURRENT_QUALIFICATION",
                "wait_reason_codes": [],
                "shadow_plan": None,
                "forward_only": True,
                "historical_backfill": False,
            }
            registrations[key] = registration
            events.append(
                {
                    "event": "CONSUMED_PLAN_REQUALIFICATION_REGISTERED",
                    "observed_at": _iso(now),
                    "registration_id": key,
                    "symbol": symbol,
                    "decision_authority": "NONE",
                    "execution_effect": "NONE",
                }
            )

        # Freeze is terminal for plan identity.  Later qualification/decision
        # snapshots may move back to WAIT or roll, but they cannot demote an
        # already-frozen immutable research plan.  Outcome observation continues
        # from the frozen geometry only.
        if registration.get("shadow_plan") is not None:
            registration["state"] = "SHADOW_PLAN_FROZEN"
            registration["wait_reason_codes"] = []
            _update_outcome(registration, fn_idx.get(key), now=now)
            continue

        qualification = qual_idx.get(symbol, {})
        decision = decision_idx.get(symbol, {})
        if not _qualification_matches_episode(qualification, episode_id):
            registration["state"] = "WAIT_CURRENT_QUALIFICATION"
            registration["wait_reason_codes"] = ["FAST_STRENGTH_EPISODE_IDENTITY_NOT_CURRENT"]
        elif not _decision_matches_episode(decision, episode_id):
            registration["state"] = "WAIT_CURRENT_QUALIFICATION"
            registration["wait_reason_codes"] = ["FAST_DECISION_EPISODE_IDENTITY_NOT_CURRENT"]
        elif registration.get("shadow_plan") is None:
            source = {
                "signal_id": signal_id,
                "generation_id": generation_id,
                "fast_strength_episode_id": episode_id,
            }
            plan, status, wait_reasons = _fresh_plan(
                source=source,
                qualification=qualification,
                decision=decision,
                now=now,
            )
            registration["state"] = status
            registration["wait_reason_codes"] = wait_reasons
            registration["latest_qualification_at"] = qualification.get("evaluated_at")
            registration["latest_decision_id"] = decision.get("decision_id")
            registration["latest_decision_action"] = decision.get("action")
            if plan is not None:
                registration["shadow_plan"] = plan
                registration["state"] = "SHADOW_PLAN_FROZEN"
                registration["wait_reason_codes"] = []
                events.append(
                    {
                        "event": "FRESH_SHADOW_PLAN_FROZEN",
                        "observed_at": _iso(now),
                        "registration_id": key,
                        "symbol": symbol,
                        "shadow_generation_id": plan.get("shadow_generation_id"),
                        "shadow_plan_sha256": plan.get("shadow_plan_sha256"),
                        "decision_authority": "NONE",
                        "execution_effect": "NONE",
                    }
                )

        _update_outcome(registration, fn_idx.get(key), now=now)

    # A waiting registration is no longer an active WAIT once the canonical
    # lifecycle proves that the same symbol has moved to another latest
    # generation/FAST-strength episode.  Close it explicitly so the forward
    # denominator does not accumulate obsolete waits.  Frozen shadow plans are
    # immutable and continue outcome observation across later identity rolls.
    for key, registration in registrations.items():
        if not isinstance(registration, dict):
            continue
        if registration.get("shadow_plan") is not None:
            continue
        if registration.get("state") != "WAIT_CURRENT_QUALIFICATION":
            continue
        symbol = str(registration.get("symbol") or "").upper()
        current_key = current_identity_by_symbol.get(symbol)
        if not current_key or current_key == str(key):
            continue
        registration["state"] = "SUPERSEDED_BEFORE_REQUALIFICATION"
        registration["superseded_at"] = _iso(now)
        registration["superseded_by_registration_id"] = current_key
        registration["wait_reason_codes"] = []
        events.append(
            {
                "event": "CONSUMED_PLAN_REQUALIFICATION_SUPERSEDED",
                "observed_at": _iso(now),
                "registration_id": str(key),
                "symbol": symbol,
                "superseded_by_registration_id": current_key,
                "decision_authority": "NONE",
                "execution_effect": "NONE",
            }
        )

    # Frozen shadow plans remain observable even if the source lifecycle row
    # later disappears from the current candidate set.  The false-negative
    # observer keeps its forward registration immutable and supplies the same
    # bounded snapshot-price stream used by this research outcome.
    for key, registration in registrations.items():
        if not isinstance(registration, dict):
            continue
        if registration.get("shadow_plan") is not None:
            registration["state"] = "SHADOW_PLAN_FROZEN"
            registration["wait_reason_codes"] = []
        _update_outcome(registration, fn_idx.get(str(key)), now=now)

    rows = sorted(
        (r for r in registrations.values() if isinstance(r, Mapping)),
        key=lambda r: (str(r.get("registered_at") or ""), str(r.get("registration_id") or "")),
    )
    summary = _summarize(registrations)
    snapshot = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(now),
        "cohort": "FORWARD_ONLY_FAST_CONSUMED_PLAN_REQUALIFICATION",
        "summary": summary,
        "rows": rows,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "automatic_promotion": False,
        "outcome_feedback_to_selection": False,
        "admission_change": False,
        "quality_threshold_change": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "new_scheduler": False,
    }
    next_state = {
        "model": f"{MODEL}_STATE",
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(now),
        "registrations": registrations,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }
    return snapshot, next_state, events


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "build_consumed_plan_requalification_shadow",
]
