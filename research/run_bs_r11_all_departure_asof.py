from __future__ import annotations
"""R11 source-bound all R6 MID base variants (including invalidated ones).

Same exact 62 R10 observations, public original T0 5m+1m kline source SHA.
No new outcome labels or trading decision; one departure candle can have
multiple overlapping base anchors / interpretations.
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
from research.bs_r11_all_departure_survivor_audit import MODEL,analyze_all_original_departures
from research.bs_r7_base_quality_audit import load_and_verify_r7
from research.bs_entry_sl_support_demand_base_r5 import load_split_r5_receipt
from research.bs_r9_spot_taker_buy_departure import load_verified_r9_receipt
from research.bs_r10_post_departure_retest import load_verified_r10_receipt

F=ROOT/"research/fixtures"
R5=F/"bs_entry_sl_support_demand_base_r5_20261019.json"
R7=F/"bs_r7_original34_base_departure_index_20261019.json"
R8=F/"bs_r8_nonready_fast_wait_base_index_20261019.json"
RF=F/"bs_r8_nonready_fast_wait_frozen_source_20261019.json"
R9=F/"bs_r9_source_matched_taker_flow_index_20261019.json"
R10=F/"bs_r10_post_departure_retest_index_20261019.json"
OUT=F/"bs_r11_all_base_variants_index_20261019.json"
MID="HYPOTHESIS_MID_UNCALIBRATED"

ready=load_and_verify_r7(R7,load_split_r5_receipt(R5)["rows"])["rows"]
r8index=json.loads(R8.read_text())
r8=[]
for i,p in enumerate(r8index["part_files"],1):
    path=F/p["file"]
    if sha256(path.read_bytes()).hexdigest()!=p["sha256"]:
        raise ValueError("R8_PART_SHA_DRIFT")
    part=json.loads(path.read_text())
    if part["part_index"]!=i:raise ValueError("R8_PART_ORDER_DRIFT")
    r8+=part["rows"]
r9=load_verified_r9_receipt(
    R9,original_r7_rows=ready,original_r8_rows=r8,
    original_r7_sha256=sha256(R7.read_bytes()).hexdigest(),
    original_r8_sha256=sha256(R8.read_bytes()).hexdigest(),
    original_r8_freeze_sha256=sha256(RF.read_bytes()).hexdigest(),
)
r10=load_verified_r10_receipt(
    R10,original_r9_rows=r9["rows"],
    original_r9_sha256=sha256(R9.read_bytes()).hexdigest(),
    original_r7_sha256=sha256(R7.read_bytes()).hexdigest(),
    original_r8_sha256=sha256(R8.read_bytes()).hexdigest(),
)
r10ids={(x["cohort"],x["id"],x["clock_kind"]) for x in r10["rows"]}
ready_by={x["signal_id"]:x for x in ready}
wait_by={(x["generation_id"],x["opportunity_id"]):x for x in r8}
jobs=[]
for prev in r9["rows"]:
    key=(prev["cohort"],prev["id"],prev["clock_kind"])
    if key not in r10ids:raise ValueError("R10_ORIGINAL_MEMBER_CHANGED")
    if prev["cohort"]=="ORIGINAL_READY_34":
        r=ready_by[prev["id"]]
        profile=r["profiles"][MID]
        source=r["source"]
    else:
        r=wait_by[(prev["generation_id"],prev["opportunity_id"])]
        view=r["views"][prev["clock_kind"]]
        profile=view["profiles"][MID]
        source=view["source"]
    base=profile.get("base",profile.get("selected_base"))
    jobs.append({
        "identity":{k:prev[k] for k in (
            "cohort","id","symbol","generation_id","opportunity_id",
            "cutoff","clock_kind","original_state",
        )},
        "source_hashes":{tf:source[tf]["raw_public_response_sha256"] for tf in ("5m","1m")},
        "selected":{"base":base,"candidate_tf":profile.get("candidate_tf")},
    })
if len(jobs)!=62:raise ValueError("R11_REQUIRES_62_EXACT_ORIGINAL_CUTOFF_OBSERVATIONS")

def fetch(j):
    x=j["identity"]
    end=int(datetime.fromisoformat(x["cutoff"].replace("Z","+00:00")).timestamp()*1000)
    raws={}
    for tf in ("5m","1m"):
        url="https://data-api.binance.vision/api/v3/klines?"+urlencode({
            "symbol":x["symbol"],"interval":tf,"endTime":end,"limit":1000,
        })
        problem=None
        for attempt in range(3):
            try:
                with urlopen(Request(url,headers={
                    "User-Agent":"BS-R11-Frozen-AsOf-All-BaseVariants-ReadOnly/1.0",
                }),timeout=17) as f:
                    raw=json.load(f)
                if not isinstance(raw,list) or len(raw)<70:
                    raise ValueError("PUBLIC_SPOT_KLINE_TOO_SHORT")
                raws[tf]=raw
                break
            except Exception as e:
                problem=e
                time.sleep(.6*(attempt+1))
        if tf not in raws:
            return {"identity":x,"status":"SOURCE_UNAVAILABLE",
                    "reason":str(problem)[:160]}
        time.sleep(.08)  # bounded shared-IP budget, public Spot only
    try:
        audit=analyze_all_original_departures(
            row_identity=x,cutoff=x["cutoff"],raw_by_tf=raws,
            expected_source_sha_by_tf=j["source_hashes"],
            original_selected=j["selected"],
        )
        return {"identity":x,"status":"ALL_CANDIDATE_VARIANTS_AUDITED","audit":audit}
    except Exception as e:
        return {"identity":x,"status":"EVIDENCE_REJECTED",
                "reason":str(e)[:240]}

with ThreadPoolExecutor(max_workers=3) as pool:
    results=list(pool.map(fetch,jobs))
fail=[r for r in results if r["status"]!="ALL_CANDIDATE_VARIANTS_AUDITED"]
if fail:
    print("UNVERIFIED",[(x["identity"]["symbol"],x["identity"]["clock_kind"],x["status"],x.get("reason")) for x in fail][:20])
    raise RuntimeError("R11_INCOMPLETE_OR_INVALID_ASOF_SOURCE_NO_FINAL_RECEIPT")
totals={}
for cohort,clock in (
    ("ORIGINAL_READY_34","ORIGINAL_READY"),
    ("ORIGINAL_FAST_WAIT_14","SOURCE_FROZEN_EVIDENCE"),
    ("ORIGINAL_FAST_WAIT_14","WAIT_DECISION"),
):
    sel=[r for r in results if r["identity"]["cohort"]==cohort and r["identity"]["clock_kind"]==clock]
    a=[r["audit"] for r in sel]
    events=[x for r in a for x in r["departure_events"]]
    tf=[x for r in a for x in r["timeframes"].values()]
    totals[cohort+"/"+clock]={
        "original_observations":len(sel),
        "distinct_tf_departure_events_including_invalidated":len(events),
        "raw_base_anchor_variants":sum(e["variant_count"] for e in events),
        "invalidated_raw_base_anchor_variants":sum(e["invalidated_variant_count"] for e in events),
        "surviving_raw_base_anchor_variants":sum(e["surviving_variant_count"] for e in events),
        "events_all_base_variants_invalidated":sum(e["disposition"]=="ALL_BASE_VARIANTS_INVALIDATED" for e in events),
        "events_mixed_anchor_invalidation":sum(e["disposition"]=="MIXED_BY_BASE_ANCHOR" for e in events),
        "events_no_base_variant_invalidated":sum(e["disposition"]=="NO_BASE_VARIANT_INVALIDATED" for e in events),
        "events_with_any_retest_variant":sum(e["any_retest_candidate_variant_count"]>0 for e in events),
        "events_with_any_reaction_variant":sum(e["any_retest_next_close_above_base_variant_count"]>0 for e in events),
        "raw_base_only_windows":sum(x["raw_base_only_candidates"] for x in tf),
        "share_of_independent_trading_episodes":"UNAVAILABLE_OVERLAPPING_BASE_WINDOWS_AND_TFS",
        "certified_demand_zones":0,"trade_vetoes":0,
    }
# Split into parts by ORIGINAL observation (not by event) for SHA-bound replay.
index={
    "model":MODEL,"authority":"RESEARCH_ONLY",
    "original_R7_index_sha256":sha256(R7.read_bytes()).hexdigest(),
    "original_R8_index_sha256":sha256(R8.read_bytes()).hexdigest(),
    "original_R9_index_sha256":sha256(R9.read_bytes()).hexdigest(),
    "original_R10_index_sha256":sha256(R10.read_bytes()).hexdigest(),
    "profile":"HYPOTHESIS_MID_UNCALIBRATED",
    "source":"BINANCE_SPOT_PUBLIC_5M_1M_CLOSED_ASOF_ORIGINAL_READY_WAIT",
    "observation_count":62,"unique_original_identities":48,
    "actual_two_tf_source_reads":len(results)*2,
    "all_pre_T0_invalidated_base_variants_included":True,
    "source_raw_sha_same_as_R7_R8":True,
    "no_future_outcomes":True,"not_independent_sample":True,
    "no_canonical_behavior_change":True,
    "summary":totals,
}
parts=[]
for i,(first,last) in enumerate(((0,31),(31,62)),1):
    name=f"bs_r11_all_base_variants_part{i}_20261019.json"
    obj={"model":MODEL,"part_index":i,"rows":results[first:last]}
    blob=(json.dumps(obj,indent=2,ensure_ascii=False)+"\n").encode()
    (OUT.parent/name).write_bytes(blob)
    parts.append({"file":name,"row_count":last-first,
                  "bytes":len(blob),"sha256":sha256(blob).hexdigest()})
index["part_files"]=parts
OUT.write_text(json.dumps(index,indent=2,ensure_ascii=False)+"\n")
print("R11_SOURCE_COMPLETE",len(results),"REQUESTS",len(results)*2,
      "INDEX_SHA256",sha256(OUT.read_bytes()).hexdigest(),flush=True)
print("SIZES",[(x["file"],x["bytes"]) for x in parts],flush=True)
for k,v in totals.items():print("GROUP",k,v,flush=True)
for row in results:
    if row["identity"]["cohort"]=="ORIGINAL_READY_34" and row["identity"]["id"] in {
        "BSP-47384c0a662558797f5c88c8",
        "BSP-d300b5f8c744c2858d2b5b99",
        "BSP-a5d12c5d728e2790c3c5620d",
        "BSP-a8463610be2db89b46e48f7b",
    }:
        a=row["audit"]
        print("CASE",row["identity"]["symbol"],row["identity"]["id"],
              "per_tf",{k:(v["distinct_departure_candle_events"],v["invalidated_base_variants"],v["noninvalidated_base_variants"]) for k,v in a["timeframes"].items()},flush=True)
