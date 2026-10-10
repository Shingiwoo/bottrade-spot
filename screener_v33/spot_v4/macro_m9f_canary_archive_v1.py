from __future__ import annotations

"""Research-only M9F M3 immutable canary archive.

This module intentionally cannot publish canonical macro pointers. It accepts
only an already-admitted M9F dry-run output and writes under an explicitly
named, isolated `m9f_canary_v1` root. No network, timers or trading authority.
"""
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Mapping
import hashlib
import json
import os
import re

from .macro_reaction_scheduler_v1 import _verified_event, MAX_CHECKPOINT_DELAY_SECONDS, MAX_SOURCE_AGE_SECONDS
from .macro_reaction_snapshot_v1 import MODEL as REACTION_SCHEMA, _hash as _m3_hash

MODEL = "SPOT_V4_MACRO_M9F_CANARY_ARCHIVE_V1"
_CANARY_DIRNAME = "m9f_canary_v1"
_ALLOWED_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,139}\Z")


class M9FCanaryArchiveError(ValueError):
    pass


def _ts(value: Any) -> datetime:
    try:
        dt = datetime.fromisoformat(str(value).replace("Z","+00:00"))
    except (ValueError, TypeError) as exc:
        raise M9FCanaryArchiveError("TIMESTAMP_INVALID") from exc
    if dt.utcoffset() is None:
        raise M9FCanaryArchiveError("TIMESTAMP_TIMEZONE_REQUIRED")
    return dt.astimezone(UTC)


def _canonical(row: Mapping[str, Any]) -> bytes:
    return (json.dumps(dict(row),sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)+"\n").encode("utf-8")


def _verify_source_manifest(snapshot: Mapping[str, Any], *, at: datetime, checkpoint: str) -> None:
    rows=snapshot.get("source_manifest")
    if not isinstance(rows,list) or len(rows)!=8:
        raise M9FCanaryArchiveError("EXACT_EIGHT_SOURCE_LEGS_REQUIRED")
    provider_ids=set()
    instruments=set()
    max_age=MAX_SOURCE_AGE_SECONDS[checkpoint]
    m3_names={"us2y","us10y","dxy","oil"}
    for row in rows:
        if not isinstance(row,Mapping) or not row.get("source_id") or not row.get("reference"):
            raise M9FCanaryArchiveError("SOURCE_ID_OR_REFERENCE_MISSING")
        observed=_ts(row.get("observed_at"))
        if observed>at:
            raise M9FCanaryArchiveError("SOURCE_FROM_FUTURE")
        if (at-observed).total_seconds()>max_age:
            raise M9FCanaryArchiveError("SOURCE_TOO_STALE_FOR_CHECKPOINT")
        name=str(row.get("source_type") or "")
        if name=="BINANCE_PUBLIC_MARKET_DATA":
            retrieved=_ts(row.get("retrieved_at"))
            if not observed<=retrieved<=at:
                raise M9FCanaryArchiveError("BTC_RETRIEVAL_NOT_CAUSAL")
            measurement=str(row.get("measurement") or "")
            if not measurement:
                raise M9FCanaryArchiveError("BTC_MEASUREMENT_MISSING")
            if measurement in provider_ids:
                raise M9FCanaryArchiveError("DUPLICATE_BTC_SOURCE")
            provider_ids.add(measurement)
        elif name=="CROSS_MARKET_EVIDENCE":
            series=str(row.get("series") or "")
            if series not in m3_names or series in instruments:
                raise M9FCanaryArchiveError("INVALID_OR_DUPLICATED_CROSS_SERIES")
            instruments.add(series)
        else:
            raise M9FCanaryArchiveError("UNAPPROVED_SOURCE_MANIFEST_TYPE")
    if provider_ids!={"spot_5m","futures_funding","futures_taker_5m","futures_oi_5m"} and provider_ids!={"spot_5m","futures_funding","futures_taker_5m","futures_oi_live"}:
        raise M9FCanaryArchiveError("BTC_SOURCE_SET_INCOMPLETE")
    if instruments!=m3_names:
        raise M9FCanaryArchiveError("CROSS_SOURCE_SET_INCOMPLETE")
    cross=snapshot.get("cross_market") or {}
    for series in m3_names:
        row=cross.get(series)
        if not isinstance(row,Mapping) or row.get("status")!="AVAILABLE":
            raise M9FCanaryArchiveError("CROSS_NOT_AVAILABLE:"+series)
        matched=[leg for leg in rows if leg.get("source_type")=="CROSS_MARKET_EVIDENCE"
                 and leg.get("series")==series]
        if len(matched)!=1 or row.get("source")!=matched[0].get("source_id") or _ts(row.get("observed_at"))!=_ts(matched[0].get("observed_at")):
            raise M9FCanaryArchiveError("CROSS_MANIFEST_CONTENT_MISMATCH:"+series)


def prepare_m9f_canary_archive(
    dryrun: Mapping[str,Any],
    *,
    event_state: Mapping[str,Any],
) -> dict[str,Any]:
    """Validate a dry-run in full without modifying the filesystem."""
    if not _verified_event(event_state):
        raise M9FCanaryArchiveError("M2_OFFICIAL_ACTUAL_REQUIRED")
    if dryrun.get("schema")!="SPOT_V4_MACRO_M9F_CHECKPOINT_DRYRUN_V1":
        raise M9FCanaryArchiveError("M9F_DRYRUN_SCHEMA_REQUIRED")
    if dryrun.get("status")!="DRYRUN_M3_BUILT_NOT_PUBLISHED" or dryrun.get("blockers"):
        raise M9FCanaryArchiveError("M9F_COMPLETE_DRYRUN_REQUIRED")
    if dryrun.get("m3_snapshot_published") is not False or dryrun.get("pointer_mutation") is not False:
        raise M9FCanaryArchiveError("M9F_DRYRUN_MUTATION_FORBIDDEN")
    if any(dryrun.get(k)!="NONE" for k in ("decision_authority","ready_effect","execution_effect")):
        raise M9FCanaryArchiveError("AUTHORITY_INVALID")
    snapshot=dryrun.get("dryrun_m3_snapshot")
    if not isinstance(snapshot,Mapping) or snapshot.get("schema")!=REACTION_SCHEMA:
        raise M9FCanaryArchiveError("M3_SNAPSHOT_REQUIRED")
    event_id=str(event_state.get("event_id") or "")
    state_id=str(event_state.get("event_state_id") or "")
    snapshot_id=str(snapshot.get("reaction_snapshot_id") or "")
    checkpoint=str(dryrun.get("checkpoint") or "")
    for string in (event_id,state_id,snapshot_id):
        if not _ALLOWED_ID.fullmatch(string):
            raise M9FCanaryArchiveError("UNSAFE_ARCHIVE_IDENTIFIER")
    if checkpoint not in MAX_CHECKPOINT_DELAY_SECONDS:
        raise M9FCanaryArchiveError("CHECKPOINT_INVALID")
    if any(snapshot.get(k)!=value for k,value in (
        ("event_id",event_id),("event_state_id",state_id),
        ("checkpoint",checkpoint),("reaction_snapshot_id",snapshot_id),
        ("baseline_id",event_state.get("baseline_id")))):
        raise M9FCanaryArchiveError("M2_M3_IDENTITY_MISMATCH")
    if str(dryrun.get("event_id"))!=event_id:
        raise M9FCanaryArchiveError("DRYRUN_EVENT_MISMATCH")
    when=_ts(snapshot.get("observed_at"))
    dryrun_at=_ts(dryrun.get("as_of_utc"))
    official_observed=_ts(event_state.get("observed_at"))
    scheduled=_ts(event_state.get("scheduled_at_utc"))
    if when!=dryrun_at or official_observed>when:
        raise M9FCanaryArchiveError("M2_M3_CAUSAL_TIME_INVALID")
    from .macro_reaction_snapshot_v1 import CHECKPOINT_OFFSETS_SECONDS
    from datetime import timedelta
    target=scheduled+timedelta(seconds=CHECKPOINT_OFFSETS_SECONDS[checkpoint])
    delay=(when-target).total_seconds()
    if not 0<=delay<=MAX_CHECKPOINT_DELAY_SECONDS[checkpoint]:
        raise M9FCanaryArchiveError("CHECKPOINT_OUTSIDE_WINDOW")
    if any(snapshot.get(k)!="NONE" for k in ("decision_authority","ready_effect","execution_effect")):
        raise M9FCanaryArchiveError("M3_AUTHORITY_INVALID")
    identity={
        "event_state_id":state_id,"checkpoint":checkpoint,
        "observed_at":when.isoformat(),
        "btc_price":(snapshot.get("btc") or {}).get("price"),
    }
    if snapshot_id!=_m3_hash("MRS-",identity):
        raise M9FCanaryArchiveError("M3_HASH_IDENTITY_INVALID")
    _verify_source_manifest(snapshot,at=when,checkpoint=checkpoint)
    payload=_canonical(snapshot)
    checksum=hashlib.sha256(payload).hexdigest()
    return {
        "schema":MODEL,
        "status":"VALIDATED_CANARY_WRITE_INTENT",
        "event_id":event_id,
        "event_state_id":state_id,
        "checkpoint":checkpoint,
        "reaction_snapshot_id":snapshot_id,
        "snapshot_sha256":checksum,
        "snapshot_content":dict(snapshot),
        "network_call_count":0,
        "canonical_pointer_mutation":False,
        "ready_effect":"NONE",
        "decision_authority":"NONE",
        "execution_effect":"NONE",
    }


def write_m9f_canary_archive(
    intent: Mapping[str,Any],
    *,
    canary_root: Path | str,
    allow_canary_write: bool = False,
) -> dict[str,Any]:
    """Explicit opt-in, idempotent, write-once into isolated research area."""
    if not allow_canary_write:
        raise M9FCanaryArchiveError("CANARY_WRITE_OPT_IN_REQUIRED")
    root=Path(canary_root)
    if (root.name!=_CANARY_DIRNAME or root.is_symlink()
            or "spot_v4_weekly_macro_context_v1" in root.resolve(strict=False).parts
            or "reaction_snapshots" in root.resolve(strict=False).parts):
        raise M9FCanaryArchiveError("NON_CANARY_OUTPUT_FORBIDDEN")
    if intent.get("schema")!=MODEL or intent.get("status")!="VALIDATED_CANARY_WRITE_INTENT":
        raise M9FCanaryArchiveError("VALIDATED_INTENT_REQUIRED")
    for field in ("event_id","event_state_id","reaction_snapshot_id"):
        if not _ALLOWED_ID.fullmatch(str(intent.get(field) or "")):
            raise M9FCanaryArchiveError("UNSAFE_ARCHIVE_IDENTIFIER")
    checkpoint=str(intent.get("checkpoint") or "")
    if checkpoint not in MAX_CHECKPOINT_DELAY_SECONDS:
        raise M9FCanaryArchiveError("CHECKPOINT_INVALID")
    payload=intent.get("snapshot_content")
    if not isinstance(payload,Mapping):
        raise M9FCanaryArchiveError("CANARY_PAYLOAD_REQUIRED")
    expected=str(intent.get("snapshot_sha256") or "")
    raw=_canonical(payload)
    if hashlib.sha256(raw).hexdigest()!=expected:
        raise M9FCanaryArchiveError("CANARY_CONTENT_TAMPERED")
    if payload.get("event_id")!=intent["event_id"] or payload.get("reaction_snapshot_id")!=intent["reaction_snapshot_id"] or payload.get("checkpoint")!=checkpoint:
        raise M9FCanaryArchiveError("CANARY_INTENT_IDENTITY_CHANGED")
    # Deliberately NO canonical latest.json pointer and no production path.
    path=root / intent["event_id"] / checkpoint / f"{intent['reaction_snapshot_id']}.json"
    if path.parent.is_symlink():
        raise M9FCanaryArchiveError("CANARY_PATH_SYMLINK_FORBIDDEN")
    path.parent.mkdir(parents=True,exist_ok=True)
    try:
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o644)
    except FileExistsError:
        if path.is_symlink():
            raise M9FCanaryArchiveError("CANARY_TARGET_SYMLINK_FORBIDDEN")
        if path.read_bytes()!=raw:
            raise M9FCanaryArchiveError("IMMUTABLE_CANARY_COLLISION")
        created=False
    else:
        with os.fdopen(fd,"wb") as handle:
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
        created=True
    return {
        "status":"CANARY_IMMUTABLE_WRITTEN" if created else "CANARY_IMMUTABLE_EXISTS_IDENTICAL",
        "created":created,
        "path":str(path),
        "snapshot_sha256":expected,
        "canonical_pointer_mutation":False,
        "m3_production_published":False,
    }



def audit_m9f_canary_archive(intent: Mapping[str, Any], *, canary_root: Path | str) -> dict[str, Any]:
    """Read-only recovery check. Never recreate missing or corrupt snapshots."""
    root=Path(canary_root)
    if (root.name!=_CANARY_DIRNAME or root.is_symlink()
            or "spot_v4_weekly_macro_context_v1" in root.resolve(strict=False).parts
            or "reaction_snapshots" in root.resolve(strict=False).parts):
        raise M9FCanaryArchiveError("NON_CANARY_OUTPUT_FORBIDDEN")
    if intent.get("schema")!=MODEL or intent.get("status")!="VALIDATED_CANARY_WRITE_INTENT":
        raise M9FCanaryArchiveError("VALIDATED_INTENT_REQUIRED")
    for f in ("event_id","reaction_snapshot_id"):
        if not _ALLOWED_ID.fullmatch(str(intent.get(f) or "")):
            raise M9FCanaryArchiveError("UNSAFE_ARCHIVE_IDENTIFIER")
    checkpoint=str(intent.get("checkpoint") or "")
    if checkpoint not in MAX_CHECKPOINT_DELAY_SECONDS:
        raise M9FCanaryArchiveError("CHECKPOINT_INVALID")
    path=root / intent["event_id"] / checkpoint / f"{intent['reaction_snapshot_id']}.json"
    status="ARCHIVE_MISSING"
    if path.is_symlink():
        status="ARCHIVE_TAMPERED"
    elif path.exists():
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        status="ARCHIVE_VALID" if digest==intent.get("snapshot_sha256") else "ARCHIVE_TAMPERED"
    return {
        "schema":MODEL,
        "status":status,
        "event_id":intent["event_id"],
        "checkpoint":checkpoint,
        "reaction_snapshot_id":intent["reaction_snapshot_id"],
        "canonical_pointer_mutation":False,
        "m3_production_published":False,
        "file_mutation":False,
    }