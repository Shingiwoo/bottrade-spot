#!/usr/bin/env python3
from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
from datetime import UTC, datetime
import hashlib
import json
import math
import os
from pathlib import Path
from typing import Any, Mapping

MODEL="SPOT_V4_A4_STRATEGY_PROFILE_INTEGRATION_V1"
SCHEMA_VERSION="1.1.0"
PHASE_A="PHASE_A_TOP10"
PHASE_B="PHASE_B_TOTAL40"
SUPPORTED_PHASES={PHASE_A,PHASE_B}
DECISION_AUTHORITY="NONE"
EXECUTION_EFFECT="NONE"

DEFAULT_RUNTIME=Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_READY=DEFAULT_RUNTIME/"research/spot_v4_canonical_bs_plan_ready_v1/ready_feed.json"
DEFAULT_A32=DEFAULT_RUNTIME/"research/spot_v4_a3_2_expected_move_calibration_v1/cell_calibration.jsonl"
DEFAULT_F2=DEFAULT_RUNTIME/"research/spot_v4_expected_move_research_v1/frozen/precalibration_v1_20260925/expected_move.jsonl"
DEFAULT_OUT=DEFAULT_RUNTIME/"research/spot_v4_a4_strategy_profile_integration_v1"

MAGNITUDE_BUCKETS=(
 ("NORMAL",5.0,15.0),
 ("STRONG",15.0,30.0),
 ("MAJOR",30.0,50.0),
 ("EXTREME",50.0,100.0),
 ("PARABOLIC",100.0,300.0),
 ("HYPER",300.0,1000.0),
 ("LSK_CLASS",1000.0,float("inf")),
)

MUTATION_CONTRACT={
 "decision_authority":DECISION_AUTHORITY,
 "execution_effect":EXECUTION_EFFECT,
 "automatic_promotion":False,
 "canonical_strategy_profile_promotion":False,
 "canonical_expected_move_promotion":False,
 "canonical_target_mutation":False,
 "canonical_exit_mutation":False,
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

def read_jsonl(p:Path)->list[dict[str,Any]]:
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]

def write_jsonl(p:Path,rows:list[dict[str,Any]])->None:
    p.parent.mkdir(parents=True,exist_ok=True)
    t=p.with_suffix(p.suffix+".tmp")
    t.write_text("".join(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n" for r in rows))
    os.replace(t,p)

def atomic_json(p:Path,v:Mapping[str,Any])->None:
    p.parent.mkdir(parents=True,exist_ok=True)
    t=p.with_suffix(p.suffix+".tmp")
    t.write_text(json.dumps(dict(v),indent=2,sort_keys=True)+"\n")
    os.replace(t,p)

def load_a32_contract(
    *,
    phase:str,
    a32_path:Path,
    a32_manifest_path:Path|None,
)->dict[str,Any]:
    if phase not in SUPPORTED_PHASES:
        raise ValueError(f"A4_PHASE_UNSUPPORTED:{phase}")
    out={
      "phase":phase,
      "a3_2_manifest_path":str(a32_manifest_path) if a32_manifest_path else None,
      "a3_2_manifest_sha256":None,
    }
    if phase==PHASE_A:
        return out
    if a32_manifest_path is None or not a32_manifest_path.is_file():
        raise FileNotFoundError("A4_PHASE_B_A3_2_MANIFEST_REQUIRED")
    m=json.loads(a32_manifest_path.read_text())
    rows=read_jsonl(a32_path)
    if (
      m.get("status")!="PASS_A3_2_SUPPORT_AWARE_CALIBRATION_RESEARCH"
      or m.get("phase")!=PHASE_B
      or int(m.get("cell_count") or 0)!=9
      or m.get("runtime_expected_move_mode_change") is not False
      or m.get("a4_gate")!="READY_FOR_RESEARCH_INTEGRATION_WITH_FALLBACKS"
      or m.get("calibration_dataset_sha256")!=sha(rows)
    ):
        raise ValueError("A4_PHASE_B_A3_2_CONTRACT_INVALID")
    out["a3_2_manifest_sha256"]=sha_file(a32_manifest_path)
    out["a3_2_calibration_semantic_sha256"]=m.get("calibration_dataset_sha256")
    out["a3_2_cell_count"]=len(rows)
    return out


def bucket(value:Any)->str|None:
    try:v=float(value)
    except (TypeError,ValueError):return None
    if not math.isfinite(v):return None
    for name,lo,hi in MAGNITUDE_BUCKETS:
        if lo<=v<hi:return name
    return None

def target_distribution_band(target_pct:Any, distribution:Mapping[str,Any]|None)->str|None:
    if not distribution:return None
    try:t=float(target_pct)
    except (TypeError,ValueError):return None
    mfe=distribution.get("mfe_pct") if isinstance(distribution.get("mfe_pct"),Mapping) else {}
    p50=mfe.get("p50");p75=mfe.get("p75");p90=mfe.get("p90")
    if p50 is None:return None
    if t<=float(p50):return "AT_OR_BELOW_P50"
    if p75 is not None and t<=float(p75):return "P50_TO_P75"
    if p90 is not None and t<=float(p90):return "P75_TO_P90"
    return "ABOVE_P90"

def validate_annotation(signal:Mapping[str,Any])->dict[str,Any]:
    plan=signal.get("plan") if isinstance(signal.get("plan"),Mapping) else {}
    ann=((plan.get("research_annotations") or {}).get("strategy_profile") or {})
    decision_at=plan.get("decision_at") or signal.get("decision_at")
    status=ann.get("status")
    if status!="AVAILABLE_EXACT_IDENTITY":
        return {
          "usable":False,"reason":str(status or "MISSING"),
          "strategy":None,"profile":None,"annotation":deepcopy(ann),
        }
    checks={
      "used_for_decision_false":ann.get("used_for_decision") is False,
      "lane_matches":ann.get("lane")==plan.get("lane"),
      "evidence_as_of_present":bool(ann.get("evidence_as_of")),
      "evidence_not_after_decision":False,
    }
    if ann.get("evidence_as_of") and decision_at:
        checks["evidence_not_after_decision"]=parse_dt(ann["evidence_as_of"])<=parse_dt(decision_at)
    usable=all(checks.values())
    return {
      "usable":usable,
      "reason":"PASS" if usable else "ANNOTATION_CAUSALITY_OR_IDENTITY_FAIL",
      "strategy":ann.get("strategy_id") if usable else None,
      "profile":ann.get("profile_id") if usable else None,
      "annotation":deepcopy(ann),
      "checks":checks,
    }

def select_expected_move(
    *,
    calibration:Mapping[str,Any]|None,
    f2:Mapping[str,Any]|None,
    expected_window:str|None,
)->dict[str,Any]:
    if calibration is not None:
        case_status=str(calibration.get("case_contract_status") or "")
        dist_status=str(calibration.get("distribution_status") or "")
        base={
          "source":"A3_2_SUPPORT_AWARE_CALIBRATION",
          "distribution_status":dist_status,
          "case_contract_status":case_status,
          "support_tier":calibration.get("support_tier"),
          "expected_window":calibration.get("expected_window") or expected_window,
          "endpoint_horizon":calibration.get("endpoint_horizon"),
          "development_distribution":deepcopy(calibration.get("development_distribution")),
          "forward_exact_monitor":deepcopy(calibration.get("forward_exact_monitor")),
          "promotion_allowed":False,
        }
        if case_status=="CALIBRATED_DISTRIBUTION_BELOW_MINIMUM_EDGE_FLOOR":
            return {
              **base,
              "selection_status":"CALIBRATED_DISTRIBUTION_ONLY_BELOW_EDGE_FLOOR",
              "research_cases_pct":None,
              "tradable_case_contract_usable":False,
              "fallback_reason":"A3_2_P50_BELOW_MINIMUM_EDGE",
            }
        if case_status=="PROVISIONAL_LOW_N_NO_PROMOTION":
            return {
              **base,
              "selection_status":"PROVISIONAL_CALIBRATED_CASES_NO_PROMOTION",
              "research_cases_pct":deepcopy(calibration.get("calibrated_cases_pct")),
              "tradable_case_contract_usable":False,
              "fallback_reason":"A3_2_LOW_N_PROVISIONAL",
            }
        if case_status=="CALIBRATED_CASE_CONTRACT_READY_RESEARCH":
            return {
              **base,
              "selection_status":"CALIBRATED_CASES_RESEARCH_READY_NOT_PROMOTED",
              "research_cases_pct":deepcopy(calibration.get("calibrated_cases_pct")),
              "tradable_case_contract_usable":False,
              "fallback_reason":"A4_RESEARCH_ONLY_NO_PROMOTION",
            }
        # Unsupported or recent-OOS-failed A3.2 cells may still use frozen
        # row-local F2 as PRECALIBRATION hypothesis only.
        oos_failed=(dist_status=="HISTORICALLY_CALIBRATED_OOS_FAIL")
        if f2 is not None:
            return {
              **base,
              "source":"F2_PRECALIBRATION_ROW_LOCAL_FALLBACK_WITH_A3_2_UNSUPPORTED_CELL",
              "selection_status":"PRECALIBRATION_ROW_LOCAL_FALLBACK",
              "research_cases_pct":{
                "base":f2.get("base_case_pct"),
                "primary":f2.get("primary_case_pct"),
                "stretch":f2.get("stretch_case_pct"),
              },
              "f2_expected_move_sha256":f2.get("expected_move_sha256"),
              "f2_magnitude_candidates":deepcopy(f2.get("magnitude_candidates")),
              "f2_continuation_capacity":deepcopy(f2.get("continuation_capacity")),
              "tradable_case_contract_usable":False,
              "fallback_reason":"A3_2_OOS_FAIL" if oos_failed else "A3_2_INSUFFICIENT_SUPPORT",
            }
        return {
          **base,
          "selection_status":(
            "NO_CASE_CONTRACT_A3_2_OOS_FAIL_AND_NO_F2"
            if oos_failed else
            "NO_CASE_CONTRACT_A3_2_INSUFFICIENT_AND_NO_F2"
          ),
          "research_cases_pct":None,
          "tradable_case_contract_usable":False,
          "fallback_reason":(
            "A3_2_OOS_FAIL_NO_F2_OVERLAP"
            if oos_failed else
            "A3_2_INSUFFICIENT_SUPPORT_NO_F2_OVERLAP"
          ),
        }
    if f2 is not None:
        return {
          "source":"F2_PRECALIBRATION_ROW_LOCAL_FALLBACK_NO_A3_2_CELL",
          "selection_status":"PRECALIBRATION_ROW_LOCAL_FALLBACK",
          "expected_window":f2.get("expected_window") or expected_window,
          "research_cases_pct":{
            "base":f2.get("base_case_pct"),
            "primary":f2.get("primary_case_pct"),
            "stretch":f2.get("stretch_case_pct"),
          },
          "f2_expected_move_sha256":f2.get("expected_move_sha256"),
          "f2_magnitude_candidates":deepcopy(f2.get("magnitude_candidates")),
          "f2_continuation_capacity":deepcopy(f2.get("continuation_capacity")),
          "promotion_allowed":False,
          "tradable_case_contract_usable":False,
          "fallback_reason":"NO_A3_2_HISTORICAL_CELL",
        }
    return {
      "source":"NONE",
      "selection_status":"NO_EXPECTED_MOVE_EVIDENCE",
      "expected_window":expected_window,
      "research_cases_pct":None,
      "promotion_allowed":False,
      "tradable_case_contract_usable":False,
      "fallback_reason":"NO_A3_2_CELL_AND_NO_F2",
    }

def build(
    ready_path:Path,
    a32_path:Path,
    f2_path:Path,
    out:Path,
    *,
    phase:str=PHASE_A,
    a32_manifest_path:Path|None=None,
)->dict[str,Any]:
    phase_contract=load_a32_contract(
      phase=phase,
      a32_path=a32_path,
      a32_manifest_path=a32_manifest_path,
    )
    ready_raw=ready_path.read_bytes()
    ready=json.loads(ready_raw)
    signals=ready.get("signals") if isinstance(ready.get("signals"),list) else []
    a32=read_jsonl(a32_path)
    f2rows=read_jsonl(f2_path)

    calmap={
      (str(r["cell"]["lane"]),str(r["cell"]["strategy"]),str(r["cell"]["profile"])):r
      for r in a32
    }
    f2map={str(r["identity"].get("signal_id") or ""):r for r in f2rows}

    overlays=[]
    seen=set()
    identity_failures=[]
    annotation_counts=Counter()
    annotation_reason_counts=Counter()
    expected_counts=Counter()
    integration_counts=Counter()
    calibration_cell_hits=Counter()
    f2_overlap=0
    f2_plan_hash_mismatch=0

    for signal in signals:
        sid=str(signal.get("signal_id") or "")
        if not sid or sid in seen:
            identity_failures.append({"signal_id":sid,"reason":"MISSING_OR_DUPLICATE_SIGNAL_ID"})
            continue
        seen.add(sid)
        plan=signal.get("plan") if isinstance(signal.get("plan"),Mapping) else {}
        if signal.get("canonical_ready") is not True or plan.get("canonical_ready") is not True or plan.get("immutable") is not True:
            identity_failures.append({"signal_id":sid,"reason":"SOURCE_PLAN_NOT_IMMUTABLE_CANONICAL_READY"})
            continue
        for k in ("opportunity_id","generation_id"):
            if str(signal.get(k) or "")!=str(plan.get(k) or ""):
                identity_failures.append({"signal_id":sid,"reason":f"IDENTITY_MISMATCH_{k}"})
                break
        else:
            pass
        if identity_failures and identity_failures[-1].get("signal_id")==sid:
            continue

        ann=validate_annotation(signal)
        annotation_counts["USABLE" if ann["usable"] else "UNUSABLE"]+=1
        annotation_reason_counts[ann["reason"]]+=1
        lane=str(plan.get("lane") or "") or None
        f2=f2map.get(sid)
        if f2 is not None:
            f2_overlap+=1
            if str((f2.get("identity") or {}).get("plan_hash") or "")!=str(signal.get("plan_hash") or ""):
                f2_plan_hash_mismatch+=1
                f2=None

        calibration=None
        strategy=ann["strategy"];profile=ann["profile"]
        if ann["usable"]:
            calibration=calmap.get((str(lane),str(strategy),str(profile)))
            if calibration is not None:
                calibration_cell_hits["|".join((str(lane),str(strategy),str(profile)))]+=1

        expected=select_expected_move(
          calibration=calibration,
          f2=f2,
          expected_window=(f2 or {}).get("expected_window") if f2 else None,
        )
        expected_counts[expected["selection_status"]]+=1

        cases=expected.get("research_cases_pct") if isinstance(expected.get("research_cases_pct"),Mapping) else {}
        mags=[]
        if expected.get("f2_magnitude_candidates"):
            mags=list(expected["f2_magnitude_candidates"])
        else:
            for key in ("base","primary","stretch"):
                b=bucket(cases.get(key)) if cases else None
                if b and b not in mags:mags.append(b)

        devdist=None
        if calibration is not None and calibration.get("support_tier") in {"STRONG","MODERATE"}:
            devdist=calibration.get("development_distribution")

        target_map=[]
        for target in plan.get("targets") or []:
            t=deepcopy(target)
            t["a4_research_annotation"]={
              "development_distribution_band":target_distribution_band(target.get("return_pct"),devdist),
              "expected_move_selection_status":expected["selection_status"],
              "canonical_target_unchanged":True,
            }
            target_map.append(t)

        exit_plan=deepcopy(plan.get("exit_plan") or {})
        if expected["selection_status"]=="CALIBRATED_DISTRIBUTION_ONLY_BELOW_EDGE_FLOOR":
            exit_state="KEEP_CANONICAL_BASELINE_EXPECTED_MOVE_BELOW_EDGE_FLOOR"
        elif expected["selection_status"]=="PROVISIONAL_CALIBRATED_CASES_NO_PROMOTION":
            exit_state="KEEP_CANONICAL_BASELINE_PENDING_PROMOTION_REVIEW"
        elif expected["selection_status"].startswith("PRECALIBRATION"):
            exit_state="KEEP_CANONICAL_BASELINE_PRECALIBRATION"
        else:
            exit_state="KEEP_CANONICAL_BASELINE_NO_PROMOTED_CASE_CONTRACT"

        if not ann["usable"]:
            integration_status="CANONICAL_ONLY_STRATEGY_PROFILE_UNVERIFIED"
        elif calibration is None:
            integration_status="RESEARCH_INTEGRATED_FORWARD_ONLY_OR_NO_HISTORICAL_CELL"
        elif calibration.get("case_contract_status")=="CALIBRATED_DISTRIBUTION_BELOW_MINIMUM_EDGE_FLOOR":
            integration_status="RESEARCH_INTEGRATED_DISTRIBUTION_ONLY_BELOW_EDGE"
        elif calibration.get("case_contract_status")=="PROVISIONAL_LOW_N_NO_PROMOTION":
            integration_status="RESEARCH_INTEGRATED_PROVISIONAL_LOW_N"
        elif calibration.get("case_contract_status")=="NO_CALIBRATED_CASE_CONTRACT":
            integration_status="RESEARCH_INTEGRATED_PRECALIBRATION_FALLBACK"
        else:
            integration_status="RESEARCH_INTEGRATED_NO_PROMOTION"
        integration_counts[integration_status]+=1

        row={
          "model":MODEL,"schema_version":SCHEMA_VERSION,
          "identity":{
            "signal_id":sid,
            "opportunity_id":signal.get("opportunity_id"),
            "generation_id":signal.get("generation_id"),
            "plan_hash":signal.get("plan_hash"),
            "symbol":signal.get("symbol"),
          },
          "source":{
            "canonical_ready":True,
            "canonical_plan_immutable":True,
            "canonical_plan_snapshot_sha256":sha(plan),
            "canonical_plan_hash":signal.get("plan_hash"),
            "decision_at":plan.get("decision_at"),
          },
          "lane":{"id":lane,"authority":"CANONICAL_ACTIVE","used_for_decision":True},
          "strategy_profile":{
            "status":"RESEARCH_EXACT" if ann["usable"] else "UNVERIFIED_FAIL_CLOSED",
            "strategy":strategy,"profile":profile,
            "authority":"RESEARCH_ANNOTATION",
            "used_for_decision":False,
            "annotation_reason":ann["reason"],
            "annotation_checks":deepcopy(ann.get("checks")),
          },
          "expected_move":expected,
          "magnitude":{
            "selected_candidates":mags,
            "f2_precalibration_context_candidates":deepcopy((f2 or {}).get("magnitude_candidates")),
            "authority":"RESEARCH_ONLY",
            "promotion_allowed":False,
          },
          "entry_plan":{"canonical":deepcopy(plan.get("entry_plan")),"unchanged":True},
          "invalidation":{"canonical":deepcopy(plan.get("invalidation")),"unchanged":True},
          "target_map":{
            "canonical_targets_with_research_annotation":target_map,
            "canonical_targets_unchanged":True,
            "target_authority_change":False,
          },
          "continuation_capacity":{
            "source":"F2_PRECALIBRATION" if f2 is not None else "UNAVAILABLE",
            "value":deepcopy((f2 or {}).get("continuation_capacity")),
            "calibrated":False if f2 is not None else None,
          },
          "exit_capture":{
            "canonical_exit_plan":exit_plan,
            "canonical_exit_unchanged":True,
            "research_state":exit_state,
            "runner_promotion_allowed":False,
          },
          "integration_status":integration_status,
          "authority":{**MUTATION_CONTRACT,"research_only":True},
        }
        row["a4_overlay_sha256"]=sha(row)
        overlays.append(row)

    overlays.sort(key=lambda r:(str(r["source"]["decision_at"] or ""),str(r["identity"]["signal_id"])))
    out.mkdir(parents=True,exist_ok=True)
    (out/"ready_feed_snapshot.json").write_bytes(ready_raw)
    write_jsonl(out/"analytical_overlay.jsonl",overlays)

    summary={
      "model":MODEL,"schema_version":SCHEMA_VERSION,
      "phase":phase,
      "source_a3_2_manifest_path":phase_contract.get("a3_2_manifest_path"),
      "source_a3_2_manifest_sha256":phase_contract.get("a3_2_manifest_sha256"),
      "source_a3_2_calibration_semantic_sha256":phase_contract.get("a3_2_calibration_semantic_sha256"),
      "status":"PASS_A4_RESEARCH_INTEGRATION" if (
        len(overlays)==len(signals) and not identity_failures and f2_plan_hash_mismatch==0
      ) else "FAIL_A4_RESEARCH_INTEGRATION",
      "generated_at":datetime.now(UTC).isoformat().replace("+00:00","Z"),
      "source_ready_feed_sha256":hashlib.sha256(ready_raw).hexdigest(),
      "source_ready_signal_count":len(signals),
      "overlay_row_count":len(overlays),
      "unique_overlay_signal_count":len({r["identity"]["signal_id"] for r in overlays}),
      "source_a3_2_sha256":sha_file(a32_path),
      "source_a3_2_cell_count":len(a32),
      "source_f2_sha256":sha_file(f2_path),
      "source_f2_row_count":len(f2rows),
      "f2_signal_overlap":f2_overlap,
      "f2_plan_hash_mismatch":f2_plan_hash_mismatch,
      "identity_failures":identity_failures,
      "strategy_profile_annotation_counts":dict(annotation_counts),
      "strategy_profile_annotation_reason_counts":dict(annotation_reason_counts),
      "expected_move_selection_counts":dict(expected_counts),
      "integration_status_counts":dict(integration_counts),
      "calibration_cell_ready_hits":dict(calibration_cell_hits),
      "overlay_semantic_sha256":sha(overlays),
      "overlay_file_sha256":sha_file(out/"analytical_overlay.jsonl"),
      "runtime_expected_move_mode":"PRECALIBRATION",
      "runtime_expected_move_mode_change":False,
      "final_production_review_gate":"READY_WITH_ZERO_AUTO_PROMOTION",
      "production_promotion_performed":False,
      **MUTATION_CONTRACT,
    }
    atomic_json(out/"summary.json",summary)
    atomic_json(out/"manifest.json",{
      "model":MODEL,"schema_version":SCHEMA_VERSION,"status":summary["status"],
      "phase":phase,
      "source_a3_2_manifest_sha256":summary.get("source_a3_2_manifest_sha256"),
      "source_ready_feed_sha256":summary["source_ready_feed_sha256"],
      "overlay_row_count":len(overlays),
      "overlay_semantic_sha256":summary["overlay_semantic_sha256"],
      "overlay_file_sha256":summary["overlay_file_sha256"],
      "production_promotion_performed":False,
      "final_production_review_gate":summary["final_production_review_gate"],
      **MUTATION_CONTRACT,
    })
    return summary

def main()->int:
    p=argparse.ArgumentParser()
    p.add_argument("--ready-feed",type=Path,default=DEFAULT_READY)
    p.add_argument("--a3-2",type=Path,default=DEFAULT_A32)
    p.add_argument("--f2",type=Path,default=DEFAULT_F2)
    p.add_argument("--output",type=Path,default=DEFAULT_OUT)
    p.add_argument("--phase",choices=sorted(SUPPORTED_PHASES),default=PHASE_A)
    p.add_argument("--a3-2-manifest",type=Path)
    a=p.parse_args()
    r=build(
      a.ready_feed,a.a3_2,a.f2,a.output,
      phase=a.phase,
      a32_manifest_path=a.a3_2_manifest,
    )
    print(json.dumps(r,indent=2,sort_keys=True))
    return 0 if r["status"].startswith("PASS") else 2

if __name__=="__main__":
    raise SystemExit(main())
