from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_early_entry_requalification_matrix_gate_v1.py"
spec = importlib.util.spec_from_file_location("requal_matrix_gate", MODULE_PATH)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
sys.modules[spec.name] = mod
spec.loader.exec_module(mod)


def test_non_requalified_candidate_is_blocked_even_with_all_cells():
    got = mod.evaluate_gate(
        requalification_eligible=False,
        matched_cells=mod.STRONG_CELLS,
        geometry_complete=True,
    )
    assert got.state == mod.REQUALIFICATION_BLOCKED
    assert got.high_confidence is True


def test_single_strong_cell_stays_watch():
    got = mod.evaluate_gate(
        requalification_eligible=True,
        matched_cells=["FAST_MOMENTUM"],
        geometry_complete=True,
    )
    assert got.state == mod.WATCH_SINGLE_STRONG_CELL
    assert got.strong_cell_count == 1


def test_two_strong_cells_are_armed_not_high_confidence():
    got = mod.evaluate_gate(
        requalification_eligible=True,
        matched_cells=["FAST_MOMENTUM", "MEDIUM_MOMENTUM"],
        geometry_complete=True,
    )
    assert got.state == mod.ARMED_STRONG_CONFLUENCE
    assert got.high_confidence is False


def test_three_strong_cells_wait_for_geometry_when_incomplete():
    got = mod.evaluate_gate(
        requalification_eligible=True,
        matched_cells=[
            "FAST_MOMENTUM",
            "MEDIUM_MOMENTUM",
            "MEDIUM_BREAKOUT",
        ],
        geometry_complete=False,
    )
    assert got.state == mod.HIGH_CONFIDENCE_WAIT_GEOMETRY
    assert got.high_confidence is True


def test_three_strong_cells_plus_geometry_create_shadow_candidate_only():
    payload = mod.evaluate_payload(
        {
            "requalification_eligible": True,
            "matched_cells": [
                "FAST_MOMENTUM",
                "MEDIUM_MOMENTUM",
                "MEDIUM_BREAKOUT",
                "SWING_MOMENTUM",
            ],
            "geometry_complete": True,
            "mfe_pct": 100.0,
            "mae_pct": -50.0,
        }
    )
    assert payload["state"] == mod.HIGH_CONFIDENCE_ENTRY_CANDIDATE_SHADOW
    assert payload["high_confidence"] is True
    assert payload["selection_uses_outcome"] is False
    assert payload["ready_mutation"] is False
    assert payload["paper_mutation"] is False
    assert payload["live_order_change"] is False
    assert payload["trigger_contract"]["primary_structure_tf"] == "15m"
    assert payload["trigger_contract"]["execution_precision_tf"] == "5m"
    assert payload["trigger_contract"]["one_hour_role"] == "CONTEXT_NOT_TRIGGER"
