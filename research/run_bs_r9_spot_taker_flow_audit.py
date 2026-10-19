from __future__ import annotations
"""R9: exact source-hash-matched Binance Spot taker-buy quote evidence.

Use original MID candidates only, original time (READY or WAIT at 2 cutoffs).
No price outcomes, classification tuning, new filter, or account API.
"""
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from statistics import median
from urllib.parse import urlencode
from urllib.request import urlopen,Request
import json,sys,time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from research.bs_r9_spot_taker_buy_departure import MODEL,audit_taker_share_on_departure
from research.bs_r7_base_quality_audit import load_and_verify_r7
from research.bs_entry_sl_support_demand_base_r5 import load_split_r5_receipt
R=ROOT/"research/fixtures"
R5=R/"bs_entry_sl_support_demand_base_r5_20261019.json"
R7=R/"bs_r7_original34_base_departure_index_20261019.json"
R8=R/"bs_r8_nonready_fast_wait_base_index_20261019.json"
FREEZE=R/"bs_r8_nonready_fast_wait_frozen_source_20261019.json"
OUT=R/"bs_r9_source_matched_taker_flow_index_20261019.json"
MID="HYPOTHESIS_MID_UNCALIBRATED"

ready=load_and_verify_r7(R7,load_split_r5_receipt(R5)["rows"])["rows"]
r8_index=json.loads(R8.read_text())
freeze=json.loads(FREEZE.read_text())
if sha256(FREEZE.read_bytes()).hexdigest()!=r8_index["original_source_freeze_sha256"]:
    raise ValueError("ORIGINAL_WAIT_FREEZE_SHA_DRIFT")
wait=[]
for idx,meta in enumerate(r8_index["part_files"],1):
    path=R/meta["file"]
    if sha256(path.read_bytes()).hexdigest()!=meta["sha256"]:
        raise ValueError("R8_SOURCE_PART_SHA_DRIFT")
    data=json.loads(path.read_text())
    if data["part_index"]!=idx:raise ValueError("R8_SOURCE_PART_ORDER_CHANGED")
    wait+=data["rows"]
original_wait={
    (q["symbol"],q["generation_id"],q["opportunity_id"]):q
    for q in freeze["records"]
}
if len(ready)!=34 or len(wait)!=14 or len(original_wait)!=14:
    raise ValueError("ORIGINAL_COHORT_SIZE_CHANGED")
tasks=[]
skip={}
for r in ready:
    mid=r["profiles"][MID]
    tf=mid["candidate_tf"]
    cand=mid["base"]
    if cand and cand.get("departure_closed_at"):
        tasks.append({
            "cohort":"ORIGINAL_READY_34","symbol":r["symbol"],
            "id":r["signal_id"],"generation_id":r["generation_id"],
            "opportunity_id":r["opportunity_id"],"plan_hash":r["plan_hash"],
            "cutoff":r["ready_at"],"clock_kind":"ORIGINAL_READY",
            "tf":tf,"source_sha":r["source"][tf]["raw_public_response_sha256"],
            "candidate":cand,
            "original_state":"CANONICAL_READY",
        })
    else:
        skip[("ORIGINAL_READY_34",r["signal_id"],"ORIGINAL_READY")]=(
            "BASE_ONLY_NO_DEPARTURE" if cand else "NO_BASE_CANDIDATE")
for r in wait:
    k=(r["symbol"],r["generation_id"],r["opportunity_id"])
    f=original_wait.get(k)
    if not f or f["qualification_status"]!=r["qualification_status"]:
        raise ValueError("NONREADY_ORIGINAL_EXACT_JOIN_BROKEN")
    for kind in ("SOURCE_FROZEN_EVIDENCE","WAIT_DECISION"):
        view=r["views"][kind]
        mid=view["profiles"][MID]
        tf=mid["candidate_tf"]
        cand=mid["selected_base"]
        case={
            "cohort":"ORIGINAL_FAST_WAIT_14","symbol":r["symbol"],
            "id":r["generation_id"]+"_"+r["opportunity_id"],
            "generation_id":r["generation_id"],"opportunity_id":r["opportunity_id"],
            "cutoff":view["t0"],"clock_kind":kind,
            "original_state":r["qualification_status"],
        }
        if cand and cand.get("departure_closed_at"):
            tasks.append({
                **case, "tf":tf,
                "source_sha":view["source"][tf]["raw_public_response_sha256"],
                "candidate":cand,
            })
        else:
            skip[(case["cohort"],case["id"],kind)]=(
                "BASE_ONLY_NO_DEPARTURE" if cand else "NO_BASE_CANDIDATE")

def fetch(job):
    end_ms=int(datetime.fromisoformat(job["cutoff"].replace("Z","+00:00")).timestamp()*1000)
    url="https://data-api.binance.vision/api/v3/klines?"+urlencode({
        "symbol":job["symbol"],"interval":job["tf"],"endTime":end_ms,"limit":1000})
    err=None
    for attempt in range(3):
        try:
            with urlopen(Request(url,headers={"User-Agent":"BS-R9-AsOf-Spot-TakerShare-Research-ReadOnly/1.0"}),timeout=15) as rsp:
                bars=json.load(rsp)
            if not isinstance(bars,list):raise ValueError("BINANCE_SOURCE_NOT_LIST")
            evidence=audit_taker_share_on_departure(
                raw_klines=bars,expected_source_sha256=job["source_sha"],
                candidate=job["candidate"],cutoff=job["cutoff"],
                timeframe=job["tf"],
            )
            return {
                **{k:job[k] for k in ("cohort","symbol","id","generation_id","opportunity_id",
                                      "cutoff","clock_kind","original_state")},
                "status":"TAKER_SHARE_OBSERVED","evidence":evidence,
            }
        except ValueError as ex:
            # Fail closed on provenance/data contract mismatches.
            return {**{k:job[k] for k in ("cohort","symbol","id","clock_kind")},
                    "status":"REPLAY_REJECTED","reason":str(ex)[:160]}
        except Exception as ex:
            err=ex
            time.sleep(.7*(attempt+1))
    return {**{k:job[k] for k in ("cohort","symbol","id","clock_kind")},
            "status":"SOURCE_UNAVAILABLE","reason":str(err)[:160]}

with ThreadPoolExecutor(max_workers=4) as ex:
    observations=list(ex.map(fetch,tasks))
if any(r["status"]!="TAKER_SHARE_OBSERVED" for r in observations):
    print("REPLAY_REJECTED",[(x["symbol"],x["status"],x.get("reason")) for x in observations if x["status"]!="TAKER_SHARE_OBSERVED"])
    raise RuntimeError("UNVERIFIED_SOURCE_FLOW_NO_FULL_COHORT_INDEX_COMMITTED")

# Write one row per original observation (including no-base, which is not an error).
bykey={(x["cohort"],x["id"],x["clock_kind"]):x for x in observations}
packet_rows=[]
for r in ready:
    key=("ORIGINAL_READY_34",r["signal_id"],"ORIGINAL_READY")
    v=bykey.get(key)
    packet_rows.append(v or {
        "cohort":key[0],"symbol":r["symbol"],"id":key[1],
        "generation_id":r["generation_id"],"opportunity_id":r["opportunity_id"],
        "clock_kind":key[2],"cutoff":r["ready_at"],
        "original_state":"CANONICAL_READY","status":skip[key],"evidence":None,
    })
for r in wait:
    ident=r["generation_id"]+"_"+r["opportunity_id"]
    for kind in ("SOURCE_FROZEN_EVIDENCE","WAIT_DECISION"):
        key=("ORIGINAL_FAST_WAIT_14",ident,kind)
        v=bykey.get(key)
        packet_rows.append(v or {
            "cohort":key[0],"symbol":r["symbol"],"id":key[1],
            "generation_id":r["generation_id"],"opportunity_id":r["opportunity_id"],
            "clock_kind":key[2],"cutoff":r["views"][kind]["t0"],
            "original_state":r["qualification_status"],
            "status":skip[key],"evidence":None,
        })
if len(packet_rows)!=62 or len(set((x["cohort"],x["id"],x["clock_kind"]) for x in packet_rows))!=62:
    raise ValueError("R9_EXACT_34_PLUS_14_TIMES2_OBSERVATIONS_REQUIRED")
summary={}
for cohort,clock in [
    ("ORIGINAL_READY_34","ORIGINAL_READY"),
    ("ORIGINAL_FAST_WAIT_14","SOURCE_FROZEN_EVIDENCE"),
    ("ORIGINAL_FAST_WAIT_14","WAIT_DECISION"),
]:
    cases=[x for x in packet_rows if x["cohort"]==cohort and x["clock_kind"]==clock]
    yes=[x["evidence"] for x in cases if x["status"]=="TAKER_SHARE_OBSERVED"]
    shares=[x["departure_taker_buy_quote_share"] for x in yes]
    delta=[x["departure_minus_prior20_taker_share"] for x in yes if x["departure_minus_prior20_taker_share"] is not None]
    summary[cohort+"/"+clock]={
        "selected_cases":len(cases),
        "with_candidate_departure_and_verified_volume":len(yes),
        "no_departure_or_no_base":len(cases)-len(yes),
        "taker_buy_share_above_50pct_count":sum(x["departure_taker_buy_share_above_half"] for x in yes),
        "taker_buy_share_at_or_below_50pct_count":sum(not x["departure_taker_buy_share_above_half"] for x in yes),
        "median_departure_taker_buy_share":round(median(shares),6) if shares else None,
        "median_delta_from_prior20_taker_share":round(median(delta),6) if delta else None,
        "candidate_certified_demand_count":0,
    }
index={
    "model":MODEL,"authority":"RESEARCH_ONLY",
    "source_R7_index_sha256":sha256(R7.read_bytes()).hexdigest(),
    "source_R8_index_sha256":sha256(R8.read_bytes()).hexdigest(),
    "source_R8_frozen_identity_sha256":sha256(FREEZE.read_bytes()).hexdigest(),
    "no_trade_outcomes_read":True,
    "same_mid_uncalibrated_candidate_selection":True,
    "not_matched_independent_holdout":True,
    "not_certified_demand":True,
    "no_production_mutations":True,
    "original_ready_count":34,"original_wait_count":14,
    "wait_cutoff_count":2,"observation_count":len(packet_rows),
    "verified_source_request_count":len(observations),
    "summary":summary,
}
parts=[]
for i,(a,b) in enumerate(((0,31),(31,62)),1):
    filename=f"bs_r9_source_matched_taker_flow_part{i}_20261019.json"
    blob=(json.dumps({"model":MODEL,"part_index":i,
                      "rows":packet_rows[a:b]},indent=2,ensure_ascii=False)+"\n").encode()
    (OUT.parent/filename).write_bytes(blob)
    parts.append({"file":filename,"row_count":b-a,"sha256":sha256(blob).hexdigest()})
index["part_files"]=parts
OUT.write_text(json.dumps(index,indent=2,ensure_ascii=False)+"\n")
print("R9_62_COMPLETE",len(packet_rows),"VERIFIED_FETCH",len(observations),"INDEX_SHA",sha256(OUT.read_bytes()).hexdigest(),flush=True)
for k,v in summary.items():print("GROUP",k,v,flush=True)
for r in packet_rows:
    if r["cohort"]=="ORIGINAL_READY_34" and r["symbol"] in ("GMXUSDT","GTCUSDT","AMPUSDT","EDUUSDT"):
        print("CASE",r["symbol"],r["status"],r["evidence"]["departure_taker_buy_quote_share"] if r["evidence"] else None,flush=True)
