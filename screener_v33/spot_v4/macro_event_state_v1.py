from __future__ import annotations

"""Weekly Macro M2 calendar and official-actual state.

This module is observational only. It validates baseline calendar identities,
normalizes source-local schedules to UTC/WIB, preserves consensus and revision
provenance, and freezes official actual states. It does not interpret market
reaction; that belongs to MACRO-M3.
"""

from datetime import UTC, datetime, timedelta
import hashlib
import json
import os
from pathlib import Path
from typing import Any, Mapping, Sequence
from zoneinfo import ZoneInfo

from .macro_baseline_v1 import (
    DECISION_AUTHORITY,
    EXECUTION_EFFECT,
    READY_EFFECT,
    MacroBaselinePublishError,
    MacroBaselineValidationError,
    validate_baseline,
)

MODEL = "SPOT_V4_MACRO_EVENT_STATE_V1"
SCHEMA_VERSION = "1.0.0"
WIB = ZoneInfo("Asia/Jakarta")

OFFICIAL_SOURCE_TYPES = {
    "BLS",
    "BEA",
    "CENSUS",
    "FEDERAL_RESERVE",
    "US_TREASURY",
    "DEPARTMENT_OF_LABOR",
    "OFFICIAL_PUBLISHER",
}
CALENDAR_SOURCE_TYPES = {
    "ECONOMIC_CALENDAR",
    "PUBLIC_CALENDAR",
    "CONSENSUS_PROVIDER",
}
SURPRISE_CLASSES = {"ABOVE_CONSENSUS", "NEAR_CONSENSUS", "BELOW_CONSENSUS", "UNAVAILABLE"}
BTC_SURPRISE_CLASSES = {
    "DOVISH_OR_BTC_FRIENDLY_SURPRISE",
    "NEAR_CONSENSUS_OR_PRICED_IN",
    "HAWKISH_OR_BTC_UNFRIENDLY_SURPRISE",
    "UNCLASSIFIED",
}

class MacroEventValidationError(ValueError):
    def __init__(self, errors: Sequence[str]):
        self.errors = tuple(str(x) for x in errors)
        super().__init__("; ".join(self.errors))

class MacroEventStateError(RuntimeError):
    pass

def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)

def _hash(prefix: str, value: Mapping[str, Any], n: int = 24) -> str:
    return prefix + hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()[:n]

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

def normalize_source_schedule(local_timestamp: str, source_timezone: str) -> dict[str, str]:
    """Normalize a source-local timestamp, including US DST, to UTC and WIB."""
    try:
        tz = ZoneInfo(str(source_timezone))
    except Exception as exc:
        raise MacroEventValidationError((f"source_timezone:INVALID:{source_timezone}",)) from exc
    try:
        local = datetime.fromisoformat(str(local_timestamp))
    except ValueError as exc:
        raise MacroEventValidationError(("source_local_timestamp:INVALID_ISO8601",)) from exc
    if local.tzinfo is not None:
        raise MacroEventValidationError(("source_local_timestamp:MUST_BE_NAIVE_WITH_SEPARATE_TIMEZONE",))
    aware = local.replace(tzinfo=tz)
    return {
        "source_scheduled_at": local.isoformat(),
        "source_timezone": str(source_timezone),
        "scheduled_at_utc": aware.astimezone(UTC).isoformat(),
        "scheduled_at_wib": aware.astimezone(WIB).isoformat(),
    }

def stable_event_identity(event: Mapping[str, Any]) -> str:
    return _hash(
        "MEVT-",
        {
            "event_name": str(event.get("event_name") or "").strip().upper(),
            "event_category": str(event.get("event_category") or "").strip().upper(),
            "scheduled_at_utc": str(event.get("scheduled_at_utc") or ""),
            "source_schedule": str(event.get("source_schedule") or ""),
        },
    )

def stable_cluster_identity(cluster: Mapping[str, Any]) -> str:
    return _hash(
        "MCL-",
        {
            "cluster_start_wib": cluster.get("cluster_start_wib"),
            "cluster_end_wib": cluster.get("cluster_end_wib"),
            "cluster_components": sorted(str(x) for x in cluster.get("cluster_components") or []),
            "cluster_primary_driver": cluster.get("cluster_primary_driver"),
        },
    )

def _event_map(baseline: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    rows = baseline.get("scheduled_events")
    if not isinstance(rows, list):
        return {}
    out: dict[str, dict[str, Any]] = {}
    for raw in rows:
        if isinstance(raw, Mapping) and raw.get("event_id"):
            out[str(raw["event_id"])] = dict(raw)
    return out

def validate_calendar_contract(baseline: Mapping[str, Any]) -> dict[str, Any]:
    """Validate M2-specific calendar/cluster requirements on an M1 baseline."""
    data = validate_baseline(baseline, require_content_hash=("content_hash" in baseline))
    errors: list[str] = []
    events = _event_map(data)
    if len(events) != len(data.get("scheduled_events") or []):
        errors.append("scheduled_events:DUPLICATE_OR_MISSING_EVENT_ID")

    identities: set[str] = set()
    for event_id, event in events.items():
        utc = _parse_ts(event.get("scheduled_at_utc"), f"{event_id}.scheduled_at_utc", errors)
        wib = _parse_ts(event.get("release_time_wib"), f"{event_id}.release_time_wib", errors)
        if utc and utc.utcoffset() != timedelta(0):
            errors.append(f"{event_id}.scheduled_at_utc:UTC_REQUIRED")
        if wib and wib.utcoffset() != timedelta(hours=7):
            errors.append(f"{event_id}.release_time_wib:UTC_PLUS_07_REQUIRED")
        if utc and wib and abs((utc.astimezone(UTC)-wib.astimezone(UTC)).total_seconds()) > 1:
            errors.append(f"{event_id}:UTC_WIB_INSTANT_MISMATCH")
        identity = stable_event_identity(event)
        if identity in identities:
            errors.append(f"{event_id}:DUPLICATE_STABLE_EVENT_IDENTITY")
        identities.add(identity)
        if event.get("consensus") is not None:
            if not event.get("source_consensus"):
                errors.append(f"{event_id}.source_consensus:REQUIRED")
            _parse_ts(event.get("consensus_as_of"), f"{event_id}.consensus_as_of", errors)

    clusters = data.get("event_clusters") or []
    component_owner: dict[str, str] = {}
    for i, raw in enumerate(clusters):
        p = f"event_clusters[{i}]"
        # The W42 low-confidence V1.4 baseline froze a *descriptive* event
        # cluster (event_ids only) without approved driver/timing details.
        # Preserve it as history, but do not materialize unsupported M2
        # cluster boundaries or claim a confirmed cluster identity.
        if (
            isinstance(raw, Mapping)
            and data.get("sop_version") == "SOP_WEEKLY_MACRO_BTC_V1_4"
            and (data.get("completeness") or {}).get("calendar") == "CALENDAR_PARTIAL"
            and raw.get("event_ids") is not None
            and raw.get("cluster_components") is None
        ):
            members = raw.get("event_ids")
            if not isinstance(members, list) or not members:
                errors.append(f"{p}.event_ids:NONEMPTY_LIST_REQUIRED")
                continue
            for member in members:
                if str(member) not in events:
                    errors.append(f"{p}.event_ids:UNKNOWN_EVENT:{member}")
                if str(member) in component_owner:
                    errors.append(f"{p}.event_ids:DUPLICATE_MEMBERSHIP:{member}")
                component_owner[str(member)] = str(raw.get("event_cluster_id") or "")
            continue
        if not isinstance(raw, Mapping):
            errors.append(f"{p}:MAPPING_REQUIRED")
            continue
        cluster = dict(raw)
        for key in ("event_cluster_id","cluster_start_wib","cluster_end_wib","cluster_components","cluster_primary_driver","cluster_conflict_risk","cluster_importance"):
            if cluster.get(key) in (None, "", []):
                errors.append(f"{p}.{key}:REQUIRED")
        start = _parse_ts(cluster.get("cluster_start_wib"), f"{p}.cluster_start_wib", errors)
        end = _parse_ts(cluster.get("cluster_end_wib"), f"{p}.cluster_end_wib", errors)
        if start and start.utcoffset() != timedelta(hours=7):
            errors.append(f"{p}.cluster_start_wib:UTC_PLUS_07_REQUIRED")
        if end and end.utcoffset() != timedelta(hours=7):
            errors.append(f"{p}.cluster_end_wib:UTC_PLUS_07_REQUIRED")
        if start and end and end <= start:
            errors.append(f"{p}:END_MUST_FOLLOW_START")
        components = cluster.get("cluster_components")
        if isinstance(components, list):
            for event_id in components:
                event_id = str(event_id)
                if event_id not in events:
                    errors.append(f"{p}.cluster_components:UNKNOWN_EVENT:{event_id}")
                if event_id in component_owner and component_owner[event_id] != cluster.get("event_cluster_id"):
                    errors.append(f"{p}.cluster_components:DUPLICATE_MEMBERSHIP:{event_id}")
                component_owner[event_id] = str(cluster.get("event_cluster_id"))
        if cluster.get("cluster_state") not in (None, "MIXED", "WHIPSAW_RISK", "COHERENT", "UNAVAILABLE"):
            errors.append(f"{p}.cluster_state:INVALID")

    if errors:
        raise MacroEventValidationError(errors)
    return data

def _cluster_for_event(baseline: Mapping[str, Any], event_id: str) -> str | None:
    for raw in baseline.get("event_clusters") or []:
        if isinstance(raw, Mapping) and event_id in [str(x) for x in raw.get("cluster_components") or []]:
            return str(raw.get("event_cluster_id") or "") or None
    return None

def _numeric(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number

def classify_surprise(event: Mapping[str, Any], actual: Any) -> dict[str, Any]:
    consensus = _numeric(event.get("consensus"))
    actual_num = _numeric(actual)
    if consensus is None or actual_num is None:
        return {"surprise_value": None, "surprise_class": "UNAVAILABLE", "btc_surprise_class": "UNCLASSIFIED"}

    policy = event.get("surprise_policy") if isinstance(event.get("surprise_policy"), Mapping) else {}
    tolerance = _numeric(policy.get("near_consensus_tolerance"))
    if tolerance is None:
        tolerance = 0.0
    delta = actual_num - consensus
    if abs(delta) <= tolerance:
        magnitude = "NEAR_CONSENSUS"
    elif delta > 0:
        magnitude = "ABOVE_CONSENSUS"
    else:
        magnitude = "BELOW_CONSENSUS"

    friendly_when = str(policy.get("btc_friendly_when") or "").upper()
    if magnitude == "NEAR_CONSENSUS":
        btc_class = "NEAR_CONSENSUS_OR_PRICED_IN"
    elif friendly_when == "HIGHER":
        btc_class = "DOVISH_OR_BTC_FRIENDLY_SURPRISE" if delta > 0 else "HAWKISH_OR_BTC_UNFRIENDLY_SURPRISE"
    elif friendly_when == "LOWER":
        btc_class = "DOVISH_OR_BTC_FRIENDLY_SURPRISE" if delta < 0 else "HAWKISH_OR_BTC_UNFRIENDLY_SURPRISE"
    else:
        btc_class = "UNCLASSIFIED"
    return {"surprise_value": delta, "surprise_class": magnitude, "btc_surprise_class": btc_class}

def _verify_official_actual(actual: Mapping[str, Any], errors: list[str]) -> None:
    source_type = str(actual.get("source_type") or "").upper()
    if source_type in CALENDAR_SOURCE_TYPES:
        errors.append("actual.source_type:CALENDAR_PROVIDER_CANNOT_AUTHORITATIVELY_VERIFY_ACTUAL")
    if source_type not in OFFICIAL_SOURCE_TYPES:
        errors.append("actual.source_type:OFFICIAL_SOURCE_REQUIRED")
    if actual.get("actual_verified") is not True:
        errors.append("actual.actual_verified:MUST_BE_TRUE")
    for key in ("source_id","publisher","reference","retrieved_at"):
        if actual.get(key) in (None, ""):
            errors.append(f"actual.{key}:REQUIRED")
    _parse_ts(actual.get("retrieved_at"), "actual.retrieved_at", errors)
    if actual.get("actual") is None:
        errors.append("actual.actual:REQUIRED")

def build_reconciliation_event_state(
    baseline: Mapping[str, Any],
    *,
    event: Mapping[str, Any],
    observed_at: str | datetime,
    official_actual: Mapping[str, Any],
    reconciliation_reason: str = "OMITTED_WEEKEND_INVENTORY",
) -> dict[str, Any]:
    """Build an official event state for a causally-discovered event omitted from M1.

    This recovery path never edits or backfills the frozen baseline. The event
    time is the first time the official result was observed, not an inferred
    historical meeting/release timestamp.
    """
    data = validate_calendar_contract(baseline)
    raw = dict(event) if isinstance(event, Mapping) else {}
    errors: list[str] = []

    event_id = str(raw.get("event_id") or "").strip()
    if not event_id:
        errors.append("reconciliation_event.event_id:REQUIRED")
    if event_id and event_id in _event_map(data):
        errors.append("reconciliation_event:ALREADY_IN_BASELINE_USE_BUILD_EVENT_STATE")

    if reconciliation_reason != "OMITTED_WEEKEND_INVENTORY":
        errors.append("reconciliation_reason:MUST_EQUAL_OMITTED_WEEKEND_INVENTORY")

    for key in ("event_name", "event_category", "importance", "source_schedule", "first_official_observed_at"):
        if raw.get(key) in (None, ""):
            errors.append(f"reconciliation_event.{key}:REQUIRED")

    first_observed = _parse_ts(
        raw.get("first_official_observed_at"),
        "reconciliation_event.first_official_observed_at",
        errors,
    )

    if isinstance(observed_at, datetime):
        observed = observed_at
        if observed.tzinfo is None or observed.utcoffset() is None:
            errors.append("observed_at:TIMEZONE_REQUIRED")
    else:
        observed = _parse_ts(observed_at, "observed_at", errors)

    actual_payload = dict(official_actual) if isinstance(official_actual, Mapping) else {}
    _verify_official_actual(actual_payload, errors)
    retrieved = _parse_ts(actual_payload.get("retrieved_at"), "actual.retrieved_at", errors)

    if first_observed is not None and observed is not None:
        if first_observed.astimezone(UTC) > observed.astimezone(UTC):
            errors.append("reconciliation_event.first_official_observed_at:CANNOT_BE_FUTURE_OF_OBSERVED_AT")
    if retrieved is not None and observed is not None:
        if retrieved.astimezone(UTC) > observed.astimezone(UTC):
            errors.append("actual.retrieved_at:CANNOT_BE_FUTURE_OF_OBSERVED_AT")

    if errors:
        raise MacroEventValidationError(errors)

    assert first_observed is not None and observed is not None
    observed = observed.astimezone(UTC)
    effective = first_observed.astimezone(UTC)
    actual_value = actual_payload.get("actual")

    event_row = {
        "event_id": event_id,
        "event_name": raw["event_name"],
        "event_category": raw["event_category"],
        "importance": raw["importance"],
        "source_schedule": raw["source_schedule"],
        "scheduled_at_utc": effective.isoformat(),
        "release_time_wib": effective.astimezone(WIB).isoformat(),
        "previous_original": raw.get("previous_original"),
        "previous_revised": raw.get("previous_revised"),
        "consensus": raw.get("consensus"),
    }
    identity = stable_event_identity(event_row)
    state_identity = {
        "baseline_id": data["baseline_id"],
        "event_identity": identity,
        "observed_at": observed.isoformat(),
        "actual_status": "OFFICIAL_VERIFIED",
        "actual": actual_value,
        "actual_source_id": actual_payload.get("source_id"),
        "reconciliation_reason": reconciliation_reason,
    }

    return {
        "schema": MODEL,
        "schema_version": SCHEMA_VERSION,
        "event_state_id": _hash("MES-", state_identity),
        "event_id": event_id,
        "event_identity": identity,
        "event_cluster_id": None,
        "baseline_id": data["baseline_id"],
        "baseline_content_hash": data.get("content_hash"),
        "observed_at": observed.isoformat(),
        "observed_at_wib": observed.astimezone(WIB).isoformat(),
        "state_version": 1,
        "lifecycle": "OFFICIAL_ACTUAL",
        "event_name": event_row["event_name"],
        "event_category": event_row["event_category"],
        "importance": event_row["importance"],
        "scheduled_at_utc": event_row["scheduled_at_utc"],
        "release_time_wib": event_row["release_time_wib"],
        "previous_original": event_row.get("previous_original"),
        "previous_revised": event_row.get("previous_revised"),
        "previous_history": [],
        "consensus": event_row.get("consensus"),
        "consensus_source": raw.get("source_consensus"),
        "consensus_as_of": raw.get("consensus_as_of"),
        "actual": actual_value,
        "actual_status": "OFFICIAL_VERIFIED",
        "actual_verified": True,
        "actual_source": actual_payload,
        **classify_surprise(event_row, actual_value),
        "reconciliation_only": True,
        "reconciliation_reason": reconciliation_reason,
        "baseline_event_omission_confirmed": True,
        "time_basis": "FIRST_OFFICIAL_OBSERVED_AT",
        "source_manifest": [{
            "source_id": actual_payload.get("source_id"),
            "source_type": actual_payload.get("source_type"),
            "publisher": actual_payload.get("publisher"),
            "reference": actual_payload.get("reference"),
            "retrieved_at": actual_payload.get("retrieved_at"),
        }],
        "decision_authority": DECISION_AUTHORITY,
        "ready_effect": READY_EFFECT,
        "execution_effect": EXECUTION_EFFECT,
    }


def build_event_state(
    baseline: Mapping[str, Any],
    *,
    event_id: str,
    observed_at: str | datetime,
    official_actual: Mapping[str, Any] | None = None,
    calendar_overlay: Mapping[str, Any] | None = None,
    active_revision: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    data = validate_calendar_contract(baseline)
    events = _event_map(data)
    approved_overlay = None
    if calendar_overlay is not None:
        if active_revision is None:
            raise MacroEventValidationError(("calendar_overlay:ACTIVE_REVISION_REQUIRED",))
        from .macro_calendar_overlay_v1 import validate_overlay
        approved_overlay = validate_overlay(
            calendar_overlay, baseline=data, revision=active_revision,
        )
        for row in approved_overlay["scheduled_events"]:
            events[str(row["event_id"])] = dict(row)
    if event_id not in events:
        raise MacroEventValidationError((f"event_id:UNKNOWN:{event_id}",))
    event = events[event_id]
    from_overlay = event_id not in _event_map(data)

    errors: list[str] = []
    if isinstance(observed_at, datetime):
        observed = observed_at
        if observed.tzinfo is None:
            errors.append("observed_at:TIMEZONE_REQUIRED")
    else:
        observed = _parse_ts(observed_at, "observed_at", errors)
    if errors or observed is None:
        raise MacroEventValidationError(errors)
    observed = observed.astimezone(UTC)
    scheduled = datetime.fromisoformat(str(event["scheduled_at_utc"]).replace("Z","+00:00")).astimezone(UTC)

    actual_payload = dict(official_actual) if isinstance(official_actual, Mapping) else None
    if actual_payload is not None:
        _verify_official_actual(actual_payload, errors)
        if errors:
            raise MacroEventValidationError(errors)

    # Match the frozen forecast's comparison unit before classification and
    # persistence. DOL publishes individual persons; W43 froze thousands.
    if actual_payload is not None and event_id.startswith("DOL-INITIAL-CLAIMS-"):
        forecast = next((row for row in data.get("forecast_actual_ranges") or []
                         if row.get("event_id") == event_id), None)
        expected_unit = forecast.get("unit") if isinstance(forecast, Mapping) else None
        incoming_unit = str(actual_payload.get("actual_unit") or "")
        value = actual_payload.get("actual")
        if expected_unit == "THOUSAND_PERSONS":
            if incoming_unit != "CLAIMS_PERSONS" or type(value) not in (int,float) or not 50_000 <= value <= 1_000_000:
                raise MacroEventValidationError(("actual.unit:CLAIMS_PERSONS_50000_TO_1000000_REQUIRED_FOR_THOUSAND_PERSONS",))
            actual_payload["raw_actual"] = value
            actual_payload["raw_actual_unit"] = "CLAIMS_PERSONS"
            actual_payload["actual"] = value / 1000
            actual_payload["actual_unit"] = "THOUSAND_PERSONS"
            actual_payload["unit_normalization"] = "PERSONS_DIVIDE_BY_1000"
            previous = actual_payload.get("previous_revised")
            if previous is not None:
                if type(previous) not in (int,float) or not 50_000 <= previous <= 1_000_000:
                    raise MacroEventValidationError(("actual.previous_revised:CLAIMS_PERSONS_INVALID",))
                actual_payload["raw_previous_revised"] = previous
                actual_payload["previous_revised"] = previous / 1000
        elif expected_unit not in (None,"CLAIMS_PERSONS"):
            raise MacroEventValidationError(("actual.unit:UNKNOWN_FROZEN_FORECAST_UNIT",))

    if actual_payload is not None:
        lifecycle = "OFFICIAL_ACTUAL"
        actual_value = actual_payload.get("actual")
        actual_status = "OFFICIAL_VERIFIED"
    elif observed >= scheduled:
        lifecycle = "WAIT_OFFICIAL"
        actual_value = None
        actual_status = "WAIT_OFFICIAL"
    else:
        lifecycle = "SCHEDULED"
        actual_value = None
        actual_status = "UNPUBLISHED"

    surprise = classify_surprise(event, actual_value)
    previous_history = [
        {"source":"CALENDAR_OVERLAY" if from_overlay else "BASELINE","kind":"ORIGINAL","value":event.get("previous_original")},
    ]
    if event.get("previous_revised") is not None:
        previous_history.append({"source":"BASELINE","kind":"REVISED","value":event.get("previous_revised")})
    if actual_payload is not None:
        if actual_payload.get("previous_original") is not None:
            previous_history.append({"source":"OFFICIAL_ACTUAL","kind":"ORIGINAL","value":actual_payload.get("previous_original")})
        if actual_payload.get("previous_revised") is not None:
            previous_history.append({"source":"OFFICIAL_ACTUAL","kind":"REVISED","value":actual_payload.get("previous_revised")})

    identity = stable_event_identity(event)
    state_identity = {
        "baseline_id": data["baseline_id"],
        "event_identity": identity,
        "observed_at": observed.isoformat(),
        "actual_status": actual_status,
        "actual": actual_value,
        "actual_source_id": actual_payload.get("source_id") if actual_payload else None,
    }
    return {
        "schema": MODEL,
        "schema_version": SCHEMA_VERSION,
        "event_state_id": _hash("MES-", state_identity),
        "event_id": event_id,
        "event_identity": identity,
        "event_cluster_id": _cluster_for_event(data, event_id),
        "cluster_evidence_status": (
            "PARTIAL_NO_VERIFIED_CLUSTER_TIMING"
            if data.get("sop_version") == "SOP_WEEKLY_MACRO_BTC_V1_4"
            and (data.get("completeness") or {}).get("calendar") == "CALENDAR_PARTIAL"
            and any(
                isinstance(row, Mapping) and event_id in (row.get("event_ids") or [])
                and not row.get("cluster_components")
                for row in data.get("event_clusters") or []
            )
            else "AS_BASELINE"
        ),
        "baseline_id": data["baseline_id"],
        "baseline_content_hash": data.get("content_hash"),
        "observed_at": observed.isoformat(),
        "observed_at_wib": observed.astimezone(WIB).isoformat(),
        "state_version": 1,
        "lifecycle": lifecycle,
        "event_name": event.get("event_name"),
        "event_category": event.get("event_category"),
        "importance": event.get("importance"),
        "scheduled_at_utc": event.get("scheduled_at_utc"),
        "release_time_wib": event.get("release_time_wib"),
        "previous_original": event.get("previous_original"),
        "previous_revised": event.get("previous_revised"),
        "previous_history": previous_history,
        "consensus": event.get("consensus"),
        "consensus_source": event.get("source_consensus"),
        "consensus_as_of": event.get("consensus_as_of"),
        "actual": actual_value,
        "actual_status": actual_status,
        "actual_verified": actual_payload.get("actual_verified") if actual_payload else False,
        "actual_source": actual_payload,
        **surprise,
        "source_manifest": [
            *([{
                "source_id": "CALENDAR_OVERLAY:" + str(approved_overlay["content_hash"]),
                "source_type": "OPERATOR_APPROVED_CALENDAR",
                "reference": approved_overlay["reviewed_source_id"],
                "retrieved_at": approved_overlay["published_at"],
            }] if from_overlay and approved_overlay else []),
            {
                "source_id": event.get("source_schedule"),
                "source_type": "SCHEDULE",
                "reference": event.get("source_schedule"),
            },
            *([{
                "source_id": actual_payload.get("source_id"),
                "source_type": actual_payload.get("source_type"),
                "publisher": actual_payload.get("publisher"),
                "reference": actual_payload.get("reference"),
                "retrieved_at": actual_payload.get("retrieved_at"),
            }] if actual_payload else []),
        ],
        "decision_authority": DECISION_AUTHORITY,
        "ready_effect": READY_EFFECT,
        "execution_effect": EXECUTION_EFFECT,
    }

def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(dict(payload), indent=2, sort_keys=True, ensure_ascii=False, default=str)+"\n", encoding="utf-8")
    os.replace(tmp, path)

def _immutable_json(path: Path, payload: Mapping[str, Any]) -> bool:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = _canonical(payload)+"\n"
    try:
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o644)
    except FileExistsError:
        existing=json.loads(path.read_text(encoding="utf-8"))
        if _canonical(existing) != _canonical(dict(payload)):
            raise MacroEventStateError(f"IMMUTABLE_COLLISION:{path}")
        return False
    with os.fdopen(fd,"w",encoding="utf-8") as fh:
        fh.write(raw); fh.flush(); os.fsync(fh.fileno())
    return True

def publish_event_state(state: Mapping[str, Any], *, state_root: Path | str) -> dict[str, Any]:
    root=Path(state_root)
    if root.resolve().name == "spot_v4_macro_context_v1" or "spot_v4_macro_context_v1" in root.resolve().parts:
        raise MacroEventStateError("LEGACY_MACRO_NAMESPACE_FORBIDDEN")
    if state.get("schema") != MODEL:
        raise MacroEventStateError("EVENT_STATE_SCHEMA_INVALID")
    event_id=str(state.get("event_id") or "")
    state_id=str(state.get("event_state_id") or "")
    if not event_id or not state_id:
        raise MacroEventStateError("EVENT_STATE_IDENTITY_REQUIRED")
    path=root/"events"/event_id/f"{state_id}.json"
    created=_immutable_json(path,state)
    _atomic_json(root/"events"/event_id/"latest.json",state)
    _atomic_json(root/"latest_event_state.json",state)
    return {"status":"EVENT_STATE_PUBLISHED","path":str(path),"created":created,"event_state_id":state_id}