#!/usr/bin/env python3
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import UTC, datetime
import hashlib
import json
import math
import os
from pathlib import Path
import sys
from typing import Any, Mapping

MODEL="SPOT_V4_SGT1_HISTORICAL_STRATEGY_GROUND_TRUTH_V1"
SCHEMA_VERSION="1.0.0"
DECISION_AUTHORITY="NONE"
EXECUTION_EFFECT="NONE"

RUNTIME=Path("/home/coin_screener_v4_0_0_rc1_1")
DATA_ROOT=Path("/mnt/bottrade-data")
H3_ROOT=RUNTIME/"research/spot_v4_h3_historical_universe_v1/full_phase_a"
H6_DATASET=RUNTIME/"research/spot_v4_h6_historical_a2_v1/dataset.jsonl"
DEFAULT_OUT=RUNTIME/"research/spot_v4_sgt1_historical_strategy_ground_truth_v1"

LANE_HORIZON_H={"FAST":6,"MEDIUM":48,"SWING":168}
THRESHOLDS=(4,8,10,20,30,50)
REVIEWABLE_CELLS=(
 "FAST_BREAKOUT","FAST_PULLBACK","FAST_MOMENTUM",
 "MEDIUM_BREAKOUT","MEDIUM_PULLBACK","MEDIUM_MOMENTUM","MEDIUM_TREND_FOLLOWING",
 "SWING_BREAKOUT","SWING_PULLBACK","SWING_MOMENTUM","SWING_TREND_FOLLOWING",
)

def canonical(v:Any)->str:
    return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"),default=str)

def sha(v:Any)->str:
    return hashlib.sha256(canonical(v).encode()).hexdigest()

def atomic_json(p:Path,v:Mapping[str,Any])->None:
    p.parent.mkdir(parents=True,exist_ok=True)
    t=p.with_suffix(p.suffix+".tmp")
    t.write_text(json.dumps(dict(v),indent=2,sort_keys=True)+"\n")
    os.replace(t,p)

def write_jsonl(p:Path,rows:list[dict[str,Any]])->None:
    p.parent.mkdir(parents=True,exist_ok=True)
    t=p.with_suffix(p.suffix+".tmp")
    t.write_text("".join(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n" for r in rows))
    os.replace(t,p)

def parse_cell(cell:str)->tuple[str,str]:
    for lane in ("FAST","MEDIUM","SWING"):
        pref=lane+"_"
        if cell.startswith(pref):
            return lane,cell[len(pref):]
    return "UNKNOWN",cell

def percentile(vals:list[float],p:float)->float|None:
    if not vals:return None
    vals=sorted(vals)
    pos=(len(vals)-1)*p
    lo=int(math.floor(pos));hi=int(math.ceil(pos))
    if lo==hi:return round(vals[lo],8)
    w=pos-lo
    return round(vals[lo]*(1-w)+vals[hi]*w,8)

def _ema(values:list[float],period:int=13)->list[float]:
    if not values:return []
    alpha=2.0/(period+1.0)
    out=[float(values[0])]
    for x in values[1:]:
        out.append(alpha*float(x)+(1-alpha)*out[-1])
    return out

def _hold_above_ema(closes:list[float],period:int=13)->tuple[int,float|None]:
    e=_ema(closes,period)
    if not e:return 0,None
    hold=0
    for c,a in zip(reversed(closes),reversed(e)):
        if c>=a:hold+=1
        else:break
    return hold,e[-1]

def load_frames(symbol:str,year:int):
    import pyarrow as pa
    import pyarrow.parquet as pq
    result={}
    for interval in ("5m","15m","1h"):
        d=DATA_ROOT/f"market/binance/spot/derived/{interval}/{symbol}"
        files=[]
        for y in (year,year+1):
            files.extend(sorted(d.glob(f"{symbol}-{interval}-{y}-*.parquet")))
        if not files:
            raise FileNotFoundError(f"SGT1_DATA_MISSING:{symbol}:{interval}:{year}")
        tables=[pq.read_table(p,columns=["open_time_ms","close_time_ms","high","low","close"]) for p in files]
        table=pa.concat_tables(tables)
        result[interval]=table.to_pydict()
    return result

def facts_at(snapshot_ms:int,row:Mapping[str,Any],frames:Mapping[str,Any])->dict[str,Any]|None:
    import bisect
    f5=frames["5m"];f15=frames["15m"]
    i5=bisect.bisect_right(f5["close_time_ms"],snapshot_ms)-1
    i15=bisect.bisect_right(f15["close_time_ms"],snapshot_ms)-1
    if i5<47 or i15<12:return None

    s5=max(0,i5-99)
    s15=max(0,i15-59)
    closes5=[float(x) for x in f5["close"][s5:i5+1]]
    highs5=[float(x) for x in f5["high"][s5:i5+1]]
    lows5=[float(x) for x in f5["low"][s5:i5+1]]
    closes15=[float(x) for x in f15["close"][s15:i15+1]]
    if len(closes5)<48 or len(closes15)<13:return None

    hold5,ema5=_hold_above_ema(closes5)
    hold15,_=_hold_above_ema(closes15)
    latest=closes5[-1]
    if ema5 in (None,0):return None

    return {
      "detection_id":f"SGT1-{row['symbol']}-{snapshot_ms}",
      "symbol":row["symbol"],
      "detection_at":row["snapshot_at"],
      "observer_detection_age_min":0.0,
      "fill_move_pct":0.0,
      "ema5_hold":hold5,
      "ema15_hold":hold15,
      "higher_low_5m":bool(len(lows5)>=3 and lows5[-1]>lows5[-2]),
      "above_ema13_5m":latest>=float(ema5),
      "dist_ema13_5m_pct":(latest/float(ema5)-1.0)*100.0,
      "vs_prev1h_high_pct":(latest/max(highs5[-12:])-1.0)*100.0,
      "vs_prev4h_high_pct":(latest/max(highs5[-48:])-1.0)*100.0,
      "macro_available":True,
      "macro_regime":"H3_HISTORICAL_DIAGNOSTIC",
      "btc_stress_state":"UNKNOWN",
      "coin_ret_15m_pct":None,
      "coin_ret_1h_pct":row.get("return_1h_pct"),
      "coin_ret_4h_pct":row.get("return_4h_pct"),
      "rs_15m_vs_btc_pp":None,
      "rs_1h_vs_btc_pp":row.get("relative_strength_1h_pp"),
      "rs_4h_vs_btc_pp":row.get("relative_strength_4h_pp"),
      "usdt_d_delta_1h_pp":None,
      "usdt_d_delta_4h_pp":None,
    }

def future_mfe(snapshot_ms:int,entry:float,frames:Mapping[str,Any],hours:int)->float|None:
    import bisect
    f=frames["1h"]
    start=bisect.bisect_right(f["close_time_ms"],snapshot_ms)
    end_ms=snapshot_ms+hours*3600_000
    if not f["close_time_ms"] or int(f["close_time_ms"][-1]) < end_ms:
        return None
    end=bisect.bisect_right(f["close_time_ms"],end_ms)
    if start>=len(f["high"]) or end<=start:return None
    highs=[float(x) for x in f["high"][start:end]]
    if not highs:return None
    return (max(highs)/entry-1.0)*100.0

def current_close_1h(snapshot_ms:int,frames:Mapping[str,Any])->float|None:
    import bisect
    f=frames["1h"]
    i=bisect.bisect_right(f["close_time_ms"],snapshot_ms)-1
    if i<0:return None
    return float(f["close"][i])

def btc_design_diagnostic(evaluate_matrix)->dict[str,Any]:
    # All reviewable cells require positive relative-strength-vs-BTC input.
    # For BTC itself that benchmark-relative signal is structurally zero.
    structural={
      "detection_id":"BTC_DESIGN_DIAGNOSTIC","symbol":"BTCUSDT","detection_at":None,
      "observer_detection_age_min":0.0,"fill_move_pct":0.0,
      "ema5_hold":20,"ema15_hold":20,"higher_low_5m":True,
      "above_ema13_5m":True,"dist_ema13_5m_pct":0.2,
      "vs_prev1h_high_pct":0.0,"vs_prev4h_high_pct":0.0,
      "macro_available":True,"macro_regime":"DIAGNOSTIC",
      "btc_stress_state":"NORMAL","coin_ret_15m_pct":1.0,
      "coin_ret_1h_pct":3.0,"coin_ret_4h_pct":8.0,
      "rs_15m_vs_btc_pp":0.0,"rs_1h_vs_btc_pp":0.0,"rs_4h_vs_btc_pp":0.0,
      "usdt_d_delta_1h_pp":None,"usdt_d_delta_4h_pp":None,
    }
    m=evaluate_matrix(structural)
    return {
      "benchmark_asset":"BTCUSDT",
      "relative_strength_vs_self_pp":0.0,
      "reviewable_match_count":sum(bool(m[c]["matched"]) for c in REVIEWABLE_CELLS),
      "cells":{
        c:{"matched":m[c]["matched"],"reasons":m[c]["reasons"]}
        for c in REVIEWABLE_CELLS
      },
      "conclusion":"CURRENT_MATRIX_IS_ALTCOIN_RELATIVE_TO_BTC_AND_CANNOT_SERVE_AS_UNMODIFIED_BTC_POSITIVE_CONTROL",
    }

def run(year:int,out:Path)->dict[str,Any]:
    import pyarrow.parquet as pq
    from screener_v33.spot_v4.strategy_matrix_shadow import evaluate_matrix

    h3_path=H3_ROOT/f"h3_phase_a_{year}.parquet"
    h3=pq.read_table(h3_path).to_pylist()
    rows=[r for r in h3 if r["symbol"]!="BTCUSDT" and r.get("market_data_available") and r.get("symbol_existed")]
    symbols=sorted({r["symbol"] for r in rows})
    by_symbol=defaultdict(list)
    for r in rows:by_symbol[r["symbol"]].append(r)

    events=[]
    snapshots=[]
    previous_match={}
    for symbol in symbols:
        frames=load_frames(symbol,year)
        for row in sorted(by_symbol[symbol],key=lambda x:x["snapshot_at_ms"]):
            ms=int(row["snapshot_at_ms"])
            facts=facts_at(ms,row,frames)
            if facts is None:continue
            matrix=evaluate_matrix(facts)
            entry=current_close_1h(ms,frames)
            if entry in (None,0):continue
            matched={c for c in REVIEWABLE_CELLS if matrix[c]["matched"]}
            for cell in REVIEWABLE_CELLS:
                key=(symbol,cell)
                was=previous_match.get(key,False)
                now=cell in matched
                if now:
                    lane,strategy=parse_cell(cell)
                    mfe=future_mfe(ms,entry,frames,LANE_HORIZON_H[lane])
                    rec={
                      "symbol":symbol,"snapshot_at":row["snapshot_at"],"snapshot_at_ms":ms,
                      "cell":cell,"lane":lane,"strategy":strategy,
                      "entry_reference":entry,
                      "lane_horizon_h":LANE_HORIZON_H[lane],
                      "future_mfe_pct":round(mfe,8) if mfe is not None else None,
                      "fresh_rotation_eligible":bool(row.get("fresh_rotation_eligible")),
                      "fresh_rotation_status":row.get("fresh_rotation_status"),
                      "facts":{
                        "ema5_hold":facts["ema5_hold"],"ema15_hold":facts["ema15_hold"],
                        "dist_ema13_5m_pct":facts["dist_ema13_5m_pct"],
                        "vs_prev1h_high_pct":facts["vs_prev1h_high_pct"],
                        "vs_prev4h_high_pct":facts["vs_prev4h_high_pct"],
                        "coin_ret_1h_pct":facts["coin_ret_1h_pct"],
                        "coin_ret_4h_pct":facts["coin_ret_4h_pct"],
                        "rs_1h_vs_btc_pp":facts["rs_1h_vs_btc_pp"],
                        "rs_4h_vs_btc_pp":facts["rs_4h_vs_btc_pp"],
                      },
                    }
                    snapshots.append(rec)
                    if not was:
                        events.append(dict(rec,event_type="MATCH_START"))
                previous_match[key]=now

    def summarize(group:list[dict[str,Any]])->dict[str,Any]:
        mf=[float(x["future_mfe_pct"]) for x in group if x["future_mfe_pct"] is not None]
        eligible=[x for x in group if x["fresh_rotation_eligible"]]
        return {
          "n":len(group),"outcome_n":len(mf),
          "mfe_p50":percentile(mf,.5),"mfe_p75":percentile(mf,.75),"mfe_p90":percentile(mf,.9),
          "hit_rates_pct":{f"plus_{t}":round(sum(v>=t for v in mf)/len(mf)*100,8) if mf else None for t in THRESHOLDS},
          "fresh_rotation_eligible_n":len(eligible),
          "fresh_rotation_eligible_pct":round(len(eligible)/len(group)*100,8) if group else None,
          "plus4_but_not_fresh_rotation_n":sum(
              x["future_mfe_pct"] is not None and float(x["future_mfe_pct"])>=4 and not x["fresh_rotation_eligible"]
              for x in group
          ),
        }

    cells={}
    for cell in REVIEWABLE_CELLS:
        cells[cell]={
          "events":summarize([x for x in events if x["cell"]==cell]),
          "snapshot_matches":summarize([x for x in snapshots if x["cell"]==cell]),
        }

    h6=[]
    if H6_DATASET.is_file():
        for line in H6_DATASET.read_text().splitlines():
            if not line.strip():continue
            r=json.loads(line)
            if str(r["decision"]["ready_at"]).startswith(str(year)):
                h6.append(r)
    h6_strategy=Counter(str(r["decision"].get("strategy")) for r in h6)
    h6_lane=Counter(str(r["decision"].get("lane")) for r in h6)

    btc_diag=btc_design_diagnostic(evaluate_matrix)
    result={
      "model":MODEL,"schema_version":SCHEMA_VERSION,"status":"PASS",
      "year":year,"scope":"PHASE_A_ALT9_PRE_ADMISSION_MULTI_LABEL_DIAGNOSTIC",
      "symbols":symbols,
      "h3_source_rows":len(rows),
      "event_rows":len(events),
      "snapshot_match_rows":len(snapshots),
      "cells":cells,
      "h6_comparison":{
        "historical_anchor_rows":len(h6),
        "strategy_counts":dict(h6_strategy),
        "lane_counts":dict(h6_lane),
        "warning":"H6 is post-admission single-owner; SGT1 is pre-admission multi-label, so counts are diagnostic not one-to-one.",
      },
      "btc_positive_control_design":btc_diag,
      "critical_contract_findings":[
        "ALL_REVIEWABLE_CURRENT_MATRIX_CELLS_REQUIRE_POSITIVE_ALTCOIN_RELATIVE_STRENGTH_VS_BTC",
        "BTC_CANNOT_MATCH_CURRENT_MATRIX_WITH_RS_VS_SELF_ZERO",
        "SGT1_EVALUATES_ALTCOIN_MATRIX_BEFORE_DISCOVERY_ADMISSION_AND_ARBITRATION",
        "REVERSAL_CELLS_REMAIN_UNDER_SPECIFIED_AND_ARE_EXCLUDED",
      ],
      "decision_authority":DECISION_AUTHORITY,"execution_effect":EXECUTION_EFFECT,
      "production_mutation":False,"ready_mutation":False,"paper_mutation":False,
      "telegram_mutation":False,"be_mutation":False,"live_order_change":False,
    }
    out.mkdir(parents=True,exist_ok=True)
    write_jsonl(out/f"events_{year}.jsonl",events)
    write_jsonl(out/f"snapshot_matches_{year}.jsonl",snapshots)
    atomic_json(out/f"summary_{year}.json",result)
    return result

def main()->int:
    p=argparse.ArgumentParser()
    p.add_argument("--year",type=int,default=2024)
    p.add_argument("--output",type=Path,default=DEFAULT_OUT)
    a=p.parse_args()
    r=run(a.year,a.output)
    print(json.dumps(r,indent=2,sort_keys=True))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
