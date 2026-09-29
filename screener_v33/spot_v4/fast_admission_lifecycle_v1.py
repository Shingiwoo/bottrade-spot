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
