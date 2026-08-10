from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "scripts" / "spot_v4_single_blocker_counterfactual_v3.py"
SPEC = importlib.util.spec_from_file_location("spot_v4_single_blocker_counterfactual_v3_testdep", PATH)
assert SPEC is not None and SPEC.loader is not None
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


def base_row() -> dict:
    return {
        "trigger_valid": True,
        "execution_support": {
            "state": "EXECUTION_SUPPORT_SELECTED",
            "selected": {
                "source": "ACCEPTED_ROLE_REVERSAL_SUPPORT",
                "invalid_below": 96.0,
            },
            "candidates": [{"source": "ACCEPTED_ROLE_REVERSAL_SUPPORT"}],
        },
        "support_resistance": {
            "room_gate_pass": True,
            "nearest_resistance_room_pct": 5.0,
            "minimum_room_pct": 4.0,
            "support_maturity_gate_pass": True,
        },
        "smc": {"ready_direction_gate": {"passed": True}},
        "research_plan": {
            "state": "COUNTERFACTUAL_READY",
            "failures": [],
            "entry_reference": 100.0,
            "entry_zone": [99.7, 100.3],
            "invalid_below": 96.0,
            "tp1": 108.0,
            "risk_pct": 4.0,
        },
        "local_chase_pct": 0.5,
        "local_chase_limit_pct": 2.5,
        "volume_accel": 1.2,
        "volume_accel_min": 1.05,
        "higher_low": {"higher_low": True, "price": 98.0},
    }


def test_outside_risk_cap_is_refined_to_risk_not_support() -> None:
    row = base_row()
    row["execution_support"] = {
        "state": "EXECUTION_SUPPORT_OUTSIDE_RISK_CAP",
        "selected": None,
        "candidates": [{"source": "CONFIRMED_HIGHER_LOW_5M", "risk_pct": 5.2}],
    }
    row["research_plan"] = None
    blockers = MOD.refined_blockers(row)
    assert "RISK" in blockers
    assert "SUPPORT" not in blockers
    assert "SUPPORT_UNAVAILABLE" not in blockers


def test_unavailable_support_remains_fail_closed() -> None:
    row = base_row()
    row["execution_support"] = {
        "state": "EXECUTION_SUPPORT_UNAVAILABLE",
        "selected": None,
        "candidates": [],
    }
    row["research_plan"] = None
    blockers = MOD.refined_blockers(row)
    assert blockers == ("SUPPORT_UNAVAILABLE",)
    assert MOD.counterfactual_kind("SUPPORT_UNAVAILABLE") == "NO_REPLAY_NO_SAFE_STRUCTURAL_STOP"


def test_trigger_subreason_identifies_volume_reacceleration_failure() -> None:
    row = base_row()
    row["trigger_valid"] = False
    row["volume_accel"] = 0.90
    row["volume_accel_min"] = 1.05
    reasons = MOD.trigger_subreasons(row)
    assert "VOLUME_ACCEL_BELOW_MIN" in reasons
    assert "HIGHER_LOW_MISSING" not in reasons


def test_room_gap_classifies_near_boundary_and_material_shortfall() -> None:
    row = base_row()
    row["support_resistance"]["nearest_resistance_room_pct"] = 3.98
    near = MOD.room_gap(row)
    assert near["class"] == "EPSILON_NEAR_BOUNDARY"

    row["support_resistance"]["nearest_resistance_room_pct"] = 2.8
    material = MOD.room_gap(row)
    assert material["class"] == "MATERIAL_SHORTFALL"


def test_plan_complete_requires_structural_stop_and_tp1() -> None:
    row = base_row()
    assert MOD.plan_complete(row) is True
    row["research_plan"]["invalid_below"] = None
    assert MOD.plan_complete(row) is False


def test_only_room_and_trigger_are_counterfactually_replayable() -> None:
    assert MOD.REPLAYABLE_SINGLE_BLOCKERS == {"ROOM", "TRIGGER"}
    assert MOD.counterfactual_kind("RISK") == "NO_REPLAY_HARD_RISK_CAP"
