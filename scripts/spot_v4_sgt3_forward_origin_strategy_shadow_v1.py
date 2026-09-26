#!/usr/bin/env python3
from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
from datetime import UTC, datetime, timedelta
import hashlib
import json
import math
import os
from pathlib import Path
import sys
from typing import Any, Mapping

MODEL="SPOT_V4_SGT3_FORWARD_ORIGIN_STRATEGY_SHADOW_V1"
SCHEMA_VERSION="1.0.0"
DECISION_AUTHORITY="NONE"
EXECUTION_EFFECT="NONE"

DEFAULT_APP_ROOT=Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_FRESH=Path("/home/market-intelligence-research/fresh_rotation_top10_latest.json")
DEFAULT_STATE_ROOT=DEFAULT_APP_ROOT/"research/spot_v4_sgt3_forward_origin_strategy_shadow_v1"

REVIEWABLE_CELLS=(
 "FAST_BREAKOUT","FAST_PULLBACK","FAST_MOMENTUM",
 "MEDIUM_BREAKOUT","MEDIUM_PULLBACK","MEDIUM_MOMENTUM","MEDIUM_TREND_FOLLOWING",
 "SWING_BREAKOUT","SWING_PULLBACK","SWING_MOMENTUM","SWING_TREND_FOLLOWING",
)
UNDER_SPECIFIED_PATTERN={
 "FAST_MOMENTUM","MEDIUM_MOMENTUM","SWING_MOMENTUM"
}
OVERLAY_RULE_KEYS=frozenset({"rs_15m_vs_btc_pp","rs_1h_vs_btc_pp","rs_4h_vs_btc_pp"})
LANE_HORIZON_H={"FAST":6,"MEDIUM":48,"SWING":168}

MUTATION_CONTRACT={
 "production_mutation":False,
 "strategy_mutation":False,
 "profile_mutation":False,
 "ready_mutation":False,
 "paper_mutation":False,
 "telegram_mutation":False,
 "be_mutation":False,
 "live_order_change":False,
}

def canonical(v:Any)->str:
    return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"),default=str)

def sha(v:Any)->str:
    return hashlib.sha256(canonical(v).encode()).hexdigest()

def sha_file(p:Path)->str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

def parse_dt(value:Any)->datetime:
    d=datetime.fromisoformat(str(value).replace("Z","+00:00"))
    if d.tzinfo is None:d=d.replace(tzinfo=UTC)
    return d.astimezone(UTC)

def iso(d:datetime)->str:
    return d.astimezone(UTC).isoformat().replace("+00:00","Z")

def atomic_json(p:Path,v:Mapping[str,Any])->None:
    p.parent.mkdir(parents=True,exist_ok=True)
    t=p.with_suffix(p.suffix+".tmp")
    t.write_text(json.dumps(dict(v),indent=2,sort_keys=True)+"\n")
    os.replace(t,p)

def append_jsonl(p:Path,row:Mapping[str,Any])->None:
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open("a") as f:
        f.write(json.dumps(dict(row),ensure_ascii=False,sort_keys=True)+"\n")

def write_jsonl(p:Path,rows:list[dict[str,Any]])->None:
    p.parent.mkdir(parents=True,exist_ok=True)
    t=p.with_suffix(p.suffix+".tmp")
    t.write_text("".join(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n" for r in rows))
    os.replace(t,p)

def parse_cell(cell:str)->tuple[str,str]:
    for lane in ("FAST","MEDIUM","SWING"):
        pref=lane+"_"
        if cell.startswith(pref): return lane,cell[len(pref):]
    return "UNKNOWN",cell

def finite(v:Any)->float|None:
    try:x=float(v)
    except (TypeError,ValueError):return None
    return x if math.isfinite(x) else None

def ema(values:list[float],period:int=13)->list[float]:
    if not values:return []
    a=2.0/(period+1.0);out=[float(values[0])]
    for x in values[1:]:out.append(a*float(x)+(1-a)*out[-1])
    return out

def hold_above(values:list[float],period:int=13)->tuple[int,float|None]:
    e=ema(values,period)
    if not e:return 0,None
    n=0
    for c,a in zip(reversed(values),reversed(e)):
        if c>=a:n+=1
        else:break
    return n,e[-1]

def closed(frame:Any,as_of:datetime):
    import pandas as pd
    if frame is None or getattr(frame,"empty",True):return frame
    cutoff=pd.Timestamp(as_of)
    return frame[frame["close_time"]<=cutoff].copy()

def ret_from_closed(frame:Any,bars_back:int=1)->float|None:
    if frame is None or len(frame)<=bars_back:return None
    a=float(frame.iloc[-1-bars_back]["close"]);b=float(frame.iloc[-1]["close"])
    return (b/a-1.0)*100.0 if a>0 else None

def build_facts(client:Any,symbol:str,as_of:datetime,btc1:Any,btc4:Any)->tuple[dict[str,Any]|None,dict[str,Any]]:
    import pandas as pd
    try:
        f5=closed(client.get_klines(symbol,"5m",120),as_of)
        f15=closed(client.get_klines(symbol,"15m",80),as_of)
        f1=closed(client.get_klines(symbol,"1h",8),as_of)
        f4=closed(client.get_klines(symbol,"4h",6),as_of)
    except Exception as exc:
        return None,{"status":"FETCH_ERROR","error":f"{type(exc).__name__}:{exc}"}
    if min(len(f5),len(f15),len(f1),len(f4))<=0 or len(f5)<48 or len(f15)<13 or len(f1)<2 or len(f4)<2:
        return None,{"status":"INSUFFICIENT_CLOSED_BARS"}

    closes5=[float(x) for x in f5["close"].tolist()]
    highs5=[float(x) for x in f5["high"].tolist()]
    lows5=[float(x) for x in f5["low"].tolist()]
    closes15=[float(x) for x in f15["close"].tolist()]
    h5,e5=hold_above(closes5);h15,_=hold_above(closes15)
    latest=closes5[-1]
    if e5 in (None,0):return None,{"status":"EMA_MISSING"}

    c1=ret_from_closed(f1);c4=ret_from_closed(f4)
    b1=ret_from_closed(btc1);b4=ret_from_closed(btc4)
    facts={
      "detection_id":f"SGT3-{symbol}-{int(as_of.timestamp()*1000)}",
      "symbol":symbol,"detection_at":iso(as_of),
      "observer_detection_age_min":0.0,"fill_move_pct":0.0,
      "ema5_hold":h5,"ema15_hold":h15,
      "higher_low_5m":bool(len(lows5)>=3 and lows5[-1]>lows5[-2]),
      "above_ema13_5m":latest>=float(e5),
      "dist_ema13_5m_pct":(latest/float(e5)-1.0)*100.0,
      "vs_prev1h_high_pct":(latest/max(highs5[-12:])-1.0)*100.0,
      "vs_prev4h_high_pct":(latest/max(highs5[-48:])-1.0)*100.0,
      "macro_available":True,"macro_regime":"FORWARD_ORIGIN_SHADOW",
      "btc_stress_state":"UNKNOWN",
      "coin_ret_15m_pct":None,"coin_ret_1h_pct":c1,"coin_ret_4h_pct":c4,
      "rs_15m_vs_btc_pp":None,
      "rs_1h_vs_btc_pp":(c1-b1) if c1 is not None and b1 is not None else None,
      "rs_4h_vs_btc_pp":(c4-b4) if c4 is not None and b4 is not None else None,
      "usdt_d_delta_1h_pp":None,"usdt_d_delta_4h_pp":None,
    }
    meta={
      "status":"PASS",
      "closed_bar_cutoff_5m":str(f5.iloc[-1]["close_time"]),
      "closed_bar_cutoff_15m":str(f15.iloc[-1]["close_time"]),
      "closed_bar_cutoff_1h":str(f1.iloc[-1]["close_time"]),
      "closed_bar_cutoff_4h":str(f4.iloc[-1]["close_time"]),
    }
    return facts,meta

def rule_passes(rule:Any,facts:Mapping[str,Any])->bool:
    actual=facts.get(rule.key)
    if actual is None:return False
    if rule.op=="is":return actual is rule.value
    if rule.op==">=":return float(actual)>=float(rule.value)
    if rule.op==">":return float(actual)>float(rule.value)
    if rule.op=="<=":return float(actual)<=float(rule.value)
    if rule.op=="between":
        lo,hi=rule.value
        return float(lo)<=float(actual)<=float(hi)
    raise ValueError(rule.op)

def split_eval(cell:str,facts:Mapping[str,Any],rules:Mapping[str,Any])->dict[str,Any]:
    rr=list(rules[cell])
    pattern=[x for x in rr if x.key not in OVERLAY_RULE_KEYS]
    overlay=[x for x in rr if x.key in OVERLAY_RULE_KEYS]
    p=all(rule_passes(x,facts) for x in pattern)
    o=all(rule_passes(x,facts) for x in overlay) if overlay else True
    return {
      "pattern_match":p,"overlay_pass":o,"full_match":p and o,
      "pattern_completeness":"UNDER_SPECIFIED_AFTER_RS_SPLIT" if cell in UNDER_SPECIFIED_PATTERN else "MEANINGFUL_EXISTING_TECHNICAL_RULES",
    }

def source_union(fresh:Mapping[str,Any])->dict[str,dict[str,Any]]:
    out={}
    def add(sym:str,stage:str,payload:Any):
        sym=str(sym or "").upper().strip()
        if not sym:return
        r=out.setdefault(sym,{"symbol":sym,"source_stages":[],"source_payloads":{}})
        if stage not in r["source_stages"]:r["source_stages"].append(stage)
        r["source_payloads"][stage]=deepcopy(payload)
    for x in fresh.get("candidate_pool") or []:
        add(x.get("symbol"),"FRESH_ROTATION_FLOW_ADMITTED",x)
    funnel=fresh.get("funnel_evidence") if isinstance(fresh.get("funnel_evidence"),Mapping) else {}
    for x in funnel.get("flow_rejections") or []:
        add(x.get("symbol"),"FRESH_ROTATION_FLOW_REJECTED",x)
    for x in fresh.get("early_spot_expansion_candidates") or []:
        add(x.get("symbol"),"EARLY_SPOT_EXPANSION",x)
    return out

def load_state(p:Path)->dict[str,Any]:
    if not p.is_file():
        return {"schema_version":"1.0.0","last_snapshot_sha256":None,"cells":{},"known_event_ids":[],"linked_signal_ids":[]}
    return json.loads(p.read_text())

def main()->int:
    ap=argparse.ArgumentParser()
    ap.add_argument("--app-root",type=Path,default=DEFAULT_APP_ROOT)
    ap.add_argument("--fresh",type=Path,default=DEFAULT_FRESH)
    ap.add_argument("--state-root",type=Path,default=DEFAULT_STATE_ROOT)
    ap.add_argument("--max-source-age-min",type=float,default=20.0)
    args=ap.parse_args()

    sys.path.insert(0,str(args.app_root/"app"))
    from screener_v33.client import BinancePublicClient
    from screener_v33.spot_v4.strategy_matrix_shadow import CELL_RULES,evaluate_matrix

    raw=args.fresh.read_bytes();fresh=json.loads(raw)
    meta=fresh.get("metadata") if isinstance(fresh.get("metadata"),Mapping) else {}
    captured=parse_dt(meta.get("captured_at_utc"))
    now=datetime.now(UTC)
    age=(now-captured).total_seconds()/60.0
    if age< -2 or age>args.max_source_age_min:
        print(json.dumps({"status":"SKIP_STALE_OR_FUTURE_SOURCE","source_age_min":age,"captured_at":iso(captured)},sort_keys=True))
        return 3

    sources=source_union(fresh)
    client=BinancePublicClient()
    btc1=closed(client.get_klines("BTCUSDT","1h",8),captured)
    btc4=closed(client.get_klines("BTCUSDT","4h",6),captured)
    if len(btc1)<2 or len(btc4)<2:raise RuntimeError("BTC_REFERENCE_CLOSED_BARS_MISSING")

    root=args.state_root;root.mkdir(parents=True,exist_ok=True)
    state_path=root/"state.json";events_path=root/"events.jsonl"
    state=load_state(state_path)
    snapshot_sha=hashlib.sha256(raw).hexdigest()
    if state.get("last_snapshot_sha256")==snapshot_sha:
        print(json.dumps({"status":"NOOP_SAME_SOURCE_SNAPSHOT","captured_at":iso(captured),"source_sha256":snapshot_sha},sort_keys=True))
        return 0

    known=set(state.get("known_event_ids") or [])
    cells_state=state.setdefault("cells",{})
    current=[]
    new_events=[]
    stage_counts=Counter()
    full_counts=Counter()
    pattern_counts=Counter()
    full_by_stage={}
    expansion_symbols_by_stage={}
    fetch_errors=Counter()

    for symbol,row in sorted(sources.items()):
        for st in row["source_stages"]:stage_counts[st]+=1
        facts,fmeta=build_facts(client,symbol,captured,btc1,btc4)
        if facts is None:
            fetch_errors[str(fmeta.get("status"))]+=1
            current.append({"symbol":symbol,"source_stages":row["source_stages"],"feature_status":fmeta,"cells":{}})
            continue
        matrix=evaluate_matrix(facts)
        cell_rows={}
        for cell in REVIEWABLE_CELLS:
            lane,strategy=parse_cell(cell)
            sp=split_eval(cell,facts,CELL_RULES)
            key=f"{symbol}|{cell}"
            prev=cells_state.get(key) or {"full_match":False,"pattern_match":False}
            # A stale origin must not suppress a future independent origin event.
            if prev.get("full_match") and prev.get("origin_valid_until"):
                try:
                    if parse_dt(prev["origin_valid_until"]) < captured:
                        prev={**prev,"full_match":False}
                except Exception:
                    prev={**prev,"full_match":False}
            if sp["pattern_match"]:pattern_counts[cell]+=1
            if sp["full_match"]:
                full_counts[cell]+=1
                for st in row["source_stages"]:
                    full_by_stage.setdefault(st,Counter())[cell]+=1
                    if strategy in {"BREAKOUT","MOMENTUM","TREND_FOLLOWING"}:
                        expansion_symbols_by_stage.setdefault(st,set()).add(symbol)
            if sp["full_match"] and not prev.get("full_match"):
                eid=hashlib.sha256(f"{symbol}|{cell}|{iso(captured)}|FULL_MATCH_START".encode()).hexdigest()[:24]
                event={
                  "event_id":eid,"event_type":"FULL_MATCH_START",
                  "model":MODEL,"schema_version":SCHEMA_VERSION,
                  "symbol":symbol,"cell":cell,"lane":lane,"strategy":strategy,
                  "origin_first_seen_at":iso(captured),
                  "origin_valid_until":iso(captured+timedelta(hours=LANE_HORIZON_H[lane])),
                  "source_snapshot_sha256":snapshot_sha,
                  "source_stages":row["source_stages"],
                  "facts":facts,
                  "pattern_completeness":sp["pattern_completeness"],
                  "outcome_used":False,
                  "decision_authority":DECISION_AUTHORITY,
                  "execution_effect":EXECUTION_EFFECT,
                  **MUTATION_CONTRACT,
                }
                if eid not in known:
                    append_jsonl(events_path,event);new_events.append(event);known.add(eid)
                cells_state[key]={
                  "full_match":True,"pattern_match":sp["pattern_match"],
                  "origin_first_seen_at":event["origin_first_seen_at"],
                  "origin_valid_until":event["origin_valid_until"],
                  "last_seen_at":iso(captured),
                }
            else:
                prior=dict(prev)
                prior.update({"full_match":sp["full_match"],"pattern_match":sp["pattern_match"],"last_seen_at":iso(captured)})
                cells_state[key]=prior
            cell_rows[cell]={
              **sp,
              "current_full_matrix_state":matrix[cell]["state"],
              "current_full_matrix_reasons":matrix[cell]["reasons"],
            }
        current.append({
          "symbol":symbol,"source_stages":row["source_stages"],
          "source_payloads":row["source_payloads"],
          "feature_status":fmeta,"facts":facts,"cells":cell_rows,
        })

    # Link only causal forward READY signals occurring after an origin start and
    # before its valid-until boundary.
    ready_path=args.app_root/"research/spot_v4_canonical_bs_plan_ready_v1/ready_feed.json"
    linked_known=set(state.get("linked_signal_ids") or [])
    links=[]
    if ready_path.is_file():
        ready=json.loads(ready_path.read_text())
        event_rows=[]
        if events_path.is_file():
            event_rows=[json.loads(x) for x in events_path.read_text().splitlines() if x.strip()]
        by_symbol={}
        for e in event_rows:by_symbol.setdefault(e["symbol"],[]).append(e)
        for sig in ready.get("signals") or []:
            sid=str(sig.get("signal_id") or "")
            if not sid or sid in linked_known:continue
            plan=sig.get("plan") if isinstance(sig.get("plan"),Mapping) else {}
            decision=plan.get("decision_at") or sig.get("decision_at")
            if not decision:continue
            d=parse_dt(decision);symbol=str(sig.get("symbol") or "").upper()
            origins=[
              e for e in by_symbol.get(symbol,[])
              if parse_dt(e["origin_first_seen_at"])<=d<=parse_dt(e["origin_valid_until"])
            ]
            if not origins:continue
            link={
              "signal_id":sid,"symbol":symbol,"ready_at":iso(d),
              "entry_state_lane":plan.get("lane"),
              "entry_state_strategy":(((plan.get("research_annotations") or {}).get("strategy_profile") or {}).get("strategy_id")),
              "origin_strategy_matches":sorted({e["cell"] for e in origins}),
              "origin_event_ids":sorted({e["event_id"] for e in origins}),
              "outcome_used_for_lineage":False,
            }
            links.append(link);linked_known.add(sid)
    for link in links:append_jsonl(root/"ready_lineage.jsonl",link)

    summary={
      "model":MODEL,"schema_version":SCHEMA_VERSION,"status":"PASS",
      "observed_at":iso(now),"source_captured_at":iso(captured),
      "source_age_min":round(age,6),"source_sha256":snapshot_sha,
      "source_model":meta.get("model"),"source_schema_version":meta.get("schema_version"),
      "source_symbol_count":len(sources),"source_stage_counts":dict(stage_counts),
      "current_pattern_match_counts":dict(pattern_counts),
      "current_full_match_counts":dict(full_counts),
      "current_full_match_total":sum(full_counts.values()),
      "current_full_match_counts_by_source_stage":{
        st:dict(counts) for st,counts in sorted(full_by_stage.items())
      },
      "current_expansion_symbols_by_source_stage":{
        st:len(symbols) for st,symbols in sorted(expansion_symbols_by_stage.items())
      },
      "new_origin_event_count":len(new_events),
      "ready_lineage_links_new":len(links),
      "feature_error_counts":dict(fetch_errors),
      "closed_bar_policy":"close_time <= source_captured_at",
      "rs_vs_btc_role":"SELECTION_OVERLAY",
      "momentum_pattern_status":"UNDER_SPECIFIED_AFTER_RS_SPLIT",
      "origin_strategy_role":"MULTI_LABEL_RESEARCH_LINEAGE",
      "entry_state_strategy_role":"SEPARATE_LATER_STATE",
      "decision_authority":DECISION_AUTHORITY,"execution_effect":EXECUTION_EFFECT,
      **MUTATION_CONTRACT,
    }
    write_jsonl(root/"current.jsonl",current)
    atomic_json(root/"latest.json",summary)
    state.update({
      "last_snapshot_sha256":snapshot_sha,"last_captured_at":iso(captured),
      "known_event_ids":sorted(known),"linked_signal_ids":sorted(linked_known),
      "cells":cells_state,
    })
    atomic_json(state_path,state)
    print(json.dumps(summary,sort_keys=True))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
