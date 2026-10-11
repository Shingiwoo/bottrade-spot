"""MBL 2026-10-10 12:21 WIB T0 causal decision conversion controls.

Historical journals prove only BREAKOUT_CONFIRMATION -> WAIT_RETEST.
These fixtures deliberately do not invent MBL's unarchived T0 RS/flow values.
"""
from copy import deepcopy
from datetime import UTC, datetime, timedelta

from screener_v33.spot_v4.sonar_entry_decision_v1 import build_decision_snapshot


NOW = datetime(2026, 10, 10, 5, 21, tzinfo=UTC)


def _q(*, slope=0.4, lane="FRESH", flow=True, rs="STRONG", btc="PASS",
       inside=False, resistance_state="BREAKOUT_ACCEPTED", gate=True):
    return {
        "model": "SPOT_V4_SONAR_FAST_QUALIFICATION_V1",
        "evaluated_at": "2026-10-10T05:21:10Z",
        "rows": [{
            "symbol": "MBLUSDT",
            "qualification_status": "BREAKOUT_CONFIRMATION",
            "candidate_stage": "ACCELERATION",
            "reason_codes": ["BREAKOUT_ACCEPTED_WITH_FLOW_RS"],
            "decision_snapshot": {"price_at_decision": 0.002, "ema13_15m_acceptance": True},
            "structure_15m": {"ema13_acceptance": True},
            "execution_5m": {"status": "CONFIRMED"},
            "relative_strength": {"verdict": rs, "rs_slope_1h_pp": slope},
            "flow": {"pass": flow},
            "support_resistance": {
                "inside_active_resistance": inside,
                "fast_resistance_authority": {"state": resistance_state},
                "fast_resistance_gate_pass": gate,
            },
            "btc_context": {"verdict": btc},
            "sonar_context": {
                "activity_state": "REACCELERATION" if lane == "REACCEL" else "ACTIVE",
                "motion_lane": lane,
            },
        }],
    }


def _run(source, prior=None):
    return build_decision_snapshot(source, prior_state=prior, evaluated_at=NOW)


def test_c1_mbl_breakout_qualifier_can_legitimately_wait_on_rs_slope():
    snapshot, state, events = _run(_q(slope=0.4))
    row = snapshot["rows"][0]
    assert row["qualification_status"] == "BREAKOUT_CONFIRMATION"
    assert row["action"] == "WAIT_RETEST"
    assert row["entry_mode"] == "BREAKOUT_RS_SLOPE_REVALIDATION_V1"
    assert row["actionable_entry_shadow"] is False
    assert len(events) == 1
    event = events[0]
    assert event["to"] == "WAIT_RETEST"
    assert event["qualification_status"] == "BREAKOUT_CONFIRMATION"
    assert event["entry_mode"] == "BREAKOUT_RS_SLOPE_REVALIDATION_V1"
    assert event["decision_lane"] == "FRESH"
    assert event["rs_slope_1h_pp"] == 0.4
    assert "CALIBRATION_BREAKOUT_RS1_SLOPE_LT_0P8_OR_MISSING" in event["reason_codes"]
    assert event["fast_resistance_authority_state"] == "BREAKOUT_ACCEPTED"
    assert event["flow_pass"] is True
    assert event["qualification_evaluated_at"] == "2026-10-10T05:21:10Z"
    assert event["ready_mutation"] is False
    assert event["live_order_change"] is False


def test_c1_mbl_confirmed_slope_keeps_breakout_action():
    snapshot, _, events = _run(_q(slope=0.9))
    assert snapshot["rows"][0]["action"] == "BREAKOUT_CONFIRMATION"
    assert events[0]["entry_mode"] == "CONFIRMATION"
    assert events[0]["rs_slope_1h_pp"] == 0.9


def test_c1_mbl_reaccel_wait_preserved_with_strong_slope():
    snapshot, _, events = _run(_q(slope=3.0, lane="REACCEL"))
    assert snapshot["rows"][0]["action"] == "WAIT_RETEST"
    assert events[0]["decision_lane"] == "REACCEL"
    assert events[0]["entry_mode"] == "REACCEL_RETEST_REQUIRED_V1"
    assert "CALIBRATION_REACCEL_REQUIRES_RETEST" in events[0]["reason_codes"]


def test_c1_mbl_resistance_and_btc_negative_still_block():
    resistance, _, events = _run(_q(inside=True, resistance_state="WAIT_RECLAIM", gate=False))
    assert resistance["rows"][0]["action"] == "WAIT_RECLAIM"
    assert events[0]["inside_active_resistance"] is True
    assert events[0]["fast_resistance_gate_pass"] is False

    btc, _, events = _run(_q(btc="FAIL", slope=2.0))
    assert btc["rows"][0]["action"] == "WAIT_RETEST"
    assert events[0]["btc_verdict"] == "FAIL"


def test_c1_mbl_missing_slope_wait_fail_closed_and_no_repeat_event():
    source = _q(slope=None)
    first, state, events = _run(source)
    assert first["rows"][0]["action"] == "WAIT_RETEST"
    assert events[0]["rs_slope_1h_pp"] is None
    _, _, unchanged = build_decision_snapshot(
        source, prior_state=state,
        evaluated_at=NOW + timedelta(seconds=30),
    )
    assert unchanged == []


def test_c1_mbl_future_outcome_cannot_contaminate_event():
    source = _q(slope=0.4)
    original = _run(source)[2][0]
    mutated = deepcopy(source)
    mutated["rows"][0]["future_tp1_first"] = True
    mutated["rows"][0]["outcome"] = "TP1"
    mutated["rows"][0]["decision_snapshot"]["later_return_24h_pct"] = 100.0
    repeat = _run(mutated)[2][0]
    assert original == repeat
    assert "future_tp1_first" not in str(repeat)
    assert "later_return_24h_pct" not in str(repeat)
