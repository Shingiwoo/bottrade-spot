from __future__ import annotations

from collections import Counter
from datetime import UTC, datetime
from typing import Any, Mapping, Sequence

MODEL = "SPOT_V4_FAST_ADMISSION_LIFECYCLE_V1"
SCHEMA_VERSION = "1.0.0"

CURRENT_EVALUABLE = "CURRENT_EVALUABLE"
TEMPORARY_WAIT = "TEMPORARY_WAIT"
EPISODE_SUPPRESSED = "EPISODE_SUPPRESSED"
HISTORICAL_GENERATION_INACTIVE = "HISTORICAL_GENERATION_INACTIVE"
FAST_ADMISSION_EVALUATED = "FAST_ADMISSION_EVALUATED"

PENDING_REASON_CODES = {
    "SONAR_DECISION_MISSING",
    "SONAR_DECISION_EVALUATION_STALE",
    "FAST_STRENGTH_EPISODE_IDENTITY_MISSING",
    "FAST_STRENGTH_EPISODE_IDENTITY_MISMATCH",
}


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _iso(value: datetime | None = None) -> str:
    stamp = value or datetime.now(UTC)
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _parse_iso(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC)


def _lane(row: Mapping[str, Any]) -> str:
    return str(row.get("lane") or _map(row.get("plan")).get("lane") or "").upper()


def _ready_at(row: Mapping[str, Any]) -> datetime:
    stamp = _parse_iso(
        row.get("decision_at")
        or _map(row.get("plan")).get("decision_at")
        or row.get("ready_at")
    )
    return stamp or datetime.min.replace(tzinfo=UTC)


def _missing_sonar_asof(
    active_rows: Sequence[Mapping[str, Any]],
    gate_by_signal: Mapping[str, Mapping[str, Any]],
    active_strength: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    """Non-authoritative evidence captured at original consumer evaluation.

    A later Sonar update may resolve MISSING, but never retroactively permits
    PAPER or validates the geometry of an earlier immutable READY.
    """
    from math import isfinite

    cases = []
    for row in active_rows:
        if "SONAR_DECISION_MISSING" not in row.get("gate_reason_codes", []):
            continue
        signal_id = str(row.get("signal_id") or "")
        symbol = str(row.get("symbol") or "")
        episode = str(row.get("current_fast_strength_episode_id") or "")
        gate = _map(gate_by_signal.get(signal_id))
        strength = _map(active_strength.get(symbol))
        exact_gate = bool(
            signal_id and gate.get("signal_id") == signal_id
            and gate.get("symbol") == symbol
            and not gate.get("decision_id")
        )
        exact_strength = bool(
            episode and strength.get("episode_id") == episode
            and strength.get("active") is True
        )
        try:
            age = float(gate.get("decision_snapshot_age_seconds")) if exact_gate else None
            maximum = float(gate.get("decision_max_age_seconds")) if exact_gate else None
            if age is not None and not isfinite(age):
                age = None
            if maximum is not None and (not isfinite(maximum) or maximum <= 0):
                maximum = None
        except (TypeError, ValueError):
            age, maximum = None, None
        if age is None or maximum is None:
            snapshot = "SNAPSHOT_AGE_UNVERIFIED"
        elif -5 <= age <= maximum:
            snapshot = "SNAPSHOT_FRESH_AS_OF_CONSUMER"
        else:
            snapshot = "SNAPSHOT_STALE_OR_FUTURE_AS_OF_CONSUMER"
        ready_at = _parse_iso(row.get("ready_decision_at"))
        started_at = (
            _parse_iso(strength.get("episode_started_at"))
            if exact_strength else None
        )
        if ready_at is None or started_at is None:
            relation = "CAUSAL_TIMING_UNVERIFIED"
        elif ready_at < started_at:
            relation = "READY_PRECEDES_CURRENT_EPISODE"
        else:
            relation = "READY_NOT_EARLIER_THAN_EPISODE"
        cases.append({
            "symbol": symbol, "signal_id": signal_id,
            "opportunity_id": row.get("opportunity_id"),
            "generation_id": row.get("generation_id"),
            "fast_strength_episode_id": episode or None,
            "original_gate_identity_verified": exact_gate,
            "original_strength_episode_verified": exact_strength,
            "sonar_snapshot_age_seconds": age,
            "sonar_decision_max_age_seconds": maximum,
            "sonar_snapshot_status": snapshot,
            "ready_episode_relation": relation,
            "ready_decision_at": row.get("ready_decision_at"),
            "fast_episode_started_at": (
                strength.get("episode_started_at") if exact_strength else None
            ),
            "gate_result": "SONAR_DECISION_MISSING_AS_OF_CONSUMER",
            "later_sonar_state_not_used": True,
            "entry_authorized": False,
        })
    cases.sort(key=lambda x: (x["symbol"], x["signal_id"]))
    return {
        "model": "SPOT_V4_P2A_SONAR_MISSING_ASOF_V1",
        "status": "OBSERVATION_ONLY_SAME_CONSUMER_SNAPSHOT",
        "active_missing_count": len(cases),
        "fresh_snapshot_missing_count": sum(
            c["sonar_snapshot_status"] == "SNAPSHOT_FRESH_AS_OF_CONSUMER"
            for c in cases
        ),
        "ready_predates_episode_count": sum(
            c["ready_episode_relation"] == "READY_PRECEDES_CURRENT_EPISODE"
            for c in cases
        ),
        "cases": cases,
        "decision_authority": "NONE", "execution_effect": "NONE",
        "changes_admission": False, "changes_ready": False,
        "paper_mutation": False, "be_mutation": False,
        "live_order_change": False,
    }


def _active_fast_gate_diagnostics(
    active_rows: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Read-only P2-A reason attribution for *active* FAST admission rows.

    Uses only the exact already-classified source rows. Never infers an entry,
    performs cross-source joins, reclassifies gate outputs, or changes policy.
    """
    source_reasons: Counter[str] = Counter()
    cause_counts: Counter[str] = Counter()
    cases: list[dict[str, Any]] = []
    groups = {
        "ready_predates_current_episode": {
            "FAST_READY_PRECEDES_CURRENT_STRENGTH_EPISODE_REQUIRE_FRESH_PLAN",
            "FAST_PLAN_REQUIRES_FRESH_GENERATION",
        },
        "plan_target_already_passed": {"FAST_PLAN_TP1_ALREADY_REACHED_BEFORE_ADMISSION"},
        "plan_invalidation_already_breached": {
            "FAST_PLAN_INVALIDATION_ALREADY_BREACHED_BEFORE_ADMISSION"
        },
        "current_sonar_decision_missing": {"SONAR_DECISION_MISSING"},
        "sonar_not_entry_actionable": {
            "SONAR_ACTION_NOT_ENTRY", "SONAR_NOT_ACTIONABLE",
            "SONAR_CURRENTLY_NOT_ACTIONABLE",
        },
        "immediate_flow_not_active": {"FAST_IMMEDIATE_FLOW_NOT_ACTIVE"},
        "relative_strength_not_strong": {"FAST_RS_NOT_STRONG"},
        "current_leader_strength_missing": {"FAST_CURRENT_LEADER_STRENGTH_MISSING"},
    }
    for row in active_rows:
        reasons = sorted({
            code for code in (row.get("gate_reason_codes") or [])
            if isinstance(code, str) and code
        })
        source_reasons.update(reasons)
        matched = sorted(
            label for label, matched_codes in groups.items()
            if matched_codes.intersection(reasons)
        )
        cause_counts.update(matched)
        cases.append({
            "symbol": row.get("symbol"),
            "signal_id": row.get("signal_id"),
            "opportunity_id": row.get("opportunity_id"),
            "generation_id": row.get("generation_id"),
            "current_fast_strength_episode_id": row.get("current_fast_strength_episode_id"),
            "ready_decision_at": row.get("ready_decision_at"),
            "lifecycle_state": row.get("lifecycle_state"),
            "admission_evaluated": row.get("admission_evaluated") is True,
            "decision_covered": row.get("decision_covered") is True,
            "decision_id": row.get("decision_id"),
            "decision_action": row.get("decision_action"),
            "gate_admitted": row.get("gate_admitted") is True,
            "gate_reason_codes": reasons,
            "wait_cause_categories": matched,
        })
    cases.sort(key=lambda x: (
        str(x.get("symbol") or ""), str(x.get("signal_id") or "")
    ))
    return {
        "model": "SPOT_V4_P2A_ACTIVE_FAST_GATE_DIAGNOSTICS_V1",
        "schema_version": "1.0.0",
        "scope": "LATEST_READY_GENERATION_WITH_CURRENT_FAST_STRENGTH_EPISODE_ONLY",
        "active_gate_rows": len(cases),
        "active_decision_covered": sum(c["decision_covered"] for c in cases),
        "active_decision_missing": sum(
            "SONAR_DECISION_MISSING" in c["gate_reason_codes"] for c in cases
        ),
        "gate_admitted_count": sum(c["gate_admitted"] for c in cases),
        "cause_counts_multi_label": dict(sorted(cause_counts.items())),
        "raw_reason_code_counts": dict(sorted(source_reasons.items())),
        "active_cases": cases,
        "historical_ready_not_reactivated": True,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "changes_admission": False,
        "changes_ready": False,
        "changes_quality_thresholds": False,
        "be_mutation": False,
        "live_order_change": False,
    }


def build_fast_admission_lifecycle(
    candidates: Sequence[Mapping[str, Any]],
    gate_events: Sequence[Mapping[str, Any]],
    fast_strength_payload: Mapping[str, Any] | None,
    *,
    evaluated_at: datetime | None = None,
    max_strength_age_seconds: int = 120,
) -> dict[str, Any]:
    """Classify FAST admission backlog without changing admission authority.

    The active decision-coverage denominator is one latest READY generation per
    symbol that still has a current FAST-strength episode. Older generations and
    symbols without current strength remain auditable but cannot inflate the
    active coverage denominator.
    """
    stamp = evaluated_at or datetime.now(UTC)
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)

    gate_by_signal = {
        str(row.get("signal_id") or ""): dict(row)
        for row in gate_events
        if row.get("signal_id")
    }
    fast_rows = [
        dict(row)
        for row in candidates
        if _lane(row) == "FAST"
        and str(row.get("signal_id") or "") in gate_by_signal
    ]

    strength_payload = _map(fast_strength_payload)
    strength_evaluated_at = _parse_iso(strength_payload.get("evaluated_at"))
    strength_snapshot_age_seconds = (
        (stamp - strength_evaluated_at).total_seconds()
        if strength_evaluated_at is not None
        else None
    )
    strength_snapshot_fresh = bool(
        strength_snapshot_age_seconds is not None
        and -5.0 <= strength_snapshot_age_seconds <= float(max_strength_age_seconds)
    )
    active_strength = {
        str(row.get("symbol") or "").upper(): dict(row)
        for row in (strength_payload.get("rows") or [])
        if strength_snapshot_fresh
        and row.get("symbol")
        and row.get("active") is True
        and row.get("episode_id")
    }
    raw_active_strength = {
        str(row.get("symbol") or "").upper(): dict(row)
        for row in (strength_payload.get("rows") or [])
        if row.get("symbol") and row.get("active") is True and row.get("episode_id")
    }

    latest_by_symbol: dict[str, Mapping[str, Any]] = {}
    for row in fast_rows:
        symbol = str(row.get("symbol") or "").upper()
        if not symbol:
            continue
        prior = latest_by_symbol.get(symbol)
        if prior is None or _ready_at(row) >= _ready_at(prior):
            latest_by_symbol[symbol] = row

    rows: list[dict[str, Any]] = []
    for candidate in fast_rows:
        symbol = str(candidate.get("symbol") or "").upper()
        signal_id = str(candidate.get("signal_id") or "")
        gate = gate_by_signal.get(signal_id, {})
        reasons = sorted({str(x) for x in (gate.get("reason_codes") or []) if x})
        pending_reasons = sorted(PENDING_REASON_CODES.intersection(reasons))
        current_strength = active_strength.get(symbol)
        raw_current_strength = raw_active_strength.get(symbol)
        current_episode = str(_map(current_strength).get("episode_id") or "")
        observed_episode = str(_map(raw_current_strength).get("episode_id") or "")
        latest = latest_by_symbol.get(symbol)
        is_latest = bool(
            latest
            and str(latest.get("signal_id") or "") == signal_id
        )
        decision_id = str(gate.get("decision_id") or "")
        gate_admitted = gate.get("gate_admitted") is True

        if not current_episode:
            lifecycle_state = (
                EPISODE_SUPPRESSED
                if observed_episode
                else HISTORICAL_GENERATION_INACTIVE
            )
            active_denominator = False
        elif not is_latest:
            lifecycle_state = EPISODE_SUPPRESSED
            active_denominator = False
        elif pending_reasons:
            lifecycle_state = CURRENT_EVALUABLE
            active_denominator = True
        elif gate_admitted:
            lifecycle_state = FAST_ADMISSION_EVALUATED
            active_denominator = True
        else:
            lifecycle_state = TEMPORARY_WAIT
            active_denominator = True

        admission_evaluated = bool(
            decision_id
            and not pending_reasons
            and lifecycle_state in {TEMPORARY_WAIT, FAST_ADMISSION_EVALUATED}
        )
        decision_covered = bool(active_denominator and admission_evaluated)

        rows.append(
            {
                "model": MODEL,
                "schema_version": SCHEMA_VERSION,
                "symbol": symbol,
                "signal_id": signal_id or None,
                "opportunity_id": candidate.get("opportunity_id"),
                "generation_id": (
                    candidate.get("generation_id")
                    or _map(candidate.get("plan")).get("generation_id")
                ),
                "ready_decision_at": (
                    candidate.get("decision_at")
                    or _map(candidate.get("plan")).get("decision_at")
                ),
                "current_fast_strength_episode_id": current_episode or None,
                "observed_fast_strength_episode_id": observed_episode or None,
                "fast_strength_snapshot_fresh": strength_snapshot_fresh,
                "fast_strength_snapshot_age_seconds": strength_snapshot_age_seconds,
                "decision_id": decision_id or None,
                "decision_action": gate.get("decision_action"),
                "gate_admitted": gate_admitted,
                "gate_reason_codes": reasons,
                "pending_reason_codes": pending_reasons,
                "lifecycle_state": lifecycle_state,
                "is_latest_generation_for_symbol": is_latest,
                "active_coverage_denominator": active_denominator,
                "admission_evaluated": admission_evaluated,
                "decision_covered": decision_covered,
                "decision_authority": "NONE",
                "execution_effect": "NONE",
            }
        )

    counts = Counter(row["lifecycle_state"] for row in rows)
    active_rows = [row for row in rows if row["active_coverage_denominator"]]
    covered_rows = [row for row in active_rows if row["decision_covered"]]
    active_missing_rows = [
        row
        for row in active_rows
        if "SONAR_DECISION_MISSING" in row["gate_reason_codes"]
    ]
    raw_missing_rows = [
        row
        for row in rows
        if "SONAR_DECISION_MISSING" in row["gate_reason_codes"]
    ]
    denominator = len(active_rows)
    covered = len(covered_rows)

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(stamp),
        "counts": {
            "fast_candidate_rows": len(rows),
            "fast_unique_symbols": len({row["symbol"] for row in rows}),
            "states": dict(sorted(counts.items())),
            "active_coverage_denominator": denominator,
            "active_decision_covered": covered,
            "active_decision_missing": len(active_missing_rows),
            "raw_sonar_decision_missing_rows": len(raw_missing_rows),
        },
        "active_decision_coverage_pct": (
            round(covered / denominator * 100.0, 2)
            if denominator
            else None
        ),
        "active_gate_diagnostics": {
            **_active_fast_gate_diagnostics(active_rows),
            "missing_sonar_asof": _missing_sonar_asof(
                active_rows, gate_by_signal, active_strength
            ),
        },
        "coverage_contract": {
            "denominator": "LATEST_FAST_READY_GENERATION_WITH_FRESH_CURRENT_FAST_STRENGTH_EPISODE",
            "fast_strength_max_age_seconds": int(max_strength_age_seconds),
            "fast_strength_snapshot_fresh": strength_snapshot_fresh,
            "fast_strength_snapshot_age_seconds": strength_snapshot_age_seconds,
            "pre_gate_invalid_ready_rows_in_denominator": False,
            "historical_generations_in_denominator": False,
            "older_duplicate_generations_in_denominator": False,
            "raw_gate_reason_codes_preserved": True,
        },
        "rows": rows,
        "changes_admission": False,
        "changes_ready": False,
        "changes_quality_thresholds": False,
        "changes_sonar_capacity": False,
        "be_mutation": False,
        "live_order_change": False,
    }
