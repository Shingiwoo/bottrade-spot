"""G2.7 READ-ONLY independent BS owner latest.json FD reads, no Stage approval.

The native client cannot supply the protected latest.json rows. They come
from four existing UID979 BS producers, checked independently with dirfd.
This does NOT prove the native_htf 1H candle/original market broker origin
and grants no root authorization until that final source is independently
attested and reviewed. No new detector or trade paths.
"""
from __future__ import annotations
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import stat
from typing import Any,Mapping

BS_STATE=Path("/var/lib/bottrade-spot-s8/bs")
OWNER_MODELS={
    "opportunity":("spot_v4_unified_opportunity_v1","SPOT_V4_UNIFIED_OPPORTUNITY_V1","opportunities","evaluated_at"),
    "market_context":("spot_v4_unified_market_context_v1","SPOT_V4_UNIFIED_MARKET_CONTEXT_V1","contexts","observed_at"),
    "phase3":("spot_v4_unified_invalidation_research_v1","SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1","contexts","evaluated_at"),
    "generation":("spot_v4_unified_generation_requalification_v1","SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1","contexts","evaluated_at"),
}
MAX_PACKET=8_000_000


class RootSourceRejected(ValueError):
    """A protected canonical owner snapshot failed its source provenance."""


def _digest(row:Mapping[str,Any])->str:
    try:
        raw=json.dumps(row,sort_keys=True,separators=(",",":"),
                       allow_nan=False).encode("utf-8")
    except (TypeError,ValueError) as exc:
        raise RootSourceRejected("BAD_SOURCE_ROW_CANONICAL_JSON") from exc
    return hashlib.sha256(raw).hexdigest()


def _read_owner_file(
    state:Path,folder:str,*,owner_uid:int,
)->dict[str,Any]:
    """Trusted FD walk: static folder whitelist, UID979 directories and file."""
    if folder not in {entry[0] for entry in OWNER_MODELS.values()}:
        raise RootSourceRejected("UNKNOWN_CANONICAL_OWNER")
    if not state.is_absolute():
        raise RootSourceRejected("UNSAFE_CANONICAL_STATE_ROOT")
    fd=-1
    ffd=-1
    try:
        if state==BS_STATE and owner_uid==979:
            # Production cannot trust symlinks in any ancestor of /var/lib.
            # Root owns every component before the legacy BS owner dir.
            fd=os.open("/",os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
            for component in BS_STATE.parts[1:]:
                nxt=os.open(component,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd)
                os.close(fd)
                fd=nxt
                st=os.fstat(fd)
                uid=owner_uid if component==BS_STATE.parts[-1] else 0
                if (not stat.S_ISDIR(st.st_mode) or st.st_uid!=uid
                        or (st.st_mode&0o022)):
                    raise RootSourceRejected("CANONICAL_TRUSTED_PATH_PARENT_DRIFT")
        else:
            fd=os.open(state,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
        for part in (None,"research",folder):
            if part is not None:
                nxt=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd)
                os.close(fd)
                fd=nxt
            st=os.fstat(fd)
            if (not stat.S_ISDIR(st.st_mode) or st.st_uid!=owner_uid
                    or (st.st_mode&0o022)):
                raise RootSourceRejected("CANONICAL_OWNER_DIRECTORY_UNTRUSTED")
        ffd=os.open("latest.json",os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd)
        st=os.fstat(ffd)
        if (not stat.S_ISREG(st.st_mode) or st.st_uid!=owner_uid
                or (st.st_mode&0o777) not in (0o600,0o644)
                or st.st_nlink!=1 or st.st_size<2 or st.st_size>MAX_PACKET):
            raise RootSourceRejected("CANONICAL_OWNER_SNAPSHOT_UNTRUSTED")
        raw=os.read(ffd,MAX_PACKET+1)
        after=os.fstat(ffd)
        if (len(raw)!=st.st_size or after.st_dev!=st.st_dev
                or after.st_ino!=st.st_ino or after.st_size!=st.st_size
                or after.st_mtime_ns!=st.st_mtime_ns):
            raise RootSourceRejected("CANONICAL_OWNER_SNAPSHOT_RACED")
    except OSError as exc:
        raise RootSourceRejected("CANONICAL_OWNER_SOURCE_UNAVAILABLE") from exc
    finally:
        if ffd>=0:os.close(ffd)
        if fd>=0:os.close(fd)
    def no_dupes(pairs):
        row={}
        for key,val in pairs:
            if key in row:
                raise RootSourceRejected("CANONICAL_OWNER_DUPLICATE_KEY")
            row[key]=val
        return row
    def no_nan(_):
        raise RootSourceRejected("CANONICAL_OWNER_NONFINITE_NUMBER")
    try:
        pkt=json.loads(raw,object_pairs_hook=no_dupes,parse_constant=no_nan)
    except (UnicodeError,ValueError) as exc:
        if isinstance(exc,RootSourceRejected):
            raise
        raise RootSourceRejected("CANONICAL_OWNER_INVALID_JSON") from exc
    if not isinstance(pkt,dict):
        raise RootSourceRejected("CANONICAL_OWNER_INVALID_MODEL")
    return pkt


def inspect_protected_bs_sources(
    *,source_witness:Mapping[str,Any],
    checked_at:str,
    test_state_root:Path|None=None,
    test_owner_uid:int|None=None,
)->dict[str,Any]:
    """READ ONLY independent packet comparison; NEVER source/commit authority.

    Production MUST NOT call with test_state_root/test_owner_uid overrides.
    It also needs independently observed/native closed 1H HTF market data
    and Stage fact evidence before root issuer is allowed to grant anything.
    """
    if test_state_root is None:
        if os.geteuid()!=0:
            raise RootSourceRejected("CANONICAL_ROOT_SUPERVISOR_REQUIRED")
        state=BS_STATE
        uid=979
    else:
        state=test_state_root
        uid=test_owner_uid
        if type(uid) is not int or uid!=os.geteuid() or os.geteuid()==0:
            raise RootSourceRejected("CANONICAL_TEST_OWNER_NOT_ISOLATED")
    if not isinstance(source_witness,Mapping):
        raise RootSourceRejected("CANONICAL_WITNESS_NOT_MAPPING")
    hashes=source_witness.get("source_packet_sha256")
    if not isinstance(hashes,Mapping) or frozenset(hashes)!=frozenset({
        "opportunity","market_context","phase3","generation","native_htf","stage_fact",
    }):
        raise RootSourceRejected("CANONICAL_PACKET_HASH_SCHEMA_DRIFT")
    try:
        checked=datetime.fromisoformat(checked_at.replace("Z","+00:00"))
        if checked.tzinfo is None:raise ValueError("naive")
        checked=checked.astimezone(timezone.utc)
    except (AttributeError,ValueError,TypeError) as exc:
        raise RootSourceRejected("CANONICAL_CHECK_TIME_INVALID") from exc
    observed={}
    protected_market_as_of=None
    canonical_opportunity_id=None
    canonical_symbol=source_witness.get("symbol")
    if not isinstance(canonical_symbol,str) or not canonical_symbol:
        raise RootSourceRejected("CANONICAL_SYMBOL_MISSING")
    for key,(folder,model,rows_name,stamp_name) in OWNER_MODELS.items():
        packet=_read_owner_file(state,folder,owner_uid=uid)
        if packet.get("model")!=model or not isinstance(packet.get(rows_name),list):
            raise RootSourceRejected("CANONICAL_"+key.upper()+"_MODEL_DRIFT")
        stamp=packet.get(stamp_name)
        try:
            ts=datetime.fromisoformat(stamp.replace("Z","+00:00"))
            if ts.tzinfo is None:raise ValueError("naive")
            ts=ts.astimezone(timezone.utc)
        except (ValueError,TypeError,AttributeError) as exc:
            raise RootSourceRejected("CANONICAL_"+key.upper()+"_TIMESTAMP_INVALID") from exc
        if not (ts<=checked and 0<=(checked-ts).total_seconds()<=900):
            raise RootSourceRejected("CANONICAL_"+key.upper()+"_STALE_OR_FUTURE")
        matches=[r for r in packet[rows_name] if isinstance(r,Mapping)
                 and _digest(r)==hashes[key]
                 and r.get("symbol")==canonical_symbol]
        if len(matches)!=1:
            raise RootSourceRejected("CANONICAL_"+key.upper()+"_SNAPSHOT_NOT_UNIQUE")
        matched_id=matches[0].get("opportunity_id")
        if not isinstance(matched_id,str) or not matched_id:
            raise RootSourceRejected("CANONICAL_OPPORTUNITY_ID_MISSING")
        if canonical_opportunity_id is None:
            canonical_opportunity_id=matched_id
        elif matched_id!=canonical_opportunity_id:
            raise RootSourceRejected("CANONICAL_CROSS_OWNER_OPPORTUNITY_ID_DRIFT")
        observed[key]=hashes[key]
        if key=="market_context":
            # Never take the HTF reconstruction as_of from the untrusted
            # AF_UNIX request; it must come from the UID979 owner snapshot.
            market_asof=matches[0].get("market_data_as_of")
            try:
                market_time=datetime.fromisoformat(market_asof.replace("Z","+00:00"))
                if market_time.tzinfo is None:
                    raise ValueError("naive market as_of")
                market_time=market_time.astimezone(timezone.utc)
            except (AttributeError,ValueError,TypeError) as exc:
                raise RootSourceRejected("CANONICAL_MARKET_DATA_AS_OF_INVALID") from exc
            if (market_time>checked or
                    (checked-market_time).total_seconds()>900):
                raise RootSourceRejected("CANONICAL_MARKET_AS_OF_STALE_OR_FUTURE")
            protected_market_as_of=market_time.isoformat().replace("+00:00","Z")
    if protected_market_as_of is None:
        raise RootSourceRejected("CANONICAL_MARKET_DATA_AS_OF_MISSING")
    return {
        "status":"FOUR_PROTECTED_CANONICAL_OWNER_SNAPSHOTS_MATCH_ONLY",
        "protected_packets":tuple(sorted(observed)),
        "canonical_market_data_as_of":protected_market_as_of,
        "actual_1h_native_htf_authenticated":False,
        "stage_fact_independently_recomputed":False,
        "root_issuer_authorized":False,
        "native_append_authorized":False,
        "root_signature_authorized":False,
        "runtime_acceptance_authorized":False,
        "authority":"NONE","execution_effect":"NONE",
    }
