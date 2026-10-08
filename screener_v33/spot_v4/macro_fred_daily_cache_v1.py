from __future__ import annotations

"""Isolated once-daily FRED historical macro cache, no macro/trading mutation.

No integration with production BS, M1/M7 pointers, M3 reaction, or execution.
"""
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Callable, Mapping
import fcntl
import hashlib
import json
import os
import tempfile

from .macro_fred_daily_history_v1 import (
    SCHEMA as FRED_SCHEMA, SERIES, fetch_fred_public_daily,
    to_weekly_historical_source_records,
)

SCHEMA = "SPOT_V4_MACRO_FRED_DAILY_CACHE_V1"
DIRECTORY = "spot_v4_fred_daily_history_v1"
AUTHORITY = {"decision_authority":"NONE","ready_effect":"NONE","execution_effect":"NONE"}


class FredDailyCacheError(ValueError):
    pass


def _json_bytes(obj: Mapping[str, Any]) -> bytes:
    return (json.dumps(obj, sort_keys=True, ensure_ascii=False,
                       separators=(",", ":"), allow_nan=False)+"\n").encode("utf-8")


def _validate(packet: Mapping[str,Any]) -> None:
    if not isinstance(packet,Mapping) or packet.get("schema")!=FRED_SCHEMA:
        raise FredDailyCacheError("FRED_SOURCE_SCHEMA_INVALID")
    if packet.get("status")!="DAILY_HISTORY_READY" or packet.get("missing_or_invalid"):
        raise FredDailyCacheError("FRED_DAILY_INCOMPLETE")
    if packet.get("m9f_reaction_eligible") is not False or packet.get("dxy_inferred_from_trade_weighted_index") is not False:
        raise FredDailyCacheError("FRED_M9F_OR_DXY_MISCLASSIFIED")
    rows=packet.get("series")
    if not isinstance(rows,Mapping) or set(rows)!=set(SERIES):
        raise FredDailyCacheError("FRED_SERIES_EXACT_FOUR_REQUIRED")
    for sid,entry in rows.items():
        if (not isinstance(entry,Mapping) or entry.get("series_id")!=sid
                or entry.get("status")!="DAILY_AVAILABLE"
                or entry.get("frequency")!="DAILY" or entry.get("intraday_eligible") is not False
                or entry.get("m9f_reaction_eligible") is not False
                or entry.get("source_id")!="FRED:"+sid
                or not entry.get("retrieved_at_utc") or not entry.get("observation_date")):
            raise FredDailyCacheError("FRED_SOURCE_INCOMPLETE:"+sid)
    if packet.get("decision_authority")!="NONE" or packet.get("execution_effect")!="NONE":
        raise FredDailyCacheError("SOURCE_AUTHORITY_INVALID")


def prepare_fred_daily_cache_snapshot(packet: Mapping[str,Any]) -> dict[str,Any]:
    """Build M9B history as evidence-only, never overwrite macro weekly packet."""
    _validate(packet)
    history=to_weekly_historical_source_records(packet)
    if set(history)!=set(SERIES):
        raise FredDailyCacheError("M9B_HISTORICAL_PROJECTION_INCOMPLETE")
    archive={
        "schema":SCHEMA,
        "as_of_utc":packet["as_of_utc"],
        "status":"VALIDATED_DAILY_CACHE",
        "fred_daily":dict(packet),
        "m9b_historical_macro_series":history,
        "series_ids":sorted(SERIES),
        "m9f_reaction_eligible":False,
        "dxy_proxy_for_intraday":False,
        "baseline_mutation":False,
        "revision_mutation":False,
        "weekly_source_packet_published":False,
        **AUTHORITY,
    }
    return archive


def _require_cache_dir(path: Path) -> None:
    if path.name!=DIRECTORY or path.is_symlink():
        raise FredDailyCacheError("ISOLATED_CACHE_ROOT_REQUIRED")
    if "spot_v4_weekly_macro_context_v1" in path.resolve(strict=False).parts:
        raise FredDailyCacheError("CANONICAL_MACRO_ROOT_FORBIDDEN")


def _atomic_write(path: Path, payload: bytes, *, immutable:bool) -> str:
    """Stage within same dir, atomically link immutable snapshot or replace cache pointer."""
    parent=path.parent
    if parent.is_symlink():
        raise FredDailyCacheError("CACHE_DIR_SYMLINK_FORBIDDEN")
    parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink():
        raise FredDailyCacheError("CACHE_FILE_SYMLINK_FORBIDDEN")
    fd,tmp=tempfile.mkstemp(prefix=".tmp-fred-", dir=str(parent))
    try:
        with os.fdopen(fd,"wb") as out:
            os.fchmod(out.fileno(),0o600)
            out.write(payload)
            out.flush()
            os.fsync(out.fileno())
        if immutable:
            try:
                os.link(tmp,path,follow_symlinks=False)
                status="CREATED"
            except FileExistsError:
                if path.is_symlink() or path.read_bytes()!=payload:
                    raise FredDailyCacheError("IMMUTABLE_FRED_CACHE_COLLISION")
                status="IDENTICAL_ALREADY_EXISTS"
        else:
            os.replace(tmp,path)
            status="UPDATED"
        dirfd=os.open(parent,os.O_RDONLY)
        try:
            os.fsync(dirfd)
        finally:
            os.close(dirfd)
        return status
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def write_fred_daily_cache_snapshot(
    snapshot:Mapping[str,Any],
    *,
    root:Path|str,
    enable_cache_write:bool=False,
) -> dict[str,Any]:
    if not enable_cache_write:
        raise FredDailyCacheError("EXPLICIT_CACHE_WRITE_OPT_IN_REQUIRED")
    base=Path(root)
    _require_cache_dir(base)
    if snapshot.get("schema")!=SCHEMA or snapshot.get("status")!="VALIDATED_DAILY_CACHE":
        raise FredDailyCacheError("VALIDATED_SNAPSHOT_REQUIRED")
    if set(snapshot.get("series_ids") or [])!=set(SERIES) or snapshot.get("weekly_source_packet_published") is not False:
        raise FredDailyCacheError("CACHE_SCOPE_INVALID")
    content=_json_bytes(snapshot)
    content_hash=hashlib.sha256(content).hexdigest()
    asof=datetime.fromisoformat(str(snapshot["as_of_utc"]).replace("Z","+00:00"))
    if asof.utcoffset() is None:
        raise FredDailyCacheError("UTC_TIMESTAMP_REQUIRED")
    day=asof.astimezone(UTC).date().isoformat()
    # No canonical latest macro pointer: these are separate FRED cache files.
    target=base/"snapshots"/day/(content_hash+".json")
    target_status=_atomic_write(target,content,immutable=True)
    pointer={
        "schema":"SPOT_V4_MACRO_FRED_DAILY_CACHE_POINTER_V1",
        "snapshot_sha256":content_hash,
        "snapshot_path":str(target.relative_to(base)),
        "status":"DAILY_CACHE_AVAILABLE",
        "source_count":4,
        "as_of_utc":snapshot["as_of_utc"],
        "m9f_reaction_eligible":False,
        "canonical_macro_pointer_mutation":False,
    }
    # Do not rewrite latest when byte-identical cache still active.
    latest=base/"latest.json"
    raw=_json_bytes(pointer)
    latest_status="IDENTICAL_ALREADY_EXISTS" if latest.exists() and not latest.is_symlink() and latest.read_bytes()==raw else _atomic_write(latest,raw,immutable=False)
    return {
        "schema":SCHEMA,"status":"CACHE_UPDATED",
        "snapshot_status":target_status,
        "latest_status":latest_status,
        "snapshot_sha256":content_hash,
        "series_count":4,
        "m9f_reaction_eligible":False,
        "canonical_macro_pointer_mutation":False,
        "baseline_mutation":False,"revision_mutation":False,
        "ready_paper_telegram_be_live_mutation":False,
        **AUTHORITY,
    }


def audit_fred_daily_cache(*,root:Path|str) -> dict[str,Any]:
    """Read-only recovery and hash verification; no backfill on corruption."""
    base=Path(root)
    _require_cache_dir(base)
    latest=base/"latest.json"
    if not latest.is_file() or latest.is_symlink():
        return {"status":"CACHE_POINTER_MISSING"}
    try:
        pointer=json.loads(latest.read_text())
        if pointer.get("schema")!="SPOT_V4_MACRO_FRED_DAILY_CACHE_POINTER_V1":
            raise FredDailyCacheError("CACHE_POINTER_SCHEMA_INVALID")
        relative=Path(str(pointer["snapshot_path"]))
        if relative.is_absolute() or ".." in relative.parts or len(relative.parts)!=3 or relative.parts[0]!="snapshots":
            raise FredDailyCacheError("CACHE_POINTER_PATH_INVALID")
        path=base/relative
        if path.is_symlink():
            raise FredDailyCacheError("CACHE_SNAPSHOT_SYMLINK_FORBIDDEN")
        payload=path.read_bytes()
        digest=hashlib.sha256(payload).hexdigest()
        if digest!=pointer["snapshot_sha256"]:
            raise FredDailyCacheError("CACHE_SNAPSHOT_HASH_MISMATCH")
        row=json.loads(payload)
        if row.get("schema")!=SCHEMA or row.get("status")!="VALIDATED_DAILY_CACHE":
            raise FredDailyCacheError("CACHE_SNAPSHOT_SCHEMA_INVALID")
    except (OSError,ValueError,KeyError,TypeError) as exc:
        return {"status":"CACHE_TAMPERED_OR_INCOMPLETE","reason":type(exc).__name__}
    return {
        "status":"CACHE_VALID","snapshot_sha256":digest,
        "series_count":4,"as_of_utc":row["as_of_utc"],
        "m9f_reaction_eligible":False,"canonical_macro_pointer_mutation":False,
    }


def run_fred_daily_refresh(
    *,
    root:Path|str,
    secret_path:Path|str,
    now:datetime,
    fetcher:Callable[...,Mapping[str,Any]]=fetch_fred_public_daily,
    read_secret:Callable[[Path],str|None]|None=None,
    enable_write:bool=False,
) -> dict[str,Any]:
    """Zero-network when write not approved; 4 reads max per requested run."""
    if not enable_write:
        return {"status":"DRY_RUN_NO_FETCH_NO_WRITE","network_call_count":0}
    base=Path(root)
    _require_cache_dir(base)
    from .macro_fred_daily_history_v1 import _is_key_valid
    if read_secret is None:
        from .macro_fred_daily_secret_v1 import read_root_secret
        read_secret=read_root_secret
    key=read_secret(Path(secret_path))
    if not _is_key_valid(key):
        return {"status":"WAIT_CREDENTIAL","network_call_count":0}
    base.mkdir(parents=True,exist_ok=True)
    lock=base/".refresh.lock"
    if lock.is_symlink():
        raise FredDailyCacheError("LOCK_SYMLINK_FORBIDDEN")
    fd=os.open(lock,os.O_RDWR|os.O_CREAT,0o600)
    try:
        try:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            return {"status":"ALREADY_RUNNING","network_call_count":0}
        packet=fetcher(api_key=key,as_of=now)
        if packet.get("status")!="DAILY_HISTORY_READY":
            return {"status":"WAIT_SOURCE","network_call_count":packet.get("network_call_count",0),
                    "missing_or_invalid":list(packet.get("missing_or_invalid") or [])}
        snap=prepare_fred_daily_cache_snapshot(packet)
        result=write_fred_daily_cache_snapshot(snap,root=base,enable_cache_write=True)
        result["network_call_count"]=packet.get("network_call_count",4)
        return result
    finally:
        os.close(fd)



def load_fred_m9b_historical_records(
    *,
    root:Path|str,
    as_of:datetime,
    max_cache_age_hours:int=48,
) -> dict[str,Any]:
    """Read cache safely for weekly M9B historical_macro_series, not live yields.

    As-of must be later than the actual FRED retrieval, and M9B may consume
    only validated source *history*, never promote these to live DXY/M9F.
    """
    _require_cache_dir(Path(root))
    if not isinstance(as_of,datetime) or as_of.utcoffset() is None:
        raise FredDailyCacheError("M9B_AS_OF_TIMEZONE_REQUIRED")
    audited=audit_fred_daily_cache(root=root)
    if audited["status"]!="CACHE_VALID":
        return {"status":"WAIT_FRED_CACHE","reason":audited["status"],
                "historical_macro_series":{},"m9f_reaction_eligible":False}
    base=Path(root)
    pointer=json.loads((base/"latest.json").read_text())
    item=json.loads((base/str(pointer["snapshot_path"])).read_text())
    source_time=datetime.fromisoformat(str(item["as_of_utc"]).replace("Z","+00:00"))
    age=(as_of.astimezone(UTC)-source_time.astimezone(UTC)).total_seconds()
    if age<0 or age>max_cache_age_hours*3600:
        return {"status":"WAIT_FRED_CACHE","reason":"FRED_CACHE_STALE_OR_FUTURE",
                "historical_macro_series":{},"m9f_reaction_eligible":False}
    _validate(item["fred_daily"])
    records=to_weekly_historical_source_records(item["fred_daily"])
    if set(records)!=set(SERIES):
        raise FredDailyCacheError("M9B_HISTORICAL_PROJECTION_INCOMPLETE")
    return {"status":"M9B_HISTORICAL_RECORDS_AVAILABLE",
            "historical_macro_series":records,
            "source_snapshot_sha256":pointer["snapshot_sha256"],
            "source_as_of_utc":item["as_of_utc"],
            "m9f_reaction_eligible":False,
            "dxy_proxy":False,
            "baseline_mutation":False,"revision_mutation":False,
            **AUTHORITY}