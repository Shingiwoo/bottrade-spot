#!/usr/bin/env python3
from __future__ import annotations

"""SPOT V4.0.0-rc1 paper READY owner.

The V4-owned discovery journal is the only symbol source. This wrapper reuses
the already-regressed V4 generation-rearm qualification engine, but changes its
ownership contract from challenger shadow to the active V4 paper cohort:

* no v3.3.35 runtime tracker or mutable state is consumed;
* every recent V4-discovered lineage is eligible for V4 rearm evaluation; legacy
  WATCH/ARMED state is not an admission requirement;
* generation-scoped rearm and fresh room/risk/SMC/anti-chase revalidation stay
  unchanged;
* a qualified V4 generation becomes the canonical READY of the V4 paper cohort,
  is frozen before outcome evidence, and is settled by the V4 paper ledger;
* live Binance order eligibility remains false.
"""

import argparse
from datetime import UTC, datetime, timedelta
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
from typing import Any, Mapping

_SCRIPT_ROOT = Path(__file__).resolve().parents[1]
if str(_SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_ROOT))
from screener_v33.config import is_excluded_spot_symbol
from screener_v33.spot_v4 import ready_authority_cutover_v1 as READY_AUTHORITY

MODEL = "SPOT_V4_RC1_PAPER_REARM_OWNER_V1"
VERSION = "4.0.0-rc1-paper"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "PAPER_ONLY"
DISCOVERY_POLICY = "V4_NATIVE_FRESH_STATE_INHERITED_VALIDATED_DISCOVERY"
UNIVERSE_POLICY = "ALL_RECENT_V4_DISCOVERED_LEGACY_WATCH_NOT_REQUIRED"
SCHEDULER_LEDGER_MODEL = "SPOT_V4_SCHEDULER_POINT_IN_TIME_LEDGER_V1"
SCHEDULER_LEDGER_SCHEMA_VERSION = "1.0.0"
SCHEDULER_LEDGER_FILENAME = "scheduler_selection_v1.jsonl"
SCHEDULER_SELECTION_POLICY = "EXACT_RC1_PRE_CAP_PRIORITY_RANKING"
GENERATION_EPISODE_MODEL = "SPOT_V4_GENERATION_EPISODE_SCHEDULER_BRIDGE_V1"
GENERATION_EPISODE_SCHEMA_VERSION = "1.0.0"
GENERATION_EPISODE_DIRNAME = "spot_v4_generation_episode_scheduler_bridge_v1"
GENERATION_EPISODE_WATERMARK_FILENAME = "forward_not_before.txt"
GENERATION_EPISODE_STATE_FILENAME = "state.json"
GENERATION_EPISODE_MAX_TRIGGER_AGE_MINUTES = 15.0
GENERATION_EPISODE_MAX_SOURCE_PRICE_AGE_MINUTES = 10.0
GENERATION_EPISODE_CHECKPOINT_RELATIVE = Path(
    "research/spot_v4_incremental_generation_paper_owner_canary_v1/checkpoints"
)
SCHEDULER_OBSERVABILITY_PATH: Path | None = None
SCHEDULER_OBSERVABILITY_LAST: dict[str, Any] = {
    "model": SCHEDULER_LEDGER_MODEL,
    "status": "DISABLED",
    "execution_effect": "NONE",
}
DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1")
DEFAULT_GIT_ROOT = Path("/home/bottrade-spot-sync")


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"DEPENDENCY_LOAD_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _ready_authority_path() -> Path:
    explicit = str(os.environ.get("SPOT_V4_READY_AUTHORITY_STATE") or "").strip()
    return Path(explicit) if explicit else READY_AUTHORITY.DEFAULT_AUTHORITY_PATH


def _ready_authority_state() -> dict[str, Any] | None:
    path = _ready_authority_path()
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return dict(payload) if isinstance(payload, Mapping) else None


def signal_id(symbol: str, generation_id: str, ready_at: Any) -> str:
    raw = f"{symbol}|{generation_id}|{ready_at}|{VERSION}".encode("utf-8")
    return "V4R1-" + hashlib.sha256(raw).hexdigest()[:18]


def _generation_episode_ts(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        parsed = value
    elif value is None:
        return None
    else:
        text = str(value).strip()
        if not text:
            return None
        try:
            parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def _generation_episode_float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if number <= 0:
        return None
    return number


def _generation_episode_load_json(path: Path) -> dict[str, Any] | None:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return None
    return payload if isinstance(payload, dict) else None


def _generation_episode_atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(
        json.dumps(
            dict(payload),
            ensure_ascii=False,
            sort_keys=True,
            indent=2,
            default=str,
        )
        + "\n",
        encoding="utf-8",
    )
    os.replace(tmp, path)


def _generation_episode_context(now: datetime) -> dict[str, Any]:
    ledger = SCHEDULER_OBSERVABILITY_PATH
    base = {
        "model": GENERATION_EPISODE_MODEL,
        "schema_version": GENERATION_EPISODE_SCHEMA_VERSION,
        "execution_effect": "NONE",
        "canonical_universe_changed": False,
        "scheduler_ranking_changed": False,
        "historical_backfill": False,
        "entry_backdating": False,
        "overlay_count": 0,
        "new_episode_count": 0,
        "reused_episode_count": 0,
        "pre_watermark_count": 0,
        "stale_trigger_count": 0,
        "stale_source_price_count": 0,
        "missing_generation_count": 0,
        "error_count": 0,
        "dirty": False,
    }
    if ledger is None:
        return {**base, "status": "DISABLED_NO_LEDGER_PATH", "enabled": False}

    runtime_root = ledger.parent.parent
    bridge_root = runtime_root / "research" / GENERATION_EPISODE_DIRNAME
    watermark_path = bridge_root / GENERATION_EPISODE_WATERMARK_FILENAME
    state_path = bridge_root / GENERATION_EPISODE_STATE_FILENAME
    checkpoint_dir = runtime_root / GENERATION_EPISODE_CHECKPOINT_RELATIVE
    base.update({
        "bridge_root": bridge_root,
        "watermark_path": watermark_path,
        "state_path": state_path,
        "checkpoint_dir": checkpoint_dir,
    })

    if not watermark_path.is_file():
        return {**base, "status": "DISABLED_NO_WATERMARK", "enabled": False}
    try:
        watermark = _generation_episode_ts(
            watermark_path.read_text(encoding="utf-8").strip()
        )
    except OSError:
        watermark = None
    if watermark is None:
        return {**base, "status": "ERROR_WATERMARK_INVALID", "enabled": False, "error_count": 1}

    if state_path.exists():
        state = _generation_episode_load_json(state_path)
        if state is None:
            return {
                **base,
                "status": "ERROR_STATE_INVALID_FAIL_CLOSED",
                "enabled": False,
                "error_count": 1,
                "watermark": watermark,
            }
    else:
        state = {
            "model": GENERATION_EPISODE_MODEL,
            "schema_version": GENERATION_EPISODE_SCHEMA_VERSION,
            "forward_not_before": watermark.isoformat(),
            "generations": {},
        }
    state_watermark = _generation_episode_ts(state.get("forward_not_before"))
    if state_watermark != watermark:
        return {
            **base,
            "status": "ERROR_STATE_WATERMARK_MISMATCH_FAIL_CLOSED",
            "enabled": False,
            "error_count": 1,
            "watermark": watermark,
        }
    generations = state.get("generations")
    if not isinstance(generations, dict):
        return {
            **base,
            "status": "ERROR_STATE_GENERATIONS_INVALID_FAIL_CLOSED",
            "enabled": False,
            "error_count": 1,
            "watermark": watermark,
        }
    return {
        **base,
        "status": "ACTIVE",
        "enabled": True,
        "watermark": watermark,
        "state": state,
        "generations": generations,
        "now": now.astimezone(UTC),
    }


def _generation_episode_overlay_candidate(
    candidate: Mapping[str, Any],
    observation: Mapping[str, Any],
    *,
    context: dict[str, Any],
) -> dict[str, Any]:
    out = dict(candidate)
    if context.get("enabled") is not True:
        return out

    symbol = str(out.get("symbol") or "").upper()
    checkpoint_dir = context.get("checkpoint_dir")
    if not symbol or not isinstance(checkpoint_dir, Path):
        context["missing_generation_count"] += 1
        return out
    checkpoint_path = checkpoint_dir / f"{symbol}.json"
    checkpoint = _generation_episode_load_json(checkpoint_path)
    if checkpoint is None:
        context["missing_generation_count"] += 1
        return out

    latest = checkpoint.get("latest_stage")
    if not isinstance(latest, Mapping):
        context["missing_generation_count"] += 1
        return out
    generation_id = str(latest.get("generation_id") or "")
    trigger_at = _generation_episode_ts(latest.get("trigger_at"))
    if not generation_id or trigger_at is None:
        context["missing_generation_count"] += 1
        return out
    if str(latest.get("symbol") or symbol).upper() != symbol:
        context["error_count"] += 1
        return out

    watermark = context["watermark"]
    now = context["now"]
    if trigger_at < watermark:
        context["pre_watermark_count"] += 1
        return out

    # Once a generation has been frozen, its scheduler identity must remain
    # stable across later cycles even after the original trigger/source-price
    # freshness windows have elapsed. Freshness is an admission requirement
    # for first observation only, not a lease on an already-frozen identity.
    generations = context["generations"]
    frozen = generations.get(generation_id)
    if frozen is not None and not isinstance(frozen, Mapping):
        context["error_count"] += 1
        return out

    if isinstance(frozen, Mapping):
        frozen_symbol = str(frozen.get("symbol") or "").upper()
        frozen_trigger = _generation_episode_ts(frozen.get("trigger_at"))
        first_observed = _generation_episode_ts(frozen.get("first_observed_at"))
        frozen_price = _generation_episode_float(frozen.get("detection_price"))
        if (
            frozen_symbol != symbol
            or frozen_trigger != trigger_at
            or first_observed is None
            or frozen_price is None
        ):
            context["error_count"] += 1
            return out
        context["reused_episode_count"] += 1
    else:
        trigger_age = (now - trigger_at).total_seconds() / 60.0
        if trigger_age < -1.0 or trigger_age > GENERATION_EPISODE_MAX_TRIGGER_AGE_MINUTES:
            context["stale_trigger_count"] += 1
            return out

        source_seen = _generation_episode_ts(
            observation.get("last_observed_at") or observation.get("checkpoint_at")
        )
        detection_price = _generation_episode_float(observation.get("last_price"))
        if source_seen is None or detection_price is None:
            context["stale_source_price_count"] += 1
            return out
        source_age = (now - source_seen).total_seconds() / 60.0
        if source_seen < trigger_at:
            context["stale_source_price_count"] += 1
            return out
        if source_age < -1.0 or source_age > GENERATION_EPISODE_MAX_SOURCE_PRICE_AGE_MINUTES:
            context["stale_source_price_count"] += 1
            return out

        first_observed = now
        frozen_price = detection_price
        generations[generation_id] = {
            "generation_id": generation_id,
            "symbol": symbol,
            "trigger_at": trigger_at.isoformat(),
            "first_observed_at": first_observed.isoformat(),
            "detection_price": frozen_price,
            "source_last_seen_at": source_seen.isoformat(),
            "source_checkpoint_observed_at": checkpoint.get("observed_at"),
            "created_at": now.isoformat(),
            "historical_backfill": False,
            "entry_backdating": False,
        }
        context["dirty"] = True
        context["new_episode_count"] += 1

    out.update({
        "lineage_first_discovered_at": out.get("first_discovered_at"),
        "lineage_checkpoint_at": out.get("checkpoint_at"),
        "lineage_checkpoint_price": out.get("checkpoint_price"),
        "first_discovered_at": first_observed.isoformat(),
        "checkpoint_at": first_observed.isoformat(),
        "checkpoint_price": frozen_price,
        "generation_episode_overlay": True,
        "generation_episode_id": generation_id,
        "generation_trigger_at": trigger_at.isoformat(),
        "generation_episode_first_observed_at": first_observed.isoformat(),
        "generation_episode_source": "INCREMENTAL_GENERATION_STATE_V1",
        "generation_episode_historical_backfill": False,
        "generation_episode_entry_backdating": False,
    })
    context["overlay_count"] += 1
    return out


def _generation_episode_finish(context: dict[str, Any]) -> dict[str, Any]:
    public_keys = (
        "model", "schema_version", "status", "execution_effect",
        "canonical_universe_changed", "scheduler_ranking_changed",
        "historical_backfill", "entry_backdating", "overlay_count",
        "new_episode_count", "reused_episode_count", "pre_watermark_count",
        "stale_trigger_count", "stale_source_price_count",
        "missing_generation_count", "error_count",
    )
    if context.get("enabled") is True:
        state = context["state"]
        state["updated_at"] = context["now"].isoformat()
        state["generation_count"] = len(context["generations"])
        if context.get("dirty"):
            try:
                _generation_episode_atomic_json(context["state_path"], state)
            except OSError:
                context["error_count"] += 1
                context["status"] = "ERROR_STATE_WRITE_FAIL_CLOSED"
        if context.get("error_count"):
            context["status"] = "PARTIAL_FAIL_CLOSED"
    result = {key: context.get(key) for key in public_keys}
    watermark = context.get("watermark")
    result["forward_not_before"] = watermark.isoformat() if isinstance(watermark, datetime) else None
    state_path = context.get("state_path")
    result["state_path"] = str(state_path) if isinstance(state_path, Path) else None
    return result


def _capture_scheduler_point_in_time(
    *,
    now: datetime,
    active_hours: float,
    max_symbols: int,
    rows: list[dict[str, Any]],
) -> None:
    """Persist exact pre-cap ranking without changing admission semantics.

    This function is deliberately fail-open with respect to paper qualification:
    observability failure is recorded in SCHEDULER_OBSERVABILITY_LAST and never
    changes the ranked rows returned by build_rc1_universe().
    """
    global SCHEDULER_OBSERVABILITY_LAST

    path = SCHEDULER_OBSERVABILITY_PATH
    limit = max(1, int(max_symbols))

    if path is None:
        SCHEDULER_OBSERVABILITY_LAST = {
            "model": SCHEDULER_LEDGER_MODEL,
            "schema_version": SCHEDULER_LEDGER_SCHEMA_VERSION,
            "status": "DISABLED",
            "execution_effect": "NONE",
            "observed_at": now.isoformat(),
        }
        return

    candidates: list[dict[str, Any]] = []
    generation_episode_context = _generation_episode_context(now)

    for rank, row in enumerate(rows, start=1):
        observation = (
            row.get("observation")
            if isinstance(row.get("observation"), Mapping)
            else {}
        )

        priority = row.get("priority")
        priority = priority if isinstance(priority, tuple) else ()

        watch_rank = (
            int(priority[0])
            if len(priority) >= 1
            else 0
        )

        ranking_move = (
            float(priority[1])
            if len(priority) >= 2
            else 0.0
        )

        candidate = {
            "symbol": str(row.get("symbol") or "").upper(),
            "rank": rank,
            "selected": rank <= limit,
            "watch_rank": watch_rank,
            "ranking_move_pct": ranking_move,
            "current_move_pct":
                observation.get("last_forward_return_pct"),
            "peak_move_pct":
                observation.get("max_forward_return_pct"),
            "checkpoint_price":
                observation.get("checkpoint_price"),
            "checkpoint_at":
                observation.get("checkpoint_at"),
            "first_discovered_at":
                observation.get("first_discovered_at"),
            "first_watch_at":
                observation.get("first_watch_at"),
            "first_armed_at":
                observation.get("first_armed_at"),
            "last_seen_at":
                observation.get("last_observed_at")
                or observation.get("checkpoint_at"),
            "scan_anchor_at":
                str(row.get("scan_anchor_at"))
                if row.get("scan_anchor_at") is not None
                else None,
        }
        candidates.append(
            _generation_episode_overlay_candidate(
                candidate,
                observation,
                context=generation_episode_context,
            )
        )

    generation_episode_summary = _generation_episode_finish(
        generation_episode_context
    )

    payload = {
        "model": SCHEDULER_LEDGER_MODEL,
        "schema_version": SCHEDULER_LEDGER_SCHEMA_VERSION,
        "strategy_version": VERSION,
        "execution_effect": "NONE",
        "production_gate_change": "NO",
        "scheduler_policy_changed": False,
        "observed_at": now.isoformat(),
        "active_hours": float(active_hours),
        "max_symbols": limit,
        "eligible_count": len(rows),
        "selected_count": min(len(rows), limit),
        "selection_policy": SCHEDULER_SELECTION_POLICY,
        "ranking_policy": (
            "WATCH_RANK_DESC,"
            "MAX_CURRENT_OR_PEAK_MOVE_DESC,"
            "DISCOVERED_AT_DESC,"
            "LAST_SEEN_DESC"
        ),
        "generation_episode_bridge": generation_episode_summary,
        "candidates": candidates,
    }

    try:
        path.parent.mkdir(parents=True, exist_ok=True)

        with path.open("a", encoding="utf-8") as handle:
            handle.write(
                json.dumps(
                    payload,
                    ensure_ascii=False,
                    sort_keys=True,
                    separators=(",", ":"),
                    default=str,
                )
                + "\n"
            )
            handle.flush()
            os.fsync(handle.fileno())

        SCHEDULER_OBSERVABILITY_LAST = {
            "model": SCHEDULER_LEDGER_MODEL,
            "schema_version": SCHEDULER_LEDGER_SCHEMA_VERSION,
            "status": "PASS",
            "execution_effect": "NONE",
            "observed_at": now.isoformat(),
            "path": str(path),
            "eligible_count": len(rows),
            "selected_count": min(len(rows), limit),
            "max_symbols": limit,
            "generation_episode_bridge": generation_episode_summary,
        }
    except Exception as exc:
        SCHEDULER_OBSERVABILITY_LAST = {
            "model": SCHEDULER_LEDGER_MODEL,
            "schema_version": SCHEDULER_LEDGER_SCHEMA_VERSION,
            "status": "ERROR",
            "execution_effect": "NONE",
            "observed_at": now.isoformat(),
            "eligible_count": len(rows),
            "selected_count": min(len(rows), limit),
            "max_symbols": limit,
            "error_type": type(exc).__name__,
        }


def build_rc1_universe(live: Any):
    """Return an admission function that follows every recent V4 discovery.

    WATCH/ARMED timestamps remain useful only for ordering API budget. They never
    decide whether a recently discovered V4 lineage is allowed into the rearm
    evaluator. This removes the remaining behavioral dependency on the legacy
    WATCH/ARMED promotion path that the false-negative audit identified as
    defective.
    """

    def build(
        observations: Mapping[str, Mapping[str, Any]],
        *,
        cutover: datetime,
        now: datetime,
        active_hours: float,
        max_symbols: int,
    ) -> list[dict[str, Any]]:
        cutoff = now - timedelta(hours=max(1.0, float(active_hours)))
        rows: list[dict[str, Any]] = []
        for symbol, raw in observations.items():
            symbol_text = str(symbol or "").upper()
            if is_excluded_spot_symbol(symbol_text):
                continue
            if not isinstance(raw, Mapping):
                continue
            observation = dict(raw)
            discovered = live.ts(observation.get("first_discovered_at"))
            if discovered is None:
                continue
            last_seen = live.ts(observation.get("last_observed_at") or observation.get("checkpoint_at"))
            if last_seen is not None and last_seen < cutoff:
                continue
            current_move = live.fnum(observation.get("last_forward_return_pct")) or 0.0
            peak_move = live.fnum(observation.get("max_forward_return_pct")) or 0.0
            watch_rank = 2 if observation.get("first_armed_at") else 1 if observation.get("first_watch_at") else 0
            rows.append({
                "symbol": symbol_text,
                "observation": observation,
                "scan_anchor_at": live.discovery_anchor(observation, cutover),
                "priority": (
                    watch_rank,
                    max(current_move, peak_move, 0.0),
                    discovered.timestamp(),
                    last_seen.timestamp() if last_seen else 0.0,
                ),
            })
        rows.sort(key=lambda row: row["priority"], reverse=True)
        _capture_scheduler_point_in_time(
            now=now,
            active_hours=active_hours,
            max_symbols=max_symbols,
            rows=rows,
        )
        return rows[: max(1, int(max_symbols))]

    return build


def patch_live_module(live: Any) -> None:
    """Turn the validated shadow engine into the V4 RC1 paper owner.

    Qualification math is not patched. Ownership, universe admission and
    Telegram presentation are changed for the versioned RC1 paper cohort.
    """
    live.MODEL = MODEL
    live.EXECUTION_EFFECT = EXECUTION_EFFECT
    live.DISCOVERY_SOURCE_POLICY = DISCOVERY_POLICY
    live.build_live_universe = build_rc1_universe(live)
    original_feed = live._generation_feed_record

    # SPOT_V4_READY_MULTITP_PERSISTENCE_BRIDGE_V5_2
    # Preserve post-READY target enrichment across the slim
    # latest_stage projection used by the V4 event ledger.
    original_merge_stage_events = live.merge_stage_events
    promoted_target_projection_by_generation: dict[str, dict[str, Any]] = {}
    # TARGET_INTELLIGENCE_V2_NAMESPACE_READY_PROJECTION_V6_1
    target_intelligence_feature_projection_by_generation: (
        dict[str, dict[str, Any]]
    ) = {}

    def paper_feed(**kwargs: Any) -> dict[str, Any]:
        # SPOT_V4_CANONICAL_DYNAMIC_MULTITP_V5_1
        # Post-READY target enrichment only.
        # READY qualification and execution safety are unchanged.
        from screener_v33.dynamic_target_ladder import build_dynamic_target_ladder

        row = dict(original_feed(**kwargs))
        symbol = str(row.get("symbol") or "").upper()
        generation_id = str(row.get("generation_id") or "")
        ready_at = row.get("ready_at") or row.get("trigger_at")

        target_intelligence_features = row.get(
            "target_intelligence_v2_features"
        )

        if (
            generation_id
            and isinstance(
                target_intelligence_features,
                Mapping,
            )
            and target_intelligence_features
        ):
            target_intelligence_feature_projection_by_generation[
                generation_id
            ] = {
                "target_intelligence_v2_features":
                    dict(
                        target_intelligence_features
                    ),

                "target_intelligence_feature_projection":
                    (
                        "SPOT_V4_TARGET_INTELLIGENCE_V2_1_"
                        "NAMESPACE_V6_1"
                    ),
            }

        row.update({
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "strategy_version": VERSION,
            "execution_effect": EXECUTION_EFFECT,
            "status": "READY_SIGNAL",
            "event_type": "READY_SIGNAL",
            "canonical_ready": True,
            "paper_execution_eligible": True,
            "live_execution_eligible": False,
            "signal_id": signal_id(symbol, generation_id, ready_at),
            "discovery_source_policy": DISCOVERY_POLICY,
            "universe_policy": UNIVERSE_POLICY,
            "v4_paper_owner": True,
            "v3335_runtime_dependency": False,
        })

        for key in list(row):
            if key.startswith("control_v3335_"):
                row.pop(key, None)
        observation = kwargs.get("observation")
        if isinstance(observation, Mapping):
            row["v4_first_discovered_at"] = observation.get("first_discovered_at")
            row["v4_first_watch_at"] = observation.get("first_watch_at")
            row["v4_first_armed_at"] = observation.get("first_armed_at")

        # Phase 8D single-owner boundary. After the shared cutover timestamp
        # this legacy producer remains diagnostic/historical only and cannot
        # create a new canonical READY, paper freeze, or Telegram READY.
        row = READY_AUTHORITY.apply_legacy_ready_supersession(
            row,
            _ready_authority_state(),
        )
        if row.get("legacy_ready_suppressed") is True:
            return row

        # Dynamic target ladder operates only after READY already exists.
        # Current ladder contract preserves canonical TP1 exactly.

        canonical_targets = []

        raw_targets = row.get("targets")

        if isinstance(raw_targets, list):
            for index, item in enumerate(raw_targets, start=1):

                if isinstance(item, Mapping):
                    price = item.get("price")
                    source_name = (
                        item.get("source")
                        or f"CANONICAL_TP{index}"
                    )
                else:
                    price = item
                    source_name = f"CANONICAL_TP{index}"

                if price is not None:
                    canonical_targets.append({
                        "price": price,
                        "source": source_name,
                    })

        if not canonical_targets and row.get("tp1") is not None:
            canonical_targets = [{
                "price": row.get("tp1"),
                "source": "CANONICAL_TP1",
            }]

        row["dynamic_targets_promoted"] = False

        if canonical_targets:

            ladder_record = dict(row)

            if not ladder_record.get("best_mode"):

                trigger_text = str(
                    ladder_record.get("trigger_source")
                    or ladder_record.get("trigger")
                    or ""
                ).upper()

                if "CONTINUATION" in trigger_text:
                    ladder_record["best_mode"] = (
                        "CONTINUATION_ACCEPTANCE"
                    )

            ladder_record["canonical_signal"] = {
                "entry_reference": row.get("entry_reference"),
                "invalid_below": row.get("invalid_below"),
                "targets": canonical_targets,
            }

            ladder = build_dynamic_target_ladder(
                ladder_record,
                max_targets=10,
            )

            row["target_ladder_model"] = ladder.get("model")
            row["dynamic_target_ladder_reason"] = ladder.get("reason")

            if ladder.get("valid") and ladder.get("targets"):

                promoted_targets = [
                    dict(item)
                    for item in ladder.get("targets", [])[:10]
                    if isinstance(item, Mapping)
                ]

                if promoted_targets:

                    canonical_tp1 = float(
                        canonical_targets[0]["price"]
                    )

                    promoted_tp1 = float(
                        promoted_targets[0]["price"]
                    )

                    if abs(canonical_tp1 - promoted_tp1) > 1e-9:
                        raise RuntimeError(
                            "DYNAMIC_TARGET_CANONICAL_TP1_DRIFT:"
                            f"{canonical_tp1}!={promoted_tp1}"
                        )

                    row["tp1"] = canonical_targets[0]["price"]
                    row["targets"] = promoted_targets
                    row["target_count"] = len(promoted_targets)
                    row["canonical_tp1_preserved"] = True
                    row["dynamic_targets_promoted"] = True
                    row["research_extension_used"] = bool(
                        ladder.get("research_extension_used")
                    )


        # V5.2 persistence bridge:
        # latest_stage intentionally contains only a slim READY projection.
        # Cache the already-frozen target geometry by exact generation ID so
        # merge_stage_events can restore it without touching qualification.
        if row.get("dynamic_targets_promoted") is True:

            generation_key = str(
                row.get("generation_id")
                or row.get("rearm_generation_id")
                or ""
            )

            if generation_key:

                promoted_targets = [
                    dict(item)
                    for item in (
                        row.get("targets")
                        if isinstance(
                            row.get("targets"),
                            list,
                        )
                        else []
                    )
                    if isinstance(
                        item,
                        Mapping,
                    )
                ]

                if promoted_targets:

                    promoted_target_projection_by_generation[
                        generation_key
                    ] = {
                        "targets":
                            promoted_targets,

                        "target_count":
                            len(promoted_targets),

                        "target_ladder_model":
                            row.get(
                                "target_ladder_model"
                            ),

                        "dynamic_target_ladder_reason":
                            row.get(
                                "dynamic_target_ladder_reason"
                            ),

                        "dynamic_targets_promoted":
                            True,

                        "canonical_tp1_preserved":
                            bool(
                                row.get(
                                    "canonical_tp1_preserved"
                                )
                            ),

                        "research_extension_used":
                            bool(
                                row.get(
                                    "research_extension_used"
                                )
                            ),

                        "target_projection_bridge":
                            (
                                "SPOT_V4_READY_MULTITP_"
                                "PERSISTENCE_BRIDGE_V5_2"
                            ),
                    }

        return row

    def format_alert(event: Mapping[str, Any]) -> str:
        state = str(event.get("state") or "V4_WATCH")
        icon = {
            "V4_WATCH": "🧪",
            "V4_ARMED": "🟡",
            "V4_SHADOW_READY": "🟢",
            "V4_POSITION_ACTIVE_SHADOW": "📙",
        }.get(state, "🧪")
        label = {
            "V4_WATCH": "V4 RC1 PEMANTAUAN",
            "V4_ARMED": "V4 RC1 ARMED",
            "V4_SHADOW_READY": "V4 RC1 PAPER READY",
            "V4_POSITION_ACTIVE_SHADOW": "V4 RC1 PAPER ACTIVE",
        }.get(state, state.replace("_", " "))
        symbol = str(event.get("symbol") or "").upper()
        display = symbol[:-4] if symbol.endswith("USDT") else symbol
        lines = [
            f"{icon} {label}",
            "",
            f"Symbol: ${display}/USDT",
            f"Generation: {event.get('generation_id') or '-'}",
        ]
        if event.get("entry_reference") is not None:
            lines.append(f"Entry ref: {event.get('entry_reference')}")
        if event.get("invalid_below") is not None:
            lines.append(f"Invalid: {event.get('invalid_below')}")
        # SPOT_V4_TELEGRAM_MULTITP_PRESENTATION_V5_3
        # Presentation only. Target prices are not recalculated here.
        raw_targets = (
            event.get("targets")
            if isinstance(event.get("targets"), list)
            else []
        )

        rendered = 0

        for index, item in enumerate(raw_targets[:10], start=1):
            price = (
                item.get("price")
                if isinstance(item, Mapping)
                else item
            )

            if price is None:
                continue

            lines.append(f"TP{index}: {price}")
            rendered += 1

        # Backward compatibility for old / single-target events.
        if rendered == 0 and event.get("tp1") is not None:
            lines.append(f"TP1: {event.get('tp1')}")
        blockers = event.get("blockers") if isinstance(event.get("blockers"), list) else []
        if blockers and state != "V4_SHADOW_READY":
            lines.append("Menunggu: " + ", ".join(str(item) for item in blockers[:3]))
        lines.extend([
            "",
            f"Version: {VERSION}",
            "V4 adalah paper signal owner aktif; live order tetap diblokir.",
        ])
        return "\n".join(lines)


    def paper_merge_stage_events(
        previous: Mapping[str, Mapping[str, Any]],
        current: Any,
        *,
        observed_at: Any,
    ):
        enriched_current: list[Any] = []

        for item in current:

            if not isinstance(item, Mapping):
                enriched_current.append(item)
                continue

            stage_row = dict(item)
            stage_row = READY_AUTHORITY.apply_legacy_stage_supersession(
                stage_row,
                _ready_authority_state(),
            )

            state = str(
                stage_row.get("state")
                or stage_row.get("status")
                or ""
            ).upper()

            generation_key = str(
                stage_row.get("generation_id")
                or stage_row.get("rearm_generation_id")
                or ""
            )

            # Strictly enrich canonical fresh READY stage rows.
            # Stale/blocked/armed/watch projections remain unchanged.
            if state in {
                "V4_SHADOW_READY",
                "READY_SIGNAL",
            }:

                payload = (
                    promoted_target_projection_by_generation.get(
                        generation_key
                    )
                )

                if payload is not None:

                    # Preserve the slim stage's exact entry/SL/TP1.
                    existing_tp1 = stage_row.get("tp1")

                    stage_row.update(
                        payload
                    )

                    if existing_tp1 is not None:
                        stage_row["tp1"] = existing_tp1

                    targets = stage_row.get("targets")

                    if (
                        isinstance(targets, list)
                        and targets
                        and existing_tp1 is not None
                    ):
                        first = targets[0]

                        if isinstance(first, Mapping):
                            projected_tp1 = first.get(
                                "price"
                            )

                            if (
                                projected_tp1
                                is not None
                                and abs(
                                    float(projected_tp1)
                                    - float(existing_tp1)
                                )
                                > 1e-9
                            ):
                                raise RuntimeError(
                                    "V5_2_STAGE_TP1_DRIFT:"
                                    f"{existing_tp1}!="
                                    f"{projected_tp1}"
                                )

            if state in {
                "V4_SHADOW_READY",
                "READY_SIGNAL",
            }:

                feature_payload = (
                    target_intelligence_feature_projection_by_generation.get(
                        generation_key
                    )
                )

                if feature_payload is not None:
                    stage_row.update(
                        feature_payload
                    )

            enriched_current.append(
                stage_row
            )

        return original_merge_stage_events(
            previous,
            enriched_current,
            observed_at=observed_at,
        )

    live._generation_feed_record = paper_feed
    live.merge_stage_events = paper_merge_stage_events
    live._format_alert = format_alert


def load_live_engine(git_root: Path):
    script = git_root / "scripts" / "spot_v4_live_rearm_shadow_v1.py"
    live = load_module(script, "spot_v4_rc1_live_engine_dep")
    patch_live_module(live)
    return live


def normalize_status(live: Any, status: Mapping[str, Any], runtime_root: Path) -> dict[str, Any]:
    """Rewrite shadow-era status semantics into the active RC1 paper contract."""
    out = dict(status)
    safety = dict(out.get("safety") or {})
    safety.pop("canonical_ready_changed", None)
    safety.pop("paper_executor_changed", None)
    safety.update({
        "v3335_canonical_ready_used_for_v4_qualification": False,
        "v3335_blocker_used_for_v4_qualification": False,
        "v3335_used_as_symbol_discovery_only": False,
        "v3335_runtime_dependency": False,
        "legacy_watch_or_armed_required_for_v4_universe": False,
        "v4_native_discovery_owned": True,
        "v4_all_recent_discoveries_admitted_before_budget_cap": True,
        "v4_paper_canonical_ready_owner": (
            READY_AUTHORITY.authority_status(
                _ready_authority_state(),
                at=out.get("observed_at"),
            ).get("active_ready_owner")
            == READY_AUTHORITY.LEGACY_READY_OWNER
        ),
        "legacy_ready_owner_superseded": (
            READY_AUTHORITY.authority_status(
                _ready_authority_state(),
                at=out.get("observed_at"),
            ).get("active_ready_owner")
            == READY_AUTHORITY.NEW_READY_OWNER
        ),
        "ready_authority_owner": READY_AUTHORITY.authority_status(
            _ready_authority_state(),
            at=out.get("observed_at"),
        ).get("active_ready_owner"),
        "ready_authority_cutover_at": READY_AUTHORITY.authority_status(
            _ready_authority_state(),
            at=out.get("observed_at"),
        ).get("cutover_at"),
        "v4_paper_ledger_owned": True,
        "v4_generation_rearm_enabled": True,
        "live_order_enabled": False,
        "live_order_change": False,
        "risk_policy_changed": False,
        "room_minimum_changed": False,
        "smc_policy_changed": False,
        "anti_chase_policy_changed": False,
        "stale_candidate_backfill_allowed": False,
        "scheduler_observability_only": True,
        "scheduler_policy_changed": False,
        "max_symbols_changed": False,
    })
    out.pop("read_only", None)
    out.update({
        "model": MODEL,
        "version": VERSION,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "market_data_access": "PUBLIC_READ_ONLY",
        "paper_state_writes": True,
        "paper_owner": True,
        "live_order_change": "NO",
        "discovery_source_policy": DISCOVERY_POLICY,
        "universe_policy": UNIVERSE_POLICY,
        "runtime_root": str(runtime_root),
        "safety": safety,
    })
    out["scheduler_observability"] = dict(SCHEDULER_OBSERVABILITY_LAST)
    live.atomic_json(runtime_root / "paper" / "stream_status.json", out)
    return out


def run_cycle(
    *,
    git_root: Path,
    runtime_root: Path,
    observed_at: datetime | None = None,
    active_hours: float = 8.0,
    max_symbols: int = 60,
    max_candidate_age_minutes: float = 12.0,
    acceptance_window_minutes: int = 180,
    settlement_interval_minutes: float = 15.0,
    horizon_hours: float = 168.0,
) -> tuple[int, dict[str, Any]]:
    git_root = git_root.resolve()
    runtime_root = runtime_root.resolve()
    tracker = runtime_root / "state" / "forward_high_mover_v4.json"
    discovery_marker = runtime_root / "state" / "DISCOVERY_READY.json"
    cutover = runtime_root / "CUTOVER_AT"
    if not discovery_marker.is_file():
        raise RuntimeError(f"V4_DISCOVERY_MARKER_REQUIRED:{discovery_marker}")
    if not tracker.is_file():
        raise RuntimeError(f"V4_TRACKER_REQUIRED:{tracker}")
    if not cutover.is_file():
        raise RuntimeError(f"V4_CUTOVER_REQUIRED:{cutover}")

    global SCHEDULER_OBSERVABILITY_PATH, SCHEDULER_OBSERVABILITY_LAST
    paper_dir = runtime_root / "paper"
    SCHEDULER_OBSERVABILITY_PATH = paper_dir / SCHEDULER_LEDGER_FILENAME
    SCHEDULER_OBSERVABILITY_LAST = {
        "model": SCHEDULER_LEDGER_MODEL,
        "schema_version": SCHEDULER_LEDGER_SCHEMA_VERSION,
        "status": "PENDING",
        "execution_effect": "NONE",
    }
    live = load_live_engine(git_root)
    paper_dir.mkdir(parents=True, exist_ok=True)

    cycle_observed_at = observed_at or datetime.now(UTC)

    performance_observer = None
    performance_install_error = None

    try:
        performance_module = load_module(
            git_root / "scripts" / "spot_v4_evaluation_throughput_observability_v1.py",
            "spot_v4_evaluation_throughput_observability_v1_runtime",
        )
        performance_observer = performance_module.install(
            live,
            state_dir=paper_dir,
            logical_cycle_at=cycle_observed_at,
        )
    except Exception as exc:
        performance_install_error = type(exc).__name__

    rc, status = live.run_cycle(
        target=git_root,
        tracker=tracker,
        state_dir=paper_dir,
        cutover_file=cutover,
        observed_at=cycle_observed_at,
        active_hours=max(1.0, active_hours),
        max_symbols=max(1, max_symbols),
        max_candidate_age_minutes=max(1.0, max_candidate_age_minutes),
        acceptance_window_minutes=max(20, acceptance_window_minutes),
        settlement_interval_minutes=max(1.0, settlement_interval_minutes),
        horizon_hours=max(1.0, horizon_hours),
    )

    performance = {
        "model": "SPOT_V4_EVALUATION_THROUGHPUT_OBSERVABILITY_V1",
        "schema_version": "1.0.0",
        "execution_effect": "NONE",
        "production_gate_change": "NO",
        "status": "UNAVAILABLE",
        "scheduler_policy_changed": False,
        "max_symbols_changed": False,
        "freshness_policy_changed": False,
        "concurrency_changed": False,
        "cache_policy_changed": False,
    }

    if performance_observer is not None:
        try:
            performance = performance_observer.finish(status)
            performance["status"] = "PASS"
        except Exception as exc:
            performance["status"] = "ERROR"
            performance["finish_error_type"] = type(exc).__name__
    elif performance_install_error:
        performance["status"] = "INSTALL_ERROR_FAIL_OPEN"
        performance["install_error_type"] = performance_install_error

    status = dict(status)
    status["performance_observability"] = performance
    status = normalize_status(live, status, runtime_root)
    return rc, status


def print_compact(status: Mapping[str, Any]) -> None:
    freeze = status.get("freeze") if isinstance(status.get("freeze"), Mapping) else {}
    settle = status.get("settle") if isinstance(status.get("settle"), Mapping) else {}
    forward = status.get("forward_summary") if isinstance(status.get("forward_summary"), Mapping) else {}
    cohort = forward.get("cohort") if isinstance(forward.get("cohort"), Mapping) else {}
    telegram = status.get("telegram") if isinstance(status.get("telegram"), Mapping) else {}
    print(MODEL)
    print(f"VERSION={VERSION}")
    print("EXECUTION_EFFECT=PAPER_ONLY")
    print("MARKET_DATA_ACCESS=PUBLIC_READ_ONLY")
    print("PAPER_STATE_WRITES=TRUE")
    print("PAPER_OWNER=TRUE")
    print("V3335_RUNTIME_DEPENDENCY=FALSE")
    print("V3335_CANONICAL_READY_USED_FOR_V4_QUALIFICATION=FALSE")
    print("LEGACY_WATCH_OR_ARMED_REQUIRED_FOR_V4_UNIVERSE=FALSE")
    print(f"UNIVERSE_POLICY={UNIVERSE_POLICY}")
    print("V4_NATIVE_DISCOVERY_OWNED=TRUE")
    safety = status.get("safety") if isinstance(status.get("safety"), Mapping) else {}
    print(
        "V4_PAPER_CANONICAL_READY_OWNER="
        + ("TRUE" if safety.get("v4_paper_canonical_ready_owner") else "FALSE")
    )
    print(
        "READY_AUTHORITY_OWNER="
        + str(safety.get("ready_authority_owner") or READY_AUTHORITY.LEGACY_READY_OWNER)
    )
    print("V4_PAPER_LEDGER_OWNED=TRUE")
    print("V4_GENERATION_REARM_ENABLED=TRUE")
    print(f"CUTOVER_AT={status.get('cutover_at')}")
    print(f"LIVE_UNIVERSE_COUNT={status.get('live_universe_count', 0)}")
    print("STAGE_COUNTS=" + json.dumps(status.get("stage_counts") or {}, sort_keys=True))
    print(f"FRESH_READY_FEED_COUNT={status.get('fresh_ready_feed_count', 0)}")
    print(f"FROZEN_CREATED_COUNT={freeze.get('frozen_created_count', 0)}")
    print(f"FROZEN_REJECTED_COUNT={freeze.get('freeze_rejected_count', 0)}")
    print(f"SETTLEMENT_ERROR_COUNT={settle.get('settlement_error_count', 0)}")
    print(f"FINALIZED_SCORED_COUNT={cohort.get('finalized_scored_snapshot_count', 0)}")
    print(f"TELEGRAM_SENT_COUNT={telegram.get('sent', 0)}")
    print(f"TELEGRAM_FAILED_COUNT={telegram.get('failed', 0)}")
    print(f"FRAME_OR_SYMBOL_ERROR_COUNT={status.get('frame_or_symbol_error_count', 0)}")
    print("LIVE_ORDER_CHANGE=NO")


def main() -> int:
    parser = argparse.ArgumentParser(description="Run one V4.0.0-rc1 paper rearm owner cycle")
    parser.add_argument("--git-root", type=Path, default=DEFAULT_GIT_ROOT)
    parser.add_argument("--runtime-root", type=Path, default=DEFAULT_RUNTIME_ROOT)
    parser.add_argument("--active-hours", type=float, default=8.0)
    parser.add_argument("--max-symbols", type=int, default=60)
    parser.add_argument("--max-candidate-age-minutes", type=float, default=12.0)
    parser.add_argument("--acceptance-window-minutes", type=int, default=180)
    parser.add_argument("--settlement-interval-minutes", type=float, default=15.0)
    parser.add_argument("--horizon-hours", type=float, default=168.0)
    args = parser.parse_args()

    runtime_root = args.runtime_root.resolve()
    lock_dir = runtime_root / "paper"
    lock_dir.mkdir(parents=True, exist_ok=True)
    lock_path = lock_dir / ".cycle.lock"
    with lock_path.open("a+", encoding="utf-8") as handle:
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print(MODEL)
            print("CYCLE_SKIPPED=LOCK_HELD")
            return 0
        try:
            rc, status = run_cycle(
                git_root=args.git_root,
                runtime_root=runtime_root,
                active_hours=args.active_hours,
                max_symbols=args.max_symbols,
                max_candidate_age_minutes=args.max_candidate_age_minutes,
                acceptance_window_minutes=args.acceptance_window_minutes,
                settlement_interval_minutes=args.settlement_interval_minutes,
                horizon_hours=args.horizon_hours,
            )
        except Exception as exc:
            print(MODEL)
            print("CYCLE_STATUS=FATAL")
            print(f"ERROR={type(exc).__name__}:{exc}")
            print("LIVE_ORDER_CHANGE=NO")
            return 2
    print_compact(status)
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
