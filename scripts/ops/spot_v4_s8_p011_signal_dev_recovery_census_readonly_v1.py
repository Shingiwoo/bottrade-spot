#!/usr/bin/env python3
"""S8 P0.11 nonroot READ-ONLY Signal Dev backup-domain census.

Records only structural metadata of code-declared state, ledger, trigger and
Telegram dedup locations. Never reads runtime file payload or route secrets,
never creates a backup, stops a writer, changes a timer or authorizes S8.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import stat
import sys

MODEL = "S8_P011_SIGNAL_DEV_RECOVERY_DOMAIN_METADATA_READONLY_V1"
RESEARCH = Path("/home/coin_screener_v4_0_0_rc1_1/research")
STATE_ROOT = RESEARCH/"spot_v4_signal_dev_paper_v1"
LEGACY = Path("/home/market-intelligence-research/fresh_rotation_signal_dev_runtime")
PAPER = RESEARCH/"spot_v4_multi_strategy_paper_v1"
SOURCE_PATH = Path("scripts/spot_v4_canonical_signal_dev_paper_v1.py")
# Exact source anchors: any drift invalidates source-backed labels. They are
# not a claim that every file is mandatory or currently active.
SOURCE_ANCHORS = (
    'return state_root / "telegram" / "messages.json"',
    'return state_root / "telegram" / "public_signal_ids_v1.json"',
    'return state_root / "telegram" / "route.json"',
    'state_root / "signals"',
    'state_root / "triggers"',
    'state_root / "events" / "admission.jsonl"',
    'state_root / "events" / "lifecycle.jsonl"',
    'state_root / "events" / "position_management.jsonl"',
    'state_root / "events" / "fast_strength_first.jsonl"',
    'state_root / "events" / "fast_admission_forward_quality.jsonl"',
    'state_root / ".runner.lock"',
)
SPECS = (
    ("signal_objects","STATE_GENERATIONS","signals","dir"),
    ("trigger_objects","TRIGGER_GENERATIONS","triggers","dir"),
    ("trigger_evaluation","TRIGGER_EVALUATION","trigger_evaluation","dir"),
    ("journals","CANONICAL_EVENT_JOURNALS","events","dir"),
    ("telegram","PUBLIC_SIGNAL_DEDUP_ROUTE_AND_DELIVERY","telegram","dir"),
    ("activation","ACTIVATION_METADATA","activation.json","file"),
    ("latest_summary","CANONICAL_STATUS","latest_summary.json","file"),
    ("latest_status","CANONICAL_STATUS","latest_status.json","file"),
    ("ready_pending","FAST_READY_STATE","fast_ready_pending_decision.json","file"),
    ("fast_admission","FAST_ADMISSION_STATE","fast_admission_lifecycle.json","file"),
    ("forward_quality","FAST_ADMISSION_FORWARD_STATE","fast_admission_forward_quality.json","file"),
    ("runner_lock","SCHEDULER_LOCK_NOT_LEDGER"," .runner.lock".strip(),"file"),
)
JOURNALS = (
    "admission.jsonl","lifecycle.jsonl","position_management.jsonl",
    "fast_strength_first.jsonl","execution_geometry_gate.jsonl",
    "fast_admission_forward_quality.jsonl",
)
TELEGRAM = ("messages.json","public_signal_ids_v1.json","route.json")
MAX_ITEMS = 30000
MAX_DEPTH = 5


class Blocked(RuntimeError):
    pass


def _stat(path: Path, wanted: str)->dict:
    try:
        st = path.lstat()
    except FileNotFoundError:
        return {"status":"MISSING","complete":False}
    except PermissionError:
        return {"status":"ACCESS_DENIED","complete":False}
    except OSError:
        return {"status":"METADATA_ERROR","complete":False}
    regular=stat.S_ISREG(st.st_mode)
    directory=stat.S_ISDIR(st.st_mode)
    valid=((wanted=="file" and regular and st.st_nlink==1) or
           (wanted=="dir" and directory))
    return {
        "status":"METADATA_PRESENT" if valid else "UNTRUSTED_TYPE_OR_LINK",
        "complete":valid,"kind":"FILE" if regular else "DIRECTORY" if directory else "OTHER",
        "bytes":st.st_size if regular else 0,"uid":st.st_uid,"gid":st.st_gid,
        "device":st.st_dev,"mode":stat.S_IMODE(st.st_mode),
    }


def census_folder(path:Path)->dict:
    """Bounded no-follow metadata traversal. Report counters only, no filenames."""
    out={"file_count":0,"directory_count":0,"bytes":0,
         "temporary_file_count":0,"unsafe_entries":0,
         "errors":[],"complete":False}
    try:
        root=path.lstat()
        if not stat.S_ISDIR(root.st_mode):
            out["errors"].append("NOT_DIRECTORY")
            return out
    except OSError:
        out["errors"].append("UNREADABLE_ROOT")
        return out
    stack=[(path,0)]
    seen=0
    while stack:
        cur,depth=stack.pop()
        if depth>MAX_DEPTH:
            out["errors"].append("DEPTH_LIMIT")
            break
        try:
            with os.scandir(cur) as entries:
                batch=list(entries)
        except OSError:
            out["errors"].append("DIRECTORY_SCAN_ERROR")
            continue
        for e in batch:
            seen+=1
            if seen>MAX_ITEMS:
                out["errors"].append("ENTRY_LIMIT")
                break
            try:
                s=e.stat(follow_symlinks=False)
            except OSError:
                out["errors"].append("ITEM_STAT_ERROR")
                continue
            if stat.S_ISREG(s.st_mode):
                out["file_count"]+=1
                out["bytes"]+=s.st_size
                out["temporary_file_count"]+=int(e.name.endswith(".tmp"))
                if s.st_nlink!=1 or s.st_dev!=root.st_dev:
                    out["unsafe_entries"]+=1
            elif stat.S_ISDIR(s.st_mode):
                out["directory_count"]+=1
                if s.st_dev!=root.st_dev:
                    out["unsafe_entries"]+=1
                else:
                    stack.append((Path(e.path),depth+1))
            else:
                out["unsafe_entries"]+=1
        if seen>MAX_ITEMS:
            break
    out["complete"]=not out["errors"] and out["unsafe_entries"]==0
    return out


def source_check(source_root:Path)->dict:
    p=source_root/SOURCE_PATH
    try:
        st=p.lstat()
        if not stat.S_ISREG(st.st_mode):
            raise Blocked("UNTRUSTED_SOURCE")
        data=p.read_bytes()
        text=data.decode("utf-8")
        return {"sha256":hashlib.sha256(data).hexdigest(),
                "all_declared_anchors_present":all(x in text for x in SOURCE_ANCHORS),
                "source_readable":True}
    except (OSError,UnicodeError,Blocked):
        return {"all_declared_anchors_present":False,"source_readable":False}


def observe(source_root:Path,*,state_root:Path=STATE_ROOT,
            legacy:Path=LEGACY,paper:Path=PAPER)->dict:
    if os.geteuid()==0:
        raise Blocked("ROOT_FORBIDDEN")
    src=source_check(source_root)
    rows={}
    for key,role,name,wanted in SPECS:
        p=state_root/name
        row=_stat(p,wanted)
        if wanted=="dir" and row["complete"]:
            row["census"]=census_folder(p)
        rows[key]={"role":role,**row}
    journal_rows={key:_stat(state_root/"events"/key,"file") for key in JOURNALS}
    telegram_rows={key:_stat(state_root/"telegram"/key,"file") for key in TELEGRAM}
    migration={
        "legacy_route":_stat(legacy/"telegram"/"route.json","file"),
        "legacy_public_ids":_stat(legacy/"telegram"/"public_signal_ids_dev_v1.json","file"),
        "separate_paper_messages":_stat(paper/"telegram_messages.json","file"),
    }
    return {
        "model":MODEL,"at_utc":datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source":src,"domains":rows,"journals":journal_rows,
        "telegram":telegram_rows,"migration":migration,
        "critical_signal_dev_paths_accessible": all(
            rows[n]["complete"] for n in ("signal_objects","trigger_objects","journals","telegram"))
            and all(v["complete"] for v in telegram_rows.values()),
        "source_runtime_execution_parity_attested":False,
        "full_state_ledger_backup_allowlist_attested":False,
        "data_file_contents_read":False,
        "coherent_snapshot_taken":False,
        "writer_freeze_verified":False,
        "real_restore_verified":False,
        "quarantine_authorized":False,
        "s8_cutover_authorized":False,
        "verdict":"BLOCKED_NO_COHERENT_MULTI_DOMAIN_RECOVERY",
    }


def main()->int:
    if len(sys.argv)!=1:
        print(json.dumps({"verdict":"BLOCKED_ARGUMENTS","s8_cutover_authorized":False}))
        return 42
    try:
        result=observe(Path(__file__).resolve().parents[2])
    except Exception as exc:
        result={"model":MODEL,"verdict":"BLOCKED_INCOMPLETE_METADATA_CENSUS",
                "error_type":type(exc).__name__,
                "quarantine_authorized":False,"s8_cutover_authorized":False}
    print(json.dumps(result,sort_keys=True,indent=2))
    return 4


if __name__=="__main__":
    raise SystemExit(main())
