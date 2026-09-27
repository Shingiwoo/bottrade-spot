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

def test_supported_phases_include_phase_b():
    assert M.SUPPORTED_PHASES=={"PHASE_A_TOP10","PHASE_B_TOTAL40"}


def test_phase_specific_h3_filename():
    from pathlib import Path
    root=Path("/x")
    assert M._h3_file(root,M.PHASE_A,2025)==root/"h3_phase_a_2025.parquet"
    assert M._h3_file(root,M.PHASE_B,2025)==root/"h3_phase_b_40_2025.parquet"


def test_phase_b_real_inputs_exist_if_runtime_available():
    from pathlib import Path
    h3=Path("/mnt/spot/ext/research/spot_v4_h3_phase_b_40_v1/final")
    h6=Path("/mnt/spot/ext/research/spot_v4_h6_phase_b_40_v1/dataset.jsonl")
    if not h3.exists():
        return
    assert all((h3/f"h3_phase_b_40_{y}.parquet").is_file() for y in (2024,2025,2026))
    assert h6.is_file()

def test_subset_replay_filters_h6_by_selected_year():
    import inspect
    source=inspect.getsource(M.build)
    assert "selected_years=set(int(y) for y in years)" in source
    assert "ready_at" in source

