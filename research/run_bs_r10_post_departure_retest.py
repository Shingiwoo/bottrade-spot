from __future__ import annotations

"""R10: 62 prior source-locked cutoff observations; retest on same 54 departures.

All source prices closed before original READY/WAIT cutoff; no future fills.
Retest and next-close evidence are DESCRIPTIVE, not an entry gate.
"""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request,urlopen
import json,sys,time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from research.bs_r10_post_departure_retest import MODEL,analyze_retest_after_departure
from research.bs_r9_spot_taker_buy_departure import load_verified_r9_receipt
from research.bs_r7_base_quality_audit import load_and_verify_r7
from research.bs_entry_sl_support_demand_base_r5 import load_split_r5_receipt

F=ROOT/"research/fixtures"
R7=F/"bs_r7_original34_base_departure_index_20261019.json"
R8=F/"bs_r8_nonready_fast_wait_base_index_20261019.json"
FREEZE=F/"bs_r8_nonready_fast_wait_frozen_source_20261019.json"
R9=F/"bs_r9_source_matched_taker_flow_index_20261019.json"
OUT=F/"bs_r10_post_departure_retest_index_20261019.json"
MID="HYPOTHESIS_MID_UNCALIBRATED"

r7=load_and_verify_r7(R7,load_split_r5_receipt(F/"bs_entry_sl_support_demand_base_r5_20261019.json")["rows"])["rows"]
r8i=json.loads(R8.read_text());r8=[]
for part in r8i["part_files"]:
    blob=(F/part["file"]).read_bytes()
    if sha256(blob).hexdigest()!=part["sha256"]:raise ValueError("R8_SOURCE_HASH_DRIFT")
    r8+=json.loads(blob)["rows"]
r9=load_verified_r9_receipt(
    R9,original_r7_rows=r7,original_r8_rows=r8,
    original_r7_sha256=sha256(R7.read_bytes()).hexdigest(),
    original_r8_sha256=sha256(R8.read_bytes()).hexdigest(),
    original_r8_freeze_sha256=sha256(FREEZE.read_bytes()).hexdigest(),
)
lookup_ready={r["signal_id"]:r for r in r7}
lookup_wait={(r["generation_id"],r["opportunity_id"]):r for r in r8}
sourcejobs=[]
for row in r9["rows"]:
    if row["status"]!="TAKER_SHARE_OBSERVED":continue
    if row["cohort"]=="ORIGINAL_READY_34":
        sample=lookup_ready[row["id"]]
        candidate=sample["profiles"][MID]["base"]
    else:
        sample=lookup_wait[(row["generation_id"],row["opportunity_id"])]
        candidate=sample["views"][row["clock_kind"]]["profiles"][MID]["selected_base"]
    evidence=row["evidence"]
    if not candidate or candidate["departure_closed_at"]!=evidence["departure_closed_at"]:
        raise ValueError("R10_ORIGINAL_SELECTED_CANDIDATE_LINK_INVALID")
    sourcejobs.append({"row":row,"candidate":candidate})

def fetch(obj):
    r=obj["row"];candidate=obj["candidate"]
    source=r["evidence"];tf=source["source_tf"]
    end_ms=int(datetime.fromisoformat(r["cutoff"].replace("Z","+00:00")).timestamp()*1000)
    url="https://data-api.binance.vision/api/v3/klines?"+urlencode({
        "symbol":r["symbol"],"interval":tf,"endTime":end_ms,"limit":1000,
    })
    err=None
    for attempt in range(3):
        try:
            with urlopen(Request(url,headers={"User-Agent":"BS-R10-Closed-Retest-SourceOnly/1.0"}),timeout=14) as res:
                raw=json.load(res)
            v=analyze_retest_after_departure(
                raw_klines=raw,source_sha256=source["raw_source_sha256"],
                candidate=candidate,cutoff=r["cutoff"],timeframe=tf,
            )
            return {**{k:r[k] for k in ("cohort","symbol","id","generation_id",
                   "opportunity_id","cutoff","clock_kind","original_state")},
                    "source_status":"REPLAYED","retest":v}
        except ValueError as e:
            return {**{k:r[k] for k in ("cohort","symbol","id","clock_kind")},
                    "source_status":"REJECTED_CONTRACT","reason":str(e)[:180]}
        except Exception as e:
            err=e
            time.sleep(.65*(attempt+1))
    return {**{k:r[k] for k in ("cohort","symbol","id","clock_kind")},
            "source_status":"UNAVAILABLE","reason":str(err)[:180]}

with ThreadPoolExecutor(max_workers=5) as pool:
    replay=list(pool.map(fetch,sourcejobs))
if any(v["source_status"]!="REPLAYED" for v in replay):
    print("ERRORS",[(v["symbol"],v["source_status"],v.get("reason")) for v in replay if v["source_status"]!="REPLAYED"],flush=True)
    raise RuntimeError("R10_INCOMPLETE_RETEST_SOURCE_NOT_CERTIFIABLE")
bykey={(v["cohort"],v["id"],v["clock_kind"]):v for v in replay}
rows=[]
for old in r9["rows"]:
    key=(old["cohort"],old["id"],old["clock_kind"])
    if old["status"]=="TAKER_SHARE_OBSERVED":
        v=bykey[key]
    else:
        v={**{k:old[k] for k in ("cohort","symbol","id","generation_id",
                    "opportunity_id","cutoff","clock_kind","original_state")},
           "source_status":old["status"],"retest":None}
    rows.append(v)
if len(rows)!=62 or len(replay)!=54:
    raise ValueError("R10_COHORT_SIZE_MISMATCH")
summary={}
for cohort,clock in (
    ("ORIGINAL_READY_34","ORIGINAL_READY"),
    ("ORIGINAL_FAST_WAIT_14","SOURCE_FROZEN_EVIDENCE"),
    ("ORIGINAL_FAST_WAIT_14","WAIT_DECISION"),
):
    samples=[x for x in rows if x["cohort"]==cohort and x["clock_kind"]==clock]
    exact=[x["retest"] for x in samples if x["retest"] is not None]
    status=Counter(x["status"] for x in exact)
    summary[cohort+"/"+clock]={
        "original_observations":len(samples),
        "original_departure_candidates_replayed":len(exact),
        "no_original_departure_candidate":len(samples)-len(exact),
        "retest_status_counts":dict(status),
        "any_retest_count":sum(x["post_departure_closed_retest_bar_count"]>0 for x in exact),
        "no_retest_count":sum(x["post_departure_closed_retest_bar_count"]==0 for x in exact),
        "with_next_closed_bar_above_base_count":sum(x["post_departure_next_closed_above_base_count"]>0 for x in exact),
        "with_wick_below_base_count":sum(x["post_departure_wick_below_base_count"]>0 for x in exact),
        "close_below_base_count":sum(x["post_departure_close_below_base_count"]>0 for x in exact),
        "only_conditional_on_existing_R6_active_candidates":True,
        "demand_certified_count":0,
    }
out={
 "model":MODEL,"authority":"RESEARCH_ONLY",
 "original_R9_index_sha256":sha256(R9.read_bytes()).hexdigest(),
 "original_R7_index_sha256":sha256(R7.read_bytes()).hexdigest(),
 "original_R8_index_sha256":sha256(R8.read_bytes()).hexdigest(),
 "cohort_ready":34,"cohort_wait":14,"wait_cutoffs":2,
 "observation_count":62,"verified_original_selected_departures":len(replay),
 "independent_support_validation":False,
 "preselected_no_close_below_base_tautology_acknowledged":True,
 "no_future_outcomes":True,"no_production_change":True,
 "comparison_matched_or_outcome_blind":False,
 "status_summary":summary,
}
parts=[]
for ix,(a,b) in enumerate(((0,31),(31,62)),1):
    file=f"bs_r10_post_departure_retest_part{ix}_20261019.json"
    blob=(json.dumps({"model":MODEL,"part_index":ix,"rows":rows[a:b]},indent=2,ensure_ascii=False)+"\n").encode()
    (OUT.parent/file).write_bytes(blob)
    parts.append({"file":file,"row_count":b-a,"sha256":sha256(blob).hexdigest()})
out["part_files"]=parts
OUT.write_text(json.dumps(out,indent=2,ensure_ascii=False)+"\n")
print("R10_COMPLETED",len(rows),"RETEST_FETCH",len(replay),"INDEX_SHA",sha256(OUT.read_bytes()).hexdigest(),flush=True)
for name,s in summary.items():print("GROUP",name,s,flush=True)
for item in rows:
    if item["symbol"] in ("GMXUSDT","GTCUSDT","AMPUSDT","EDUUSDT") and item["cohort"]=="ORIGINAL_READY_34":
        r=item["retest"]
        if r:print("CASE",item["symbol"],item["id"],r["status"],"touch",r["post_departure_closed_retest_bar_count"],"react",r["post_departure_next_closed_above_base_count"],"wick_below",r["post_departure_wick_below_base_count"],flush=True)
