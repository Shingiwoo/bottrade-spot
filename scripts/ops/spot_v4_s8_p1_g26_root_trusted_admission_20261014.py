"""G2.6 root-only Stage V2 admission + independently anchored native source.

This is the actual privileged broker *precondition*, not a T23 synthetic
HMAC packet. Root must approve an exact run/source/transaction and keep a
separate source witness under UID0-owned private storage. The BS client's
JSON can never manufacture either decision.

The production wrapper is STRICT UID0 and ROOT FS paths; its only exposed
outcome is HOLD. It creates no root files, signer, service, socket or order.
An explicit test fixture permits owner-UID substitution for negative tests,
but production wrapper has NO caller-controlled uid/path overrides.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import stat
from typing import Any, Mapping

from scripts.ops.spot_v4_s8_p1_v2_t14_sole_writer_storage_gate_20261014 import (
    STORE_ROOT, ROOT_UID, _audit_private_store_fd,
)
from scripts.ops.spot_v4_s8_p1_v2_t15_broker_transaction_core_20261014 import (
    RUN,HEX40,HEX64,_time, BrokerTransactionRejected, transaction_id_for,
)

APPROVAL_PATH=Path("/etc/bottrade-spot-s8/APPROVED_STAGE_V2_ROOT_BROKER_V1.json")
SOURCE_FILE=".independent_stage_source_v1.json"
ROOT_KEY_FILE=".root_stage_hmac_key_v1"
MODEL="SPOT_V4_P1_G26_ROOT_ISSUED_ADMISSION_V1"
SOURCE_MODEL="SPOT_V4_P1_G26_EXTERNAL_STAGE_SOURCE_WITNESS_V1"
APPROVED_FIELDS=frozenset({
    "model","run_id","source_sha","reservation_sha256",
    "approved_transaction_id","native_receipt_id","expected_count",
    "expected_tail_receipt_id","expected_uid","expected_gid",
    "reserved_at","expires_at","checked_at","systemd_unit",
    "source_witness_sha256","authority","execution_effect",
})
SOURCE_FIELDS=frozenset({
    "model","run_id","source_sha","native_receipt_id",
    "symbol","source_close_time","evaluated_at",
    "source_packet_sha256","source_owner","source_interval",
    "external_verifier","authority","execution_effect",
})
MAX_FILE=16_384


class RootAuthorityRejected(ValueError):
    """Root-issued admission or independent source evidence is unavailable."""


def _canonical(value:Mapping[str,Any])->bytes:
    try:
        buf=json.dumps(value,sort_keys=True,separators=(",",":"),
                       ensure_ascii=True,allow_nan=False).encode("ascii")
    except (UnicodeError,TypeError,ValueError) as exc:
        raise RootAuthorityRejected("ROOT_ADMISSION_NONCANONICAL_JSON") from exc
    if len(buf)>MAX_FILE:
        raise RootAuthorityRejected("ROOT_ADMISSION_JSON_TOO_LARGE")
    return buf


def _no_dupes(pairs):
    out={}
    for k,v in pairs:
        if k in out:
            raise RootAuthorityRejected("ROOT_AUTHORITY_DUPLICATE_JSON_KEY")
        out[k]=v
    return out


def _no_nan(_value):
    raise RootAuthorityRejected("ROOT_AUTHORITY_NONFINITE_NUMBER")


def _trusted_json_fd(dirfd:int,name:str,*,owner_uid:int)->dict[str,Any]:
    if (not isinstance(name,str) or len(name)>80 or
        "/" in name or name in ("",".","..")):
        raise RootAuthorityRejected("ROOT_AUTHORITY_UNSAFE_FILE_NAME")
    fd=-1
    try:
        fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=dirfd)
        st=os.fstat(fd)
        ds=os.fstat(dirfd)
        if (not stat.S_ISREG(st.st_mode) or st.st_uid!=owner_uid
                or (st.st_mode&0o777)!=0o600 or st.st_nlink!=1
                or st.st_dev!=ds.st_dev or st.st_size<2 or st.st_size>MAX_FILE):
            raise RootAuthorityRejected("ROOT_AUTHORITY_FILE_NOT_PRIVATE")
        raw=os.read(fd,MAX_FILE+1)
        if len(raw)!=st.st_size or len(raw)>MAX_FILE:
            raise RootAuthorityRejected("ROOT_AUTHORITY_FILE_CHANGED")
        after=os.fstat(fd)
        if (after.st_size!=st.st_size or after.st_mtime_ns!=st.st_mtime_ns
                or after.st_ino!=st.st_ino):
            raise RootAuthorityRejected("ROOT_AUTHORITY_FILE_RACED")
    except OSError as exc:
        raise RootAuthorityRejected("ROOT_AUTHORITY_FILE_UNAVAILABLE") from exc
    finally:
        if fd>=0:os.close(fd)
    try:
        obj=json.loads(raw,object_pairs_hook=_no_dupes,parse_constant=_no_nan)
        if not isinstance(obj,dict):
            raise ValueError("not object")
        _canonical(obj)
    except (UnicodeError,ValueError,TypeError) as exc:
        if isinstance(exc,RootAuthorityRejected):
            raise
        raise RootAuthorityRejected("ROOT_AUTHORITY_BAD_JSON") from exc
    return obj


def _root_path_dir(path:Path,*,expected_uid:int,private:bool)->int:
    """Open every component relative to pinned root fd, no symlinks."""
    if not path.is_absolute():
        raise RootAuthorityRejected("ROOT_AUTHORITY_PATH_NOT_ABSOLUTE")
    fd=os.open("/",os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        for part in path.parts[1:]:
            if not part or part in (".",".."):
                raise RootAuthorityRejected("ROOT_AUTHORITY_BAD_PATH")
            nxt=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|
                        os.O_CLOEXEC,dir_fd=fd)
            os.close(fd)
            fd=nxt
            st=os.fstat(fd)
            if (not stat.S_ISDIR(st.st_mode) or st.st_uid!=expected_uid
                or st.st_mode&0o022):
                raise RootAuthorityRejected("ROOT_AUTHORITY_UNTRUSTED_PARENT")
        if private and (os.fstat(fd).st_mode&0o777)!=0o700:
            raise RootAuthorityRejected("ROOT_AUTHORITY_PRIVATE_DIRECTORY_REQUIRED")
        return fd
    except BaseException:
        os.close(fd)
        raise


def _trusted_run_and_candle(
    *,admission:Mapping[str,Any],
    witness:Mapping[str,Any],
    request:Mapping[str,Any],
) -> dict[str,Any]:
    """Pure exact join of ROOT issuance, ROOT independent source, BS request.

    A root-owned file does NOT itself prove its content came from Binance;
    external_verifier must be independently implemented and reviewed first.
    """
    if (not isinstance(admission,Mapping)
            or frozenset(admission)!=APPROVED_FIELDS
            or admission["model"]!=MODEL
            or admission["authority"]!="WATCH_ONLY"
            or admission["execution_effect"]!="NONE"
            or type(admission["expected_uid"]) is not int
            or admission["expected_uid"]!=979
            or type(admission["expected_gid"]) is not int
            or admission["expected_gid"]!=973):
        raise RootAuthorityRejected("ROOT_ISSUED_ADMISSION_INVALID")
    if (not isinstance(witness,Mapping)
            or frozenset(witness)!=SOURCE_FIELDS
            or witness["model"]!=SOURCE_MODEL
            or witness["authority"]!="WATCH_ONLY"
            or witness["execution_effect"]!="NONE"
            or witness["external_verifier"]!="INDEPENDENT_SOURCE_GATE_REQUIRED"
            or witness["source_interval"]!="1h"
            or not isinstance(witness["symbol"],str)
            or not re.fullmatch(r"[A-Z0-9]{3,20}",witness["symbol"])):
        raise RootAuthorityRejected("ROOT_INDEPENDENT_SOURCE_UNAPPROVED")
    if not isinstance(request,Mapping) or not isinstance(request.get("native_receipt"),dict):
        raise RootAuthorityRejected("ROOT_CANDIDATE_RECEIPT_MISSING")
    r=request["native_receipt"]
    run=admission["run_id"]
    source=admission["source_sha"]
    token=admission["reservation_sha256"]
    if (not isinstance(run,str) or not RUN.fullmatch(run)
            or not isinstance(source,str) or not HEX40.fullmatch(source)
            or not isinstance(token,str) or not HEX64.fullmatch(token)
            or not isinstance(admission["approved_transaction_id"],str)
            or not HEX64.fullmatch(admission["approved_transaction_id"])):
        raise RootAuthorityRejected("ROOT_ISSUED_SCOPE_BAD")
    expected_unit="spot-p1-stage-v2-"+run.lower()+".service"
    if admission["systemd_unit"]!=expected_unit:
        raise RootAuthorityRejected("ROOT_ISSUED_UNIT_WRONG")
    if (request.get("run_id")!=run or request.get("source_sha")!=source
            or request.get("reservation_sha256")!=token
            or request.get("transaction_id")!=admission["approved_transaction_id"]
            or request.get("transaction_id")!=transaction_id_for({
                k:v for k,v in request.items() if k!="transaction_id"
            })
            or r.get("receipt_id")!=admission["native_receipt_id"]
            or type(admission["expected_count"]) is not int
            or request.get("expected_count")!=admission["expected_count"]
            or request.get("expected_tail_receipt_id")!=admission["expected_tail_receipt_id"]):
        raise RootAuthorityRejected("ROOT_APPROVED_TRANSACTION_NOT_EXACT")
    if (not isinstance(admission["source_witness_sha256"],str)
            or not HEX64.fullmatch(admission["source_witness_sha256"])
            or hashlib.sha256(_canonical(witness)).hexdigest()!=admission["source_witness_sha256"]):
        raise RootAuthorityRejected("ROOT_INDEPENDENT_WITNESS_DIGEST_MISMATCH")
    if (witness["run_id"]!=run or witness["source_sha"]!=source
            or witness["native_receipt_id"]!=r["receipt_id"]
            or witness["symbol"]!=r.get("symbol")
            or witness["evaluated_at"]!=r.get("evaluated_at")
            or witness["source_close_time"]!=r.get("source_close_time")
            or witness["source_packet_sha256"]!=r.get("source_packet_sha256")):
        raise RootAuthorityRejected("ROOT_INDEPENDENT_SOURCE_DRIFT")
    try:
        reserved=_time(admission["reserved_at"])
        expires=_time(admission["expires_at"])
        checked=_time(admission["checked_at"])
        evaluated=_time(witness["evaluated_at"])
        closed=_time(witness["source_close_time"])
    except (BrokerTransactionRejected,TypeError,ValueError) as exc:
        raise RootAuthorityRejected("ROOT_SOURCE_TIMESTAMP_INVALID") from exc
    if not (reserved<=evaluated<=checked<=expires
            and (expires-reserved).total_seconds()<=1200
            and closed<=evaluated):
        raise RootAuthorityRejected("ROOT_SOURCE_TIME_NOT_CAUSAL")
    return {
        "status":"ROOT_ISSUED_EXACT_REQUEST_AND_SOURCE_SIDECAR_MATCHED_ONLY",
        "run_id":run,"source_sha":source,"reservation_sha256":token,
        "checked_at":admission["checked_at"],
        "uid":979,"gid":973,"unit":expected_unit,
        "trusted_source_authenticated":False,
        "root_signature_issued":False,
        "runtime_acceptance_authorized":False,
        "decision_authority":"NONE","execution_effect":"NONE",
    }


def require_root_approved_source_preflight() -> dict[str,Any]:
    """Production fixed-path READ-ONLY gate; no mutation, no caller overrides.

    Even full approval and matching root sidecar would require a separately
    reviewed independent source verifier before native commit authorization.
    """
    if os.geteuid()!=ROOT_UID:
        raise RootAuthorityRejected("G26_ROOT_REQUIRED")
    storefd=-1
    appfd=-1
    try:
        appfd=_root_path_dir(APPROVAL_PATH.parent,expected_uid=ROOT_UID,private=False)
        storefd=_root_path_dir(STORE_ROOT,expected_uid=ROOT_UID,private=True)
        _audit_private_store_fd(storefd,expected_uid=ROOT_UID)
        approval=_trusted_json_fd(appfd,APPROVAL_PATH.name,owner_uid=ROOT_UID)
        witness=_trusted_json_fd(storefd,SOURCE_FILE,owner_uid=ROOT_UID)
        # NEVER serialize secret or sourced payload to callers.
        if frozenset(approval)!=APPROVED_FIELDS or frozenset(witness)!=SOURCE_FIELDS:
            raise RootAuthorityRejected("ROOT_FILES_SCHEMA_MISMATCH")
        # Expired root context must never be revived by a historically
        # consistent owner snapshot. Trusted UTC wall clock, NOT client time.
        try:
            now=datetime.now(timezone.utc)
            reserved=_time(approval["reserved_at"])
            checked=_time(approval["checked_at"])
            expires=_time(approval["expires_at"])
        except (KeyError,BrokerTransactionRejected,TypeError) as exc:
            raise RootAuthorityRejected("ROOT_APPROVAL_TIME_INVALID") from exc
        if (not reserved<=checked<=now<=expires
                or not 0<(expires-reserved).total_seconds()<=1200
                or (now-checked).total_seconds()>300):
            raise RootAuthorityRejected("ROOT_APPROVAL_EXPIRED_OR_STALE")
        # Actual independent read of the EXISTING four UID979 BS owner
        # snapshots, not of the packet fields the socket client asserted.
        # This is necessary evidence only. The HTF 1H and Stage Fact
        # independently signed origin STILL DO NOT EXIST and block append.
        from scripts.ops.spot_v4_s8_p1_g27_canonical_owner_source_read_20261014 import (
            inspect_protected_bs_sources,
        )
        owner_evidence=inspect_protected_bs_sources(
            source_witness=witness,checked_at=approval["checked_at"],
        )
        if (not owner_evidence["protected_packets"]
                or owner_evidence["actual_1h_native_htf_authenticated"]
                or owner_evidence["runtime_acceptance_authorized"]):
            raise RootAuthorityRejected("ROOT_SOURCE_POLICY_DRIFT")
        return {
            "status":"HOLD_INDEPENDENT_HTF_AND_STAGE_FACT_ORIGIN_MISSING",
            "root_owned_store_seen":True,
            "root_owned_approval_seen":True,
            "root_source_sidecar_seen":True,
            "four_existing_bs_owner_snapshots_checked":True,
            "independent_htf_1h_authentication":False,
            "root_only_writer_authorized":False,
            "native_append_authorized":False,
            "root_signer_authorized":False,
            "runtime_acceptance_authorized":False,
            "execution_effect":"NONE",
        }
    except OSError as exc:
        raise RootAuthorityRejected("ROOT_AUTHORITY_PATH_UNAVAILABLE") from exc
    finally:
        if storefd>=0:os.close(storefd)
        if appfd>=0:os.close(appfd)
