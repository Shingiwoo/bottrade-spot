from __future__ import annotations
import importlib.util,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
P=ROOT/"research"/"spot_v4_final_production_review_v1.py"
s=importlib.util.spec_from_file_location("fpr",P)
assert s and s.loader
M=importlib.util.module_from_spec(s);sys.modules[s.name]=M;s.loader.exec_module(M)

def test_final_review_has_no_production_authority():
    assert M.DECISION_AUTHORITY=="NONE"
    assert M.EXECUTION_EFFECT=="NONE"
    assert all(v is False for v in M.MUTATION_CONTRACT.values())

def test_strategy_gate_does_not_silently_relabel_paper_outcomes():
    prereg={"forward_validation_preregister":{
      "promotion_review_scope":["FAST_BREAKOUT"],
      "minimum_decisive_exact_plan_outcomes_per_cell":30,
      "minimum_tp1_first_rate_pct":65,
    }}
    ready={"signals":[{
      "signal_id":"S","plan":{"lane":"FAST","research_annotations":{"strategy_profile":{
        "status":"AVAILABLE_EXACT_IDENTITY","used_for_decision":False,
        "lane":"FAST","strategy_id":"BREAKOUT",
      }}}
    }]}
    out={"S":{"outcome":"TP1"}}
    x=M.strategy_forward_snapshot(ready,out,prereg)
    c=x["cells"]["FAST_BREAKOUT"]
    assert c["decisive_sample_ceiling"]==1
    assert c["outcome_schema_equivalent_to_preregistered_gate"] is False
    assert c["promotion_gate_pass"] is False

def test_supported_phases_include_phase_b():
    assert M.SUPPORTED_PHASES=={"PHASE_A_TOP10","PHASE_B_TOTAL40"}


def test_phase_b_contract_accepts_real_a4_a32_if_present():
    a4=Path("/mnt/spot/ext/research/spot_v4_a4_phase_b_40_v1")
    a32=Path("/mnt/spot/ext/research/spot_v4_a3_2_phase_b_40_v1")
    if not (a4/"summary.json").exists() or not (a32/"cell_calibration.jsonl").exists():
        return
    c=M.load_phase_b_contract(
        phase=M.PHASE_B,
        a4_path=a4/"summary.json",
        a4_manifest_path=a4/"manifest.json",
        a32_path=a32/"summary.json",
        a32_manifest_path=a32/"manifest.json",
        a32_cells_path=a32/"cell_calibration.jsonl",
    )
    assert c["phase"]=="PHASE_B_TOTAL40"
    assert len(c["a3_2_cells"])==9
    assert c["a4_manifest_sha256"]=="92c5f2b18f3b1bd9425b4d1102546a3676c39e97747edce68a2493d2ce7072ff"
    assert c["a3_2_manifest_sha256"]=="256dabb4aee3b74961535f8ae93beb7a06ee344e435686b15b1f22db731ed7ea"


def test_expected_move_gate_requires_strong_forward_maturity():
    row={
      "cell":{"lane":"MEDIUM","strategy":"PULLBACK","profile":"PULLBACK_EXPANSION"},
      "case_contract_status":"CALIBRATED_CASE_CONTRACT_READY_RESEARCH",
      "support_tier":"STRONG",
      "validation_gate":{"pass":True},
      "holdout_gate":{"pass":True},
      "oos_gate":{"pass":True},
      "minimum_edge_supported_at_p50":True,
      "forward_exact_monitor":{"status":"LOW_N","metrics":{"n":8}},
    }
    x=M.expected_move_gate_snapshot([row])
    assert x["research_ready_cell_count"]==1
    assert x["eligible_for_separate_change_control_count"]==0
    assert len(x["blocked_ready_cells"])==1


def test_expected_move_gate_can_mark_reviewable_without_promoting():
    row={
      "cell":{"lane":"MEDIUM","strategy":"PULLBACK","profile":"PULLBACK_EXPANSION"},
      "case_contract_status":"CALIBRATED_CASE_CONTRACT_READY_RESEARCH",
      "support_tier":"STRONG",
      "validation_gate":{"pass":True},
      "holdout_gate":{"pass":True},
      "oos_gate":{"pass":True},
      "minimum_edge_supported_at_p50":True,
      "forward_exact_monitor":{"status":"AVAILABLE_STRONG","metrics":{"n":30}},
    }
    x=M.expected_move_gate_snapshot([row])
    assert x["eligible_for_separate_change_control_count"]==1
