from __future__ import annotations

"""Natural-cycle shadow parity for incremental SPOT V4 generation replay.

Full RC1.1 replay remains the sole qualification/output owner.  This observer
captures the already-executed owner path, persists checkpoints under isolated
research state, and evaluates only the incremental tail on later natural cycles.

All observer failures are fail-open with respect to the paper owner.
"""

from dataclasses import dataclass, field
from datetime import UTC, datetime
import json
import os
from pathlib import Path
import time
from typing import Any, Callable, Iterable, Mapping, Optional

from screener_v33.spot_v4 import incremental_generation_state as STATE

MODEL = "SPOT_V4_INCREMENTAL_GENERATION_NATURAL_SHADOW_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "RESEARCH_SHADOW_ONLY"
OUTPUT_OWNER = "FULL_REPLAY"
PATCH_ATTR = "_spot_v4_incremental_generation_natural_shadow_v1"
LAST_STATUS_ATTR = "_spot_v4_incremental_generation_natural_shadow_last_status_v1"
RESEARCH_DIRNAME = "spot_v4_incremental_generation_natural_shadow_v1"
MAX_COMPACT_HISTORY_ROWS = 2048
MAX_MISMATCH_FILES = 50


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


def _append_bounded_jsonl(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(dict(payload), ensure_ascii=False, sort_keys=True, default=str) + "\n")
    try:
        rows = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return
    if len(rows) <= MAX_COMPACT_HISTORY_ROWS:
        return
    kept = rows[-MAX_COMPACT_HISTORY_ROWS:]
    tmp = path.with_name(f".{path.name}.{os.getpid()}.trim")
    tmp.write_text("\n".join(kept) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _prune_mismatch_files(root: Path) -> None:
    if not root.is_dir():
        return
    files = sorted(root.glob("*.json"), key=lambda path: path.stat().st_mtime, reverse=True)
    for path in files[MAX_MISMATCH_FILES:]:
        try:
            path.unlink()
        except OSError:
            pass


def baseline_prior(symbol: str, start_at: datetime, live: Any) -> dict[str, Any]:
    return {
        "generation_id": live.stable_id("V4-LIVE-BASE", symbol, start_at.isoformat()),
        "state": "BLOCKED_BASELINE_FOR_FRESH_GENERATION",
        "blocked_at": start_at.isoformat(),
        "blockers": [],
    }


def _stage(*, symbol: str, state: str, generation_id: str, trigger_at: Any, blockers: Iterable[Any], feed: Mapping[str, Any] | None = None) -> dict[str, Any]:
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


def _result_projection(*, latest_stage: Mapping[str, Any] | None, latest_feed: Mapping[str, Any] | None, prior_after: Mapping[str, Any], strategy_ready: bool, qualified: bool, rearm_state: str | None, accepted_at: Any, generation_id: str | None, plan_snapshot_id: str | None) -> dict[str, Any]:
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


def _decision_mapping(value: Any) -> Mapping[str, Any]:
    if hasattr(value, "as_dict") and callable(value.as_dict):
        payload = value.as_dict()
        return payload if isinstance(payload, Mapping) else {}
    return value if isinstance(value, Mapping) else {}


@dataclass
class OwnerEvent:
    original_trigger_at: str
    next_generation_at: str | None
    acceptance: Mapping[str, Any] | None
    evaluated: Mapping[str, Any] | None = None
    decision: Mapping[str, Any] | None = None
    feed: Mapping[str, Any] | None = None


@dataclass
class SymbolCapture:
    symbol: str
    observation: Mapping[str, Any]
    start_at: datetime
    previous_terminal_at: datetime | None
    lineage_id: str
    identity: Mapping[str, Any]
    base_prior: Mapping[str, Any]
    frames: Mapping[str, Any] | None = None
    detections: list[dict[str, Any]] = field(default_factory=list)
    events: list[OwnerEvent] = field(default_factory=list)
    current_event_index: int | None = None
    finalized: bool = False
    owner_capture_error: str | None = None


class CapturedFrames(dict):
    """Normal frame mapping whose owner clear() is our end-of-symbol hook."""

    def __init__(self, *args: Any, finalize: Callable[[Mapping[str, Any]], None], **kwargs: Any):
        super().__init__(*args, **kwargs)
        self._finalize = finalize
        self._did_finalize = False

    def clear(self) -> None:
        if not self._did_finalize:
            self._did_finalize = True
            try:
                self._finalize(self)
            except Exception:
                pass
        super().clear()


@dataclass
class ShadowCounters:
    detected_generation_count: int = 0
    finalized_generation_skipped: int = 0
    pending_generation_rechecked: int = 0
    new_generation_count: int = 0
    evaluated_generation_count: int = 0
    persistent_acceptance_call_count: int = 0
    generation_materialization_count: int = 0
    elapsed_ms: int = 0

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
        }


class CycleObserver:
    def __init__(self, *, live: Any, target: Path, tracker: Path, state_dir: Path, cutover_file: Path, observed_at: datetime, max_candidate_age_minutes: float, acceptance_window_minutes: int, horizon_hours: float):
        self.live = live
        self.target = Path(target).resolve()
        self.tracker = Path(tracker).resolve()
        self.state_dir = Path(state_dir).resolve()
        self.runtime_root = self.state_dir.parent
        self.research_root = self.runtime_root / "research" / RESEARCH_DIRNAME
        self.checkpoint_root = self.research_root / "checkpoints"
        self.mismatch_root = self.research_root / "mismatches"
        self.observed_at = observed_at
        self.max_candidate_age_minutes = max(1.0, float(max_candidate_age_minutes))
        self.acceptance_window_minutes = max(20, int(acceptance_window_minutes))
        self.horizon_hours = max(1.0, float(horizon_hours))
        self.cutover = live.read_cutover(cutover_file)
        raw_rows = live.tracker_rows(self.tracker)
        self.observations = live.canonical_continuation_observations(raw_rows)
        self.current: SymbolCapture | None = None
        self.rows: list[dict[str, Any]] = []
        self.errors: list[dict[str, Any]] = []
        self.in_shadow = False
        self.started = time.monotonic()
        self.cycle_id = self.observed_at.strftime("%Y%m%dT%H%M%S%fZ")
        self._client: Any = None
        self._config: Mapping[str, Any] = {}

    def _checkpoint_path(self, symbol: str) -> Path:
        return self.checkpoint_root / f"{symbol.upper()}.json"

    def begin_symbol(self, *, symbol: str, start_at: datetime, frames: Mapping[str, Any]) -> SymbolCapture:
        if self.current is not None and not self.current.finalized:
            self.current.owner_capture_error = "OWNER_SYMBOL_DID_NOT_CLEAR_FRAMES"
            self._record_incomplete(self.current)
        observation = amap(self.observations.get(symbol.upper()))
        base_anchor = self.live.discovery_anchor(observation, self.cutover)
        _active, latest_settlement = self.live.active_snapshot_for_symbol(self.state_dir, symbol.upper())
        previous_terminal = self.live.terminal_at(latest_settlement)
        lineage_id = self.live.stable_lineage_id(
            symbol=symbol.upper(),
            origin_id=observation.get("origin_observation_id") or symbol.upper(),
            origin_at=observation.get("first_discovered_at") or base_anchor,
        )
        identity = STATE.make_identity(
            symbol=symbol.upper(), lineage_id=lineage_id, scan_anchor_at=base_anchor,
            cutover_at=self.cutover, previous_terminal_at=previous_terminal,
        )
        capture = SymbolCapture(
            symbol=symbol.upper(), observation=dict(observation), start_at=start_at,
            previous_terminal_at=previous_terminal, lineage_id=lineage_id, identity=identity,
            base_prior=baseline_prior(symbol.upper(), start_at, self.live), frames=frames,
        )
        self.current = capture
        return capture

    def _record_incomplete(self, capture: SymbolCapture) -> None:
        if capture.finalized:
            return
        capture.finalized = True
        self.rows.append({
            "symbol": capture.symbol,
            "owner_capture_complete": False,
            "shadow_mode": "NOT_RUN",
            "parity": None,
            "error": capture.owner_capture_error or "OWNER_CAPTURE_INCOMPLETE",
        })

    def capture_detections(self, detections: Iterable[Mapping[str, Any]]) -> None:
        if self.current is None or self.in_shadow:
            return
        self.current.detections = [dict(row) for row in detections if isinstance(row, Mapping)]

    def capture_acceptance(self, *, trigger_at: Any, next_generation_at: Any, acceptance: Mapping[str, Any] | None) -> None:
        if self.current is None or self.in_shadow:
            return
        event = OwnerEvent(
            original_trigger_at=trigger_at.isoformat() if isinstance(trigger_at, datetime) else str(trigger_at),
            next_generation_at=(next_generation_at.isoformat() if isinstance(next_generation_at, datetime) else (str(next_generation_at) if next_generation_at is not None else None)),
            acceptance=dict(acceptance) if isinstance(acceptance, Mapping) else None,
        )
        self.current.events.append(event)
        self.current.current_event_index = len(self.current.events) - 1

    def _event(self) -> OwnerEvent | None:
        if self.current is None or self.current.current_event_index is None:
            return None
        index = self.current.current_event_index
        return self.current.events[index] if 0 <= index < len(self.current.events) else None

    def capture_evaluated(self, evaluated: Mapping[str, Any]) -> None:
        if self.in_shadow:
            return
        event = self._event()
        if event is not None:
            event.evaluated = dict(evaluated)

    def capture_decision(self, decision: Any) -> None:
        if self.in_shadow:
            return
        event = self._event()
        if event is not None:
            event.decision = dict(_decision_mapping(decision))

    def capture_feed(self, feed: Mapping[str, Any]) -> None:
        if self.in_shadow:
            return
        event = self._event()
        if event is not None:
            event.feed = dict(feed)

    def _match_detection(self, capture: SymbolCapture, trigger_at: Any) -> tuple[int, Mapping[str, Any]]:
        wanted = ts(trigger_at)
        if wanted is None:
            raise RuntimeError("OWNER_EVENT_TRIGGER_INVALID")
        for index, row in enumerate(capture.detections):
            if ts(row.get("trigger_at")) == wanted:
                return index, row
        raise RuntimeError(f"OWNER_EVENT_DETECTION_NOT_FOUND:{capture.symbol}:{wanted.isoformat()}")

    def _owner_records_and_result(self, capture: SymbolCapture) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        prior = dict(capture.base_prior)
        latest_stage = None
        latest_feed = None
        last_strategy_ready = False
        last_qualified = False
        last_rearm_state = None
        last_accepted_at = None
        last_generation_id = None
        last_plan_snapshot_id = None
        records: list[dict[str, Any]] = []

        for event in capture.events:
            index, original = self._match_detection(capture, event.original_trigger_at)
            trigger_at = ts(original.get("trigger_at"))
            if trigger_at is None:
                raise RuntimeError("OWNER_DETECTION_TRIGGER_INVALID")
            next_at = ts(capture.detections[index + 1].get("trigger_at")) if index + 1 < len(capture.detections) else None
            detection_id = STATE.detection_fingerprint(lineage_id=capture.lineage_id, generation=original)
            prior_before = dict(prior)

            if event.acceptance is None:
                raw_generation_id = self.live.stable_generation_id(
                    lineage_id=capture.lineage_id, trigger_at=trigger_at, event="STRUCTURE_TRIGGER",
                    breakout_level=original.get("breakout_level"), structural_pivot=amap(original.get("higher_low")).get("price"),
                )
                latest_feed = None
                latest_stage = _stage(symbol=capture.symbol, state="V4_WATCH", generation_id=raw_generation_id, trigger_at=trigger_at.isoformat(), blockers=["PERSISTENT_ACCEPTANCE_NOT_YET_CONFIRMED"])
                prior = {"generation_id": raw_generation_id, "state": "WAIT_ACCEPTANCE", "observed_at": trigger_at.isoformat(), "blockers": ["PERSISTENT_ACCEPTANCE_NOT_FOUND"]}
                last_strategy_ready = False
                last_qualified = False
                last_rearm_state = "WAIT_ACCEPTANCE"
                last_accepted_at = None
                last_generation_id = raw_generation_id
                last_plan_snapshot_id = None
                result_after = _result_projection(latest_stage=latest_stage, latest_feed=None, prior_after=prior, strategy_ready=False, qualified=False, rearm_state=last_rearm_state, accepted_at=None, generation_id=last_generation_id, plan_snapshot_id=None)
                records.append({"generation_id": detection_id, "prior_before": prior_before, "prior_after": dict(prior), "latest_stage": dict(latest_stage), "result_after": result_after, "finalizable": next_at is not None})
                continue

            evaluated = amap(event.evaluated)
            decision = amap(event.decision)
            if not evaluated or not decision:
                raise RuntimeError(f"OWNER_ACCEPTED_EVENT_INCOMPLETE:{capture.symbol}:{trigger_at.isoformat()}")
            accepted_at = event.acceptance.get("accepted_at") or evaluated.get("trigger_at")
            generation_id = self.live.stable_generation_id(
                lineage_id=capture.lineage_id, trigger_at=evaluated.get("trigger_at"), event="CONTINUATION_ACCEPTANCE",
                breakout_level=evaluated.get("breakout_level"), structural_pivot=amap(evaluated.get("higher_low")).get("price"),
            )
            strategy_ready = bool(evaluated.get("strategy_ready_executable_shadow"))
            qualified = bool(strategy_ready and decision.get("qualified"))
            decision_state = str(decision.get("state") or "")
            blockers = list(decision.get("blockers") or [])
            plan_payload = amap(evaluated.get("research_plan"))
            selected = amap(amap(evaluated.get("execution_support")).get("selected"))
            plan_id = self.live.stable_plan_snapshot_id(
                generation_id=generation_id, entry=evaluated.get("entry_reference"),
                invalid=plan_payload.get("invalid_below") or selected.get("invalid_below"), tp1=plan_payload.get("tp1"), support_source=selected.get("source"),
            )
            if qualified:
                fresh = self.live.candidate_is_fresh(accepted_at, self.observed_at, self.max_candidate_age_minutes)
                if fresh:
                    latest_feed = dict(event.feed) if isinstance(event.feed, Mapping) else None
                    latest_stage = _stage(symbol=capture.symbol, state="V4_SHADOW_READY", generation_id=generation_id, trigger_at=accepted_at, blockers=[], feed=latest_feed)
                else:
                    latest_feed = None
                    latest_stage = _stage(symbol=capture.symbol, state="V4_READY_STALE_NOT_FROZEN", generation_id=generation_id, trigger_at=accepted_at, blockers=["FORWARD_FREEZE_FRESHNESS_EXCEEDED"])
            elif decision_state == self.live.V4_ARMED_SHADOW:
                latest_feed = None
                latest_stage = _stage(symbol=capture.symbol, state="V4_ARMED", generation_id=generation_id, trigger_at=accepted_at, blockers=blockers)
            else:
                latest_feed = None
                latest_stage = _stage(symbol=capture.symbol, state="V4_BLOCKED_CURRENT_GENERATION", generation_id=generation_id, trigger_at=accepted_at, blockers=blockers)
            prior = {"generation_id": generation_id, "state": decision_state, "observed_at": accepted_at, "blockers": blockers}
            last_strategy_ready = strategy_ready
            last_qualified = qualified
            last_rearm_state = decision_state
            last_accepted_at = accepted_at
            last_generation_id = generation_id
            last_plan_snapshot_id = plan_id
            result_after = _result_projection(latest_stage=latest_stage, latest_feed=latest_feed, prior_after=prior, strategy_ready=strategy_ready, qualified=qualified, rearm_state=decision_state, accepted_at=accepted_at, generation_id=generation_id, plan_snapshot_id=plan_id)
            records.append({"generation_id": detection_id, "prior_before": prior_before, "prior_after": dict(prior), "latest_stage": dict(latest_stage), "result_after": result_after, "finalizable": True})

        result = _result_projection(latest_stage=latest_stage, latest_feed=latest_feed, prior_after=prior, strategy_ready=last_strategy_ready, qualified=last_qualified, rearm_state=last_rearm_state, accepted_at=last_accepted_at, generation_id=last_generation_id, plan_snapshot_id=last_plan_snapshot_id)
        return records, result

    def bind_core(self, *, client: Any, config: Mapping[str, Any]) -> None:
        self._client = client
        self._config = config

    def _incremental_replay(self, *, capture: SymbolCapture, plan: STATE.IncrementalPlan, frames: Mapping[str, Any]) -> tuple[dict[str, Any], dict[str, int]]:
        started = time.monotonic()
        counters = ShadowCounters(detected_generation_count=len(capture.detections), finalized_generation_skipped=plan.finalized_generation_skipped, pending_generation_rechecked=plan.pending_generation_rechecked, new_generation_count=plan.new_generation_count)
        current_prior = dict(plan.prior)
        seed = STATE.parity_projection(plan.terminal_projection) if isinstance(plan.terminal_projection, Mapping) else {key: None for key in STATE.PARITY_KEYS}
        latest_stage = dict(seed.get("latest_stage")) if isinstance(seed.get("latest_stage"), Mapping) else None
        latest_feed = dict(seed.get("latest_feed")) if isinstance(seed.get("latest_feed"), Mapping) else None
        last_strategy_ready = bool(seed.get("strategy_ready"))
        last_qualified = bool(seed.get("qualified"))
        last_rearm_state = str(seed.get("rearm_state")) if seed.get("rearm_state") is not None else None
        last_accepted_at = seed.get("accepted_at")
        last_generation_id = str(seed.get("generation_id")) if seed.get("generation_id") is not None else None
        last_plan_snapshot_id = str(seed.get("plan_snapshot_id")) if seed.get("plan_snapshot_id") is not None else None
        continuation_acceptance_proxy = self.live.REPLAY.v1._load_v4_contracts(self.target)[0]

        for index in range(plan.start_index, len(capture.detections)):
            original = dict(capture.detections[index])
            trigger_at = ts(original.get("trigger_at"))
            if trigger_at is None or trigger_at < self.cutover:
                continue
            next_at = ts(capture.detections[index + 1].get("trigger_at")) if index + 1 < len(capture.detections) else None
            raw_generation_id = self.live.stable_generation_id(lineage_id=capture.lineage_id, trigger_at=trigger_at, event="STRUCTURE_TRIGGER", breakout_level=original.get("breakout_level"), structural_pivot=amap(original.get("higher_low")).get("price"))
            counters.persistent_acceptance_call_count += 1
            acceptance = self.live.REPLAY.v1.find_persistent_acceptance(
                frames.get("5m"), frames.get("15m"), trigger_at=trigger_at, next_generation_at=next_at,
                higher_low_evidence=amap(original.get("higher_low")), acceptance_window_minutes=self.acceptance_window_minutes,
                continuation_acceptance_proxy=continuation_acceptance_proxy,
            )
            if acceptance is None:
                latest_feed = None
                latest_stage = _stage(symbol=capture.symbol, state="V4_WATCH", generation_id=raw_generation_id, trigger_at=trigger_at.isoformat(), blockers=["PERSISTENT_ACCEPTANCE_NOT_YET_CONFIRMED"])
                current_prior = {"generation_id": raw_generation_id, "state": "WAIT_ACCEPTANCE", "observed_at": trigger_at.isoformat(), "blockers": ["PERSISTENT_ACCEPTANCE_NOT_FOUND"]}
                last_strategy_ready = False
                last_qualified = False
                last_rearm_state = "WAIT_ACCEPTANCE"
                last_accepted_at = None
                last_generation_id = raw_generation_id
                last_plan_snapshot_id = None
                continue

            counters.generation_materialization_count += 1
            accepted_generation = self.live.REPLAY.v1._generation_at_acceptance(original, acceptance, frames.get("5m"), frames.get("15m"), config=self._config)
            accepted_generation["generation_number"] = index + 1
            counters.evaluated_generation_count += 1
            evaluated = self.live.REPLAY.r4.evaluate_generation(
                baseline={"symbol": capture.symbol}, generation=accepted_generation, full_frames=frames, client=self._client,
                config=self._config, calc_atr=self.live.calc_atr, calc_ema_stack=self.live.calc_ema_stack, detect_hhll=self.live.detect_hhll,
                extract_smc_confluence=self.live.extract_smc_confluence, extract_support_resistance=self.live.extract_support_resistance,
                replay_horizon_hours=self.horizon_hours,
            )
            generation_id = self.live.stable_generation_id(lineage_id=capture.lineage_id, trigger_at=evaluated.get("trigger_at"), event="CONTINUATION_ACCEPTANCE", breakout_level=evaluated.get("breakout_level"), structural_pivot=amap(evaluated.get("higher_low")).get("price"))
            current = self.live.REPLAY.build_rearm_current(evaluated, generation_id=generation_id, acceptance=acceptance)
            decision_obj = self.live.evaluate_fresh_generation_rearm(current_prior, current)
            decision = _decision_mapping(decision_obj)
            strategy_ready = bool(evaluated.get("strategy_ready_executable_shadow"))
            qualified = bool(strategy_ready and decision.get("qualified"))
            accepted_at = acceptance.get("accepted_at") or evaluated.get("trigger_at")
            plan_payload = amap(evaluated.get("research_plan"))
            selected = amap(amap(evaluated.get("execution_support")).get("selected"))
            plan_id = self.live.stable_plan_snapshot_id(generation_id=generation_id, entry=evaluated.get("entry_reference"), invalid=plan_payload.get("invalid_below") or selected.get("invalid_below"), tp1=plan_payload.get("tp1"), support_source=selected.get("source"))
            decision_state = str(decision.get("state") or "")
            blockers = list(decision.get("blockers") or [])

            if qualified:
                fresh = self.live.candidate_is_fresh(accepted_at, self.observed_at, self.max_candidate_age_minutes)
                if fresh:
                    latest_feed = self.live._generation_feed_record(symbol=capture.symbol, generation_id=generation_id, plan_snapshot_id=plan_id, accepted_at=accepted_at, evaluated=evaluated, decision=dict(decision), observation=capture.observation)
                    latest_stage = _stage(symbol=capture.symbol, state="V4_SHADOW_READY", generation_id=generation_id, trigger_at=accepted_at, blockers=[], feed=latest_feed)
                    current_prior = {"generation_id": generation_id, "state": decision_state, "observed_at": accepted_at, "blockers": blockers}
                    last_strategy_ready = strategy_ready
                    last_qualified = qualified
                    last_rearm_state = decision_state
                    last_accepted_at = accepted_at
                    last_generation_id = generation_id
                    last_plan_snapshot_id = plan_id
                    break
                latest_feed = None
                latest_stage = _stage(symbol=capture.symbol, state="V4_READY_STALE_NOT_FROZEN", generation_id=generation_id, trigger_at=accepted_at, blockers=["FORWARD_FREEZE_FRESHNESS_EXCEEDED"])
            elif decision_state == self.live.V4_ARMED_SHADOW:
                latest_feed = None
                latest_stage = _stage(symbol=capture.symbol, state="V4_ARMED", generation_id=generation_id, trigger_at=accepted_at, blockers=blockers)
            else:
                latest_feed = None
                latest_stage = _stage(symbol=capture.symbol, state="V4_BLOCKED_CURRENT_GENERATION", generation_id=generation_id, trigger_at=accepted_at, blockers=blockers)
            current_prior = {"generation_id": generation_id, "state": decision_state, "observed_at": accepted_at, "blockers": blockers}
            last_strategy_ready = strategy_ready
            last_qualified = qualified
            last_rearm_state = decision_state
            last_accepted_at = accepted_at
            last_generation_id = generation_id
            last_plan_snapshot_id = plan_id

        counters.elapsed_ms = int((time.monotonic() - started) * 1000)
        result = _result_projection(latest_stage=latest_stage, latest_feed=latest_feed, prior_after=current_prior, strategy_ready=last_strategy_ready, qualified=last_qualified, rearm_state=last_rearm_state, accepted_at=last_accepted_at, generation_id=last_generation_id, plan_snapshot_id=last_plan_snapshot_id)
        return result, counters.as_dict()

    def finalize_symbol(self, capture: SymbolCapture, frames: Mapping[str, Any]) -> None:
        if capture.finalized:
            return
        capture.finalized = True
        started = time.monotonic()
        row: dict[str, Any] = {"symbol": capture.symbol, "lineage_id": capture.lineage_id, "owner_capture_complete": True, "detected_generation_count": len(capture.detections)}
        try:
            records, owner_result = self._owner_records_and_result(capture)
            ids = [STATE.detection_fingerprint(lineage_id=capture.lineage_id, generation=item) for item in capture.detections]
            previous_checkpoint = _load_json(self._checkpoint_path(capture.symbol))
            plan = STATE.plan_incremental_replay(checkpoint=previous_checkpoint, identity=capture.identity, detection_ids=ids, baseline_prior=capture.base_prior)
            row["plan"] = plan.as_dict()
            row["owner_record_count"] = len(records)
            row["owner_result_digest"] = STATE.compare_parity(owner_result, owner_result)["full_digest"]

            if plan.mode == STATE.INCREMENTAL_REPLAY:
                self.in_shadow = True
                try:
                    incremental_result, counters = self._incremental_replay(capture=capture, plan=plan, frames=frames)
                finally:
                    self.in_shadow = False
                parity = STATE.compare_parity(owner_result, incremental_result)
                row["shadow_mode"] = "INCREMENTAL_REPLAY"
                row["shadow_counters"] = counters
                row["parity"] = parity
                row["parity_pass"] = bool(parity.get("parity"))
                if not row["parity_pass"]:
                    mismatch_path = self.mismatch_root / f"{self.cycle_id}_{capture.symbol}.json"
                    _atomic_json(mismatch_path, {"model": MODEL, "cycle_at": self.observed_at.isoformat(), "symbol": capture.symbol, "identity": dict(capture.identity), "plan": plan.as_dict(), "owner_result": owner_result, "incremental_result": incremental_result, "parity": parity})
                    _prune_mismatch_files(self.mismatch_root)
            else:
                row["shadow_mode"] = "CHECKPOINT_REFRESH_ONLY"
                row["shadow_counters"] = {"detected_generation_count": len(capture.detections), "finalized_generation_skipped": 0, "pending_generation_rechecked": 0, "new_generation_count": 0, "evaluated_generation_count": 0, "persistent_acceptance_call_count": 0, "generation_materialization_count": 0, "elapsed_ms": 0}
                row["parity"] = None
                row["parity_pass"] = None
                row["checkpoint_refresh_reason"] = plan.fallback_reason

            checkpoint = STATE.checkpoint_from_records(identity=capture.identity, records=records, baseline_prior=capture.base_prior, observed_at=self.observed_at)
            _atomic_json(self._checkpoint_path(capture.symbol), checkpoint)
            row["checkpoint_written"] = True
            row["checkpoint_digest"] = checkpoint.get("checkpoint_digest")
            row["checkpoint_finalized_generation_count"] = len(checkpoint.get("finalized_generation_ids") or [])
            row["checkpoint_pending_tail_generation_id"] = checkpoint.get("pending_tail_generation_id")
        except Exception as exc:
            self.in_shadow = False
            row.update({"shadow_mode": "ERROR_FAIL_OPEN", "parity": None, "parity_pass": None, "checkpoint_written": False, "error": f"{type(exc).__name__}:{exc}"})
            self.errors.append({"symbol": capture.symbol, "error": row["error"]})
        row["observer_elapsed_ms"] = int((time.monotonic() - started) * 1000)
        self.rows.append(row)
        if self.current is capture:
            self.current = None

    def finalize_current_frames(self, frames: Mapping[str, Any]) -> None:
        if self.current is not None:
            self.finalize_symbol(self.current, frames)

    def finish(self) -> dict[str, Any]:
        if self.current is not None and not self.current.finalized:
            self.current.owner_capture_error = "OWNER_SYMBOL_FINAL_CLEAR_NOT_OBSERVED"
            self._record_incomplete(self.current)
            self.current = None
        parity_rows = [row for row in self.rows if row.get("shadow_mode") == "INCREMENTAL_REPLAY"]
        parity_pass = [row for row in parity_rows if row.get("parity_pass") is True]
        mismatch_rows = [row for row in parity_rows if row.get("parity_pass") is False]
        refresh_rows = [row for row in self.rows if row.get("shadow_mode") == "CHECKPOINT_REFRESH_ONLY"]
        counters = [amap(row.get("shadow_counters")) for row in parity_rows]
        summary = {
            "model": MODEL, "schema_version": SCHEMA_VERSION, "execution_effect": EXECUTION_EFFECT,
            "output_owner": OUTPUT_OWNER, "live_owner": False, "full_replay_source_of_truth": True,
            "cycle_at": self.observed_at.isoformat(),
            "completed_symbol_count": sum(bool(row.get("owner_capture_complete")) for row in self.rows),
            "observer_error_count": len(self.errors), "incremental_plan_count": len(parity_rows),
            "checkpoint_refresh_count": len(refresh_rows), "parity_pass_count": len(parity_pass),
            "parity_mismatch_count": len(mismatch_rows), "parity_rate": (len(parity_pass) / len(parity_rows) if parity_rows else None),
            "finalized_generation_skipped_count": sum(int(row.get("finalized_generation_skipped") or 0) for row in counters),
            "pending_generation_rechecked_count": sum(int(row.get("pending_generation_rechecked") or 0) for row in counters),
            "new_generation_count": sum(int(row.get("new_generation_count") or 0) for row in counters),
            "incremental_evaluated_generation_count": sum(int(row.get("evaluated_generation_count") or 0) for row in counters),
            "incremental_persistent_acceptance_call_count": sum(int(row.get("persistent_acceptance_call_count") or 0) for row in counters),
            "incremental_generation_materialization_count": sum(int(row.get("generation_materialization_count") or 0) for row in counters),
            "incremental_shadow_elapsed_ms": sum(int(row.get("elapsed_ms") or 0) for row in counters),
            "observer_total_elapsed_ms": int((time.monotonic() - self.started) * 1000),
            "research_root": str(self.research_root), "checkpoint_schema_version": STATE.SCHEMA_VERSION,
            "checkpoint_state_model": STATE.MODEL, "strategy_qualification_changed": False,
            "risk_policy_changed": False, "room_policy_changed": False, "smc_policy_changed": False,
            "anti_chase_policy_changed": False, "freshness_policy_changed": False, "scheduler_policy_changed": False,
            "max_symbols_changed": False, "paper_output_changed": False, "telegram_changed": False, "live_order_changed": False,
            "errors": list(self.errors),
        }
        detail = {**summary, "rows": self.rows}
        try:
            _atomic_json(self.research_root / "latest.json", detail)
            _append_bounded_jsonl(self.research_root / "cycles.jsonl", {key: value for key, value in summary.items() if key != "errors"})
        except Exception as exc:
            summary["persistence_error"] = f"{type(exc).__name__}:{exc}"
        return summary


def _temporary_instrumentation(live: Any, observer: CycleObserver):
    originals = {
        "fetch": live.REPLAY.v6._fetch_frames,
        "detect": live.REPLAY.r2.detect_generation_triggers_full_horizon,
        "accept": live.REPLAY.v1.find_persistent_acceptance,
        "eval": live.REPLAY.r4.evaluate_generation,
        "decision": live.evaluate_fresh_generation_rearm,
        "feed": live._generation_feed_record,
    }

    def fetch(client: Any, symbol: str, start_at: datetime, end_at: datetime):
        frames, errors = originals["fetch"](client, symbol, start_at, end_at)
        if observer.in_shadow:
            return frames, errors
        if observer._client is None:
            core = live.REPLAY.v6.v5.v4._load_core(observer.target)
            observer.bind_core(client=client, config=core["CONFIG"])
        captured = CapturedFrames(frames, finalize=observer.finalize_current_frames)
        observer.begin_symbol(symbol=str(symbol).upper(), start_at=start_at, frames=captured)
        return captured, errors

    def detect(*args: Any, **kwargs: Any):
        rows = originals["detect"](*args, **kwargs)
        if not observer.in_shadow:
            observer.capture_detections(rows)
        return rows

    def accept(*args: Any, **kwargs: Any):
        result = originals["accept"](*args, **kwargs)
        if not observer.in_shadow:
            observer.capture_acceptance(trigger_at=kwargs.get("trigger_at"), next_generation_at=kwargs.get("next_generation_at"), acceptance=result if isinstance(result, Mapping) else None)
        return result

    def evaluate(*args: Any, **kwargs: Any):
        result = originals["eval"](*args, **kwargs)
        if not observer.in_shadow and isinstance(result, Mapping):
            observer.capture_evaluated(result)
        return result

    def decision(*args: Any, **kwargs: Any):
        result = originals["decision"](*args, **kwargs)
        if not observer.in_shadow:
            observer.capture_decision(result)
        return result

    def feed(*args: Any, **kwargs: Any):
        result = originals["feed"](*args, **kwargs)
        if not observer.in_shadow and isinstance(result, Mapping):
            observer.capture_feed(result)
        return result

    live.REPLAY.v6._fetch_frames = fetch
    live.REPLAY.r2.detect_generation_triggers_full_horizon = detect
    live.REPLAY.v1.find_persistent_acceptance = accept
    live.REPLAY.r4.evaluate_generation = evaluate
    live.evaluate_fresh_generation_rearm = decision
    live._generation_feed_record = feed
    return originals


def _restore_instrumentation(live: Any, originals: Mapping[str, Any]) -> None:
    live.REPLAY.v6._fetch_frames = originals["fetch"]
    live.REPLAY.r2.detect_generation_triggers_full_horizon = originals["detect"]
    live.REPLAY.v1.find_persistent_acceptance = originals["accept"]
    live.REPLAY.r4.evaluate_generation = originals["eval"]
    live.evaluate_fresh_generation_rearm = originals["decision"]
    live._generation_feed_record = originals["feed"]


def _observed_at(kwargs: Mapping[str, Any]) -> datetime:
    return ts(kwargs.get("observed_at")) or datetime.now(UTC)


def status_payload(live: Any | None = None) -> dict[str, Any]:
    base = {
        "model": MODEL, "schema_version": SCHEMA_VERSION, "execution_effect": EXECUTION_EFFECT,
        "output_owner": OUTPUT_OWNER, "live_owner": False, "full_replay_source_of_truth": True,
        "checkpoint_state_model": STATE.MODEL, "checkpoint_schema_version": STATE.SCHEMA_VERSION,
        "isolated_research_state": True, "second_full_replay_per_cycle": False,
        "second_market_data_fetch_per_cycle": False, "strategy_qualification_changed": False,
        "risk_policy_changed": False, "room_policy_changed": False, "smc_policy_changed": False,
        "anti_chase_policy_changed": False, "freshness_policy_changed": False, "scheduler_policy_changed": False,
        "max_symbols_changed": False, "paper_output_changed": False, "telegram_changed": False, "live_order_changed": False,
    }
    if live is not None:
        last = getattr(live, LAST_STATUS_ATTR, None)
        if isinstance(last, Mapping):
            base["last_cycle"] = dict(last)
    return base


def install(live: Any) -> dict[str, Any]:
    if getattr(live, PATCH_ATTR, False):
        return status_payload(live)
    original_run_cycle = live.run_cycle

    def run_cycle(*args: Any, **kwargs: Any):
        observer = None
        originals = None
        prep_error = None
        try:
            observer = CycleObserver(
                live=live, target=Path(kwargs["target"]), tracker=Path(kwargs["tracker"]), state_dir=Path(kwargs["state_dir"]),
                cutover_file=Path(kwargs["cutover_file"]), observed_at=_observed_at(kwargs),
                max_candidate_age_minutes=float(kwargs.get("max_candidate_age_minutes", 12.0)),
                acceptance_window_minutes=int(kwargs.get("acceptance_window_minutes", 180)),
                horizon_hours=float(kwargs.get("horizon_hours", 168.0)),
            )
            originals = _temporary_instrumentation(live, observer)
        except Exception as exc:
            observer = None
            originals = None
            prep_error = f"{type(exc).__name__}:{exc}"

        try:
            rc, status = original_run_cycle(*args, **kwargs)
        finally:
            if originals is not None:
                _restore_instrumentation(live, originals)

        out = dict(status) if isinstance(status, Mapping) else {}
        if observer is not None:
            try:
                summary = observer.finish()
            except Exception as exc:
                summary = {**status_payload(), "cycle_at": _observed_at(kwargs).isoformat(), "status": "ERROR_FAIL_OPEN", "observer_error_count": 1, "errors": [f"{type(exc).__name__}:{exc}"]}
        else:
            summary = {**status_payload(), "cycle_at": _observed_at(kwargs).isoformat(), "status": "PREP_ERROR_FAIL_OPEN", "observer_error_count": 1, "errors": [prep_error] if prep_error else []}
        setattr(live, LAST_STATUS_ATTR, summary)
        out["incremental_generation_shadow"] = summary
        return rc, out

    live.run_cycle = run_cycle
    setattr(live, PATCH_ATTR, True)
    setattr(live, LAST_STATUS_ATTR, None)
    return status_payload(live)
