"""C1 bounded Phase-6 decision-journal provenance, no BUY/READY authority.

All inputs are explicitly synthetic; historical BAR/MEME/PARTI market features
are NOT reconstructed or inferred from later candles.
"""

from copy import deepcopy

from screener_v33.spot_v4.final_qualification_research_v1 import (
    classify_qualification_changes,
)


def _row(*, lane="MEDIUM", status="WAIT_EXECUTION_READINESS", gid="UG-1"):
    return {
        "opportunity_id": "UO-1",
        "generation_id": gid,
        "qualification_id": "FQ-1",
        "entry_policy_id": "EP-1",
        "market_context_id": "MC-1",
        "symbol": "FIXTUREUSDT",
        "lane": lane,
        "qualification_status": status,
        "reason_codes": ["WAIT_5M_BEARISH_STRUCTURE"],
        "execution_readiness_gate": {
            "policy": "ADAPTIVE_15M_5M_EXECUTION_READINESS_V1",
            "gate_pass": False,
            "state": "WAIT_5M_BEARISH_STRUCTURE",
            "causal_boundary_verified": True,
            "setup_authority_timeframe": "4h",
            "entry_structure_timeframe": "15m",
            "execution_timeframe": "5m",
            "latest_15m_low_label": "HL",
            "last_15m_event_direction": "BULLISH",
            "ema13_hold_bars_15m": 6,
            "latest_5m_low_label": "LL",
            "latest_5m_high_label": "LH",
            "close_5m_above_ema13": True,
            # Deliberately untrusted data never copied to journal.
            "future_outcome_tp1_hit": True,
        },
        "execution_invalidation": {
            "timeframe": "15m",
            "anchor": {"price": 97.0},
        },
        "thesis_invalidation": {
            "timeframe": "4h",
            "anchor": {"price": 91.0},
        },
    }


def _state(row):
    return {
        "evaluated_at": "2026-10-11T00:15:00Z",
        "activation_watermark": "2026-10-07T00:41:13Z",
        "contexts": [row],
    }


def test_c1_medium_wait_has_exact_gate_and_identity_without_outcome_leak():
    row = _row()
    original = deepcopy(row)
    events = classify_qualification_changes(None, _state(row))
    assert len(events) == 1
    event = events[0]
    assert event["event"] == "FINAL_QUALIFICATION_INITIALIZED"
    assert event["qualification_status"] == "WAIT_EXECUTION_READINESS"
    assert event["market_context_id"] == "MC-1"
    assert event["generation_id"] == "UG-1"
    assert event["entry_policy_id"] == "EP-1"
    assert event["lane"] == "MEDIUM"
    assert event["reason_codes"] == ["WAIT_5M_BEARISH_STRUCTURE"]
    gate = event["execution_readiness_gate"]
    assert gate["causal_boundary_verified"] is True
    assert gate["latest_15m_low_label"] == "HL"
    assert gate["latest_5m_low_label"] == "LL"
    assert gate["state"] == "WAIT_5M_BEARISH_STRUCTURE"
    assert "future_outcome_tp1_hit" not in gate
    assert row == original  # Never mutate decision or eligibility.


def test_c1_swing_qualified_positive_keeps_original_status_and_lane():
    row = _row(lane="SWING", status="QUALIFIED_RESEARCH_CANDIDATE")
    row["reason_codes"] = ["PHASE6_ENTRYABLE"]
    row["execution_readiness_gate"].update({
        "gate_pass": True,
        "state": "EXECUTION_READY_NORMAL_RETEST",
        "entry_structure_timeframe": "15m",
    })
    events = classify_qualification_changes(None, _state(row))
    assert events[0]["qualification_status"] == "QUALIFIED_RESEARCH_CANDIDATE"
    assert events[0]["lane"] == "SWING"
    assert events[0]["execution_readiness_gate"]["gate_pass"] is True
    assert events[0]["reason_codes"] == ["PHASE6_ENTRYABLE"]


def test_c1_fast_control_remains_untouched():
    row = _row(lane="FAST")
    before = deepcopy(row)
    events = classify_qualification_changes(None, _state(row))
    assert events[0]["lane"] == "FAST"
    assert events[0]["qualification_status"] == row["qualification_status"]
    assert events[0]["execution_readiness_gate"]["state"] == "WAIT_5M_BEARISH_STRUCTURE"
    assert before == row


def test_c1_missing_or_noncausal_gate_cannot_be_synthesized():
    row = _row(lane="SWING")
    row.pop("execution_readiness_gate")
    events = classify_qualification_changes(None, _state(row))
    assert events[0]["execution_readiness_gate"] is None
    assert events[0]["qualification_status"] == "WAIT_EXECUTION_READINESS"

    another = _row(lane="SWING")
    another["execution_readiness_gate"]["causal_boundary_verified"] = False
    events = classify_qualification_changes(None, _state(another))
    assert events[0]["execution_readiness_gate"]["causal_boundary_verified"] is False
    assert events[0]["qualification_status"] == "WAIT_EXECUTION_READINESS"


def test_c1_state_transition_records_changed_reason_without_reclassifying():
    old = _row()
    updated = deepcopy(old)
    updated["reason_codes"] = ["WAIT_15M_STRUCTURE"]
    updated["execution_readiness_gate"]["state"] = "WAIT_15M_STRUCTURE"
    events = classify_qualification_changes(_state(old), _state(updated))
    assert len(events) == 1
    assert events[0]["event"] == "FINAL_QUALIFICATION_STATE_CHANGED"
    assert events[0]["qualification_status"] == "WAIT_EXECUTION_READINESS"
    assert events[0]["execution_readiness_gate"]["state"] == "WAIT_15M_STRUCTURE"


def test_c1_no_extra_event_for_unchanged_signature():
    row = _row()
    newer = deepcopy(row)
    newer["liquidity"] = {"spread_pct": 0.5}
    assert classify_qualification_changes(_state(row), _state(newer)) == []
