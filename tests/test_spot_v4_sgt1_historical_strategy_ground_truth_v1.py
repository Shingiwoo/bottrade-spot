from __future__ import annotations
import importlib.util,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
P=ROOT/"research"/"spot_v4_sgt1_historical_strategy_ground_truth_v1.py"
s=importlib.util.spec_from_file_location("sgt1",P)
assert s and s.loader
M=importlib.util.module_from_spec(s);sys.modules[s.name]=M;s.loader.exec_module(M)

def test_lane_horizons_are_explicit():
    assert M.LANE_HORIZON_H=={"FAST":6,"MEDIUM":48,"SWING":168}

def test_reviewable_cells_exclude_under_specified_reversal():
    assert all("REVERSAL" not in x for x in M.REVIEWABLE_CELLS)
    assert len(M.REVIEWABLE_CELLS)==11

def test_no_trading_authority():
    assert M.DECISION_AUTHORITY=="NONE"
    assert M.EXECUTION_EFFECT=="NONE"
