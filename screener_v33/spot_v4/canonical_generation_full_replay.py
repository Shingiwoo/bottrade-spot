from __future__ import annotations

"""Independent canonical per-symbol full replay for Phase-D fallback proof.

This module intentionally mirrors the generation loop owned by
``spot_v4_live_rearm_shadow_v1.py`` instead of calling the Phase-D incremental
replay core.  It exists so a future bounded paper-owner canary can fail closed
to an independently trustworthy full replay when checkpoint state is missing,
invalid, or an incremental exception occurs.

It does not write paper state, freeze snapshots, settle outcomes, send Telegram,
or create orders.  The caller owns those side effects.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping

from screener_v33.spot_v4 import incremental_generation_state as STATE

MODEL = "SPOT_V4_CANONICAL_GENERATION_FULL_REPLAY_FALLBACK_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "PURE_PER_SYMBOL_CANONICAL_REPLAY"
PRODUCTION_INSTALLED = False
LIVE_OWNER = False


def amap(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _decision_mapping(value: Any) -> Mapping[str, Any]:
    if hasattr(value, "as_dict") and callable(value.as_dict):
        payload = value.as_dict()
        return payload if isinstance(payload, Mapping) else {}
    return value if isinstance(value, Mapping) else {}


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
        "symbol": str(symbol).upper(),
        "state": state,
        "generation_id": generation_id,
        "trigger_at": str(trigger_at) if trigger_at is not None else None,
        "blockers": [str(item) for item in blockers],
    }
    if isinstance(feed, Mapping):
        for key in ("entry_reference", "invalid_below", "tp1"):
            row[key] = feed.get(key)
    return row


def _result_projection(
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


@dataclass
class CanonicalReplayResult:
    result: Mapping[str, Any]
    records: list[dict[str, Any]]
    counters: Mapping[str, int]

    def as_dict(self) -> dict[str, Any]:
        return {
            "result": dict(self.result),
            "records": [dict(row) for row in self.records],
            "counters": dict(self.counters),
        }


def status_payload() -> dict[str, Any]:
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "production_installed": PRODUCTION_INSTALLED,
        "live_owner": LIVE_OWNER,
        "independent_from_phase_d_incremental_replay": True,
        "paper_state_written": False,
        "telegram_called": False,
        "settlement_called": False,
        "live_order_called": False,
        "strategy_qualification_changed": False,
        "risk_policy_changed": False,
        "room_policy_changed": False,
        "smc_policy_changed": False,
        "anti_chase_policy_changed": False,
        "freshness_policy_changed": False,
    }


def replay_symbol(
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
    baseline_prior: Mapping[str, Any],
) -> Mapping[str, Any]:
    """Run the untouched canonical generation semantics for one symbol.

    The loop intentionally follows the live owner order:
    detection -> persistent acceptance -> materialization -> evaluate_generation
    -> generation rearm -> freshness -> first fresh qualified READY break.
    """
    symbol = str(symbol).upper()
    prior = dict(baseline_prior)
    latest_stage: dict[str, Any] | None = None
    latest_feed: dict[str, Any] | None = None
    last_strategy_ready = False
    last_qualified = False
    last_rearm_state: str | None = None
    last_accepted_at: Any = None
    last_generation_id: str | None = None
    last_plan_snapshot_id: str | None = None
    records: list[dict[str, Any]] = []

    counters = {
        "detected_generation_count": len(detections),
        "persistent_acceptance_call_count": 0,
        "generation_materialization_count": 0,
        "evaluated_generation_count": 0,
    }

    continuation_acceptance_proxy = live.REPLAY.v1._load_v4_contracts(target_root)[0]

    for index, original_raw in enumerate(detections):
        original = dict(original_raw)
        trigger_at = live.ts(original.get("trigger_at"))
        if trigger_at is None or trigger_at < cutover:
            continue
        next_at = (
            live.ts(detections[index + 1].get("trigger_at"))
            if index + 1 < len(detections)
            else None
        )
        detection_id = STATE.detection_fingerprint(
            lineage_id=lineage_id,
            generation=original,
        )
        prior_before = dict(prior)

        raw_generation_id = live.stable_generation_id(
            lineage_id=lineage_id,
            trigger_at=trigger_at,
            event="STRUCTURE_TRIGGER",
            breakout_level=original.get("breakout_level"),
            structural_pivot=amap(original.get("higher_low")).get("price"),
        )

        counters["persistent_acceptance_call_count"] += 1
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
            prior = {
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
            result_after = _result_projection(
                latest_stage=latest_stage,
                latest_feed=None,
                prior_after=prior,
                strategy_ready=False,
                qualified=False,
                rearm_state=last_rearm_state,
                accepted_at=None,
                generation_id=last_generation_id,
                plan_snapshot_id=None,
            )
            records.append({
                "generation_id": detection_id,
                "prior_before": prior_before,
                "prior_after": dict(prior),
                "latest_stage": dict(latest_stage),
                "result_after": result_after,
                "finalizable": False,
            })
            continue

        counters["generation_materialization_count"] += 1
        accepted_generation = live.REPLAY.v1._generation_at_acceptance(
            original,
            acceptance,
            frames.get("5m"),
            frames.get("15m"),
            config=config,
        )
        accepted_generation["generation_number"] = index + 1

        counters["evaluated_generation_count"] += 1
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
        decision_obj = live.evaluate_fresh_generation_rearm(prior, current)
        decision = _decision_mapping(decision_obj)
        decision_state = str(decision.get("state") or "")
        blockers = list(decision.get("blockers") or [])
        strategy_ready = bool(evaluated.get("strategy_ready_executable_shadow"))
        qualified = bool(strategy_ready and decision.get("qualified"))
        accepted_at = acceptance.get("accepted_at") or evaluated.get("trigger_at")
        plan = amap(evaluated.get("research_plan"))
        selected = amap(amap(evaluated.get("execution_support")).get("selected"))
        plan_id = live.stable_plan_snapshot_id(
            generation_id=generation_id,
            entry=evaluated.get("entry_reference"),
            invalid=plan.get("invalid_below") or selected.get("invalid_below"),
            tp1=plan.get("tp1"),
            support_source=selected.get("source"),
        )

        if qualified:
            feed = live._generation_feed_record(
                symbol=symbol,
                generation_id=generation_id,
                plan_snapshot_id=plan_id,
                accepted_at=accepted_at,
                evaluated=evaluated,
                decision=dict(decision),
                observation=observation,
            )
            if live.candidate_is_fresh(
                accepted_at,
                observed_at,
                max_candidate_age_minutes,
            ):
                latest_feed = dict(feed)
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

        prior = {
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

        result_after = _result_projection(
            latest_stage=latest_stage,
            latest_feed=latest_feed,
            prior_after=prior,
            strategy_ready=strategy_ready,
            qualified=qualified,
            rearm_state=decision_state,
            accepted_at=accepted_at,
            generation_id=generation_id,
            plan_snapshot_id=plan_id,
        )
        records.append({
            "generation_id": detection_id,
            "prior_before": prior_before,
            "prior_after": dict(prior),
            "latest_stage": dict(latest_stage),
            "result_after": result_after,
            "finalizable": True,
        })

        if qualified and latest_feed is not None:
            break

    result = _result_projection(
        latest_stage=latest_stage,
        latest_feed=latest_feed,
        prior_after=prior,
        strategy_ready=last_strategy_ready,
        qualified=last_qualified,
        rearm_state=last_rearm_state,
        accepted_at=last_accepted_at,
        generation_id=last_generation_id,
        plan_snapshot_id=last_plan_snapshot_id,
    )
    return CanonicalReplayResult(
        result=result,
        records=records,
        counters=counters,
    ).as_dict()
