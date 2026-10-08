from __future__ import annotations

"""Pure M9E operator-approved calendar overlay -> M9B WEEKLY schedule bridge.

This is schedule metadata ONLY. It cannot supply event actual, consensus,
previous data, complete weekly event inventory, or M3 reaction evidence.
"""
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Mapping
from urllib.parse import urlparse
import json

from .macro_calendar_overlay_v1 import (
    load_active_overlay, MacroCalendarOverlayError, OFFICIAL_HOSTS,
    _digest as _overlay_digest,
)
from .macro_baseline_v1 import validate_baseline
from .macro_revision_v1 import validate_revision

SCHEMA="SPOT_V4_M9B_M9E_CALENDAR_PREVIEW_V1"

class M9BCalendarEvidenceError(ValueError):
    pass


def _utc(value:datetime) -> datetime:
    if not isinstance(value,datetime) or value.utcoffset() is None:
        raise M9BCalendarEvidenceError("AS_OF_TIMEZONE_REQUIRED")
    return value.astimezone(UTC)


def project_m9e_calendar_overlay(
    overlay:Mapping[str,Any], *, week_id:str, as_of:datetime,
    max_age_hours:int=72,
) -> dict[str,Any]:
    """Only already-validated operator-approved overlay may be projected."""
    now=_utc(as_of)
    if (not isinstance(overlay,Mapping) or overlay.get("schema")!="SPOT_V4_MACRO_CALENDAR_OVERLAY_V1"
            or overlay.get("status")!="OPERATOR_APPROVED"
            or overlay.get("week_id")!=week_id
            or overlay.get("authority")!={"decision_authority":"NONE","ready_effect":"NONE","execution_effect":"NONE"}
            or not overlay.get("content_hash")):
        raise M9BCalendarEvidenceError("VERIFIED_OVERLAY_REQUIRED")
    if overlay["content_hash"] != _overlay_digest(overlay):
        raise M9BCalendarEvidenceError("OVERLAY_SHA256_INVALID")
    try:
        published=datetime.fromisoformat(str(overlay["published_at"]).replace("Z","+00:00"))
        if published.utcoffset() is None:
            raise M9BCalendarEvidenceError("PUBLISHED_TIMESTAMP_INVALID")
        published=published.astimezone(UTC)
    except (ValueError,TypeError,KeyError) as exc:
        raise M9BCalendarEvidenceError("PUBLISHED_TIMESTAMP_INVALID") from exc
    age=(now-published).total_seconds()
    if age<0 or age>max_age_hours*3600:
        return {"schema":SCHEMA,"status":"WAIT_CALENDAR_OVERLAY",
                "reason":"OPERATOR_APPROVAL_STALE_OR_FUTURE",
                "calendar_events":[],"weekly_inventory_verified":False}
    events=overlay.get("scheduled_events")
    if not isinstance(events,list) or not events:
        raise M9BCalendarEvidenceError("OVERLAY_EVENTS_REQUIRED")
    out=[]
    ids=set()
    for event in events:
        if not isinstance(event,Mapping) or not event.get("event_id") or event.get("event_id") in ids:
            raise M9BCalendarEvidenceError("DUPLICATE_OR_INVALID_EVENT")
        ids.add(event["event_id"])
        if event.get("verification_status")!="SCHEDULE_VERIFIED" or not event.get("source_schedule"):
            raise M9BCalendarEvidenceError("UNVERIFIED_SCHEDULE")
        source=urlparse(str(event["source_schedule"]))
        if source.scheme!="https" or source.hostname not in OFFICIAL_HOSTS:
            raise M9BCalendarEvidenceError("NON_OFFICIAL_SCHEDULE_HOST")
        try:
            release=datetime.fromisoformat(str(event["scheduled_at_utc"]).replace("Z","+00:00"))
            release_wib=datetime.fromisoformat(str(event["release_time_wib"]).replace("Z","+00:00"))
            if release.utcoffset()!=timedelta(0) or release_wib.utcoffset()!=timedelta(hours=7):
                raise M9BCalendarEvidenceError("SCHEDULE_TIMEZONE_INVALID")
            if release!=release_wib.astimezone(UTC):
                raise M9BCalendarEvidenceError("UTC_WIB_INSTANT_MISMATCH")
        except (TypeError,KeyError,ValueError) as exc:
            if isinstance(exc,M9BCalendarEvidenceError):raise
            raise M9BCalendarEvidenceError("SCHEDULE_TIME_INVALID") from exc
        for field in ("actual","actual_value","official_actual","released_actual","actual_revised"):
            if event.get(field) not in (None,""):
                raise M9BCalendarEvidenceError("ACTUAL_NOT_ALLOWED_IN_SCHEDULE")
        # Deliberately discard numeric fields, since they are not source-backed
        # actual/consensus in this overlay.
        out.append({
            "event_id":event["event_id"],
            "event_name":event["event_name"],
            "event_category":event["event_category"],
            "importance":event["importance"],
            "source_schedule":event["source_schedule"],
            "schedule_publisher":"OPERATOR_APPROVED_OFFICIAL_CALENDAR",
            "scheduled_at_utc":event["scheduled_at_utc"],
            "release_time_wib":event["release_time_wib"],
            # Event schedule was approved, but M9B's weekly *inventory* is
            # only a SUBSET. Never label the full calendar COMPLETE.
            "verification_status":"PARTIAL",
            "official_schedule_verification":"SCHEDULE_VERIFIED",
            # Operator APPROVAL time, NOT publisher's exact first publication.
            "schedule_as_of":published.isoformat(),
            "retrieved_at":published.isoformat(),
            "schedule_time_provenance":"OPERATOR_OVERLAY_APPROVED_AT_NOT_ORIGINAL_PUBLISHER_TIMESTAMP",
            "source_overlay_sha256":overlay["content_hash"],
            "consensus":None,
            "previous_original":None,
            "previous_revised":None,
            "actual":None,
        })
    return {
        "schema":SCHEMA,
        "status":"M9B_VERIFIED_SCHEDULE_SUBSET",
        "week_id":week_id,
        "overlay_sha256":overlay["content_hash"],
        "overlay_published_at":published.isoformat(),
        "calendar_events":out,
        "event_count":len(out),
        "weekly_inventory_verified":False,
        "actual_source_verified":False,
        "complete_weekly_calendar_claimed":False,
        "network_call_count":0,
        "pointer_mutation":False,
        "decision_authority":"NONE",
    }


def load_m9e_calendar_subset(
    *, state_root:Path|str, week_id:str, as_of:datetime,
) -> dict[str,Any]:
    """Read-only validated active overlay bounded by active baseline/revision."""
    root=Path(state_root)
    if root.is_symlink():
        raise M9BCalendarEvidenceError("STATE_ROOT_SYMLINK_FORBIDDEN")
    def _read(name:str) -> dict[str,Any]:
        path=root/name
        if path.is_symlink():
            raise M9BCalendarEvidenceError("STATE_POINTER_SYMLINK_FORBIDDEN")
        raw=json.loads(path.read_text())
        if not isinstance(raw,dict):
            raise M9BCalendarEvidenceError("STATE_POINTER_JSON_OBJECT_REQUIRED")
        return raw
    try:
        baseline=validate_baseline(_read("latest_baseline.json"),require_content_hash=True)
        revision=validate_revision(_read("latest_revision.json"),baseline=baseline,require_content_hash=True)
        bp=_read("macro_baseline_active.json")
        rp=_read("macro_revision_active.json")
        if (bp.get("schema")!="SPOT_V4_MACRO_BASELINE_ACTIVE_POINTER_V1"
                or rp.get("schema")!="SPOT_V4_MACRO_REVISION_ACTIVE_POINTER_V1"
                or bp.get("baseline_id")!=baseline["baseline_id"]
                or rp.get("revision_id")!=revision["revision_id"]
                or bp.get("content_hash")!=baseline["content_hash"]
                or rp.get("content_hash")!=revision["content_hash"]):
            raise M9BCalendarEvidenceError("ACTIVE_POINTER_IDENTITY_MISMATCH")
        if baseline.get("week_id")!=week_id or revision.get("week_id")!=week_id:
            raise M9BCalendarEvidenceError("ACTIVE_WEEK_MISMATCH")
        overlay=load_active_overlay(root,baseline=baseline,revision=revision,as_of=_utc(as_of))
    except (KeyError,OSError,ValueError,TypeError,MacroCalendarOverlayError) as exc:
        if isinstance(exc,M9BCalendarEvidenceError):
            raise
        raise M9BCalendarEvidenceError("ACTIVE_OVERLAY_SOURCE_INVALID") from exc
    if overlay is None:
        return {"schema":SCHEMA,"status":"WAIT_CALENDAR_OVERLAY","reason":"NO_CAUSAL_APPROVED_OVERLAY",
                "calendar_events":[],"weekly_inventory_verified":False}
    return project_m9e_calendar_overlay(overlay,week_id=week_id,as_of=as_of)