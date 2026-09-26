from __future__ import annotations
import importlib.util,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
P=ROOT/"research"/"spot_v4_sgt2_origin_strategy_lineage_v1.py"
s=importlib.util.spec_from_file_location("sgt2",P)
assert s and s.loader
M=importlib.util.module_from_spec(s);sys.modules[s.name]=M;s.loader.exec_module(M)

def test_overlay_keys_are_only_relative_strength():
    assert M.OVERLAY_RULE_KEYS=={"rs_15m_vs_btc_pp","rs_1h_vs_btc_pp","rs_4h_vs_btc_pp"}

def test_momentum_is_not_silently_declared_complete():
    assert M.PATTERN_COMPLETENESS["FAST_MOMENTUM"]=="UNDER_SPECIFIED_AFTER_RS_SPLIT"
    assert M.PATTERN_COMPLETENESS["MEDIUM_MOMENTUM"]=="UNDER_SPECIFIED_AFTER_RS_SPLIT"
    assert M.PATTERN_COMPLETENESS["SWING_MOMENTUM"]=="UNDER_SPECIFIED_AFTER_RS_SPLIT"

def test_lane_horizon_lineage_contract():
    assert M.LANE_HORIZON_H=={"FAST":6,"MEDIUM":48,"SWING":168}

def test_no_trading_authority():
    assert M.DECISION_AUTHORITY=="NONE"
    assert M.EXECUTION_EFFECT=="NONE"
