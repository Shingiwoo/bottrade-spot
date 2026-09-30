"""Read-only Evidence Control Center registry for Spot V4 research/shadows.

The registry projects persisted producer artifacts into one operational view.
It never fetches market data and never mutates BS, READY, PAPER, Telegram, BE,
or exchange state. Readiness is producer-contract-specific; there is no global
sample threshold and review readiness never implies automatic promotion.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Callable, Mapping

MODEL = "SPOT_V4_EVIDENCE_REGISTRY_V1"
SCHEMA_VERSION = "1.1.0"

MUTATION_FLAGS = (
    "production_mutation",
    "strategy_mutation",
    "profile_mutation",
    "target_mutation",
    "ready_mutation",
    "paper_mutation",
    "telegram_mutation",
    "be_mutation",
    "live_order_change",
    "quality_threshold_change",
    "admission_authority_change",
)


def _read(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("JSON_OBJECT_REQUIRED")
    return value


def _dt(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        out = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if out.tzinfo is None:
        return None
    return out.astimezone(timezone.utc)


def _age_seconds(value: Any, now: datetime) -> float | None:
    stamp = _dt(value)
    return max(0.0, (now - stamp).total_seconds()) if stamp else None


def _authority_ok(value: Mapping[str, Any]) -> bool:
    if value.get("decision_authority") not in (None, "NONE"):
        return False
    if value.get("automatic_promotion") is True:
        return False
    for key in MUTATION_FLAGS:
        if value.get(key) is True:
            return False
    return True


def _health(
    value: Mapping[str, Any],
    *,
    now: datetime,
    timestamp: Any,
    ttl_seconds: int | None,
    cycle_errors: int = 0,
) -> tuple[str, str | None, float | None]:
    age = _age_seconds(timestamp, now)
    if not _authority_ok(value):
        return "BROKEN", "AUTHORITY_BOUNDARY_VIOLATION", age
    if cycle_errors > 0:
        return "BROKEN", "PRODUCER_REPORTED_CYCLE_ERRORS", age
    if ttl_seconds is not None and (age is None or age > ttl_seconds):
        return "STALE", "SOURCE_FRESHNESS_EXCEEDED", age
    return "FRESH", None, age


def _base(
    *,
    evidence_id: str,
    label: str,
    scope: str,
    purpose: str,
    owner: str,
    source_path: str,
    cadence: str,
    freshness_mode: str,
    technical_health: str,
    health_reason: str | None,
    source_age_seconds: float | None,
    maturity: str,
    governance_state: str,
    sample_count: int | None = None,
    decisive_count: int | None = None,
    required_decisive: int | None = None,
    maturity_horizon: str | None = None,
    mature_count: int | None = None,
    review_ready: bool = False,
    promotion_ready: bool = False,
    last_sample_at: Any = None,
    last_evaluation_at: Any = None,
    next_action: str = "WAIT",
    detail: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "evidence_id": evidence_id,
        "label": label,
        "scope": scope,
        "purpose": purpose,
        "owner": owner,
        "source_path": source_path,
        "cadence": cadence,
        "freshness_mode": freshness_mode,
        "technical_health": technical_health,
        "health_reason": health_reason,
        "source_age_seconds": (
            round(source_age_seconds, 3) if source_age_seconds is not None else None
        ),
        "maturity": maturity,
        "governance_state": governance_state,
        "sample_count": sample_count,
        "decisive_count": decisive_count,
        "required_decisive": required_decisive,
        "maturity_horizon": maturity_horizon,
        "mature_count": mature_count,
        "review_ready": bool(review_ready),
        "promotion_ready": bool(promotion_ready),
        "automatic_promotion": False,
        "decision_authority": "NONE",
        "last_sample_at": last_sample_at,
        "last_evaluation_at": last_evaluation_at,
        "next_action": next_action,
        "detail": dict(detail or {}),
    }


def _fast_quality(root: Path, now: datetime) -> list[dict[str, Any]]:
    rel = "spot_v4_signal_dev_paper_v1/fast_admission_forward_quality.json"
    value = _read(root / rel)
    suff = value.get("evidence_sufficiency") or {}
    outcomes = value.get("forward_outcomes") or {}
    decisive = int(suff.get("decisive_count") or 0)
    required = int(suff.get("minimum_decisive_for_initial_evidence") or 10)
    status = str(suff.get("status") or "NO_FORWARD_SAMPLE")
    review = decisive >= required and status == "INITIAL_EVIDENCE"
    maturity = (
        "READY_FOR_EVALUATION"
        if review
        else ("NO_SAMPLE" if decisive == 0 else "COLLECTING")
    )
    health, reason, age = _health(
        value, now=now, timestamp=value.get("evaluated_at"), ttl_seconds=10 * 60
    )
    if health != "FRESH":
        review = False
    return [_base(
        evidence_id="FAST_ADMISSION_FORWARD_QUALITY",
        label="FAST Admission Forward Quality",
        scope="FAST",
        purpose="Forward PAPER admission quality after FAST coverage repair.",
        owner=str(value.get("model") or "SPOT_V4_FAST_ADMISSION_FORWARD_QUALITY_V1"),
        source_path=rel,
        cadence="PAPER_CYCLE",
        freshness_mode="SCHEDULED",
        technical_health=health,
        health_reason=reason,
        source_age_seconds=age,
        maturity=maturity,
        governance_state="READY_FOR_REVIEW" if review else "ACTIVE_COLLECTING",
        sample_count=int(suff.get("signal_count") or 0),
        decisive_count=decisive,
        required_decisive=required,
        review_ready=review,
        promotion_ready=False,
        last_sample_at=value.get("evaluated_at"),
        last_evaluation_at=value.get("evaluated_at"),
        next_action="REVIEW_INITIAL_QUALITY" if review else "WAIT_DECISIVE_OUTCOMES",
        detail={
            "tp1_count": outcomes.get("tp1_count"),
            "tp1_rate_pct_decisive": outcomes.get("tp1_rate_pct_decisive"),
            "invalid_count": outcomes.get("invalid_count"),
            "pre_tp1_failure_count": outcomes.get("pre_tp1_failure_count"),
            "quality_policy_change_supported": bool(
                suff.get("quality_policy_change_supported")
            ),
            "sonar_capacity_change_supported": bool(
                suff.get("sonar_capacity_change_supported")
            ),
        },
    )]


def _false_negative(root: Path, now: datetime) -> list[dict[str, Any]]:
    rel = "spot_v4_fast_market_mover_false_negative_v1/latest.json"
    value = _read(root / rel)
    summary = value.get("summary") or {}
    horizons = summary.get("horizon_summary") or {}
    health, reason, age = _health(
        value, now=now, timestamp=value.get("evaluated_at"), ttl_seconds=10 * 60
    )
    out: list[dict[str, Any]] = []
    for minutes, label in ((120, "2H"), (360, "6H"), (720, "12H")):
        block = horizons.get(f"{minutes}m") or {}
        all_rows = block.get("all") or {}
        mature = int(all_rows.get("resolved") or 0)
        review = health == "FRESH" and mature > 0
        out.append(_base(
            evidence_id=f"FAST_FALSE_NEGATIVE_{label}",
            label=f"FAST False Negative {label}",
            scope="FAST",
            purpose="Counterfactual mover outcome after a suppressed/waiting FAST decision.",
            owner=str(
                value.get("model")
                or "SPOT_V4_FAST_MARKET_MOVER_FALSE_NEGATIVE_V1"
            ),
            source_path=rel,
            cadence="PAPER_CYCLE",
            freshness_mode="SCHEDULED",
            technical_health=health,
            health_reason=reason,
            source_age_seconds=age,
            maturity="READY_FOR_EVALUATION" if review else "NO_SAMPLE",
            governance_state="READY_FOR_REVIEW" if review else "ACTIVE_COLLECTING",
            sample_count=int(summary.get("registered") or len(value.get("rows") or [])),
            maturity_horizon=label.lower(),
            mature_count=mature,
            review_ready=review,
            promotion_ready=False,
            last_sample_at=value.get("evaluated_at"),
            last_evaluation_at=value.get("evaluated_at"),
            next_action=(
                f"REVIEW_{label}_FALSE_NEGATIVE"
                if review
                else f"WAIT_{label}_MATURITY"
            ),
            detail={
                "hit_4pct_rate": all_rows.get("hit_4pct_rate"),
                "hit_6pct_rate": all_rows.get("hit_6pct_rate"),
                "hit_8pct_rate": all_rows.get("hit_8pct_rate"),
                "hit_10pct_rate": all_rows.get("hit_10pct_rate"),
                "measurement": all_rows.get("measurement"),
            },
        ))
    return out


def _a2(root: Path, now: datetime) -> list[dict[str, Any]]:
    rel = "spot_v4_multi_horizon_outcome_dataset_v1/latest_summary.json"
    value = _read(root / rel)
    health, reason, age = _health(
        value, now=now, timestamp=value.get("evaluated_at"), ttl_seconds=3 * 3600
    )
    return [_base(
        evidence_id="A2_MULTI_HORIZON_OUTCOME",
        label="A2 Multi-Horizon Outcome",
        scope="ALL_LANES",
        purpose="Causal forward market-path dataset for FAST/MEDIUM/SWING horizons.",
        owner=str(value.get("model") or "SPOT_V4_MULTI_HORIZON_OUTCOME_DATASET_V1"),
        source_path=rel,
        cadence="~60M",
        freshness_mode="SCHEDULED",
        technical_health=health,
        health_reason=reason,
        source_age_seconds=age,
        maturity="COLLECTING",
        governance_state="ACTIVE_REQUIRED",
        sample_count=int(value.get("dataset_row_count") or 0),
        review_ready=False,
        promotion_ready=False,
        last_sample_at=value.get("evaluated_at"),
        last_evaluation_at=value.get("evaluated_at"),
        next_action="CONTINUE_INCREMENTAL_REFRESH",
        detail={"lane_counts": value.get("lane_counts") or {}},
    )]


def _a3_2(root: Path, now: datetime) -> list[dict[str, Any]]:
    rel = "spot_v4_a3_2_expected_move_calibration_v1/summary.json"
    value = _read(root / rel)
    health, reason, age = _health(
        value, now=now, timestamp=None, ttl_seconds=None
    )
    distribution = value.get("distribution_status_counts") or {}
    insufficient = int(
        distribution.get("PRECALIBRATION_INSUFFICIENT_SUPPORT") or 0
    )
    return [_base(
        evidence_id="A3_2_EXPECTED_MOVE_CALIBRATION",
        label="A3.2 Expected Move Calibration",
        scope="ALL_LANES",
        purpose="Support-aware Expected Move calibration research.",
        owner="SPOT_V4_A3_2_EXPECTED_MOVE_CALIBRATION_V1",
        source_path=rel,
        cadence="FROZEN_RESEARCH",
        freshness_mode="FROZEN",
        technical_health=health,
        health_reason=reason,
        source_age_seconds=age,
        maturity="REVIEWED_WAIT_MORE" if insufficient else "READY_FOR_EVALUATION",
        governance_state="WAIT_DEPENDENCY" if insufficient else "READY_FOR_REVIEW",
        sample_count=int(value.get("forward_annotation_snapshot_rows") or 0),
        review_ready=not bool(insufficient),
        promotion_ready=False,
        next_action=(
            "WAIT_SUPPORT_AWARE_SAMPLE"
            if insufficient
            else "REVIEW_CALIBRATION"
        ),
        detail={
            "cell_count": value.get("cell_count"),
            "distribution_status_counts": distribution,
            "case_contract_status_counts": (
                value.get("case_contract_status_counts") or {}
            ),
            "a4_gate": value.get("a4_gate"),
        },
    )]


def _consumed_plan_requalification(root: Path, now: datetime) -> list[dict[str, Any]]:
    rel = "spot_v4_fast_consumed_plan_requalification_shadow_v1/latest.json"
    value = _read(root / rel)
    summary = value.get("summary") or {}
    health, reason, age = _health(
        value,
        now=now,
        timestamp=value.get("evaluated_at"),
        ttl_seconds=10 * 60,
    )
    frozen = int(summary.get("shadow_plan_frozen") or 0)
    decisive = int(summary.get("decisive") or 0)
    maturity = "NO_SAMPLE" if frozen == 0 else "COLLECTING"
    return [_base(
        evidence_id="FAST_CONSUMED_PLAN_REQUALIFICATION",
        label="FAST Consumed Plan Requalification",
        scope="FAST",
        purpose=(
            "Forward-only fresh-plan requalification after the prior canonical "
            "plan has already been consumed before admission."
        ),
        owner=str(
            value.get("model")
            or "SPOT_V4_FAST_CONSUMED_PLAN_REQUALIFICATION_SHADOW_V1"
        ),
        source_path=rel,
        cadence="PAPER_CYCLE",
        freshness_mode="SCHEDULED",
        technical_health=health,
        health_reason=reason,
        source_age_seconds=age,
        maturity=maturity,
        governance_state=(
            "WAIT_DEPENDENCY" if health != "FRESH" else "ACTIVE_COLLECTING"
        ),
        sample_count=int(summary.get("registered") or 0),
        decisive_count=decisive,
        review_ready=False,
        promotion_ready=False,
        last_sample_at=value.get("evaluated_at"),
        last_evaluation_at=value.get("evaluated_at"),
        next_action=(
            "WAIT_FIRST_FROZEN_PLAN"
            if frozen == 0
            else (
                "WAIT_DECISIVE_OUTCOMES"
                if decisive == 0
                else "CONTINUE_FORWARD_COLLECTION"
            )
        ),
        detail={
            "schema_version": value.get("schema_version"),
            "registered": int(summary.get("registered") or 0),
            "shadow_plan_frozen": frozen,
            "waiting_current_qualification": int(
                summary.get("waiting_current_qualification") or 0
            ),
            "superseded_before_requalification": int(
                summary.get("superseded_before_requalification") or 0
            ),
            "open": int(summary.get("open") or 0),
            "tp1_first": int(summary.get("tp1_first") or 0),
            "stop_first": int(summary.get("stop_first") or 0),
            "decisive": decisive,
            "tp1_first_rate": summary.get("tp1_first_rate"),
        },
    )]


def _scheduled_shadow(
    root: Path,
    now: datetime,
    *,
    evidence_id: str,
    label: str,
    rel: str,
    purpose: str,
    cadence: str,
    ttl_seconds: int,
    scope: str = "ALL_LANES",
) -> list[dict[str, Any]]:
    value = _read(root / rel)
    timestamp = value.get("observed_at") or value.get("evaluated_at")
    cycle_errors = int(value.get("cycle_error_count") or 0)
    health, reason, age = _health(
        value,
        now=now,
        timestamp=timestamp,
        ttl_seconds=ttl_seconds,
        cycle_errors=cycle_errors,
    )
    sample_count = None
    for key in (
        "registration_count",
        "forward_exact_lineage_owner_count",
        "ready_exact_lineage_count",
        "current_full_match_total",
    ):
        if value.get(key) is not None:
            sample_count = int(value.get(key) or 0)
            break
    if sample_count is None and isinstance(value.get("current_full_match_counts"), Mapping):
        sample_count = sum(
            int(count or 0) for count in value["current_full_match_counts"].values()
        )
    return [_base(
        evidence_id=evidence_id,
        label=label,
        scope=scope,
        purpose=purpose,
        owner=str(value.get("model") or evidence_id),
        source_path=rel,
        cadence=cadence,
        freshness_mode="SCHEDULED",
        technical_health=health,
        health_reason=reason,
        source_age_seconds=age,
        maturity="COLLECTING",
        governance_state=(
            "WAIT_DEPENDENCY" if cycle_errors else "ACTIVE_COLLECTING"
        ),
        sample_count=sample_count,
        decisive_count=(
            int(value.get("decisive_count"))
            if value.get("decisive_count") is not None
            else None
        ),
        review_ready=False,
        promotion_ready=False,
        last_sample_at=timestamp,
        last_evaluation_at=timestamp,
        next_action=(
            "REVIEW_PRODUCER_ERRORS"
            if cycle_errors
            else "CONTINUE_FORWARD_COLLECTION"
        ),
        detail={
            "status": value.get("status"),
            "cycle_error_count": cycle_errors,
        },
    )]


def _r5(root: Path, now: datetime) -> list[dict[str, Any]]:
    rel = "spot_v4_r5_rebuild_forward_promotion_cohort_v1/latest_summary.json"
    value = _read(root / rel)
    health, reason, age = _health(
        value,
        now=now,
        timestamp=value.get("observed_at"),
        ttl_seconds=35 * 60,
        cycle_errors=int(value.get("cycle_error_count") or 0),
    )
    cells = value.get("by_cell") or {}
    active_cells: dict[str, Any] = {}
    ready_cells: list[str] = []
    max_decisive = 0
    for name, raw in cells.items():
        if not isinstance(raw, Mapping):
            continue
        registered = int(raw.get("registered_count") or 0)
        decisive = int(raw.get("promotion_gate_decisive_count") or 0)
        if registered or decisive:
            active_cells[str(name)] = {
                "registered_count": registered,
                "decisive_count": decisive,
                "gate_status": raw.get("gate_status"),
                "tp1_first_rate_pct_decisive": (
                    raw.get("tp1_first_rate_pct_decisive")
                ),
            }
            max_decisive = max(max_decisive, decisive)
        if raw.get("gate_pass") is True:
            ready_cells.append(str(name))
    review = health == "FRESH" and bool(ready_cells)
    return [_base(
        evidence_id="R5_FORWARD_PROMOTION_COHORT",
        label="R5 Forward Promotion Cohort",
        scope="ALL_LANES",
        purpose=(
            "Strictly forward Strategy promotion cohort from the corrected "
            "R1→R4.1 chain."
        ),
        owner=str(
            value.get("model")
            or "SPOT_V4_R5_REBUILD_FORWARD_PROMOTION_COHORT_V1"
        ),
        source_path=rel,
        cadence="15M_OFFSET",
        freshness_mode="SCHEDULED",
        technical_health=health,
        health_reason=reason,
        source_age_seconds=age,
        maturity=(
            "READY_FOR_EVALUATION"
            if review
            else ("NEAR_REVIEW" if max_decisive >= 20 else "COLLECTING")
        ),
        governance_state="READY_FOR_REVIEW" if review else "ACTIVE_COLLECTING",
        sample_count=int(value.get("member_count") or 0),
        decisive_count=int(value.get("decisive_count") or 0),
        required_decisive=30,
        review_ready=review,
        promotion_ready=False,
        last_sample_at=value.get("observed_at"),
        last_evaluation_at=value.get("observed_at"),
        next_action=(
            "RUN_R6_REVIEW"
            if review
            else "WAIT_30_DECISIVE_PER_EXACT_CELL"
        ),
        detail={
            "active_cells": active_cells,
            "ready_cells": ready_cells,
            "integrity_error_count": value.get("integrity_error_count"),
        },
    )]


def _project_progress(items: list[dict[str, Any]]) -> dict[str, Any]:
    by_id = {str(item.get("evidence_id")): item for item in items}
    consumed = by_id.get("FAST_CONSUMED_PLAN_REQUALIFICATION") or {}
    r4 = by_id.get("R4_FORWARD_OUTCOME") or {}
    r5 = by_id.get("R5_FORWARD_PROMOTION_COHORT") or {}
    a3 = by_id.get("A3_2_EXPECTED_MOVE_CALIBRATION") or {}
    cdetail = consumed.get("detail") or {}

    def row(
        key: str,
        label: str,
        status: str,
        current: str,
        next_action: str,
        source: str,
        *,
        evidence_id: str | None = None,
    ) -> dict[str, Any]:
        return {
            "key": key,
            "label": label,
            "status": status,
            "current": current,
            "next_action": next_action,
            "source": source,
            "evidence_id": evidence_id,
        }

    consumed_active = consumed.get("technical_health") == "FRESH"
    r4_active = r4.get("technical_health") == "FRESH"
    r5_active = r5.get("technical_health") == "FRESH"

    rows = [
        row(
            "R1",
            "R1 Lifecycle Accounting",
            "DONE",
            "Implemented, tested, deployed, natural-cycle verified, documented.",
            "NONE",
            "PR #517 · merge/deploy c72054b6",
        ),
        row(
            "R1_1",
            "R1.1 Detached Frozen State",
            "DONE",
            "Frozen shadow state remains terminal across lifecycle/source drift.",
            "NONE",
            "PR #518 · runtime a25d1ca6",
        ),
        row(
            "R1_CLOSEOUT",
            "Deployment + Docs Closeout",
            "DONE",
            "Production closeout and rollback provenance documented.",
            "NONE",
            "PR #519 · main 22c0c5a9",
        ),
        row(
            "CONSUMED_PLAN_RUNTIME",
            "Consumed-plan Requalification Mechanism",
            "ACTIVE_COLLECTING" if consumed_active else "WAIT_MORE",
            (
                f"registered={cdetail.get('registered', 0)} · "
                f"frozen={cdetail.get('shadow_plan_frozen', 0)} · "
                f"open={cdetail.get('open', 0)}"
            ),
            str(consumed.get("next_action") or "RESTORE_RUNTIME_EVIDENCE"),
            str(consumed.get("source_path") or "runtime evidence unavailable"),
            evidence_id="FAST_CONSUMED_PLAN_REQUALIFICATION",
        ),
        row(
            "CONSUMED_PLAN_VALIDATION",
            "Forward Validation Requalification",
            "WAIT_SAMPLE",
            (
                f"TP1_FIRST={cdetail.get('tp1_first', 0)} · "
                f"STOP_FIRST={cdetail.get('stop_first', 0)} · "
                f"decisive={cdetail.get('decisive', 0)}"
            ),
            "COLLECT_FORWARD_DECISIVE_OUTCOMES",
            "FAST consumed-plan forward outcome",
            evidence_id="FAST_CONSUMED_PLAN_REQUALIFICATION",
        ),
        row(
            "REQUALIFIED_VS_SUPPRESSED",
            "Requalified vs Suppressed Comparison",
            "PENDING",
            "Comparison waits for enough forward outcome.",
            "WAIT_FORWARD_OUTCOME_DENOMINATOR",
            "roadmap dependency",
        ),
        row(
            "PROMOTION_DECISION",
            "Promotion / Repair / Retire Decision",
            "PENDING",
            "No promotion decision is authorized from the current sample.",
            "WAIT_VALIDATED_COMPARISON",
            "governance dependency",
        ),
        row(
            "R4",
            "R4 Forward Evidence",
            "ACTIVE_COLLECTING" if r4_active else "WAIT_MORE",
            (
                f"sample={r4.get('sample_count') or 0} · "
                f"decisive={r4.get('decisive_count') or 0}"
            ),
            str(r4.get("next_action") or "RESTORE_R4_EVIDENCE"),
            str(r4.get("source_path") or "R4 evidence unavailable"),
            evidence_id="R4_FORWARD_OUTCOME",
        ),
        row(
            "R5",
            "R5 Forward Promotion Cohort",
            "ACTIVE_COLLECTING" if r5_active else "WAIT_MORE",
            (
                f"members={r5.get('sample_count') or 0} · "
                f"decisive={r5.get('decisive_count') or 0}"
            ),
            str(r5.get("next_action") or "RESTORE_R5_EVIDENCE"),
            str(r5.get("source_path") or "R5 evidence unavailable"),
            evidence_id="R5_FORWARD_PROMOTION_COHORT",
        ),
        row(
            "A3_2",
            "A3.2 Expected Move",
            "PRECALIBRATION",
            (
                f"sample={a3.get('sample_count') or 0} · "
                f"maturity={a3.get('maturity') or 'UNKNOWN'}"
            ),
            str(a3.get("next_action") or "WAIT_CALIBRATION_EVIDENCE"),
            str(a3.get("source_path") or "A3.2 evidence unavailable"),
            evidence_id="A3_2_EXPECTED_MOVE_CALIBRATION",
        ),
        row(
            "A4",
            "A4 Strategy / Profile Integration",
            "PENDING",
            "Not final; waits for calibration and validated profile evidence.",
            "WAIT_A3_2_AND_FORWARD_VALIDATION",
            "roadmap dependency",
        ),
        row(
            "FINAL_ANALYTICAL_PROMOTION",
            "Final Analytical BS Plan Promotion",
            "PENDING",
            "Controlled canonical promotion is an end-stage gate.",
            "WAIT_VALIDATED_TRADING_INTELLIGENCE",
            "roadmap dependency",
        ),
        row(
            "FINAL_UI",
            "Final Analytical UI Redesign",
            "FINAL_UI",
            "Full analytical redesign is deferred until logic/evidence stabilizes.",
            "DO_AFTER_LOGIC_AND_EVIDENCE_STABILIZE",
            "UI roadmap",
        ),
    ]

    statuses: dict[str, int] = {}
    for item in rows:
        status = str(item["status"])
        statuses[status] = statuses.get(status, 0) + 1

    return {
        "model": "SPOT_V4_PROJECT_PROGRESS_STATUS_V1",
        "definitions": {
            "DONE": "Implementation + test + deploy + natural-cycle verify + docs complete.",
            "ACTIVE_COLLECTING": "Live in runtime and collecting evidence.",
            "WAIT_SAMPLE": "Mechanism works but sample is insufficient for a decision.",
            "WAIT_MORE": "Operational/reviewed but more evidence or repair is required.",
            "PRECALIBRATION": "Research exists but is not historically calibrated/final.",
            "PENDING": "Not yet executed.",
            "RETIRED": "Formally stopped.",
            "FINAL_UI": "Final analytical UI deferred until logic/evidence stabilizes.",
        },
        "counts": statuses,
        "runtime_focus": {
            "deploy_sha": "a25d1ca66c4e3b0225ff112de50220d4b71722ad",
            "main_closeout_sha": "22c0c5a9c2902095ce289816904ab4e3a8e7919a",
            "registered": int(cdetail.get("registered") or 0),
            "frozen": int(cdetail.get("shadow_plan_frozen") or 0),
            "open": int(cdetail.get("open") or 0),
            "tp1_first": int(cdetail.get("tp1_first") or 0),
            "stop_first": int(cdetail.get("stop_first") or 0),
            "decisive": int(cdetail.get("decisive") or 0),
            "validation_status": "WAIT_SAMPLE",
            "promotion_status": "NOT_ELIGIBLE_YET",
        },
        "items": rows,
    }


def _safe(
    builder: Callable[[Path, datetime], list[dict[str, Any]]],
    root: Path,
    now: datetime,
    evidence_id: str,
    label: str,
) -> list[dict[str, Any]]:
    try:
        return builder(root, now)
    except Exception as exc:
        return [_base(
            evidence_id=evidence_id,
            label=label,
            scope="UNKNOWN",
            purpose="Evidence source unavailable or invalid.",
            owner="UNKNOWN",
            source_path="UNKNOWN",
            cadence="UNKNOWN",
            freshness_mode="UNKNOWN",
            technical_health="BROKEN",
            health_reason=f"{type(exc).__name__}:{exc}",
            source_age_seconds=None,
            maturity="NO_SAMPLE",
            governance_state="WAIT_DEPENDENCY",
            review_ready=False,
            promotion_ready=False,
            next_action="REPAIR_OR_RESTORE_SOURCE",
        )]


def snapshot(root: Path, *, now: datetime | None = None) -> dict[str, Any]:
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    items: list[dict[str, Any]] = []

    items += _safe(
        _fast_quality, root, now,
        "FAST_ADMISSION_FORWARD_QUALITY", "FAST Admission Forward Quality"
    )
    items += _safe(
        _false_negative, root, now,
        "FAST_FALSE_NEGATIVE", "FAST False Negative"
    )
    items += _safe(
        _a2, root, now,
        "A2_MULTI_HORIZON_OUTCOME", "A2 Multi-Horizon Outcome"
    )
    items += _safe(
        _a3_2, root, now,
        "A3_2_EXPECTED_MOVE_CALIBRATION", "A3.2 Expected Move Calibration"
    )
    items += _safe(
        _consumed_plan_requalification, root, now,
        "FAST_CONSUMED_PLAN_REQUALIFICATION",
        "FAST Consumed Plan Requalification",
    )

    scheduled = (
        (
            "SGT3_FORWARD_ORIGIN_STRATEGY",
            "SGT3 Origin Strategy Shadow",
            "spot_v4_sgt3_forward_origin_strategy_shadow_v1/latest.json",
            "Forward causal Strategy-origin lineage.",
            "5M", 15 * 60,
        ),
        (
            "R1_ORIGIN_STRATEGY_PRESERVATION",
            "R1 Origin Strategy Preservation",
            "spot_v4_r1_origin_strategy_preservation_v1/latest.json",
            "Preserve exact causal origin Strategy evidence.",
            "5M", 15 * 60,
        ),
        (
            "R2_EXACT_LINEAGE_BRIDGE",
            "R2 Exact Lineage Bridge",
            "spot_v4_r2_exact_lineage_bridge_v1/latest.json",
            "Bind exact opportunity/generation/READY lineage.",
            "5M", 15 * 60,
        ),
        (
            "R3_STRATEGY_OWNER_V2",
            "R3 Strategy Owner V2",
            "spot_v4_r3_strategy_owner_v2/latest.json",
            "Resolve one deterministic research Strategy owner.",
            "5M", 15 * 60,
        ),
        (
            "R4_FORWARD_OUTCOME",
            "R4 Forward Outcome Adjudicator",
            "spot_v4_r4_exact_forward_outcome_adjudicator_v1/latest.json",
            "Adjudicate exact forward first-edge outcomes.",
            "5M", 15 * 60,
        ),
        (
            "R4_1_TARGET_PROFILE",
            "R4.1 Target Depth / Profile Evidence",
            "spot_v4_r4_1_target_depth_profile_evidence_v1/latest_summary.json",
            "Unify target depth, Profile and A2 market-path evidence.",
            "15M", 35 * 60,
        ),
    )
    for evidence_id, label, rel, purpose, cadence, ttl in scheduled:
        def builder(
            r: Path,
            n: datetime,
            *,
            eid=evidence_id,
            lab=label,
            rp=rel,
            pur=purpose,
            cad=cadence,
            t=ttl,
        ):
            return _scheduled_shadow(
                r,
                n,
                evidence_id=eid,
                label=lab,
                rel=rp,
                purpose=pur,
                cadence=cad,
                ttl_seconds=t,
            )

        items += _safe(builder, root, now, evidence_id, label)

    items += _safe(
        _r5, root, now,
        "R5_FORWARD_PROMOTION_COHORT", "R5 Forward Promotion Cohort"
    )

    order = {"BROKEN": 0, "STALE": 1, "FRESH": 2}
    items.sort(
        key=lambda item: (
            order.get(str(item.get("technical_health")), 9),
            str(item.get("evidence_id")),
        )
    )

    counts = {
        "total": len(items),
        "fresh": sum(item["technical_health"] == "FRESH" for item in items),
        "stale": sum(item["technical_health"] == "STALE" for item in items),
        "broken": sum(item["technical_health"] == "BROKEN" for item in items),
        "ready_for_review": sum(
            item["governance_state"] == "READY_FOR_REVIEW" for item in items
        ),
        "near_review": sum(item["maturity"] == "NEAR_REVIEW" for item in items),
        "collecting": sum(item["maturity"] == "COLLECTING" for item in items),
        "wait_dependency": sum(
            item["governance_state"] == "WAIT_DEPENDENCY" for item in items
        ),
    }
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": now.isoformat().replace("+00:00", "Z"),
        "decision_authority": "NONE",
        "automatic_promotion": False,
        "market_fetch": False,
        "trading_mutation": False,
        "readiness_policy": (
            "PRODUCER_CONTRACT_SPECIFIC_NO_UNIVERSAL_THRESHOLD"
        ),
        "counts": counts,
        "project_progress": _project_progress(items),
        "items": items,
    }
