from __future__ import annotations

"""R7 descriptive-only expansion of existing R6 candidate evidence to all 34 frozen READY.

Cohort is PREEXISTING R5/R6 (not an independent outcome-blind holdout).
Only exchange public closed 5m/1m OHLCV as-of original READY.
"""

from collections import Counter
from statistics import median
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import json
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from research.bs_entry_sl_support_demand_base_r5 import load_split_r5_receipt
from research.bs_closed_base_departure_r6 import (
    MODEL as DETECTOR, HYPOTHESES, TFS, closed_spot_ohlcv, audit_base_demand_at_t0,
)

MODEL="BS_R7_ORIGINAL_34_BASE_DEPARTURE_SENSITIVITY_V1"
LOCK=ROOT/"research/fixtures/bs_entry_sl_support_demand_base_r5_20261019.json"
R6=ROOT/"research/fixtures/bs_r6_base_departure_four_original_ready_20261019.json"
OUT=ROOT/"research/fixtures/bs_r7_original34_base_departure_index_20261019.json"
frozen=load_split_r5_receipt(LOCK)
cohort=frozen["rows"]
if len(cohort)!=34 or len({r["signal_id"] for r in cohort})!=34:
    raise ValueError("LOCKED_34_READY_COHORT_REQUIRED")
original_four=json.loads(R6.read_text())
prior={r["signal_id"]:r for r in original_four["rows"]}
if len(prior)!=4 or not set(prior)<=set(r["signal_id"] for r in cohort):
    raise ValueError("FOUR_R6_CONTROL_CASES_CHANGED")

def fetch(row,tf):
    end_ms=int(datetime.fromisoformat(row["ready_at"].replace("Z","+00:00")).timestamp()*1000)
    url="https://data-api.binance.vision/api/v3/klines?"+urlencode({
        "symbol":row["symbol"],"interval":tf,"endTime":end_ms,"limit":1000,
    })
    last=None
    for attempt in range(3):
        try:
            with urlopen(Request(url,headers={
                "User-Agent":"BS-R7-Frozen34-AsOfClosed-BasingAudit/1.0",
            }),timeout=13) as rsp:
                data=json.load(rsp)
            if not isinstance(data,list) or len(data)<70:
                raise ValueError("BINANCE_SOURCE_TOO_SHORT")
            return data
        except Exception as exc:
            last=exc
            time.sleep(.75*(attempt+1))
    raise RuntimeError(f"PUBLIC_MARKET_SOURCE_UNAVAILABLE:{type(last).__name__}:{str(last)[:110]}")

def task(row):
    signal=row["signal_id"]
    try:
        frames={}
        sources={}
        for tf in TFS:
            raw=fetch(row,tf)
            frame=closed_spot_ohlcv(raw,timeframe=tf,t0=row["ready_at"],
                                    generation_id=row["generation_id"])
            sources[tf]={
                "closed_bars":len(frame),
                "last_closed_at":frame.iloc[-1]["close_time"].isoformat(),
                "raw_public_response_sha256":sha256(json.dumps(raw,separators=(",",":")).encode()).hexdigest(),
            }
            frames[tf]=frame
        summaries={}
        for hypo in HYPOTHESES:
            result=audit_base_demand_at_t0(
                original_r5=row,closed_child_frames=frames,profile=hypo,
            )
            c=result["base_candidate"]
            summaries[hypo.name]={
                "demand_zone_status":result["demand_zone_status"],
                "basing_area_status":result["basing_area_status"],
                "candidate_tf":result["candidate_tf"],
                "minutes_since_candidate_evidence_at_t0":result["minutes_since_candidate_evidence_at_t0"],
                "entry_position_vs_base":result["entry_position_vs_base"],
                "sl_position_vs_base":result["sl_position_vs_base"],
                "entry_sl_spans_entire_base":result["entry_sl_spans_entire_base"],
                "source_support_zone_overlap":result["source_support_zone_overlap"],
                "base":None if c is None else {
                    k:c.get(k) for k in (
                        "base_start_at","base_end_at","base_bottom","base_top",
                        "base_width_pct","width_vs_prior_median_true_range",
                        "separated_low_touch_count","departure_closed_at",
                        "departure_quote_volume_ratio","departure_above_base_pct",
                        "invalidated_after_departure","first_invalidating_closed_at",
                    )
                },
                "timeframes_checked":result["timeframes_checked"],
                "certified_demand_flow":False,
                "trade_ready_action":"NONE",
            }
        return {
            "signal_id":signal,"symbol":row["symbol"],
            "generation_id":row["generation_id"],"opportunity_id":row["opportunity_id"],
            "plan_hash":row["plan_hash"],"ready_at":row["ready_at"],
            "original_entry_reference":row["original_entry_reference"],
            "original_execution_sl":row["original_execution_sl"],
            "source_support_zone_status":row["support_zone_status"],
            "source_support_zone":row["support_zone"],
            "source":sources,"profiles":summaries,
            "original_sl_modified":False,"demand_flow_certified":False,
        }
    except Exception as exc:
        return {
            "signal_id":signal,"symbol":row["symbol"],
            "ready_at":row["ready_at"],"status":"REPLAY_UNAVAILABLE",
            "reason":str(exc)[:220],
        }

with ThreadPoolExecutor(max_workers=5) as pool:
    rows=list(pool.map(task,cohort))
counts=Counter(x.get("status","REPLAYED") for x in rows)
if counts.get("REPLAY_UNAVAILABLE",0):
    print("R7_ERROR",dict(counts),[(x["symbol"],x.get("reason")) for x in rows if x.get("status")],flush=True)
    raise RuntimeError("R7_COHORT_PARTIAL_FAIL_NO_RECEIPT_FINALIZED")
# Old four are same frozen source: if Binance historical responses changed, don't
# silently claim reproducibility for those original R6 receipt samples.
drift=[]
for new in rows:
    old=prior.get(new["signal_id"])
    if old:
        for tf in TFS:
            if new["source"][tf]["raw_public_response_sha256"] != old["closed_market_source"][tf]["raw_public_response_sha256"]:
                drift.append(f"{new['signal_id']}:{tf}")
summary={}
for hypo in HYPOTHESES:
    name=hypo.name
    sample=[x["profiles"][name] for x in rows]
    summary[name]={
        "departure_candidate_count":sum(x["demand_zone_status"]=="UNVERIFIED_PRICE_VOLUME_DEPARTURE_ORIGIN_CANDIDATE" for x in sample),
        "ongoing_base_only_count":sum(x["demand_zone_status"]=="NOT_ESTABLISHED_NO_DEPARTURE" for x in sample),
        "no_candidate_count":sum(x["demand_zone_status"]=="NOT_ESTABLISHED_NO_CLOSED_CANDIDATE" for x in sample),
        "candidate_5m":sum(x["candidate_tf"]=="5m" for x in sample),
        "candidate_1m":sum(x["candidate_tf"]=="1m" for x in sample),
        "support_overlap_true":sum(x["source_support_zone_overlap"] is True for x in sample),
        "support_overlap_false":sum(x["source_support_zone_overlap"] is False for x in sample),
        "support_overlap_not_available":sum(x["source_support_zone_overlap"] is None for x in sample),
        "entry_above_base":sum(x["entry_position_vs_base"]=="ABOVE_BASE" for x in sample),
        "entry_inside_base":sum(x["entry_position_vs_base"]=="INSIDE_BASE" for x in sample),
        "entry_below_base":sum(x["entry_position_vs_base"]=="BELOW_BASE" for x in sample),
        "stop_below_base":sum(x["sl_position_vs_base"]=="BELOW_BASE" for x in sample),
        "stop_inside_base":sum(x["sl_position_vs_base"]=="INSIDE_BASE" for x in sample),
        "stop_above_base":sum(x["sl_position_vs_base"]=="ABOVE_BASE" for x in sample),
        "prior_invalidated_departure_candidates_observed":sum(
            sum(d["invalidated_candidate_count"] for d in x["timeframes_checked"] if "invalidated_candidate_count" in d)
            for x in sample
        ),
        "ages_minutes":sorted(round(float(x["minutes_since_candidate_evidence_at_t0"]),2)
                              for x in sample if x["minutes_since_candidate_evidence_at_t0"] is not None),
    }

index={
    "model":MODEL,"source_detector_model":DETECTOR,"authority":"RESEARCH_ONLY",
    "cohort_size":34,"locked_r5_index_sha256":sha256(LOCK.read_bytes()).hexdigest(),
    "preexisting_four_r6_index_sha256":sha256(R6.read_bytes()).hexdigest(),
    "source":"PUBLIC_BINANCE_SPOT_5M_1M_CLOSED_BEFORE_ORIGINAL_READY",
    "source_drift_from_original_r6_four":drift,
    "not_independent_outcome_blind_holdout":True,
    "no_trade_outcomes_accessed":True,
    "demand_not_certified":True,
    "no_production_mutations":True,
    "hypothesis_summary":summary,
    "rows":rows,
}
# Two complete 17-row source-locked parts, 1 deterministic index.
all_rows=index.pop("rows")
parts=[]
for idx,(a,b) in enumerate(((0,17),(17,34)),1):
    name=f"bs_r7_original34_base_departure_part{idx}_20261019.json"
    doc={"model":MODEL,"part_index":idx,"rows":all_rows[a:b]}
    payload=(json.dumps(doc,indent=2,ensure_ascii=False)+"\n").encode()
    (OUT.parent/name).write_bytes(payload)
    parts.append({"file":name,"row_count":b-a,"sha256":sha256(payload).hexdigest()})
index["part_files"]=parts
OUT.write_text(json.dumps(index,indent=2,ensure_ascii=False)+"\n")

print("COHORT",len(all_rows),"SOURCE_DRIFT",drift,"INDEX_SHA256",sha256(OUT.read_bytes()).hexdigest(),flush=True)
for n,z in summary.items():
    age=z["ages_minutes"]
    print("PROFILE",n,"candidate",z["departure_candidate_count"],"base_only",z["ongoing_base_only_count"],"none",z["no_candidate_count"],
          "tf5",z["candidate_5m"],"tf1",z["candidate_1m"],
          "support_overlaps",z["support_overlap_true"],z["support_overlap_false"],z["support_overlap_not_available"],
          "entry above,inside,below",(z["entry_above_base"],z["entry_inside_base"],z["entry_below_base"]),
          "STOP_INSIDE",z["stop_inside_base"],"invalidated_prior",z["prior_invalidated_departure_candidates_observed"],
          "age median",median(age) if age else None,
          flush=True)
for z in all_rows:
    mid=z["profiles"]["HYPOTHESIS_MID_UNCALIBRATED"]
    print(z["symbol"],z["signal_id"],mid["demand_zone_status"],mid["candidate_tf"],
          mid["minutes_since_candidate_evidence_at_t0"],mid["entry_position_vs_base"],
          mid["sl_position_vs_base"],mid["source_support_zone_overlap"],flush=True)
