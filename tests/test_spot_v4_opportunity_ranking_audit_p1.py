from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "scripts" / "spot_v4_opportunity_ranking_audit_p1.py"
SPEC = importlib.util.spec_from_file_location("spot_v4_opportunity_ranking_audit_p1_testdep", PATH)
assert SPEC is not None and SPEC.loader is not None
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


def generation(number: int, *, ready: bool = False, outcome: str = "TP1_FIRST", room: float = 10.0) -> dict:
    return {
        "generation_number": number,
        "strategy_ready_executable_shadow": ready,
        "entry_reference": 100.0,
        "trigger_at": f"2026-08-08T0{min(number, 9)}:10:00+00:00",
        "trigger_valid": True,
        "prior_move_consumed_pct": 5.0,
        "volume_accel": 1.4,
        "volume_accel_min": 1.0,
        "local_chase_pct": 0.25,
        "local_chase_limit_pct": 2.5,
        "support_resistance": {"room_gate_pass": room >= 4.0, "nearest_resistance_room_pct": room},
        "execution_support": {
            "state": "EXECUTION_SUPPORT_SELECTED",
            "mode_risk_cap_pct": 4.0,
            "selected": {
                "confirmed_at": f"2026-08-08T0{min(number, 9)}:05:00+00:00",
                "maturity_pass": True,
                "within_mode_risk_cap": True,
                "risk_pct": 1.9,
                "mode_risk_cap_pct": 4.0,
            },
        },
        "smc": {"execution_readiness_score": 4, "ready_direction_gate": {"passed": True}},
        "research_plan": {"invalid_below": 98.1, "tp1": 104.0, "failures": []},
        "ordered_tp1_replay": {"state": outcome},
    }


def lineage(symbol: str, rows: list[dict]) -> dict:
    return {"symbol": symbol, "origin_price": 99.0, "generations": rows}


def lifecycle(symbol: str, number: int, state: str, canonical: bool) -> dict:
    return {
        "active_symbol_state": {
            symbol: {
                "state": state,
                "generation_number": number,
                "canonical_ready": canonical,
            }
        }
    }


def test_baseline_ready_uses_immutable_r5_geometry_not_shifted_v1_geometry() -> None:
    base = generation(1, ready=True, outcome="TP1_FIRST", room=10.0)
    shifted = generation(1, ready=False, room=1.0)
    shifted["persistent_acceptance"] = {"accepted_at": shifted["trigger_at"]}
    r5 = {"rows": [lineage("AAAUSDT", [base])]}
    v1 = {"rows": [lineage("AAAUSDT", [shifted])]}
    v5 = lifecycle("AAAUSDT", 1, "CANONICAL_READY", True)
    report = MOD.build_report(r5, v1, v5)
    assert report["baseline_ready"]["generation_count"] == 1
    assert report["baseline_ready"]["tp1_first_count"] == 1
    active = report["active_rankings"][0]
    assert active["canonical_ready"] is True
    assert active["room_pct"] == 10.0
    assert active["tier"] != "P1_LOW_EDGE"


def test_outcome_is_joined_after_score_and_does_not_change_score() -> None:
    win = {"rows": [lineage("AAAUSDT", [generation(1, ready=True, outcome="TP1_FIRST")])]}
    loss = {"rows": [lineage("AAAUSDT", [generation(1, ready=True, outcome="STOP_FIRST")])]}
    v1 = {"rows": [lineage("AAAUSDT", [generation(1, ready=False)])]}
    v5 = lifecycle("AAAUSDT", 1, "CANONICAL_READY", True)
    a = MOD.build_report(win, v1, v5)
    b = MOD.build_report(loss, v1, v5)
    assert a["active_rankings"][0]["score"] == b["active_rankings"][0]["score"]
    assert a["active_rankings"][0]["tier"] == b["active_rankings"][0]["tier"]
    assert a["baseline_ready"]["tp1_first_count"] == 1
    assert b["baseline_ready"]["stop_first_count"] == 1


def test_nonready_active_generation_uses_v1_lifecycle_without_creating_ready() -> None:
    base = generation(1, ready=False)
    shadow = generation(1, ready=False)
    shadow["persistent_acceptance"] = {"accepted_at": shadow["trigger_at"]}
    shadow["trigger_valid"] = False
    r5 = {"rows": [lineage("HEIUSDT", [base])]}
    v1 = {"rows": [lineage("HEIUSDT", [shadow])]}
    v5 = lifecycle("HEIUSDT", 1, "ARMED_WAIT_FINAL_TRIGGER", False)
    report = MOD.build_report(r5, v1, v5)
    active = report["active_rankings"][0]
    assert active["lifecycle_state"] == "ARMED_WAIT_FINAL_TRIGGER"
    assert active["ready_created"] is False
    assert report["ready_mutation_count"] == 0


def test_report_exposes_zero_outcome_leakage_and_no_execution_effect() -> None:
    r5 = {"rows": [lineage("AAAUSDT", [generation(1, ready=True)])]}
    v1 = {"rows": [lineage("AAAUSDT", [generation(1, ready=False)])]}
    v5 = lifecycle("AAAUSDT", 1, "CANONICAL_READY", True)
    report = MOD.build_report(r5, v1, v5)
    assert report["outcome_leakage_field_count"] == 0
    assert report["ready_mutation_count"] == 0
    assert report["safety"]["execution_effect"] == "NONE"
    assert report["safety"]["risk_policy_changed"] is False
    assert report["safety"]["room_policy_changed"] is False


def test_provisional_candidate_requires_at_least_five_resolved_top_tier_rows() -> None:
    rows = [generation(i, ready=True, outcome="TP1_FIRST") for i in range(1, 6)]
    r5 = {"rows": [lineage("AAAUSDT", rows)]}
    v1 = {"rows": [lineage("AAAUSDT", [generation(i, ready=False) for i in range(1, 6)])]}
    v5 = lifecycle("AAAUSDT", 5, "CANONICAL_READY", True)
    report = MOD.build_report(r5, v1, v5)
    assert report["top_two_tiers"]["resolved_count"] >= 5
    assert report["top_two_tiers"]["tp1_rate_pct"] == 100.0
    assert report["p1_recommendation"] == "PROVISIONAL_RANKING_CANDIDATE"
