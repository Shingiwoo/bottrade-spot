from __future__ import annotations

"""Isolated natural-cycle harness for the Phase-D incremental owner candidate.

This module deliberately does not replace the active live run_cycle.  It reuses
exact live market fetch/detection helpers, routes each symbol through the Phase-D
owner candidate, and persists only isolated research checkpoints/telemetry.
Paper freeze/settlement, Telegram, scheduler policy and live orders are outside
this harness.
"""

from collections import Counter
from datetime import UTC, datetime
import json
import os
from pathlib import Path
import time
from typing import Any, Iterable, Mapping, Optional

from screener_v33.spot_v4 import incremental_generation_owner as OWNER
from screener_v33.spot_v4 import incremental_generation_replay as REPLAY
from screener_v33.spot_v4 import incremental_generation_state as STATE

MODEL = "SPOT_V4_INCREMENTAL_GENERATION_OWNER_CYCLE_CANDIDATE_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "ISOLATED_RESEARCH_OWNER_CANDIDATE"
OUTPUT_OWNER = "ISOLATED_INCREMENTAL_CANDIDATE_WITH_FULL_CANDIDATE_FALLBACK"
PRODUCTION_INSTALLED = False
LIVE_OWNER = False
RESEARCH_DIRNAME = "spot_v4_incremental_generation_owner_candidate_v1"
MAX_HISTORY_ROWS = 512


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


def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(
        json.dumps(dict(payload), ensure_ascii=False, sort_keys=True, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    os.replace(tmp, path)


def _load_json(path: Path) -> Mapping[str, Any] | None:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return payload if isinstance(payload, Mapping) else None


def _append_bounded(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(dict(payload), ensure_ascii=False, sort_keys=True, default=str) + "\n")
    try:
        rows = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return
    if len(rows) <= MAX_HISTORY_ROWS:
        return
    tmp = path.with_name(f".{path.name}.{os.getpid()}.trim")
    tmp.write_text("\n".join(rows[-MAX_HISTORY_ROWS:]) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def baseline_prior(symbol: str, start_at: datetime, live: Any) -> dict[str, Any]:
    return {
        "generation_id": live.stable_id("V4-LIVE-BASE", symbol, start_at.isoformat()),
        "state": "BLOCKED_BASELINE_FOR_FRESH_GENERATION",
        "blocked_at": start_at.isoformat(),
        "blockers": [],
    }


def status_payload() -> dict[str, Any]:
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "output_owner": OUTPUT_OWNER,
        "production_installed": PRODUCTION_INSTALLED,
        "live_owner": LIVE_OWNER,
        "isolated_research_state": True,
        "paper_freeze_called": False,
        "settlement_called": False,
        "telegram_called": False,
        "strategy_qualification_changed": False,
        "risk_policy_changed": False,
        "room_policy_changed": False,
        "smc_policy_changed": False,
        "anti_chase_policy_changed": False,
        "freshness_policy_changed": False,
        "scheduler_policy_changed": False,
        "max_symbols_changed": False,
        "live_order_changed": False,
        "full_candidate_fallback_is_not_production_promotion": True,
    }


def _full_candidate_replay(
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
    baseline: Mapping[str, Any],
) -> Mapping[str, Any]:
    """Full candidate replay from index zero using the shared Phase-D semantics.

    This is suitable for isolated D2 bootstrap/fallback testing only.  It is not
    the production fallback promotion gate; a later integration step must still
    prove parity against the untouched canonical full owner path.
    """
    plan = STATE.IncrementalPlan(
        mode=STATE.INCREMENTAL_REPLAY,
        fallback_reason=None,
        start_index=0,
        prior=STATE.canonical_prior(baseline),
        latest_stage=None,
        terminal_projection=None,
        finalized_generation_skipped=0,
        pending_generation_rechecked=0,
        new_generation_count=len(detections),
        detected_generation_count=len(detections),
    )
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
    return outcome.as_dict()


def execute_symbol_candidate(
    *,
    live: Any,
    target_root: Path,
    research_root: Path,
    observed_at: datetime,
    cutover: datetime,
    max_candidate_age_minutes: float,
    acceptance_window_minutes: int,
    horizon_hours: float,
    client: Any,
    config: Mapping[str, Any],
    symbol: str,
    observation: Mapping[str, Any],
    start_at: datetime,
    previous_terminal_at: datetime | None,
    detections: list[Mapping[str, Any]],
    frames: Mapping[str, Any],
) -> dict[str, Any]:
    symbol = str(symbol).upper()
    lineage_id = live.stable_lineage_id(
        symbol=symbol,
        origin_id=observation.get("origin_observation_id") or symbol,
        origin_at=observation.get("first_discovered_at") or start_at,
    )
    identity = STATE.make_identity(
        symbol=symbol,
        lineage_id=lineage_id,
        scan_anchor_at=live.discovery_anchor(observation, cutover),
        cutover_at=cutover,
        previous_terminal_at=previous_terminal_at,
    )
    baseline = baseline_prior(symbol, start_at, live)
    checkpoint_path = research_root / "checkpoints" / f"{symbol}.json"
    checkpoint = _load_json(checkpoint_path)

    def full_replay() -> Mapping[str, Any]:
        return _full_candidate_replay(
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
            baseline=baseline,
        )

    result = OWNER.execute_symbol(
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
        identity=identity,
        baseline_prior=baseline,
        checkpoint=checkpoint,
        full_replay=full_replay,
    )
    _atomic_json(checkpoint_path, result.checkpoint)
    projection = STATE.parity_projection(result.result)
    return {
        "symbol": symbol,
        "lineage_id": lineage_id,
        "mode": result.mode,
        "fallback_reason": result.fallback_reason,
        "result": projection,
        "counters": dict(result.counters),
        "checkpoint_path": str(checkpoint_path),
    }


def run_candidate_cycle(
    *,
    live: Any,
    target_root: Path,
    tracker: Path,
    state_dir: Path,
    cutover_file: Path,
    observed_at: datetime | None = None,
    active_hours: float = 8.0,
    max_symbols: int = 60,
    max_candidate_age_minutes: float = 12.0,
    acceptance_window_minutes: int = 180,
    horizon_hours: float = 168.0,
) -> tuple[int, dict[str, Any]]:
    started = time.monotonic()
    now = observed_at or datetime.now(UTC)
    target_root = Path(target_root).resolve()
    tracker = Path(tracker).resolve()
    state_dir = Path(state_dir).resolve()
    runtime_root = state_dir.parent
    research_root = runtime_root / "research" / RESEARCH_DIRNAME
    research_root.mkdir(parents=True, exist_ok=True)

    cutover = live.read_cutover(cutover_file)
    if not tracker.is_file():
        raise RuntimeError(f"TRACKER_NOT_FOUND:{tracker}")
    if not target_root.is_dir():
        raise RuntimeError(f"TARGET_NOT_FOUND:{target_root}")

    raw_rows = live.tracker_rows(tracker)
    observations = live.canonical_continuation_observations(raw_rows)
    universe = live.build_live_universe(
        observations,
        cutover=cutover,
        now=now,
        active_hours=active_hours,
        max_symbols=max_symbols,
    )
    core = live.REPLAY.v6.v5.v4._load_core(target_root)
    client = core["BinancePublicClient"]()
    config = core["CONFIG"]

    rows: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    mode_counts: Counter[str] = Counter()
    fallback_reasons: Counter[str] = Counter()

    for item in universe:
        symbol = str(item["symbol"]).upper()
        observation = amap(item["observation"])
        active_snapshot, latest_settlement = live.active_snapshot_for_symbol(state_dir, symbol)
        if active_snapshot is not None:
            rows.append({
                "symbol": symbol,
                "mode": "POSITION_ACTIVE_SKIP",
                "fallback_reason": None,
                "result": None,
                "counters": {},
            })
            mode_counts["POSITION_ACTIVE_SKIP"] += 1
            continue

        start_at = item["scan_anchor_at"]
        previous_terminal = live.terminal_at(latest_settlement)
        if previous_terminal is not None and previous_terminal > start_at:
            start_at = previous_terminal
        if start_at >= now:
            continue

        try:
            frames, frame_errors = live.REPLAY.v6._fetch_frames(client, symbol, start_at, now)
            errors.extend(
                {"symbol": symbol, **dict(err)}
                for err in frame_errors
                if isinstance(err, Mapping)
            )
            detections = live.REPLAY.r2.detect_generation_triggers_full_horizon(
                frames.get("5m"),
                frames.get("15m"),
                start_at=start_at,
                config=config,
                max_generations=12,
            )
            detections = [dict(row) for row in detections if isinstance(row, Mapping)]
            row = execute_symbol_candidate(
                live=live,
                target_root=target_root,
                research_root=research_root,
                observed_at=now,
                cutover=cutover,
                max_candidate_age_minutes=max_candidate_age_minutes,
                acceptance_window_minutes=acceptance_window_minutes,
                horizon_hours=horizon_hours,
                client=client,
                config=config,
                symbol=symbol,
                observation=observation,
                start_at=start_at,
                previous_terminal_at=previous_terminal,
                detections=detections,
                frames=frames,
            )
            rows.append(row)
            mode_counts[str(row.get("mode") or "UNKNOWN")] += 1
            if row.get("fallback_reason"):
                fallback_reasons[str(row["fallback_reason"])] += 1
            frames.clear()
            live.REPLAY.v6.v5._clear_client_kline_cache(client)
        except Exception as exc:
            errors.append({"symbol": symbol, "error": f"{type(exc).__name__}:{exc}"})

    counters: Counter[str] = Counter()
    for row in rows:
        for key, value in amap(row.get("counters")).items():
            if isinstance(value, bool):
                counters[key] += int(value)
            elif isinstance(value, int):
                counters[key] += value

    elapsed_ms = int((time.monotonic() - started) * 1000)
    status = {
        **status_payload(),
        "cycle_at": now.isoformat(),
        "completed_symbol_count": len(rows),
        "universe_count": len(universe),
        "incremental_symbol_count": mode_counts.get("INCREMENTAL_REPLAY", 0),
        "fallback_symbol_count": mode_counts.get("FULL_REPLAY_FALLBACK", 0),
        "active_position_skip_count": mode_counts.get("POSITION_ACTIVE_SKIP", 0),
        "mode_counts": dict(sorted(mode_counts.items())),
        "fallback_reason_counts": dict(sorted(fallback_reasons.items())),
        "detected_generation_count": counters.get("detected_generation_count", 0),
        "finalized_generation_skipped_count": counters.get("finalized_generation_skipped", 0),
        "pending_generation_rechecked_count": counters.get("pending_generation_rechecked", 0),
        "new_generation_count": counters.get("new_generation_count", 0),
        "evaluated_generation_count": counters.get("evaluated_generation_count", 0),
        "persistent_acceptance_call_count": counters.get("persistent_acceptance_call_count", 0),
        "generation_materialization_count": counters.get("generation_materialization_count", 0),
        "freshness_seed_short_circuit_count": counters.get("freshness_seed_short_circuit_count", 0),
        "freshness_seed_expired_count": counters.get("freshness_seed_expired_count", 0),
        "cycle_elapsed_ms": elapsed_ms,
        "frame_or_symbol_error_count": len(errors),
        "errors": errors,
        "rows": rows,
        "research_root": str(research_root),
    }
    _atomic_json(research_root / "latest.json", status)
    compact = dict(status)
    compact.pop("rows", None)
    compact.pop("errors", None)
    _append_bounded(research_root / "cycles.jsonl", compact)
    return (0 if not errors else 1), status
