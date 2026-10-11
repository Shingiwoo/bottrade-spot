from __future__ import annotations

"""Weekly Macro M1 baseline contract and immutable publication.

M1 has data-publication authority only. It cannot mutate trading decisions,
READY, Paper, Telegram, BE, or LIVE orders.
"""

from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
import hashlib
import json
import os
from pathlib import Path
import re
from typing import Any, Mapping, Sequence
from zoneinfo import ZoneInfo

MODEL = "SPOT_V4_MACRO_BASELINE_V1"
SCHEMA_VERSION = "1.0.0"
SOP_VERSION = "SOP_WEEKLY_MACRO_BTC_V1_1"
SUPPORTED_SOP_VERSIONS = frozenset({"SOP_WEEKLY_MACRO_BTC_V1_1", "SOP_WEEKLY_MACRO_BTC_V1_4"})
STATUS = "FROZEN"
DECISION_AUTHORITY = "NONE"
READY_EFFECT = "NONE"
EXECUTION_EFFECT = "NONE"
DEFAULT_STATE_ROOT = Path("research/spot_v4_weekly_macro_context_v1")
LEGACY_STATE_BASENAME = "spot_v4_macro_context_v1"
WIB = ZoneInfo("Asia/Jakarta")
WEEK_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})/(\d{4}-\d{2}-\d{2})$")
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{2,127}$")
DAILY_PATH_KEYS = (
    "SUN_NIGHT_TO_MON", "MON_TO_TUE", "TUE_TO_WED",
    "WED_TO_THU", "THU_TO_FRI", "FRI_TO_WEEKEND",
)
CALENDAR_STATES = {"CALENDAR_VERIFIED", "CALENDAR_PARTIAL", "CALENDAR_UNVERIFIED"}
REQUIRED = (
    "schema","schema_version","baseline_id","week_id","generated_at",
    "generated_at_wib","valid_from","valid_until","sop_version","status",
    "parent_revision_id","weekly_regime","macro_cluster_state",
    "macro_consistency","financial_conditions","liquidity_regime",
    "macro_confidence","btc_current_state","btc_path","major_support",
    "major_resistance","scheduled_events","event_clusters","daily_paths",
    "main_high_risk_windows_wib","forecast_actual_ranges",
    "surprise_scenarios","priced_in_risk","invalidation","source_manifest",
    "completeness",
)

class MacroBaselineValidationError(ValueError):
    def __init__(self, errors: Sequence[str]):
        self.errors = tuple(str(x) for x in errors)
        super().__init__("; ".join(self.errors))

class MacroBaselinePublishError(RuntimeError):
    pass

@dataclass(frozen=True)
class PublishResult:
    status: str
    baseline_id: str
    week_id: str
    content_hash: str
    baseline_path: str
    active_pointer_path: str
    idempotent: bool

    def as_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "baseline_id": self.baseline_id,
            "week_id": self.week_id,
            "content_hash": self.content_hash,
            "baseline_path": self.baseline_path,
            "active_pointer_path": self.active_pointer_path,
            "idempotent": self.idempotent,
            "decision_authority": DECISION_AUTHORITY,
            "ready_effect": READY_EFFECT,
            "execution_effect": EXECUTION_EFFECT,
        }

def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)

def content_hash(payload: Mapping[str, Any]) -> str:
    body = dict(payload)
    body.pop("content_hash", None)
    return hashlib.sha256(_canonical(body).encode("utf-8")).hexdigest()

def _parse_ts(value: Any, field: str, errors: list[str]) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{field}:MISSING_OR_NOT_STRING")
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

def _parse_week(value: Any, errors: list[str]) -> tuple[date, date] | None:
    if not isinstance(value, str):
        errors.append("week_id:MISSING_OR_NOT_STRING")
        return None
    match = WEEK_RE.fullmatch(value.strip())
    if not match:
        errors.append("week_id:EXPECTED_YYYY-MM-DD/YYYY-MM-DD")
        return None
    try:
        start, end = date.fromisoformat(match.group(1)), date.fromisoformat(match.group(2))
    except ValueError:
        errors.append("week_id:INVALID_DATE")
        return None
    if end - start != timedelta(days=6):
        errors.append("week_id:EXPECTED_7_CALENDAR_DAYS")
    return start, end

def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())

def _validate_sources(value: Any, errors: list[str]) -> None:
    if not isinstance(value, list) or not value:
        errors.append("source_manifest:NONEMPTY_LIST_REQUIRED")
        return
    for i, row in enumerate(value):
        p = f"source_manifest[{i}]"
        if not isinstance(row, Mapping):
            errors.append(f"{p}:MAPPING_REQUIRED")
            continue
        if not _nonempty(row.get("source_id")):
            errors.append(f"{p}.source_id:REQUIRED")
        if not _nonempty(row.get("source_type")):
            errors.append(f"{p}.source_type:REQUIRED")
        if not any(_nonempty(row.get(k)) for k in ("reference","uri","url","publisher")):
            errors.append(f"{p}:SOURCE_REFERENCE_REQUIRED")
        _parse_ts(row.get("retrieved_at"), f"{p}.retrieved_at", errors)

def _validate_events(value: Any, errors: list[str]) -> None:
    if not isinstance(value, list):
        errors.append("scheduled_events:LIST_REQUIRED")
        return
    required = (
        "event_id","event_name","event_category","importance","source_schedule",
        "scheduled_at_utc","release_time_wib","verification_status",
    )
    forbidden = {"actual","actual_value","official_actual","released_actual","actual_revised"}
    for i, row in enumerate(value):
        p = f"scheduled_events[{i}]"
        if not isinstance(row, Mapping):
            errors.append(f"{p}:MAPPING_REQUIRED")
            continue
        for key in required:
            if row.get(key) in (None, "", []):
                errors.append(f"{p}.{key}:REQUIRED")
        stamp = _parse_ts(row.get("scheduled_at_utc"), f"{p}.scheduled_at_utc", errors)
        if stamp is not None and stamp.utcoffset() != timedelta(0):
            errors.append(f"{p}.scheduled_at_utc:UTC_REQUIRED")
        _parse_ts(row.get("release_time_wib"), f"{p}.release_time_wib", errors)
        if row.get("consensus") is not None:
            if not _nonempty(row.get("source_consensus")):
                errors.append(f"{p}.source_consensus:REQUIRED_WHEN_CONSENSUS_SET")
            _parse_ts(row.get("consensus_as_of"), f"{p}.consensus_as_of", errors)
        for key in forbidden:
            if row.get(key) not in (None, ""):
                errors.append(f"{p}.{key}:FROZEN_BASELINE_CANNOT_CONTAIN_RELEASED_ACTUAL")

def validate_baseline(payload: Mapping[str, Any], *, require_content_hash: bool = False) -> dict[str, Any]:
    if not isinstance(payload, Mapping):
        raise MacroBaselineValidationError(("baseline:MAPPING_REQUIRED",))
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
    if data.get("status") != STATUS:
        errors.append("status:MUST_EQUAL_FROZEN")
    if data.get("parent_revision_id") is not None:
        errors.append("parent_revision_id:MUST_BE_NULL_FOR_BASELINE")
    if not _nonempty(data.get("baseline_id")) or not ID_RE.fullmatch(str(data.get("baseline_id",""))):
        errors.append("baseline_id:INVALID")

    week = _parse_week(data.get("week_id"), errors)
    generated = _parse_ts(data.get("generated_at"), "generated_at", errors)
    generated_wib = _parse_ts(data.get("generated_at_wib"), "generated_at_wib", errors)
    valid_from = _parse_ts(data.get("valid_from"), "valid_from", errors)
    valid_until = _parse_ts(data.get("valid_until"), "valid_until", errors)
    if generated and generated_wib:
        if generated_wib.utcoffset() != timedelta(hours=7):
            errors.append("generated_at_wib:UTC_PLUS_07_REQUIRED")
        if abs((generated.astimezone(UTC)-generated_wib.astimezone(UTC)).total_seconds()) > 1:
            errors.append("generated_at_wib:INSTANT_MISMATCH")
    if valid_from and valid_until:
        if valid_until <= valid_from:
            errors.append("valid_until:MUST_BE_AFTER_VALID_FROM")
        if week:
            start, end = week
            if valid_from.astimezone(WIB).date() != start:
                errors.append("valid_from:WIB_DATE_MUST_MATCH_WEEK_START")
            if valid_until.astimezone(WIB).date() not in {end, end + timedelta(days=1)}:
                errors.append("valid_until:WIB_DATE_MUST_MATCH_WEEK_END_OR_EXCLUSIVE_NEXT_DAY")

    if not isinstance(data.get("weekly_regime"), (str, list, Mapping)):
        errors.append("weekly_regime:STRING_LIST_OR_MAPPING_REQUIRED")
    if not isinstance(data.get("macro_cluster_state"), Mapping):
        errors.append("macro_cluster_state:MAPPING_REQUIRED")
    for field in ("macro_consistency","financial_conditions","liquidity_regime","macro_confidence"):
        if not _nonempty(data.get(field)):
            errors.append(f"{field}:NONEMPTY_STRING_REQUIRED")
    if not isinstance(data.get("btc_current_state"), (str, Mapping)):
        errors.append("btc_current_state:STRING_OR_MAPPING_REQUIRED")
    path = data.get("btc_path")
    if not isinstance(path, Mapping):
        errors.append("btc_path:MAPPING_REQUIRED")
    else:
        for key in ("base","bull","bear"):
            if not isinstance(path.get(key), list):
                errors.append(f"btc_path.{key}:LIST_REQUIRED")
        for key in ("bull_switch","bear_switch"):
            if key not in path:
                errors.append(f"btc_path.{key}:REQUIRED")

    _validate_events(data.get("scheduled_events"), errors)
    if not isinstance(data.get("event_clusters"), list):
        errors.append("event_clusters:LIST_REQUIRED")
    daily = data.get("daily_paths")
    if not isinstance(daily, Mapping):
        errors.append("daily_paths:MAPPING_REQUIRED")
    else:
        for key in DAILY_PATH_KEYS:
            if key not in daily:
                errors.append(f"daily_paths.{key}:REQUIRED")
    for field in ("main_high_risk_windows_wib","forecast_actual_ranges","surprise_scenarios"):
        if not isinstance(data.get(field), list):
            errors.append(f"{field}:LIST_REQUIRED")
    _validate_sources(data.get("source_manifest"), errors)
    complete = data.get("completeness")
    if not isinstance(complete, Mapping):
        errors.append("completeness:MAPPING_REQUIRED")
    elif complete.get("calendar") not in CALENDAR_STATES:
        errors.append("completeness.calendar:INVALID")

    authority = data.get("authority")
    if authority is not None:
        if not isinstance(authority, Mapping):
            errors.append("authority:MAPPING_REQUIRED")
        else:
            for key, wanted in {
                "decision_authority":DECISION_AUTHORITY,
                "ready_effect":READY_EFFECT,
                "execution_effect":EXECUTION_EFFECT,
            }.items():
                if str(authority.get(key) or "").upper() != wanted:
                    errors.append(f"authority.{key}:MUST_BE_{wanted}")

    expected = content_hash(data)
    supplied = data.get("content_hash")
    if require_content_hash and not _nonempty(supplied):
        errors.append("content_hash:REQUIRED")
    if supplied not in (None, "") and supplied != expected:
        errors.append("content_hash:MISMATCH")
    if errors:
        raise MacroBaselineValidationError(errors)
    return data

def prepare_baseline(payload: Mapping[str, Any]) -> dict[str, Any]:
    row = dict(payload)
    row.pop("content_hash", None)
    validate_baseline(row)
    row["content_hash"] = content_hash(row)
    validate_baseline(row, require_content_hash=True)
    return row

def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(dict(payload), indent=2, sort_keys=True, ensure_ascii=False, default=str)+"\n", encoding="utf-8")
    os.replace(tmp, path)

def _immutable_json(path: Path, payload: Mapping[str, Any]) -> bool:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = _canonical(payload) + "\n"
    try:
        fd = os.open(path, os.O_WRONLY|os.O_CREAT|os.O_EXCL, 0o644)
    except FileExistsError:
        try:
            existing = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise MacroBaselinePublishError(f"IMMUTABLE_EXISTING_INVALID:{path}") from exc
        if _canonical(existing) != _canonical(dict(payload)):
            raise MacroBaselinePublishError(f"IMMUTABLE_COLLISION:{path}")
        return False
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(raw); fh.flush(); os.fsync(fh.fileno())
    return True

def _read_json(path: Path) -> dict[str, Any] | None:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, json.JSONDecodeError) as exc:
        raise MacroBaselinePublishError(f"STATE_JSON_INVALID:{path}") from exc
    if not isinstance(raw, Mapping):
        raise MacroBaselinePublishError(f"STATE_JSON_NOT_OBJECT:{path}")
    return dict(raw)

def publish_baseline(payload: Mapping[str, Any], *, state_root: Path | str = DEFAULT_STATE_ROOT, activated_at: datetime | None = None) -> PublishResult:
    root = Path(state_root)
    resolved = root.resolve()
    if LEGACY_STATE_BASENAME in resolved.parts:
        raise MacroBaselinePublishError("LEGACY_MACRO_NAMESPACE_FORBIDDEN")
    row = prepare_baseline(payload)
    baseline_id, week_id, digest = str(row["baseline_id"]), str(row["week_id"]), str(row["content_hash"])
    for name in ("inbox","baselines","hash_index","audits","revisions","events","reaction_snapshots"):
        (root/name).mkdir(parents=True, exist_ok=True)
    baseline_path = root/"baselines"/f"{baseline_id}.json"
    active_path = root/"macro_baseline_active.json"

    for other in sorted((root/"baselines").glob("*.json")):
        existing = _read_json(other)
        if existing and existing.get("week_id") == week_id and (
            existing.get("baseline_id") != baseline_id or existing.get("content_hash") != digest
        ):
            raise MacroBaselinePublishError(f"BASELINE_WEEK_ALREADY_FROZEN:{week_id}:{other.name}")
    active = _read_json(active_path)
    if active:
        old_week, new_week = _parse_week(active.get("week_id"), []), _parse_week(week_id, [])
        if old_week and new_week and new_week[0] < old_week[0]:
            raise MacroBaselinePublishError(f"STALE_BASELINE_ACTIVATION:{week_id}<{active.get('week_id')}")

    hash_path = root/"hash_index"/f"{digest}.json"
    bound = _read_json(hash_path)
    if bound and (bound.get("baseline_id") != baseline_id or bound.get("week_id") != week_id):
        raise MacroBaselinePublishError(f"CONTENT_HASH_ALREADY_BOUND:{digest}")

    inbox_created = _immutable_json(root/"inbox"/f"{baseline_id}.{digest[:12]}.json", row)
    baseline_created = _immutable_json(baseline_path, row)
    _immutable_json(hash_path, {
        "schema":"SPOT_V4_MACRO_BASELINE_HASH_BINDING_V1",
        "baseline_id":baseline_id,"week_id":week_id,"content_hash":digest,
        "baseline_path":str(baseline_path),
    })
    stamp = activated_at or datetime.now(UTC)
    stamp = (stamp.replace(tzinfo=UTC) if stamp.tzinfo is None else stamp).astimezone(UTC)
    pointer = {
        "schema":"SPOT_V4_MACRO_BASELINE_ACTIVE_POINTER_V1","schema_version":"1.0.0",
        "baseline_id":baseline_id,"week_id":week_id,"content_hash":digest,
        "baseline_path":str(baseline_path),"activated_at":stamp.isoformat(),
        "decision_authority":DECISION_AUTHORITY,"ready_effect":READY_EFFECT,
        "execution_effect":EXECUTION_EFFECT,
    }
    _atomic_json(active_path, pointer)
    _atomic_json(root/"latest_baseline.json", row)
    idempotent = not (inbox_created or baseline_created)
    audit = {
        "schema":"SPOT_V4_MACRO_BASELINE_PUBLISH_AUDIT_V1",
        "baseline_id":baseline_id,"week_id":week_id,"content_hash":digest,
        "published_at":stamp.isoformat(),"idempotent":idempotent,
        "status":"PUBLISHED_FROZEN","decision_authority":DECISION_AUTHORITY,
        "ready_effect":READY_EFFECT,"execution_effect":EXECUTION_EFFECT,
    }
    audit_stamp = stamp.strftime("%Y%m%dT%H%M%S%fZ")
    _immutable_json(root/"audits"/f"{baseline_id}.{digest[:12]}.{audit_stamp}.json", audit)
    _atomic_json(root/"latest_summary.json", {**audit,"baseline_path":str(baseline_path),"active_pointer_path":str(active_path)})
    return PublishResult("PUBLISHED_FROZEN", baseline_id, week_id, digest, str(baseline_path), str(active_path), idempotent)
