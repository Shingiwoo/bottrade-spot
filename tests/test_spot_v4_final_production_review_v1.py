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
