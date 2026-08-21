#!/usr/bin/env python3
from __future__ import annotations

"""Bounded real-data parity runner for SPOT V4 incremental generation replay.

Phase B is research-only. It selects a small causal symbol cohort, fetches market
frames once through a later cut, creates an earlier-cut checkpoint from full
replay, resumes from that checkpoint at the later cut, and compares the exact
full-vs-incremental qualification projection.

It never writes active RC1.1 runtime state and never becomes the live owner.
"""

import argparse
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
import importlib.util
import json
import math
from pathlib import Path
import sys
import time
from typing import Any, Iterable, Mapping, Optional

MODEL = "SPOT_V4_INCREMENTAL_GENERATION_PARITY_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "RESEARCH_SHADOW_ONLY"
PARITY_TARGET = 1.0
DEFAULT_MAX_SYMBOLS = 6
DEFAULT_EARLIER_LAG_MINUTES = 30
DEFAULT_LOOKBACK_HOURS = 8.0
DEFAULT_ACCEPTANCE_WINDOW_MINUTES = 180
DEFAULT_MAX_GENERATIONS = 12

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screener_v33.spot_v4 import incremental_generation_state as STATE  # noqa: E402


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"DEPENDENCY_LOAD_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


RC11 = _load(
    SCRIPTS / "spot_v4_paper_rearm_rc1_1.py",
    "spot_v4_incremental_parity_rc11_dep",
)


def amap(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def fnum(value: Any) -> Optional[float]:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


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


def atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.tmp")
    temp.write_text(
        json.dumps(dict(payload), ensure_ascii=False, sort_keys=True, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    temp.replace(path)


def _slice_frame(frame: Any, at: datetime):
    import pandas as pd

    if frame is None or getattr(frame, "empty", True):
        return pd.DataFrame()
    column = "close_time" if "close_time" in frame.columns else "open_time"
    stamp = pd.Timestamp(at)
    if stamp.tzinfo is None:
        stamp = stamp.tz_localize("UTC")
    else:
        stamp = stamp.tz_convert("UTC")
    closed = pd.to_datetime(frame[column], utc=True) <= stamp
    return frame.loc[closed].copy().sort_values(column).reset_index(drop=True)


def slice_frames(frames: Mapping[str, Any], at: datetime) -> dict[str, Any]:
    return {str(key): _slice_frame(value, at) for key, value in frames.items()}


def select_causal_symbols(
    observations: Mapping[str, Mapping[str, Any]],
    *,
    cutover: datetime,
    earlier_at: datetime,
    lookback_hours: float,
    max_symbols: int,
) -> list[dict[str, Any]]:
    """Select by immutable first-discovery time only; no forward return/rank labels."""
    lower = max(cutover, earlier_at - timedelta(hours=max(1.0, float(lookback_hours))))
    rows: list[dict[str, Any]] = []
    for symbol, raw in observations.items():
        if not isinstance(raw, Mapping):
            continue
        discovered = ts(raw.get("first_discovered_at"))
        if discovered is None or discovered < lower or discovered > earlier_at:
            continue
        rows.append(
            {
                "symbol": str(symbol).upper(),
                "observation": dict(raw),
                "scan_anchor_at": max(cutover, discovered),
                "first_discovered_at": discovered,
            }
        )
    rows.sort(key=lambda row: (row["first_discovered_at"], row["symbol"]), reverse=True)
    return rows[: max(1, int(max_symbols))]


def baseline_prior(symbol: str, start_at: datetime, live: Any) -> dict[str, Any]:
    return {
        "generation_id": live.stable_id("V4-LIVE-BASE", symbol, start_at.isoformat()),
        "state": "BLOCKED_BASELINE_FOR_FRESH_GENERATION",
        "blocked_at": start_at.isoformat(),
        "blockers": [],
    }


@dataclass
class ReplayCounters:
    detected_generation_count: int = 0
    finalized_generation_skipped: int = 0
    pending_generation_rechecked: int = 0
    new_generation_count: int = 0
    evaluated_generation_count: int = 0
    persistent_acceptance_call_count: int = 0
    generation_materialization_count: int = 0

    def as_dict(self) -> dict[str, int]:
        return {
            "detected_generation_count": self.detected_generation_count,
            "finalized_generation_skipped": self.finalized_generation_skipped,
            "pending_generation_rechecked": self.pending_generation_rechecked,
            "new_generation_count": self.new_generation_count,
            "evaluated_generation_count": self.evaluated_generation_count,
            "persistent_acceptance_call_count": self.persistent_acceptance_call_count,
            "generation_materialization_count": self.generation_materialization_count,
        }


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


def replay_sequence(
    *,
    live: Any,
    symbol: str,
    observation: Mapping[str, Any],
    lineage_id: str,
    detections: list[Mapping[str, Any]],
    frames: Mapping[str, Any],
    config: Mapping[str, Any],
    client: Any,
    start_index: int,
    prior: Mapping[str, Any],
    result_seed: Mapping[str, Any] | None,
    target_root: Path,
    acceptance_window_minutes: int,
    horizon_hours: float,
    skipped_count: int = 0,
    pending_rechecked: int = 0,
    new_count: int | None = None,
) -> dict[str, Any]:
    current_prior = dict(prior)
    seed = STATE.parity_projection(result_seed) if isinstance(result_seed, Mapping) else {
        key: None for key in STATE.PARITY_KEYS
    }
    latest_stage = (
        dict(seed.get("latest_stage"))
        if isinstance(seed.get("latest_stage"), Mapping)
        else None
    )
    latest_feed = (
        dict(seed.get("latest_feed"))
        if isinstance(seed.get("latest_feed"), Mapping)
        else None
    )
    records: list[dict[str, Any]] = []
    counters = ReplayCounters(
        detected_generation_count=len(detections),
        finalized_generation_skipped=max(0, int(skipped_count)),
        pending_generation_rechecked=max(0, int(pending_rechecked)),
        new_generation_count=(
            max(0, len(detections) - start_index)
            if new_count is None
            else max(0, int(new_count))
        ),
    )

    last_strategy_ready = bool(seed.get("strategy_ready"))
    last_qualified = bool(seed.get("qualified"))
    last_rearm_state = (
        str(seed.get("rearm_state"))
        if seed.get("rearm_state") is not None
        else None
    )
    last_accepted_at = seed.get("accepted_at")
    last_generation_id = (
        str(seed.get("generation_id"))
        if seed.get("generation_id") is not None
        else None
    )
    last_plan_snapshot_id = (
        str(seed.get("plan_snapshot_id"))
        if seed.get("plan_snapshot_id") is not None
        else None
    )

    continuation_acceptance_proxy = live.REPLAY.v1._load_v4_contracts(target_root)[0]

    if last_qualified:
        result = _result_projection(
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
        return {
            "result": result,
            "records": records,
            "counters": counters.as_dict(),
        }

    for index in range(start_index, len(detections)):
        original = dict(detections[index])
        trigger_at = ts(original.get("trigger_at"))
        if trigger_at is None:
            continue
        next_at = (
            ts(detections[index + 1].get("trigger_at"))
            if index + 1 < len(detections)
            else None
        )
        detection_id = STATE.detection_fingerprint(
            lineage_id=lineage_id,
            generation=original,
        )
        prior_before = dict(current_prior)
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
            latest_stage = _stage(
                symbol=symbol,
                state="V4_WATCH",
                generation_id=detection_id,
                trigger_at=trigger_at.isoformat(),
                blockers=["PERSISTENT_ACCEPTANCE_NOT_YET_CONFIRMED"],
            )
            latest_feed = None
            current_prior = {
                "generation_id": detection_id,
                "state": "WAIT_ACCEPTANCE",
                "observed_at": trigger_at.isoformat(),
                "blockers": ["PERSISTENT_ACCEPTANCE_NOT_FOUND"],
            }
            last_strategy_ready = False
            last_qualified = False
            last_rearm_state = "WAIT_ACCEPTANCE"
            last_accepted_at = None
            last_generation_id = detection_id
            last_plan_snapshot_id = None
            result_after = _result_projection(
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
        decision = decision_obj.as_dict()
        strategy_ready = bool(evaluated.get("strategy_ready_executable_shadow"))
        qualified = bool(strategy_ready and decision_obj.qualified)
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
            latest_feed = live._generation_feed_record(
                symbol=symbol,
                generation_id=generation_id,
                plan_snapshot_id=plan_id,
                accepted_at=accepted_at,
                evaluated=evaluated,
                decision=decision,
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
        elif decision_obj.state == live.V4_ARMED_SHADOW:
            latest_feed = None
            latest_stage = _stage(
                symbol=symbol,
                state="V4_ARMED",
                generation_id=generation_id,
                trigger_at=accepted_at,
                blockers=decision_obj.blockers,
            )
        else:
            latest_feed = None
            latest_stage = _stage(
                symbol=symbol,
                state="V4_BLOCKED_CURRENT_GENERATION",
                generation_id=generation_id,
                trigger_at=accepted_at,
                blockers=decision_obj.blockers,
            )

        current_prior = {
            "generation_id": generation_id,
            "state": decision_obj.state,
            "observed_at": accepted_at,
            "blockers": list(decision_obj.blockers),
        }
        last_strategy_ready = strategy_ready
        last_qualified = qualified
        last_rearm_state = decision_obj.state
        last_accepted_at = accepted_at
        last_generation_id = generation_id
        last_plan_snapshot_id = plan_id
        result_after = _result_projection(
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
        if qualified:
            break

    result = _result_projection(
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
    return {
        "result": result,
        "records": records,
        "counters": counters.as_dict(),
    }


def _detect(live: Any, frames: Mapping[str, Any], start_at: datetime, config: Mapping[str, Any]) -> list[dict[str, Any]]:
    detections = live.REPLAY.r2.detect_generation_triggers_full_horizon(
        frames.get("5m"),
        frames.get("15m"),
        start_at=start_at,
        config=config,
        max_generations=DEFAULT_MAX_GENERATIONS,
    )
    return [dict(row) for row in detections if isinstance(row, Mapping)]


def _ids(lineage_id: str, detections: list[Mapping[str, Any]]) -> list[str]:
    return [
        STATE.detection_fingerprint(lineage_id=lineage_id, generation=row)
        for row in detections
    ]


def build_report(
    *,
    git_root: Path,
    runtime_root: Path,
    later_at: datetime,
    earlier_lag_minutes: int,
    lookback_hours: float,
    max_symbols: int,
    acceptance_window_minutes: int,
    horizon_hours: float,
) -> dict[str, Any]:
    started = time.monotonic()
    git_root = git_root.resolve()
    runtime_root = runtime_root.resolve()

    tracker = runtime_root / "state" / "forward_high_mover_v4.json"
    cutover_file = runtime_root / "CUTOVER_AT"
    if not tracker.is_file():
        raise RuntimeError(f"V4_TRACKER_REQUIRED:{tracker}")
    if not cutover_file.is_file():
        raise RuntimeError(f"V4_CUTOVER_REQUIRED:{cutover_file}")

    live = RC11.BASE.load_live_engine(git_root)
    cutover = live.read_cutover(cutover_file)
    earlier_at = later_at - timedelta(minutes=max(5, int(earlier_lag_minutes)))
    if earlier_at <= cutover:
        raise RuntimeError("EARLIER_CUT_NOT_AFTER_CUTOVER")

    raw_rows = live.tracker_rows(tracker)
    observations = live.canonical_continuation_observations(raw_rows)
    selected = select_causal_symbols(
        observations,
        cutover=cutover,
        earlier_at=earlier_at,
        lookback_hours=lookback_hours,
        max_symbols=max_symbols,
    )

    core = live.REPLAY.v6.v5.v4._load_core(git_root)
    client = core["BinancePublicClient"]()
    config = core["CONFIG"]

    rows: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []

    for item in selected:
        symbol = item["symbol"]
        observation = amap(item["observation"])
        start_at = item["scan_anchor_at"]
        try:
            frames, frame_errors = live.REPLAY.v6._fetch_frames(
                client,
                symbol,
                start_at,
                later_at,
            )
            if frame_errors:
                errors.extend(
                    {"symbol": symbol, **dict(err)}
                    for err in frame_errors
                    if isinstance(err, Mapping)
                )

            earlier_frames = slice_frames(frames, earlier_at)
            later_frames = slice_frames(frames, later_at)
            earlier_detections = _detect(live, earlier_frames, start_at, config)
            later_detections = _detect(live, later_frames, start_at, config)

            lineage_id = live.stable_lineage_id(
                symbol=symbol,
                origin_id=observation.get("origin_observation_id") or symbol,
                origin_at=observation.get("first_discovered_at") or start_at,
            )
            identity = STATE.make_identity(
                symbol=symbol,
                lineage_id=lineage_id,
                scan_anchor_at=start_at,
                cutover_at=cutover,
                previous_terminal_at=None,
            )
            base_prior = baseline_prior(symbol, start_at, live)

            earlier_full = replay_sequence(
                live=live,
                symbol=symbol,
                observation=observation,
                lineage_id=lineage_id,
                detections=earlier_detections,
                frames=earlier_frames,
                config=config,
                client=client,
                start_index=0,
                prior=base_prior,
                result_seed=None,
                target_root=git_root,
                acceptance_window_minutes=acceptance_window_minutes,
                horizon_hours=horizon_hours,
            )
            checkpoint = STATE.checkpoint_from_records(
                identity=identity,
                records=earlier_full["records"],
                baseline_prior=base_prior,
                observed_at=earlier_at,
            )
            later_ids = _ids(lineage_id, later_detections)
            plan = STATE.plan_incremental_replay(
                checkpoint=checkpoint,
                identity=identity,
                detection_ids=later_ids,
                baseline_prior=base_prior,
            )

            later_full = replay_sequence(
                live=live,
                symbol=symbol,
                observation=observation,
                lineage_id=lineage_id,
                detections=later_detections,
                frames=later_frames,
                config=config,
                client=client,
                start_index=0,
                prior=base_prior,
                result_seed=None,
                target_root=git_root,
                acceptance_window_minutes=acceptance_window_minutes,
                horizon_hours=horizon_hours,
            )
            incremental = replay_sequence(
                live=live,
                symbol=symbol,
                observation=observation,
                lineage_id=lineage_id,
                detections=later_detections,
                frames=later_frames,
                config=config,
                client=client,
                start_index=plan.start_index,
                prior=plan.prior,
                result_seed=plan.terminal_projection,
                target_root=git_root,
                acceptance_window_minutes=acceptance_window_minutes,
                horizon_hours=horizon_hours,
                skipped_count=plan.finalized_generation_skipped,
                pending_rechecked=plan.pending_generation_rechecked,
                new_count=plan.new_generation_count,
            )
            parity = STATE.compare_parity(
                later_full["result"],
                incremental["result"],
            )

            full_eval = int(amap(later_full["counters"]).get("evaluated_generation_count") or 0)
            inc_eval = int(amap(incremental["counters"]).get("evaluated_generation_count") or 0)
            full_accept = int(amap(later_full["counters"]).get("persistent_acceptance_call_count") or 0)
            inc_accept = int(amap(incremental["counters"]).get("persistent_acceptance_call_count") or 0)

            rows.append(
                {
                    "symbol": symbol,
                    "lineage_id": lineage_id,
                    "scan_anchor_at": start_at.isoformat(),
                    "first_discovered_at": item["first_discovered_at"].isoformat(),
                    "earlier_detection_count": len(earlier_detections),
                    "later_detection_count": len(later_detections),
                    "checkpoint": {
                        "finalized_generation_count": len(checkpoint.get("finalized_generation_ids") or []),
                        "pending_tail_generation_id": checkpoint.get("pending_tail_generation_id"),
                        "checkpoint_digest": checkpoint.get("checkpoint_digest"),
                    },
                    "plan": plan.as_dict(),
                    "earlier_full_counters": earlier_full["counters"],
                    "later_full_counters": later_full["counters"],
                    "incremental_counters": incremental["counters"],
                    "avoided_generation_evaluations": max(0, full_eval - inc_eval),
                    "avoided_persistent_acceptance_calls": max(0, full_accept - inc_accept),
                    "parity": parity,
                }
            )
            frames.clear()
            live.REPLAY.v6.v5._clear_client_kline_cache(client)
        except Exception as exc:
            errors.append(
                {
                    "symbol": symbol,
                    "error": f"{type(exc).__name__}:{exc}",
                }
            )

    parity_rows = [row for row in rows if amap(row.get("parity")).get("parity") is True]
    incremental_rows = [
        row for row in rows if amap(row.get("plan")).get("mode") == STATE.INCREMENTAL_REPLAY
    ]
    fallback_rows = [
        row for row in rows if amap(row.get("plan")).get("mode") == STATE.FULL_REPLAY
    ]
    mismatch_rows = [
        row for row in rows if amap(row.get("parity")).get("parity") is not True
    ]

    report = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "phase": "B_BOUNDED_REAL_DATA_PARITY",
        "live_owner": False,
        "full_replay_source_of_truth": True,
        "git_root": str(git_root),
        "runtime_root_read_only": str(runtime_root),
        "tracker": str(tracker),
        "cutover_at": cutover.isoformat(),
        "earlier_cut_at": earlier_at.isoformat(),
        "later_cut_at": later_at.isoformat(),
        "earlier_lag_minutes": max(5, int(earlier_lag_minutes)),
        "selection_policy": "FIRST_DISCOVERED_AT_ONLY_NO_FORWARD_OUTCOME_SELECTION",
        "selected_symbol_count": len(selected),
        "completed_symbol_count": len(rows),
        "symbol_error_count": len(errors),
        "incremental_plan_count": len(incremental_rows),
        "full_replay_fallback_count": len(fallback_rows),
        "parity_pass_count": len(parity_rows),
        "parity_mismatch_count": len(mismatch_rows),
        "parity_rate": (len(parity_rows) / len(rows)) if rows else None,
        "full_evaluated_generation_count": sum(
            int(amap(row.get("later_full_counters")).get("evaluated_generation_count") or 0)
            for row in rows
        ),
        "incremental_evaluated_generation_count": sum(
            int(amap(row.get("incremental_counters")).get("evaluated_generation_count") or 0)
            for row in rows
        ),
        "finalized_generation_skipped_count": sum(
            int(amap(row.get("incremental_counters")).get("finalized_generation_skipped") or 0)
            for row in rows
        ),
        "avoided_generation_evaluation_count": sum(
            int(row.get("avoided_generation_evaluations") or 0)
            for row in rows
        ),
        "full_persistent_acceptance_call_count": sum(
            int(amap(row.get("later_full_counters")).get("persistent_acceptance_call_count") or 0)
            for row in rows
        ),
        "incremental_persistent_acceptance_call_count": sum(
            int(amap(row.get("incremental_counters")).get("persistent_acceptance_call_count") or 0)
            for row in rows
        ),
        "avoided_persistent_acceptance_call_count": sum(
            int(row.get("avoided_persistent_acceptance_calls") or 0)
            for row in rows
        ),
        "rows": rows,
        "errors": errors,
        "elapsed_ms": int((time.monotonic() - started) * 1000),
        "safety": {
            "active_runtime_write": False,
            "manual_live_cycle_run": False,
            "paper_state_write": False,
            "telegram_send": False,
            "strategy_qualification_changed": False,
            "risk_policy_changed": False,
            "room_policy_changed": False,
            "smc_policy_changed": False,
            "anti_chase_policy_changed": False,
            "freshness_policy_changed": False,
            "scheduler_policy_changed": False,
        },
    }
    report["phase_b_gate_pass"] = bool(
        rows
        and not errors
        and len(incremental_rows) > 0
        and int(report.get("finalized_generation_skipped_count") or 0) > 0
        and not mismatch_rows
        and report["parity_rate"] == PARITY_TARGET
    )
    return report


def print_compact(report: Mapping[str, Any]) -> None:
    print(MODEL)
    print(f"PHASE={report.get('phase')}")
    print(f"EXECUTION_EFFECT={EXECUTION_EFFECT}")
    print(f"SELECTED_SYMBOL_COUNT={report.get('selected_symbol_count', 0)}")
    print(f"COMPLETED_SYMBOL_COUNT={report.get('completed_symbol_count', 0)}")
    print(f"SYMBOL_ERROR_COUNT={report.get('symbol_error_count', 0)}")
    print(f"INCREMENTAL_PLAN_COUNT={report.get('incremental_plan_count', 0)}")
    print(f"FULL_REPLAY_FALLBACK_COUNT={report.get('full_replay_fallback_count', 0)}")
    print(f"PARITY_PASS_COUNT={report.get('parity_pass_count', 0)}")
    print(f"PARITY_MISMATCH_COUNT={report.get('parity_mismatch_count', 0)}")
    print(f"PARITY_RATE={report.get('parity_rate')}")
    print(f"FINALIZED_GENERATION_SKIPPED_COUNT={report.get('finalized_generation_skipped_count', 0)}")
    print(f"FULL_EVALUATED_GENERATION_COUNT={report.get('full_evaluated_generation_count', 0)}")
    print(f"INCREMENTAL_EVALUATED_GENERATION_COUNT={report.get('incremental_evaluated_generation_count', 0)}")
    print(f"AVOIDED_GENERATION_EVALUATION_COUNT={report.get('avoided_generation_evaluation_count', 0)}")
    print(f"FULL_PERSISTENT_ACCEPTANCE_CALL_COUNT={report.get('full_persistent_acceptance_call_count', 0)}")
    print(f"INCREMENTAL_PERSISTENT_ACCEPTANCE_CALL_COUNT={report.get('incremental_persistent_acceptance_call_count', 0)}")
    print(f"AVOIDED_PERSISTENT_ACCEPTANCE_CALL_COUNT={report.get('avoided_persistent_acceptance_call_count', 0)}")
    print(f"PHASE_B_GATE_PASS={report.get('phase_b_gate_pass')}")
    print("LIVE_OWNER=FALSE")
    print("FULL_REPLAY_SOURCE_OF_TRUTH=TRUE")
    print("ACTIVE_RUNTIME_WRITE=NO")
    print("MANUAL_LIVE_CYCLE_RUN=NO")
    print("STRATEGY_CHANGED=NO")


def main() -> int:
    parser = argparse.ArgumentParser(description="Run bounded SPOT V4 full-vs-incremental real-data parity")
    parser.add_argument("--git-root", type=Path, default=ROOT)
    parser.add_argument("--runtime-root", type=Path, default=Path("/home/coin_screener_v4_0_0_rc1_1"))
    parser.add_argument("--later-at", type=str, default="")
    parser.add_argument("--earlier-lag-minutes", type=int, default=DEFAULT_EARLIER_LAG_MINUTES)
    parser.add_argument("--lookback-hours", type=float, default=DEFAULT_LOOKBACK_HOURS)
    parser.add_argument("--max-symbols", type=int, default=DEFAULT_MAX_SYMBOLS)
    parser.add_argument("--acceptance-window-minutes", type=int, default=DEFAULT_ACCEPTANCE_WINDOW_MINUTES)
    parser.add_argument("--horizon-hours", type=float, default=168.0)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    later = ts(args.later_at) if args.later_at else datetime.now(UTC)
    if later is None:
        raise SystemExit("LATER_AT_INVALID")

    report = build_report(
        git_root=args.git_root,
        runtime_root=args.runtime_root,
        later_at=later,
        earlier_lag_minutes=args.earlier_lag_minutes,
        lookback_hours=args.lookback_hours,
        max_symbols=args.max_symbols,
        acceptance_window_minutes=args.acceptance_window_minutes,
        horizon_hours=args.horizon_hours,
    )
    atomic_json(args.output, report)
    print_compact(report)
    return 0 if bool(report.get("phase_b_gate_pass")) else 2


if __name__ == "__main__":
    raise SystemExit(main())
