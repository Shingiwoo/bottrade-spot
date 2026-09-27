#!/usr/bin/env python3
from __future__ import annotations

import argparse, hashlib, json, math, os
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Mapping

MODEL="SPOT_V4_A3_2_EXPECTED_MOVE_CALIBRATION_V1"
SCHEMA_VERSION="1.1.0"
PHASE_A="PHASE_A_TOP10"
PHASE_B="PHASE_B_TOTAL40"
SUPPORTED_PHASES={PHASE_A,PHASE_B}
DECISION_AUTHORITY="NONE"
EXECUTION_EFFECT="NONE"
MINIMUM_EDGE_PCT=4.0
LANE_HORIZON={"FAST":"6h","MEDIUM":"48h","SWING":"7d"}
LANE_WINDOW={"FAST":"0-6H","MEDIUM":"~1-2D","SWING":"<=7D"}

DEFAULT_RUNTIME=Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_H6=DEFAULT_RUNTIME/"research/spot_v4_h6_historical_a2_v1/dataset.jsonl"
DEFAULT_H7_ASSIGN=DEFAULT_RUNTIME/"research/spot_v4_h7_temporal_validation_v1/assignment.jsonl"
DEFAULT_FORWARD=DEFAULT_RUNTIME/"research/spot_v4_h7_temporal_validation_v1/forward_a2_snapshot.jsonl"
DEFAULT_READY_FEED=DEFAULT_RUNTIME/"research/spot_v4_canonical_bs_plan_ready_v1/ready_feed.json"
DEFAULT_OUT=DEFAULT_RUNTIME/"research/spot_v4_a3_2_expected_move_calibration_v1"

SUPPORT_POLICY={
  "STRONG":{"development":30,"validation":30,"holdout":10,"oos":5},
  "MODERATE":{"development":10,"validation":20,"holdout":5,"oos":2},
}
SPLITS=("DEVELOPMENT_2024","VALIDATION_2025","HOLDOUT_EARLY_2026","OOS_RECENT_2026")
THRESHOLDS=(4,10,20,30,50,80,100,150,300,500)

MUTATION_CONTRACT={
 "decision_authority":DECISION_AUTHORITY,"execution_effect":EXECUTION_EFFECT,
 "automatic_promotion":False,"ready_mutation":False,"paper_mutation":False,
 "telegram_mutation":False,"be_mutation":False,"live_order_change":False,
}

def canonical(v:Any)->str:
    return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"),default=str)

def sha(v:Any)->str:
    return hashlib.sha256(canonical(v).encode()).hexdigest()

def sha_file(p:Path)->str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

def load_phase_contract(
    *,
    phase:str,
    h6_path:Path,
    h6_manifest_path:Path|None,
    h7_summary_path:Path|None,
    assign_path:Path,
    forward_path:Path,
)->dict[str,Any]:
    if phase not in SUPPORTED_PHASES:
        raise ValueError(f"A3_2_PHASE_UNSUPPORTED:{phase}")
    out={
      "phase":phase,
      "h6_manifest_path":str(h6_manifest_path) if h6_manifest_path else None,
      "h6_manifest_sha256":None,
      "h7_summary_path":str(h7_summary_path) if h7_summary_path else None,
      "h7_summary_sha256":None,
    }
    if phase==PHASE_A:
        return out

    if h6_manifest_path is None or not h6_manifest_path.is_file():
        raise FileNotFoundError("A3_2_PHASE_B_H6_MANIFEST_REQUIRED")
    h6m=json.loads(h6_manifest_path.read_text())
    if (
      h6m.get("status")!="PASS"
      or h6m.get("phase")!=PHASE_B
      or int(h6m.get("dataset_row_count") or 0)!=2140
      or h6m.get("h7_gate")!="READY_TO_START"
      or h6m.get("dataset_file_sha256")!=sha_file(h6_path)
    ):
        raise ValueError("A3_2_PHASE_B_H6_CONTRACT_INVALID")

    if h7_summary_path is None or not h7_summary_path.is_file():
        raise FileNotFoundError("A3_2_PHASE_B_H7_SUMMARY_REQUIRED")
    h7=json.loads(h7_summary_path.read_text())
    integ=h7.get("integrity") or {}
    if (
      h7.get("status")!="PASS_H7_PHASE_B_TEMPORAL_VALIDATION"
      or h7.get("phase")!=PHASE_B
      or sum(int(v) for v in (h7.get("partition_counts") or {}).values())!=2140
      or integ.get("random_split_used") is not False
      or integ.get("chronological_non_overlapping") is not True
      or integ.get("historical_rows_assigned_exactly_once") is not True
      or int(integ.get("duplicate_exact_generation_rows") or 0)!=0
      or int(integ.get("historical_forward_decision_overlap_rows") or 0)!=0
      or int(integ.get("horizon_leakage_violations") or 0)!=0
      or int(integ.get("maturity_rule_violations") or 0)!=0
      or h7.get("a3_2_gate")!="READY_WITH_SUPPORT_AWARE_CELL_POLICY"
      or h7.get("calibration_performed") is not False
    ):
        raise ValueError("A3_2_PHASE_B_H7_CONTRACT_INVALID")
    if h7.get("assignment_sha256")!=sha_file(assign_path):
        raise ValueError("A3_2_PHASE_B_ASSIGNMENT_SHA_MISMATCH")
    if h7.get("forward_nonoverlap_sha256")!=sha_file(forward_path):
        raise ValueError("A3_2_PHASE_B_FORWARD_SHA_MISMATCH")

    out["h6_manifest_sha256"]=sha_file(h6_manifest_path)
    out["h7_summary_sha256"]=sha_file(h7_summary_path)
    out["historical_rows"]=2140
    out["forward_rows"]=int(h7.get("forward_nonoverlap_rows") or 0)
    return out


def read_jsonl(p:Path)->list[dict[str,Any]]:
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]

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

def pct(vals:list[float],p:float)->float|None:
    if not vals:return None
    vals=sorted(vals); pos=(len(vals)-1)*p
    lo=math.floor(pos); hi=math.ceil(pos)
    if lo==hi:return round(vals[lo],8)
    w=pos-lo
    return round(vals[lo]*(1-w)+vals[hi]*w,8)

def combo(row:Mapping[str,Any])->tuple[str,str,str]:
    d=row["decision"]
    return str(d["lane"]),str(d["strategy"]),str(d["profile"])

def exact_key(row:Mapping[str,Any])->tuple[str,str]:
    i=row["identity"]
    return str(i["opportunity_id"]),str(i["generation_id"])



def parse_dt(value:Any)->datetime:
    d=datetime.fromisoformat(str(value).replace("Z","+00:00"))
    if d.tzinfo is None:d=d.replace(tzinfo=UTC)
    return d.astimezone(UTC)

def enrich_forward_exact(forward:list[dict[str,Any]], ready_feed_path:Path)->tuple[list[dict[str,Any]],dict[str,Any]]:
    raw=ready_feed_path.read_bytes(); feed=json.loads(raw)
    idx={}
    for s in feed.get("signals",[]):
        p=s.get("plan") or {}
        k=(str(s.get("signal_id") or p.get("signal_id") or ""),
           str(s.get("opportunity_id") or p.get("opportunity_id") or ""),
           str(s.get("generation_id") or p.get("generation_id") or ""),
           str(s.get("plan_hash") or p.get("plan_hash") or ""))
        idx[k]=s
    out=[]; missing=[]; invalid=[]
    for row in forward:
        i=row["identity"]
        k=(str(i.get("signal_id") or ""),str(i.get("opportunity_id") or ""),
           str(i.get("generation_id") or ""),str(i.get("plan_hash") or ""))
        sig=idx.get(k)
        if sig is None:
            missing.append(k); continue
        plan=sig.get("plan") or {}
        ann=((plan.get("research_annotations") or {}).get("strategy_profile") or {})
        ev=ann.get("evidence_as_of")
        ok=True
        ok &= ann.get("status")=="AVAILABLE_EXACT_IDENTITY"
        ok &= ann.get("used_for_decision") is False
        ok &= ann.get("lane")==row["decision"].get("lane")
        ok &= bool(ev)
        if ev:
            ok &= parse_dt(ev)<=parse_dt(row["decision"]["ready_at"])
        if not ok:
            invalid.append({"key":list(k),"annotation":ann}); continue
        item=dict(row)
        item["_a3_2_forward_annotation"]={
            "lane":ann.get("lane"),"strategy":ann.get("strategy_id"),"profile":ann.get("profile_id"),
            "status":ann.get("status"),"used_for_decision":ann.get("used_for_decision"),
            "evidence_as_of":ann.get("evidence_as_of"),
        }
        out.append(item)
    audit={
      "ready_feed_sha256":hashlib.sha256(raw).hexdigest(),
      "ready_feed_signal_count":len(feed.get("signals",[])),
      "forward_row_count":len(forward),
      "matched_count":len(out),"missing_count":len(missing),"invalid_count":len(invalid),
      "exact_join_complete":len(out)==len(forward) and not missing and not invalid,
      "missing_keys":[list(x) for x in missing],"invalid":invalid,
    }
    return out,audit

def support_tier(counts:Mapping[str,int])->str:
    s=SUPPORT_POLICY["STRONG"]
    if counts["development"]>=s["development"] and counts["validation"]>=s["validation"] and counts["holdout"]>=s["holdout"] and counts["oos"]>=s["oos"]:
        return "STRONG"
    s=SUPPORT_POLICY["MODERATE"]
    if counts["development"]>=s["development"] and counts["validation"]>=s["validation"] and counts["holdout"]>=s["holdout"] and counts["oos"]>=s["oos"]:
        return "MODERATE"
    return "INSUFFICIENT"

def metrics(rows:list[dict[str,Any]], horizon:str, cases:Mapping[str,float]|None=None)->dict[str,Any]:
    rr=[r for r in rows if r["horizons"][horizon].get("data_complete") is True]
    mf=[float(r["horizons"][horizon]["mfe_pct"]) for r in rr]
    ma=[float(r["horizons"][horizon]["mae_pct"]) for r in rr]
    cl=[float(r["horizons"][horizon]["close_return_pct"]) for r in rr]
    out={
      "n":len(rr),
      "mfe_pct":{"p50":pct(mf,.5),"p75":pct(mf,.75),"p90":pct(mf,.9)},
      "mae_pct":{"p50":pct(ma,.5),"p75":pct(ma,.75),"p90":pct(ma,.9)},
      "close_return_pct":{"p50":pct(cl,.5),"p75":pct(cl,.75),"p90":pct(cl,.9)},
      "minimum_edge_hit_rate_pct":round(sum(v>=MINIMUM_EDGE_PCT for v in mf)/len(mf)*100,8) if mf else None,
      "failure_distribution":{
        "minimum_edge_miss_rate_pct":round(sum(v<MINIMUM_EDGE_PCT for v in mf)/len(mf)*100,8) if mf else None,
        "negative_close_rate_pct":round(sum(v<0 for v in cl)/len(cl)*100,8) if cl else None,
        "mae_le_minus_4pct_rate_pct":round(sum(v<=-4 for v in ma)/len(ma)*100,8) if ma else None,
      }
    }
    if cases:
      out["case_hit_rate_pct"]={
        k:round(sum(v>=float(x) for v in mf)/len(mf)*100,8) if mf else None
        for k,x in cases.items()
      }
    lane_minutes={"6h":360,"48h":2880,"7d":10080}[horizon]
    time_stats={}
    for t in THRESHOLDS:
      key=f"plus_{t}pct"; vals=[]
      for r in rr:
        x=r["thresholds"][key].get("time_to_hit_bar_close_min")
        if x is not None and float(x)<=lane_minutes:
          vals.append(float(x))
      time_stats[key]={
        "hit_within_lane_count":len(vals),
        "time_to_hit_min":{"p50":pct(vals,.5),"p75":pct(vals,.75),"p90":pct(vals,.9)}
      }
    out["time_to_threshold_within_lane"]=time_stats
    return out

def gate(dev:Mapping[str,Any], test:Mapping[str,Any], kind:str)->dict[str,Any]:
    if not dev["n"] or not test["n"]:
        return {"pass":False,"reason":"NO_SUPPORT"}
    dev_p50=dev["mfe_pct"]["p50"]; test_p50=test["mfe_pct"]["p50"]
    dev_hit=dev["minimum_edge_hit_rate_pct"]; test_hit=test["minimum_edge_hit_rate_pct"]
    ratio=(float(test_p50)/float(dev_p50)) if dev_p50 not in (None,0) and test_p50 is not None else None
    if kind=="validation":
        ratio_floor=.70; hit_tolerance=15.0
    elif kind=="holdout":
        ratio_floor=.60; hit_tolerance=20.0
    else:
        ratio_floor=.50; hit_tolerance=25.0
    ratio_ok=ratio is not None and ratio>=ratio_floor
    hit_ok=(dev_hit is not None and test_hit is not None and float(test_hit)>=max(0.0,float(dev_hit)-hit_tolerance))
    return {
      "pass":bool(ratio_ok and hit_ok),
      "mfe_p50_ratio_to_development":round(ratio,8) if ratio is not None else None,
      "ratio_floor":ratio_floor,
      "minimum_edge_hit_rate_delta_pp":round(float(test_hit)-float(dev_hit),8) if dev_hit is not None and test_hit is not None else None,
      "allowed_hit_rate_decline_pp":hit_tolerance,
      "ratio_ok":ratio_ok,"hit_rate_ok":hit_ok,
    }

def distribution_status_for_phase(
    *,
    tier:str,
    validation_gate:Mapping[str,Any],
    holdout_gate:Mapping[str,Any],
    oos_gate:Mapping[str,Any],
    phase:str,
)->str:
    if tier=="INSUFFICIENT":
        return "PRECALIBRATION_INSUFFICIENT_SUPPORT"
    oos_required=(phase==PHASE_B)
    temporal_gates_pass=bool(
      validation_gate.get("pass")
      and holdout_gate.get("pass")
      and (oos_gate.get("pass") if oos_required else True)
    )
    if tier=="STRONG" and temporal_gates_pass:
        return "HOLDOUT_VALIDATED_STRONG"
    if tier=="MODERATE" and temporal_gates_pass:
        return "HOLDOUT_VALIDATED_PROVISIONAL"
    if (
      oos_required
      and validation_gate.get("pass")
      and holdout_gate.get("pass")
      and not oos_gate.get("pass")
    ):
        return "HISTORICALLY_CALIBRATED_OOS_FAIL"
    return "HISTORICALLY_CALIBRATED_VALIDATION_FAIL"


def build(
    h6_path:Path,
    assign_path:Path,
    forward_path:Path,
    ready_feed_path:Path,
    out:Path,
    *,
    phase:str=PHASE_A,
    h6_manifest_path:Path|None=None,
    h7_summary_path:Path|None=None,
)->dict[str,Any]:
    phase_contract=load_phase_contract(
      phase=phase,
      h6_path=h6_path,
      h6_manifest_path=h6_manifest_path,
      h7_summary_path=h7_summary_path,
      assign_path=assign_path,
      forward_path=forward_path,
    )
    h6=read_jsonl(h6_path); assignments=read_jsonl(assign_path); forward=read_jsonl(forward_path)
    forward_enriched,forward_join_audit=enrich_forward_exact(forward,ready_feed_path)
    if not forward_join_audit["exact_join_complete"]:
        raise ValueError("A3_2_FORWARD_EXACT_IDENTITY_JOIN_INCOMPLETE")
    amap={(x["opportunity_id"],x["generation_id"]):x for x in assignments}
    if len(amap)!=len(assignments): raise ValueError("A3_2_DUP_ASSIGNMENT")
    rows_by_cell={}
    for r in h6:
      k=exact_key(r)
      a=amap.get(k)
      if a is None: raise ValueError("A3_2_MISSING_H7_ASSIGNMENT")
      if not a["horizon_eligibility"][LANE_HORIZON[r["decision"]["lane"]]]["usable"]:
        continue
      rows_by_cell.setdefault(combo(r),{}).setdefault(a["split"],[]).append(r)

    annotation_snapshot=[]
    for row in forward_enriched:
      i=row["identity"]; a=row["_a3_2_forward_annotation"]
      annotation_snapshot.append({
        "signal_id":i.get("signal_id"),"opportunity_id":i.get("opportunity_id"),
        "generation_id":i.get("generation_id"),"plan_hash":i.get("plan_hash"),
        "symbol":i.get("symbol"),"ready_at":row["decision"].get("ready_at"),
        "lane":a.get("lane"),"strategy":a.get("strategy"),"profile":a.get("profile"),
        "status":a.get("status"),"used_for_decision":a.get("used_for_decision"),
        "evidence_as_of":a.get("evidence_as_of"),
      })
    annotation_snapshot.sort(key=lambda x:(str(x["ready_at"]),str(x["signal_id"])))

    results=[]
    for cell in sorted(set(combo(r) for r in h6)):
      lane,strategy,profile=cell; horizon=LANE_HORIZON[lane]
      per=rows_by_cell.get(cell,{})
      dev_rows=per.get("DEVELOPMENT_2024",[])
      counts={
       "development":len(dev_rows),
       "validation":len(per.get("VALIDATION_2025",[])),
       "holdout":len(per.get("HOLDOUT_EARLY_2026",[])),
       "oos":len(per.get("OOS_RECENT_2026",[])),
      }
      tier=support_tier(counts)
      dev=metrics(dev_rows,horizon)
      raw=dev["mfe_pct"]
      cases=None
      if tier!="INSUFFICIENT" and raw["p50"] is not None:
        base=max(MINIMUM_EDGE_PCT,float(raw["p50"]))
        primary=max(base,float(raw["p75"]))
        stretch=max(primary,float(raw["p90"]))
        cases={"base":round(base,8),"primary":round(primary,8),"stretch":round(stretch,8)}
      split_metrics={}
      if cases:
        for sid,key in [
          ("DEVELOPMENT_2024","development"),
          ("VALIDATION_2025","validation"),
          ("HOLDOUT_EARLY_2026","holdout"),
          ("OOS_RECENT_2026","oos"),
        ]:
          split_metrics[key]=metrics(per.get(sid,[]),horizon,cases)
      else:
        for sid,key in [
          ("DEVELOPMENT_2024","development"),
          ("VALIDATION_2025","validation"),
          ("HOLDOUT_EARLY_2026","holdout"),
          ("OOS_RECENT_2026","oos"),
        ]:
          split_metrics[key]=metrics(per.get(sid,[]),horizon)

      vg=gate(split_metrics["development"],split_metrics["validation"],"validation") if tier!="INSUFFICIENT" else {"pass":False,"reason":"INSUFFICIENT_SUPPORT"}
      hg=gate(split_metrics["development"],split_metrics["holdout"],"holdout") if tier!="INSUFFICIENT" else {"pass":False,"reason":"INSUFFICIENT_SUPPORT"}
      og=gate(split_metrics["development"],split_metrics["oos"],"oos") if tier!="INSUFFICIENT" else {"pass":False,"reason":"INSUFFICIENT_SUPPORT"}

      p50=raw["p50"]
      floor_supported=bool(p50 is not None and float(p50)>=MINIMUM_EDGE_PCT)
      case_collapse=bool(cases and (cases["base"]==cases["primary"] or cases["primary"]==cases["stretch"]))

      distribution_status=distribution_status_for_phase(
        tier=tier,
        validation_gate=vg,
        holdout_gate=hg,
        oos_gate=og,
        phase=phase,
      )

      if distribution_status=="HOLDOUT_VALIDATED_STRONG" and floor_supported:
        case_status="CALIBRATED_CASE_CONTRACT_READY_RESEARCH"
      elif distribution_status.startswith("HOLDOUT_VALIDATED") and floor_supported:
        case_status="PROVISIONAL_LOW_N_NO_PROMOTION"
      elif distribution_status.startswith("HOLDOUT_VALIDATED") and not floor_supported:
        case_status="CALIBRATED_DISTRIBUTION_BELOW_MINIMUM_EDGE_FLOOR"
      else:
        case_status="NO_CALIBRATED_CASE_CONTRACT"

      frows=[r for r in forward_enriched if (
        r["_a3_2_forward_annotation"]["lane"],
        r["_a3_2_forward_annotation"]["strategy"],
        r["_a3_2_forward_annotation"]["profile"],
      )==cell]
      fmetrics=metrics(frows,horizon,cases)
      if fmetrics["n"]>=30:
        fstatus="AVAILABLE_STRONG"
      elif fmetrics["n"]>=10:
        fstatus="AVAILABLE_MODERATE"
      elif fmetrics["n"]>0:
        fstatus="LOW_N"
      else:
        fstatus="NOT_MATURE_OR_ABSENT"
      if distribution_status=="HOLDOUT_VALIDATED_STRONG" and fstatus=="AVAILABLE_STRONG":
        distribution_status="FORWARD_MONITORED_STRONG"

      results.append({
        "cell":{"lane":lane,"strategy":strategy,"profile":profile},
        "expected_window":LANE_WINDOW[lane],"endpoint_horizon":horizon,
        "support_counts":counts,"support_tier":tier,
        "development_distribution":dev,
        "calibrated_cases_pct":cases,
        "minimum_edge_pct":MINIMUM_EDGE_PCT,
        "minimum_edge_supported_at_p50":floor_supported,
        "case_collapse_due_to_floor":case_collapse,
        "validation_gate":vg,"holdout_gate":hg,"oos_gate":og,
        "distribution_status":distribution_status,
        "case_contract_status":case_status,
        "split_metrics":split_metrics,
        "forward_exact_monitor":{
          "status":fstatus,"rows_total":len(frows),"metrics":fmetrics,
          "annotation_source":"CANONICAL_READY_RESEARCH_ANNOTATION_EXACT_IDENTITY",
          "annotation_used_for_decision":False,
        },
        "promotion_allowed":False,
      })

    # Lane proxy remains as a broader monitor; exact-cell monitor comes from
    # causal research annotations joined by immutable READY identity.
    forward_proxy={}
    for lane,horizon in LANE_HORIZON.items():
      rr=[r for r in forward if str(r["decision"].get("lane"))==lane]
      m=metrics(rr,horizon)
      if m["n"]>=30: status="AVAILABLE"
      elif m["n"]>0: status="LOW_N"
      else: status="NOT_MATURE"
      forward_proxy[lane]={
        "status":status,"endpoint_horizon":horizon,"metrics":m,
        "exact_strategy_profile_monitoring":False,
        "reason":"FORWARD_A2_SNAPSHOT_DOES_NOT_CARRY_STRATEGY_PROFILE",
      }

    historical_cells={tuple((r["cell"][k] for k in ("lane","strategy","profile"))) for r in results}
    forward_combo_counts=Counter((
      r["_a3_2_forward_annotation"]["lane"],
      r["_a3_2_forward_annotation"]["strategy"],
      r["_a3_2_forward_annotation"]["profile"],
    ) for r in forward_enriched)
    forward_only_cells=[
      {"lane":c[0],"strategy":c[1],"profile":c[2],"row_count":n,
       "status":"FORWARD_ONLY_UNCALIBRATED_NO_HISTORICAL_CELL"}
      for c,n in sorted(forward_combo_counts.items()) if c not in historical_cells
    ]
    counts=Counter(r["distribution_status"] for r in results)
    case_counts=Counter(r["case_contract_status"] for r in results)
    status="PASS_A3_2_SUPPORT_AWARE_CALIBRATION_RESEARCH"
    out.mkdir(parents=True,exist_ok=True)
    write_jsonl(out/"cell_calibration.jsonl",results)
    write_jsonl(out/"forward_annotation_snapshot.jsonl",annotation_snapshot)
    summary={
      "model":MODEL,"schema_version":SCHEMA_VERSION,"status":status,
      "phase":phase,
      "generated_at":datetime.now(UTC).isoformat().replace("+00:00","Z"),
      "source_h6_manifest_path":phase_contract.get("h6_manifest_path"),
      "source_h6_manifest_sha256":phase_contract.get("h6_manifest_sha256"),
      "source_h7_summary_path":phase_contract.get("h7_summary_path"),
      "source_h7_summary_sha256":phase_contract.get("h7_summary_sha256"),
      "source_h6_sha256":sha_file(h6_path),
      "source_h7_assignment_sha256":sha_file(assign_path),
      "source_forward_snapshot_sha256":sha_file(forward_path),
      "source_ready_feed_sha256":forward_join_audit["ready_feed_sha256"],
      "forward_annotation_snapshot_rows":len(annotation_snapshot),
      "forward_annotation_snapshot_sha256":sha_file(out/"forward_annotation_snapshot.jsonl"),
      "forward_exact_identity_join":forward_join_audit,
      "source_h6_rows":len(h6),"cell_count":len(results),
      "support_policy":SUPPORT_POLICY,
      "lane_horizon":LANE_HORIZON,
      "calibration_policy":{
        "fit_source":"DEVELOPMENT_2024_ONLY",
        "base_case":"max(4%, development MFE P50)",
        "primary_case":"max(base, development MFE P75)",
        "stretch_case":"max(primary, development MFE P90)",
        "validation_and_holdout_used_for_fit":False,
        "oos_used_for_fit":False,
        "forward_used_for_fit":False,
      },
      "distribution_status_counts":dict(counts),
      "case_contract_status_counts":dict(case_counts),
      "forward_lane_proxy":forward_proxy,
      "forward_exact_cell_monitoring_available":True,
      "forward_only_cells":forward_only_cells,
      "calibration_dataset_sha256":sha(results),
      "runtime_expected_move_mode_change":False,
      "runtime_expected_move_mode":"PRECALIBRATION",
      "a4_gate":"READY_FOR_RESEARCH_INTEGRATION_WITH_FALLBACKS",
      "a4_started":False,
      **MUTATION_CONTRACT,
    }
    atomic_json(out/"summary.json",summary)
    atomic_json(out/"manifest.json",{
      "model":MODEL,"schema_version":SCHEMA_VERSION,"status":status,
      "phase":phase,
      "source_h6_manifest_sha256":summary.get("source_h6_manifest_sha256"),
      "source_h7_summary_sha256":summary.get("source_h7_summary_sha256"),
      "cell_count":len(results),"calibration_dataset_sha256":summary["calibration_dataset_sha256"],
      "runtime_expected_move_mode_change":False,"a4_gate":summary["a4_gate"],
      **MUTATION_CONTRACT,
    })
    return summary

def main()->int:
    p=argparse.ArgumentParser()
    p.add_argument("--h6",type=Path,default=DEFAULT_H6)
    p.add_argument("--assignment",type=Path,default=DEFAULT_H7_ASSIGN)
    p.add_argument("--forward",type=Path,default=DEFAULT_FORWARD)
    p.add_argument("--ready-feed",type=Path,default=DEFAULT_READY_FEED)
    p.add_argument("--output",type=Path,default=DEFAULT_OUT)
    p.add_argument("--phase",choices=sorted(SUPPORTED_PHASES),default=PHASE_A)
    p.add_argument("--h6-manifest",type=Path)
    p.add_argument("--h7-summary",type=Path)
    a=p.parse_args()
    r=build(
      a.h6,a.assignment,a.forward,a.ready_feed,a.output,
      phase=a.phase,
      h6_manifest_path=a.h6_manifest,
      h7_summary_path=a.h7_summary,
    )
    print(json.dumps(r,indent=2,sort_keys=True))
    return 0 if r["status"].startswith("PASS") else 2

if __name__=="__main__":
    raise SystemExit(main())
