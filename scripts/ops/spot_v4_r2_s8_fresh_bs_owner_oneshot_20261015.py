#!/usr/bin/env python3
"""Exact immutable S8 BS-only fresh-source cycle. No PAPER/BE/LIVE/WEB.

Single original Stage-capable Unified BS parent, nonroot spotv4bs, one
credentialless Binance public-market UDS broker; never toggles existing
systemd units or the production Web source. Old candidate state is backed
up root privately, and prior source identity is reported, not promoted.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import stat
import subprocess
import time

SOURCE_SHA = "5fa1d5ee355d768b8b19e2865023fd224c0c8c87"
ROOT = Path("/opt/bottrade-spot/releases") / SOURCE_SHA
APP = ROOT / "app"
PY = ROOT / "venv/bin/python"
STATE = Path("/var/lib/bottrade-spot-s8/bs")
BACKUPS = Path("/opt/bottrade-spot/state")
CANDIDATES = (
 "spot-s8-unified-bs-paper.service","spot-s8-signal-dev-paper.service",
 "spot-s8-public-market-bs.service","spot-s8-public-market-paper.service",
 "spot-s8-telegram-notifier.service",
)
TIMERS = (
 "spot-v4-unified-bs-v1.timer","spot-v4-canonical-signal-dev-paper-v1.timer",
 "spot-v4-storage-housekeeping.timer",
)
PINS = {
 "scripts/spot_v4_strategy_matrix_shadow_v1.py":"fa58aad08bf110f8338d35f54c223230878239fd3d03a6c5a14bb780ac941da8",
 "scripts/spot_v4_unified_opportunity_v1.py":"352cbf86f909f9a6d5ad9cce2eb9472cf29a59ade25e47a864fdb2d32ab66057",
 "screener_v33/spot_v4/native_pattern_lane_watch_source_v1.py":"cd01a7bc1840d77dcbad3eeff99fa3e0689dfa056e5abc8e1e148112d6c36c20",
 "scripts/ops/spot_v4_s8_public_market_unix_broker_v1.py":"cc12c569671eeda5988329cf8ef3eefa6b226e42b854904368042c6b31b02b54",
}

def require(value, reason):
    if not value:
        raise RuntimeError(reason)

def call(args,*,timeout=20,check=True):
    p=subprocess.run(args,capture_output=True,text=True,timeout=timeout)
    if check:
        require(p.returncode==0,"CHILD_COMMAND_FAILED_"+Path(args[0]).name)
    return p

def unit(name):
    p=call(["systemctl","show",name,"-p","ActiveState,UnitFileState,ExecStart,MainPID"],timeout=10)
    return dict(line.split("=",1) for line in p.stdout.splitlines() if "=" in line)

def units():
    snapshot={name:unit(name) for name in TIMERS+CANDIDATES}
    require(all(snapshot[n]["ActiveState"]=="active" and snapshot[n]["UnitFileState"]=="enabled" for n in TIMERS),"ORIGINAL_TIMER_CHANGED")
    require(all(snapshot[n]["ActiveState"]=="inactive" and snapshot[n]["UnitFileState"]=="disabled" for n in CANDIDATES),"S8_CANDIDATE_UNIT_CHANGED")
    return snapshot

def preflight():
    require(os.geteuid()==0,"ROOT_REQUIRED")
    require(not Path("/etc/bottrade-spot-s8/APPROVED_FOR_PAPER_CUTOVER").exists(),"PAPER_MARKER_FORBIDDEN")
    for d,owner in ((ROOT,0),(APP,0),(ROOT/"venv",0),(STATE,979),(STATE/"research",979),(BACKUPS,0)):
        s=d.lstat()
        require(stat.S_ISDIR(s.st_mode) and s.st_uid==owner and
                not d.is_symlink() and not s.st_mode&0o022,"SOURCE_OR_STATE_DIR_UNTRUSTED")
    for name,digest in PINS.items():
        p=APP/name;f=p.lstat()
        require(stat.S_ISREG(f.st_mode) and not p.is_symlink()
                and f.st_uid==0 and f.st_nlink==1 and not f.st_mode&0o022,
                "PIN_FILE_UNTRUSTED")
        require(hashlib.sha256(p.read_bytes()).hexdigest()==digest,"SOURCE_FILE_PIN_INVALID_"+p.name)
    require("SPOT_V4_S8_NATIVE_PATTERN_LANE_WATCH_OPT_IN" in (APP/"scripts/spot_v4_strategy_matrix_shadow_v1.py").read_text(),"NATIVE_OWNER_OPTIN_NOT_PRESENT")
    require(not any(os.environ.get(k) for k in ("BINANCE_API_KEY","BINANCE_API_SECRET","TELEGRAM_BOT_TOKEN")),"ROOT_CREDS_PRESENT")
    return units()

def service_props():
    return [
        "--property=Type=exec","--property=PrivateTmp=yes",
        "--property=ProtectHome=yes","--property=ProtectSystem=strict",
        "--property=NoNewPrivileges=yes","--property=CapabilityBoundingSet=",
        "--property=AmbientCapabilities=","--property=PrivateDevices=yes",
        "--property=RestrictSUIDSGID=yes","--property=LockPersonality=yes",
        "--property=ProtectKernelTunables=yes","--property=ProtectKernelModules=yes",
        "--property=ProtectControlGroups=yes","--property=KillMode=control-group",
        "--property=SendSIGKILL=yes","--property=TimeoutStopSec=15s",
    ]

def market_command(token):
    sock=Path("/run/bottrade-spot-public-market")/token/"market.sock"
    argv=["systemd-run","--unit=spot-r2-5fa-market-"+token,"--collect","--quiet",
          *service_props(),"--property=User=spotv4market",
          "--property=Group=spotv4bs","--property=WorkingDirectory="+str(APP),
          "--property=PrivateNetwork=no",
          "--property=RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX",
          "--property=RuntimeDirectory=bottrade-spot-public-market/"+token,
          "--property=RuntimeDirectoryMode=0770","--property=UMask=0007",
          "--property=RuntimeMaxSec=590s","--property=TimeoutStartSec=15s",
          "--setenv=PYTHONPATH="+str(APP),"--setenv=PYTHONNOUSERSITE=1",
          "--setenv=PYTHONDONTWRITEBYTECODE=1",
          str(PY),"-B","-m","scripts.ops.spot_v4_s8_public_market_unix_broker_v1",
          "--socket",str(sock),"--allowed-peer-uid","979"]
    return argv,sock

def parent_command(token,sock):
    cfg={
        "PYTHONPATH":str(APP),"PYTHONNOUSERSITE":"1",
        "PYTHONDONTWRITEBYTECODE":"1",
        "SPOT_V4_S8_TRUSTED_CODE_ROOT":str(APP),
        "SPOT_V4_S8_EXACT_MERGED_SHA":SOURCE_SHA,
        "SPOT_V4_S8_MUTABLE_RUNTIME_ROOT":str(STATE),
        "SPOT_V4_S8_TRUSTED_PYTHON":str(PY),
        "SPOT_V4_S8_MARKET_BROKER_UID":"977",
        "SPOT_V4_S8_PUBLIC_MARKET_SOCKET":str(sock),
        "SPOT_V4_S8_NATIVE_PATTERN_LANE_WATCH_OPT_IN":"WATCH_ONLY",
        "BLOCK_LIVE_ORDER":"true","LIVE_TRADING":"false",
    }
    argv=["systemd-run","--unit=spot-r2-5fa-bs-"+token,
          "--wait","--collect","--pipe","--quiet",*service_props(),
          "--property=User=spotv4bs","--property=Group=spotv4bs",
          "--property=WorkingDirectory="+str(APP),"--property=PrivateNetwork=yes",
          "--property=RestrictAddressFamilies=AF_UNIX",
          "--property=IPAddressDeny=any",
          "--property=StateDirectory=bottrade-spot-s8/bs",
          "--property=StateDirectoryMode=0700","--property=UMask=0077",
          "--property=TimeoutStartSec=570s",
          "--property=RuntimeMaxSec=570s",
          *["--setenv="+key+"="+value for key,value in cfg.items()],
          str(PY),"-B",str(APP/"scripts/spot_v4_strategy_matrix_shadow_v1.py"),
          "--app-root",str(STATE)]
    return argv

def assert_socket(sock):
    for _ in range(65):
        if sock.exists():break
        time.sleep(.2)
    st=sock.lstat()
    require(stat.S_ISSOCK(st.st_mode) and st.st_uid==977 and st.st_gid==973
            and bool(st.st_mode&stat.S_IWGRP) and not st.st_mode&0o007,
            "MARKET_BROKER_SOCKET_UNTRUSTED")

def safe_backup(token):
    # Existing candidate state is small (<12 MiB) and is not live production.
    target=BACKUPS/("r2_5fa_candidate_state_before_"+token)
    require(not target.exists() and not target.is_symlink(),"BACKUP_EXISTS")
    entries=list(STATE.rglob("*"))
    require(len(entries)<=1200,"CANDIDATE_STATE_FILE_COUNT_UNBOUNDED")
    require(all(not entry.is_symlink() and
                (stat.S_ISREG(entry.lstat().st_mode) or
                 stat.S_ISDIR(entry.lstat().st_mode)) for entry in entries),
            "CANDIDATE_STATE_SPECIAL_FILE_FORBIDDEN")
    size=sum(entry.stat().st_size for entry in entries if entry.is_file())
    require(size<=16_000_000,"CANDIDATE_STATE_TOO_LARGE")
    shutil.copytree(STATE,target,symlinks=False)
    os.chmod(target,0o700)
    require(all(not f.is_symlink() for f in target.rglob("*")),
            "BACKUP_SYMLINK_FORBIDDEN")
    return target,size

def summaries():
    research=STATE/"research"
    result={}
    specs=(("spot_v4_unified_opportunity_v1","opportunities"),
           ("spot_v4_unified_market_context_v1","contexts"),
           ("spot_v4_unified_invalidation_research_v1","contexts"),
           ("spot_v4_unified_generation_requalification_v1","contexts"))
    for folder,field in specs:
        p=research/folder/"latest.json"
        if not p.exists():continue
        doc=json.loads(p.read_text())
        entries=doc.get(field,[])
        result[folder]={"rows":len(entries),"evaluated_at":doc.get("evaluated_at"),
          "sha256":hashlib.sha256(p.read_bytes()).hexdigest()}
    p=research/"spot_v4_unified_opportunity_v1"/"stage_provenance_cycle_diagnostics.json"
    if p.is_file():
        diag=json.loads(p.read_text())
        result["stage_cycle"]={k:diag.get(k) for k in ("status","checked","receipts_appended",
            "native_watch_enabled","native_watch_checked","native_watch_appended",
            "native_watch_blocker_counts")}
    return result

def verify_current_candidate_cycle(after, cycle_start):
    from datetime import datetime
    required=("spot_v4_unified_opportunity_v1",
        "spot_v4_unified_market_context_v1",
        "spot_v4_unified_invalidation_research_v1",
        "spot_v4_unified_generation_requalification_v1")
    if any(key not in after for key in required):
        return "BLOCKED_MISSING_FOUR_SOURCE_SNAPSHOT"
    now=datetime.now(timezone.utc)
    for key in required:
        stamp=after[key].get("evaluated_at")
        if key=="spot_v4_unified_market_context_v1":
            # Market Context does not expose top-level evaluated_at; each
            # row carries market_data_as_of. Verify all such source rows below.
            doc=json.loads((STATE/"research"/key/"latest.json").read_text())
            stamps=[entry.get("market_data_as_of") for entry in doc.get("contexts",[])]
            if not stamps:return "BLOCKED_MARKET_CONTEXT_TIME_MISSING"
            stamp=min(stamps)
        try:
            dt=datetime.fromisoformat(str(stamp).replace("Z","+00:00"))
            if dt.tzinfo is None or not cycle_start <= dt <= now:
                return "BLOCKED_OLD_OR_FUTURE_FOUR_SOURCE_SNAPSHOT"
        except (ValueError,TypeError):
            return "BLOCKED_INVALID_FOUR_SOURCE_TIME"
    native=after.get("stage_cycle") or {}
    if (native.get("status")!="PASS_RESEARCH_STAGE_RECEIPT_CYCLE"
        or native.get("native_watch_enabled") is not True
        or type(native.get("checked")) is not int
        or type(native.get("native_watch_checked")) is not int
        or native["checked"] != native["native_watch_checked"]
        or native["checked"] < 0 or native["checked"] > 5
        or type(native.get("native_watch_appended")) is not int
        or not 0 <= native["native_watch_appended"] <= native["checked"]):
        return "BLOCKED_NATIVE_OWNER_DIAGNOSTICS_MISSING_OR_INVALID"
    return "PASS_SAME_CYCLE_FOUR_SOURCE_NATIVE_WATCH_ONLY"


def once():
    before=preflight()
    token="r2five"+secrets.token_hex(5)
    pre=summaries()
    cycle_start=datetime.now(timezone.utc)
    backup,bytes_=safe_backup(token)
    broker,sock=market_command(token)
    parent=parent_command(token,sock)
    launched=False
    try:
        call(broker,timeout=23)
        launched=True
        assert_socket(sock)
        outcome=call(parent,timeout=580,check=False)
        result={"model":"SPOT_V4_R2_S8_FRESH_SINGLE_OWNER_CYCLE_V1",
            "status":"NONTRADING_OWNER_EXIT_"+str(outcome.returncode),
            "owner_exit":outcome.returncode,
            "output_sha256":hashlib.sha256((outcome.stdout+outcome.stderr).encode()).hexdigest(),
            "stage_stdout_statuses":{},
            "before":pre,"after":summaries(),"backup_path":str(backup),
            "backup_bytes":bytes_,"source_sha":SOURCE_SHA,
            "ready_mutation":False,"paper_mutation":False,
            "be_mutation":False,"live_order_change":False,
            "native_published_to_web":False,"original_production_mutation":False,
            "candidate_research_write_expected":True,
            "observation_only":True}
        result["candidate_source_gate"]=verify_current_candidate_cycle(result["after"],cycle_start)
        if outcome.returncode != 0 or result["candidate_source_gate"] != "PASS_SAME_CYCLE_FOUR_SOURCE_NATIVE_WATCH_ONLY":
            result["status"] = "BLOCKED_NONTRADING_CANDIDATE_NOT_QUALIFIED"
        else:
            result["status"] = "PASS_SAME_CYCLE_NONTRADING_NATIVE_WATCH_CANDIDATE_ONLY"
        for line in outcome.stdout.splitlines():
            key,_,payload=line.partition("=")
            if key in ("UNIFIED_OPPORTUNITY_SIDECAR","UNIFIED_MARKET_CONTEXT_SIDECAR",
                       "UNIFIED_INVALIDATION_SIDECAR","UNIFIED_GENERATION_REQUALIFICATION_SIDECAR",
                       "UNIFIED_OPPORTUNITY_STAGE_RECEIPT_SIDECAR"):
                try:result["stage_stdout_statuses"][key]=json.loads(payload).get("status")
                except (ValueError,TypeError):result["stage_stdout_statuses"][key]="UNPARSEABLE"
        return result
    finally:
        # If systemd-run --wait is interrupted or times out, its transient
        # original BS parent may still be alive. Terminate BOTH units first,
        # including if one stop command fails. Never leave an orphan scanner.
        ephemeral=("spot-r2-5fa-bs-"+token,"spot-r2-5fa-market-"+token)
        failed=[]
        for name in ephemeral:
            try:
                call(["systemctl","stop",name],timeout=20,check=False)
            except (OSError,RuntimeError,subprocess.SubprocessError) as exc:
                failed.append(type(exc).__name__)
        for name in ephemeral:
            probe=call(["systemctl","is-active","--quiet",name],timeout=10,check=False)
            require(probe.returncode!=0,"TRANSIENT_UNIT_STILL_ACTIVE_"+name)
        require(not failed,"TRANSIENT_UNIT_STOP_COMMAND_FAILED")
        require(not sock.exists(),"BROKER_SOCKET_LEAKED")
        require(before==preflight(),"ORIGINAL_UNIT_DRIFT")

def main():
    parser=argparse.ArgumentParser()
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--preflight-only",action="store_true")
    mode.add_argument("--execute-once",action="store_true")
    arg=parser.parse_args()
    try:
        if arg.preflight_only:
            preflight()
            print(json.dumps({"status":"PASS_IMMUTABLE_S8_NONTRADING_PREFLIGHT",
                "candidate_source_summary":summaries(),"execution_effect":"NONE",
                "ready_mutation":False,"paper_mutation":False,"be_mutation":False,
                "live_order_change":False},sort_keys=True))
            return 0
        result=once()
        print(json.dumps(result,sort_keys=True))
        return 0 if (result["owner_exit"]==0 and
            result["candidate_source_gate"]=="PASS_SAME_CYCLE_FOUR_SOURCE_NATIVE_WATCH_ONLY") else 3
    except (OSError,RuntimeError,ValueError,TypeError,subprocess.SubprocessError) as exc:
        print(json.dumps({"status":"BLOCKED_NONTRADING_CANDIDATE_FAIL_CLOSED",
            "reason":str(exc)[:150],"execution_effect":"NONE",
            "ready_mutation":False,"paper_mutation":False,"be_mutation":False,
            "live_order_change":False},sort_keys=True))
        return 4

if __name__=="__main__":
    raise SystemExit(main())
