from __future__ import annotations
import importlib.util
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
P=ROOT/"research"/"spot_v4_h5_closeout_v1.py"
spec=importlib.util.spec_from_file_location("h5c",P)
assert spec and spec.loader
M=importlib.util.module_from_spec(spec);sys.modules[spec.name]=M;spec.loader.exec_module(M)

def test_required_combo_contract_matches_h4_observed_cells():
    assert M.REQUIRED_COMBOS == {
        ("FAST","BREAKOUT","FAST_EXPLOSIVE"),
        ("FAST","BREAKOUT","SWING_EXPANSION"),
        ("FAST","PULLBACK","PULLBACK_EXPANSION"),
        ("MEDIUM","BREAKOUT","SWING_EXPANSION"),
        ("MEDIUM","PULLBACK","PULLBACK_EXPANSION"),
        ("SWING","MOMENTUM","SWING_EXPANSION"),
    }

def test_required_years_cover_phase_a():
    assert M.REQUIRED_YEARS == {2024,2025,2026}

def test_phase_b_required_combos_derive_from_real_h4_anchors_if_present():
    p=Path("/mnt/spot/ext/research/spot_v4_h4_phase_b_40_v1/final/historical_causal_anchors.jsonl")
    if not p.exists():
        return
    combos=M._combos_from_h4_anchors(p)
    assert len(combos)==9
    assert ("FAST","MOMENTUM","SWING_EXPANSION") in combos
    assert ("FAST","BREAKOUT","MAJOR_MOVER_CANDIDATE") in combos
    assert ("MEDIUM","BREAKOUT","MAJOR_MOVER_CANDIDATE") in combos


def test_phase_b_status_constant_supported():
    assert M.PHASE_B=="PHASE_B_TOTAL40"
    assert M.PHASE_B in M.SUPPORTED_PHASES

