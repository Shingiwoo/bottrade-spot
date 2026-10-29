from __future__ import annotations

"""Weekly Macro M9C reasoning bridge.

M9C creates immutable reasoning requests, validates imported provider results,
and deterministically converts a valid WEEKLY_BASELINE result into an M1
baseline candidate. It never publishes/activates M1, M7, READY, Paper,
Telegram, BE, or LIVE orders.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
import hashlib
import json
import os
from math import isfinite
from pathlib import Path
from typing import Any, Mapping, Sequence

from .macro_baseline_v1 import (
    MODEL as M1_MODEL,
    SOP_VERSION as M1_SOP_VERSION,
    MacroBaselineValidationError,
    prepare_baseline,
)
from .macro_weekly_source_packet_v1 import (
    MODEL as SOURCE_PACKET_MODEL,
    validate_weekly_source_packet,
)

REQUEST_MODEL = "SPOT_V4_MACRO_REASONING_REQUEST_V1"
RESULT_MODEL = "SPOT_V4_MACRO_REASONING_RESULT_V1"
CANDIDATE_MODEL = "SPOT_V4_MACRO_BASELINE_CANDIDATE_V1"
PROVIDER_ENVELOPE_MODEL = "SPOT_V4_MACRO_REASONING_PROVIDER_ENVELOPE_V1"
SCHEMA_VERSION = "1.0.0"

REQUEST_TYPES = {"WEEKLY_BASELINE", "REFORECAST_REVISION"}
PROVIDERS = {
    "EXTERNAL_CHATGPT_AUTOMATION",
    "APPROVED_OPENAI_API_PROVIDER",
    "OPERATOR_FALLBACK",
}
RESULT_STATUSES = {"PASS", "ERROR", "REFUSED", "INVALID"}
SOURCE_GATE_ALLOWED = {"READY_FOR_REASONING", "PARTIAL_READY_FOR_REASONING"}

DECISION_AUTHORITY = "NONE"
READY_EFFECT = "NONE"
EXECUTION_EFFECT = "NONE"


class MacroReasoningBridgeError(RuntimeError):
    pass


class MacroReasoningValidationError(ValueError):
    def __init__(self, errors: Sequence[str]):
        self.errors = tuple(str(x) for x in errors)
        super().__init__("; ".join(self.errors))


@dataclass(frozen=True)
class ProviderAdapterConfig:
    provider: str = "EXTERNAL_CHATGPT_AUTOMATION"
    enabled: bool = False
    api_native_approved: bool = False
    model: str | None = None
    max_output_tokens: int | None = None
    timeout_seconds: int | None = None

    def validate(self) -> None:
        errors: list[str] = []
        provider = str(self.provider).upper()
        if provider not in PROVIDERS:
            errors.append(f"provider:UNAPPROVED:{provider}")
        if provider == "APPROVED_OPENAI_API_PROVIDER":
            if not self.api_native_approved:
                errors.append("provider:OPENAI_API_REQUIRES_EXPLICIT_APPROVAL")
            if not self.model:
                errors.append("provider:model:REQUIRED_FOR_OPENAI_API")
        if errors:
            raise MacroReasoningValidationError(errors)


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def _hash(prefix: str, value: Any, size: int = 24) -> str:
    return prefix + hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()[:size]


def payload_hash(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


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
    return stamp.astimezone(UTC)


def _iso(value: datetime) -> str:
    if value.tzinfo is None or value.utcoffset() is None:
        raise MacroReasoningValidationError(("TIMEZONE_REQUIRED",))
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _authority() -> dict[str, Any]:
    return {
        "decision_authority": DECISION_AUTHORITY,
        "ready_effect": READY_EFFECT,
        "execution_effect": EXECUTION_EFFECT,
        "publication_authority": "NONE",
        "changes_bs_decision": False,
        "changes_canonical_ready": False,
        "changes_paper_execution": False,
        "changes_canonical_telegram": False,
        "changes_be": False,
        "changes_live_order": False,
    }


def source_manifest_hash(packet: Mapping[str, Any]) -> str:
    manifest = packet.get("source_manifest")
    if not isinstance(manifest, list):
        raise MacroReasoningValidationError(("source_manifest:LIST_REQUIRED",))
    return payload_hash(manifest)


def build_reasoning_request(
    source_packet: Mapping[str, Any],
    *,
    input_packet_path: str,
    created_at: str | datetime,
    deadline_at: str | datetime,
    request_type: str = "WEEKLY_BASELINE",
    allow_partial_source_packet: bool = False,
    current_baseline_id: str | None = None,
    current_revision_id: str | None = None,
    source_macro_context_id: str | None = None,
    source_macro_context_as_of: str | None = None,
    source_event_state_id: str | None = None,
    source_reaction_snapshot_id: str | None = None,
) -> dict[str, Any]:
    packet = validate_weekly_source_packet(source_packet, require_content_hash=True)
    errors: list[str] = []
    created = created_at if isinstance(created_at, datetime) else _parse_ts(created_at, "created_at", errors)
    deadline = deadline_at if isinstance(deadline_at, datetime) else _parse_ts(deadline_at, "deadline_at", errors)
    if isinstance(created, datetime) and created.tzinfo is None:
        errors.append("created_at:TIMEZONE_REQUIRED")
        created = None
    if isinstance(deadline, datetime) and deadline.tzinfo is None:
        errors.append("deadline_at:TIMEZONE_REQUIRED")
        deadline = None
    if created is not None:
        created = created.astimezone(UTC)
    if deadline is not None:
        deadline = deadline.astimezone(UTC)
    if created and deadline and deadline <= created:
        errors.append("deadline_at:MUST_BE_AFTER_CREATED_AT")

    request_type = str(request_type).upper()
    if request_type not in REQUEST_TYPES:
        errors.append(f"request_type:INVALID:{request_type}")

    cutoff = _parse_ts(packet.get("source_cutoff"), "source_packet.source_cutoff", errors)
    if cutoff and created and cutoff > created:
        errors.append("source_cutoff:FUTURE_RELATIVE_TO_REQUEST")
    gate = str((packet.get("completeness") or {}).get("gate_status") or "")
    if gate not in SOURCE_GATE_ALLOWED:
        errors.append(f"source_packet.gate_status:NOT_REASONABLE:{gate}")
    if gate == "PARTIAL_READY_FOR_REASONING" and not allow_partial_source_packet:
        errors.append("source_packet.gate_status:PARTIAL_REQUIRES_EXPLICIT_ALLOW")

    if request_type == "WEEKLY_BASELINE":
        required_output_schema = M1_MODEL
        if current_revision_id is not None:
            errors.append("current_revision_id:MUST_BE_NULL_FOR_WEEKLY_BASELINE")
    else:
        required_output_schema = "SPOT_V4_MACRO_REVISION_V1"

    if errors:
        raise MacroReasoningValidationError(errors)

    packet_hash = str(packet["content_hash"])
    manifest_hash = source_manifest_hash(packet)
    identity = {
        "request_type": request_type,
        "week_id": packet["week_id"],
        "input_packet_hash": packet_hash,
        "source_manifest_hash": manifest_hash,
        "source_cutoff": packet["source_cutoff"],
    }
    return {
        "schema": REQUEST_MODEL,
        "schema_version": SCHEMA_VERSION,
        "request_id": _hash("MRQ-", identity),
        "request_type": request_type,
        "created_at": _iso(created),
        "cutoff_at": packet["source_cutoff"],
        "week_id": packet["week_id"],
        "sop_version": M1_SOP_VERSION,
        "input_packet_path": str(input_packet_path),
        "input_packet_schema": SOURCE_PACKET_MODEL,
        "input_packet_hash": packet_hash,
        "source_manifest_hash": manifest_hash,
        "source_gate_status": gate,
        "partial_source_packet_explicitly_allowed": bool(allow_partial_source_packet),
        "current_baseline_id": current_baseline_id,
        "current_revision_id": current_revision_id,
        "source_macro_context_id": source_macro_context_id,
        "source_macro_context_as_of": source_macro_context_as_of,
        "source_event_state_id": source_event_state_id,
        "source_reaction_snapshot_id": source_reaction_snapshot_id,
        "required_output_schema": required_output_schema,
        "deadline_at": _iso(deadline),
        "provider_contract_version": SCHEMA_VERSION,
        **_authority(),
    }


def validate_reasoning_request(payload: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, Mapping):
        raise MacroReasoningValidationError(("request:MAPPING_REQUIRED",))
    row = dict(payload)
    errors: list[str] = []
    if row.get("schema") != REQUEST_MODEL:
        errors.append(f"schema:MUST_EQUAL_{REQUEST_MODEL}")
    if row.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version:MUST_EQUAL_{SCHEMA_VERSION}")
    if row.get("request_type") not in REQUEST_TYPES:
        errors.append("request_type:INVALID")
    created = _parse_ts(row.get("created_at"), "created_at", errors)
    cutoff = _parse_ts(row.get("cutoff_at"), "cutoff_at", errors)
    deadline = _parse_ts(row.get("deadline_at"), "deadline_at", errors)
    if cutoff and created and cutoff > created:
        errors.append("cutoff_at:FUTURE_RELATIVE_TO_CREATED_AT")
    if created and deadline and deadline <= created:
        errors.append("deadline_at:MUST_BE_AFTER_CREATED_AT")
    for key in ("request_id", "week_id", "input_packet_path", "input_packet_hash", "source_manifest_hash", "required_output_schema"):
        if row.get(key) in (None, ""):
            errors.append(f"{key}:REQUIRED")
    _validate_authority(row, errors)
    if errors:
        raise MacroReasoningValidationError(errors)
    return row


def build_provider_envelope(
    request: Mapping[str, Any],
    *,
    config: ProviderAdapterConfig,
) -> dict[str, Any]:
    req = validate_reasoning_request(request)
    config.validate()
    provider = config.provider.upper()
    if not config.enabled:
        status = "DISABLED"
    elif provider == "APPROVED_OPENAI_API_PROVIDER":
        status = "READY_FOR_APPROVED_EXECUTOR"
    elif provider == "EXTERNAL_CHATGPT_AUTOMATION":
        status = "READY_FOR_EXTERNAL_CHATGPT_AUTOMATION"
    else:
        status = "READY_FOR_OPERATOR_FALLBACK"

    # M9C does not make provider-network calls. API-native execution requires
    # its separately approved executor/security review.
    return {
        "schema": PROVIDER_ENVELOPE_MODEL,
        "schema_version": SCHEMA_VERSION,
        "request_id": req["request_id"],
        "provider": provider,
        "status": status,
        "transport": (
            "RESTRICTED_FILE_BRIDGE"
            if provider in {"EXTERNAL_CHATGPT_AUTOMATION", "OPERATOR_FALLBACK"}
            else "SEPARATELY_APPROVED_API_EXECUTOR"
        ),
        "api_native_execution_in_this_module": False,
        "network_call_count": 0,
        "model": config.model,
        "max_output_tokens": config.max_output_tokens,
        "timeout_seconds": config.timeout_seconds,
        "required_output_schema": req["required_output_schema"],
        "structured_output_preferred": True,
        "secrets_in_payload": False,
        **_authority(),
    }


def build_reasoning_result(
    request: Mapping[str, Any],
    *,
    provider: str,
    provider_run_id: str,
    started_at: str | datetime,
    completed_at: str | datetime,
    output_payload: Mapping[str, Any] | None,
    reasoning_provenance: Mapping[str, Any],
    status: str = "PASS",
    error: str | None = None,
) -> dict[str, Any]:
    req = validate_reasoning_request(request)
    errors: list[str] = []
    provider = str(provider).upper()
    if provider not in PROVIDERS:
        errors.append(f"provider:UNAPPROVED:{provider}")
    status = str(status).upper()
    if status not in RESULT_STATUSES:
        errors.append(f"status:INVALID:{status}")
    started = started_at if isinstance(started_at, datetime) else _parse_ts(started_at, "started_at", errors)
    completed = completed_at if isinstance(completed_at, datetime) else _parse_ts(completed_at, "completed_at", errors)
    if isinstance(started, datetime) and started.tzinfo is None:
        errors.append("started_at:TIMEZONE_REQUIRED")
        started = None
    if isinstance(completed, datetime) and completed.tzinfo is None:
        errors.append("completed_at:TIMEZONE_REQUIRED")
        completed = None
    if started is not None:
        started = started.astimezone(UTC)
    if completed is not None:
        completed = completed.astimezone(UTC)
    cutoff = _parse_ts(req["cutoff_at"], "request.cutoff_at", errors)
    deadline = _parse_ts(req["deadline_at"], "request.deadline_at", errors)
    if cutoff and started and started < cutoff:
        errors.append("started_at:BEFORE_SOURCE_CUTOFF")
    if started and completed and completed < started:
        errors.append("completed_at:BEFORE_STARTED_AT")
    if deadline and completed and completed > deadline:
        errors.append("completed_at:AFTER_REQUEST_DEADLINE")
    if status == "PASS" and not isinstance(output_payload, Mapping):
        errors.append("output_payload:MAPPING_REQUIRED_FOR_PASS")
    if status != "PASS" and error in (None, ""):
        errors.append("error:REQUIRED_FOR_NON_PASS")
    if not isinstance(reasoning_provenance, Mapping) or not reasoning_provenance:
        errors.append("reasoning_provenance:NONEMPTY_MAPPING_REQUIRED")
    if errors:
        raise MacroReasoningValidationError(errors)

    body = dict(output_payload or {})
    provider_run_id = str(provider_run_id or "").strip()
    if not provider_run_id:
        raise MacroReasoningValidationError(("provider_run_id:REQUIRED",))
    result_id = _hash(
        "MRR-",
        {
            "request_id": req["request_id"],
            "provider": provider,
            "provider_run_id": provider_run_id,
        },
    )
    result = {
        "schema": RESULT_MODEL,
        "schema_version": SCHEMA_VERSION,
        "result_id": result_id,
        "request_id": req["request_id"],
        "provider": provider,
        "provider_run_id": provider_run_id,
        "started_at": _iso(started),
        "completed_at": _iso(completed),
        "input_packet_hash": req["input_packet_hash"],
        "source_manifest_hash": req["source_manifest_hash"],
        "source_cutoff": req["cutoff_at"],
        "output_schema": req["required_output_schema"],
        "output_payload": body if status == "PASS" else None,
        "output_payload_hash": payload_hash(body) if status == "PASS" else None,
        "reasoning_provenance": dict(reasoning_provenance),
        "status": status,
        "error": error,
        **_authority(),
    }
    validate_reasoning_result(result, request=req)
    return result


def validate_reasoning_result(
    payload: Mapping[str, Any],
    *,
    request: Mapping[str, Any],
) -> dict[str, Any]:
    req = validate_reasoning_request(request)
    if not isinstance(payload, Mapping):
        raise MacroReasoningValidationError(("result:MAPPING_REQUIRED",))
    row = dict(payload)
    errors: list[str] = []
    if row.get("schema") != RESULT_MODEL:
        errors.append(f"schema:MUST_EQUAL_{RESULT_MODEL}")
    if row.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version:MUST_EQUAL_{SCHEMA_VERSION}")
    if not row.get("result_id"):
        errors.append("result_id:REQUIRED")
    if row.get("request_id") != req["request_id"]:
        errors.append("request_id:MISMATCH")
    if row.get("provider") not in PROVIDERS:
        errors.append("provider:UNAPPROVED")
    if row.get("provider_run_id") in (None, ""):
        errors.append("provider_run_id:REQUIRED")
    if row.get("status") not in RESULT_STATUSES:
        errors.append("status:INVALID")
    if row.get("input_packet_hash") != req["input_packet_hash"]:
        errors.append("input_packet_hash:MISMATCH")
    if row.get("source_manifest_hash") != req["source_manifest_hash"]:
        errors.append("source_manifest_hash:MISMATCH")
    if row.get("source_cutoff") != req["cutoff_at"]:
        errors.append("source_cutoff:MISMATCH")
    if row.get("output_schema") != req["required_output_schema"]:
        errors.append("output_schema:MISMATCH")
    started = _parse_ts(row.get("started_at"), "started_at", errors)
    completed = _parse_ts(row.get("completed_at"), "completed_at", errors)
    cutoff = _parse_ts(req["cutoff_at"], "request.cutoff_at", errors)
    deadline = _parse_ts(req["deadline_at"], "request.deadline_at", errors)
    if cutoff and started and started < cutoff:
        errors.append("started_at:BEFORE_SOURCE_CUTOFF")
    if started and completed and completed < started:
        errors.append("completed_at:BEFORE_STARTED_AT")
    if deadline and completed and completed > deadline:
        errors.append("completed_at:AFTER_REQUEST_DEADLINE")
    status = row.get("status")
    output = row.get("output_payload")
    if status == "PASS":
        if not isinstance(output, Mapping):
            errors.append("output_payload:MAPPING_REQUIRED_FOR_PASS")
        elif row.get("output_payload_hash") != payload_hash(output):
            errors.append("output_payload_hash:MISMATCH")
    else:
        if output not in (None, {}):
            errors.append("output_payload:MUST_BE_NULL_FOR_NON_PASS")
        if row.get("error") in (None, ""):
            errors.append("error:REQUIRED_FOR_NON_PASS")
    if not isinstance(row.get("reasoning_provenance"), Mapping) or not row.get("reasoning_provenance"):
        errors.append("reasoning_provenance:NONEMPTY_MAPPING_REQUIRED")
    _validate_authority(row, errors)
    if errors:
        raise MacroReasoningValidationError(errors)
    return row


def _validate_authority(row: Mapping[str, Any], errors: list[str]) -> None:
    expected = {
        "decision_authority": DECISION_AUTHORITY,
        "ready_effect": READY_EFFECT,
        "execution_effect": EXECUTION_EFFECT,
        "publication_authority": "NONE",
    }
    for key, value in expected.items():
        if str(row.get(key) or "").upper() != value:
            errors.append(f"{key}:MUST_BE_{value}")
    for key in (
        "changes_bs_decision",
        "changes_canonical_ready",
        "changes_paper_execution",
        "changes_canonical_telegram",
        "changes_be",
        "changes_live_order",
    ):
        if row.get(key) is not False:
            errors.append(f"{key}:MUST_BE_FALSE")


def _source_index(source_packet: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    rows = source_packet.get("source_manifest")
    if not isinstance(rows, list):
        return {}
    out: dict[str, Mapping[str, Any]] = {}
    for row in rows:
        if isinstance(row, Mapping) and row.get("source_id"):
            out[str(row["source_id"])] = row
    return out


def _calendar_index(source_packet: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    calendar = source_packet.get("weekly_calendar")
    rows = calendar.get("events") if isinstance(calendar, Mapping) else None
    if not isinstance(rows, list):
        return {}
    return {
        str(row["event_id"]): row
        for row in rows
        if isinstance(row, Mapping) and row.get("event_id")
    }


def _verify_baseline_sources(
    baseline: Mapping[str, Any],
    source_packet: Mapping[str, Any],
    *,
    cutoff: datetime,
    errors: list[str],
) -> None:
    available = _source_index(source_packet)
    used = baseline.get("source_manifest")
    if not isinstance(used, list):
        return
    for index, raw in enumerate(used):
        prefix = f"baseline.source_manifest[{index}]"
        if not isinstance(raw, Mapping):
            continue
        sid = str(raw.get("source_id") or "")
        if sid not in available:
            errors.append(f"{prefix}.source_id:NOT_IN_SOURCE_PACKET:{sid}")
            continue
        src = available[sid]
        for field in ("source_type", "reference", "uri", "url", "publisher"):
            value = raw.get(field)
            if value not in (None, "") and value != src.get(field):
                errors.append(f"{prefix}.{field}:PROVENANCE_MISMATCH")
        retrieved = _parse_ts(raw.get("retrieved_at"), f"{prefix}.retrieved_at", errors)
        if retrieved and retrieved > cutoff:
            errors.append(f"{prefix}.retrieved_at:AFTER_SOURCE_CUTOFF")


def _verify_baseline_events(
    baseline: Mapping[str, Any],
    source_packet: Mapping[str, Any],
    *,
    cutoff: datetime,
    errors: list[str],
) -> None:
    available = _calendar_index(source_packet)
    rows = baseline.get("scheduled_events")
    if not isinstance(rows, list):
        return
    for index, raw in enumerate(rows):
        prefix = f"baseline.scheduled_events[{index}]"
        if not isinstance(raw, Mapping):
            continue
        event_id = str(raw.get("event_id") or "")
        src = available.get(event_id)
        if src is None:
            errors.append(f"{prefix}.event_id:NOT_IN_SOURCE_PACKET:{event_id}")
            continue
        for field in (
            "event_name",
            "event_category",
            "importance",
            "source_schedule",
            "scheduled_at_utc",
            "release_time_wib",
            "verification_status",
            "previous_original",
            "previous_revised",
        ):
            if raw.get(field) != src.get(field):
                errors.append(f"{prefix}.{field}:SOURCE_PACKET_MISMATCH")
        if raw.get("consensus") is not None:
            for field in ("consensus", "source_consensus", "consensus_as_of"):
                if raw.get(field) != src.get(field):
                    errors.append(f"{prefix}.{field}:SOURCE_PACKET_MISMATCH")
            consensus_at = _parse_ts(raw.get("consensus_as_of"), f"{prefix}.consensus_as_of", errors)
            if consensus_at and consensus_at > cutoff:
                errors.append(f"{prefix}.consensus_as_of:AFTER_SOURCE_CUTOFF")



def _verify_forecast_first(
    baseline: Mapping[str, Any],
    source_packet: Mapping[str, Any],
    *,
    cutoff: datetime | None,
    completed: datetime | None,
    errors: list[str],
) -> None:
    """M9C candidate quality gate; never changes legacy frozen M1 snapshots.

    A provider's M1-shaped calendar-only output is not a weekly prediction.
    Forecast direction and range must be causal, independently sourced, and
    consistent with the same pre-release comparison period.
    """
    rows = baseline.get("forecast_actual_ranges")
    events = _calendar_index(source_packet)
    required = {eid for eid, ev in events.items()
                if str(ev.get("importance") or "").upper() == "HIGH"}
    if not isinstance(rows, list) or not rows:
        errors.append("baseline.forecast_actual_ranges:FORECAST_FIRST_REQUIRED")
        return
    forecasts: dict[str, Mapping[str, Any]] = {}
    for i, row in enumerate(rows):
        prefix = f"baseline.forecast_actual_ranges[{i}]"
        if not isinstance(row, Mapping):
            errors.append(f"{prefix}:MAPPING_REQUIRED")
            continue
        eid = str(row.get("event_id") or "")
        if eid not in events:
            errors.append(f"{prefix}.event_id:NOT_IN_SOURCE_PACKET:{eid}")
            continue
        if eid in forecasts:
            errors.append(f"{prefix}.event_id:DUPLICATE:{eid}")
        forecasts[eid] = row
        ev = events[eid]
        direction = str(row.get("expected_direction") or "").upper()
        if direction not in {"UP", "DOWN", "FLAT"}:
            errors.append(f"{prefix}.expected_direction:UP_DOWN_FLAT_REQUIRED")
        if not str(row.get("unit") or "").strip():
            errors.append(f"{prefix}.unit:REQUIRED")
        if str(row.get("confidence") or "").upper() not in {"LOW", "MEDIUM", "HIGH"}:
            errors.append(f"{prefix}.confidence:LOW_MEDIUM_HIGH_REQUIRED")
        for label in ("rationale", "method"):
            if not str(row.get(label) or "").strip():
                errors.append(f"{prefix}.{label}:REQUIRED")
        values: dict[str, float] = {}
        for label in ("low", "high", "point_forecast", "previous"):
            raw = row.get(label)
            try:
                if isinstance(raw, bool) or raw is None:
                    raise ValueError("not a number")
                n = float(raw)
                if not isfinite(n):
                    raise ValueError("nonfinite")
                values[label] = n
            except (TypeError, ValueError, OverflowError):
                errors.append(f"{prefix}.{label}:FINITE_NUMBER_REQUIRED")
        if {"low", "high", "point_forecast"}.issubset(values):
            if not values["low"] <= values["point_forecast"] <= values["high"]:
                errors.append(f"{prefix}.point_forecast:OUTSIDE_RANGE")
        if {"point_forecast", "previous"}.issubset(values):
            diff = values["point_forecast"] - values["previous"]
            expected = "UP" if diff > 1e-9 else ("DOWN" if diff < -1e-9 else "FLAT")
            if direction in {"UP", "DOWN", "FLAT"} and direction != expected:
                errors.append(f"{prefix}.expected_direction:CONTRADICTS_PREVIOUS")
        previous = ev.get("previous_revised")
        if previous is None:
            previous = ev.get("previous_original")
        if previous is None or "previous" not in values:
            errors.append(f"{prefix}.previous:VERIFIED_SOURCE_PREVIOUS_REQUIRED")
        else:
            try:
                if isinstance(previous, bool) or float(previous) != values["previous"]:
                    errors.append(f"{prefix}.previous:SOURCE_PACKET_MISMATCH")
            except (ValueError, TypeError, OverflowError):
                errors.append(f"{prefix}.previous:SOURCE_PACKET_INVALID")
        consensus = ev.get("consensus")
        if consensus is None or not ev.get("source_consensus") or not ev.get("consensus_as_of"):
            errors.append(f"{prefix}.consensus:POINT_IN_TIME_SOURCE_REQUIRED")
        else:
            try:
                proposed = row.get("public_calendar_consensus")
                if isinstance(proposed, bool) or float(proposed) != float(consensus):
                    errors.append(f"{prefix}.consensus:SOURCE_PACKET_MISMATCH")
            except (ValueError, TypeError, OverflowError):
                errors.append(f"{prefix}.consensus:FINITE_SOURCE_VALUE_REQUIRED")
        forecast_at = _parse_ts(
            row.get("forecast_created_at_utc"),
            f"{prefix}.forecast_created_at_utc", errors)
        t0 = _parse_ts(ev.get("scheduled_at_utc"), f"{prefix}.source_event_t0", errors)
        if forecast_at is not None:
            if cutoff is not None and forecast_at < cutoff:
                errors.append(f"{prefix}.forecast_created_at_utc:BEFORE_SOURCE_CUTOFF")
            if completed is not None and forecast_at > completed:
                errors.append(f"{prefix}.forecast_created_at_utc:AFTER_RESULT_COMPLETED")
            if t0 is not None and forecast_at >= t0:
                errors.append(f"{prefix}.forecast_created_at_utc:NOT_PRE_RELEASE")
    for eid in sorted(required - set(forecasts)):
        errors.append(f"baseline.forecast_actual_ranges:HIGH_IMPACT_MISSING:{eid}")
    if required and not required.issubset(forecasts):
        return
    btc = baseline.get("btc_path")
    if not isinstance(btc, Mapping) or str(btc.get("base_direction") or "").upper() not in {"UP", "DOWN", "SIDEWAYS"}:
        errors.append("baseline.btc_path.base_direction:UP_DOWN_SIDEWAYS_REQUIRED")
    elif any(not isinstance(btc.get(k), list) or not btc[k] for k in ("base", "bull", "bear")):
        errors.append("baseline.btc_path:BASE_BULL_BEAR_NONEMPTY_REQUIRED")
    generated = _parse_ts(baseline.get("generated_at"), "baseline.generated_at", errors)
    valid_from = _parse_ts(baseline.get("valid_from"), "baseline.valid_from", errors)
    if generated is not None and valid_from is not None and generated >= valid_from:
        errors.append("baseline.generated_at:NOT_PREWEEK")

def extract_weekly_baseline_candidate(
    *,
    request: Mapping[str, Any],
    source_packet: Mapping[str, Any],
    result: Mapping[str, Any],
) -> dict[str, Any]:
    req = validate_reasoning_request(request)
    packet = validate_weekly_source_packet(source_packet, require_content_hash=True)
    res = validate_reasoning_result(result, request=req)
    errors: list[str] = []

    if req["request_type"] != "WEEKLY_BASELINE":
        errors.append("request_type:MUST_BE_WEEKLY_BASELINE")
    if req["required_output_schema"] != M1_MODEL or res["output_schema"] != M1_MODEL:
        errors.append("output_schema:MUST_BE_M1")
    if res["status"] != "PASS":
        errors.append("result.status:MUST_BE_PASS")
    if packet["content_hash"] != req["input_packet_hash"]:
        errors.append("source_packet.content_hash:REQUEST_MISMATCH")
    if source_manifest_hash(packet) != req["source_manifest_hash"]:
        errors.append("source_packet.source_manifest_hash:REQUEST_MISMATCH")
    if packet["week_id"] != req["week_id"]:
        errors.append("source_packet.week_id:REQUEST_MISMATCH")

    output = res.get("output_payload")
    baseline = None
    if isinstance(output, Mapping):
        if output.get("schema") == M1_MODEL:
            baseline = dict(output)
        elif isinstance(output.get("baseline"), Mapping):
            baseline = dict(output["baseline"])
    if baseline is None:
        errors.append("output_payload:M1_BASELINE_NOT_FOUND")
        raise MacroReasoningValidationError(errors)

    if baseline.get("week_id") != req["week_id"]:
        errors.append("baseline.week_id:REQUEST_MISMATCH")
    cutoff = _parse_ts(req["cutoff_at"], "request.cutoff_at", errors)
    completed = _parse_ts(res["completed_at"], "result.completed_at", errors)
    generated = _parse_ts(baseline.get("generated_at"), "baseline.generated_at", errors)
    if cutoff and generated and generated < cutoff:
        errors.append("baseline.generated_at:BEFORE_SOURCE_CUTOFF")
    if completed and generated and generated > completed:
        errors.append("baseline.generated_at:AFTER_REASONING_COMPLETED_AT")

    source_calendar_status = str((packet.get("weekly_calendar") or {}).get("status") or "")
    baseline_calendar_status = str((baseline.get("completeness") or {}).get("calendar") or "")
    if source_calendar_status != "COMPLETE" and baseline_calendar_status == "CALENDAR_VERIFIED":
        errors.append("baseline.completeness.calendar:CANNOT_EXCEED_SOURCE_PACKET")

    if cutoff:
        _verify_baseline_sources(baseline, packet, cutoff=cutoff, errors=errors)
        _verify_baseline_events(baseline, packet, cutoff=cutoff, errors=errors)
    _verify_forecast_first(baseline, packet, cutoff=cutoff, completed=completed, errors=errors)

    if errors:
        raise MacroReasoningValidationError(errors)

    try:
        prepared = prepare_baseline(baseline)
    except MacroBaselineValidationError as exc:
        raise MacroReasoningValidationError(
            tuple(f"m1:{x}" for x in exc.errors)
        ) from exc

    candidate = {
        "schema": CANDIDATE_MODEL,
        "schema_version": SCHEMA_VERSION,
        "candidate_id": _hash(
            "MBC-",
            {
                "request_id": req["request_id"],
                "result_hash": payload_hash(res),
                "baseline_hash": prepared["content_hash"],
            },
        ),
        "request_id": req["request_id"],
        "request_type": req["request_type"],
        "week_id": req["week_id"],
        "input_packet_hash": req["input_packet_hash"],
        "source_manifest_hash": req["source_manifest_hash"],
        "source_cutoff": req["cutoff_at"],
        "provider": res["provider"],
        "provider_run_id": res["provider_run_id"],
        "reasoning_result_hash": payload_hash(res),
        "baseline": prepared,
        "baseline_content_hash": prepared["content_hash"],
        "m1_validation": "PASS",
        "publish_status": "NOT_PUBLISHED",
        "auto_publish_enabled": False,
        "requires_m9d_publication": True,
        **_authority(),
    }
    candidate["content_hash"] = payload_hash(candidate)
    return candidate


def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise MacroReasoningBridgeError(f"JSON_READ_FAILED:{path}") from exc
    if not isinstance(value, Mapping):
        raise MacroReasoningBridgeError(f"JSON_OBJECT_REQUIRED:{path}")
    return dict(value)


def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(dict(payload), indent=2, sort_keys=True, ensure_ascii=False, default=str)+"\n", encoding="utf-8")
    os.replace(tmp, path)


def _immutable_json(path: Path, payload: Mapping[str, Any]) -> bool:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = _canonical(payload) + "\n"
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    except FileExistsError:
        current = _read_json(path)
        if _canonical(current) != _canonical(dict(payload)):
            raise MacroReasoningBridgeError(f"IMMUTABLE_COLLISION:{path}")
        return False
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(raw)
        handle.flush()
        os.fsync(handle.fileno())
    return True


def persist_reasoning_request(
    request: Mapping[str, Any],
    *,
    state_root: Path | str,
) -> dict[str, Any]:
    req = validate_reasoning_request(request)
    root = Path(state_root)
    if root.name == "spot_v4_macro_context_v1":
        raise MacroReasoningBridgeError("LEGACY_MACRO_NAMESPACE_FORBIDDEN")
    target = root / "automation" / "reasoning_requests" / f"{req['request_id']}.json"
    created = _immutable_json(target, req)
    return {
        "status": "REASONING_REQUEST_PERSISTED",
        "request_id": req["request_id"],
        "request_path": str(target),
        "idempotent": not created,
        **_authority(),
    }


def persist_reasoning_result(
    result: Mapping[str, Any],
    *,
    request: Mapping[str, Any],
    state_root: Path | str,
) -> dict[str, Any]:
    res = validate_reasoning_result(result, request=request)
    root = Path(state_root)
    if root.name == "spot_v4_macro_context_v1":
        raise MacroReasoningBridgeError("LEGACY_MACRO_NAMESPACE_FORBIDDEN")
    target = (
        root
        / "automation"
        / "reasoning_results"
        / str(res["request_id"])
        / f"{res['result_id']}.json"
    )
    created = _immutable_json(target, res)
    return {
        "status": "REASONING_RESULT_PERSISTED",
        "request_id": res["request_id"],
        "result_path": str(target),
        "idempotent": not created,
        **_authority(),
    }


def persist_baseline_candidate(
    candidate: Mapping[str, Any],
    *,
    state_root: Path | str,
) -> dict[str, Any]:
    if not isinstance(candidate, Mapping) or candidate.get("schema") != CANDIDATE_MODEL:
        raise MacroReasoningValidationError(("candidate:INVALID_SCHEMA",))
    if candidate.get("publish_status") != "NOT_PUBLISHED":
        raise MacroReasoningValidationError(("candidate.publish_status:MUST_BE_NOT_PUBLISHED",))
    root = Path(state_root)
    if root.name == "spot_v4_macro_context_v1":
        raise MacroReasoningBridgeError("LEGACY_MACRO_NAMESPACE_FORBIDDEN")
    target = root / "automation" / "baseline_candidates" / f"{candidate['candidate_id']}.json"
    created = _immutable_json(target, candidate)
    return {
        "status": "BASELINE_CANDIDATE_PERSISTED",
        "candidate_id": candidate["candidate_id"],
        "candidate_path": str(target),
        "idempotent": not created,
        "publish_status": "NOT_PUBLISHED",
        **_authority(),
    }


__all__ = [
    "REQUEST_MODEL",
    "RESULT_MODEL",
    "CANDIDATE_MODEL",
    "PROVIDER_ENVELOPE_MODEL",
    "SCHEMA_VERSION",
    "REQUEST_TYPES",
    "PROVIDERS",
    "ProviderAdapterConfig",
    "MacroReasoningBridgeError",
    "MacroReasoningValidationError",
    "payload_hash",
    "source_manifest_hash",
    "build_reasoning_request",
    "validate_reasoning_request",
    "build_provider_envelope",
    "build_reasoning_result",
    "validate_reasoning_result",
    "extract_weekly_baseline_candidate",
    "persist_reasoning_request",
    "persist_reasoning_result",
    "persist_baseline_candidate",
]
