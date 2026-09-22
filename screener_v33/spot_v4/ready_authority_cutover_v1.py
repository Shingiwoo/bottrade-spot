from __future__ import annotations

"""Shared Phase-8D READY authority cutover contract.

The authority file is the single switch read by both the legacy V4 RC1 paper
READY owner and the Unified BS canonical-plan owner. Missing/invalid authority
state fails closed to the legacy owner. A valid activation affects only
decisions at or after cutover_at.
"""

from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_READY_AUTHORITY_CUTOVER_V1"
SCHEMA_VERSION = "1.0.0"

LEGACY_READY_OWNER = "V4_RC1_PAPER_READY_OWNER"
NEW_READY_OWNER = "SPOT_V4_CANONICAL_BS_PLAN_READY_V1"
ACTIVATION_MODE = "ATOMIC_POST_CUTOVER_ONLY"
SUPERSEDED_STAGE = "V4_READY_SUPERSEDED_BY_UNIFIED_BS"
SUPERSEDED_STATUS = "READY_SUPERSEDED_BY_UNIFIED_BS"

DEFAULT_STATE_ROOT = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_ready_authority_v1"
)
DEFAULT_AUTHORITY_PATH = DEFAULT_STATE_ROOT / "authority.json"


def parse_timestamp(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        dt = value
    else:
        try:
            dt = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
        except (TypeError, ValueError):
            return None
    if dt.tzinfo is None or dt.utcoffset() is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def utc_iso(value: Any) -> str | None:
    dt = parse_timestamp(value)
    return dt.isoformat().replace("+00:00", "Z") if dt else None


def make_authority_state(
    *,
    cutover_at: Any,
    deployed_source_sha: str,
    activated_at: Any = None,
) -> dict[str, Any]:
    cutover = parse_timestamp(cutover_at)
    activated = parse_timestamp(activated_at) or datetime.now(UTC)
    sha = str(deployed_source_sha or "").strip()
    if cutover is None:
        raise ValueError("READY_AUTHORITY_CUTOVER_AT_INVALID")
    if not sha:
        raise ValueError("READY_AUTHORITY_DEPLOY_SHA_REQUIRED")
    if cutover > activated:
        # A future scheduled cutover is valid, but record the activation write
        # time separately. Both owners continue using the legacy owner until the
        # timestamp is reached.
        pass
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "activation_mode": ACTIVATION_MODE,
        "cutover_at": utc_iso(cutover),
        "activated_at": utc_iso(activated),
        "active_ready_owner": NEW_READY_OWNER,
        "superseded_ready_owner": LEGACY_READY_OWNER,
        "deployed_source_sha": sha,
        "retroactive_ready": False,
        "duplicate_ready_owner_allowed": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }


def validate_authority_state(state: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(state, Mapping):
        return None
    if str(state.get("model") or "") != MODEL:
        return None
    if str(state.get("schema_version") or "") != SCHEMA_VERSION:
        return None
    if str(state.get("activation_mode") or "") != ACTIVATION_MODE:
        return None
    if str(state.get("active_ready_owner") or "") != NEW_READY_OWNER:
        return None
    if str(state.get("superseded_ready_owner") or "") != LEGACY_READY_OWNER:
        return None
    if state.get("duplicate_ready_owner_allowed") is not False:
        return None
    if state.get("retroactive_ready") is not False:
        return None
    cutover = parse_timestamp(state.get("cutover_at"))
    if cutover is None:
        return None
    normalized = deepcopy(dict(state))
    normalized["cutover_at"] = utc_iso(cutover)
    return normalized


def authority_active_for(
    state: Mapping[str, Any] | None,
    event_at: Any,
) -> bool:
    validated = validate_authority_state(state)
    event = parse_timestamp(event_at)
    if validated is None or event is None:
        return False
    cutover = parse_timestamp(validated["cutover_at"])
    return bool(cutover is not None and event >= cutover)


def authority_status(
    state: Mapping[str, Any] | None,
    *,
    at: Any = None,
) -> dict[str, Any]:
    validated = validate_authority_state(state)
    now = parse_timestamp(at) or datetime.now(UTC)
    if validated is None:
        return {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "status": "LEGACY_OWNER_ACTIVE",
            "active_ready_owner": LEGACY_READY_OWNER,
            "superseded_ready_owner": None,
            "cutover_at": None,
            "duplicate_ready_owner": False,
        }
    cutover = parse_timestamp(validated["cutover_at"])
    active = bool(cutover is not None and now >= cutover)
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": "UNIFIED_OWNER_ACTIVE" if active else "CUTOVER_SCHEDULED",
        "active_ready_owner": NEW_READY_OWNER if active else LEGACY_READY_OWNER,
        "superseded_ready_owner": LEGACY_READY_OWNER if active else None,
        "cutover_at": validated["cutover_at"],
        "deployed_source_sha": validated.get("deployed_source_sha"),
        "duplicate_ready_owner": False,
    }


def apply_legacy_ready_supersession(
    record: Mapping[str, Any],
    authority_state: Mapping[str, Any] | None,
) -> dict[str, Any]:
    """Disable legacy canonical READY for post-cutover rows.

    Pre-cutover rows are returned byte-semantically unchanged as a mapping copy.
    Post-cutover rows remain diagnostic only and cannot be consumed as canonical
    READY or frozen into the legacy paper lifecycle.
    """
    row = deepcopy(dict(record))
    event_at = (
        row.get("ready_at")
        or row.get("trigger_at")
        or row.get("decision_at")
        or row.get("created_at")
    )
    if not authority_active_for(authority_state, event_at):
        return row

    prior_signal_id = row.get("signal_id")
    row.update({
        "status": SUPERSEDED_STATUS,
        "event_type": SUPERSEDED_STATUS,
        "canonical_ready": False,
        "paper_execution_eligible": False,
        "live_execution_eligible": False,
        "legacy_ready_suppressed": True,
        "ready_authority_owner": NEW_READY_OWNER,
        "superseded_ready_owner": LEGACY_READY_OWNER,
        "ready_authority_cutover_at": validate_authority_state(authority_state)["cutover_at"],
        "signal_id": None,
    })
    if prior_signal_id:
        row["legacy_diagnostic_signal_id"] = prior_signal_id
    return row


def apply_legacy_stage_supersession(
    stage: Mapping[str, Any],
    authority_state: Mapping[str, Any] | None,
) -> dict[str, Any]:
    row = deepcopy(dict(stage))
    state = str(row.get("state") or row.get("status") or "").upper()
    if state not in {"V4_SHADOW_READY", "READY_SIGNAL", "PAPER_READY"}:
        return row
    event_at = row.get("trigger_at") or row.get("ready_at") or row.get("decision_at")
    if not authority_active_for(authority_state, event_at):
        return row

    row["state"] = SUPERSEDED_STAGE
    row["status"] = SUPERSEDED_STATUS
    row["canonical_ready"] = False
    row["paper_execution_eligible"] = False
    row["legacy_ready_suppressed"] = True
    row["ready_authority_owner"] = NEW_READY_OWNER
    row["superseded_ready_owner"] = LEGACY_READY_OWNER
    row["ready_authority_cutover_at"] = validate_authority_state(authority_state)["cutover_at"]
    blockers = [str(x) for x in row.get("blockers") or [] if str(x)]
    if "READY_AUTHORITY_SUPERSEDED" not in blockers:
        blockers.append("READY_AUTHORITY_SUPERSEDED")
    row["blockers"] = blockers
    return row


__all__ = [
    "ACTIVATION_MODE",
    "DEFAULT_AUTHORITY_PATH",
    "DEFAULT_STATE_ROOT",
    "LEGACY_READY_OWNER",
    "MODEL",
    "NEW_READY_OWNER",
    "SCHEMA_VERSION",
    "SUPERSEDED_STAGE",
    "SUPERSEDED_STATUS",
    "apply_legacy_ready_supersession",
    "apply_legacy_stage_supersession",
    "authority_active_for",
    "authority_status",
    "make_authority_state",
    "parse_timestamp",
    "utc_iso",
    "validate_authority_state",
]
