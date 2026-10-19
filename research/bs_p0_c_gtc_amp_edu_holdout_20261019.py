from __future__ import annotations
"""Read-only P0 15m original READY forensic holdout, NOT Pine TV verification."""
from datetime import datetime,timezone
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request,urlopen
import json,pandas as pd

from research.tv_hhll_5x5_pine_state_comparator_v2 import compare_hhll,MODEL

REPORT_MODEL="BS_P0_C_GTC_AMP_EDU_BINANCE_ONLY_HOLDOUT_V1"
TF_MS=15*60*1000
START="2026-10-13T00:00:00Z"
IDS={
 "GTCUSDT":"BSP-d300b5f8c744c2858d2b5b99",
 "AMPUSDT":"BSP-a5d12c5d728e2790c3c5620d",
 "EDUUSDT":"BSP-a8463610be2db89b46e48f7b",
}

def millis(x):
    t=pd.Timestamp(x)
    if t.tzinfo is None:raise ValueError("NAIVE_CUTOFF")
    return int(t.timestamp()*1000)

def potential_ties(raw,*,left=5,right=5,cutoff_ms,window_start_ms=0):
    """Price-equality *candidates* confirmed within log window, not TV pivots."""
    selected=[x for x in raw if int(x[6])<=cutoff_ms]
    ties=[]
    for i in range(left,len(selected)-right):
        x=selected[i]
        if int(selected[i+right][6]) < window_start_ms:
            continue
        for kind,idx,is_high in (("HIGH",2,True),("LOW",3,False)):
            value=Decimal(x[idx])
            window=[Decimal(row[idx]) for row in selected[i-left:i+right+1]]
            extreme=max(window) if is_high else min(window)
            if value==extreme and window.count(value)>1:
                competitors=[
                    j-i for j in range(i-left,i+right+1)
                    if j!=i and Decimal(selected[j][idx])==value
                ]
                ties.append({
                  "kind":kind,"pivot_open_ms":int(x[0]),
                  "candidate_pivot_price":str(value),
                  "equal_neighbor_relative_offsets":competitors,
                  "confirmed_close_ms":int(selected[i+right][6]),
                  "classification":"TIE_CANDIDATE_NOT_TV_VALIDATED",
                })
    return ties

def audit_ready_rows(rows,fetch=None):
    chosen={}
    for row in rows:
        if row.get("signal_id") in IDS.values():
            sym=row["symbol"]
            if sym not in IDS or row["signal_id"]!=IDS[sym] or sym in chosen:
                raise ValueError("UNEXPECTED_OR_DUPLICATE_HISTORIC_READY_ID")
            for key in ("generation_id","opportunity_id","plan_hash","ready_at"):
                if not row.get(key):raise ValueError("READY_FROZEN_IDENTITY_MISSING")
            chosen[sym]=row
    if set(chosen)!=set(IDS):raise ValueError("EXACT_THREE_HOLDOUT_READY_REQUIRED")
    results={}
    source_reader=fetch or _request_public_spot
    for sym in sorted(IDS):
        row=chosen[sym]
        cutoff=row["ready_at"]
        end=millis(cutoff)
        raw=source_reader(sym,end)
        if not isinstance(raw,list) or len(raw)!=1000:
            raise ValueError("BINANCE_1000_KLINES_REQUIRED")
        if any(len(x)!=12 for x in raw):
            raise ValueError("INVALID_PUBLIC_SPOT_KLINE_FORMAT")
        times=[int(x[0]) for x in raw]
        if len(set(times))!=len(times) or any(
            times[i]-times[i-1]!=TF_MS for i in range(1,len(times))
        ):
            raise ValueError("NONCONTIGUOUS_15M_SOURCE")
        if any(int(x[6])!=int(x[0])+TF_MS-1 for x in raw):
            raise ValueError("INVALID_BINANCE_15M_CLOSE_BOUNDARY")
        digest=sha256(json.dumps(raw,separators=(",",":")).encode()).hexdigest()
        frame=pd.DataFrame([{
            "open_time":pd.Timestamp(int(x[0]),unit="ms",tz="UTC"),
            "close_time":pd.Timestamp(int(x[6]),unit="ms",tz="UTC"),
            "open":float(x[1]),"high":float(x[2]),
            "low":float(x[3]),"close":float(x[4]),
            "is_closed":int(x[6])<=end,
        } for x in raw])
        answer=compare_hhll(frame,decision_cutoff=cutoff)
        if answer["model"]!=MODEL:raise ValueError("WRONG_COMPARATOR_MODEL")
        start=millis(START)
        sliced=[x for x in answer["labeled_points"] if millis(x["available_at"])>=start]
        for x in sliced:
            if millis(x["available_at"])>end or x["confirmed_index"]-x["pivot_index"]!=5:
                raise ValueError("NONCAUSAL_HHLL_5_RIGHT")
        tie=potential_ties(raw,cutoff_ms=end,window_start_ms=start)
        output={
          "symbol":sym,
          "signal_id":row["signal_id"],
          "generation_id":row["generation_id"],
          "opportunity_id":row["opportunity_id"],
          "plan_hash":row["plan_hash"],
          "original_ready_at":cutoff,
          "signal_original_state":"READY",
          "source_tf":"15m",
          "source_venue":"BINANCE_SPOT_PUBLIC_REST_KLINES",
          "raw_source_sha256":digest,
          "raw_kline_count":len(raw),
          "closed_kline_count":sum(int(x[6])<=end for x in raw),
          "first_kline_open_ms":times[0],
          "last_closed_kline_ms":max(int(x[6]) for x in raw if int(x[6])<=end),
          "source_replay_start":START,
          "hhll_bs_comparator_model":MODEL,
          "hhll_bs_events":[{
             "label":x["label"],"kind":x["kind"],"price":str(x["price"]),
             "pivot_time":x["pivot_time"],"available_at":x["available_at"],
             "pivot_index":x["pivot_index"],"confirmed_index":x["confirmed_index"],
             "a_to_e":{k:str(x["pattern"][k]) for k in "abcde"}
          } for x in sliced],
          "hhll_bs_event_count":len(sliced),
          "potential_tie_candidates":tie,
          "potential_tie_candidate_count":len(tie),
          "potential_tie_exactly_on_labeled_pivot_count":sum(
             millis(x["pivot_time"]) in {t["pivot_open_ms"] for t in tie}
             for x in sliced),
          "independent_tradingview_logs_supplied":False,
          "pine_c_warning_free_on_these_three_symbols_verified":False,
          "original_ready_mutated":False,
          "entry_sl_mutated":False,
          "new_trade_veto":False,
          "parity_certification":"NOT_TESTED_NO_INDEPENDENT_TV_PINE_LOGS",
          "tie_parity":"NOT_CERTIFIED",
        }
        results[sym]=output
    return {
      "model":REPORT_MODEL,
      "authority":"RESEARCH_ONLY",
      "sop":"SOP-ANALISIS-CRYPTO-v2.1.md",
      "original_ready_count":3,
      "source_tf":"15m",
      "comparison_window_start":START,
      "actual_independent_tradingview_csv_or_log_count":0,
      "preselection_locked_before_replay":True,
      "no_future_candle":True,
      "no_canonical_behavior_change":True,
      "holdout_symbol_results":results,
    }

def _request_public_spot(symbol,until_ms):
    url="https://data-api.binance.vision/api/v3/klines?"+urlencode({
        "symbol":symbol,"interval":"15m","endTime":until_ms,"limit":1000,
    })
    with urlopen(Request(url,headers={
       "User-Agent":"BS-P0-GTC-AMP-EDU-Frozen-Ready-Binance-Only/1.0"
    }),timeout=19) as resp:
        return json.load(resp)

def main():
    root=Path(__file__).resolve().parents[1]
    fixture=root/"research/fixtures/bs_r7_original34_base_departure_part1_20261019.json"
    records=json.loads(fixture.read_text())["rows"]
    result=audit_ready_rows(records)
    output=root/"research/fixtures/bs_p0_c_gtc_amp_edu_binance_ready_15m_20261019.json"
    output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    print("AUDIT_SAVED",output)
    for key,item in result["holdout_symbol_results"].items():
        print(key,"READY",item["original_ready_at"],"BS_5x5_EVENTS",
              item["hhll_bs_event_count"],"TIE_CANDIDATES",
              item["potential_tie_candidate_count"],"TIE_ON_LABELED",
              item["potential_tie_exactly_on_labeled_pivot_count"],
              "RAW_SHA",item["raw_source_sha256"])
if __name__=="__main__":main()
