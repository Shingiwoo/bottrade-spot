from __future__ import annotations
import importlib.util
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
P=ROOT/"research"/"spot_v4_h4_historical_causal_replay_v1.py"
spec=importlib.util.spec_from_file_location("h4",P)
assert spec and spec.loader
M=importlib.util.module_from_spec(spec);sys.modules[spec.name]=M;spec.loader.exec_module(M)


def test_anchor_id_stable_exact_generation():
    a=M._anchor_id("UO-1","GEN-1")
    b=M._anchor_id("UO-1","GEN-1")
    assert a==b and a.startswith("HCA-")


def test_forbidden_outcome_keys_fail_closed():
    try:
        M._assert_no_forbidden_keys({"safe":1,"mfe":2})
    except ValueError as exc:
        assert "H4_FORBIDDEN_OUTCOME_KEY" in str(exc)
    else:
        raise AssertionError("mfe must fail closed")


def test_snapshot_inputs_only_admit_h3_fresh_eligible():
    rows=[
        {"symbol":"BTCUSDT","fresh_rotation_eligible":True,"fresh_rotation_rank_phase_a":1},
        {"symbol":"ETHUSDT","fresh_rotation_eligible":True,"fresh_rotation_rank_phase_a":2,"fresh_rotation_score":70},
        {"symbol":"SOLUSDT","fresh_rotation_eligible":False,"fresh_rotation_rank_phase_a":3},
    ]
    pure,fresh=M._snapshot_inputs(rows,1709254799999)
    assert pure["candidates"]==[]
    assert [r["symbol"] for r in fresh["candidates"]]==["ETHUSDT"]


def test_safety_constants():
    assert M.CURRENT_PAIRLIST_USED is False
    assert M.OUTCOME_SOURCE_READ is False
    assert M.FUTURE_SOURCE_READ is False
    assert M.DECISION_AUTHORITY=="NONE"
    assert M.EXECUTION_EFFECT=="NONE"

def test_phase_b_snapshot_inputs_use_phase_b_rank():
    rows=[
        {"symbol":"BTCUSDT","fresh_rotation_eligible":True,"fresh_rotation_rank_phase_b":1},
        {"symbol":"SUIUSDT","fresh_rotation_eligible":True,"fresh_rotation_rank_phase_b":2,"fresh_rotation_score":71},
        {"symbol":"LINKUSDT","fresh_rotation_eligible":True,"fresh_rotation_rank_phase_b":1,"fresh_rotation_score":75},
    ]
    pure,fresh=M._snapshot_inputs(
        rows,1709254799999,phase=M.PHASE_B,rank_field="fresh_rotation_rank_phase_b"
    )
    assert pure["candidates"]==[]
    assert fresh["metadata"]["universe_scope"]=="PHASE_B_TOTAL40"
    assert [r["symbol"] for r in fresh["candidates"]]==["LINKUSDT","SUIUSDT"]


def test_phase_b_h3_contract_accepts_terminal_final_manifest():
    root=Path("/mnt/spot/ext/research/spot_v4_h3_phase_b_40_v1/final")
    if not root.exists():
        return
    c=M._load_h3_contract(root)
    assert c["phase"]=="PHASE_B_TOTAL40"
    assert c["rank_field"]=="fresh_rotation_rank_phase_b"
    assert c["discovery_source"]=="H3_PHASE_B_40_FRESH_ROTATION_RECONSTRUCTION"
    assert len(c["files"])==3
    assert c["expected_symbol_count"]==40


def test_supported_phases_include_legacy_and_phase_b():
    assert M.PHASE=="PHASE_A_TOP10"
    assert M.PHASE_B=="PHASE_B_TOTAL40"
    assert M.SUPPORTED_PHASES=={"PHASE_A_TOP10","PHASE_B_TOTAL40"}

