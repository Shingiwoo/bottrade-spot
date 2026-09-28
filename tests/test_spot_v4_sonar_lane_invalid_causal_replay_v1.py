from copy import deepcopy

from research.spot_v4_sonar_lane_invalid_causal_replay_v1 import (
    build_report,
    classify_repaired_invalid,
)


def recovery_row(**overrides):
    row = {
        "symbol": "QIUSDT",
        "action": "INVALID",
        "decision_lane": "REACCEL",
        "resolved_180m": True,
        "decision_snapshot": {
            "drawdown_from_high_pct": -12.0,
            "price_at_decision": 1.0,
            "reclaim_5m": True,
            "ema13_15m_acceptance": False,
        },
        "setup_1h": {},
        "structure_15m": {},
        "relative_strength": {"verdict": "NEUTRAL"},
        "flow": {"pass": False},
        "target_feasibility": {"structural_invalidation": 0.8},
        "outcome_plus5": True,
        "outcome_plus10": True,
        "max_return_pct": 12.0,
        "min_return_pct": -2.0,
    }
    row.update(overrides)
    return row


def test_reclassification_is_outcome_blind():
    row = recovery_row()
    first = classify_repaired_invalid(row)
    mutated = deepcopy(row)
    mutated.update({
        "outcome_plus5": False,
        "outcome_plus10": False,
        "max_return_pct": -99.0,
        "min_return_pct": -99.0,
    })
    assert first == "REQUALIFY_WAIT_PROVEN_NONTERMINAL"
    assert classify_repaired_invalid(mutated) == first


def test_exact_current_terminal_failure_remains_invalid():
    row = recovery_row()
    row["decision_snapshot"].update({
        "reclaim_5m": False,
        "ema13_15m_acceptance": False,
        "current_structure_failure": True,
        "current_rs_failure": True,
        "current_flow_failure": True,
        "current_reclaim_failure": True,
    })
    row["relative_strength"] = {"verdict": "WEAK"}
    assert classify_repaired_invalid(row) == "KEEP_INVALID_CURRENT_TERMINAL"


def test_fresh_deep_pullback_remains_invalid():
    row = recovery_row(decision_lane="FRESH")
    assert classify_repaired_invalid(row) == "KEEP_INVALID_FRESH_OR_OTHER"


def test_negative_control_gate_counts_only_after_outcome_blind_classification():
    positive = recovery_row()
    negative = recovery_row(symbol="2ZUSDT")
    negative["decision_snapshot"]["drawdown_from_high_pct"] = -4.0
    report = build_report({
        "model": "TEST_FORWARD",
        "registrations": [positive, negative],
    })
    assert report["summary"]["positive_requalified_wait"] == 1
    assert report["summary"]["negative_control_requalified_wait"] == 0
    assert report["negative_control_gate"]["pass"] is True
    assert report["selection_is_outcome_blind"] is True
