#!/usr/bin/env python3
"""Read-only L3 Stage/Pattern ledger preflight within existing Opportunity ops."""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import stat

MODEL="BS_L3_INTEGRITY_PREFLIGHT_READONLY_V1"
STAGES=frozenset(("PRE_GAINER","EARLY_IGNITION","ACTIVE_MOVER","HEALTHY_PULLBACK","SECOND_LEG_REACCELERATION","POST_EXPANSION","POST_EXPANSION_REJECTION","FAILED_IGNITION"))
PATTERNS=frozenset(("DOUBLE_BOTTOM","INVERSE_HEAD_AND_SHOULDERS","FALLING_WEDGE","DOUBLE_TOP","HEAD_AND_SHOULDERS","RISING_WEDGE","BULLISH_FLAG","ASCENDING_TRIANGLE","CUP_AND_HANDLE","BEARISH_FLAG","DESCENDING_TRIANGLE","BEARISH_PENNANT","SYMMETRICAL_TRIANGLE","SYMMETRICAL_PENNANT"))
STAGE="stage_provenance_receipts.jsonl"
NATIVE="native_pattern_lane_watch_receipts.jsonl"
DIAG="stage_provenance_cycle_diagnostics.json"
MAX_BYTES=8_000_000

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def _empty(status,reason):
    return {"status":status,"reason":reason,"count":0,"stages":{},"transitions":0,"rollovers":0}

def check_ledger(path,native=False):
    try: meta=path.lstat()
    except FileNotFoundError: return _empty("MISSING","LEDGER_NOT_FOUND")
    except OSError: return _empty("UNAVAILABLE","STAT_FAILED")
    if stat.S_ISLNK(meta.st_mode) or not stat.S_ISREG(meta.st_mode):
        return _empty("INVALID","UNTRUSTED_FILE_TYPE")
    if meta.st_size>MAX_BYTES: return _empty("INVALID","OWNER_SIZE_LIMIT_EXCEEDED")
    if not meta.st_size: return _empty("EMPTY","LEDGER_EMPTY")
    stages=Counter();seen={};transitions=rollovers=0;count=0
    minimum_record_bytes=None
    try:
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                if not line.strip(): continue
                nbytes=len(line.encode("utf-8"))
                minimum_record_bytes=nbytes if minimum_record_bytes is None else min(minimum_record_bytes,nbytes)
                row=json.loads(line)
                if not isinstance(row,dict): raise ValueError("INVALID_ROW")
                signed=row.get("receipt_id")
                if not isinstance(signed,str) or len(signed)!=64:
                    raise ValueError("UNSIGNED_ROW")
                unsigned=dict(row);unsigned.pop("receipt_id")
                if digest(unsigned)!=signed or signed in seen:
                    raise ValueError("BAD_HASH_OR_DUPLICATE")
                if not native:
                    if row.get("model")!="SPOT_V4_STAGE_PROVENANCE_RECEIPT_V1" or row.get("status")!="PASS_CAUSAL_STAGE_RECEIPT_WATCH_ONLY":
                        raise ValueError("UNTRUSTED_STAGE_RECORD")
                    name=row.get("stage")
                    if name not in STAGES: raise ValueError("UNKNOWN_STAGE")
                    stages[name]+=1
                    prior_id=row.get("previous_receipt_id")
                    if prior_id is not None:
                        if prior_id not in seen: raise ValueError("MISSING_PREVIOUS_RECEIPT")
                        previous=seen[prior_id]
                        if any(row.get(k)!=previous.get(k) for k in ("symbol","opportunity_id","episode_index")):
                            raise ValueError("EPISODE_IDENTITY_MISMATCH")
                        if row.get("previous_stage")!=previous.get("stage"):
                            raise ValueError("PRIOR_STAGE_MISMATCH")
                        if str(row.get("source_close_time"))<=str(previous.get("source_close_time")):
                            raise ValueError("NON_MONOTONIC_CLOSE")
                    if name!="PRE_GAINER": transitions+=1
                    if row.get("context_snapshot_rollover_verified") is True: rollovers+=1
                seen[signed]=row if not native else {}
                count+=1
    except PermissionError:
        return _empty("ACCESS_REQUIRED","ROOT_PRIVATE_READ_REQUIRED")
    except (OSError,UnicodeError):
        return _empty("UNAVAILABLE","LEDGER_READ_FAILED")
    except (ValueError,TypeError,KeyError):
        return _empty("INVALID","LEDGER_CORRUPT_OR_INCONSISTENT")
    return {"status":"VERIFIED","reason":None,"count":count,
            "minimum_record_bytes":minimum_record_bytes,
            "remaining_bytes":MAX_BYTES-meta.st_size,
            "stages":dict(sorted(stages.items())),
            "transitions":transitions,"rollovers":rollovers}

def inspect(state_root):
    root=Path(state_root)
    out={"model":MODEL,"authority":"OPERATIONS_READ_ONLY",
         "state_write":False,"ready_mutation":False,
         "paper_mutation":False,"telegram_mutation":False,
         "be_mutation":False,"live_order_change":False,
         "stage_carryover_authorized":False}
    try:
        m=root.lstat().st_mode
        if stat.S_ISLNK(m) or not stat.S_ISDIR(m): raise ValueError("UNTRUSTED_ROOT")
    except (OSError,ValueError):
        out.update({"status":"HOLD","reasons":["UNTRUSTED_OWNER_ROOT"]})
        return out
    stage=check_ledger(root/STAGE)
    native=check_ledger(root/NATIVE,native=True)
    try:
        with (root/DIAG).open(encoding="utf-8") as f: diag=json.load(f)
        if not isinstance(diag,dict) or diag.get("model")!="SPOT_V4_STAGE_RECEIPT_CYCLE_DIAGNOSTICS_V1":
            raise ValueError("DIAGNOSTIC_MODEL_INVALID")
        current={"status":diag.get("status"),"reason":diag.get("reason"),
                 "checked":diag.get("checked"),
                 "receipts_appended":diag.get("receipts_appended")}
    except (OSError,ValueError,TypeError):
        current={"status":"UNAVAILABLE","reason":"DIAGNOSTICS_UNAVAILABLE"}
    reasons=[]
    for label, ledger in (("STAGE",stage),("NATIVE",native)):
        if ledger["status"]!="VERIFIED":
            reasons.append(label+"_"+str(ledger["reason"]))
    if current["status"]!="PASS_RESEARCH_STAGE_RECEIPT_CYCLE":
        reasons.append("CYCLE_"+str(current.get("reason") or "NOT_PASS"))
    if native["status"]=="VERIFIED" and native["remaining_bytes"]<native["minimum_record_bytes"]:
        reasons.append("NATIVE_REMAINING_SPACE_BELOW_ALL_PREVIOUS_RECEIPTS")
    out.update({
        "status":"HOLD" if reasons else "READ_ONLY_INTEGRITY_PASS",
        "reasons":reasons,"stage_ledger":stage,
        "pattern_lane_ledger":{"status":native["status"],"reason":native["reason"],"count":native["count"],
            "remaining_bytes":native.get("remaining_bytes"),
            "minimum_record_bytes":native.get("minimum_record_bytes")},
        "cycle":current,"eight_stage_count":len(STAGES),
        "fourteen_pattern_count":len(PATTERNS),
        "per_lane_lifecycle_verified":False,
        "trading_signal_authority":"NONE",
    })
    return out

def main():
    parser=argparse.ArgumentParser(description="Read-only Stage/Pattern health, no trading actions")
    parser.add_argument("--state-root",type=Path,required=True)
    args=parser.parse_args()
    result=inspect(args.state_root)
    print(json.dumps(result,sort_keys=True))
    return 0 if result["status"]=="READ_ONLY_INTEGRITY_PASS" else 2

if __name__=="__main__":
    raise SystemExit(main())
