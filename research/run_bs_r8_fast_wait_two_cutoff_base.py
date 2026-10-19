from __future__ import annotations

"""R8 replay 14 authentic FAST WAIT candidate IDs with 2 separately dated as-of views.

No R5 READY plan forged for WAIT. No economic outcome, no entry/stop, no
automatic exclusion of WAIT cases with no basing or a base candidate.
"""

from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen,Request
import json,sys,time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

from research.bs_closed_base_departure_r6 import HYPOTHESES,TFS,closed_spot_ohlcv
from research.bs_r8_original_fast_wait_base_diagnostic import (
    MODEL,SOURCE_MODEL,audit_nonready_closed_base,validate_original_wait_source,
)

FREEZE=ROOT/"research/fixtures/bs_r8_nonready_fast_wait_frozen_source_20261019.json"
DEST=ROOT/"research/fixtures/bs_r8_nonready_fast_wait_base_index_20261019.json"
snapshot=json.loads(FREEZE.read_text())
assert snapshot["model"]==SOURCE_MODEL
rows=snapshot["records"]
if len(rows)!=14 or len({(r["symbol"],r["generation_id"],r["opportunity_id"]) for r in rows})!=14:
    raise ValueError("ORIGINAL_14_FAST_WAIT_SNAPSHOT_REQUIRED")

def fetch(rec,tf,t0):
    end=int(datetime.fromisoformat(t0.replace("Z","+00:00")).timestamp()*1000)
    url="https://data-api.binance.vision/api/v3/klines?"+urlencode({
        "symbol":rec["symbol"],"interval":tf,"endTime":end,"limit":1000,
    })
    err=None
    for i in range(3):
        try:
            with urlopen(Request(url,headers={"User-Agent":"BS-R8-Fast-WAIT-Source-Frozen-DualT0/1.0"}),timeout=13) as rsp:
                raw=json.load(rsp)
            if not isinstance(raw,list) or len(raw)<70:
                raise ValueError("PUBLIC_KLINE_SOURCE_TOO_SHORT")
            return raw
        except Exception as e:
            err=e
            time.sleep((i+1)*.55)
    raise RuntimeError(f"PUBLIC_BINANCE_SOURCE_UNAVAILABLE:{type(err).__name__}:{str(err)[:90]}")

def worker(rec):
    evidence,decision=validate_original_wait_source(rec)
    outputs={}
    for kind,clock in (("SOURCE_FROZEN_EVIDENCE",evidence),("WAIT_DECISION",decision)):
        t0=clock.isoformat()
        frames={}
        source={}
        for tf in TFS:
            raw=fetch(rec,tf,t0)
            frames[tf]=closed_spot_ohlcv(raw,timeframe=tf,t0=t0,generation_id=rec["generation_id"])
            source[tf]={
                "closed_count":len(frames[tf]),
                "last_closed_at":frames[tf].iloc[-1]["close_time"].isoformat(),
                "raw_public_response_sha256":sha256(json.dumps(raw,separators=(",",":")).encode()).hexdigest(),
                "raw_source_fetched_only_up_to_t0":True,
            }
        profiles={}
        for hypo in HYPOTHESES:
            result=audit_nonready_closed_base(row=rec,t0=t0,source_frames=frames,profile=hypo)
            profiles[hypo.name]={
                "detection":result["detection"],
                "candidate_tf":result["candidate_tf"],
                "minutes_since_candidate_evidence_at_t0":result["minutes_since_candidate_evidence_at_t0"],
                "selected_base":result["selected_base"],
                "timeframes_checked":result["timeframes_checked"],
                "demand_zone_certified":False,
                "true_negative_label":False,
                "trade_status_mutation":"NONE",
            }
        outputs[kind]={
            "t0":t0,"source":source,"profiles":profiles,
        }
    return {
        **{k:rec[k] for k in (
            "symbol","generation_id","opportunity_id","lane",
            "qualification_status","qualification_reason_codes",
            "identity_evidence_as_of","identity_frozen_at","qualification_evaluated_at",
            "source_feature_status",
        )},
        "original_entry_stop_not_available_in_this_source":True,
        "original_qualification_status_unchanged":True,
        "source_id_not_canonical_ready":True,
        "views":outputs,
    }

def safe_worker(x):
    try:return worker(x)
    except Exception as e:
        return {
            "symbol":x["symbol"],"generation_id":x["generation_id"],
            "opportunity_id":x["opportunity_id"],"lane":"FAST",
            "qualification_status":x["qualification_status"],
            "status":"SOURCE_REPLAY_UNAVAILABLE",
            "reason":str(e)[:230],
        }
with ThreadPoolExecutor(max_workers=4) as pool:
    results=list(pool.map(safe_worker,rows))
summary={}
for hyp in HYPOTHESES:
    n=hyp.name
    bycut={}
    for kind in ("SOURCE_FROZEN_EVIDENCE","WAIT_DECISION"):
        states=Counter(x["views"][kind]["profiles"][n]["detection"]
                       for x in results if "views" in x)
        bycut[kind]=dict(states)
    transitions=Counter(
        (x["views"]["SOURCE_FROZEN_EVIDENCE"]["profiles"][n]["detection"],
         x["views"]["WAIT_DECISION"]["profiles"][n]["detection"])
        for x in results if "views" in x
    )
    summary[n]={
        "status_at_source_frozen_evidence":bycut["SOURCE_FROZEN_EVIDENCE"],
        "status_at_wait_decision":bycut["WAIT_DECISION"],
        "changes_between_cutoffs":{
            f"{a} -> {b}":c for (a,b),c in sorted(transitions.items())
        },
    }
out={
    "model":MODEL,"original_status_snapshot_model":SOURCE_MODEL,
    "authority":"RESEARCH_ONLY","sample_selected_n":len(rows),
    "selected_from_original_frozen_fast_wait_status_only":True,
    "original_source_freeze_sha256":sha256(FREEZE.read_bytes()).hexdigest(),
    "no_true_negative_label":True,
    "not_comparable_cohort_timing_with_R7_READY_34":True,
    "all_samples_FAST_with_exact_generation_opportunity":True,
    "no_entry_stop_or_support_comparisons":True,
    "no_future_trade_outcomes_accessed":True,
    "no_production_mutations":True,
    "replayed_success_n":sum("views" in x for x in results),
    "unavailable_n":sum("views" not in x for x in results),
    "profiles_summary":summary,
    "rows":results,
}
full=out.pop("rows")
parts=[]
for idx,(a,b) in enumerate(((0,7),(7,14)),1):
    filename=f"bs_r8_nonready_fast_wait_base_part{idx}_20261019.json"
    packet={"model":MODEL,"part_index":idx,"rows":full[a:b]}
    raw=(json.dumps(packet,indent=2,ensure_ascii=False)+"\n").encode()
    (DEST.parent/filename).write_bytes(raw)
    parts.append({"file":filename,"row_count":b-a,"sha256":sha256(raw).hexdigest()})
out["part_files"]=parts
DEST.write_text(json.dumps(out,indent=2,ensure_ascii=False)+"\n")
print("R8_SELECTED",len(results),"SUCCESS",out["replayed_success_n"],"UNAVAILABLE",out["unavailable_n"],"INDEX_SHA",sha256(DEST.read_bytes()).hexdigest())
for x in results:
    if "views" not in x:print("UNAVAILABLE",x["symbol"],x["reason"][:100])
    else:
        v=x["views"]
        print("CASE",x["symbol"],x["qualification_status"],
              "MID_AT_FROZEN",v["SOURCE_FROZEN_EVIDENCE"]["profiles"]["HYPOTHESIS_MID_UNCALIBRATED"]["detection"],
              "MID_AT_WAIT",v["WAIT_DECISION"]["profiles"]["HYPOTHESIS_MID_UNCALIBRATED"]["detection"])
for k,v in summary.items():print("PROFILE",k,v)
