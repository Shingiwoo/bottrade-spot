#!/usr/bin/env python3
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import UTC, datetime
import hashlib, json, os
from pathlib import Path
from typing import Any, Mapping

MODEL="SPOT_V4_FINAL_PRODUCTION_REVIEW_V1"
SCHEMA_VERSION="1.1.0"
PHASE_A="PHASE_A_TOP10"
PHASE_B="PHASE_B_TOTAL40"
SUPPORTED_PHASES={PHASE_A,PHASE_B}
DECISION_AUTHORITY="NONE"
EXECUTION_EFFECT="NONE"

RUNTIME=Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_A4=RUNTIME/"research/spot_v4_a4_strategy_profile_integration_v1/summary.json"
DEFAULT_A32=RUNTIME/"research/spot_v4_a3_2_expected_move_calibration_v1/summary.json"
DEFAULT_READY=RUNTIME/"research/spot_v4_canonical_bs_plan_ready_v1/ready_feed.json"
DEFAULT_PAPER=RUNTIME/"research/spot_v4_signal_dev_paper_v1/trigger_evaluation/outcome_registry.json"
DEFAULT_TARGET_EXIT=RUNTIME/"research/spot_v4_final_target_exit_plan_v1/latest_summary.json"
DEFAULT_OUT=RUNTIME/"research/spot_v4_final_production_review_v1"

MUTATION_CONTRACT={
 "production_mutation":False,
 "strategy_mutation":False,
 "profile_mutation":False,
 "expected_move_mutation":False,
 "magnitude_mutation":False,
 "target_mutation":False,
 "exit_mutation":False,
 "ready_mutation":False,
 "paper_mutation":False,
 "telegram_mutation":False,
 "be_mutation":False,
 "live_order_change":False,
}

def sha_file(p:Path)->str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

def atomic_json(p:Path,v:Mapping[str,Any])->None:
    p.parent.mkdir(parents=True,exist_ok=True)
    t=p.with_suffix(p.suffix+".tmp")
    t.write_text(json.dumps(dict(v),indent=2,sort_keys=True)+"\n")
    os.replace(t,p)

def load(p:Path)->Any:
    return json.loads(p.read_text())

def read_jsonl(p:Path)->list[dict[str,Any]]:
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]


def load_phase_b_contract(
    *,
    phase:str,
    a4_path:Path,
    a4_manifest_path:Path|None,
    a32_path:Path,
    a32_manifest_path:Path|None,
    a32_cells_path:Path|None,
)->dict[str,Any]:
    if phase not in SUPPORTED_PHASES:
        raise ValueError(f"FINAL_REVIEW_PHASE_UNSUPPORTED:{phase}")
    out={
      "phase":phase,
      "a4_manifest_sha256":None,
      "a3_2_manifest_sha256":None,
      "a3_2_cells_sha256":None,
    }
    if phase==PHASE_A:
        return out
    if a4_manifest_path is None or not a4_manifest_path.is_file():
        raise FileNotFoundError("FINAL_REVIEW_PHASE_B_A4_MANIFEST_REQUIRED")
    if a32_manifest_path is None or not a32_manifest_path.is_file():
        raise FileNotFoundError("FINAL_REVIEW_PHASE_B_A3_2_MANIFEST_REQUIRED")
    if a32_cells_path is None or not a32_cells_path.is_file():
        raise FileNotFoundError("FINAL_REVIEW_PHASE_B_A3_2_CELLS_REQUIRED")

    a4=load(a4_path); a4m=load(a4_manifest_path)
    a32=load(a32_path); a32m=load(a32_manifest_path)
    cells=read_jsonl(a32_cells_path)

    if (
      a4.get("status")!="PASS_A4_RESEARCH_INTEGRATION"
      or a4.get("phase")!=PHASE_B
      or a4m.get("status")!="PASS_A4_RESEARCH_INTEGRATION"
      or a4m.get("phase")!=PHASE_B
      or a4.get("runtime_expected_move_mode")!="PRECALIBRATION"
      or a4.get("runtime_expected_move_mode_change") is not False
      or a4.get("production_promotion_performed") is not False
      or a4.get("final_production_review_gate")!="READY_WITH_ZERO_AUTO_PROMOTION"
    ):
        raise ValueError("FINAL_REVIEW_PHASE_B_A4_CONTRACT_INVALID")

    if (
      a32.get("status")!="PASS_A3_2_SUPPORT_AWARE_CALIBRATION_RESEARCH"
      or a32.get("phase")!=PHASE_B
      or a32m.get("status")!="PASS_A3_2_SUPPORT_AWARE_CALIBRATION_RESEARCH"
      or a32m.get("phase")!=PHASE_B
      or int(a32.get("cell_count") or 0)!=9
      or len(cells)!=9
      or a32.get("runtime_expected_move_mode")!="PRECALIBRATION"
      or a32.get("runtime_expected_move_mode_change") is not False
      or a32m.get("a4_gate")!="READY_FOR_RESEARCH_INTEGRATION_WITH_FALLBACKS"
    ):
        raise ValueError("FINAL_REVIEW_PHASE_B_A3_2_CONTRACT_INVALID")

    if a4.get("source_a3_2_sha256")!=sha_file(a32_cells_path):
        raise ValueError("FINAL_REVIEW_PHASE_B_A4_A3_2_SHA_MISMATCH")
    if a4.get("source_a3_2_manifest_sha256")!=sha_file(a32_manifest_path):
        raise ValueError("FINAL_REVIEW_PHASE_B_A4_A3_2_MANIFEST_SHA_MISMATCH")

    out.update({
      "a4_manifest_sha256":sha_file(a4_manifest_path),
      "a3_2_manifest_sha256":sha_file(a32_manifest_path),
      "a3_2_cells_sha256":sha_file(a32_cells_path),
      "a3_2_cells":cells,
    })
    return out


def expected_move_gate_snapshot(cells:list[dict[str,Any]])->dict[str,Any]:
    ready=[]
    reviewable=[]
    blocked=[]
    for row in cells:
        cell=row.get("cell") or {}
        case_status=str(row.get("case_contract_status") or "")
        fwd=row.get("forward_exact_monitor") or {}
        metrics=fwd.get("metrics") or {}
        n=int(metrics.get("n") or 0)
        temporal_pass=bool(
          (row.get("validation_gate") or {}).get("pass")
          and (row.get("holdout_gate") or {}).get("pass")
          and (row.get("oos_gate") or {}).get("pass")
        )
        base={
          "cell":cell,
          "case_contract_status":case_status,
          "support_tier":row.get("support_tier"),
          "temporal_gates_pass":temporal_pass,
          "minimum_edge_supported_at_p50":row.get("minimum_edge_supported_at_p50") is True,
          "forward_status":fwd.get("status"),
          "forward_mature_n":n,
        }
        if case_status=="CALIBRATED_CASE_CONTRACT_READY_RESEARCH":
            ready.append(base)
            strong_forward=bool(fwd.get("status")=="AVAILABLE_STRONG" and n>=30)
            item={**base,"forward_promotion_support_pass":strong_forward}
            if temporal_pass and base["minimum_edge_supported_at_p50"] and strong_forward:
                reviewable.append(item)
            else:
                blocked.append(item)
    return {
      "research_ready_cell_count":len(ready),
      "research_ready_cells":ready,
      "eligible_for_separate_change_control_count":len(reviewable),
      "eligible_for_separate_change_control_cells":reviewable,
      "blocked_ready_cells":blocked,
      "forward_requirement":"AVAILABLE_STRONG_AND_MATURE_N_GTE_30_AT_LANE_ENDPOINT",
    }


def strategy_forward_snapshot(ready:Mapping[str,Any], outcomes:Mapping[str,Any], prereg:Mapping[str,Any])->dict[str,Any]:
    idx={str(s.get("signal_id") or ""):s for s in ready.get("signals") or []}
    scope=list(prereg["forward_validation_preregister"]["promotion_review_scope"])
    min_n=int(prereg["forward_validation_preregister"]["minimum_decisive_exact_plan_outcomes_per_cell"])
    min_rate=float(prereg["forward_validation_preregister"]["minimum_tp1_first_rate_pct"])
    cells={c:Counter() for c in scope}
    joined=missing=0
    controls=Counter()
    for sid,o in outcomes.items():
        s=idx.get(str(sid))
        if s is None:
            missing+=1; continue
        joined+=1
        plan=s.get("plan") or {}
        ann=((plan.get("research_annotations") or {}).get("strategy_profile") or {})
        lane=plan.get("lane")
        strategy=ann.get("strategy_id")
        status=ann.get("status")
        if lane and strategy and status=="AVAILABLE_EXACT_IDENTITY" and ann.get("used_for_decision") is False and ann.get("lane")==lane:
            cell=f"{lane}_{strategy}"
        else:
            cell="UNVERIFIED_OR_UNPROMOTED"
        outcome=str((o or {}).get("outcome") or "UNKNOWN")
        if cell in cells:
            cells[cell][outcome]+=1
        else:
            controls[(cell,outcome)]+=1

    rows={}
    passed=[]
    for cell in scope:
        c=cells[cell]
        # Current PAPER registry exposes TP1 / INVALID / WAIT, not the older
        # TP1_FIRST / STOP_FIRST / AMBIGUOUS schema. We use TP1+INVALID only
        # as a conservative sample-size ceiling. It cannot independently prove
        # the preregistered rate gate.
        decisive_ceiling=int(c["TP1"]+c["INVALID"])
        tp1_rate=(float(c["TP1"])/decisive_ceiling*100.0) if decisive_ceiling else None
        sample_gate=decisive_ceiling>=min_n
        rate_gate=tp1_rate is not None and tp1_rate>=min_rate
        schema_equivalent=False
        gate_pass=bool(sample_gate and rate_gate and schema_equivalent)
        if gate_pass: passed.append(cell)
        rows[cell]={
          "tp1":int(c["TP1"]),"invalid":int(c["INVALID"]),"wait":int(c["WAIT"]),
          "decisive_sample_ceiling":decisive_ceiling,
          "tp1_rate_pct_if_invalid_treated_as_stop":round(tp1_rate,8) if tp1_rate is not None else None,
          "minimum_decisive_required":min_n,
          "minimum_tp1_first_rate_pct_required":min_rate,
          "sample_gate_pass":sample_gate,
          "rate_gate_proxy_pass":rate_gate,
          "outcome_schema_equivalent_to_preregistered_gate":False,
          "promotion_gate_pass":gate_pass,
        }
    return {
      "paper_outcome_rows":len(outcomes),
      "ready_joined":joined,
      "ready_missing":missing,
      "promotion_review_scope":scope,
      "cells":rows,
      "passed_cells":passed,
      "passed_cell_count":len(passed),
      "controls":{f"{k[0]}|{k[1]}":v for k,v in controls.items()},
      "note":"PAPER registry TP1/INVALID labels are supplemental and are not silently re-labeled as TP1_FIRST/STOP_FIRST.",
    }

def build(
    repo_root:Path,
    a4_path:Path,
    a32_path:Path,
    ready_path:Path,
    paper_path:Path,
    target_exit_path:Path,
    out:Path,
    *,
    phase:str=PHASE_A,
    a4_manifest_path:Path|None=None,
    a32_manifest_path:Path|None=None,
    a32_cells_path:Path|None=None,
)->dict[str,Any]:
    phase_contract=load_phase_b_contract(
      phase=phase,
      a4_path=a4_path,
      a4_manifest_path=a4_manifest_path,
      a32_path=a32_path,
      a32_manifest_path=a32_manifest_path,
      a32_cells_path=a32_cells_path,
    )
    a4=load(a4_path); a32=load(a32_path); ready=load(ready_path); paper=load(paper_path); target_exit=load(target_exit_path)
    prereg=load(repo_root/"research/fixtures/spot_v4_strategy_promotion_audit_v3_20260924.json")
    strategy_snapshot=strategy_forward_snapshot(ready,paper,prereg)
    expected_snapshot=expected_move_gate_snapshot(phase_contract.get("a3_2_cells") or []) if phase==PHASE_B else {
      "research_ready_cell_count":int((a32.get("case_contract_status_counts") or {}).get("CALIBRATED_CASE_CONTRACT_READY_RESEARCH",0)),
      "eligible_for_separate_change_control_count":0,
      "eligible_for_separate_change_control_cells":[],
      "blocked_ready_cells":[],
      "forward_requirement":"LEGACY_PHASE_A_REVIEW",
    }

    sectors={
      "LANE":{
        "current_authority":"CANONICAL_ACTIVE",
        "review_verdict":"KEEP_CURRENT_CANONICAL",
        "promotion_gate_pass":True,
        "eligible_for_separate_change_control":False,
        "new_promotion":False,
        "reason_codes":["ALREADY_PROMOTED_PRIOR_CONTRACT","NOT_REOPENED_BY_FINAL_REVIEW"],
      },
      "STRATEGY_PROFILE":{
        "current_authority":"UNPROMOTED_RESEARCH_ANNOTATION",
        "review_verdict":"HOLD_RESEARCH_ONLY",
        "promotion_gate_pass":strategy_snapshot["passed_cell_count"]>0,
        "eligible_for_separate_change_control":strategy_snapshot["passed_cell_count"]>0,
        "new_promotion":False,
        "reason_codes":[
          "PREREGISTERED_EXACT_PLAN_GATE_NOT_MET",
          "CURRENT_PAPER_OUTCOME_SCHEMA_NOT_EQUIVALENT_TO_TP1_FIRST_STOP_FIRST_GATE",
          f"A4_UNUSABLE_OR_FAIL_CLOSED_ROWS_{int((a4.get('strategy_profile_annotation_counts') or {}).get('UNUSABLE',0))}",
          "PROFILE_HAS_NO_INDEPENDENT_PRODUCTION_PROMOTION_GATE",
        ],
      },
      "EXPECTED_MOVE":{
        "current_authority":"PRECALIBRATION_RESEARCH_ONLY",
        "review_verdict":"HOLD_PRECALIBRATION",
        "promotion_gate_pass":expected_snapshot["eligible_for_separate_change_control_count"]>0,
        "eligible_for_separate_change_control":expected_snapshot["eligible_for_separate_change_control_count"]>0,
        "new_promotion":False,
        "reason_codes":[
          f"A3_2_READY_CASE_CONTRACTS_{expected_snapshot['research_ready_cell_count']}",
          f"A3_2_FORWARD_SUPPORTED_REVIEWABLE_CELLS_{expected_snapshot['eligible_for_separate_change_control_count']}",
          f"A3_2_BELOW_EDGE_CELLS_{int((a32.get('case_contract_status_counts') or {}).get('CALIBRATED_DISTRIBUTION_BELOW_MINIMUM_EDGE_FLOOR',0))}",
          f"A3_2_PROVISIONAL_LOW_N_CELLS_{int((a32.get('case_contract_status_counts') or {}).get('PROVISIONAL_LOW_N_NO_PROMOTION',0))}",
          f"A3_2_INSUFFICIENT_SUPPORT_CELLS_{int((a32.get('distribution_status_counts') or {}).get('PRECALIBRATION_INSUFFICIENT_SUPPORT',0))}",
        ],
      },
      "MAGNITUDE":{
        "current_authority":"RESEARCH_ONLY_DERIVED_CONTEXT",
        "review_verdict":"HOLD_RESEARCH_ONLY",
        "promotion_gate_pass":False,
        "eligible_for_separate_change_control":False,
        "new_promotion":False,
        "reason_codes":[
          "NO_STANDALONE_CALIBRATED_MAGNITUDE_CONTRACT",
          "MAGNITUDE_DEPENDS_ON_UNPROMOTED_EXPECTED_MOVE",
          "A4_MAGNITUDE_PROMOTION_FORBIDDEN",
        ],
      },
      "TARGET":{
        "current_authority":"CANONICAL_DEFAULT_LANE_LADDER",
        "review_verdict":"KEEP_BASELINE_HOLD_NEW_STRUCTURAL_PROMOTION",
        "promotion_gate_pass":False,
        "eligible_for_separate_change_control":False,
        "new_promotion":False,
        "reason_codes":[
          "CURRENT_CANONICAL_TP1_MAX_4PCT_OR_2R_REMAINS_ACTIVE",
          "CURRENT_DEFAULT_LANE_LADDER_REMAINS_ACTIVE",
          f"TARGET_EXIT_RESEARCH_CANDIDATES_{int((target_exit.get('counts') or {}).get('target_exit_research_candidates',0))}",
          "A4_CANONICAL_TARGET_MUTATION_FALSE",
          "NO_VALIDATED_STRUCTURAL_TARGET_SUPERSESSION_CONTRACT",
        ],
      },
      "EXIT":{
        "current_authority":"FULL_TP1_V1_CANONICAL_BASELINE",
        "review_verdict":"KEEP_FULL_TP1_V1_HOLD_NEW_EXIT_PROMOTION",
        "promotion_gate_pass":False,
        "eligible_for_separate_change_control":False,
        "new_promotion":False,
        "reason_codes":[
          "FULL_TP1_V1_REMAINS_FAIL_CLOSED_CANONICAL_BASELINE",
          "ADVANCED_RUNNER_ROUTER_DEFERRED",
          "NO_PROFILE_SPECIFIC_EXIT_PROMOTION_GATE_PASSED",
          "A4_CANONICAL_EXIT_MUTATION_FALSE",
        ],
      },
    }

    promoted=[k for k,v in sectors.items() if v["new_promotion"]]
    eligible=[k for k,v in sectors.items() if v.get("eligible_for_separate_change_control")]
    review_status="PASS_FINAL_PRODUCTION_REVIEW_ZERO_PROMOTION" if not promoted else "PASS_FINAL_PRODUCTION_REVIEW_WITH_PROMOTION"

    result={
      "model":MODEL,"schema_version":SCHEMA_VERSION,"status":review_status,
      "phase":phase,
      "generated_at":datetime.now(UTC).isoformat().replace("+00:00","Z"),
      "phase_contract":{
        "a4_manifest_sha256":phase_contract.get("a4_manifest_sha256"),
        "a3_2_manifest_sha256":phase_contract.get("a3_2_manifest_sha256"),
        "a3_2_cells_sha256":phase_contract.get("a3_2_cells_sha256"),
      },
      "sources":{
        "a4_summary_sha256":sha_file(a4_path),
        "a3_2_summary_sha256":sha_file(a32_path),
        "ready_feed_sha256":sha_file(ready_path),
        "paper_outcome_registry_sha256":sha_file(paper_path),
        "target_exit_latest_summary_sha256":sha_file(target_exit_path),
        "strategy_preregister_sha256":sha_file(repo_root/"research/fixtures/spot_v4_strategy_promotion_audit_v3_20260924.json"),
      },
      "strategy_forward_review":strategy_snapshot,
      "expected_move_forward_review":expected_snapshot,
      "sectors":sectors,
      "eligible_for_separate_change_control_count":len(eligible),
      "eligible_for_separate_change_control_sectors":eligible,
      "new_promotion_count":len(promoted),
      "new_promoted_sectors":promoted,
      "production_change_required":False,
      "baseline_keep":{
        "lane":"CANONICAL_ACTIVE",
        "target":"DEFAULT_LANE_LADDER_WITH_TP1_MAX_4PCT_OR_2R",
        "exit":"FULL_TP1_V1",
        "expected_move":"PRECALIBRATION",
      },
      "next_review_gates":{
        "strategy_profile":"Use preregistered exact-plan outcome schema; >=30 decisive per review cell and TP1_FIRST >=65%, then separate change-control review.",
        "expected_move":"At least one A3.2 cell must produce CALIBRATED_CASE_CONTRACT_READY_RESEARCH with validation/holdout/OOS support and forward monitoring at the lane endpoint.",
        "magnitude":"Require standalone calibrated mapping with temporal validation after Expected Move authority is reviewable.",
        "target":"Require validated structural/liquidity target supersession evidence; do not replace the current default ladder from A4 annotations alone.",
        "exit":"Require profile-specific capture/runner policy validation separate from PAPER execution overlays and separate production change-control.",
      },
      "decision_authority":DECISION_AUTHORITY,
      "execution_effect":EXECUTION_EFFECT,
      **MUTATION_CONTRACT,
    }
    out.mkdir(parents=True,exist_ok=True)
    (out/"ready_feed_snapshot.json").write_bytes(ready_path.read_bytes())
    (out/"paper_outcome_registry_snapshot.json").write_bytes(paper_path.read_bytes())
    (out/"target_exit_summary_snapshot.json").write_bytes(target_exit_path.read_bytes())
    atomic_json(out/"final_review.json",result)
    atomic_json(out/"manifest.json",{
      "model":MODEL,"schema_version":SCHEMA_VERSION,"status":review_status,
      "phase":phase,
      "eligible_for_separate_change_control_count":len(eligible),
      "new_promotion_count":len(promoted),
      "production_change_required":False,
      "final_review_sha256":sha_file(out/"final_review.json"),
      **MUTATION_CONTRACT,
    })
    return result

def main()->int:
    p=argparse.ArgumentParser()
    p.add_argument("--repo-root",type=Path,default=Path(__file__).resolve().parents[1])
    p.add_argument("--a4",type=Path,default=DEFAULT_A4)
    p.add_argument("--a4-manifest",type=Path)
    p.add_argument("--a3-2",type=Path,default=DEFAULT_A32)
    p.add_argument("--a3-2-manifest",type=Path)
    p.add_argument("--a3-2-cells",type=Path)
    p.add_argument("--ready",type=Path,default=DEFAULT_READY)
    p.add_argument("--paper",type=Path,default=DEFAULT_PAPER)
    p.add_argument("--target-exit",type=Path,default=DEFAULT_TARGET_EXIT)
    p.add_argument("--output",type=Path,default=DEFAULT_OUT)
    p.add_argument("--phase",choices=sorted(SUPPORTED_PHASES),default=PHASE_A)
    a=p.parse_args()
    r=build(
      a.repo_root,a.a4,a.a3_2,a.ready,a.paper,a.target_exit,a.output,
      phase=a.phase,
      a4_manifest_path=a.a4_manifest,
      a32_manifest_path=a.a3_2_manifest,
      a32_cells_path=a.a3_2_cells,
    )
    print(json.dumps(r,indent=2,sort_keys=True))
    return 0 if r["status"].startswith("PASS") else 2

if __name__=="__main__":
    raise SystemExit(main())
