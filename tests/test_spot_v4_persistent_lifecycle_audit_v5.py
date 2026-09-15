from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "scripts" / "spot_v4_persistent_lifecycle_audit_v5.py"
SPEC = importlib.util.spec_from_file_location("spot_v4_persistent_lifecycle_audit_v5_testdep", PATH)
assert SPEC is not None and SPEC.loader is not None
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


def lineage(symbol: str, rows: list[dict]) -> dict:
    return {"symbol": symbol, "generations": rows}


def safe_shadow(number: int, *, trigger_valid: bool = False) -> dict:
    return {
        "generation_number": number,
        "persistent_acceptance": {"accepted_at": f"2026-08-08T0{number}:00:00+00:00"},
        "trigger_at": f"2026-08-08T0{number}:00:00+00:00",
        "trigger_valid": trigger_valid,
        "support_resistance": {"room_gate_pass": True},
        "execution_support": {
            "state": "EXECUTION_SUPPORT_SELECTED",
            "mode_risk_cap_pct": 4.0,
            "selected": {"maturity_pass": True, "within_mode_risk_cap": True, "risk_pct": 2.0},
        },
        "smc": {"ready_direction_gate": {"passed": True}},
        "local_chase_pct": 0.4,
        "local_chase_limit_pct": 2.5,
        "research_plan": {"invalid_below": 98.0, "failures": []},
        "strategy_ready_executable_shadow": False,
    }


def test_baseline_ready_is_preserved_when_shadow_geometry_is_not_ready() -> None:
    r5 = {
        "rows": [lineage("AAAUSDT", [{"generation_number": 1, "strategy_ready_executable_shadow": True}])],
    }
    v1 = {
        "rows": [lineage("AAAUSDT", [safe_shadow(1)])],
    }
    report = MOD.build_report(r5, v1)
    assert report["baseline_ready_generation_count"] == 1
    assert report["canonical_ready_after_policy_count"] == 1
    assert report["canonical_ready_preserved"] is True
    assert report["acceptance_created_ready_count"] == 0
    assert report["active_symbol_state"]["AAAUSDT"]["state"] == "CANONICAL_READY"


def test_acceptance_exposes_armed_state_without_ready() -> None:
    r5 = {"rows": [lineage("BBBUSDT", [{"generation_number": 1, "strategy_ready_executable_shadow": False}])]}
    v1 = {"rows": [lineage("BBBUSDT", [safe_shadow(1)])]}
    report = MOD.build_report(r5, v1)
    assert report["baseline_ready_generation_count"] == 0
    assert report["canonical_ready_after_policy_count"] == 0
    assert report["acceptance_created_ready_count"] == 0
    assert report["armed_wait_final_trigger_symbol_count"] == 1
    assert report["armed_wait_final_trigger_symbols"] == ["BBBUSDT"]


def test_room_blocked_candidate_never_becomes_armed() -> None:
    row = safe_shadow(1)
    row["support_resistance"] = {"room_gate_pass": False, "inside_active_resistance": True}
    r5 = {"rows": [lineage("CCCUSDT", [{"generation_number": 1, "strategy_ready_executable_shadow": False}])]}
    v1 = {"rows": [lineage("CCCUSDT", [row])]}
    report = MOD.build_report(r5, v1)
    state = report["active_symbol_state"]["CCCUSDT"]
    assert state["state"] == "WATCH_BLOCKED_SAFETY_GEOMETRY"
    assert "ROOM" in state["blockers"]


def test_family_arbitration_prefers_baseline_ready_over_newer_armed() -> None:
    r5 = {
        "rows": [lineage("DDDUSDT", [
            {"generation_number": 1, "strategy_ready_executable_shadow": True},
            {"generation_number": 2, "strategy_ready_executable_shadow": False},
        ])],
    }
    v1 = {"rows": [lineage("DDDUSDT", [safe_shadow(1), safe_shadow(2)])]}
    report = MOD.build_report(r5, v1)
    active = report["active_symbol_state"]["DDDUSDT"]
    assert active["state"] == "CANONICAL_READY"
    assert active["generation_number"] == 1
