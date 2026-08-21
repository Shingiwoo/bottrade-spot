from __future__ import annotations

"""Parity-first checkpoint contract for incremental SPOT V4 generation replay.

Research-only. Full replay remains source of truth. V1.1 persists the terminal
parity projection of the finalized prefix so an incremental resume can reproduce
exact output even when no new generation is processed after the checkpoint.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
import hashlib
import json
from typing import Any, Iterable, Mapping

MODEL = "SPOT_V4_INCREMENTAL_GENERATION_STATE_V1"
SCHEMA_VERSION = "1.1.0"
EXECUTION_EFFECT = "RESEARCH_SHADOW_ONLY"
MODE = "PARITY_FIRST"
STRATEGY_VERSION = "4.0.0-rc1-paper"
DETECTOR_CONTRACT = "FULL_HORIZON_MAX12_V1"

FULL_REPLAY = "FULL_REPLAY"
INCREMENTAL_REPLAY = "INCREMENTAL_REPLAY"

PRIOR_KEYS = (
    "generation_id",
    "spot_v4_generation_id",
    "state",
    "status",
    "execution_state",
    "blocked_at",
    "observed_at",
    "evaluated_at",
    "trigger_at",
    "blockers",
    "safety_blockers",
)

PARITY_KEYS = (
    "latest_stage",
    "latest_feed",
    "prior_after",
    "strategy_ready",
    "qualified",
    "rearm_state",
    "accepted_at",
    "generation_id",
    "plan_snapshot_id",
)


def _ts(value: Any) -> str | None:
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
    return stamp.astimezone(UTC).isoformat()


def _canonical(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {
            str(key): _canonical(item)
            for key, item in sorted(value.items(), key=lambda pair: str(pair[0]))
        }
    if isinstance(value, (list, tuple)):
        return [_canonical(item) for item in value]
    if isinstance(value, datetime):
        return _ts(value)
    return value


def _digest(value: Any) -> str:
    raw = json.dumps(
        _canonical(value),
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def canonical_prior(prior: Mapping[str, Any]) -> dict[str, Any]:
    """Persist exactly the fields consumed by generation re-arm prior semantics."""
    out: dict[str, Any] = {}
    for key in PRIOR_KEYS:
        if key not in prior:
            continue
        value = prior.get(key)
        if key in {"blocked_at", "observed_at", "evaluated_at", "trigger_at"}:
            value = _ts(value)
        elif key in {"blockers", "safety_blockers"}:
            if isinstance(value, (list, tuple, set, frozenset)):
                value = [str(item) for item in value]
            else:
                value = [str(value)] if value else []
        out[key] = value
    return out


def parity_projection(result: Mapping[str, Any]) -> dict[str, Any]:
    return {key: _canonical(result.get(key)) for key in PARITY_KEYS}


def make_identity(
    *,
    symbol: str,
    lineage_id: str,
    scan_anchor_at: Any,
    cutover_at: Any,
    previous_terminal_at: Any = None,
    strategy_version: str = STRATEGY_VERSION,
    detector_contract: str = DETECTOR_CONTRACT,
) -> dict[str, Any]:
    symbol_text = str(symbol or "").upper()
    lineage_text = str(lineage_id or "")
    anchor = _ts(scan_anchor_at)
    cutover = _ts(cutover_at)
    terminal = _ts(previous_terminal_at)
    if not symbol_text:
        raise ValueError("SYMBOL_REQUIRED")
    if not lineage_text:
        raise ValueError("LINEAGE_ID_REQUIRED")
    if anchor is None:
        raise ValueError("SCAN_ANCHOR_REQUIRED")
    if cutover is None:
        raise ValueError("CUTOVER_REQUIRED")
    return {
        "symbol": symbol_text,
        "lineage_id": lineage_text,
        "scan_anchor_at": anchor,
        "cutover_at": cutover,
        "previous_terminal_at": terminal,
        "strategy_version": str(strategy_version),
        "detector_contract": str(detector_contract),
    }


def detection_fingerprint(*, lineage_id: str, generation: Mapping[str, Any]) -> str:
    """Stable point-in-time token used only to validate the historical prefix."""
    trigger_at = _ts(generation.get("trigger_at"))
    if trigger_at is None:
        raise ValueError("GENERATION_TRIGGER_AT_REQUIRED")
    higher_low = (
        generation.get("higher_low")
        if isinstance(generation.get("higher_low"), Mapping)
        else {}
    )
    payload = {
        "lineage_id": str(lineage_id),
        "trigger_at": trigger_at,
        "breakout_level": generation.get("breakout_level"),
        "structural_pivot": higher_low.get("price"),
        "event": str(
            generation.get("event")
            or generation.get("trigger_type")
            or "STRUCTURE_TRIGGER"
        ),
    }
    return "IG-" + _digest(payload)[:24]


def _checkpoint_digest(payload: Mapping[str, Any]) -> str:
    body = dict(payload)
    body.pop("checkpoint_digest", None)
    return _digest(body)


def build_checkpoint(
    *,
    identity: Mapping[str, Any],
    finalized_generation_ids: Iterable[str],
    prior_after: Mapping[str, Any],
    latest_stage: Mapping[str, Any] | None,
    terminal_projection: Mapping[str, Any] | None = None,
    pending_tail_generation_id: str | None = None,
    observed_at: Any,
) -> dict[str, Any]:
    ids = [str(item) for item in finalized_generation_ids if str(item)]
    if len(ids) != len(set(ids)):
        raise ValueError("FINALIZED_GENERATION_IDS_NOT_UNIQUE")
    pending = str(pending_tail_generation_id or "") or None
    if pending is not None and pending in ids:
        raise ValueError("PENDING_TAIL_ALREADY_FINALIZED")
    stamp = _ts(observed_at)
    if stamp is None:
        raise ValueError("OBSERVED_AT_REQUIRED")
    if ids and not isinstance(terminal_projection, Mapping):
        raise ValueError("TERMINAL_PROJECTION_REQUIRED_FOR_FINALIZED_PREFIX")
    terminal = (
        parity_projection(terminal_projection)
        if isinstance(terminal_projection, Mapping)
        else None
    )
    payload: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "mode": MODE,
        "identity": _canonical(dict(identity)),
        "finalized_generation_ids": ids,
        "finalized_prefix_digest": _digest(ids),
        "prior_after": canonical_prior(prior_after),
        "latest_stage": (
            _canonical(dict(latest_stage))
            if isinstance(latest_stage, Mapping)
            else None
        ),
        "terminal_projection": terminal,
        "pending_tail_generation_id": pending,
        "observed_at": stamp,
    }
    payload["checkpoint_digest"] = _checkpoint_digest(payload)
    return payload


def validate_checkpoint(
    checkpoint: Mapping[str, Any],
    identity: Mapping[str, Any],
) -> tuple[bool, str]:
    if checkpoint.get("model") != MODEL:
        return False, "CHECKPOINT_MODEL_MISMATCH"
    if checkpoint.get("schema_version") != SCHEMA_VERSION:
        return False, "CHECKPOINT_SCHEMA_MISMATCH"
    if checkpoint.get("execution_effect") != EXECUTION_EFFECT:
        return False, "CHECKPOINT_EXECUTION_EFFECT_MISMATCH"
    if checkpoint.get("mode") != MODE:
        return False, "CHECKPOINT_MODE_MISMATCH"
    if _canonical(checkpoint.get("identity")) != _canonical(dict(identity)):
        return False, "CHECKPOINT_IDENTITY_MISMATCH"

    ids = checkpoint.get("finalized_generation_ids")
    if not isinstance(ids, list) or any(
        not isinstance(item, str) or not item for item in ids
    ):
        return False, "CHECKPOINT_FINALIZED_IDS_INVALID"
    if len(ids) != len(set(ids)):
        return False, "CHECKPOINT_FINALIZED_IDS_NOT_UNIQUE"
    if checkpoint.get("finalized_prefix_digest") != _digest(ids):
        return False, "CHECKPOINT_PREFIX_DIGEST_MISMATCH"

    prior = checkpoint.get("prior_after")
    if not isinstance(prior, Mapping):
        return False, "CHECKPOINT_PRIOR_MISSING"

    terminal = checkpoint.get("terminal_projection")
    if ids:
        if not isinstance(terminal, Mapping):
            return False, "CHECKPOINT_TERMINAL_PROJECTION_MISSING"
        if any(key not in terminal for key in PARITY_KEYS):
            return False, "CHECKPOINT_TERMINAL_PROJECTION_INCOMPLETE"
    elif terminal not in (None, {}) and not isinstance(terminal, Mapping):
        return False, "CHECKPOINT_TERMINAL_PROJECTION_INVALID"

    pending = checkpoint.get("pending_tail_generation_id")
    if pending not in (None, "") and (
        not isinstance(pending, str) or pending in ids
    ):
        return False, "CHECKPOINT_PENDING_TAIL_INVALID"
    if checkpoint.get("checkpoint_digest") != _checkpoint_digest(checkpoint):
        return False, "CHECKPOINT_DIGEST_MISMATCH"
    return True, "PASS"


@dataclass(frozen=True)
class IncrementalPlan:
    mode: str
    fallback_reason: str | None
    start_index: int
    prior: Mapping[str, Any]
    latest_stage: Mapping[str, Any] | None
    terminal_projection: Mapping[str, Any] | None
    finalized_generation_skipped: int
    pending_generation_rechecked: int
    new_generation_count: int
    detected_generation_count: int

    def as_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "fallback_reason": self.fallback_reason,
            "start_index": self.start_index,
            "prior": dict(self.prior),
            "latest_stage": (
                dict(self.latest_stage)
                if isinstance(self.latest_stage, Mapping)
                else None
            ),
            "terminal_projection": (
                dict(self.terminal_projection)
                if isinstance(self.terminal_projection, Mapping)
                else None
            ),
            "finalized_generation_skipped": self.finalized_generation_skipped,
            "pending_generation_rechecked": self.pending_generation_rechecked,
            "new_generation_count": self.new_generation_count,
            "detected_generation_count": self.detected_generation_count,
        }


def _full_plan(
    reason: str,
    detection_ids: list[str],
    baseline_prior: Mapping[str, Any],
) -> IncrementalPlan:
    return IncrementalPlan(
        mode=FULL_REPLAY,
        fallback_reason=reason,
        start_index=0,
        prior=canonical_prior(baseline_prior),
        latest_stage=None,
        terminal_projection=None,
        finalized_generation_skipped=0,
        pending_generation_rechecked=0,
        new_generation_count=len(detection_ids),
        detected_generation_count=len(detection_ids),
    )


def plan_incremental_replay(
    *,
    checkpoint: Mapping[str, Any] | None,
    identity: Mapping[str, Any],
    detection_ids: Iterable[str],
    baseline_prior: Mapping[str, Any],
) -> IncrementalPlan:
    ids = [str(item) for item in detection_ids if str(item)]
    if len(ids) != len(set(ids)):
        return _full_plan("CURRENT_DETECTION_IDS_NOT_UNIQUE", ids, baseline_prior)
    if not isinstance(checkpoint, Mapping):
        return _full_plan("CHECKPOINT_MISSING", ids, baseline_prior)

    valid, reason = validate_checkpoint(checkpoint, identity)
    if not valid:
        return _full_plan(reason, ids, baseline_prior)

    finalized = list(checkpoint.get("finalized_generation_ids") or [])
    if len(finalized) > len(ids):
        return _full_plan("DETECTION_PREFIX_SHRANK", ids, baseline_prior)
    if ids[: len(finalized)] != finalized:
        return _full_plan("DETECTION_PREFIX_MISMATCH", ids, baseline_prior)

    pending = str(checkpoint.get("pending_tail_generation_id") or "") or None
    pending_rechecked = 0
    if pending is not None:
        if len(ids) <= len(finalized) or ids[len(finalized)] != pending:
            return _full_plan("PENDING_TAIL_MISMATCH", ids, baseline_prior)
        pending_rechecked = 1

    start = len(finalized)
    old_known_count = len(finalized) + pending_rechecked
    latest_stage = checkpoint.get("latest_stage")
    terminal = checkpoint.get("terminal_projection")
    return IncrementalPlan(
        mode=INCREMENTAL_REPLAY,
        fallback_reason=None,
        start_index=start,
        prior=canonical_prior(checkpoint.get("prior_after") or {}),
        latest_stage=(
            dict(latest_stage)
            if isinstance(latest_stage, Mapping)
            else None
        ),
        terminal_projection=(
            parity_projection(terminal)
            if isinstance(terminal, Mapping)
            else None
        ),
        finalized_generation_skipped=len(finalized),
        pending_generation_rechecked=pending_rechecked,
        new_generation_count=max(0, len(ids) - old_known_count),
        detected_generation_count=len(ids),
    )


def checkpoint_from_records(
    *,
    identity: Mapping[str, Any],
    records: Iterable[Mapping[str, Any]],
    baseline_prior: Mapping[str, Any],
    observed_at: Any,
) -> dict[str, Any]:
    """Build a checkpoint from ordered full-replay records.

    Every finalized record must include result_after, which captures the exact
    parity projection after that finalized generation. The unresolved newest
    generation, if any, remains pending and is rechecked on resume.
    """
    rows = [dict(row) for row in records if isinstance(row, Mapping)]
    finalized: list[str] = []
    prior = canonical_prior(baseline_prior)
    latest_stage: Mapping[str, Any] | None = None
    terminal_projection: Mapping[str, Any] | None = None
    pending: str | None = None

    for index, row in enumerate(rows):
        generation_id = str(row.get("generation_id") or "")
        if not generation_id:
            raise ValueError("RECORD_GENERATION_ID_REQUIRED")
        finalizable = bool(row.get("finalizable"))

        if not finalizable:
            if index != len(rows) - 1:
                raise ValueError("NON_FINALIZABLE_GENERATION_MUST_BE_TAIL")
            pending = generation_id
            prior_before = row.get("prior_before")
            if not isinstance(prior_before, Mapping):
                raise ValueError("PENDING_PRIOR_BEFORE_REQUIRED")
            prior = canonical_prior(prior_before)
            break

        prior_after = row.get("prior_after")
        if not isinstance(prior_after, Mapping):
            raise ValueError("FINALIZED_PRIOR_AFTER_REQUIRED")
        result_after = row.get("result_after")
        if not isinstance(result_after, Mapping):
            raise ValueError("FINALIZED_RESULT_AFTER_REQUIRED")

        finalized.append(generation_id)
        prior = canonical_prior(prior_after)
        terminal_projection = parity_projection(result_after)
        stage = terminal_projection.get("latest_stage")
        latest_stage = dict(stage) if isinstance(stage, Mapping) else None

    return build_checkpoint(
        identity=identity,
        finalized_generation_ids=finalized,
        prior_after=prior,
        latest_stage=latest_stage,
        terminal_projection=terminal_projection,
        pending_tail_generation_id=pending,
        observed_at=observed_at,
    )


def compare_parity(
    full_result: Mapping[str, Any],
    incremental_result: Mapping[str, Any],
) -> dict[str, Any]:
    full = parity_projection(full_result)
    incremental = parity_projection(incremental_result)
    mismatches = {
        key: {"full": full.get(key), "incremental": incremental.get(key)}
        for key in PARITY_KEYS
        if full.get(key) != incremental.get(key)
    }
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "parity": not mismatches,
        "mismatch_count": len(mismatches),
        "mismatches": mismatches,
        "full_digest": _digest(full),
        "incremental_digest": _digest(incremental),
    }


def status_payload() -> dict[str, Any]:
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "mode": MODE,
        "live_owner": False,
        "full_replay_source_of_truth": True,
        "terminal_projection_persisted": True,
        "strategy_qualification_changed": False,
        "risk_policy_changed": False,
        "room_policy_changed": False,
        "smc_policy_changed": False,
        "anti_chase_policy_changed": False,
        "freshness_policy_changed": False,
        "scheduler_policy_changed": False,
    }
