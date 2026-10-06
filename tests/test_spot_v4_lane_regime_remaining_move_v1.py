from __future__ import annotations

from datetime import UTC, datetime, timedelta

from screener_v33.spot_v4.lane_regime_remaining_move_v1 import (
    build_lane_regime_remaining_move_registry,
)


NOW = datetime(2026, 10, 6, 15, 30, tzinfo=UTC)


def _timing(*, lane="MEDIUM", ready=True, status="ENTRY_TIMING_READY"):
    return {
        "opportunity_id": "UO-1",
        "generation_id": "UG-1",
        "market_context_id": "MC-1",
        "symbol": "TESTUSDT",
        "side": "LONG",
        "lane": lane,
        "timing_status": status,
        "entry_window_open": ready,
    }


def _timing_state(row=None, *, at=NOW):
    return {
        "model": "SPOT_V4_LANE_ENTRY_TIMING_V1",
        "schema_version": "1.0.0",
        "evaluated_at": at.isoformat(),
        "contexts": [row or _timing()],
    }


def _market(
    *,
    btc_state="STRONG",
    usdt_15m="DOWN",
    usdt_1h="DOWN",
    usdt_transition="CONFIRMED_DOWN",
    rs1=2.0,
    rs4=4.0,
    slope15=0.2,
    slope1=0.3,
    resilience_class="NOT_TESTED_RISK_OFF",
    resilience_confirmation="NO_RISK_OFF_PRESSURE",
    resilience_score=None,
    from_4h_high=-12.0,
    latest_price=100.0,
):
    return {
        "opportunity_id": "UO-1",
        "market_context_id": "MC-1",
        "symbol": "TESTUSDT",
        "side": "LONG",
        "context_complete": True,
        "causal_boundary_verified": True,
        "macro_regime": f"BTC_{btc_state}_USDTD_{'RISING' if usdt_1h == 'UP' else 'FALLING' if usdt_1h == 'DOWN' else 'FLAT_OR_UNKNOWN'}",
        "btc": {
            "btc_stress_state": btc_state,
        },
        "usdt_d": {
            "usdt_d_available": True,
            "usdt_d_transition_state": usdt_transition,
            "usdt_d_riskoff_policy": "NOT_APPLIED_TELEMETRY_ONLY_V1",
            "usdt_d_frames": {
                "15m": {"ready": True, "trend": usdt_15m},
                "1h": {"ready": True, "trend": usdt_1h},
                "4h": {"ready": True, "trend": usdt_1h},
            },
        },
        "relative_strength": {
            "coin_vs_btc_1h_pct_points": rs1,
            "coin_vs_btc_4h_pct_points": rs4,
            "rs_slope_15m_pp": slope15,
            "rs_slope_1h_pp": slope1,
        },
        "market_pressure_resilience": {
            "resilience_class": resilience_class,
            "confirmation_state": resilience_confirmation,
            "resilience_score": resilience_score,
            "risk_off_frames": ["5m", "15m"] if resilience_score is not None else [],
        },
        "market_pressure_resilience_memory": {
            "state": "NONE",
        },
        "coin_context": {
            "latest_closed_5m_price": latest_price,
            "from_4h_high_pct": from_4h_high,
        },
    }


def _market_state(row=None, *, at=NOW):
    return {
        "model": "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
        "schema_version": "1.6.0",
        "observed_at": at.isoformat(),
        "contexts": [row or _market()],
    }


def _resistance(price, tf):
    return {
        "bottom": price,
        "top": price * 1.01,
        "timeframe": tf,
        "state": "ACTIVE",
    }


def _evidence(*, lane="MEDIUM", one_h=112.0, four_h=128.0, one_d=170.0):
    return {
        "opportunity_id": "UO-1",
        "generation_id": "UG-1",
        "market_context_id": "MC-1",
        "symbol": "TESTUSDT",
        "lane": lane,
        "native_htf_structure": {
            "status": "PASS",
            "complete": True,
            "causal_boundary_verified": True,
            "timeframes": {
                "1h": {
                    "support_demand": {
                        "nearest_resistance": _resistance(one_h, "1h"),
                        "inside_active_resistance": False,
                        "causal_boundary_verified": True,
                    }
                },
                "4h": {
                    "support_demand": {
                        "nearest_resistance": _resistance(four_h, "4h"),
                        "inside_active_resistance": False,
                        "causal_boundary_verified": True,
                    }
                },
                "1d": {
                    "support_demand": {
                        "nearest_resistance": _resistance(one_d, "1d"),
                        "inside_active_resistance": False,
                        "causal_boundary_verified": True,
                    }
                },
            },
        },
    }


def _evidence_state(row=None, *, at=NOW):
    return {
        "model": "SPOT_V4_FINAL_QUALIFICATION_EVIDENCE_V1",
        "schema_version": "1.5.0",
        "evaluated_at": at.isoformat(),
        "contexts": [row or _evidence()],
    }


def _qualification(*, lane="MEDIUM", entry=100.0, risk=2.0, ltf_resistance=108.0):
    return {
        "opportunity_id": "UO-1",
        "generation_id": "UG-1",
        "market_context_id": "MC-1",
        "symbol": "TESTUSDT",
        "side": "LONG",
        "lane": lane,
        "candidate_entry_reference": entry,
        "selected_structural_risk_pct": risk,
        "risk_policy": {
            "execution_structural_risk_pct": risk,
        },
        "active_resistance_gate": {
            "gate_pass": True,
            "state": "CLEAR_NO_ACTIVE_RESISTANCE_CONFLICT",
            "nearest_resistance": _resistance(ltf_resistance, "15m"),
            "accepted_breakout_or_reclaim": False,
        },
    }


def _qualification_state(row=None, *, at=NOW):
    return {
        "model": "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1",
        "schema_version": "1.9.0",
        "evaluated_at": at.isoformat(),
        "contexts": [row or _qualification()],
    }


def _build(*, timing=None, market=None, evidence=None, qualification=None, at=NOW):
    return build_lane_regime_remaining_move_registry(
        timing_state=_timing_state(timing, at=at),
        market_context_state=_market_state(market, at=at),
        qualification_evidence_state=_evidence_state(evidence, at=at),
        qualification_state=_qualification_state(qualification, at=at),
        evaluated_at=at + timedelta(seconds=5),
    )


def test_medium_supportive_regime_and_structural_room_pass():
    row = _build()["contexts"][0]
    assert row["compatible"] is True
    assert row["compatibility_status"] == "LANE_REGIME_ROOM_COMPATIBLE"
    assert row["regime_compatibility"]["state"] == "SUPPORTIVE"
    assert row["remaining_move"]["usable"] is True
    assert row["remaining_move"]["nearest_structural_room_pct"] == 8.0
    assert row["remaining_move"]["reward_risk_to_nearest"] == 4.0


def test_medium_risk_off_without_exceptional_strength_waits():
    market = _market(
        btc_state="WEAK",
        usdt_15m="UP",
        usdt_1h="UP",
        usdt_transition="CONFIRMED_UP",
        resilience_class="RELATIVE_OUTPERFORMER",
        resilience_confirmation="TACTICAL_5M_15M",
        resilience_score=65.0,
    )
    row = _build(market=market)["contexts"][0]
    assert row["compatible"] is False
    assert row["compatibility_status"] == "WAIT_REGIME"
    assert row["regime_compatibility"]["state"] == "RISK_OFF_WAIT_MEDIUM"


def test_medium_risk_off_exceptional_independent_strength_can_pass_with_caution():
    market = _market(
        btc_state="WEAK",
        usdt_15m="UP",
        usdt_1h="UP",
        usdt_transition="CONFIRMED_UP",
        resilience_class="COUNTER_MARKET_LEADER",
        resilience_confirmation="CONFIRMED_WITH_1H",
        resilience_score=96.0,
        rs1=3.0,
        rs4=6.0,
        slope15=0.4,
        slope1=0.5,
    )
    row = _build(market=market)["contexts"][0]
    assert row["compatible"] is True
    assert row["regime_compatibility"]["state"] == "RISK_OFF_EXCEPTIONAL_MEDIUM"
    assert row["regime_compatibility"]["exceptional_independent_strength"]["passed"] is True


def test_swing_standard_long_fails_closed_in_risk_off_even_if_coin_is_strong():
    timing = _timing(lane="SWING")
    evidence = _evidence(lane="SWING")
    qualification = _qualification(lane="SWING", ltf_resistance=110.0)
    market = _market(
        btc_state="STRESS",
        usdt_15m="UP",
        usdt_1h="UP",
        usdt_transition="CONFIRMED_UP",
        resilience_class="COUNTER_MARKET_LEADER",
        resilience_confirmation="CONFIRMED_WITH_1H",
        resilience_score=100.0,
        rs1=5.0,
        rs4=8.0,
    )
    row = _build(
        timing=timing,
        evidence=evidence,
        qualification=qualification,
        market=market,
    )["contexts"][0]
    assert row["compatible"] is False
    assert row["compatibility_status"] == "WAIT_REGIME"
    assert row["regime_compatibility"]["state"] == "RISK_OFF_FAIL_CLOSED_SWING"
    assert "REVERSAL_TRANSITION_REQUIRES_NEW_CONFIRMATION" in row["reason_codes"]


def test_mixed_market_is_selective_not_automatic_reject():
    market = _market(
        btc_state="WEAK",
        usdt_15m="DOWN",
        usdt_1h="DOWN",
        usdt_transition="CONFIRMED_DOWN",
    )
    row = _build(market=market)["contexts"][0]
    assert row["compatible"] is True
    assert row["regime_compatibility"]["state"] == "MIXED_CAUTION"


def test_medium_objective_20pct_is_calibration_not_fixed_room_gate():
    qualification = _qualification(ltf_resistance=109.0, risk=2.0)
    evidence = _evidence(one_h=110.0, four_h=114.0)
    market = _market(from_4h_high=-12.0)
    row = _build(
        qualification=qualification,
        evidence=evidence,
        market=market,
    )["contexts"][0]
    remaining = row["remaining_move"]
    assert row["compatible"] is True
    assert remaining["usable"] is True
    assert remaining["furthest_confirmed_room_pct"] < 20.0
    assert remaining["objective_alignment"] == "BELOW_OBJECTIVE_BAND_BUT_NOT_HARD_REJECT"
    assert remaining["calibration_is_hard_gate"] is False
    assert remaining["hard_threshold_20_or_50_used"] is False


def test_swing_objective_50pct_is_not_crude_hard_gate():
    timing = _timing(lane="SWING")
    qualification = _qualification(lane="SWING", ltf_resistance=110.0, risk=2.0)
    evidence = _evidence(lane="SWING", four_h=112.0, one_d=124.0)
    market = _market(from_4h_high=-12.0)
    row = _build(
        timing=timing,
        qualification=qualification,
        evidence=evidence,
        market=market,
    )["contexts"][0]
    remaining = row["remaining_move"]
    assert row["compatible"] is True
    assert remaining["furthest_confirmed_room_pct"] < 50.0
    assert remaining["room_state"] == "USABLE_BELOW_OBJECTIVE_CALIBRATION"
    assert remaining["objective_alignment"] == "BELOW_OBJECTIVE_BAND_BUT_NOT_HARD_REJECT"


def test_room_below_4pct_waits_even_if_lane_objective_is_not_hard_gate():
    qualification = _qualification(ltf_resistance=103.0, risk=1.0)
    evidence = _evidence(one_h=103.5, four_h=120.0)
    market = _market(from_4h_high=-20.0)
    row = _build(
        qualification=qualification,
        evidence=evidence,
        market=market,
    )["contexts"][0]
    assert row["compatible"] is False
    assert row["compatibility_status"] == "WAIT_REMAINING_MOVE"
    assert row["remaining_move"]["room_state"] == "NO_USABLE_ROOM"


def test_room_must_also_clear_2r_to_first_obstacle():
    qualification = _qualification(ltf_resistance=105.0, risk=3.0)
    evidence = _evidence(one_h=108.0, four_h=130.0)
    market = _market(from_4h_high=-20.0)
    row = _build(
        qualification=qualification,
        evidence=evidence,
        market=market,
    )["contexts"][0]
    assert row["compatible"] is False
    assert row["remaining_move"]["nearest_structural_room_pct"] == 5.0
    assert row["remaining_move"]["reward_risk_to_nearest"] < 2.0
    assert row["remaining_move"]["room_state"] == "NO_USABLE_RR_TO_FIRST_OBSTACLE"


def test_current_price_4h_high_proxy_is_not_derived_from_stale_entry_price():
    qualification = _qualification(entry=95.0, ltf_resistance=110.0, risk=2.0)
    evidence = _evidence(one_h=112.0, four_h=130.0)
    market = _market(from_4h_high=-10.0, latest_price=100.0)
    row = _build(
        qualification=qualification,
        evidence=evidence,
        market=market,
    )["contexts"][0]
    proxy = [
        level for level in row["remaining_move"]["levels"]
        if level["source"] == "PHASE2_CAUSAL_4H_HIGH_PROXY"
    ][0]
    assert round(proxy["price"], 6) == round(100.0 / 0.9, 6)


def test_s6_timing_wait_prevents_final_s7_compatibility():
    timing = _timing(ready=False, status="WAIT_15M_ACCEPTANCE")
    row = _build(timing=timing)["contexts"][0]
    assert row["compatible"] is False
    assert row["compatibility_status"] == "WAIT_ENTRY_TIMING"


def test_exact_market_context_identity_is_fail_closed():
    timing = _timing()
    timing["market_context_id"] = "MC-NEW"
    row = _build(timing=timing)["contexts"][0]
    assert row["compatible"] is False
    assert row["compatibility_status"] == "WAIT_MARKET_CONTEXT"


def test_registry_declares_objective_bands_as_calibration_only():
    state = _build()
    assert state["lane_calibration"]["MEDIUM"]["capture_objective_pct"] == [20.0, 40.0]
    assert state["lane_calibration"]["SWING"]["capture_objective_pct"] == [50.0, 100.0]
    assert state["remaining_move_contract"]["hard_medium_20pct_gate"] is False
    assert state["remaining_move_contract"]["hard_swing_50pct_gate"] is False
    assert state["ready_mutation"] is False
    assert state["paper_mutation"] is False
    assert state["live_order_change"] is False
