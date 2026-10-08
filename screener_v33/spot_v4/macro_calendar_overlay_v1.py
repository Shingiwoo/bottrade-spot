from __future__ import annotations

"""Immutable, operator-reviewed calendar overlay for Weekly Macro M4/M9E.

The overlay never rewrites an M1 frozen baseline or an M7 path revision.
Only explicitly verified schedule rows may be published; numeric actuals,
consensus and previous values remain unavailable unless independently sourced.
"""
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import urlparse
import hashlib
import json
import os
from typing import Any, Mapping

from .macro_baseline_v1 import validate_baseline
from .macro_revision_v1 import validate_revision

MODEL = "SPOT_V4_MACRO_CALENDAR_OVERLAY_V1"
POINTER_MODEL = "SPOT_V4_MACRO_CALENDAR_OVERLAY_ACTIVE_V1"
REVIEW_MODEL = "SPOT_V4_WEEKLY_MACRO_CALENDAR_REVIEW_INPUT_V1"
OFFICIAL_HOSTS = {"www.dol.gov", "dol.gov", "www.sca.isr.umich.edu", "sca.isr.umich.edu"}
AUTHORITY = {"decision_authority": "NONE", "ready_effect": "NONE", "execution_effect": "NONE"}


class MacroCalendarOverlayError(ValueError):
    pass


def _digest(row: Mapping[str, Any]) -> str:
    data = {k: v for k, v in row.items() if k != "content_hash"}
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def _dt(value: Any) -> datetime:
    try:
        stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (ValueError, TypeError) as exc:
        raise MacroCalendarOverlayError("INVALID_TIMESTAMP") from exc
    if stamp.tzinfo is None or stamp.utcoffset() is None:
        raise MacroCalendarOverlayError("TIMEZONE_REQUIRED")
    return stamp


def _read(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise MacroCalendarOverlayError("JSON_OBJECT_REQUIRED")
    return value


def validate_overlay(
    row: Mapping[str, Any],
    *,
    baseline: Mapping[str, Any],
    revision: Mapping[str, Any],
) -> dict[str, Any]:
    base = validate_baseline(baseline, require_content_hash=True)
    rev = validate_revision(revision, baseline=base, require_content_hash=True)
    data = dict(row)
    if data.get("schema") != MODEL or data.get("schema_version") != "1.0.0":
        raise MacroCalendarOverlayError("SCHEMA_INVALID")
    for field, expected in (
        ("baseline_id", base["baseline_id"]),
        ("baseline_content_hash", base["content_hash"]),
        ("week_id", base["week_id"]),
        ("revision_id", rev["revision_id"]),
        ("revision_content_hash", rev["content_hash"]),
        ("status", "OPERATOR_APPROVED"),
    ):
        if data.get(field) != expected:
            raise MacroCalendarOverlayError(f"{field}:MISMATCH")
    if data.get("authority") != AUTHORITY:
        raise MacroCalendarOverlayError("AUTHORITY_INVALID")
    published_at = _dt(data.get("published_at"))
    if not data.get("reviewed_source_id"):
        raise MacroCalendarOverlayError("REVIEW_SOURCE_REQUIRED")
    events = data.get("scheduled_events")
    if not isinstance(events, list) or not events:
        raise MacroCalendarOverlayError("EVENTS_REQUIRED")
    seen = set()
    start = _dt(str(base["valid_from"]))
    end = _dt(str(base["valid_until"]))
    for event in events:
        if not isinstance(event, Mapping):
            raise MacroCalendarOverlayError("EVENT_NOT_MAPPING")
        event_id = str(event.get("event_id") or "")
        if not event_id or event_id in seen:
            raise MacroCalendarOverlayError("EVENT_ID_DUPLICATE_OR_MISSING")
        seen.add(event_id)
        if not event.get("event_name") or event.get("verification_status") != "SCHEDULE_VERIFIED":
            raise MacroCalendarOverlayError("EVENT_SCHEDULE_UNVERIFIED")
        at = _dt(event.get("scheduled_at_utc"))
        at_wib = _dt(event.get("release_time_wib"))
        if at.utcoffset() != timedelta(0) or at_wib.utcoffset() != timedelta(hours=7):
            raise MacroCalendarOverlayError("EVENT_TIMEZONE_INVALID")
        if at.astimezone(UTC) != at_wib.astimezone(UTC) or not start <= at < end:
            raise MacroCalendarOverlayError("EVENT_DATE_OUT_OF_WEEK_OR_MISMATCH")
        if at > published_at + timedelta(days=10) or at < published_at - timedelta(days=10):
            raise MacroCalendarOverlayError("EVENT_DATE_OUTSIDE_REVIEW_WINDOW")
        if urlparse(str(event.get("source_schedule") or "")).hostname not in OFFICIAL_HOSTS:
            raise MacroCalendarOverlayError("EVENT_OFFICIAL_SOURCE_REQUIRED")
        if not event.get("importance") or not event.get("event_risk"):
            raise MacroCalendarOverlayError("EVENT_RISK_REQUIRED")
        if event.get("actual") is not None:
            raise MacroCalendarOverlayError("ACTUAL_NOT_ALLOWED_IN_CALENDAR")
        if event.get("consensus") is not None and not event.get("source_consensus"):
            raise MacroCalendarOverlayError("CONSENSUS_SOURCE_REQUIRED")
    if data.get("content_hash") != _digest(data):
        raise MacroCalendarOverlayError("CONTENT_HASH_INVALID")
    return data


def prepare_overlay_from_review(
    review: Mapping[str, Any],
    *,
    baseline: Mapping[str, Any],
    revision: Mapping[str, Any],
    published_at: datetime,
) -> dict[str, Any]:
    if review.get("schema") != REVIEW_MODEL or review.get("status") != "REVIEW_ONLY_NOT_PUBLISHED":
        raise MacroCalendarOverlayError("REVIEW_INPUT_INVALID")
    base = validate_baseline(baseline, require_content_hash=True)
    rev = validate_revision(revision, baseline=base, require_content_hash=True)
    for key in ("baseline_id", "baseline_content_hash", "week_id"):
        if review.get(key) != base.get("content_hash" if key == "baseline_content_hash" else key):
            raise MacroCalendarOverlayError(f"REVIEW_{key}:MISMATCH")
    at = _dt(published_at)
    if at.utcoffset() != timedelta(0):
        at = at.astimezone(UTC)
    events = list(review.get("scheduled_events") or [])
    payload = {
        "schema": MODEL,
        "schema_version": "1.0.0",
        "status": "OPERATOR_APPROVED",
        "baseline_id": base["baseline_id"],
        "baseline_content_hash": base["content_hash"],
        "week_id": base["week_id"],
        "revision_id": rev["revision_id"],
        "revision_content_hash": rev["content_hash"],
        "published_at": at.isoformat().replace("+00:00", "Z"),
        "reviewed_source_id": "docs/weekly_macro/w41_reviewed_calendar_20261008.json",
        "scheduled_events": events,
        "authority": dict(AUTHORITY),
    }
    payload["content_hash"] = _digest(payload)
    return validate_overlay(payload, baseline=base, revision=rev)


def publish_overlay(
    overlay: Mapping[str, Any],
    *,
    state_root: Path | str,
    baseline: Mapping[str, Any],
    revision: Mapping[str, Any],
) -> dict[str, Any]:
    data = validate_overlay(overlay, baseline=baseline, revision=revision)
    root = Path(state_root)
    folder = root / "calendar_overlays"
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / (data["content_hash"] + ".json")
    encoded = json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    if dest.exists():
        if dest.read_text(encoding="utf-8") != encoded:
            raise MacroCalendarOverlayError("IMMUTABLE_OVERLAY_COLLISION")
    else:
        with dest.open("x", encoding="utf-8") as out:
            out.write(encoded)
    pointer = {
        "schema": POINTER_MODEL,
        "schema_version": "1.0.0",
        "content_hash": data["content_hash"],
        "baseline_id": data["baseline_id"],
        "revision_id": data["revision_id"],
        "overlay_path": str(dest),
        "activated_at": data["published_at"],
        **AUTHORITY,
    }
    tmp = root / ("macro_calendar_overlay_active." + str(os.getpid()) + ".tmp")
    tmp.write_text(json.dumps(pointer, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, root / "macro_calendar_overlay_active.json")
    return pointer


def load_active_overlay(
    state_root: Path | str,
    *,
    baseline: Mapping[str, Any],
    revision: Mapping[str, Any],
    as_of: datetime,
) -> dict[str, Any] | None:
    root = Path(state_root)
    pointer_path = root / "macro_calendar_overlay_active.json"
    if not pointer_path.exists():
        return None
    pointer = _read(pointer_path)
    if pointer.get("schema") != POINTER_MODEL or pointer.get("baseline_id") != baseline.get("baseline_id"):
        raise MacroCalendarOverlayError("OVERLAY_POINTER_INVALID")
    at = _dt(pointer.get("activated_at"))
    if at.astimezone(UTC) > _dt(as_of).astimezone(UTC):
        return None
    path = Path(str(pointer.get("overlay_path") or ""))
    if not path.is_absolute():
        path = root / path
    if path.parent.resolve() != (root / "calendar_overlays").resolve():
        raise MacroCalendarOverlayError("OVERLAY_PATH_OUTSIDE_TRUSTED_ROOT")
    data = validate_overlay(_read(path), baseline=baseline, revision=revision)
    if data["content_hash"] != pointer.get("content_hash") or data["revision_id"] != pointer.get("revision_id"):
        raise MacroCalendarOverlayError("OVERLAY_POINTER_HASH_OR_REVISION_MISMATCH")
    if data["published_at"] != pointer.get("activated_at"):
        raise MacroCalendarOverlayError("OVERLAY_POINTER_TIME_MISMATCH")
    return data