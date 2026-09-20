from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "research" / "spot_v4_global_signal_inventory_full_plan_audit_v1.py"

spec = importlib.util.spec_from_file_location("global_full_plan_audit", PATH)
MOD = importlib.util.module_from_spec(spec)
assert spec and spec.loader
sys.modules[spec.name] = MOD
spec.loader.exec_module(MOD)


def test_plan_geometry_passes_valid_4pct_plan():
    out = MOD.plan_geometry(
        entry=100.0,
        stop=98.0,
        targets=[
            {"level": 1, "price": 104.0},
            {"level": 2, "price": 108.0},
        ],
        target_count_declared=2,
    )
    assert out["core_geometry_pass"] is True
    assert out["current_research_target_contract_pass"] is True
    assert out["full_plan_integrity_pass"] is True


def test_plan_geometry_requires_2r_when_risk_above_2pct():
    out = MOD.plan_geometry(
        entry=100.0,
        stop=97.0,
        targets=[{"level": 1, "price": 104.0}],
    )
    assert out["required_tp1_distance_pct"] == 6.0
    assert out["current_research_target_contract_pass"] is False
    assert "TP1_BELOW_CURRENT_RESEARCH_CONTRACT" in out["contract_errors"]


def test_plan_geometry_rejects_tp_below_entry_and_bad_stop():
    out = MOD.plan_geometry(
        entry=100.0,
        stop=101.0,
        targets=[{"level": 1, "price": 99.0}],
    )
    assert out["core_geometry_pass"] is False
    assert "STOP_NOT_BELOW_ENTRY" in out["core_errors"]
    assert "TP1_NOT_ABOVE_ENTRY" in out["core_errors"]


def test_plan_geometry_rejects_non_increasing_target_ladder():
    out = MOD.plan_geometry(
        entry=100.0,
        stop=98.0,
        targets=[
            {"level": 1, "price": 105.0},
            {"level": 2, "price": 104.0},
        ],
    )
    assert "TARGET_LADDER_NON_INCREASING" in out["core_errors"]


def test_plan_geometry_checks_declared_target_count():
    out = MOD.plan_geometry(
        entry=100.0,
        stop=98.0,
        targets=[{"level": 1, "price": 104.0}],
        target_count_declared=2,
    )
    assert "TARGET_COUNT_MISMATCH" in out["core_errors"]


def test_safety_boundary_is_research_only():
    assert MOD.SAFETY["authority"] == "RESEARCH_ONLY"
    assert MOD.SAFETY["runtime_mutation"] is False
    assert MOD.SAFETY["strategy_mutation"] is False
    assert MOD.SAFETY["ready_mutation"] is False
    assert MOD.SAFETY["be_authority_change"] is False
    assert MOD.SAFETY["selection_uses_outcome"] is False


def test_frozen_global_inventory_fixture_has_expected_baseline():
    import json

    fixture = (
        ROOT
        / "research"
        / "fixtures"
        / "spot_v4_global_signal_inventory_full_plan_audit_v1.json"
    )
    data = json.loads(fixture.read_text())

    assert data["model"] == MOD.MODEL
    assert data["canonical_msp"]["total_signal_files"] == 370
    assert data["canonical_msp"]["strategy_counts"] == {
        "CONTINUATION_V4": 161,
        "MACRO_SCALP_V1": 209,
    }
    assert data["canonical_msp"]["full_plan_integrity_pass_count"] == 167
    assert data["canonical_msp"]["full_plan_integrity_fail_count"] == 203

    assert data["strategy_matrix"]["cell_count"] == 14
    assert data["strategy_matrix_p3p4"]["route_count"] == 144
    assert (
        data["strategy_matrix_p3p4"]["planner_evidence_counts"]["FULL_PLAN_PASS"]
        == 37
    )
    assert data["strategy_matrix_p3p4"]["p4_reviewable_count"] == 10
    assert data["strategy_matrix_p3p4"]["p4_reviewable_full_plan_pass_count"] == 10

    assert (
        data["strategy_matrix_final_contract"]["canonical_ready_paper_count"]
        == 5
    )
    assert (
        data["strategy_matrix_final_contract"]["full_plan_integrity_pass_count"]
        == 5
    )
    assert data["snapshot_sha256"] == (
        "ac3ac5d237ae5bddac09ed860f16148b8f8b333da61e37024c50182757965ea7"
    )
