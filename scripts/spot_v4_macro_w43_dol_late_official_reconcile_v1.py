#!/usr/bin/env python3
"""Operator-only observed-now reconciliation for expired W43 DOL official PDF.
Does not rewrite the original expired due job or pretend its original T0 ran.
"""
from __future__ import annotations
import argparse
from datetime import UTC, datetime
import json
from pathlib import Path

from screener_v33.spot_v4.macro_automation_v1 import automation_lock
from screener_v33.spot_v4.macro_event_dispatcher_v1 import load_active_baseline, poll_official_actual
from screener_v33.spot_v4.macro_event_state_v1 import build_event_state, publish_event_state

EVENT_ID="DOL-INITIAL-CLAIMS-2026-10-22"
JOB_ID="MAJ-dcecf2200bf9cb2e78a5d431"
BASELINE_ID="MW-2026-W43-PRE_RELEASE-OPERATOR-v2"
BASELINE_HASH="232b6fc5126b69e5a0ec17cef4c49c97e1cdc492eb0a632343f01f46a5a4ecdd"
DOL_DOCUMENT_HASH="6bc739a9ccf4035720b6f09b6108c9800bb3d35bedb358938eaefa009ab974f8"

def _load(path: Path):
    return json.loads(path.read_text(encoding="utf8"))

def execute(root: Path, *, commit: bool) -> dict:
    now=datetime.now(UTC)
    with automation_lock(root) as lock:
        if lock is None:
            raise RuntimeError("ORCHESTRATOR_LOCK_HELD")
        base=load_active_baseline(root)
        if base is None or base.get("baseline_id")!=BASELINE_ID or base.get("content_hash")!=BASELINE_HASH:
            raise RuntimeError("W43_BASELINE_NOT_ACTIVE_OR_HASH_MISMATCH")
        jobs=root/"automation"
        job=_load(jobs/"due_jobs"/f"{JOB_ID}.json")
        state=_load(jobs/"job_states"/f"{JOB_ID}.json")
        if job.get("event_id")!=EVENT_ID or job.get("week_id")!=base.get("week_id"):
            raise RuntimeError("JOB_IDENTITY_MISMATCH")
        if state.get("status")!="EXPIRED" or state.get("attempt")!=0:
            raise RuntimeError("ORIGINAL_JOB_NOT_EXPIRED_ATTEMPT_ZERO")
        if now <= datetime.fromisoformat(job["expires_at"].replace("Z","+00:00")):
            raise RuntimeError("JOB_EXPIRY_NOT_REACHED")
        target=root/"events"/EVENT_ID/"latest.json"
        if target.exists():
            previous=_load(target)
            if previous.get("lifecycle")=="OFFICIAL_ACTUAL" and previous.get("actual_verified") is True:
                return {"status":"ALREADY_VERIFIED","event_state_id":previous.get("event_state_id"),
                        "original_job_status":"EXPIRED","original_job_attempt":0}
        event=next((v for v in base["scheduled_events"] if v.get("event_id")==EVENT_ID),None)
        if event is None:
            raise RuntimeError("EVENT_NOT_IN_FROZEN_W43")
        poll=poll_official_actual(event,now=now)
        if poll.get("status")!="OFFICIAL_ACTUAL":
            raise RuntimeError("OFFICIAL_SOURCE_UNAVAILABLE:"+str(poll.get("reason")))
        actual=poll["official_actual"]
        if (actual.get("reference")!="https://oui.doleta.gov/press/2026/102226.pdf"
                or actual.get("document_sha256")!=DOL_DOCUMENT_HASH
                or actual.get("actual")!=194000 or actual.get("previous_revised")!=200000
                or actual.get("measurement_week_ending")!="2026-10-17"):
            raise RuntimeError("DOL_VERIFIED_PDF_CONTENT_NOT_EXPECTED")
        record=build_event_state(base,event_id=EVENT_ID,observed_at=now,official_actual=actual)
        if record["actual"]!=194 or record["actual_source"].get("actual_unit")!="THOUSAND_PERSONS":
            raise RuntimeError("UNIT_NOT_NORMALIZED")
        assert record["surprise_class"]=="UNAVAILABLE"
        record["late_reconciliation"]={
            "reason":"EXPIRED_SCHEDULER_JOB_CORRECTED_WITH_NEW_OFFICIAL_OBSERVATION",
            "original_job_id":JOB_ID,"original_job_status":"EXPIRED",
            "original_job_attempt":0,"original_due_at":job["due_at"],
            "original_expires_at":job["expires_at"],
            "actually_observed_at_utc":now.isoformat(),
            "did_not_run_at_original_release":True,
            "no_m1_m3_m7_or_trading_effect":True,
        }
        result={"status":"DRY_RUN_VALIDATED" if not commit else "PUBLISHED_POST_EXPIRY_RECONCILIATION",
                "event_id":EVENT_ID,"observed_at_utc":now.isoformat(),
                "original_job_status":"EXPIRED","original_job_attempt":0,
                "actual_thousand_persons":record["actual"],
                "previous_revised_thousand_persons":record["actual_source"].get("previous_revised"),
                "official_document_sha256":DOL_DOCUMENT_HASH,
                "baseline_content_hash":BASELINE_HASH,"decision_authority":"NONE",
                "ready_effect":"NONE","execution_effect":"NONE"}
        if not commit:
            return result
        publication=publish_event_state(record,state_root=root)
        receipt_path=jobs/"manual_inputs"/"w43_dol_20261022_late_actual_reconciliation_v1.receipt.json"
        result["event_state_id"]=record["event_state_id"]
        result["publication_created"]=publication["created"]
        with receipt_path.open("x",encoding="utf8") as h:
            json.dump(result,h,sort_keys=True,indent=2)
            h.write("\n")
        return result

def main() -> int:
    p=argparse.ArgumentParser()
    p.add_argument("--state-root",type=Path,
        default=Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_weekly_macro_context_v1"))
    p.add_argument("--commit-late-reconciliation",action="store_true",
        help="Explicit operator authorization; original job and M1 remain unchanged")
    args=p.parse_args()
    try:
        result=execute(args.state_root,commit=args.commit_late_reconciliation)
        print(json.dumps(result,sort_keys=True))
        return 0
    except (RuntimeError,OSError,KeyError,ValueError) as err:
        print(json.dumps({"status":"FAIL_CLOSED","error_type":type(err).__name__,
                          "reason":str(err)[:230],"decision_authority":"NONE"}))
        return 2

if __name__=="__main__":
    raise SystemExit(main())
