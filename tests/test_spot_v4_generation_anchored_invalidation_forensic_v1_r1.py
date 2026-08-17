from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "spot_v4_generation_anchored_invalidation_forensic_v1_r1.py"
SPEC = importlib.util.spec_from_file_location(
    "spot_v4_generation_anchored_invalidation_forensic_v1_r1_test_dep", SCRIPT
)
assert SPEC is not None and SPEC.loader is not None
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


def test_sndk_like_anchored_plan_fails_closed_below_rr2() -> None:
    plan = MOD.build_anchored_plan(
        baseline={
            "entry_reference": 1417.69,
            "invalid_below": 1409.6219555106,
            "canonical_tp1": 1474.3976,
        },
        support_geometry={"invalid_below": 1383.3127247228},
        risk_cap_pct=4.0,
        entry_zone_pct=0.30,
    )
    assert plan["risk_pct"] < 4.0
    assert plan["rr_tp1"] < 2.0
    assert plan["rr_min"] == 2.0
    assert plan["state"] == "COUNTERFACTUAL_NOT_READY"
    assert "REWARD_RISK_BELOW_MIN" in plan["failures"]


def test_plume_like_anchored_plan_fails_closed_below_rr2() -> None:
    plan = MOD.build_anchored_plan(
        baseline={
            "entry_reference": 0.01356,
            "invalid_below": 0.0134120396,
            "canonical_tp1": 0.0141024,
        },
        support_geometry={"invalid_below": 0.0132111702},
        risk_cap_pct=4.0,
        entry_zone_pct=0.30,
    )
    assert plan["risk_pct"] < 4.0
    assert plan["rr_tp1"] < 2.0
    assert plan["state"] == "COUNTERFACTUAL_NOT_READY"
    assert "REWARD_RISK_BELOW_MIN" in plan["failures"]


def test_rr2_or_better_can_remain_counterfactual_ready() -> None:
    plan = MOD.build_anchored_plan(
        baseline={
            "entry_reference": 100.0,
            "invalid_below": 99.0,
            "canonical_tp1": 106.0,
        },
        support_geometry={"invalid_below": 98.0},
        risk_cap_pct=4.0,
        entry_zone_pct=0.30,
    )
    assert plan["rr_tp1"] == 3.0
    assert plan["state"] == "COUNTERFACTUAL_READY"
    assert plan["failures"] == []


def test_existing_risk_cap_still_fails_closed_before_promotion() -> None:
    plan = MOD.build_anchored_plan(
        baseline={
            "entry_reference": 100.0,
            "invalid_below": 99.0,
            "canonical_tp1": 120.0,
        },
        support_geometry={"invalid_below": 90.0},
        risk_cap_pct=4.0,
        entry_zone_pct=0.30,
    )
    assert plan["state"] == "COUNTERFACTUAL_NOT_READY"
    assert "CONSERVATIVE_EXISTING_RISK_CAP_EXCEEDED" in plan["failures"]


def test_wrapper_is_separately_versioned_and_execution_neutral() -> None:
    assert MOD.MODEL == "SPOT_V4_GENERATION_ANCHORED_INVALIDATION_FORENSIC_V1_R1"
    assert MOD.SCHEMA_VERSION == "1.1.0"
    assert MOD.MIN_RR == 2.0
    assert MOD.EXECUTION_EFFECT == "NONE"
    assert MOD.STRATEGY_CHANGE == "NO"
    assert MOD.COHORT_RESET == "NO"
    assert MOD.LIVE_ORDER_CHANGE == "NO"
    assert MOD.PRODUCTION_GATE_CHANGE == "NO"


def test_base_module_is_patched_to_rr_corrected_contract() -> None:
    assert MOD.BASE.build_anchored_plan is MOD.build_anchored_plan
    assert MOD.BASE.build_report is MOD.build_report
    assert MOD.BASE.MODEL == MOD.MODEL
