from __future__ import annotations

"""R6 read-only four source-locked cases, Spot OHLCV before READY only."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen,Request
import json
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from research.bs_entry_sl_support_demand_base_r5 import load_split_r5_receipt
from research.bs_closed_base_departure_r6 import (
    MODEL, HYPOTHESES, TFS, closed_spot_ohlcv, audit_base_demand_at_t0,
)

R5=ROOT/"research/fixtures/bs_entry_sl_support_demand_base_r5_20261019.json"
DEST=ROOT/"research/fixtures/bs_r6_base_departure_four_original_ready_20261019.json"
R5_DOC=load_split_r5_receipt(R5)
REQUIRED={
    "GMXUSDT":"BSP-47384c0a662558797f5c88c8",
    "GTCUSDT":"BSP-d300b5f8c744c2858d2b5b99",
    "AMPUSDT":"BSP-a5d12c5d728e2790c3c5620d",
    "EDUUSDT":"BSP-a8463610be2db89b46e48f7b",
}
selected={r["signal_id"]:r for r in R5_DOC["rows"] if r["signal_id"] in REQUIRED.values()}
if len(selected)!=4 or any(selected[s]["symbol"]!=sym for sym,s in REQUIRED.items()):
    raise ValueError("EXACT_FOUR_FROZEN_PLAN_IDS_REQUIRED")

def fetch(row,tf):
    from datetime import datetime
    end=int(datetime.fromisoformat(row["ready_at"].replace("Z","+00:00")).timestamp()*1000)
    url="https://data-api.binance.vision/api/v3/klines?"+urlencode({
        "symbol":row["symbol"],"interval":tf,"endTime":end,"limit":1000,
    })
    error=None
    for attempt in range(3):
        try:
            with urlopen(Request(url,headers={"User-Agent":"BS-R6-ReadOnly-ClosedBaseDemandAudit/1.0"}),timeout=15) as rsp:
                data=json.load(rsp)
            if not isinstance(data,list):raise ValueError("SPOT_KLINE_LIST_EXPECTED")
            return data
        except Exception as exc:
            error=exc
            time.sleep(.5*(attempt+1))
    raise RuntimeError(f"BINANCE_PUBLIC_SOURCE_UNAVAILABLE:{type(error).__name__}")

def one(signal):
    record=selected[signal]
    frames={}
    receipt={}
    for tf in TFS:
        b=fetch(record,tf)
        frames[tf]=closed_spot_ohlcv(
            b,timeframe=tf,t0=record["ready_at"],generation_id=record["generation_id"],
        )
        receipt[tf]={
            "closed_bars":len(frames[tf]),
            "last_closed_at":frames[tf].iloc[-1]["close_time"].isoformat(),
            "raw_public_response_sha256":sha256(json.dumps(b,separators=(",",":")).encode()).hexdigest(),
        }
    profs={}
    for hyp in HYPOTHESES:
        result=audit_base_demand_at_t0(original_r5=record,
                                        closed_child_frames=frames,profile=hyp)
        profs[hyp.name]={
            "demand_zone_status":result["demand_zone_status"],
            "basing_area_status":result["basing_area_status"],
            "candidate_tf":result["candidate_tf"],
            "support_overlap":result["source_support_zone_overlap"],
            "minutes_since_candidate_evidence_at_t0":result["minutes_since_candidate_evidence_at_t0"],
            "entry_position_vs_base":result["entry_position_vs_base"],
            "sl_position_vs_base":result["sl_position_vs_base"],
            "entry_sl_spans_entire_base":result["entry_sl_spans_entire_base"],
            "selected_candidate":result["base_candidate"],
            "timeframes_checked":result["timeframes_checked"],
        }
    return {
        "symbol":record["symbol"],"signal_id":signal,
        "generation_id":record["generation_id"],
        "opportunity_id":record["opportunity_id"],
        "plan_hash":record["plan_hash"],"ready_at":record["ready_at"],
        "original_entry_reference":record["original_entry_reference"],
        "original_execution_sl":record["original_execution_sl"],
        "original_support_zone":record["support_zone"],
        "closed_market_source":receipt,
        "hypotheses":profs,
        "original_sl_modified":False,"demand_certified":False,
        "no_basing_trade_veto":True,
    }

with ThreadPoolExecutor(max_workers=4) as pool:
    rows=list(pool.map(one,REQUIRED.values()))
packet={
    "model":MODEL,"authority":"RESEARCH_ONLY",
    "original_r5_34_sha256":sha256(R5.read_bytes()).hexdigest(),
    "cohort_size":len(rows),"fixed_signal_ids":list(REQUIRED.values()),
    "source_endpoint":"https://data-api.binance.vision/api/v3/klines",
    "no_future_outcome_access":True,
    "no_stop_or_ready_changes":True,
    "calibration_status":"THREE_UNCALIBRATED_HYPOTHESES_NO_OPTIMIZATION",
    "rows":rows,
}
DEST.write_text(json.dumps(packet,indent=2,ensure_ascii=False)+"\n")
print("FIXTURE",DEST,"BYTES",DEST.stat().st_size,"SHA256",sha256(DEST.read_bytes()).hexdigest())
for z in rows:
    print("CASE",z["symbol"],z["signal_id"])
    for k,v in z["hypotheses"].items():
        print(" ",k,v["basing_area_status"],v["demand_zone_status"],v["candidate_tf"],
              [(x["timeframe"],x["state"],x.get("candidate_count")) for x in v["timeframes_checked"]])
