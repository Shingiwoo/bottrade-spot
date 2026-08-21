from __future__ import annotations

"""Shared incremental generation replay core for SPOT V4 Phase D.

This module is not installed into the active runtime by itself.  It exists to
make the Phase-D owner candidate use the same point-in-time semantics as the
validated Phase-C shadow while explicitly revalidating time-dependent
freshness before a checkpointed qualified terminal is reused.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
import time
from typing import Any, Iterable, Mapping, Optional

from screener_v33.spot_v4 import incremental_generation_state as STATE

MODEL = "SPOT_V4_INCREMENTAL_GENERATION_REPLAY_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "PAPER_OWNER_CANDIDATE_NOT_INSTALLED"


def amap(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def ts(value: Any) -> Optional[datetime]:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        stamp = value
    else:
        try:
            stamp = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
        except ValueError:
            return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC)


def _stage(
    *,
    symbol: str,
    state: str,
    generation_id: str,
    trigger_at: Any,
    blockers: Iterable[Any],
    feed: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    row = {
        "symbol": symbol,
        "state": state,
        "generation_id": generation_id,
        "trigger_at": str(trigger_at) if trigger_at is not None else None,
        "blockers": [str(item) for item in blockers],
    }
    if isinstance(feed, Mapping):
        for key in ("entry_reference", "invalid_below", "tp1"):
            row[key] = feed.get(key)
    return row


def result_projection(
    *,
    latest_stage: Mapping[str, Any] | None,
    latest_feed: Mapping[str, Any] | None,
    prior_after: Mapping[str, Any],
    strategy_ready: bool,
    qualified: bool,
    rearm_state: str | None,
    accepted_at: Any,
    generation_id: str | None,
    plan_snapshot_id: str | None,
) -> dict[str, Any]:
    return {
        "latest_stage": dict(latest_stage) if isinstance(latest_stage, Mapping) else None,
        "latest_feed": dict(latest_feed) if isinstance(latest_feed, Mapping) else None,
        "prior_after": STATE.canonical_prior(prior_after),
        "strategy_ready": bool(strategy_ready),
        "qualified": bool(qualified),
        "rearm_state": rearm_state,
        "accepted_at": str(accepted_at) if accepted_at is not None else None,
        "generation_id": generation_id,
        "plan_snapshot_id": plan_snapshot_id,
    }


def decision_mapping(value: Any) -> Mapping[str, Any]:
    if hasattr(value, "as_dict") and callable(value.as_dict):
        payload = value.as_dict()
        return payload if isinstance(payload, Mapping) else {}
    return value if isinstance(value, Mapping) else {}


@dataclass
class ReplayCounters:
    detected_generation_count: int = 0
    finalized_generation_skipped: int = 0
    pending_generation_rechecked: int = 0
    new_generation_count: int = 0
    evaluated_generation_count: int = 0
    persistent_acceptance_call_count: int = 0
    generation_materialization_count: int = 0
    elapsed_ms: int = 0
    freshness_seed_short_circuit_count: int = 0
    freshness_seed_expired_count: int = 0

    def as_dict(self) -> dict[str, int]:
        return {
            "detected_generation_count": self.detected_generation_count,
            "finalized_generation_skipped": self.finalized_generation_skipped,
            "pending_generation_rechecked": self.pending_generation_rechecked,
            "new_generation_count": self.new_generation_count,
            "evaluated_generation_count": self.evaluated_generation_count,
            "persistent_acceptance_call_count": self.persistent_acceptance_call_count,
            "generation_materialization_count": self.generation_materialization_count,
            "elapsed_ms": self.elapsed_ms,
            "freshness_seed_short_circuit_count": self.freshness_seed_short_circuit_count,
            "freshness_seed_expired_count": self.freshness_seed_expired_count,
        }


@dataclass
class ReplayOutcome:
    result: Mapping[str, Any]
    records: list[dict[str, Any]]
    counters: Mapping[str, int]
    terminal_short_circuit: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "result": dict(self.result),
            "records": [dict(row) for row in self.records],
            "counters": dict(self.counters),
            "terminal_short_circuit": bool(self.terminal_short_circuit),
        }


def normalize_terminal_seed(
    *,
    live: Any,
    symbol: str,
    result_seed: Mapping[str, Any] | None,
    observed_at: datetime,
    max_candidate_age_minutes: float,
) -> tuple[dict[str, Any], bool, bool]:
    """Revalidate wall-clock freshness for a checkpointed qualified terminal.

    A full owner replay breaks at an already-qualified generation only while its
    accepted_at remains fresh for the current cycle.  A checkpoint therefore
    cannot treat an old READY projection as timeless.  If the seed is still
    fresh, it is terminal for this cycle.  If it expired, the seed is converted
    to the exact stale presentation and later detections may be evaluated.

    Returns: (normalized_seed, terminal_short_circuit, seed_expired).
    """
    seed = (
        STATE.parity_projection(result_seed)
        if isinstance(result_seed, Mapping)
        else {key: None for key in STATE.PARITY_KEYS}
    )
    qualified = bool(seed.get("qualified"))
    if not qualified:
        return seed, False, False

    accepted_at = seed.get("accepted_at")
    fresh = bool(
        live.candidate_is_fresh(
            accepted_at,
            observed_at,
            max(1.0, float(max_candidate_age_minutes)),
        )
    )
    if fresh:
        return seed, True, False

    generation_id = str(seed.get("generation_id") or "")
    stale_stage = _stage(
        symbol=symbol,
        state="V4_READY_STALE_NOT_FROZEN",
        generation_id=generation_id,
        trigger_at=accepted_at,
        blockers=["FORWARD_FREEZE_FRESHNESS_EXCEEDED"],
    )
    seed["latest_stage"] = stale_stage
    seed["latest_feed"] = None
    return seed, False, True


def replay_incremental_tail(
    *,
    live: Any,
    target_root: Path,
    observed_at: datetime,
    cutover: datetime,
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
    plan: STATE.IncrementalPlan,
) -> ReplayOutcome:
    if plan.mode != STATE.INCREMENTAL_REPLAY:
        raise ValueError("INCREMENTAL_PLAN_REQUIRED")

    started = time.monotonic()
    counters = ReplayCounters(
        detected_generation_count=len(detections),
        finalized_generation_skipped=plan.finalized_generation_skipped,
        pending_generation_rechecked=plan.pending_generation_rechecked,
        new_generation_count=plan.new_generation_count,
    )
    current_prior = dict(plan.prior)
    seed, terminal_short_circuit, seed_expired = normalize_terminal_seed(
        live=live,
        symbol=symbol,
        result_seed=plan.terminal_projection,
        observed_at=observed_at,
        max_candidate_age_minutes=max_candidate_age_minutes,
    )
    if terminal_short_circuit:
        counters.freshness_seed_short_circuit_count = 1
    if seed_expired:
        counters.freshness_seed_expired_count = 1

    latest_stage = dict(seed.get("latest_stage")) if isinstance(seed.get("latest_stage"), Mapping) else None
    latest_feed = dict(seed.get("latest_feed")) if isinstance(seed.get("latest_feed"), Mapping) else None
    last_strategy_ready = bool(seed.get("strategy_ready"))
    last_qualified = bool(seed.get("qualified"))
    last_rearm_state = str(seed.get("rearm_state")) if seed.get("rearm_state") is not None else None
    last_accepted_at = seed.get("accepted_at")
    last_generation_id = str(seed.get("generation_id")) if seed.get("generation_id") is not None else None
    last_plan_snapshot_id = str(seed.get("plan_snapshot_id")) if seed.get("plan_snapshot_id") is not None else None
    records: list[dict[str, Any]] = []

    if terminal_short_circuit:
        counters.elapsed_ms = int((time.monotonic() - started) * 1000)
        return ReplayOutcome(
            result=result_projection(
                latest_stage=latest_stage,
                latest_feed=latest_feed,
                prior_after=current_prior,
                strategy_ready=last_strategy_ready,
                qualified=last_qualified,
                rearm_state=last_rearm_state,
                accepted_at=last_accepted_at,
                generation_id=last_generation_id,
                plan_snapshot_id=last_plan_snapshot_id,
            ),
            records=records,
            counters=counters.as_dict(),
            terminal_short_circuit=True,
        )

    continuation_acceptance_proxy = live.REPLAY.v1._load_v4_contracts(target_root)[0]

    for index in range(plan.start_index, len(detections)):
        original = dict(detections[index])
        trigger_at = ts(original.get("trigger_at"))
        if trigger_at is None or trigger_at < cutover:
            continue
        next_at = ts(detections[index + 1].get("trigger_at")) if index + 1 < len(detections) else None
        detection_id = STATE.detection_fingerprint(lineage_id=lineage_id, generation=original)
        prior_before = dict(current_prior)
        raw_generation_id = live.stable_generation_id(
            lineage_id=lineage_id,
            trigger_at=trigger_at,
            event="STRUCTURE_TRIGGER",
            breakout_level=original.get("breakout_level"),
            structural_pivot=amap(original.get("higher_low")).get("price"),
        )
        counters.persistent_acceptance_call_count += 1
        acceptance = live.REPLAY.v1.find_persistent_acceptance(
            frames.get("5m"),
            frames.get("15m"),
            trigger_at=trigger_at,
            next_generation_at=next_at,
            higher_low_evidence=amap(original.get("higher_low")),
            acceptance_window_minutes=max(20, int(acceptance_window_minutes)),
            continuation_acceptance_proxy=continuation_acceptance_proxy,
        )

        if acceptance is None:
            latest_feed = None
            latest_stage = _stage(
                symbol=symbol,
                state="V4_WATCH",
                generation_id=raw_generation_id,
                trigger_at=trigger_at.isoformat(),
                blockers=["PERSISTENT_ACCEPTANCE_NOT_YET_CONFIRMED"],
            )
            current_prior = {
                "generation_id": raw_generation_id,
                "state": "WAIT_ACCEPTANCE",
                "observed_at": trigger_at.isoformat(),
                "blockers": ["PERSISTENT_ACCEPTANCE_NOT_FOUND"],
            }
            last_strategy_ready = False
            last_qualified = False
            last_rearm_state = "WAIT_ACCEPTANCE"
            last_accepted_at = None
            last_generation_id = raw_generation_id
            last_plan_snapshot_id = None
            result_after = result_projection(
                latest_stage=latest_stage,
                latest_feed=None,
                prior_after=current_prior,
                strategy_ready=False,
                qualified=False,
                rearm_state=last_rearm_state,
                accepted_at=None,
                generation_id=last_generation_id,
                plan_snapshot_id=None,
            )
            records.append(
                {
                    "generation_id": detection_id,
                    "prior_before": prior_before,
                    "prior_after": dict(current_prior),
                    "latest_stage": dict(latest_stage),
                    "result_after": result_after,
                    "finalizable": next_at is not None,
                }
            )
            continue

        counters.generation_materialization_count += 1
        accepted_generation = live.REPLAY.v1._generation_at_acceptance(
            original,
            acceptance,
            frames.get("5m"),
            frames.get("15m"),
            config=config,
        )
        accepted_generation["generation_number"] = index + 1
        counters.evaluated_generation_count += 1
        evaluated = live.REPLAY.r4.evaluate_generation(
            baseline={"symbol": symbol},
            generation=accepted_generation,
            full_frames=frames,
            client=client,
            config=config,
            calc_atr=live.calc_atr,
            calc_ema_stack=live.calc_ema_stack,
            detect_hhll=live.detect_hhll,
            extract_smc_confluence=live.extract_smc_confluence,
            extract_support_resistance=live.extract_support_resistance,
            replay_horizon_hours=max(1.0, float(horizon_hours)),
        )
        generation_id = live.stable_generation_id(
            lineage_id=lineage_id,
            trigger_at=evaluated.get("trigger_at"),
            event="CONTINUATION_ACCEPTANCE",
            breakout_level=evaluated.get("breakout_level"),
            structural_pivot=amap(evaluated.get("higher_low")).get("price"),
        )
        current = live.REPLAY.build_rearm_current(
            evaluated,
            generation_id=generation_id,
            acceptance=acceptance,
        )
        decision_obj = live.evaluate_fresh_generation_rearm(current_prior, current)
        decision = decision_mapping(decision_obj)
        strategy_ready = bool(evaluated.get("strategy_ready_executable_shadow"))
        qualified = bool(strategy_ready and decision.get("qualified"))
        accepted_at = acceptance.get("accepted_at") or evaluated.get("trigger_at")
        plan_payload = amap(evaluated.get("research_plan"))
        selected = amap(amap(evaluated.get("execution_support")).get("selected"))
        plan_id = live.stable_plan_snapshot_id(
            generation_id=generation_id,
            entry=evaluated.get("entry_reference"),
            invalid=plan_payload.get("invalid_below") or selected.get("invalid_below"),
            tp1=plan_payload.get("tp1"),
            support_source=selected.get("source"),
        )
        decision_state = str(decision.get("state") or "")
        blockers = list(decision.get("blockers") or [])

        if qualified:
            fresh = live.candidate_is_fresh(
                accepted_at,
                observed_at,
                max(1.0, float(max_candidate_age_minutes)),
            )
            if fresh:
                latest_feed = live._generation_feed_record(
                    symbol=symbol,
                    generation_id=generation_id,
                    plan_snapshot_id=plan_id,
                    accepted_at=accepted_at,
                    evaluated=evaluated,
                    decision=dict(decision),
                    observation=observation,
                )
                latest_stage = _stage(
                    symbol=symbol,
                    state="V4_SHADOW_READY",
                    generation_id=generation_id,
                    trigger_at=accepted_at,
                    blockers=[],
                    feed=latest_feed,
                )
            else:
                latest_feed = None
                latest_stage = _stage(
                    symbol=symbol,
                    state="V4_READY_STALE_NOT_FROZEN",
                    generation_id=generation_id,
                    trigger_at=accepted_at,
                    blockers=["FORWARD_FREEZE_FRESHNESS_EXCEEDED"],
                )
        elif decision_state == live.V4_ARMED_SHADOW:
            latest_feed = None
            latest_stage = _stage(
                symbol=symbol,
                state="V4_ARMED",
                generation_id=generation_id,
                trigger_at=accepted_at,
                blockers=blockers,
            )
        else:
            latest_feed = None
            latest_stage = _stage(
                symbol=symbol,
                state="V4_BLOCKED_CURRENT_GENERATION",
                generation_id=generation_id,
                trigger_at=accepted_at,
                blockers=blockers,
            )

        current_prior = {
            "generation_id": generation_id,
            "state": decision_state,
            "observed_at": accepted_at,
            "blockers": blockers,
        }
        last_strategy_ready = strategy_ready
        last_qualified = qualified
        last_rearm_state = decision_state
        last_accepted_at = accepted_at
        last_generation_id = generation_id
        last_plan_snapshot_id = plan_id
        result_after = result_projection(
            latest_stage=latest_stage,
            latest_feed=latest_feed,
            prior_after=current_prior,
            strategy_ready=last_strategy_ready,
            qualified=last_qualified,
            rearm_state=last_rearm_state,
            accepted_at=last_accepted_at,
            generation_id=last_generation_id,
            plan_snapshot_id=last_plan_snapshot_id,
        )
        records.append(
            {
                "generation_id": detection_id,
                "prior_before": prior_before,
                "prior_after": dict(current_prior),
                "latest_stage": dict(latest_stage),
                "result_after": result_after,
                "finalizable": True,
            }
        )
        if qualified and live.candidate_is_fresh(
            accepted_at,
            observed_at,
            max(1.0, float(max_candidate_age_minutes)),
        ):
            break

    counters.elapsed_ms = int((time.monotonic() - started) * 1000)
    result = result_projection(
        latest_stage=latest_stage,
        latest_feed=latest_feed,
        prior_after=current_prior,
        strategy_ready=last_strategy_ready,
        qualified=last_qualified,
        rearm_state=last_rearm_state,
        accepted_at=last_accepted_at,
        generation_id=last_generation_id,
        plan_snapshot_id=last_plan_snapshot_id,
    )
    return ReplayOutcome(
        result=result,
        records=records,
        counters=counters.as_dict(),
        terminal_short_circuit=False,
    )


def advance_checkpoint(
    *,
    checkpoint: Mapping[str, Any],
    identity: Mapping[str, Any],
    outcome: ReplayOutcome,
    observed_at: Any,
) -> dict[str, Any]:
    """Advance a validated checkpoint with records produced by incremental tail."""
    valid, reason = STATE.validate_checkpoint(checkpoint, identity)
    if not valid:
        raise ValueError(f"CHECKPOINT_NOT_VALID_FOR_ADVANCE:{reason}")

    finalized = [str(item) for item in checkpoint.get("finalized_generation_ids") or []]
    prior = STATE.canonical_prior(checkpoint.get("prior_after") or {})
    terminal = checkpoint.get("terminal_projection")
    terminal_projection = (
        STATE.parity_projection(terminal)
        if isinstance(terminal, Mapping)
        else None
    )
    latest_stage = checkpoint.get("latest_stage")
    latest_stage = dict(latest_stage) if isinstance(latest_stage, Mapping) else None
    pending = str(checkpoint.get("pending_tail_generation_id") or "") or None

    records = [dict(row) for row in outcome.records if isinstance(row, Mapping)]
    if outcome.terminal_short_circuit and records:
        raise ValueError("TERMINAL_SHORT_CIRCUIT_WITH_RECORDS")

    for index, row in enumerate(records):
        generation_id = str(row.get("generation_id") or "")
        if not generation_id:
            raise ValueError("RECORD_GENERATION_ID_REQUIRED")
        finalizable = bool(row.get("finalizable"))
        if finalizable:
            if generation_id in finalized:
                raise ValueError("FINALIZED_GENERATION_DUPLICATED")
            prior_after = row.get("prior_after")
            result_after = row.get("result_after")
            if not isinstance(prior_after, Mapping):
                raise ValueError("FINALIZED_PRIOR_AFTER_REQUIRED")
            if not isinstance(result_after, Mapping):
                raise ValueError("FINALIZED_RESULT_AFTER_REQUIRED")
            finalized.append(generation_id)
            prior = STATE.canonical_prior(prior_after)
            terminal_projection = STATE.parity_projection(result_after)
            stage = terminal_projection.get("latest_stage")
            latest_stage = dict(stage) if isinstance(stage, Mapping) else None
            pending = None
            continue

        if index != len(records) - 1:
            raise ValueError("NON_FINALIZABLE_GENERATION_MUST_BE_TAIL")
        prior_before = row.get("prior_before")
        if not isinstance(prior_before, Mapping):
            raise ValueError("PENDING_PRIOR_BEFORE_REQUIRED")
        pending = generation_id
        prior = STATE.canonical_prior(prior_before)

    return STATE.build_checkpoint(
        identity=identity,
        finalized_generation_ids=finalized,
        prior_after=prior,
        latest_stage=latest_stage,
        terminal_projection=terminal_projection,
        pending_tail_generation_id=pending,
        observed_at=observed_at,
    )
