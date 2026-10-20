"""Original P6 qualified risk is evidence only; no canonical RR/SL authorization."""
import importlib.util
from pathlib import Path
from copy import deepcopy

from spot_v4_web.comparative_market_rs import verified_source_p6_entry_context
from spot_v4_web.comparative_selection import compare_current_candidates

FIXTURE = Path(__file__).resolve().with_name("test_p2a_p6_exact_entry_20261020.py")
SP = importlib.util.spec_from_file_location("p2a_qualified_fixture", FIXTURE)
FX = importlib.util.module_from_spec(SP)
SP.loader.exec_module(FX)

def source():
    row, market, p6, rs = FX.fixture()
    rec = p6["contexts"][0]
    rec.update({
        "qualification_pass": True,
        "qualification_status": "QUALIFIED_RESEARCH_CANDIDATE",
        "candidate_entry_reference": 0.65,
        "candidate_invalidation": {
            "anchor": {"price": 0.645,"timeframe":"5m"},
            "causal_boundary_verified": True,
            "stop_widening": "FORBIDDEN",
            "canonical_sl": False,
            "role": "EXECUTION_INVALIDATION"
        },
        "risk_policy": {
            "selected_structural_risk_pct": (0.65-0.645)/0.65*100,
            "stop_widening": "FORBIDDEN",
        }
    })
    return row, market, p6, rs

def project(q):
    row,mc,p6,rs=q
    return verified_source_p6_entry_context(
        final_state=p6,market_state=mc,evaluated_at=FX.NOW,
        verified_rs=rs,current_rows=[row]
    )

def test_positive_qualified_research_never_trade_authority():
    q=source()
    original=deepcopy(q)
    got=project(q)
    ev=got[FX.KEY]["qualified_structural_risk_source_observational"]
    assert ev["entry_reference"]==0.65
    assert ev["invalidation_reference"]==0.645
    assert abs(ev["selected_structural_risk_pct"]-0.7692307692)<0.00001
    assert ev["not_executable_sl"] and ev["rr_not_established_by_p6"]
    assert ev["decision_authority"]=="NONE"
    compared=compare_current_candidates([q[0]],evaluated_at=FX.NOW,
        observational_market_rs=q[3],observational_p6_entry_context=got)
    x=compared["primary4_compared"][0]
    assert x["p6_qualified_structural_risk_source_observational"]==ev
    assert not x["entry_plan_authorized"]
    assert compared["best_coin_now"] is None
    assert any("STRUCTURAL_" in t for t in x["comparison_gaps"])
    assert q==original

def test_unqualified_row_risk_cannot_display():
    q=source()
    q[2]["contexts"][0]["qualification_pass"]=False
    assert project(q)[FX.KEY]["qualified_structural_risk_source_observational"] is None

def test_wrong_generation_disables_everything():
    q=source()
    q[0]["generation_id"]="UG-OTHER"
    assert project(q)=={}

def test_wrong_market_id_disables_everything():
    q=source()
    q[2]["contexts"][0]["market_context_id"]="MC-OTHER"
    assert project(q)=={}

def test_unverifiable_and_widened_stop_block_observation():
    for key,value in (("canonical_sl",True),("stop_widening","ALLOWED"),
                      ("causal_boundary_verified",False)):
        q=source()
        q[2]["contexts"][0]["candidate_invalidation"][key]=value
        assert project(q)[FX.KEY]["qualified_structural_risk_source_observational"] is None

def test_math_and_nonfinite_risk_fail_closed():
    for bad in (float("nan"),float("inf"),None,-0.3,120):
        q=source()
        q[2]["contexts"][0]["risk_policy"]["selected_structural_risk_pct"]=bad
        assert project(q)[FX.KEY]["qualified_structural_risk_source_observational"] is None

def test_mismatched_price_and_risk_fail_closed():
    q=source()
    q[2]["contexts"][0]["risk_policy"]["selected_structural_risk_pct"]=4.0
    assert project(q)[FX.KEY]["qualified_structural_risk_source_observational"] is None
