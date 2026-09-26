from __future__ import annotations
import importlib.util,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
P=ROOT/"scripts"/"spot_v4_sgt3_forward_origin_strategy_shadow_v1.py"
s=importlib.util.spec_from_file_location("sgt3",P)
assert s and s.loader
M=importlib.util.module_from_spec(s);sys.modules[s.name]=M;s.loader.exec_module(M)

def test_source_union_keeps_pre_and_post_flow_stages():
    f={
      "candidate_pool":[{"symbol":"AAAUSDT"}],
      "early_spot_expansion_candidates":[{"symbol":"BBBUSDT"}],
      "funnel_evidence":{"flow_rejections":[{"symbol":"CCCUSDT"},{"symbol":"AAAUSDT"}]},
    }
    x=M.source_union(f)
    assert set(x)=={"AAAUSDT","BBBUSDT","CCCUSDT"}
    assert set(x["AAAUSDT"]["source_stages"])=={"FRESH_ROTATION_FLOW_ADMITTED","FRESH_ROTATION_FLOW_REJECTED"}

def test_momentum_pattern_stays_under_specified():
    assert M.UNDER_SPECIFIED_PATTERN=={"FAST_MOMENTUM","MEDIUM_MOMENTUM","SWING_MOMENTUM"}

def test_lineage_horizon_contract():
    assert M.LANE_HORIZON_H=={"FAST":6,"MEDIUM":48,"SWING":168}

def test_no_trading_authority():
    assert M.DECISION_AUTHORITY=="NONE"
    assert M.EXECUTION_EFFECT=="NONE"
    assert all(v is False for v in M.MUTATION_CONTRACT.values())


def test_parse_cell_expansion_family_is_stable():
    assert M.parse_cell("SWING_TREND_FOLLOWING")==("SWING","TREND_FOLLOWING")
    assert M.parse_cell("MEDIUM_BREAKOUT")==("MEDIUM","BREAKOUT")
