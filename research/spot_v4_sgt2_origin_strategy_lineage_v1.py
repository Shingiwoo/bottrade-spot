#!/usr/bin/env python3
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import UTC, datetime, timedelta
import importlib.util
import json
import math
import os
from pathlib import Path
import sys
from typing import Any, Mapping

MODEL="SPOT_V4_SGT2_ORIGIN_STRATEGY_LINEAGE_V1"
SCHEMA_VERSION="1.1.0"
PHASE_A="PHASE_A_TOP10"
PHASE_B="PHASE_B_TOTAL40"
SUPPORTED_PHASES={PHASE_A,PHASE_B}
DECISION_AUTHORITY="NONE"
EXECUTION_EFFECT="NONE"

RUNTIME=Path("/home/coin_screener_v4_0_0_rc1_1")
H3_ROOT=RUNTIME/"research/spot_v4_h3_historical_universe_v1/full_phase_a"
H6_DATASET=RUNTIME/"research/spot_v4_h6_historical_a2_v1/dataset.jsonl"
DEFAULT_OUT=RUNTIME/"research/spot_v4_sgt2_origin_strategy_lineage_v1"

OVERLAY_RULE_KEYS=frozenset({"rs_15m_vs_btc_pp","rs_1h_vs_btc_pp","rs_4h_vs_btc_pp"})
REVIEWABLE_CELLS=(
 "FAST_BREAKOUT","FAST_PULLBACK","FAST_MOMENTUM",
 "MEDIUM_BREAKOUT","MEDIUM_PULLBACK","MEDIUM_MOMENTUM","MEDIUM_TREND_FOLLOWING",
 "SWING_BREAKOUT","SWING_PULLBACK","SWING_MOMENTUM","SWING_TREND_FOLLOWING",
)
LANE_HORIZON_H={"FAST":6,"MEDIUM":48,"SWING":168}
THRESHOLDS=(4,10,20)
EXPANSION_FAMILIES=frozenset({"BREAKOUT","MOMENTUM","TREND_FOLLOWING"})

# Removing RS-vs-BTC from the current rules does not automatically make every
# remaining rule set a semantically complete pure Strategy. Momentum is
# explicitly under-specified because current Momentum thresholds derive most of
# their strength from relative-strength constraints.
PATTERN_COMPLETENESS={
 "FAST_BREAKOUT":"MEANINGFUL_EXISTING_TECHNICAL_RULES",
 "FAST_PULLBACK":"MEANINGFUL_EXISTING_TECHNICAL_RULES",
 "FAST_MOMENTUM":"UNDER_SPECIFIED_AFTER_RS_SPLIT",
 "MEDIUM_BREAKOUT":"MEANINGFUL_EXISTING_TECHNICAL_RULES",
 "MEDIUM_PULLBACK":"MEANINGFUL_EXISTING_TECHNICAL_RULES",
 "MEDIUM_MOMENTUM":"UNDER_SPECIFIED_AFTER_RS_SPLIT",
 "MEDIUM_TREND_FOLLOWING":"MEANINGFUL_EXISTING_TECHNICAL_RULES",
 "SWING_BREAKOUT":"MEANINGFUL_EXISTING_TECHNICAL_RULES",
 "SWING_PULLBACK":"MEANINGFUL_EXISTING_TECHNICAL_RULES",
 "SWING_MOMENTUM":"UNDER_SPECIFIED_AFTER_RS_SPLIT",
 "SWING_TREND_FOLLOWING":"MEANINGFUL_EXISTING_TECHNICAL_RULES",
}

def _load_sgt1():
    p=Path(__file__).resolve().with_name("spot_v4_sgt1_historical_strategy_ground_truth_v1.py")
    spec=importlib.util.spec_from_file_location("spot_v4_sgt1_for_sgt2",p)
    if spec is None or spec.loader is None:
        raise RuntimeError("SGT1_IMPORT_SPEC_FAILED")
    mod=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=mod
    spec.loader.exec_module(mod)
    return mod

SGT1=_load_sgt1()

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

def parse_dt(value:Any)->datetime:
    d=datetime.fromisoformat(str(value).replace("Z","+00:00"))
    if d.tzinfo is None:d=d.replace(tzinfo=UTC)
    return d.astimezone(UTC)

def parse_cell(cell:str)->tuple[str,str]:
    for lane in ("FAST","MEDIUM","SWING"):
        p=lane+"_"
        if cell.startswith(p):return lane,cell[len(p):]
    return "UNKNOWN",cell

def percentile(vals:list[float],p:float)->float|None:
    if not vals:return None
    vals=sorted(vals)
    pos=(len(vals)-1)*p
    lo=int(math.floor(pos));hi=int(math.ceil(pos))
    if lo==hi:return round(vals[lo],8)
    w=pos-lo
    return round(vals[lo]*(1-w)+vals[hi]*w,8)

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
    raise ValueError(f"RULE_OPERATOR_UNSUPPORTED:{rule.op}")

def split_rules(cell:str,cell_rules:Mapping[str,Any])->dict[str,Any]:
    rules=list(cell_rules[cell])
    pattern=[r for r in rules if r.key not in OVERLAY_RULE_KEYS]
    overlay=[r for r in rules if r.key in OVERLAY_RULE_KEYS]
    return {"pattern":pattern,"overlay":overlay}

def eval_split(cell:str,facts:Mapping[str,Any],cell_rules:Mapping[str,Any])->dict[str,Any]:
    parts=split_rules(cell,cell_rules)
    pattern_ok=all(rule_passes(r,facts) for r in parts["pattern"])
    overlay_ok=all(rule_passes(r,facts) for r in parts["overlay"]) if parts["overlay"] else True
    return {
      "pattern_match":pattern_ok,
      "overlay_pass":overlay_ok,
      "full_match":pattern_ok and overlay_ok,
      "pattern_completeness":PATTERN_COMPLETENESS[cell],
      "pattern_rules":[{"key":r.key,"op":r.op,"value":r.value} for r in parts["pattern"]],
      "overlay_rules":[{"key":r.key,"op":r.op,"value":r.value} for r in parts["overlay"]],
    }

def summarize(events:list[dict[str,Any]])->dict[str,Any]:
    mf=[float(x["future_mfe_pct"]) for x in events if x.get("future_mfe_pct") is not None]
    return {
      "event_n":len(events),
      "outcome_n":len(mf),
      "mfe_p50":percentile(mf,.5),
      "mfe_p75":percentile(mf,.75),
      "hit_rates_pct":{
        f"plus_{t}":round(sum(v>=t for v in mf)/len(mf)*100,8) if mf else None
        for t in THRESHOLDS
      },
    }

def _h3_file(h3_root:Path,phase:str,year:int)->Path:
    if phase==PHASE_A:
        return h3_root/f"h3_phase_a_{year}.parquet"
    if phase==PHASE_B:
        return h3_root/f"h3_phase_b_40_{year}.parquet"
    raise ValueError(f"SGT2_PHASE_UNSUPPORTED:{phase}")


def build(
    years:tuple[int,...],
    out:Path,
    *,
    phase:str=PHASE_A,
    h3_root:Path=H3_ROOT,
    h6_dataset:Path=H6_DATASET,
)->dict[str,Any]:
    import pyarrow.parquet as pq
    from screener_v33.spot_v4.strategy_matrix_shadow import CELL_RULES

    if phase not in SUPPORTED_PHASES:
        raise ValueError(f"SGT2_PHASE_UNSUPPORTED:{phase}")
    pattern_events=[]
    full_events=[]
    current_states={}
    h3_rows_by_year={}
    btc_positive={}

    for year in years:
        h3_path=_h3_file(h3_root,phase,year)
        if not h3_path.is_file():
            raise FileNotFoundError(f"SGT2_H3_MISSING:{h3_path}")
        rows=pq.read_table(h3_path).to_pylist()
        rows=[r for r in rows if r.get("symbol_existed") and r.get("market_data_available")]
        h3_rows_by_year[year]=len(rows)
        by_symbol=defaultdict(list)
        for row in rows:by_symbol[str(row["symbol"])].append(row)

        for symbol,srows in sorted(by_symbol.items()):
            frames=SGT1.load_frames(symbol,year)
            for row in sorted(srows,key=lambda x:x["snapshot_at_ms"]):
                ms=int(row["snapshot_at_ms"])
                facts=SGT1.facts_at(ms,row,frames)
                if facts is None:continue
                entry=SGT1.current_close_1h(ms,frames)
                if entry in (None,0):continue
                for cell in REVIEWABLE_CELLS:
                    lane,strategy=parse_cell(cell)
                    split=eval_split(cell,facts,CELL_RULES)
                    key=(symbol,cell)
                    prev=current_states.get(key,{"pattern":False,"full":False})

                    if split["pattern_match"] and not prev["pattern"]:
                        mfe=SGT1.future_mfe(ms,entry,frames,LANE_HORIZON_H[lane])
                        pattern_events.append({
                          "event_type":"PATTERN_START","year":year,
                          "symbol":symbol,"snapshot_at":row["snapshot_at"],
                          "snapshot_at_ms":ms,"cell":cell,"lane":lane,"strategy":strategy,
                          "pattern_completeness":split["pattern_completeness"],
                          "overlay_pass_at_origin":split["overlay_pass"],
                          "entry_reference":entry,
                          "future_mfe_pct":round(mfe,8) if mfe is not None else None,
                          "fresh_rotation_eligible":bool(row.get("fresh_rotation_eligible")),
                        })
                    if split["full_match"] and not prev["full"]:
                        mfe=SGT1.future_mfe(ms,entry,frames,LANE_HORIZON_H[lane])
                        full_events.append({
                          "event_type":"FULL_MATCH_START","year":year,
                          "symbol":symbol,"snapshot_at":row["snapshot_at"],
                          "snapshot_at_ms":ms,"cell":cell,"lane":lane,"strategy":strategy,
                          "pattern_completeness":split["pattern_completeness"],
                          "entry_reference":entry,
                          "future_mfe_pct":round(mfe,8) if mfe is not None else None,
                          "fresh_rotation_eligible":bool(row.get("fresh_rotation_eligible")),
                          "lineage_valid_until":(
                            parse_dt(row["snapshot_at"])+timedelta(hours=LANE_HORIZON_H[lane])
                          ).isoformat().replace("+00:00","Z"),
                        })
                    current_states[key]={"pattern":split["pattern_match"],"full":split["full_match"]}

        # BTC benchmark-neutral technical positive-control summary per year.
        btc_patterns=[x for x in pattern_events if x["year"]==year and x["symbol"]=="BTCUSDT"]
        btc_positive[str(year)]={
          cell:summarize([x for x in btc_patterns if x["cell"]==cell])
          for cell in REVIEWABLE_CELLS
          if PATTERN_COMPLETENESS[cell]!="UNDER_SPECIFIED_AFTER_RS_SPLIT"
        }

    # Altcoin comparison only; BTC cannot pass RS-vs-self by design.
    cells={}
    for cell in REVIEWABLE_CELLS:
        p=[x for x in pattern_events if x["cell"]==cell and x["symbol"]!="BTCUSDT"]
        f=[x for x in full_events if x["cell"]==cell and x["symbol"]!="BTCUSDT"]
        ps=summarize(p);fs=summarize(f)
        pp=ps["hit_rates_pct"]["plus_4"];fp=fs["hit_rates_pct"]["plus_4"]
        cells[cell]={
          "pattern_completeness":PATTERN_COMPLETENESS[cell],
          "pattern_only":ps,
          "current_full_matrix":fs,
          "overlay_retention_pct":round(len(f)/len(p)*100,8) if p else None,
          "overlay_plus4_precision_lift_pp":round(fp-pp,8) if fp is not None and pp is not None else None,
        }

    # Origin lineage: current full-matrix origin events are valid through their
    # lane horizon. This is deliberately conservative and does not use future
    # outcome to choose an origin.
    if not h6_dataset.is_file():
        raise FileNotFoundError(f"SGT2_H6_MISSING:{h6_dataset}")
    h6=[json.loads(x) for x in h6_dataset.read_text().splitlines() if x.strip()]
    selected_years=set(int(y) for y in years)
    h6=[
      row for row in h6
      if parse_dt((row.get("decision") or {}).get("ready_at")).year in selected_years
    ]
    by_symbol=defaultdict(list)
    for e in full_events:
        if e["symbol"]!="BTCUSDT":
            by_symbol[e["symbol"]].append(e)
    for xs in by_symbol.values():
        xs.sort(key=lambda x:x["snapshot_at_ms"])

    lineage_rows=[]
    for anchor in h6:
        ready=parse_dt(anchor["decision"]["ready_at"])
        symbol=str(anchor["identity"]["symbol"])
        h6_strategy=str(anchor["decision"].get("strategy") or "")
        candidates=[]
        for e in by_symbol.get(symbol,[]):
            start=parse_dt(e["snapshot_at"])
            end=parse_dt(e["lineage_valid_until"])
            if start<=ready<=end:
                candidates.append(e)
        # Preserve all eligible origins; never collapse them to one owner here.
        expansion=sorted({
          e["cell"] for e in candidates if e["strategy"] in EXPANSION_FAMILIES
        })
        all_cells=sorted({e["cell"] for e in candidates})
        lineage_rows.append({
          "signal_id":anchor["identity"]["signal_id"],
          "symbol":symbol,
          "ready_at":anchor["decision"]["ready_at"],
          "entry_state_lane":anchor["decision"].get("lane"),
          "entry_state_strategy":h6_strategy,
          "entry_state_profile":anchor["decision"].get("profile"),
          "origin_strategy_matches":all_cells,
          "origin_expansion_matches":expansion,
          "origin_lineage_found":bool(all_cells),
          "origin_expansion_found":bool(expansion),
          "strategy_label_changed_from_expansion_to_pullback":bool(
              h6_strategy=="PULLBACK" and expansion
          ),
          "selection_policy":"FULL_CURRENT_MATRIX_MATCH_START_WITHIN_ITS_LANE_HORIZON",
          "outcome_used_for_lineage":False,
        })

    pull=[x for x in lineage_rows if x["entry_state_strategy"]=="PULLBACK"]
    changed=[x for x in pull if x["strategy_label_changed_from_expansion_to_pullback"]]
    lineage_summary={
      "h6_anchor_n":len(lineage_rows),
      "origin_lineage_found_n":sum(x["origin_lineage_found"] for x in lineage_rows),
      "origin_expansion_found_n":sum(x["origin_expansion_found"] for x in lineage_rows),
      "h6_pullback_n":len(pull),
      "pullback_with_valid_expansion_origin_n":len(changed),
      "pullback_with_valid_expansion_origin_pct":round(len(changed)/len(pull)*100,8) if pull else None,
      "changed_origin_cell_counts":dict(Counter(
        c for x in changed for c in x["origin_expansion_matches"]
      )),
    }

    # PEPE lineage smoking gun, if present.
    pepe=[
      x for x in lineage_rows
      if x["symbol"]=="PEPEUSDT"
      and str(x["ready_at"]).startswith("2024-04-19T12:59:59")
    ]

    result={
      "model":MODEL,"schema_version":SCHEMA_VERSION,
      "status":"PASS_SGT2_RESEARCH_DIAGNOSTIC",
      "years":list(years),
      "phase":phase,
      "scope":(
        "PHASE_A_TOP10_PATTERN_OVERLAY_SPLIT_AND_ORIGIN_LINEAGE"
        if phase==PHASE_A else
        "PHASE_B_40_PATTERN_OVERLAY_SPLIT_AND_ORIGIN_LINEAGE"
      ),
      "h3_root":str(h3_root),
      "h6_dataset":str(h6_dataset),
      "rule_split_contract":{
        "selection_overlay_keys":sorted(OVERLAY_RULE_KEYS),
        "no_new_thresholds_invented":True,
        "momentum_pattern_status":"UNDER_SPECIFIED_AFTER_RS_SPLIT",
        "reversal_status":"EXCLUDED_CURRENTLY_UNDER_SPECIFIED",
      },
      "h3_rows_by_year":h3_rows_by_year,
      "pattern_event_rows":len(pattern_events),
      "full_matrix_event_rows":len(full_events),
      "cells":cells,
      "btc_benchmark_neutral_positive_control":btc_positive,
      "lineage":lineage_summary,
      "pepe_2024_04_19_lineage":pepe,
      "architecture_recommendation":{
        "origin_strategy_matches":"freeze before Discovery/Admission loss",
        "selection_overlay":"store RS-vs-BTC separately",
        "entry_state_strategy":"record separately at entry/retest",
        "do_not_overwrite_origin_with_entry_state":True,
        "production_change_authorized":False,
      },
      "decision_authority":DECISION_AUTHORITY,
      "execution_effect":EXECUTION_EFFECT,
      "production_mutation":False,
      "strategy_mutation":False,
      "ready_mutation":False,
      "paper_mutation":False,
      "telegram_mutation":False,
      "be_mutation":False,
      "live_order_change":False,
    }

    out.mkdir(parents=True,exist_ok=True)
    write_jsonl(out/"pattern_events.jsonl",pattern_events)
    write_jsonl(out/"full_matrix_origin_events.jsonl",full_events)
    write_jsonl(out/"h6_origin_lineage.jsonl",lineage_rows)
    atomic_json(out/"summary.json",result)
    return result

def main()->int:
    p=argparse.ArgumentParser()
    p.add_argument("--output",type=Path,default=DEFAULT_OUT)
    p.add_argument("--years",nargs="+",type=int,default=[2024,2025,2026])
    p.add_argument("--phase",choices=sorted(SUPPORTED_PHASES),default=PHASE_A)
    p.add_argument("--h3-root",type=Path,default=H3_ROOT)
    p.add_argument("--h6-dataset",type=Path,default=H6_DATASET)
    a=p.parse_args()
    r=build(
      tuple(a.years),a.output,
      phase=a.phase,
      h3_root=a.h3_root,
      h6_dataset=a.h6_dataset,
    )
    print(json.dumps(r,indent=2,sort_keys=True))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
