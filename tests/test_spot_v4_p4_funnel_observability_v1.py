import importlib.util
from pathlib import Path

MODULE_PATH = Path(__file__).parents[1] / "research" / "spot_v4_p4_funnel_observability_v1.py"
spec = importlib.util.spec_from_file_location("p4funnel", MODULE_PATH)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def safe_p3(routes):
    return {
        "model": mod.P3_MODEL,
        "source_integrity": "PASS",
        "execution_effect": "NONE",
        "selection_uses_outcome": False,
        "ready_allowed": False,
        "p4_shadow_only": True,
        "historical_structure_reconstruction": False,
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "paper_execution_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "observed_at": "2026-09-11T00:00:00Z",
        "routes": routes,
    }


def safe_p4(routes):
    return {
        "model": mod.P4_MODEL,
        "integrity": "PASS",
        "execution_effect": "NONE",
        "selection_uses_outcome": False,
        "ready_allowed": False,
        "canonical_ready_eligible": False,
        "historical_structure_reconstruction": False,
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "paper_execution_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "observed_at": "2026-09-11T00:01:00Z",
        "routes": routes,
    }


def test_counts_blocked_route_without_promoting_it():
    p3 = safe_p3([{
        "symbol": "GASUSDT", "detection_id": "DET-1", "state": "BLOCKED_BY_P2_ARBITRATION",
        "p2_promotable": False, "p2_reason": "NO_PROMOTION_CANDIDATE_CELL_MATCHED", "p4_shadow_eligible": False,
    }])
    p4 = safe_p4([{"symbol": "GASUSDT", "detection_id": "DET-1", "state": "UPSTREAM_BLOCKED", "p4_intake_accepted": False, "p4_reviewable": False}])
    out = mod.build(p3, p4, observed_at="2026-09-11T00:02:00Z")
    assert out["integrity"] == "PASS"
    assert out["stage_counts"]["P2_BLOCKED"] == 1
    assert out["stage_counts"].get("P4_REVIEWABLE", 0) == 0
    assert out["decision_effect"] == "NONE"


def test_counts_reviewable_route_exactly_once():
    p3 = safe_p3([{
        "symbol": "AAAUSDT", "detection_id": "DET-A", "signal_id": "SIG-A", "primary_cell": "FAST_MOMENTUM",
        "state": "PROVENANCE_GATE_PASS_SHADOW", "p2_promotable": True, "p4_shadow_eligible": True,
        "provenance_sha256": "abc",
    }])
    p4 = safe_p4([{
        "symbol": "AAAUSDT", "detection_id": "DET-A", "signal_id": "SIG-A", "primary_cell": "FAST_MOMENTUM",
        "state": "P4_SHADOW_INTAKE_REVIEWABLE", "p4_intake_accepted": True, "p4_reviewable": True,
        "p3_provenance_sha256": "abc",
    }])
    out = mod.build(p3, p4)
    assert out["stage_counts"]["P2_PROMOTABLE"] == 1
    assert out["stage_counts"]["P3_PASS"] == 1
    assert out["stage_counts"]["P4_ELIGIBLE"] == 1
    assert out["stage_counts"]["P4_INTAKE_ACCEPTED"] == 1
    assert out["stage_counts"]["P4_REVIEWABLE"] == 1
    assert out["routes"][0]["route_key"]


def test_fails_closed_on_unsafe_ready_authority():
    p3 = safe_p3([])
    p4 = safe_p4([])
    p4["ready_allowed"] = True
    out = mod.build(p3, p4)
    assert out["integrity"] == "FAIL"
    assert "P4_SHADOW_CONTRACT_UNSAFE" in out["integrity_errors"]


def test_snapshot_hash_is_time_independent():
    a = mod.build(safe_p3([]), safe_p4([]), observed_at="2026-09-11T00:00:00Z")
    b = mod.build(safe_p3([]), safe_p4([]), observed_at="2026-09-11T00:10:00Z")
    assert a["snapshot_sha256"] == b["snapshot_sha256"]
