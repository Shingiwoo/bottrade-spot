from __future__ import annotations
import importlib.util,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
P=ROOT/"research"/"spot_v4_a3_2_expected_move_calibration_v1.py"
s=importlib.util.spec_from_file_location("a32",P)
assert s and s.loader
M=importlib.util.module_from_spec(s);sys.modules[s.name]=M;s.loader.exec_module(M)

def test_support_tiers_are_conservative():
    assert M.support_tier({"development":30,"validation":30,"holdout":10,"oos":5})=="STRONG"
    assert M.support_tier({"development":10,"validation":20,"holdout":5,"oos":2})=="MODERATE"
    assert M.support_tier({"development":9,"validation":50,"holdout":50,"oos":50})=="INSUFFICIENT"

def test_lane_horizon_contract_matches_a1_f2():
    assert M.LANE_HORIZON=={"FAST":"6h","MEDIUM":"48h","SWING":"7d"}

def test_calibration_has_no_trading_authority():
    assert M.DECISION_AUTHORITY=="NONE"
    assert M.EXECUTION_EFFECT=="NONE"

def test_gate_detects_large_degradation():
    dev={"n":50,"mfe_pct":{"p50":10},"minimum_edge_hit_rate_pct":70}
    bad={"n":50,"mfe_pct":{"p50":4},"minimum_edge_hit_rate_pct":20}
    assert M.gate(dev,bad,"validation")["pass"] is False

def test_gate_accepts_stable_distribution():
    dev={"n":50,"mfe_pct":{"p50":10},"minimum_edge_hit_rate_pct":50}
    ok={"n":50,"mfe_pct":{"p50":9},"minimum_edge_hit_rate_pct":45}
    assert M.gate(dev,ok,"validation")["pass"] is True
