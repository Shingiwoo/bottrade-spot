from __future__ import annotations

"""Phase-D incremental generation owner candidate.

This module is intentionally not installed into the active runtime.  It owns
only the per-symbol replay decision inside tests/candidate wiring: use validated
incremental state when safe, otherwise fail closed to the existing full replay.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping

from screener_v33.spot_v4 import incremental_generation_replay as REPLAY
from screener_v33.spot_v4 import incremental_generation_state as STATE

MODEL = "SPOT_V4_INCREMENTAL_GENERATION_OWNER_CANDIDATE_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "PAPER_OWNER_CANDIDATE_NOT_INSTALLED"
OUTPUT_OWNER = "INCREMENTAL_REPLAY_WITH_FULL_REPLAY_FALLBACK"
LIVE_OWNER = False
PRODUCTION_INSTALLED = False

MIN_PHASE_C_EVIDENCE_CYCLES = 3
MIN_PHASE_C_PARITY_COMPARISONS = 50
STRONG_PHASE_C_EVIDENCE_CYCLES = 5
STRONG_PHASE_C_PARITY_COMPARISONS = 100


@dataclass
class OwnerResult:
    mode: str
    fallback_reason: str | None
    result: Mapping[str, Any]
    checkpoint: Mapping[str, Any]
    counters: Mapping[str, Any]

    def as_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "fallback_reason": self.fallback_reason,
            "result": dict(self.result),
            "checkpoint": dict(self.checkpoint),
            "counters": dict(self.counters),
        }


def status_payload() -> dict[str, Any]:
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "output_owner": OUTPUT_OWNER,
        "live_owner": LIVE_OWNER,
        "production_installed": PRODUCTION_INSTALLED,
        "full_replay_fallback_required": True,
        "checkpoint_state_model": STATE.MODEL,
        "checkpoint_schema_version": STATE.SCHEMA_VERSION,
        "strategy_qualification_changed": False,
        "risk_policy_changed": False,
        "room_policy_changed": False,
        "smc_policy_changed": False,
        "anti_chase_policy_changed": False,
        "freshness_policy_changed": False,
        "scheduler_policy_changed": False,
        "max_symbols_changed": False,
        "telegram_changed": False,
        "live_order_changed": False,
    }


def phase_c_acceptance(
    *,
    evidence_cycles: int,
    parity_comparisons: int,
    parity_passes: int,
    parity_mismatches: int,
    observer_errors: int,
    finalized_skipped: int,
) -> str:
    if parity_mismatches > 0:
        return "BLOCKED_PARITY_MISMATCH"
    if observer_errors > 0:
        return "BLOCKED_OBSERVER_ERROR"
    if parity_comparisons > 0 and parity_passes != parity_comparisons:
        return "BLOCKED_PARITY_ACCOUNTING"
    if (
        evidence_cycles >= STRONG_PHASE_C_EVIDENCE_CYCLES
        and parity_comparisons >= STRONG_PHASE_C_PARITY_COMPARISONS
        and finalized_skipped > 0
    ):
        return "STRONG_PASS"
    if (
        evidence_cycles >= MIN_PHASE_C_EVIDENCE_CYCLES
        and parity_comparisons >= MIN_PHASE_C_PARITY_COMPARISONS
        and finalized_skipped > 0
    ):
        return "MINIMUM_PASS"
    return "PASS_SO_FAR"


def detection_ids(*, lineage_id: str, detections: list[Mapping[str, Any]]) -> list[str]:
    return [
        STATE.detection_fingerprint(lineage_id=lineage_id, generation=row)
        for row in detections
    ]


def execute_symbol(
    *,
    live: Any,
    target_root: Path,
    observed_at: Any,
    cutover: Any,
    max_candidate_age_minutes: float,
    acceptance_window_minutes: int,
    horizon_hours: float,
    client: Any,
    config: Mapping[str, Any],
    symbol: str,
    observation: Mapping[str, Any],
    lineage_id: str,
    detections: list[Mapping[str, Any]],
    frames: Mapping[str, Any],
    identity: Mapping[str, Any],
    baseline_prior: Mapping[str, Any],
    checkpoint: Mapping[str, Any] | None,
    full_replay: Callable[[], Mapping[str, Any]],
) -> OwnerResult:
    """Execute one symbol with fail-closed per-symbol ownership.

    `full_replay` must return a mapping with `result`, `records`, and `counters`.
    Any checkpoint validation failure or incremental exception routes to that
    canonical full replay instead of producing an incremental result.
    """
    ids = detection_ids(lineage_id=lineage_id, detections=detections)
    plan = STATE.plan_incremental_replay(
        checkpoint=checkpoint,
        identity=identity,
        detection_ids=ids,
        baseline_prior=baseline_prior,
    )

    if plan.mode != STATE.INCREMENTAL_REPLAY:
        full = full_replay()
        result = full.get("result")
        records = full.get("records")
        counters = full.get("counters")
        if not isinstance(result, Mapping):
            raise RuntimeError("FULL_REPLAY_RESULT_REQUIRED")
        if not isinstance(records, list):
            raise RuntimeError("FULL_REPLAY_RECORDS_REQUIRED")
        checkpoint_out = STATE.checkpoint_from_records(
            identity=identity,
            records=records,
            baseline_prior=baseline_prior,
            observed_at=observed_at,
        )
        return OwnerResult(
            mode="FULL_REPLAY_FALLBACK",
            fallback_reason=plan.fallback_reason,
            result=dict(result),
            checkpoint=checkpoint_out,
            counters=dict(counters) if isinstance(counters, Mapping) else {},
        )

    try:
        outcome = REPLAY.replay_incremental_tail(
            live=live,
            target_root=target_root,
            observed_at=observed_at,
            cutover=cutover,
            max_candidate_age_minutes=max_candidate_age_minutes,
            acceptance_window_minutes=acceptance_window_minutes,
            horizon_hours=horizon_hours,
            client=client,
            config=config,
            symbol=symbol,
            observation=observation,
            lineage_id=lineage_id,
            detections=detections,
            frames=frames,
            plan=plan,
        )
        if not isinstance(checkpoint, Mapping):
            raise RuntimeError("INCREMENTAL_CHECKPOINT_REQUIRED")
        checkpoint_out = REPLAY.advance_checkpoint(
            checkpoint=checkpoint,
            identity=identity,
            outcome=outcome,
            observed_at=observed_at,
        )
        counters = dict(outcome.counters)
        counters.update(
            {
                "owner_mode": "INCREMENTAL_REPLAY",
                "fallback_reason": None,
                "finalized_generation_skipped": plan.finalized_generation_skipped,
                "pending_generation_rechecked": plan.pending_generation_rechecked,
                "new_generation_count": plan.new_generation_count,
            }
        )
        return OwnerResult(
            mode="INCREMENTAL_REPLAY",
            fallback_reason=None,
            result=dict(outcome.result),
            checkpoint=checkpoint_out,
            counters=counters,
        )
    except Exception as exc:
        full = full_replay()
        result = full.get("result")
        records = full.get("records")
        counters = full.get("counters")
        if not isinstance(result, Mapping):
            raise RuntimeError("FULL_REPLAY_RESULT_REQUIRED_AFTER_INCREMENTAL_ERROR") from exc
        if not isinstance(records, list):
            raise RuntimeError("FULL_REPLAY_RECORDS_REQUIRED_AFTER_INCREMENTAL_ERROR") from exc
        checkpoint_out = STATE.checkpoint_from_records(
            identity=identity,
            records=records,
            baseline_prior=baseline_prior,
            observed_at=observed_at,
        )
        counter_out = dict(counters) if isinstance(counters, Mapping) else {}
        counter_out["incremental_error"] = f"{type(exc).__name__}:{exc}"
        return OwnerResult(
            mode="FULL_REPLAY_FALLBACK",
            fallback_reason=f"INCREMENTAL_EXCEPTION:{type(exc).__name__}",
            result=dict(result),
            checkpoint=checkpoint_out,
            counters=counter_out,
        )
