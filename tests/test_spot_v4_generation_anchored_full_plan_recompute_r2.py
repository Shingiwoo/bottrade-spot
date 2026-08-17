from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_generation_anchored_full_plan_recompute_r2.py"
SPEC = importlib.util.spec_from_file_location("spot_v4_generation_anchored_full_plan_recompute_r2_tested", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


def test_model_and_safety_contract_are_research_only():
    assert MOD.MODEL == "SPOT_V4_GENERATION_ANCHORED_FULL_PLAN_RECOMPUTE_R2"
    assert MOD.STRATEGY_CHANGE == "NO"
    assert MOD.COHORT_RESET == "NO"
    assert MOD.LIVE_ORDER_CHANGE == "NO"
    assert MOD.PRODUCTION_GATE_CHANGE == "NO"


def test_target_room_open_room_passes():
    gate = MOD.target_room_gate(
        entry=100.0,
        tp1=105.0,
        nearest_resistance_room_pct=None,
        nearest_resistance=None,
    )
    assert gate["passed"] is True
    assert gate["reason"] == "OPEN_ROOM_NO_ACTIVE_RESISTANCE"
    assert gate["required_target_pct"] == 5.0


def test_target_room_requires_recomputed_tp1_to_fit_nearest_resistance():
    gate = MOD.target_room_gate(
        entry=100.0,
        tp1=105.0,
        nearest_resistance_room_pct=4.4,
        nearest_resistance={"top": 104.4},
    )
    assert gate["passed"] is False
    assert gate["reason"] == "TARGET_BEYOND_NEAREST_RESISTANCE_ROOM"


def test_target_room_boundary_is_allowed():
    gate = MOD.target_room_gate(
        entry=100.0,
        tp1=104.0,
        nearest_resistance_room_pct=4.0,
        nearest_resistance={"top": 104.0},
    )
    assert gate["passed"] is True


def test_target_room_fail_closes_otherwise_ready_plan():
    plan = {
        "state": "COUNTERFACTUAL_READY",
        "failures": [],
        "entry_reference": 100.0,
        "tp1": 105.0,
    }
    gate = {
        "passed": False,
        "reason": "TARGET_BEYOND_NEAREST_RESISTANCE_ROOM",
        "required_target_pct": 5.0,
        "available_room_pct": 4.0,
    }
    out = MOD.apply_target_room_gate(plan, gate)
    assert out["state"] == "COUNTERFACTUAL_NOT_READY"
    assert "TARGET_BEYOND_NEAREST_RESISTANCE_ROOM" in out["failures"]


def test_target_room_does_not_clear_existing_failure():
    plan = {
        "state": "COUNTERFACTUAL_NOT_READY",
        "failures": ["MODE_RISK_CAP_EXCEEDED"],
    }
    gate = {
        "passed": True,
        "reason": "TARGET_WITHIN_NEAREST_RESISTANCE_ROOM",
    }
    out = MOD.apply_target_room_gate(plan, gate)
    assert out["state"] == "COUNTERFACTUAL_NOT_READY"
    assert out["failures"] == ["MODE_RISK_CAP_EXCEEDED"]


def test_derive_mode_uses_frozen_mode_when_available():
    mode, source = MOD.derive_mode({"best_mode": "CONTINUATION_RECLAIM"})
    assert mode == "CONTINUATION_RECLAIM"
    assert source == "FROZEN_BEST_MODE"


def test_derive_mode_fallback_is_explicit_and_not_hindsight_based():
    mode, source = MOD.derive_mode({})
    assert mode == "PRE_PUMP_STRUCTURE_ARMED"
    assert source == "EXPLICIT_RC1_V4_MAIN_FALLBACK"


def test_incomplete_target_room_inputs_fail_closed():
    gate = MOD.target_room_gate(
        entry=None,
        tp1=105.0,
        nearest_resistance_room_pct=10.0,
        nearest_resistance={"top": 110.0},
    )
    assert gate["passed"] is False
    assert gate["reason"] == "TARGET_ROOM_INPUT_INCOMPLETE"
