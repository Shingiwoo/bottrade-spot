"""P2-A regression: native Phase-6 blocker observability is never authority."""
from copy import deepcopy
from pathlib import Path
import importlib.util

MODULE = Path(__file__).resolve().parents[1] / "scripts/spot_v4_final_qualification_v1.py"
SPEC = importlib.util.spec_from_file_location("p2a_phase6_gate_diagnostics_under_test", MODULE)
MOD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MOD)


def registry():
    def row(symbol, status, code, passed=False, risk=None):
        return {
            "symbol": symbol, "opportunity_id": "UO-" + symbol,
            "generation_id": "UG-" + symbol,
            "entry_policy_status": "ENTRYABLE_RESEARCH_CANDIDATE",
            "qualification_status": status, "qualification_pass": passed,
            "reason_codes": [code], "selected_structural_risk_pct": risk,
            "candidate_invalidation": None, "risk_policy": None,
        }
    return {
        "model": "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1",
        "decision_authority": "RESEARCH_ONLY",
        "execution_effect": "NONE", "shadow_only": True,
        "ready_mutation": False, "paper_mutation": False,
        "live_order_change": False,
        "evaluated_at": "2026-10-20T12:16:13Z",
        "contexts": [
            row("PEPEUSDT", "WAIT_EXECUTION_READINESS", "WAIT_5M_RECLAIM_OR_HL"),
            row("AUSDT", "WAIT_LANE_EVIDENCE", "CANONICAL_LANE_REVIEWABLE_OWNER_NOT_AVAILABLE"),
            row("KERNELUSDT", "WAIT_ACTIVE_RESISTANCE", "WAIT_INSIDE_ACTIVE_RESISTANCE"),
            {"symbol": "SKIPUSDT", "entry_policy_status": "WAIT_RETEST",
             "qualification_status": "WAIT_ENTRY_POLICY"},
        ],
    }


def test_exact_source_counts_and_no_policy_effect():
    original = registry()
    backup = deepcopy(original)
    got = MOD._p2a_qualification_gate_diagnostics(original)
    assert original == backup
    assert got["entryable_research_count"] == 3
    assert got["entryable_blocked_count"] == 3
    assert got["entryable_qualified_count"] == 0
    assert got["entryable_without_approved_structural_risk_count"] == 3
    assert got["blocked_reason_code_counts"] == {
        "CANONICAL_LANE_REVIEWABLE_OWNER_NOT_AVAILABLE": 1,
        "WAIT_5M_RECLAIM_OR_HL": 1, "WAIT_INSIDE_ACTIVE_RESISTANCE": 1
    }
    assert got["decision_authority"] == "NONE"
    assert got["execution_effect"] == "NONE"
    assert got["promotion_allowed"] is False
    assert got["trade_ranking"] is None
    assert [x["symbol"] for x in got["entryable_source_cases"]] == [
        "AUSDT", "KERNELUSDT", "PEPEUSDT"
    ]


def test_fail_closed_if_source_is_unauthorized():
    for key, wrong in [
        ("model", "OTHER"), ("decision_authority", "READY"),
        ("execution_effect", "ORDER"), ("shadow_only", False),
        ("ready_mutation", True), ("paper_mutation", True),
        ("live_order_change", True), ("contexts", None),
    ]:
        original = registry()
        original[key] = wrong
        got = MOD._p2a_qualification_gate_diagnostics(original)
        assert got["status"] == "SOURCE_UNVERIFIED"
        assert "entryable_source_cases" not in got
        assert got["decision_authority"] == "NONE"


def test_source_side_missing_reason_is_explicit_not_inferred():
    original = registry()
    original["contexts"][0]["reason_codes"] = []
    got = MOD._p2a_qualification_gate_diagnostics(original)
    assert got["blocked_reason_code_counts"]["REASON_NOT_RECORDED"] == 1


def test_qualified_does_not_create_ready_or_risk_authority():
    original = registry()
    original["contexts"][0]["qualification_pass"] = True
    original["contexts"][0]["qualification_status"] = "QUALIFIED_RESEARCH_CANDIDATE"
    got = MOD._p2a_qualification_gate_diagnostics(original)
    assert got["entryable_qualified_count"] == 1
    assert got["entryable_without_approved_structural_risk_count"] == 3
    assert got["promotion_allowed"] is False
    assert got["decision_authority"] == "NONE"
