from __future__ import annotations
import importlib.util
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
S=importlib.util.spec_from_file_location("p2",ROOT/"research/spot_v4_point_in_time_profile_characterization_v1.py")
M=importlib.util.module_from_spec(S); S.loader.exec_module(M)

def test_route_profile_holds_when_control_retention_below_80():
    routed=[
        ({"research_class":"ENTRY_GEOMETRY_DEFECT"},{"successor_outcome":"TP1_FIRST"}),
        ({"research_class":"ENTRY_GEOMETRY_DEFECT"},{"successor_outcome":"TP1_FIRST"}),
        ({"research_class":"GOOD"},{"successor_outcome":"TP1_FIRST"}),
        ({"research_class":"GOOD"},{"successor_outcome":"STOP_FIRST"}),
        ({"research_class":"GOOD"},{"successor_outcome":"TP1_FIRST"}),
    ]
    out=M.route_profile("X",routed,["causal"])
    assert out["successor_tp1_rate"]==0.8
    assert out["positive_control_retention_rate"]==0.666667
    assert out["p2_status"]=="HOLD"

def test_route_profile_candidate_requires_both_rates():
    routed=[
        ({"research_class":"ENTRY_GEOMETRY_DEFECT"},{"successor_outcome":"TP1_FIRST"}),
        ({"research_class":"ENTRY_GEOMETRY_DEFECT"},{"successor_outcome":"TP1_FIRST"}),
        ({"research_class":"GOOD"},{"successor_outcome":"TP1_FIRST"}),
        ({"research_class":"GOOD"},{"successor_outcome":"TP1_FIRST"}),
        ({"research_class":"GOOD"},{"successor_outcome":"TP1_FIRST"}),
    ]
    out=M.route_profile("X",routed,["causal"])
    assert out["p2_status"]=="P3_CANDIDATE"
    assert out["production_eligible"] is False
