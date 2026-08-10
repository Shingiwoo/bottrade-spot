from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "scripts" / "spot_v4_opportunity_ranking_audit_p1_v2.py"
SPEC = importlib.util.spec_from_file_location("spot_v4_opportunity_ranking_audit_p1_v2_testdep", PATH)
assert SPEC is not None and SPEC.loader is not None
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


def lineage(symbol: str, generations: list[dict], **meta) -> dict:
    return {"symbol": symbol, "generations": generations, **meta}


def ready(number: int, outcome: str, *, open_room: bool = False) -> dict:
    sr = {
        "room_gate_pass": True,
        "nearest_resistance_room_pct": None if open_room else 8.0,
        "room_state": "OPEN_ROOM_NO_ACTIVE_RESISTANCE" if open_room else "PASS",
    }
    return {
        "generation_number": number,
        "strategy_ready_executable_shadow": True,
        "entry_reference": 100.0,
        "trigger_at": f"2026-08-08T0{number}:00:00+00:00",
        "prior_move_consumed_pct": 5.0,
        "volume_accel": 1.4,
        "volume_accel_min": 1.0,
        "local_chase_pct": 0.2,
        "support_resistance": sr,
        "execution_support": {
            "state": "EXECUTION_SUPPORT_SELECTED",
            "selected": {
                "confirmed_at": f"2026-08-08T0{number}:00:00+00:00",
                "maturity_pass": True,
                "within_mode_risk_cap": True,
                "risk_pct": 1.8,
            },
        },
        "smc": {"execution_readiness_score": 4, "ready_direction_gate": {"passed": True}},
        "research_plan": {
            "invalid_below": 98.2,
            "tp1": 104.0,
            "room_state": sr["room_state"],
            "failures": [],
        },
        "ordered_tp1_replay": {"state": outcome},
    }


def shadow(number: int) -> dict:
    row = ready(number, "NO_REPLAY")
    row["strategy_ready_executable_shadow"] = False
    row["persistent_acceptance"] = {"accepted_at": row["trigger_at"]}
    row["trigger_valid"] = False
    return row


def test_v2_preserves_denominator_and_never_mutates_ready() -> None:
    r5 = {"rows": [lineage("AAAUSDT", [ready(1, "TP1_FIRST", open_room=True)])]}
    v1 = {"rows": [lineage("AAAUSDT", [shadow(1)])]}
    v5 = {"active_symbol_state": {"AAAUSDT": {"generation_number": 1, "state": "CANONICAL_READY", "canonical_ready": True}}}
    p1_v1 = {"active_rankings": [{"symbol": "AAAUSDT", "tier": "P1_HIGH_PRIORITY"}]}
    report = MOD.build_report(r5, v1, v5, p1_v1)
    assert report["baseline_ready"]["generation_count"] == 1
    assert report["ready_mutation_count"] == 0
    assert report["outcome_leakage_field_count"] == 0
    assert report["open_room_edge_correction_count"] == 1


def test_high_priority_precision_is_reported_separately_from_top_two() -> None:
    rows = []
    for number in range(1, 6):
        rows.append(ready(number, "TP1_FIRST"))
    r5 = {"rows": [lineage("AAAUSDT", rows)]}
    v1 = {"rows": [lineage("AAAUSDT", [shadow(number) for number in range(1, 6)])]}
    v5 = {"active_symbol_state": {"AAAUSDT": {"generation_number": 5, "state": "CANONICAL_READY", "canonical_ready": True}}}
    p1_v1 = {"active_rankings": []}
    report = MOD.build_report(r5, v1, v5, p1_v1)
    assert "high_priority" in report
    assert "top_two_tiers" in report
    assert report["baseline_ready"]["tp1_first_count"] == 5


def test_v1_active_tier_transition_is_audit_only() -> None:
    r5 = {"rows": [lineage("AAAUSDT", [ready(1, "TP1_FIRST", open_room=True)])]}
    v1 = {"rows": [lineage("AAAUSDT", [shadow(1)])]}
    v5 = {"active_symbol_state": {"AAAUSDT": {"generation_number": 1, "state": "CANONICAL_READY", "canonical_ready": True}}}
    p1_v1 = {"active_rankings": [{"symbol": "AAAUSDT", "tier": "P1_HIGH_PRIORITY"}]}
    report = MOD.build_report(r5, v1, v5, p1_v1)
    assert sum(report["active_tier_transitions_from_v1"].values()) == 1
    assert report["safety"]["execution_effect"] == "NONE"
