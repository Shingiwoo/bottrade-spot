from __future__ import annotations
"""Additive, immutable official calendar events without a fabricated M7 revision.

M1 frozen baseline and M7 price forecast remain untouched. The addendum
contains schedule facts ONLY and has no authority over actual, consensus,
reforecast, READY or orders.
"""
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Mapping
from urllib.parse import urlparse
import hashlib
import json
import os
from .macro_baseline_v1 import validate_baseline

SCHEMA = "SPOT_V4_MACRO_SCHEDULE_ADDENDUM_V1"
POINTER = "SPOT_V4_MACRO_SCHEDULE_ADDENDUM_POINTER_V1"
AUTHORITY = {"decision_authority":"NONE","ready_effect":"NONE","execution_effect":"NONE"}
HOSTS = frozenset({"nar.realtor","www.nar.realtor","www.bls.gov","www.census.gov","www.federalreserve.gov"})
class ScheduleAddendumError(ValueError): pass

def _dt(value: Any) -> datetime:
    try:
        v=datetime.fromisoformat(str(value).replace("Z","+00:00"))
    except (ValueError,TypeError) as exc:
        raise ScheduleAddendumError("INVALID_TIME") from exc
    if v.utcoffset() is None:
        raise ScheduleAddendumError("TIMEZONE_REQUIRED")
    return v

def _read(path:Path)->dict[str,Any]:
    if path.is_symlink():
        raise ScheduleAddendumError("SYMLINK_FORBIDDEN")
    v=json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(v,dict):raise ScheduleAddendumError("OBJECT_REQUIRED")
    return v

def digest(row:Mapping[str,Any])->str:
    return hashlib.sha256(json.dumps(
        {k:v for k,v in row.items() if k!="content_hash"},
        sort_keys=True,separators=(",",":"),ensure_ascii=False,
    ).encode()).hexdigest()

def validate_addendum(row:Mapping[str,Any],*,baseline:Mapping[str,Any])->dict[str,Any]:
    base=validate_baseline(baseline,require_content_hash=True)
    data=dict(row)
    if data.get("schema")!=SCHEMA or data.get("schema_version")!="1.0.0":
        raise ScheduleAddendumError("SCHEMA_INVALID")
    for key,want in (
        ("baseline_id",base["baseline_id"]),("baseline_content_hash",base["content_hash"]),
        ("week_id",base["week_id"]),("status","OPERATOR_REVIEWED_SCHEDULE_ONLY"),
    ):
        if data.get(key)!=want:raise ScheduleAddendumError(f"{key}:MISMATCH")
    if data.get("authority")!=AUTHORITY:raise ScheduleAddendumError("AUTHORITY_INVALID")
    time=_dt(data.get("published_at"))
    if time.utcoffset()!=timedelta(0):raise ScheduleAddendumError("PUBLISHED_AT_MUST_BE_UTC")
    if not data.get("reviewed_source_id"):raise ScheduleAddendumError("REVIEW_SOURCE_MISSING")
    events=data.get("scheduled_events")
    if not isinstance(events,list) or not events:raise ScheduleAddendumError("EVENTS_MISSING")
    if len(events)>10:raise ScheduleAddendumError("ADDENDUM_EVENT_LIMIT")
    frozen={str(e.get("event_id")) for e in base.get("scheduled_events") or []}
    seen=set()
    start=_dt(base["valid_from"]).astimezone(UTC)
    end=_dt(base["valid_until"]).astimezone(UTC)
    for e in events:
        if not isinstance(e,Mapping):raise ScheduleAddendumError("EVENT_INVALID")
        eid=str(e.get("event_id") or "")
        if not eid or eid in seen or eid in frozen:raise ScheduleAddendumError("EVENT_ID_DUPLICATE_OR_BASELINE_OVERWRITE")
        seen.add(eid)
        if not e.get("event_name") or not e.get("event_category") or not e.get("importance"):
            raise ScheduleAddendumError("EVENT_IDENTITY_MISSING")
        if e.get("verification_status")!="SCHEDULE_VERIFIED":
            raise ScheduleAddendumError("UNVERIFIED_SCHEDULE")
        url=urlparse(str(e.get("source_schedule") or ""))
        if url.scheme!="https" or url.hostname not in HOSTS:
            raise ScheduleAddendumError("SOURCE_OFFICIAL_HOST_REQUIRED")
        utc=_dt(e.get("scheduled_at_utc"))
        wib=_dt(e.get("release_time_wib"))
        if utc.utcoffset()!=timedelta(0) or wib.utcoffset()!=timedelta(hours=7) or utc!=wib.astimezone(UTC):
            raise ScheduleAddendumError("UTC_WIB_INSTANT_MISMATCH")
        if not start <= utc < end:raise ScheduleAddendumError("OUTSIDE_WEEK")
        if not time-timedelta(days=10)<=utc<=time+timedelta(days=10):
            raise ScheduleAddendumError("REVIEW_WINDOW_INVALID")
        for bad in ("actual","actual_value","consensus","previous_original","previous_revised","official_actual"):
            if e.get(bad) not in (None,""):raise ScheduleAddendumError("FORECAST_OR_ACTUAL_FORBIDDEN")
    if data.get("content_hash")!=digest(data):raise ScheduleAddendumError("DIGEST_INVALID")
    return data

def publish_addendum(row:Mapping[str,Any],*,state_root:Path|str,baseline:Mapping[str,Any])->dict[str,Any]:
    obj=validate_addendum(row,baseline=baseline)
    root=Path(state_root)
    folder=root/"schedule_addenda"
    folder.mkdir(exist_ok=True,parents=True)
    dest=folder/(obj["content_hash"]+".json")
    encoded=json.dumps(obj,indent=2,sort_keys=True,ensure_ascii=False)+"\n"
    if dest.exists():
        if dest.read_text()!=encoded:raise ScheduleAddendumError("IMMUTABLE_COLLISION")
    else:dest.write_text(encoded,encoding="utf-8")
    pointer={
        "schema":POINTER,"content_hash":obj["content_hash"],
        "baseline_id":obj["baseline_id"],"week_id":obj["week_id"],
        "addendum_path":str(dest),"activated_at":obj["published_at"],**AUTHORITY,
    }
    target=root/"macro_schedule_addendum_active.json"
    temp=root/(".macro_schedule_addendum_active."+str(os.getpid())+".json")
    temp.write_text(json.dumps(pointer,indent=2,sort_keys=True)+"\n")
    os.replace(temp,target)
    return pointer

def load_addendum(*,state_root:Path|str,baseline:Mapping[str,Any],as_of:datetime)->dict[str,Any]|None:
    root=Path(state_root)
    pointerpath=root/"macro_schedule_addendum_active.json"
    if not pointerpath.exists():return None
    pointer=_read(pointerpath)
    # Last week's schedule may remain in state. It is not evidence for W43.
    if pointer.get("baseline_id")!=baseline.get("baseline_id"):return None
    if pointer.get("schema")!=POINTER or pointer.get("week_id")!=baseline.get("week_id"):
        raise ScheduleAddendumError("POINTER_IDENTITY_MISMATCH")
    at=_dt(pointer.get("activated_at"))
    if at.astimezone(UTC)>_dt(as_of).astimezone(UTC):return None
    dest=Path(str(pointer.get("addendum_path") or ""))
    if not dest.is_absolute():dest=root/dest
    if dest.resolve().parent != (root/"schedule_addenda").resolve():
        raise ScheduleAddendumError("PATH_OUTSIDE_TRUSTED_ROOT")
    row=validate_addendum(_read(dest),baseline=baseline)
    if row["content_hash"]!=pointer.get("content_hash") or row["published_at"]!=pointer.get("activated_at"):
        raise ScheduleAddendumError("POINTER_DIGEST_OR_TIME_MISMATCH")
    return row
