"""P2-A: original FAST admission audit must keep policy and READY immutable."""
from copy import deepcopy
from datetime import UTC, datetime, timedelta

from screener_v33.spot_v4.fast_admission_lifecycle_v1 import (
    build_fast_admission_lifecycle,
)

NOW = datetime(2026, 10, 20, 13, 33, tzinfo=UTC)


def ready(symbol, signal, minute):
    t = (NOW-timedelta(minutes=minute)).isoformat()
    return {
        "symbol": symbol, "signal_id": signal,
        "generation_id": "UG-" + signal,
        "opportunity_id": "UO-" + signal,
        "decision_at": t,
        "immutable": True, "canonical_ready": True,
        "plan_hash": "HASH-" + signal,
        "plan": {"lane": "FAST", "decision_at": t},
    }


def event(signal, reasons, decision_id=None, action=None):
    return {
        "signal_id": signal, "reason_codes": reasons,
        "decision_id": decision_id, "decision_action": action,
        "gate_admitted": False,
    }


def strength(*symbols, offset_seconds=0):
    return {
        "evaluated_at": (NOW-timedelta(seconds=offset_seconds)).isoformat(),
        "rows": [
            {"symbol": symbol, "active": True, "episode_id": "FSI-"+symbol}
            for symbol in symbols
        ],
    }


def evaluate():
    rows = [
        ready("AAUSDT", "SIG-A", 60),
        ready("BBUSDT", "SIG-B", 60),
        ready("CCUSDT", "SIG-C", 60),
        ready("DDUSDT", "SIG-D", 60),
        ready("DDUSDT", "SIG-D-OLD", 110),
    ]
    events = [
        event("SIG-A", [
            "FAST_READY_PRECEDES_CURRENT_STRENGTH_EPISODE_REQUIRE_FRESH_PLAN",
            "FAST_PLAN_TP1_ALREADY_REACHED_BEFORE_ADMISSION",
            "SONAR_ACTION_NOT_ENTRY",
        ], "SD-A", "WAIT_RECLAIM"),
        event("SIG-B", ["SONAR_DECISION_MISSING"]),
        event("SIG-C", [
            "FAST_IMMEDIATE_FLOW_NOT_ACTIVE", "SONAR_NOT_ACTIONABLE"
        ], "SD-C", "WAIT_RETEST"),
        event("SIG-D", [
            "FAST_RS_NOT_STRONG", "FAST_CURRENT_LEADER_STRENGTH_MISSING"
        ], "SD-D", "WAIT_RECLAIM"),
        event("SIG-D-OLD", ["SONAR_DECISION_MISSING"]),
    ]
    return rows, events, strength("AAUSDT","BBUSDT","CCUSDT","DDUSDT")


def test_diagnostics_scope_exact_active_and_counts():
    rows, events, strength_rows = evaluate()
    copy=(deepcopy(rows),deepcopy(events),deepcopy(strength_rows))
    out=build_fast_admission_lifecycle(rows,events,strength_rows,evaluated_at=NOW)
    d=out["active_gate_diagnostics"]
    assert d["active_gate_rows"]==4
    assert d["active_decision_missing"]==1
    assert d["active_decision_covered"]==3
    assert d["gate_admitted_count"]==0
    assert d["cause_counts_multi_label"]["ready_predates_current_episode"]==1
    assert d["cause_counts_multi_label"]["plan_target_already_passed"]==1
    assert d["cause_counts_multi_label"]["sonar_not_entry_actionable"]==2
    assert d["cause_counts_multi_label"]["immediate_flow_not_active"]==1
    assert d["cause_counts_multi_label"]["relative_strength_not_strong"]==1
    assert d["cause_counts_multi_label"]["current_leader_strength_missing"]==1
    assert out["counts"]["active_coverage_denominator"]==d["active_gate_rows"]
    assert out["counts"]["active_decision_missing"]==d["active_decision_missing"]
    assert out["counts"]["active_decision_covered"]==d["active_decision_covered"]
    assert (rows,events,strength_rows)==copy
    assert d["changes_admission"] is False
    assert d["decision_authority"]=="NONE"


def test_historical_duplicate_signal_excluded_without_masking_raw_history():
    rows,events,strength_rows=evaluate()
    out=build_fast_admission_lifecycle(rows,events,strength_rows,evaluated_at=NOW)
    d=out["active_gate_diagnostics"]
    assert "SIG-D-OLD" not in {x["signal_id"] for x in d["active_cases"]}
    assert out["counts"]["raw_sonar_decision_missing_rows"]==2
    assert d["active_decision_missing"]==1
    assert d["historical_ready_not_reactivated"] is True


def test_no_current_strength_produces_empty_diagnostics_without_admission():
    rows,events,_=evaluate()
    out=build_fast_admission_lifecycle(rows,events,strength(),evaluated_at=NOW)
    d=out["active_gate_diagnostics"]
    assert d["active_gate_rows"]==0
    assert d["active_cases"]==[]
    assert d["active_decision_missing"]==0
    assert out["counts"]["active_coverage_denominator"]==0


def test_stale_strength_produces_empty_active_diagnostics():
    rows,events,_=evaluate()
    out=build_fast_admission_lifecycle(
        rows,events,strength("AAUSDT", offset_seconds=130),
        evaluated_at=NOW,max_strength_age_seconds=120
    )
    assert out["active_gate_diagnostics"]["active_cases"]==[]
    assert out["counts"]["active_coverage_denominator"]==0


def test_group_counts_multi_label_never_claim_total_equal_to_active_rows():
    rows,events,strength_rows=evaluate()
    out=build_fast_admission_lifecycle(rows,events,strength_rows,evaluated_at=NOW)
    d=out["active_gate_diagnostics"]
    assert sum(d["cause_counts_multi_label"].values())>d["active_gate_rows"]
    assert d["scope"]=="LATEST_READY_GENERATION_WITH_CURRENT_FAST_STRENGTH_EPISODE_ONLY"
    assert d["execution_effect"]=="NONE"
