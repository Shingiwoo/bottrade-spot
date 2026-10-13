#!/usr/bin/env python3
"""P1.1 Stage V2: NEW one-shot BS-only natural acceptance (REVIEW ONLY).

NEVER use the consumed Phase78 once operator. No broker start/stop, no
systemd drop-in/pointer mutations, no PAPER/Telegram/BE/LIVE. Requires a
separately reviewed exact merged SHA, inert immutable staging, root
approval marker, preexisting trusted active public-market UDS broker and
exclusive root-private run token. No actions occur by importing this.
"""
from __future__ import annotations
from datetime import datetime, timezone
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

RELEASES=Path("/opt/bottrade-spot/releases")
STATE=Path("/var/lib/bottrade-spot-s8/bs")
RECEIPTS=Path("/var/lib/bottrade-spot-s8/ops-private/p1-stage-v2-natural")
SOCKET=Path("/run/bottrade-spot-public-market/bs/market.sock")
PAPER_MARKER=Path("/etc/bottrade-spot-s8/APPROVED_FOR_PAPER_CUTOVER")
MARKET_UNIT="spot-s8-public-market-bs.service"
TRUSTED_MARKET_BROKER_SHA="3b433d6758c152d1a01166e0ae2fd08971e51303"
TIMERS=(
    "spot-v4-unified-bs-v1.timer",
    "spot-v4-canonical-signal-dev-paper-v1.timer",
    "spot-v4-storage-housekeeping.timer",
)
DENIED_UNITS=(
    "spot-s8-unified-bs-paper.service",
    "spot-s8-signal-dev-paper.service",
    "spot-s8-public-market-paper.service",
    "spot-s8-telegram-notifier.service",
)
STAGE_V2="research/spot_v4_unified_opportunity_v1/stage_episode_continuity_v2.jsonl"
# Scope: a separately approved market broker MUST already be active. No
# root action in this operator enables it or alters existing unit pointers.
PARENT_BUDGET_SECONDS=1080
OUTER_WAIT_SECONDS=1140
SOURCE_MODELS={
    "spot_v4_unified_opportunity_v1": "SPOT_V4_UNIFIED_OPPORTUNITY_V1",
    "spot_v4_unified_market_context_v1": "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
    "spot_v4_unified_invalidation_research_v1": "SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1",
    "spot_v4_unified_generation_requalification_v1": "SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1",
}

def _trusted_dir(p:Path, uid:int, mode:int|None=None)->None:
    s=p.lstat()
    if (p.is_symlink() or not stat.S_ISDIR(s.st_mode)
            or s.st_uid!=uid or s.st_mode&0o022
            or (mode is not None and stat.S_IMODE(s.st_mode)!=mode)):
        raise RuntimeError("UNTRUSTED_DIR")

def _trusted_file(p:Path, uid:int)->None:
    s=p.lstat()
    if (p.is_symlink() or not stat.S_ISREG(s.st_mode)
            or s.st_uid!=uid or s.st_mode&0o022 or s.st_nlink!=1
            or s.st_size>8_000_000):
        raise RuntimeError("UNTRUSTED_FILE")

def _read_bs_owned_blob(
    path:Path, *, allow_missing:bool=False, owner_uid:int=979,
)->bytes|None:
    """Read one protected BS packet using verified directory/file descriptors.

    Never inspect a path and then re-open it by name. Starting at the
    existing protected BS root, traverse every child via dir_fd +
    O_DIRECTORY|O_NOFOLLOW. fstat and read the SAME final O_NOFOLLOW fd.
    Missing history is allowed only when its final file is absent, never
    when an ancestor is untrusted, absent or replaced with a symlink.
    """
    try:
        relative=path.relative_to(STATE)
    except ValueError as exc:
        raise RuntimeError("BS_SOURCE_OUTSIDE_STATE_ROOT") from exc
    parts=relative.parts
    if (len(parts)!=3 or parts[0]!="research" or
            any(x in ("", ".", "..") for x in parts)):
        raise RuntimeError("BS_SOURCE_UNEXPECTED_PATH")
    folder,filename=parts[1],parts[2]
    if filename not in ("latest.json", "stage_episode_continuity_v2.jsonl"):
        raise RuntimeError("BS_SOURCE_FILENAME_UNEXPECTED")
    if filename=="stage_episode_continuity_v2.jsonl" and folder!="spot_v4_unified_opportunity_v1":
        raise RuntimeError("BS_STAGE_OWNER_MISMATCH")
    flags=os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW
    dflags=flags|os.O_DIRECTORY
    dfd=os.open(STATE,dflags)
    try:
        for component in (None,"research",folder):
            if component is not None:
                next_fd=os.open(component,dflags,dir_fd=dfd)
                os.close(dfd)
                dfd=next_fd
            st=os.fstat(dfd)
            if (not stat.S_ISDIR(st.st_mode) or st.st_uid!=owner_uid
                    or st.st_mode&0o022):
                raise RuntimeError("BS_STATE_DIRECTORY_UNTRUSTED")
        try:
            fd=os.open(filename,flags,dir_fd=dfd)
        except FileNotFoundError:
            if allow_missing:
                return None
            raise
        try:
            st=os.fstat(fd)
            # Canonical producer latest.json files are published as 0644
            # below BS state directories owned by UID979 and not traversable
            # by other users. The private append-only V2 ledger stays 0600.
            required_modes=(0o600,) if filename!="latest.json" else (0o600,0o644)
            if (not stat.S_ISREG(st.st_mode) or st.st_uid!=owner_uid
                    or stat.S_IMODE(st.st_mode) not in required_modes
                    or st.st_nlink!=1 or st.st_size>8_000_000):
                raise RuntimeError("BS_SOURCE_FILE_UNTRUSTED")
            raw=os.read(fd,8_000_001)
            final=os.fstat(fd)
            if (len(raw)>8_000_000 or st.st_size!=len(raw)
                    or st.st_ino!=final.st_ino or st.st_dev!=final.st_dev
                    or final.st_size!=st.st_size or final.st_mtime_ns!=st.st_mtime_ns):
                raise RuntimeError("BS_SOURCE_CHANGED_DURING_READ")
            return raw
        finally:
            os.close(fd)
    finally:
        os.close(dfd)


def _unit(name:str)->dict[str,str]:
    p=subprocess.run(["systemctl","show",name,"--no-pager","-p",
       "LoadState,ActiveState,UnitFileState,ExecStart,WorkingDirectory,User,Group,"
       "PrivateNetwork,RestrictAddressFamilies,IPAddressDeny,NoNewPrivileges"],
       capture_output=True,text=True,timeout=12,check=True)
    return dict(line.split("=",1) for line in p.stdout.splitlines() if "=" in line)

def _source_ready(now:datetime)->None:
    _trusted_dir(STATE,979)
    for folder,model in SOURCE_MODELS.items():
        root=STATE/"research"/folder
        packet=json.loads(_read_bs_owned_blob(root/"latest.json"))
        if packet.get("model")!=model:
            raise RuntimeError("SOURCE_MODEL_DRIFT")
        # Market Context producer uses top-level observed_at, unlike
        # Opportunity/Invalidation/Generation which publish evaluated_at.
        freshness_key=("observed_at" if folder==
                       "spot_v4_unified_market_context_v1" else "evaluated_at")
        stamp=datetime.fromisoformat(str(packet.get(freshness_key,"")).replace("Z","+00:00"))
        if (stamp.tzinfo is None or stamp>now
                or (now-stamp).total_seconds()>900):
            raise RuntimeError("SOURCE_STALE_OR_FUTURE")

def _v2_rows(p:Path)->list[dict]:
    content=_read_bs_owned_blob(p,allow_missing=True)
    if content is None:
        return []
    if content and not content.endswith(b"\n"):
        raise RuntimeError("V2_TORN_HISTORY")
    rows=[json.loads(x) for x in content.splitlines()]
    from screener_v33.spot_v4.stage_episode_continuity_v2 import _digest
    from screener_v33.spot_v4.stage_episode_owner_ledger_v2 import _check_v2_chain
    for row in rows:
        if row.get("receipt_id") != _digest({
                k: v for k, v in row.items() if k != "receipt_id"}):
            raise RuntimeError("V2_OWNER_RECEIPT_DIGEST_MISMATCH")
    _check_v2_chain(rows)
    for row in rows:
        if (row.get("model")!="SPOT_V4_STAGE_PROVENANCE_RECEIPT_V2"
                or row.get("decision_authority")!="NONE"
                or any(row.get(k) is not False for k in (
                    "ready_mutation","paper_mutation","be_mutation",
                    "telegram_mutation","live_order_change"))):
            raise RuntimeError("V2_AUTHORITY_INVALID")
    return rows

def preflight(sha:str, op_sha256:str, run_id:str)->dict:
    if os.geteuid()!=0:raise RuntimeError("ROOT_REQUIRED")
    if not re.fullmatch(r"[0-9a-f]{40}",sha):raise RuntimeError("INVALID_RELEASE_SHA")
    if not re.fullmatch(r"[0-9a-f]{64}",op_sha256):raise RuntimeError("INVALID_OPERATOR_SHA256")
    if not re.fullmatch(r"[A-Za-z0-9_-]{16,48}",run_id):raise RuntimeError("INVALID_RUN_ID")
    root=RELEASES/sha
    app=root/"app"
    py=root/"venv/bin/python"
    for d in (RELEASES,root,app,root/"venv"):
        _trusted_dir(d,0)
    op=app/"scripts/ops/spot_v4_s8_p1_stage_v2_natural_once_20261013.py"
    if Path(__file__).resolve(strict=True)!=op:
        raise RuntimeError("OPERATOR_NOT_IMMUTABLE_STAGE")
    _trusted_file(op,0)
    if hashlib.sha256(op.read_bytes()).hexdigest()!=op_sha256:
        raise RuntimeError("OPERATOR_SHA256_MISMATCH")
    _trusted_file(py,0)
    if PAPER_MARKER.exists() or PAPER_MARKER.is_symlink():
        raise RuntimeError("PAPER_CUTOVER_NOT_ALLOWED")
    for unit in TIMERS:
        obj=_unit(unit)
        if obj.get("ActiveState")!="active" or obj.get("UnitFileState")!="enabled":
            raise RuntimeError("LEGACY_TIMER_DRIFT")
    for unit in DENIED_UNITS:
        obj=_unit(unit)
        if obj.get("ActiveState")!="inactive" or obj.get("UnitFileState")!="disabled":
            raise RuntimeError("NON_BS_SERVICE_ACTIVE")
    market=_unit(MARKET_UNIT)
    if (market.get("ActiveState")!="active"
            or market.get("User")!="spotv4market"
            or market.get("Group")!="spotv4bs"
            or market.get("NoNewPrivileges")!="yes"):
        raise RuntimeError("APPROVED_MARKET_BROKER_REQUIRED")
    if (TRUSTED_MARKET_BROKER_SHA not in market.get("ExecStart","")
            or market.get("WorkingDirectory") !=
                str(RELEASES/TRUSTED_MARKET_BROKER_SHA/"app")):
        raise RuntimeError("BROKER_SOURCE_UNTRUSTED")
    st=SOCKET.lstat()
    if (not stat.S_ISSOCK(st.st_mode) or st.st_uid!=977 or st.st_gid!=973
            or not st.st_mode&stat.S_IWGRP or st.st_mode&0o007):
        raise RuntimeError("UNTRUSTED_UDS")
    # Import approval authority ONLY from the reviewed immutable source
    # and check against its exact root, release SHA, and present UTC.
    sys.path.insert(0,str(app))
    from screener_v33.spot_v4.stage_episode_transition_writer_v2 import _operator_approved
    if not _operator_approved(STATE/"research/spot_v4_unified_opportunity_v1",
                              sha,datetime.now(timezone.utc).isoformat()):
        raise RuntimeError("ROOT_STAGE_V2_APPROVAL_NOT_VALID")
    _source_ready(datetime.now(timezone.utc))
    _trusted_dir(RECEIPTS.parent,0)
    if RECEIPTS.exists():_trusted_dir(RECEIPTS,0,0o700)
    started=RECEIPTS/(run_id+".started.json")
    done=RECEIPTS/(run_id+".result.json")
    if started.exists() or started.is_symlink() or done.exists() or done.is_symlink():
        raise RuntimeError("ONCE_TOKEN_ALREADY_CONSUMED")
    return {"root":root,"app":app,"python":py,"run_id":run_id,
            "source_release_sha":sha,"started":started,"result":done}

def _reserve(path:Path,obj:dict)->None:
    payload=(json.dumps(obj,sort_keys=True,separators=(",",":"))+"\n").encode()
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    try:
        with os.fdopen(fd,"wb",closefd=False) as f:
            f.write(payload);f.flush();os.fsync(f.fileno())
    finally:os.close(fd)
    dfd=os.open(path.parent,os.O_DIRECTORY|os.O_RDONLY|os.O_NOFOLLOW)
    try:os.fsync(dfd)
    finally:os.close(dfd)

def _transient(cfg:dict)->list[str]:
    release=cfg["source_release_sha"]
    app=cfg["app"]
    environ={
        "PYTHONPATH":str(app),
        "SPOT_V4_S8_TRUSTED_CODE_ROOT":str(app),
        "SPOT_V4_S8_EXACT_MERGED_SHA":release,
        "SPOT_V4_S8_MUTABLE_RUNTIME_ROOT":str(STATE),
        "SPOT_V4_S8_TRUSTED_PYTHON":str(cfg["python"]),
        "SPOT_V4_S8_PUBLIC_MARKET_SOCKET":str(SOCKET),
        "SPOT_V4_S8_MARKET_BROKER_UID":"977",
        "SPOT_V4_STAGE_V2_SOURCE_RELEASE_SHA":release,
        "BLOCK_LIVE_ORDER":"true","LIVE_TRADING":"false",
    }
    policy={
        "Type":"exec","User":"spotv4bs","Group":"spotv4bs",
        "WorkingDirectory":str(app),"PrivateNetwork":"yes",
        "RestrictAddressFamilies":"AF_UNIX","IPAddressDeny":"any",
        "NoNewPrivileges":"yes","CapabilityBoundingSet":"",
        "AmbientCapabilities":"","ProtectHome":"yes",
        "ProtectSystem":"strict","PrivateTmp":"yes",
        "PrivateDevices":"yes","RestrictNamespaces":"yes",
        "RestrictSUIDSGID":"yes","LockPersonality":"yes",
        "ProtectKernelTunables":"yes","ProtectKernelModules":"yes",
        "ProtectControlGroups":"yes","StateDirectory":"bottrade-spot-s8/bs",
        "StateDirectoryMode":"0700","UMask":"0077",
        "RuntimeMaxSec":str(PARENT_BUDGET_SECONDS)+"s",
        "TimeoutStopSec":"20s","KillMode":"control-group",
        "SendSIGKILL":"yes",
    }
    argv=["systemd-run","--unit=spot-p1-stage-v2-"+cfg["run_id"].lower(),
          "--wait","--collect","--quiet"]
    argv.extend("--property="+k+"="+v for k,v in policy.items())
    argv.extend("--setenv="+k+"="+v for k,v in environ.items())
    argv.extend((str(cfg["python"]),
                 str(app/"scripts/spot_v4_strategy_matrix_shadow_v1.py"),
                 "--app-root",str(STATE)))
    return argv

def execute(cfg:dict)->dict:
    # No broker start/stop or unit pointer edits. Exclusivity survives crash.
    RECEIPTS.mkdir(mode=0o700,exist_ok=True)
    _trusted_dir(RECEIPTS,0,0o700)
    _source_ready(datetime.now(timezone.utc))
    reserved_at=datetime.now(timezone.utc)
    _reserve(cfg["started"],{"model":"P1_STAGE_V2_ONCE_RESERVATION_V1",
       "run_id":cfg["run_id"],"source_sha":cfg["source_release_sha"],
       "reserved_at":reserved_at.isoformat()})
    try:
        # Once the durable start token is reserved, EVERY validation and
        # runtime error must produce the bounded final fail-closed receipt.
        # In particular, malformed/torn V2 history cannot consume a token
        # silently before entry into the exception handler.
        rows_before=_v2_rows(STATE/STAGE_V2)
        # Never send stdout/stderr or credentials into a root receipt.
        proc=subprocess.run(_transient(cfg),capture_output=True,text=True,
                            timeout=OUTER_WAIT_SECONDS,check=False)
        rows_after=_v2_rows(STATE/STAGE_V2)
        if PAPER_MARKER.exists() or PAPER_MARKER.is_symlink():
            raise RuntimeError("PAPER_MARKER_ADDED_DURING_CYCLE")
        for unit in DENIED_UNITS:
            unit_status=_unit(unit)
            if (unit_status.get("ActiveState")!="inactive"
                    or unit_status.get("UnitFileState")!="disabled"):
                raise RuntimeError("NON_BS_SERVICE_CHANGED_DURING_CYCLE")
        if rows_after[:len(rows_before)]!=rows_before:
            status="BLOCKED_V2_HISTORY_REWRITE"
        elif proc.returncode:
            status="BLOCKED_BS_TRANSIENT_FAILED"
        elif len(rows_after)==len(rows_before):
            status="UNOBSERVED_NO_NEW_V2_STAGE"
        else:
            new=rows_after[len(rows_before):]
            if any(r.get("source_release_sha")!=cfg["source_release_sha"] for r in new):
                status="BLOCKED_V2_SOURCE_MISMATCH"
            elif any((lambda t:t.tzinfo is None or t<reserved_at)(
                     datetime.fromisoformat(str(r.get("evaluated_at",""))
                                             .replace("Z","+00:00")))
                     for r in new):
                status="BLOCKED_V2_NOT_THIS_CYCLE"
            elif any(
                r.get("previous_episode_receipt_id") is not None
                and r.get("stage") != "PRE_GAINER"
                and r.get("previous_stage") not in (None, "UNAVAILABLE")
                and r.get("event_kind")
                for r in new
            ):
                # An initial PRE_GAINER receipt is an important causal seed,
                # NOT a verified cross-cycle Stage transition. _v2_rows()
                # already checks the digest, global chain and episode parent.
                # Receipt hashes and native bar timing prove a WATCH event,
                # NOT which BS transient wrote it. A second approved owner
                # could have appended concurrently. Without a run-scoped
                # producer attestation it must not be an acceptance exit 0.
                status="UNATTRIBUTED_V2_TRANSITION_WATCH_ONLY"
            else:
                status="UNOBSERVED_V2_SEED_ONLY_NO_TRANSITION"
        report={"status":status,"source_sha":cfg["source_release_sha"],
                "run_id":cfg["run_id"],"v2_rows_before":len(rows_before),
                "v2_rows_after":len(rows_after),
                "run_provenance_verified":False,
                "execution_effect":"NONE",
                "ready_authority":"NONE","paper_cutover":False,
                "telegram_sent":False,"be_live_change":False}
    except Exception as exc:
        report={"status":"BLOCKED_NATURAL_ONCE_EXCEPTION",
                "error_type":type(exc).__name__,"run_id":cfg["run_id"],
                "source_sha":cfg["source_release_sha"],
                "execution_effect":"NONE","paper_cutover":False,
                "be_live_change":False}
    _reserve(cfg["result"],report)
    return report

def main()->int:
    ap=argparse.ArgumentParser()
    ap.add_argument("--source-sha",required=True)
    ap.add_argument("--operator-sha256",required=True)
    ap.add_argument("--run-id",required=True)
    ap.add_argument("--execute-approved-once",action="store_true")
    args=ap.parse_args()
    # No implicit execution, including if root. Separate human-approved
    # root invocation MUST supply explicit one-shot flag and all pins.
    if not args.execute_approved_once:
        print(json.dumps({"status":"BLOCKED_NO_EXPLICIT_ONCE_APPROVAL"}))
        return 4
    try:
        cfg=preflight(args.source_sha,args.operator_sha256,args.run_id)
        result=execute(cfg)
    except Exception as exc:
        result={"status":"BLOCKED_NATURAL_ONCE_PREFLIGHT",
                "error_type":type(exc).__name__}
    print(json.dumps(result,sort_keys=True))
    # UNOBSERVED is a legitimate market outcome but never an accepted
    # natural transition. Give it a distinct nonzero exit code so external
    # release gates cannot mistake an empty observation for acceptance.
    # No caller can pass G2 merely by observing concurrent V2 ledger growth.
    # There is deliberately no success (exit 0) route until a separately
    # reviewed per-run producer attestation is introduced and verified.
    if result.get("status") in (
        "UNOBSERVED_NO_NEW_V2_STAGE",
        "UNOBSERVED_V2_SEED_ONLY_NO_TRANSITION",
        "UNATTRIBUTED_V2_TRANSITION_WATCH_ONLY",
    ):
        return 3
    return 4

if __name__=="__main__":
    raise SystemExit(main())
