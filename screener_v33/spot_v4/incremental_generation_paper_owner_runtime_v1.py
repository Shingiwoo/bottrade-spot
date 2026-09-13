from __future__ import annotations

"""Bounded runtime adapter for the Phase-D paper-owner canary.

Source-only in D4C.  The adapter preserves the existing live ``run_cycle`` and
intercepts only explicitly allowlisted symbols.  Non-canary symbols continue
through the untouched inline canonical owner.  Canary symbols are evaluated by
the validated v1.1 owner router and their final projection is injected back into
the existing inline owner control flow so downstream freeze/settle/Telegram
semantics remain owned by the existing engine.

If canary evaluation, checkpoint persistence, or projection preparation fails,
the detector returns the original full detection list and the existing inline
canonical owner runs for that symbol in the same cycle.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
import json
import os
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Mapping

from screener_v33.spot_v4 import incremental_generation_paper_owner_canary_v1_1 as CANARY
from screener_v33.spot_v4 import incremental_generation_state as STATE
from screener_v33.spot_v4 import mtf_entry_requalification_bridge_v1 as MTF_BRIDGE
from screener_v33.spot_v4 import pre_ready_quality_export_v1 as QUALITY_EXPORT

MODEL = "SPOT_V4_INCREMENTAL_GENERATION_PAPER_OWNER_RUNTIME_CANARY_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "PAPER_OWNER_BOUNDED_CANARY_SOURCE_ONLY_NOT_INSTALLED"
PRODUCTION_INSTALLED = False
LIVE_OWNER = False
DEFAULT_ENABLED = False
DEFAULT_MAX_CANARY_SYMBOLS = 3
DEFAULT_MAX_FULL_OWNER_SYMBOLS = 60
FULL_SELECTED_UNIVERSE_ENV = "SPOT_V4_INCREMENTAL_OWNER_FULL_SELECTED_UNIVERSE_ENABLED"
RESEARCH_DIRNAME = "spot_v4_incremental_generation_paper_owner_canary_v1"
PATCH_ATTR = "_spot_v4_incremental_generation_paper_owner_runtime_v1_installed"
LAST_STATUS_ATTR = "_spot_v4_incremental_generation_paper_owner_runtime_v1_last_status"
DEFAULT_MTF_BRIDGE_MAX_AGE_MINUTES = 90.0
DEFAULT_MTF_BRIDGE_MAX_LEAD_MINUTES = 360.0


def _truthy(value: Any) -> bool:
    return str(value or "").strip().lower() in {"1", "true", "yes", "on", "enabled"}


def _load_json(path: Path) -> Mapping[str, Any] | None:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return payload if isinstance(payload, Mapping) else None


def _float_env(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, str(default)))
    except (TypeError, ValueError):
        return float(default)


def mtf_bridge_state_path(runtime_root: Path) -> Path:
    configured = os.environ.get("SPOT_V4_MTF_ENTRY_BRIDGE_STATE")
    if configured:
        return Path(configured)
    return Path(runtime_root) / "research" / "mtf_lifecycle_telegram_v2.json"


def requalify_owner_evaluation(
    evaluated: Mapping[str, Any],
    candidate: Mapping[str, Any] | None,
    acceptance: Mapping[str, Any] | None,
    *,
    max_lead_minutes: float = DEFAULT_MTF_BRIDGE_MAX_LEAD_MINUTES,
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """Apply the existing MTF bridge inside the active incremental PAPER owner.

    This is not direct MTF -> READY authority.  It only makes the incremental
    owner use the same causal trigger/target-aware geometry already used by the
    legacy rearm owner before Generation Rearm V2 recomputes all final gates.
    """
    decision_at = None
    if isinstance(acceptance, Mapping):
        decision_at = acceptance.get("accepted_at")
    if decision_at in (None, ""):
        decision_at = evaluated.get("trigger_at")
    return MTF_BRIDGE.requalify_trigger(
        evaluated,
        candidate if isinstance(candidate, Mapping) else None,
        decision_at=decision_at,
        max_lead_minutes=max(1.0, float(max_lead_minutes)),
    )


def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temp.write_text(
        json.dumps(dict(payload), ensure_ascii=False, sort_keys=True, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    os.replace(temp, path)


def _checkpoint_continuity_identity(
    checkpoint: Mapping[str, Any] | None,
    proposed_identity: Mapping[str, Any],
) -> tuple[dict[str, Any], bool]:
    """Reuse an already-valid checkpoint lineage without weakening safety.

    Existing checkpoints were created before immutable discovery-origin
    metadata existed.  Their lineage_id and scan_anchor_at are already the
    authoritative identifiers for finalized detection fingerprints.

    Reuse only those two stored identity components.  Symbol, cutover,
    previous terminal, strategy version and detector contract are rebuilt from
    the current proposed identity.  The complete checkpoint must then validate
    successfully.  Any mismatch/corruption remains fail-closed.
    """
    proposed = dict(proposed_identity)

    if not isinstance(checkpoint, Mapping):
        return proposed, False

    stored = checkpoint.get("identity")

    if not isinstance(stored, Mapping):
        return proposed, False

    try:
        continuity = STATE.make_identity(
            symbol=proposed.get("symbol"),
            lineage_id=stored.get("lineage_id"),
            scan_anchor_at=stored.get("scan_anchor_at"),
            cutover_at=proposed.get("cutover_at"),
            previous_terminal_at=proposed.get("previous_terminal_at"),
            strategy_version=proposed.get("strategy_version"),
            detector_contract=proposed.get("detector_contract"),
        )
    except (TypeError, ValueError):
        return proposed, False

    valid, _reason = STATE.validate_checkpoint(
        checkpoint,
        continuity,
    )

    if not valid:
        return proposed, False

    return continuity, True


@dataclass(frozen=True)
class RuntimeSelection:
    enabled_symbols: tuple[str, ...]
    max_symbols: int
    full_selected_universe: bool = False
    ownership_mode: str = "BOUNDED_CANARY"

    def contains(self, symbol: str) -> bool:
        if self.full_selected_universe:
            return True
        return str(symbol).upper() in set(self.enabled_symbols)

    def as_dict(self) -> dict[str, Any]:
        return {
            "enabled_symbols": list(self.enabled_symbols),
            "max_symbols": self.max_symbols,
            "full_selected_universe": self.full_selected_universe,
            "ownership_mode": self.ownership_mode,
        }


def selection_from_environment() -> tuple[bool, RuntimeSelection]:
    canary_enabled = _truthy(
        os.environ.get("SPOT_V4_INCREMENTAL_OWNER_CANARY_ENABLED")
    )
    full_selected_universe = _truthy(
        os.environ.get(FULL_SELECTED_UNIVERSE_ENV)
    )

    raw = os.environ.get(
        "SPOT_V4_INCREMENTAL_OWNER_CANARY_SYMBOLS",
        "",
    )
    symbols = [
        part.strip()
        for part in raw.split(",")
        if part.strip()
    ]

    if full_selected_universe:
        if canary_enabled or symbols:
            raise RuntimeError(
                "FULL_SELECTED_UNIVERSE_CONFLICTS_WITH_CANARY_CONFIGURATION"
            )

        return True, RuntimeSelection(
            enabled_symbols=(),
            max_symbols=DEFAULT_MAX_FULL_OWNER_SYMBOLS,
            full_selected_universe=True,
            ownership_mode="FULL_SELECTED_UNIVERSE",
        )

    canary = CANARY.make_selection(
        symbols,
        max_symbols=DEFAULT_MAX_CANARY_SYMBOLS,
    )

    if canary_enabled and not canary.enabled_symbols:
        raise RuntimeError(
            "CANARY_ENABLED_REQUIRES_EXPLICIT_SYMBOL_ALLOWLIST"
        )

    return canary_enabled, RuntimeSelection(
        enabled_symbols=tuple(canary.enabled_symbols),
        max_symbols=canary.max_symbols,
        full_selected_universe=False,
        ownership_mode="BOUNDED_CANARY",
    )


def validate_runtime_scope(
    selection: RuntimeSelection,
    max_symbols: int,
) -> None:
    if not selection.full_selected_universe:
        return

    requested = max(
        1,
        int(max_symbols),
    )

    if requested > selection.max_symbols:
        raise RuntimeError(
            "FULL_SELECTED_UNIVERSE_MAX_SYMBOLS_EXCEEDED:"
            f"{requested}>{selection.max_symbols}"
        )


def status_payload(live: Any | None = None) -> dict[str, Any]:
    payload = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "production_installed": PRODUCTION_INSTALLED,
        "live_owner": LIVE_OWNER,
        "default_enabled": DEFAULT_ENABLED,
        "default_max_canary_symbols": DEFAULT_MAX_CANARY_SYMBOLS,
        "default_max_full_owner_symbols": DEFAULT_MAX_FULL_OWNER_SYMBOLS,
        "full_selected_universe_available": True,
        "full_selected_universe_env": FULL_SELECTED_UNIVERSE_ENV,
        "canary_router_model": CANARY.MODEL,
        "independent_canonical_fallback_model": CANARY.CANONICAL.MODEL,
        "non_canary_owner": "UNTOUCHED_INLINE_CANONICAL_OWNER",
        "interceptor_exception_fallback": "UNTOUCHED_INLINE_CANONICAL_OWNER",
        "checkpoint_write_failure_fallback": "UNTOUCHED_INLINE_CANONICAL_OWNER",
        "strategy_qualification_changed": False,
        "risk_policy_changed": False,
        "room_policy_changed": False,
        "smc_policy_changed": False,
        "anti_chase_policy_changed": False,
        "freshness_policy_changed": False,
        "scheduler_policy_changed": False,
        "fair_policy_changed": False,
        "max_symbols_changed": False,
        "telegram_policy_changed": False,
        "live_order_changed": False,
    }
    if live is not None:
        last = getattr(live, LAST_STATUS_ATTR, None)
        if isinstance(last, Mapping):
            payload["last_cycle"] = dict(last)
    return payload


@dataclass(frozen=True)
class ProjectionSpec:
    kind: str
    generation_id: str | None
    trigger_at: Any
    accepted_at: Any
    strategy_ready: bool
    qualified: bool
    rearm_state: str | None
    blockers: tuple[str, ...]
    plan_snapshot_id: str | None
    latest_feed: Mapping[str, Any] | None


def projection_spec(result: Mapping[str, Any]) -> ProjectionSpec:
    stage = result.get("latest_stage") if isinstance(result.get("latest_stage"), Mapping) else None
    feed = result.get("latest_feed") if isinstance(result.get("latest_feed"), Mapping) else None
    prior = result.get("prior_after") if isinstance(result.get("prior_after"), Mapping) else {}
    if stage is None:
        return ProjectionSpec(
            kind="NONE",
            generation_id=None,
            trigger_at=None,
            accepted_at=None,
            strategy_ready=False,
            qualified=False,
            rearm_state=None,
            blockers=(),
            plan_snapshot_id=None,
            latest_feed=None,
        )
    state = str(stage.get("state") or "")
    supported = {
        "V4_WATCH",
        "V4_ARMED",
        "V4_BLOCKED_CURRENT_GENERATION",
        "V4_READY_STALE_NOT_FROZEN",
        "V4_SHADOW_READY",
    }
    if state not in supported:
        raise RuntimeError(f"CANARY_PROJECTION_STATE_UNSUPPORTED:{state}")
    accepted_at = result.get("accepted_at")
    trigger_at = accepted_at if state != "V4_WATCH" else stage.get("trigger_at")
    blockers_raw = prior.get("blockers") if isinstance(prior.get("blockers"), list) else stage.get("blockers")
    blockers = tuple(str(item) for item in (blockers_raw or []))
    return ProjectionSpec(
        kind=state,
        generation_id=str(result.get("generation_id") or stage.get("generation_id") or "") or None,
        trigger_at=trigger_at,
        accepted_at=accepted_at,
        strategy_ready=bool(result.get("strategy_ready")),
        qualified=bool(result.get("qualified")),
        rearm_state=str(result.get("rearm_state")) if result.get("rearm_state") is not None else None,
        blockers=blockers,
        plan_snapshot_id=str(result.get("plan_snapshot_id")) if result.get("plan_snapshot_id") is not None else None,
        latest_feed=dict(feed) if isinstance(feed, Mapping) else None,
    )


class _CycleInterceptor:
    def __init__(
        self,
        *,
        live: Any,
        selection: RuntimeSelection,
        target: Path,
        tracker: Path,
        state_dir: Path,
        cutover_file: Path,
        observed_at: datetime,
        max_candidate_age_minutes: float,
        acceptance_window_minutes: int,
        horizon_hours: float,
    ) -> None:
        self.live = live
        self.selection = selection
        self.target = Path(target).resolve()
        self.tracker = Path(tracker).resolve()
        self.state_dir = Path(state_dir).resolve()
        self.runtime_root = self.state_dir.parent
        self.research_root = self.runtime_root / "research" / RESEARCH_DIRNAME
        self.checkpoint_root = self.research_root / "checkpoints"
        self.quality_export_root = (
            self.runtime_root
            / "research"
            / QUALITY_EXPORT.RESEARCH_DIRNAME
        )
        self.cutover = live.read_cutover(cutover_file)
        self.observed_at = observed_at
        self.max_candidate_age_minutes = max(1.0, float(max_candidate_age_minutes))
        self.acceptance_window_minutes = max(20, int(acceptance_window_minutes))
        self.horizon_hours = max(1.0, float(horizon_hours))
        rows = live.tracker_rows(self.tracker)
        self.observations = live.canonical_continuation_observations(rows)
        mtf_payload = _load_json(mtf_bridge_state_path(self.runtime_root)) or {}
        self.mtf_candidates = MTF_BRIDGE.active_entry_candidates(
            mtf_payload,
            now=self.observed_at,
            max_age_minutes=max(
                1.0,
                _float_env(
                    "SPOT_V4_MTF_ENTRY_BRIDGE_MAX_AGE_MINUTES",
                    DEFAULT_MTF_BRIDGE_MAX_AGE_MINUTES,
                ),
            ),
        )
        self.current: dict[str, Any] | None = None
        self.rows: list[dict[str, Any]] = []
        self.errors: list[dict[str, Any]] = []
        self.inline_fallback_count = 0
        self.control_symbol_count = 0
        self.incremental_symbol_count = 0
        self.full_fallback_symbol_count = 0
        self.checkpoint_write_count = 0
        self.mode_counts: dict[str, int] = {}
        self.fallback_reason_counts: dict[str, int] = {}
        self.quality_export_created_count = 0
        self.quality_export_duplicate_count = 0
        self.quality_export_skipped_count = 0
        self.quality_export_error_count = 0
        self.quality_export_errors: list[dict[str, Any]] = []
        self.mtf_trigger_requalified_count = 0
        self.mtf_strategy_ready_recomputed_count = 0
        self.mtf_target_aware_geometry_applied_count = 0
        self.originals: dict[str, Any] = {}
        core = live.REPLAY.v6.v5.v4._load_core(self.target)
        self.config = core["CONFIG"]

    def checkpoint_path(self, symbol: str) -> Path:
        return self.checkpoint_root / f"{symbol.upper()}.json"

    def _begin(self, *, client: Any, symbol: str, start_at: Any, frames: Mapping[str, Any]) -> None:
        self.current = {
            "client": client,
            "symbol": str(symbol).upper(),
            "start_at": start_at,
            "frames": frames,
            "synthetic": False,
            "spec": None,
            "result": None,
            "last_acceptance": None,
            "last_evaluated": None,
            "last_rearm_current": None,
        }

    def _canonical_inline(self, symbol: str, reason: str, detections: list[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
        self.inline_fallback_count += 1
        self.errors.append({"symbol": symbol, "error": reason, "fallback": "UNTOUCHED_INLINE_CANONICAL_OWNER"})
        if self.current is not None:
            self.current["synthetic"] = False
            self.current["spec"] = None
        return detections

    def _prepare_canary(self, detections: list[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
        if self.current is None:
            return detections
        symbol = str(self.current["symbol"])
        if not self.selection.contains(symbol):
            self.control_symbol_count += 1
            return detections
        observation = self.observations.get(symbol)
        if not isinstance(observation, Mapping):
            return self._canonical_inline(symbol, "CANARY_OBSERVATION_MISSING", detections)
        try:
            _active, settlement = self.live.active_snapshot_for_symbol(self.state_dir, symbol)
            previous_terminal = self.live.terminal_at(settlement)

            # New lineages use the true historical origin that is independent
            # of the continuation 72h retention window.
            immutable_discovered_at = (
                observation.get("immutable_origin_first_discovered_at")
                or observation.get("first_discovered_at")
            )
            identity_observation = dict(observation)
            identity_observation["first_discovered_at"] = immutable_discovered_at

            proposed_anchor = self.live.discovery_anchor(
                identity_observation,
                self.cutover,
            )
            proposed_lineage_id = self.live.stable_lineage_id(
                symbol=symbol,
                origin_id=(
                    observation.get("immutable_origin_observation_id")
                    or observation.get("origin_observation_id")
                    or symbol
                ),
                origin_at=immutable_discovered_at or proposed_anchor,
            )
            proposed_identity = STATE.make_identity(
                symbol=symbol,
                lineage_id=proposed_lineage_id,
                scan_anchor_at=proposed_anchor,
                cutover_at=self.cutover,
                previous_terminal_at=previous_terminal,
            )

            checkpoint = _load_json(self.checkpoint_path(symbol))

            # Legacy checkpoint compatibility is deliberately narrower than an
            # identity migration.  A fully valid existing checkpoint keeps its
            # own lineage_id + scan_anchor_at so its historical detection
            # fingerprints remain unchanged.  All other identity components
            # must still match the current contract.
            identity, checkpoint_identity_reused = (
                _checkpoint_continuity_identity(
                    checkpoint,
                    proposed_identity,
                )
            )
            lineage_id = str(
                identity.get("lineage_id")
                or proposed_lineage_id
            )

            start_at = self.current["start_at"]
            baseline = {
                "generation_id": self.live.stable_id("V4-LIVE-BASE", symbol, start_at.isoformat()),
                "state": "BLOCKED_BASELINE_FOR_FRESH_GENERATION",
                "blocked_at": start_at.isoformat(),
                "blockers": [],
            }
            payload = CANARY.execute_symbol(
                selection=self.selection,
                live=self.live,
                target_root=self.target,
                observed_at=self.observed_at,
                cutover=self.cutover,
                max_candidate_age_minutes=self.max_candidate_age_minutes,
                acceptance_window_minutes=self.acceptance_window_minutes,
                horizon_hours=self.horizon_hours,
                client=self.current["client"],
                config=self.config,
                symbol=symbol,
                observation=observation,
                lineage_id=lineage_id,
                detections=detections,
                frames=self.current["frames"],
                identity=identity,
                baseline_prior=baseline,
                checkpoint=checkpoint,
            )
            result = payload.get("result")
            checkpoint_out = payload.get("checkpoint")
            if not isinstance(result, Mapping):
                raise RuntimeError("CANARY_RESULT_REQUIRED")
            if not isinstance(checkpoint_out, Mapping):
                raise RuntimeError("CANARY_CHECKPOINT_REQUIRED")

            # Projection compatibility must be proven before checkpoint state is
            # advanced.  If projection preparation fails, the same-cycle inline
            # canonical fallback owns output and the prior checkpoint remains
            # authoritative for the next cycle.
            spec = projection_spec(result)

            valid, reason = STATE.validate_checkpoint(checkpoint_out, identity)
            if not valid:
                raise RuntimeError(f"CANARY_CHECKPOINT_INVALID:{reason}")
            _atomic_json(self.checkpoint_path(symbol), checkpoint_out)
            self.checkpoint_write_count += 1

            quality_export_status = "NOT_APPLICABLE"

            if spec.kind in QUALITY_EXPORT.PRE_READY_STATES:
                try:
                    evaluated_snapshot = self.current.get("last_evaluated") if self.current is not None else None
                    acceptance_snapshot = self.current.get("last_acceptance") if self.current is not None else None
                    rearm_current_snapshot = self.current.get("last_rearm_current") if self.current is not None else None

                    if not isinstance(evaluated_snapshot, Mapping):
                        self.quality_export_skipped_count += 1
                        quality_export_status = "SKIPPED_NO_EVALUATED_SNAPSHOT"
                    else:
                        record = QUALITY_EXPORT.build_record(
                            symbol=symbol,
                            state=spec.kind,
                            generation_id=spec.generation_id or "",
                            trigger_at=spec.trigger_at,
                            accepted_at=spec.accepted_at,
                            rearm_state=spec.rearm_state,
                            blockers=list(spec.blockers),
                            owner_mode=str(payload.get("mode") or "UNKNOWN"),
                            fallback_reason=payload.get("fallback_reason"),
                            evaluated=evaluated_snapshot,
                            acceptance=acceptance_snapshot if isinstance(acceptance_snapshot, Mapping) else {},
                            rearm_current=rearm_current_snapshot if isinstance(rearm_current_snapshot, Mapping) else {},
                        )

                        if record is None:
                            self.quality_export_skipped_count += 1
                            quality_export_status = "SKIPPED_NOT_EXPORTABLE"
                        elif QUALITY_EXPORT.write_once(self.quality_export_root, record):
                            self.quality_export_created_count += 1
                            quality_export_status = "CREATED"
                        else:
                            self.quality_export_duplicate_count += 1
                            quality_export_status = "DUPLICATE"

                except Exception as export_exc:
                    self.quality_export_error_count += 1
                    self.quality_export_errors.append(
                        {
                            "symbol": symbol,
                            "state": spec.kind,
                            "generation_id": spec.generation_id,
                            "error": f"{type(export_exc).__name__}:{export_exc}",
                        }
                    )
                    quality_export_status = "ERROR_NON_BLOCKING"

            mode = str(payload.get("mode") or "UNKNOWN")
            fallback_reason = payload.get("fallback_reason")
            self.mode_counts[mode] = self.mode_counts.get(mode, 0) + 1
            if fallback_reason:
                key = str(fallback_reason)
                self.fallback_reason_counts[key] = self.fallback_reason_counts.get(key, 0) + 1
            if mode == "INCREMENTAL_REPLAY":
                self.incremental_symbol_count += 1
            elif mode == "FULL_REPLAY_FALLBACK":
                self.full_fallback_symbol_count += 1
            self.rows.append({
                "symbol": symbol,
                "mode": mode,
                "fallback_reason": fallback_reason,
                "checkpoint_valid": True,
                "checkpoint_identity_reused": checkpoint_identity_reused,
                "projection_kind": spec.kind,
                "quality_export_status": quality_export_status,
                "counters": dict(payload.get("counters") or {}),
            })
            self.current.update({"synthetic": True, "spec": spec, "result": dict(result)})
            if spec.kind == "NONE":
                return []
            synthetic_trigger = spec.trigger_at or spec.accepted_at or self.observed_at
            return [{"trigger_at": synthetic_trigger, "breakout_level": None, "higher_low": {}}]
        except Exception as exc:
            return self._canonical_inline(symbol, f"{type(exc).__name__}:{exc}", detections)

    def install(self) -> None:
        live = self.live
        self.originals = {
            "fetch": live.REPLAY.v6._fetch_frames,
            "detect": live.REPLAY.r2.detect_generation_triggers_full_horizon,
            "accept": live.REPLAY.v1.find_persistent_acceptance,
            "materialize": live.REPLAY.v1._generation_at_acceptance,
            "evaluate": live.REPLAY.r4.evaluate_generation,
            "build_current": live.REPLAY.build_rearm_current,
            "decision": live.evaluate_fresh_generation_rearm,
            "generation_id": live.stable_generation_id,
            "plan_id": live.stable_plan_snapshot_id,
            "feed": live._generation_feed_record,
            "fresh": live.candidate_is_fresh,
        }

        def fetch(client: Any, symbol: str, start_at: Any, end_at: Any):
            frames, errors = self.originals["fetch"](client, symbol, start_at, end_at)
            self._begin(client=client, symbol=symbol, start_at=start_at, frames=frames)
            return frames, errors

        def detect(*args: Any, **kwargs: Any):
            rows = self.originals["detect"](*args, **kwargs)
            detections = [dict(row) for row in rows if isinstance(row, Mapping)]
            return self._prepare_canary(detections)

        def _spec() -> ProjectionSpec | None:
            if self.current is None or not bool(self.current.get("synthetic")):
                return None
            value = self.current.get("spec")
            return value if isinstance(value, ProjectionSpec) else None

        def accept(*args: Any, **kwargs: Any):
            spec = _spec()
            if spec is None:
                value = self.originals["accept"](*args, **kwargs)
                if self.current is not None and isinstance(value, Mapping):
                    self.current["last_acceptance"] = dict(value)
                return value
            if spec.kind == "V4_WATCH":
                return None
            return {"accepted_at": spec.accepted_at or spec.trigger_at}

        def materialize(*args: Any, **kwargs: Any):
            spec = _spec()
            if spec is None:
                return self.originals["materialize"](*args, **kwargs)
            return {"trigger_at": spec.accepted_at or spec.trigger_at, "breakout_level": None, "higher_low": {}}

        def evaluate(*args: Any, **kwargs: Any):
            spec = _spec()
            if spec is None:
                value = self.originals["evaluate"](*args, **kwargs)
                if self.current is not None and isinstance(value, Mapping):
                    symbol = str(self.current.get("symbol") or "").upper()
                    candidate = self.mtf_candidates.get(symbol)
                    acceptance = self.current.get("last_acceptance")
                    bridged, provenance = requalify_owner_evaluation(
                        value,
                        candidate if isinstance(candidate, Mapping) else None,
                        acceptance if isinstance(acceptance, Mapping) else None,
                        max_lead_minutes=_float_env(
                            "SPOT_V4_MTF_ENTRY_BRIDGE_MAX_LEAD_MINUTES",
                            DEFAULT_MTF_BRIDGE_MAX_LEAD_MINUTES,
                        ),
                    )
                    if provenance:
                        if provenance.get("trigger_override_applied"):
                            self.mtf_trigger_requalified_count += 1
                        if provenance.get("strategy_ready_recomputed"):
                            self.mtf_strategy_ready_recomputed_count += 1
                        geometry = provenance.get("target_aware_entry_geometry")
                        if isinstance(geometry, Mapping) and geometry.get("applied"):
                            self.mtf_target_aware_geometry_applied_count += 1
                    value = bridged
                    self.current["last_evaluated"] = dict(value)
                return value
            feed = spec.latest_feed if isinstance(spec.latest_feed, Mapping) else {}
            return {
                "trigger_at": spec.accepted_at or spec.trigger_at,
                "breakout_level": None,
                "higher_low": {},
                "strategy_ready_executable_shadow": spec.strategy_ready,
                "entry_reference": feed.get("entry_reference"),
                "research_plan": {
                    "entry_reference": feed.get("entry_reference"),
                    "invalid_below": feed.get("invalid_below"),
                    "tp1": feed.get("tp1"),
                },
                "execution_support": {"selected": {"invalid_below": feed.get("invalid_below"), "source": "CANARY_PROJECTION"}},
            }

        def build_current(*args: Any, **kwargs: Any):
            spec = _spec()
            if spec is None:
                value = self.originals["build_current"](*args, **kwargs)
                if self.current is not None and isinstance(value, Mapping):
                    self.current["last_rearm_current"] = dict(value)
                return value
            return {"canary_projection": True}

        def decision(*args: Any, **kwargs: Any):
            spec = _spec()
            if spec is None:
                return self.originals["decision"](*args, **kwargs)
            return SimpleNamespace(
                qualified=spec.qualified,
                state=spec.rearm_state,
                blockers=list(spec.blockers),
                as_dict=lambda: {
                    "qualified": spec.qualified,
                    "state": spec.rearm_state,
                    "blockers": list(spec.blockers),
                },
            )

        def generation_id(*args: Any, **kwargs: Any):
            spec = _spec()
            if spec is None or not spec.generation_id:
                return self.originals["generation_id"](*args, **kwargs)
            event = str(kwargs.get("event") or "")
            if spec.kind == "V4_WATCH" and event == "STRUCTURE_TRIGGER":
                return spec.generation_id
            if spec.kind != "V4_WATCH" and event == "CONTINUATION_ACCEPTANCE":
                return spec.generation_id
            return self.originals["generation_id"](*args, **kwargs)

        def plan_id(*args: Any, **kwargs: Any):
            spec = _spec()
            if spec is None or spec.plan_snapshot_id is None:
                return self.originals["plan_id"](*args, **kwargs)
            return spec.plan_snapshot_id

        def feed(*args: Any, **kwargs: Any):
            spec = _spec()
            if spec is None:
                return self.originals["feed"](*args, **kwargs)
            return dict(spec.latest_feed) if isinstance(spec.latest_feed, Mapping) else {}

        def fresh(*args: Any, **kwargs: Any):
            spec = _spec()
            if spec is None:
                return self.originals["fresh"](*args, **kwargs)
            return bool(spec.qualified and spec.latest_feed is not None)

        live.REPLAY.v6._fetch_frames = fetch
        live.REPLAY.r2.detect_generation_triggers_full_horizon = detect
        live.REPLAY.v1.find_persistent_acceptance = accept
        live.REPLAY.v1._generation_at_acceptance = materialize
        live.REPLAY.r4.evaluate_generation = evaluate
        live.REPLAY.build_rearm_current = build_current
        live.evaluate_fresh_generation_rearm = decision
        live.stable_generation_id = generation_id
        live.stable_plan_snapshot_id = plan_id
        live._generation_feed_record = feed
        live.candidate_is_fresh = fresh

    def restore(self) -> None:
        if not self.originals:
            return
        live = self.live
        live.REPLAY.v6._fetch_frames = self.originals["fetch"]
        live.REPLAY.r2.detect_generation_triggers_full_horizon = self.originals["detect"]
        live.REPLAY.v1.find_persistent_acceptance = self.originals["accept"]
        live.REPLAY.v1._generation_at_acceptance = self.originals["materialize"]
        live.REPLAY.r4.evaluate_generation = self.originals["evaluate"]
        live.REPLAY.build_rearm_current = self.originals["build_current"]
        live.evaluate_fresh_generation_rearm = self.originals["decision"]
        live.stable_generation_id = self.originals["generation_id"]
        live.stable_plan_snapshot_id = self.originals["plan_id"]
        live._generation_feed_record = self.originals["feed"]
        live.candidate_is_fresh = self.originals["fresh"]

    def summary(self) -> dict[str, Any]:
        return {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "execution_effect": EXECUTION_EFFECT,
            "cycle_at": self.observed_at.isoformat(),
            "enabled_symbols": list(self.selection.enabled_symbols),
            "configured_symbols": list(self.selection.enabled_symbols),
            "ownership_mode": self.selection.ownership_mode,
            "full_selected_universe": self.selection.full_selected_universe,
            "ownership_scope": (
                "DYNAMIC_SELECTED_UNIVERSE_PRE_OWNER_EVALUABLE"
                if self.selection.full_selected_universe
                else "EXPLICIT_BOUNDED_CANARY_ALLOWLIST"
            ),
            "max_canary_symbols": (
                self.selection.max_symbols
                if not self.selection.full_selected_universe
                else DEFAULT_MAX_CANARY_SYMBOLS
            ),
            "max_owner_symbols": self.selection.max_symbols,
            "owner_row_symbols": [
                str(row.get("symbol") or "").upper()
                for row in self.rows
                if isinstance(row, Mapping)
            ],
            "control_symbol_count": self.control_symbol_count,
            "incremental_symbol_count": self.incremental_symbol_count,
            "full_replay_fallback_symbol_count": self.full_fallback_symbol_count,
            "inline_canonical_fallback_symbol_count": self.inline_fallback_count,
            "checkpoint_write_count": self.checkpoint_write_count,
            "pre_ready_quality_export_root": str(self.quality_export_root),
            "pre_ready_quality_export_created_count": self.quality_export_created_count,
            "pre_ready_quality_export_duplicate_count": self.quality_export_duplicate_count,
            "pre_ready_quality_export_skipped_count": self.quality_export_skipped_count,
            "pre_ready_quality_export_error_count": self.quality_export_error_count,
            "pre_ready_quality_export_errors": list(self.quality_export_errors),
            "mtf_entry_bridge": {
                "model": MTF_BRIDGE.MODEL,
                "schema_version": MTF_BRIDGE.SCHEMA_VERSION,
                "authority": "OWNER_PRE_REARM_REQUALIFICATION_ONLY",
                "state_path": str(mtf_bridge_state_path(self.runtime_root)),
                "active_entry_candidate_count": len(self.mtf_candidates),
                "trigger_requalified_count": self.mtf_trigger_requalified_count,
                "strategy_ready_recomputed_count": self.mtf_strategy_ready_recomputed_count,
                "target_aware_geometry_applied_count": self.mtf_target_aware_geometry_applied_count,
                "direct_mtf_to_ready": False,
                "live_order_change": False,
            },
            "mode_counts": dict(sorted(self.mode_counts.items())),
            "fallback_reason_counts": dict(sorted(self.fallback_reason_counts.items())),
            "interceptor_error_count": len(self.errors),
            "errors": list(self.errors),
            "rows": list(self.rows),
            "non_canary_owner": (
                "NONE_FOR_SELECTED_UNIVERSE_PRE_OWNER_EVALUABLE_SYMBOLS"
                if self.selection.full_selected_universe
                else "UNTOUCHED_INLINE_CANONICAL_OWNER"
            ),
            "phase_c_observer_active": False,
            "strategy_qualification_changed": False,
            "risk_policy_changed": False,
            "room_policy_changed": False,
            "smc_policy_changed": False,
            "anti_chase_policy_changed": False,
            "freshness_policy_changed": False,
            "scheduler_policy_changed": False,
            "fair_policy_changed": False,
            "max_symbols_changed": False,
            "telegram_policy_changed": False,
            "live_order_changed": False,
        }


def install(live: Any, *, selection: CANARY.CanarySelection) -> dict[str, Any]:
    if getattr(live, PATCH_ATTR, False):
        return status_payload(live)
    original_run_cycle = live.run_cycle

    def run_cycle(*args: Any, **kwargs: Any):
        observed_at = kwargs.get("observed_at")
        if not isinstance(observed_at, datetime):
            observed_at = datetime.now(UTC)

        validate_runtime_scope(
            selection,
            int(kwargs.get("max_symbols", DEFAULT_MAX_FULL_OWNER_SYMBOLS)),
        )

        interceptor = _CycleInterceptor(
            live=live,
            selection=selection,
            target=Path(kwargs["target"]),
            tracker=Path(kwargs["tracker"]),
            state_dir=Path(kwargs["state_dir"]),
            cutover_file=Path(kwargs["cutover_file"]),
            observed_at=observed_at,
            max_candidate_age_minutes=float(kwargs.get("max_candidate_age_minutes", 12.0)),
            acceptance_window_minutes=int(kwargs.get("acceptance_window_minutes", 180)),
            horizon_hours=float(kwargs.get("horizon_hours", 168.0)),
        )
        interceptor.install()
        try:
            rc, status = original_run_cycle(*args, **kwargs)
        finally:
            interceptor.restore()
        summary = interceptor.summary()
        setattr(live, LAST_STATUS_ATTR, summary)
        out = dict(status) if isinstance(status, Mapping) else {}
        out["paper_owner_canary"] = summary
        return rc, out

    live.run_cycle = run_cycle
    setattr(live, PATCH_ATTR, True)
    setattr(live, LAST_STATUS_ATTR, None)
    return status_payload(live)
