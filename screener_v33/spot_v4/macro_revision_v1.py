from __future__ import annotations

"""MACRO-M7 immutable revision / reforecast bridge.

M7 is an observational/operator publication layer. It may flag that a weekly
macro reforecast is required and may publish an operator-authored immutable
revision chain. It has no candidate, READY, Paper, Telegram trigger, BE, or
LIVE-order authority.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
import hashlib
import json
import os
from pathlib import Path
import re
from typing import Any, Mapping, Sequence
from zoneinfo import ZoneInfo

from .macro_baseline_v1 import (
    DECISION_AUTHORITY,
    EXECUTION_EFFECT,
    READY_EFFECT,
    SOP_VERSION,
    validate_baseline,
)

MODEL = "SPOT_V4_MACRO_REVISION_V1"
SCHEMA_VERSION = "1.0.0"
ACTIVE_POINTER_MODEL = "SPOT_V4_MACRO_REVISION_ACTIVE_POINTER_V1"
WIB = ZoneInfo("Asia/Jakarta")
DEFAULT_STATE_ROOT = Path("research/spot_v4_weekly_macro_context_v1")
LEGACY_STATE_BASENAME = "spot_v4_macro_context_v1"
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{2,127}$")
PATH_STATES = {"KEEP", "MINOR_REVISE", "REBASE", "FAILED"}
# Keep M7 import-compatible with the currently deployed M1 V1.1 parser
# until the queued midnight W42 baseline module upgrade completes.
SUPPORTED_SOP_VERSIONS = frozenset({
    "SOP_WEEKLY_MACRO_BTC_V1_1",
    "SOP_WEEKLY_MACRO_BTC_V1_4",
})
REBASE_REASONS = {
    "REBASE_DATA_SURPRISE",
    "REBASE_RATES_DXY",
    "REBASE_GEOPOLITICAL_ENERGY",
    "REBASE_TECHNICAL_BREAK",
    "REBASE_FLOW_REGIME",
    "REBASE_CATALYST_FAILURE",
    "REBASE_CATALYST_ABSORPTION",
}
OVERRIDE_FIELDS = {
    "weekly_regime", "macro_cluster_state", "macro_consistency",
    "financial_conditions", "liquidity_regime", "macro_confidence",
    "btc_base_path", "btc_bull_path", "btc_bear_path",
    "btc_bull_switch", "btc_bear_switch", "btc_path_state",
    "major_support", "major_resistance", "macro_alignment", "macro_risk",
    "scheduled_events", "main_high_risk_windows_wib",
}
REQUIRED = (
    "schema", "schema_version", "revision_id", "baseline_id", "week_id",
    "revision_number", "parent_revision_id", "parent_content_hash",
    "generated_at", "generated_at_wib", "sop_version", "path_status",
    "reforecast_required", "rebase_reason", "reasoning_summary",
    "reasoning_provenance", "source_macro_context_id",
    "source_macro_context_as_of", "source_event_state_id",
    "source_reaction_snapshot_id", "authority",
)


class MacroRevisionValidationError(ValueError):
    def __init__(self, errors: Sequence[str]):
        self.errors = tuple(str(x) for x in errors)
        super().__init__("; ".join(self.errors))


class MacroRevisionPublishError(RuntimeError):
    pass


@dataclass(frozen=True)
class RevisionPublishResult:
    status: str
    revision_id: str
    revision_number: int
    content_hash: str
    revision_path: str
    active_pointer_path: str
    idempotent: bool

    def as_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "revision_id": self.revision_id,
            "revision_number": self.revision_number,
            "content_hash": self.content_hash,
            "revision_path": self.revision_path,
            "active_pointer_path": self.active_pointer_path,
            "idempotent": self.idempotent,
            "decision_authority": DECISION_AUTHORITY,
            "ready_effect": READY_EFFECT,
            "execution_effect": EXECUTION_EFFECT,
        }


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def content_hash(payload: Mapping[str, Any]) -> str:
    row = dict(payload)
    row.pop("content_hash", None)
    # Activation metadata belongs to the mutable active pointer, not the
    # immutable operator-authored revision identity.
    row.pop("activated_at", None)
    row.pop("revision_path", None)
    return hashlib.sha256(_canonical(row).encode("utf-8")).hexdigest()


def _parse_ts(value: Any, field: str, errors: list[str]) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{field}:REQUIRED")
        return None
    try:
        stamp = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        errors.append(f"{field}:INVALID_ISO8601")
        return None
    if stamp.tzinfo is None or stamp.utcoffset() is None:
        errors.append(f"{field}:TIMEZONE_REQUIRED")
        return None
    return stamp


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_revision(
    payload: Mapping[str, Any],
    *,
    baseline: Mapping[str, Any] | None = None,
    require_content_hash: bool = False,
) -> dict[str, Any]:
    if not isinstance(payload, Mapping):
        raise MacroRevisionValidationError(("revision:MAPPING_REQUIRED",))
    data, errors = dict(payload), []
    for field in REQUIRED:
        if field not in data:
            errors.append(f"{field}:REQUIRED")
    if data.get("schema") != MODEL:
        errors.append(f"schema:MUST_EQUAL_{MODEL}")
    if data.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version:MUST_EQUAL_{SCHEMA_VERSION}")
    if data.get("sop_version") not in SUPPORTED_SOP_VERSIONS:
        errors.append("sop_version:UNSUPPORTED_CANONICAL_VERSION")
    revision_id = str(data.get("revision_id") or "")
    if not ID_RE.fullmatch(revision_id):
        errors.append("revision_id:INVALID")
    try:
        number = int(data.get("revision_number"))
    except (TypeError, ValueError):
        number = 0
    if number < 1:
        errors.append("revision_number:MUST_BE_POSITIVE_INTEGER")
    parent = data.get("parent_revision_id")
    if number == 1 and parent not in (None, ""):
        errors.append("parent_revision_id:FIRST_REVISION_MUST_BE_NULL")
    if number > 1 and not _nonempty(parent):
        errors.append("parent_revision_id:REQUIRED_AFTER_FIRST_REVISION")
    if not _nonempty(data.get("parent_content_hash")):
        errors.append("parent_content_hash:REQUIRED")

    generated = _parse_ts(data.get("generated_at"), "generated_at", errors)
    generated_wib = _parse_ts(data.get("generated_at_wib"), "generated_at_wib", errors)
    source_as_of = _parse_ts(data.get("source_macro_context_as_of"), "source_macro_context_as_of", errors)
    if generated and generated_wib:
        if generated_wib.utcoffset() != timedelta(hours=7):
            errors.append("generated_at_wib:UTC_PLUS_07_REQUIRED")
        if abs((generated.astimezone(UTC) - generated_wib.astimezone(UTC)).total_seconds()) > 1:
            errors.append("generated_at_wib:INSTANT_MISMATCH")
    if generated and source_as_of and source_as_of.astimezone(UTC) > generated.astimezone(UTC):
        errors.append("source_macro_context_as_of:CANNOT_BE_FUTURE_OF_REVISION")

    path_status = str(data.get("path_status") or "")
    if path_status not in PATH_STATES:
        errors.append("path_status:INVALID")
    reason = data.get("rebase_reason")
    if path_status in {"REBASE", "FAILED"}:
        if reason not in REBASE_REASONS:
            errors.append("rebase_reason:REQUIRED_VALID_FOR_REBASE_OR_FAILED")
    elif reason not in (None, ""):
        errors.append("rebase_reason:MUST_BE_NULL_FOR_KEEP_OR_MINOR_REVISE")
    if data.get("reforecast_required") is not False:
        errors.append("reforecast_required:PUBLISHED_REVISION_MUST_RESOLVE_REQUEST_FALSE")
    if not _nonempty(data.get("reasoning_summary")):
        errors.append("reasoning_summary:REQUIRED")
    provenance = data.get("reasoning_provenance")
    if not isinstance(provenance, Mapping):
        errors.append("reasoning_provenance:MAPPING_REQUIRED")
    else:
        for key in ("operator", "reasoning_mode", "created_from"):
            if not _nonempty(provenance.get(key)):
                errors.append(f"reasoning_provenance.{key}:REQUIRED")
    if not _nonempty(data.get("source_macro_context_id")):
        errors.append("source_macro_context_id:REQUIRED")
    if not any(data.get(k) not in (None, "", [], {}) for k in OVERRIDE_FIELDS) and path_status != "KEEP":
        errors.append("revision:NON_KEEP_REQUIRES_AT_LEAST_ONE_OVERRIDE")

    authority = data.get("authority")
    if not isinstance(authority, Mapping):
        errors.append("authority:MAPPING_REQUIRED")
    else:
        for key, wanted in {
            "decision_authority": DECISION_AUTHORITY,
            "ready_effect": READY_EFFECT,
            "execution_effect": EXECUTION_EFFECT,
        }.items():
            if str(authority.get(key) or "").upper() != wanted:
                errors.append(f"authority.{key}:MUST_BE_{wanted}")

    if baseline is not None:
        try:
            base = validate_baseline(baseline, require_content_hash=("content_hash" in baseline))
        except Exception as exc:
            errors.append(f"baseline:INVALID:{type(exc).__name__}")
        else:
            if data.get("baseline_id") != base.get("baseline_id"):
                errors.append("baseline_id:MISMATCH_ACTIVE_BASELINE")
            if data.get("week_id") != base.get("week_id"):
                errors.append("week_id:MISMATCH_ACTIVE_BASELINE")
            if data.get("sop_version") != base.get("sop_version"):
                errors.append("sop_version:MISMATCH_ACTIVE_BASELINE_SOP")

    expected = content_hash(data)
    supplied = data.get("content_hash")
    if require_content_hash and not _nonempty(supplied):
        errors.append("content_hash:REQUIRED")
    if supplied not in (None, "") and supplied != expected:
        errors.append("content_hash:MISMATCH")
    if errors:
        raise MacroRevisionValidationError(errors)
    return data


def prepare_revision(payload: Mapping[str, Any], *, baseline: Mapping[str, Any] | None = None) -> dict[str, Any]:
    row = dict(payload)
    row.pop("content_hash", None)
    validate_revision(row, baseline=baseline)
    row["content_hash"] = content_hash(row)
    validate_revision(row, baseline=baseline, require_content_hash=True)
    return row


def evaluate_reforecast_requirement(
    event_state: Mapping[str, Any] | None,
    reaction_snapshot: Mapping[str, Any] | None,
    *,
    active_revision: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    event = dict(event_state) if isinstance(event_state, Mapping) else {}
    reaction = dict(reaction_snapshot) if isinstance(reaction_snapshot, Mapping) else {}
    revision = dict(active_revision) if isinstance(active_revision, Mapping) else {}

    reason: str | None = None
    catalyst = str(reaction.get("catalyst_state") or "")
    explicit_reason = reaction.get("rebase_reason") or event.get("rebase_reason")
    explicit_required = reaction.get("reforecast_required") is True or event.get("reforecast_required") is True
    if explicit_required and explicit_reason in REBASE_REASONS:
        reason = str(explicit_reason)
    elif catalyst == "POSITIVE_CATALYST_FAILED":
        reason = "REBASE_CATALYST_FAILURE"
    elif catalyst == "NEGATIVE_CATALYST_ABSORBED":
        reason = "REBASE_CATALYST_ABSORPTION"
    elif catalyst == "CATALYST_CONFLICT":
        reason = "REBASE_RATES_DXY"

    if reason is None:
        return {
            "reforecast_required": False,
            "rebase_reason": None,
            "trigger_source": None,
            "decision_authority": DECISION_AUTHORITY,
            "ready_effect": READY_EFFECT,
            "execution_effect": EXECUTION_EFFECT,
        }

    event_id = event.get("event_state_id")
    reaction_id = reaction.get("reaction_snapshot_id")
    consumed = (
        revision
        and revision.get("source_event_state_id") == event_id
        and revision.get("source_reaction_snapshot_id") == reaction_id
    )
    return {
        "reforecast_required": not bool(consumed),
        "rebase_reason": None if consumed else reason,
        "trigger_source": None if consumed else (
            "MACRO_REACTION_SNAPSHOT" if reaction_id else "MACRO_EVENT_STATE"
        ),
        "trigger_event_state_id": event_id,
        "trigger_reaction_snapshot_id": reaction_id,
        "decision_authority": DECISION_AUTHORITY,
        "ready_effect": READY_EFFECT,
        "execution_effect": EXECUTION_EFFECT,
    }


def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(dict(payload), indent=2, sort_keys=True, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _immutable_json(path: Path, payload: Mapping[str, Any]) -> bool:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = _canonical(payload) + "\n"
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    except FileExistsError:
        try:
            existing = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise MacroRevisionPublishError(f"IMMUTABLE_EXISTING_INVALID:{path}") from exc
        if _canonical(existing) != _canonical(dict(payload)):
            raise MacroRevisionPublishError(f"IMMUTABLE_COLLISION:{path}")
        return False
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(raw)
        fh.flush()
        os.fsync(fh.fileno())
    return True


def _read_json(path: Path) -> dict[str, Any] | None:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, json.JSONDecodeError) as exc:
        raise MacroRevisionPublishError(f"STATE_JSON_INVALID:{path}") from exc
    if not isinstance(raw, Mapping):
        raise MacroRevisionPublishError(f"STATE_JSON_NOT_OBJECT:{path}")
    return dict(raw)


def _active_baseline(root: Path) -> dict[str, Any]:
    pointer = _read_json(root / "macro_baseline_active.json")
    if not pointer:
        raise MacroRevisionPublishError("ACTIVE_BASELINE_MISSING")
    candidates = []
    path = Path(str(pointer.get("baseline_path") or ""))
    if str(path):
        candidates.append(path if path.is_absolute() else root / path)
    if pointer.get("baseline_id"):
        candidates.append(root / "baselines" / f"{pointer['baseline_id']}.json")
    candidates.append(root / "latest_baseline.json")
    for candidate in candidates:
        row = _read_json(candidate)
        if row:
            return validate_baseline(row, require_content_hash=("content_hash" in row))
    raise MacroRevisionPublishError("ACTIVE_BASELINE_CONTENT_MISSING")


def _active_revision(root: Path) -> dict[str, Any] | None:
    pointer = _read_json(root / "macro_revision_active.json")
    if not pointer:
        return None
    if pointer.get("schema") == MODEL:
        return pointer
    revision_id = pointer.get("revision_id")
    path = Path(str(pointer.get("revision_path") or ""))
    candidates = []
    if str(path):
        candidates.append(path if path.is_absolute() else root / path)
    if revision_id:
        candidates.append(root / "revisions" / f"{revision_id}.json")
    for candidate in candidates:
        row = _read_json(candidate)
        if row:
            return row
    raise MacroRevisionPublishError("ACTIVE_REVISION_CONTENT_MISSING")


def publish_revision(
    payload: Mapping[str, Any],
    *,
    state_root: Path | str = DEFAULT_STATE_ROOT,
    activated_at: datetime | None = None,
) -> RevisionPublishResult:
    root = Path(state_root)
    if LEGACY_STATE_BASENAME in root.resolve().parts:
        raise MacroRevisionPublishError("LEGACY_MACRO_NAMESPACE_FORBIDDEN")
    baseline = _active_baseline(root)
    row = prepare_revision(payload, baseline=baseline)
    revision_id = str(row["revision_id"])
    number = int(row["revision_number"])
    digest = str(row["content_hash"])
    current = _active_revision(root)
    # A weekly rollover resets the revision number for the new M1 baseline.
    # The immutable W41 M7 revision remains stored and the old pointer is not
    # deleted, but must not be validated/treated as the W42 parent.
    if current and (
        current.get("baseline_id") != baseline.get("baseline_id")
        or current.get("week_id") != baseline.get("week_id")
    ):
        current = None

    if current:
        current = validate_revision(current, baseline=baseline, require_content_hash=("content_hash" in current))
        if current.get("revision_id") == revision_id and current.get("content_hash") == digest:
            return RevisionPublishResult(
                "REVISION_ALREADY_ACTIVE", revision_id, number, digest,
                str(root / "revisions" / f"{revision_id}.json"),
                str(root / "macro_revision_active.json"), True,
            )
        expected_number = int(current.get("revision_number") or 0) + 1
        expected_parent = current.get("revision_id")
        expected_parent_hash = current.get("content_hash")
    else:
        expected_number = 1
        expected_parent = None
        expected_parent_hash = baseline.get("content_hash")

    if number != expected_number:
        raise MacroRevisionPublishError(f"REVISION_NUMBER_OUT_OF_SEQUENCE:{number}!={expected_number}")
    if row.get("parent_revision_id") != expected_parent:
        raise MacroRevisionPublishError("PARENT_REVISION_ID_MISMATCH")
    if row.get("parent_content_hash") != expected_parent_hash:
        raise MacroRevisionPublishError("PARENT_CONTENT_HASH_MISMATCH")

    stamp = activated_at or datetime.now(UTC)
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    stamp = stamp.astimezone(UTC)
    generated = datetime.fromisoformat(str(row["generated_at"]).replace("Z", "+00:00")).astimezone(UTC)
    if stamp < generated:
        raise MacroRevisionPublishError("ACTIVATION_BEFORE_REVISION_GENERATED")

    path = root / "revisions" / f"{revision_id}.json"
    created = _immutable_json(path, row)
    pointer = {
        "schema": ACTIVE_POINTER_MODEL,
        "schema_version": "1.0.0",
        "revision_id": revision_id,
        "revision_number": number,
        "baseline_id": row.get("baseline_id"),
        "week_id": row.get("week_id"),
        "content_hash": digest,
        "revision_path": str(path),
        "activated_at": stamp.isoformat().replace("+00:00", "Z"),
        "source_macro_context_id": row.get("source_macro_context_id"),
        "decision_authority": DECISION_AUTHORITY,
        "ready_effect": READY_EFFECT,
        "execution_effect": EXECUTION_EFFECT,
    }
    _atomic_json(root / "macro_revision_active.json", pointer)
    _atomic_json(root / "latest_revision.json", row)
    audit = {
        "schema": "SPOT_V4_MACRO_REVISION_PUBLISH_AUDIT_V1",
        "revision_id": revision_id,
        "revision_number": number,
        "baseline_id": row.get("baseline_id"),
        "content_hash": digest,
        "activated_at": pointer["activated_at"],
        "created": created,
        "decision_authority": DECISION_AUTHORITY,
        "ready_effect": READY_EFFECT,
        "execution_effect": EXECUTION_EFFECT,
    }
    audit_name = f"{number:03d}.{revision_id}.{stamp.strftime('%Y%m%dT%H%M%S%fZ')}.json"
    _immutable_json(root / "audits" / "revisions" / audit_name, audit)
    return RevisionPublishResult(
        "REVISION_ACTIVATED", revision_id, number, digest, str(path),
        str(root / "macro_revision_active.json"), not created,
    )


__all__ = [
    "MODEL", "SCHEMA_VERSION", "ACTIVE_POINTER_MODEL", "PATH_STATES",
    "REBASE_REASONS", "MacroRevisionValidationError", "MacroRevisionPublishError",
    "RevisionPublishResult", "content_hash", "validate_revision",
    "prepare_revision", "evaluate_reforecast_requirement", "publish_revision",
]
