from __future__ import annotations

from collections import Counter
from datetime import UTC, datetime
from statistics import median
from typing import Any, Mapping, Sequence

MODEL = "SPOT_V4_FAST_ADMISSION_FORWARD_QUALITY_V1"
SCHEMA_VERSION = "1.1.0"

# Conservative forward-only cohort cutoff: natural scheduler acceptance after
# PAPER Admission Fill Boundary V1 R1. Historical CRV/NMR evidence remains
# auditable elsewhere but is intentionally excluded from official quality rates.
CAUSAL_FILL_BOUNDARY_ACCEPTANCE_AT = "2026-09-29T04:18:48.129254Z"

TP1_REACHED = "TP1_REACHED"
PRE_TP1_FAILURE = "PRE_TP1_FAILURE"
INVALID = "INVALID"
WINDOW_COMPLETE_NO_TP1 = "WINDOW_COMPLETE_NO_TP1"
FILLED_OPEN = "FILLED_OPEN"
READY_UNFILLED = "READY_UNFILLED"

MIN_DECISIVE_INITIAL_EVIDENCE = 10

NO_FORWARD_SAMPLE = "NO_FORWARD_SAMPLE"
WAIT_DECISIVE_OUTCOMES = "WAIT_DECISIVE_OUTCOMES"
WAIT_SAMPLE = "WAIT_SAMPLE"
INITIAL_EVIDENCE = "INITIAL_EVIDENCE"


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _parse_ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC)


def _iso(value: datetime | None = None) -> str:
    stamp = value or datetime.now(UTC)
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _float(value: Any) -> float | None:
    try:
        if value in (None, ""):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _summary(values: Sequence[float]) -> dict[str, float | int | None]:
    clean = [float(x) for x in values]
    if not clean:
        return {"n": 0, "min": None, "median": None, "max": None}
    return {
        "n": len(clean),
        "min": min(clean),
        "median": float(median(clean)),
        "max": max(clean),
    }


def _tp1_hit(signal: Mapping[str, Any]) -> bool:
    first_hit = _map(signal.get("first_hit_at"))
    if first_hit.get("TP1"):
        return True
    try:
        return int(signal.get("highest_tp_hit") or 0) >= 1
    except (TypeError, ValueError):
        return False


def _outcome(signal: Mapping[str, Any]) -> str:
    if _tp1_hit(signal):
        return TP1_REACHED
    if signal.get("pre_tp1_failure_exit_at"):
        return PRE_TP1_FAILURE
    if signal.get("invalid_at") or str(signal.get("state") or "") == "INVALID":
        return INVALID
    if str(signal.get("state") or "") in {"WINDOW_COMPLETE", "CLOSED"}:
        return WINDOW_COMPLETE_NO_TP1
    if signal.get("fill_at"):
        return FILLED_OPEN
    return READY_UNFILLED


def _causal_forward_signal(
    signal: Mapping[str, Any],
    *,
    cutoff: datetime,
) -> bool:
    if not isinstance(signal.get("fast_strength_first"), Mapping):
        return False
    admitted_at = _parse_ts(signal.get("admitted_at"))
    eligible_at = _parse_ts(signal.get("execution_eligible_at"))
    if admitted_at is None or eligible_at is None:
        return False
    if admitted_at < cutoff or eligible_at < cutoff:
        return False
    # Forward PAPER must never become executable before admission.
    if eligible_at < admitted_at:
        return False
    return True


def build_forward_quality_snapshot(
    *,
    evaluated_at: datetime,
    fast_admission_lifecycle: Mapping[str, Any],
    pending_queue: Mapping[str, Any],
    qualification_payload: Mapping[str, Any] | None,
    signals: Sequence[Mapping[str, Any]],
    cohort_cutoff: str = CAUSAL_FILL_BOUNDARY_ACCEPTANCE_AT,
) -> dict[str, Any]:
    """Build outcome-blind-to-selection, research-only forward quality evidence."""
    stamp = evaluated_at.astimezone(UTC)
    cutoff = _parse_ts(cohort_cutoff)
    if cutoff is None:
        raise ValueError("INVALID_COHORT_CUTOFF")

    life = _map(fast_admission_lifecycle)
    life_counts = _map(life.get("counts"))
    life_states = _map(life_counts.get("states"))
    queue = _map(pending_queue)
    qualification = _map(qualification_payload)
    telemetry = _map(qualification.get("fetch_telemetry"))

    qual_at = _parse_ts(qualification.get("evaluated_at"))
    qual_age = (stamp - qual_at).total_seconds() if qual_at else None
    queue_at = _parse_ts(queue.get("evaluated_at"))
    if qual_at is None:
        qualification_relation = "QUALIFICATION_SNAPSHOT_MISSING"
    elif queue_at is not None and qual_at < queue_at:
        qualification_relation = "PREVIOUS_QUALIFICATION_SNAPSHOT"
    elif queue_at is not None and qual_at >= queue_at:
        qualification_relation = "SAME_OR_LATER_QUALIFICATION_SNAPSHOT"
    else:
        qualification_relation = "QUALIFICATION_RELATION_UNKNOWN"

    cohort = [
        dict(signal)
        for signal in signals
        if _causal_forward_signal(signal, cutoff=cutoff)
    ]
    cohort.sort(key=lambda row: str(row.get("admitted_at") or ""))

    outcome_counts = Counter(_outcome(row) for row in cohort)
    decisive_names = {
        TP1_REACHED,
        PRE_TP1_FAILURE,
        INVALID,
        WINDOW_COMPLETE_NO_TP1,
    }
    decisive_count = sum(outcome_counts[name] for name in decisive_names)
    tp1_count = outcome_counts[TP1_REACHED]
    if not cohort:
        evidence_status = NO_FORWARD_SAMPLE
    elif decisive_count == 0:
        evidence_status = WAIT_DECISIVE_OUTCOMES
    elif decisive_count < MIN_DECISIVE_INITIAL_EVIDENCE:
        evidence_status = WAIT_SAMPLE
    else:
        evidence_status = INITIAL_EVIDENCE

    mfe_values = [
        value for value in (_float(row.get("mfe_pct")) for row in cohort)
        if value is not None
    ]
    mae_values = [
        value for value in (_float(row.get("mae_pct")) for row in cohort)
        if value is not None
    ]

    decision_actions = Counter(
        str(_map(row.get("fast_strength_first")).get("decision_action") or "UNKNOWN")
        for row in cohort
    )

    causal_rows = []
    for row in cohort:
        ff = _map(row.get("fast_strength_first"))
        causal_rows.append(
            {
                "signal_id": row.get("signal_id"),
                "symbol": row.get("symbol"),
                "admitted_at": row.get("admitted_at"),
                "execution_eligible_at": row.get("execution_eligible_at"),
                "decision_id": ff.get("decision_id"),
                "decision_action": ff.get("decision_action"),
                "fast_strength_episode_id": ff.get("fast_strength_episode_id"),
                "outcome": _outcome(row),
                "highest_tp_hit": row.get("highest_tp_hit"),
                "mfe_pct": _float(row.get("mfe_pct")),
                "mae_pct": _float(row.get("mae_pct")),
                "fill_at": row.get("fill_at"),
                "invalid_at": row.get("invalid_at"),
                "pre_tp1_failure_exit_at": row.get("pre_tp1_failure_exit_at"),
            }
        )

    denominator = int(life_counts.get("active_coverage_denominator") or 0)
    covered = int(life_counts.get("active_decision_covered") or 0)
    missing = int(life_counts.get("active_decision_missing") or 0)

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(stamp),
        "cohort_cutoff": _iso(cutoff),
        "cohort_policy": {
            "requires_fast_strength_first_signal": True,
            "requires_admitted_at_on_or_after_cutoff": True,
            "requires_execution_eligible_at_on_or_after_cutoff": True,
            "requires_execution_eligible_at_not_before_admission": True,
            "historical_crv_nmr_pre_boundary_excluded": True,
            "outcome_feedback_to_selection": False,
        },
        "active_coverage": {
            "denominator": denominator,
            "covered": covered,
            "missing": missing,
            "coverage_pct": life.get("active_decision_coverage_pct"),
            "state_counts": dict(life_states),
            "raw_sonar_decision_missing_rows": life_counts.get(
                "raw_sonar_decision_missing_rows"
            ),
        },
        "scheduler": {
            "pending_queue_count": int(
                _map(queue.get("counts")).get("pending_symbols") or 0
            ),
            "pending_queue_symbols": [
                str(row.get("symbol") or "")
                for row in (queue.get("rows") or [])
                if row.get("symbol")
            ],
            "current_queue_evaluated_at": queue.get("evaluated_at"),
            "qualification_evaluated_at": qualification.get("evaluated_at"),
            "qualification_age_seconds": qual_age,
            "qualification_relation_to_current_queue": qualification_relation,
            "pending_selected_applies_to_current_queue": (
                qualification_relation == "SAME_OR_LATER_QUALIFICATION_SNAPSHOT"
            ),
            "pipeline_contract": (
                "PAPER_WRITES_CURRENT_QUEUE_THEN_DOWNSTREAM_QUALIFICATION_REFRESHES"
            ),
            "selected_count": telemetry.get("selected_count"),
            "pending_selected_count": telemetry.get(
                "pending_decision_selected_count"
            ),
            "pending_selected_symbols": telemetry.get(
                "pending_decision_selected_symbols"
            ) or [],
            "max_symbols_per_cycle": telemetry.get("max_symbols_per_cycle", 6),
        },
        "evidence_sufficiency": {
            "status": evidence_status,
            "minimum_decisive_for_initial_evidence": MIN_DECISIVE_INITIAL_EVIDENCE,
            "signal_count": len(cohort),
            "decisive_count": decisive_count,
            "quality_policy_change_supported": False,
            "sonar_capacity_change_supported": False,
            "reason": (
                "NO_CAUSAL_FORWARD_SIGNALS"
                if evidence_status == NO_FORWARD_SAMPLE
                else "NO_DECISIVE_OUTCOMES"
                if evidence_status == WAIT_DECISIVE_OUTCOMES
                else "DECISIVE_SAMPLE_BELOW_INITIAL_THRESHOLD"
                if evidence_status == WAIT_SAMPLE
                else "INITIAL_OUTCOME_SAMPLE_AVAILABLE_REVIEW_STILL_REQUIRED"
            ),
        },
        "forward_outcomes": {
            "signal_count": len(cohort),
            "decisive_count": decisive_count,
            "tp1_count": tp1_count,
            "pre_tp1_failure_count": outcome_counts[PRE_TP1_FAILURE],
            "invalid_count": outcome_counts[INVALID],
            "window_complete_no_tp1_count": outcome_counts[
                WINDOW_COMPLETE_NO_TP1
            ],
            "filled_open_count": outcome_counts[FILLED_OPEN],
            "ready_unfilled_count": outcome_counts[READY_UNFILLED],
            "tp1_rate_pct_decisive": (
                round(tp1_count / decisive_count * 100.0, 2)
                if decisive_count
                else None
            ),
            "outcome_counts": dict(sorted(outcome_counts.items())),
            "decision_actions": dict(sorted(decision_actions.items())),
            "mfe_pct": _summary(mfe_values),
            "mae_pct": _summary(mae_values),
        },
        "rows": causal_rows,
        "quality_threshold_change": False,
        "admission_authority_change": False,
        "ready_change": False,
        "sonar_capacity_change": False,
        "be_mutation": False,
        "live_order_change": False,
    }
