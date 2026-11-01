from __future__ import annotations

from copy import deepcopy

import pytest

from screener_v33.spot_v4.final_target_exit_plan_research_v1 import (
    EVIDENCE_MODEL,
    MODEL,
    UPSTREAM_MODEL,
    build_target_exit_registry,
    classify_target_exit_changes,
)


NOW = "2026-09-22T10:00:00Z"
QUALIFIED_AT = "2026-09-22T09:59:00Z"


def _row(**overrides):
    row = {
        "qualification_id": "FQ-1",
        "opportunity_id": "UO-1",
        "generation_id": "UG-1",
        "generation_seq": 1,
        "generation_source": "SONAR_ACTIONABLE_CANONICAL_BRIDGE",
        "sonar_request_id": "SGR-S5",
        "sonar_decision_id": "SD-S5",
        "fast_strength_episode_id": "FSI-S5",
        "sonar_action": "DIRECT_ENTRY",
        "sonar_decision_at": QUALIFIED_AT,
        "sonar_evaluated_at": QUALIFIED_AT,
        "symbol": "TESTUSDT",
        "side": "LONG",
        "lane": "FAST",
        "strategy_id": "MOMENTUM",
        "profile_id": "FAST_EXPLOSIVE",
        "evaluated_at": QUALIFIED_AT,
        "qualification_status": "QUALIFIED_RESEARCH_CANDIDATE",
        "qualification_pass": True,
        "candidate_entry_reference": 100.0,
        "candidate_invalidation": {
            "scope": "GENERATION",
            "anchor": {"price": 98.0, "timeframe": "5m"},
        },
        "generation_risk_pct": 2.0,
        "selected_structural_risk_pct": 2.0,
        "room_evidence": {"room_pct": 12.0, "room_source": "IDENTITY_EVIDENCE"},
        "entry_support_resistance_geometry": {
            "available": True, "causal_boundary_verified": True,
            "market_data_as_of": QUALIFIED_AT,
            "nearest_resistance": {
                "direction": "RESISTANCE", "state": "ACTIVE",
                "available_at": "2026-09-22T09:58:00Z",
                "bottom": 101.0, "base_price": 102.0, "top": 103.0,
                "timeframe": "15m", "zone_id": "fixture:resistance:1",
            },
        },
    }
    row.update(overrides)
    return row


def _state(row=None, *, evaluated_at=QUALIFIED_AT):
    return {
        "model": UPSTREAM_MODEL,
        "schema_version": "1.0.0",
        "evaluated_at": evaluated_at,
        "contexts": [row or _row()],
    }


def _post_activation_prior():
    return {
        "activation_watermark": "2026-09-22T09:58:00Z",
        "pre_activation_qualified_keys": [],
        "contexts": [],
    }


def _build(row=None, **kwargs):
    prior = _post_activation_prior()
    return build_target_exit_registry(
        qualification_state=_state(row),
        tick_size_by_symbol={"TESTUSDT": 0.01},
        evaluated_at=NOW,
        prior_state=prior,
        **kwargs,
    )


def test_nonqualified_waits():
    state = _build(_row(qualification_status="WAIT_ROOM", qualification_pass=False))
    item = state["contexts"][0]
    assert item["target_exit_status"] == "WAIT_FINAL_QUALIFICATION"
    assert item["target_exit_complete"] is False


def test_phase7_freezes_existing_qualified_on_initial_activation():
    state = build_target_exit_registry(
        qualification_state=_state(),
        tick_size_by_symbol={"TESTUSDT": 0.01},
        evaluated_at=NOW,
    )
    item = state["contexts"][0]
    assert state["pre_activation_qualified_keys"] == ["UO-1|UG-1"]
    assert item["target_exit_status"] == "OBSERVE_PRE_ACTIVATION_QUALIFIED_CANDIDATE"


def test_new_post_activation_qualified_can_build_plan():
    old_row = _row(
        opportunity_id="UO-OLD",
        generation_id="UG-OLD",
        symbol="OLDUSDT",
        evaluated_at="2026-09-22T09:57:00Z",
    )
    prior = build_target_exit_registry(
        qualification_state=_state(
            old_row,
            evaluated_at="2026-09-22T09:57:00Z",
        ),
        tick_size_by_symbol={"OLDUSDT": 0.01},
        evaluated_at="2026-09-22T09:58:00Z",
    )
    current = build_target_exit_registry(
        qualification_state=_state(),
        tick_size_by_symbol={"TESTUSDT": 0.01},
        evaluated_at=NOW,
        prior_state=prior,
    )
    item = current["contexts"][0]
    assert item["target_exit_status"] == "TARGET_EXIT_PLAN_RESEARCH_CANDIDATE"


def test_phase7_unpromoted_strategy_profile_null_do_not_block_target_exit_plan():
    state = _build(_row(strategy_id=None, profile_id=None))
    item = state["contexts"][0]

    assert item["target_exit_status"] == "TARGET_EXIT_PLAN_RESEARCH_CANDIDATE"
    assert item["target_exit_complete"] is True
    assert item["strategy_id"] is None
    assert item["profile_id"] is None
    assert item["target_plan"]["target_count"] == 2
    assert item["exit_plan"]["exit_policy_id"] == "STANDARD_60_20_20_REFERENCE_V1"
    assert item["target_plan"]["structural_target_evidence_used"] is True


def test_tp1_is_first_net_valid_causal_line_without_four_percent_floor():
    state = _build()
    item = state["contexts"][0]
    tp1 = item["target_plan"]["targets"][0]
    assert item["target_plan"]["minimum_tp1_pct"] is None
    assert tp1["price"] == pytest.approx(102.0)
    assert tp1["rr"] == pytest.approx(1.0)
    assert tp1["kind"] == "STRUCTURAL"


def test_tp1_records_skipped_structural_line_and_net_fee_economics():
    state = _build()
    plan = state["contexts"][0]["target_plan"]
    assert plan["minimum_net_tp1_return_pct"] == pytest.approx(1.0)
    assert plan["market_buy_fee_rate"] == pytest.approx(0.001)
    assert plan["market_sell_fee_rate"] == pytest.approx(0.001)
    assert plan["structural_line_count"] == 3
    assert plan["skipped_pre_tp1_count"] == 1
    skipped = plan["skipped_pre_tp1_structural_lines"][0]
    assert skipped["price"] == pytest.approx(101.0)
    assert skipped["net_return_pct"] == pytest.approx(0.799)
    assert skipped["skip_reason"] == "NET_TP1_BELOW_MINIMUM"
    assert plan["targets"][0]["price"] == pytest.approx(102.0)
    assert plan["targets"][0]["structural_line_rank"] == 2
    assert plan["targets"][0]["net_return_pct"] == pytest.approx(1.798)
    assert plan["targets"][0]["economic_selection"] == "TP1_FIRST_NET_VALID_STRUCTURAL_LINE"


def test_all_causal_structural_lines_below_net_one_percent_wait():
    row = _row(
        candidate_entry_reference=1.0,
        candidate_invalidation={"scope": "GENERATION", "anchor": {"price": 0.98}},
        generation_risk_pct=2.0,
        selected_structural_risk_pct=2.0,
        entry_support_resistance_geometry={
            "available": True,
            "causal_boundary_verified": True,
            "market_data_as_of": QUALIFIED_AT,
            "nearest_resistance": {
                "direction": "RESISTANCE",
                "state": "ACTIVE",
                "available_at": "2026-09-22T09:58:00Z",
                "bottom": 1.005,
                "base_price": 1.008,
                "top": 1.01,
                "timeframe": "15m",
                "zone_id": "fixture:too-close",
            },
        },
    )
    item = _build(row)["contexts"][0]
    assert item["target_exit_status"] == "WAIT_TARGET_ECONOMICS"
    assert item["reason_codes"] == [
        "NO_CAUSAL_STRUCTURAL_LINE_MEETS_MINIMUM_NET_TP1_RETURN"
    ]
    assert item["target_economics"]["structural_line_count"] == 1
    assert item["target_economics"]["skipped_pre_tp1_count"] == 1


def test_tick_floor_cannot_demote_selected_tp1_below_net_floor():
    row = _row(
        candidate_entry_reference=1.0,
        candidate_invalidation={"scope": "GENERATION", "anchor": {"price": 0.98}},
        generation_risk_pct=2.0,
        selected_structural_risk_pct=2.0,
        entry_support_resistance_geometry={
            "available": True,
            "causal_boundary_verified": True,
            "market_data_as_of": QUALIFIED_AT,
            "nearest_resistance": {
                "direction": "RESISTANCE",
                "state": "ACTIVE",
                "available_at": "2026-09-22T09:58:00Z",
                "bottom": 1.019,
                "base_price": 1.025,
                "top": 1.041,
                "timeframe": "15m",
                "zone_id": "fixture:tick-economic",
            },
        },
    )
    plan = _build(row)["contexts"][0]["target_plan"]
    assert [x["price"] for x in plan["targets"]] == pytest.approx([1.02, 1.04])
    assert plan["skipped_pre_tp1_structural_lines"][0]["price"] == pytest.approx(1.01)
    assert plan["targets"][0]["net_return_pct"] >= 1.0


def test_tp1_follows_same_causal_line_even_if_risk_is_larger():
    row = _row(
        candidate_invalidation={"scope": "GENERATION", "anchor": {"price": 97.0}},
        generation_risk_pct=3.0,
        selected_structural_risk_pct=3.0,
        room_evidence={"room_pct": 10.0},
    )
    state = _build(row)
    plan = state["contexts"][0]["target_plan"]
    assert plan["minimum_tp1_pct"] is None
    assert plan["targets"][0]["price"] == pytest.approx(102.0)


def test_room_annotation_below_two_r_does_not_block_target():
    row = _row(
        candidate_invalidation={"scope": "GENERATION", "anchor": {"price": 97.0}},
        generation_risk_pct=3.0,
        selected_structural_risk_pct=3.0,
        room_evidence={"room_pct": 5.5},
    )
    state = _build(row)
    assert state["contexts"][0]["target_exit_status"] == "TARGET_EXIT_PLAN_RESEARCH_CANDIDATE"
    assert state["contexts"][0]["target_plan"]["room_used_for_decision"] is False
    assert state["contexts"][0]["target_plan"]["minimum_tp1_pct"] is None
    assert "ROOM_BELOW_MINIMUM_TP1_DISTANCE" not in state["contexts"][0]["reason_codes"]


def test_tp1_floors_real_observed_line_to_binance_tick():
    row = _row(
        candidate_entry_reference=1.0,
        candidate_invalidation={"scope": "GENERATION", "anchor": {"price": 0.98}},
        generation_risk_pct=2.0,
        selected_structural_risk_pct=2.0,
        room_evidence={"room_pct": 10.0},
        entry_support_resistance_geometry={
            "available": True, "causal_boundary_verified": True,
            "market_data_as_of": QUALIFIED_AT,
            "nearest_resistance": {
                "direction": "RESISTANCE", "state": "ACTIVE",
                "available_at": "2026-09-22T09:58:00Z",
                "bottom": 1.052, "base_price": 1.063, "top": 1.086,
            },
        },
    )
    state = build_target_exit_registry(
        qualification_state=_state(row),
        tick_size_by_symbol={"TESTUSDT": 0.03},
        evaluated_at=NOW,
        prior_state=_post_activation_prior(),
    )
    tp1 = state["contexts"][0]["target_plan"]["targets"][0]
    assert tp1["price"] == pytest.approx(1.05)
    assert tp1["return_pct"] == pytest.approx(5.0)


def test_missing_tick_size_fail_closed():
    state = build_target_exit_registry(
        qualification_state=_state(),
        tick_size_by_symbol={},
        evaluated_at=NOW,
        prior_state=_post_activation_prior(),
    )
    assert state["contexts"][0]["target_exit_status"] == "WAIT_TARGET_EXECUTABILITY_METADATA"


def test_research_structural_targets_are_annotation_only():
    evidence = {
        "model": EVIDENCE_MODEL,
        "contexts": [{
            "opportunity_id": "UO-1",
            "generation_id": "UG-1",
            "causal_identity_verified": True,
            "evidence_as_of": "2026-09-22T09:59:30Z",
            "structural_targets": [
                {"price": 108.37, "source": "15M_RESISTANCE", "timeframe": "15m"},
                {"price": 115.91, "source": "1H_RESISTANCE", "timeframe": "1h"},
                {"price": 130.00, "source": "4H_RESISTANCE", "timeframe": "4h"},
            ],
        }],
    }
    control = _build()
    state = _build(target_exit_evidence_state=evidence)
    plan = state["contexts"][0]["target_plan"]
    control_plan = control["contexts"][0]["target_plan"]
    assert plan["target_count"] == 2
    assert control_plan["target_count"] == 2
    assert plan["max_targets_for_lane"] is None
    assert [x["price"] for x in plan["targets"]] == pytest.approx(
        [102.0, 103.0]
    )
    assert plan["structural_target_evidence_used"] is True
    assert plan["default_lane_ladder_used"] is False


def test_research_structural_target_spacing_does_not_change_plan():
    evidence = {
        "model": EVIDENCE_MODEL,
        "contexts": [{
            "opportunity_id": "UO-1",
            "generation_id": "UG-1",
            "causal_identity_verified": True,
            "evidence_as_of": "2026-09-22T09:59:30Z",
            "structural_targets": [
                {"price": 104.50, "source": "TOO_CLOSE"},
                {"price": 108.379, "source": "VALID"},
            ],
        }],
    }
    control = build_target_exit_registry(
        qualification_state=_state(),
        tick_size_by_symbol={"TESTUSDT": 0.05},
        evaluated_at=NOW,
        prior_state=_post_activation_prior(),
    )
    state = build_target_exit_registry(
        qualification_state=_state(),
        tick_size_by_symbol={"TESTUSDT": 0.05},
        target_exit_evidence_state=evidence,
        evaluated_at=NOW,
        prior_state=_post_activation_prior(),
    )
    prices = [x["price"] for x in state["contexts"][0]["target_plan"]["targets"]]
    control_prices = [x["price"] for x in control["contexts"][0]["target_plan"]["targets"]]
    assert prices == pytest.approx(control_prices)
    assert state["contexts"][0]["target_plan"]["structural_target_evidence_used"] is True


def test_default_exit_policy_is_60_tp1_20_tp2_20_runner():
    state = _build()
    plan = state["contexts"][0]["exit_plan"]
    assert plan["exit_policy_id"] == "STANDARD_60_20_20_REFERENCE_V1"
    assert plan["allocations"] == [
        {"target_level": 1, "fraction": 0.60},
        {"target_level": 2, "fraction": 0.20},
    ]
    assert plan["target_allocation_sum"] == pytest.approx(0.80)
    assert plan["runner_fraction"] == pytest.approx(0.20)
    assert plan["allocation_sum"] == pytest.approx(1.0)
    assert plan["runner_allowed"] is True
    assert plan["runner_activation_after_target_level"] == 2
    assert plan["runner_exit_policy_id"] == "FRESH_STRUCTURE_RATCHET_MAX_HOLD_V2"
    assert plan["runner_structure_timeframe"] == "5m"
    assert plan["runner_higher_timeframe_guard"] is None
    assert plan["runner_invalidation_floor_target_level"] == 2
    assert plan["runner_invalidation_fresh_after_activation"] is True
    assert plan["runner_invalidation_ratchet"] == "NON_DECREASING_LONG"
    assert plan["runner_close_confirmation"] == "CLOSED_RUNNER_TIMEFRAME_BAR"
    assert plan["runner_max_hold_mode"] == "ELAPSED"
    assert plan["runner_max_hold_seconds"] == 4 * 60 * 60
    assert plan["runner_timezone"] == "Asia/Jakarta"
    assert plan["trailing_allowed"] is False
    assert plan["break_even_auto_move_allowed"] is False
    assert plan["stop_management_policy_id"] == "RUNNER_FRESH_STRUCTURE_RATCHET_V2"


def test_unsupported_major_mover_router_cannot_enable_runner():
    evidence = {
        "model": EVIDENCE_MODEL,
        "contexts": [{
            "opportunity_id": "UO-1",
            "generation_id": "UG-1",
            "causal_identity_verified": True,
            "evidence_as_of": "2026-09-22T09:59:30Z",
            "exit_policy_id": "MAJOR_MOVER_1H_STRUCTURAL_RUNNER",
        }],
    }
    state = _build(target_exit_evidence_state=evidence)
    plan = state["contexts"][0]["exit_plan"]
    assert plan["exit_policy_id"] == "STANDARD_60_20_20_REFERENCE_V1"
    assert plan["runner_allowed"] is True
    assert plan["runner_fraction"] == pytest.approx(0.20)


def test_research_partial_policy_cannot_change_exit_plan():
    evidence = {
        "model": EVIDENCE_MODEL,
        "contexts": [{
            "opportunity_id": "UO-1",
            "generation_id": "UG-1",
            "causal_identity_verified": True,
            "evidence_as_of": "2026-09-22T09:59:30Z",
            "structural_targets": [{"price": 110.0, "source": "15M_RESISTANCE"}],
            "exit_policy_id": "PARTIAL_NO_RUNNER_V1",
        }],
    }
    state = _build(target_exit_evidence_state=evidence)
    exit_plan = state["contexts"][0]["exit_plan"]
    assert exit_plan["exit_policy_id"] == "STANDARD_60_20_20_REFERENCE_V1"
    assert exit_plan["allocation_sum"] == pytest.approx(1.0)
    assert exit_plan["runner_allowed"] is True
    assert exit_plan["runner_fraction"] == pytest.approx(0.20)


def test_stale_or_mismatched_evidence_is_ignored_not_symbol_joined():
    evidence = {
        "model": EVIDENCE_MODEL,
        "contexts": [{
            "opportunity_id": "UO-1",
            "generation_id": "UG-WRONG",
            "causal_identity_verified": True,
            "evidence_as_of": "2026-09-22T09:59:30Z",
            "structural_targets": [{"price": 120.0}],
            "exit_policy_id": "STANDARD_60_20_20_REFERENCE_V1",
        }],
    }
    control = _build()
    state = _build(target_exit_evidence_state=evidence)
    item = state["contexts"][0]
    control_item = control["contexts"][0]
    assert item["target_plan"]["target_count"] == control_item["target_plan"]["target_count"]
    assert [x["price"] for x in item["target_plan"]["targets"]] == pytest.approx(
        [x["price"] for x in control_item["target_plan"]["targets"]]
    )
    assert item["exit_plan"]["exit_policy_id"] == "STANDARD_60_20_20_REFERENCE_V1"
    assert item["exit_plan"]["runner_fraction"] == pytest.approx(0.20)
    assert item["symbol_only_join"] is False


def test_standard_exit_policy_fails_closed_without_real_tp2():
    row = _row(
        candidate_entry_reference=100.0,
        candidate_invalidation={"scope": "GENERATION", "anchor": {"price": 98.0}},
        generation_risk_pct=2.0,
        selected_structural_risk_pct=2.0,
        entry_support_resistance_geometry={
            "available": True,
            "causal_boundary_verified": True,
            "market_data_as_of": QUALIFIED_AT,
            "nearest_resistance": {
                "direction": "RESISTANCE",
                "state": "ACTIVE",
                "available_at": "2026-09-22T09:58:00Z",
                "bottom": 102.0,
                "base_price": 102.0,
                "top": 102.0,
                "timeframe": "15m",
                "zone_id": "fixture:one-line-only",
            },
        },
    )
    item = _build(row)["contexts"][0]
    assert item["target_exit_status"] == "WAIT_EXIT_POLICY"
    assert item["reason_codes"] == ["STANDARD_60_20_RUNNER20_REQUIRES_TP2"]


def test_no_spurious_events_on_identical_state():
    current = _build()
    assert classify_target_exit_changes(current, current) == []


def test_initialized_and_state_changed_events_are_non_executing():
    first = _build()
    events = classify_target_exit_changes(None, first)
    assert len(events) == 1
    assert events[0]["event_type"] == "FINAL_TARGET_EXIT_INITIALIZED"
    assert events[0]["execution_effect"] == "NONE"

    changed = deepcopy(first)
    changed["contexts"][0]["target_exit_status"] = "WAIT_TARGET_GEOMETRY"
    events2 = classify_target_exit_changes(first, changed)
    assert len(events2) == 1
    assert events2[0]["event_type"] == "FINAL_TARGET_EXIT_STATE_CHANGED"


def test_all_mutation_guards_remain_false():
    state = _build()
    for key in (
        "opportunity_mutation",
        "market_context_mutation",
        "strategy_mutation",
        "entry_mutation",
        "invalidation_mutation",
        "target_mutation",
        "ready_mutation",
        "paper_mutation",
        "telegram_mutation",
        "be_mutation",
        "live_order_change",
    ):
        assert state[key] is False
    assert state["decision_authority"] == "RESEARCH_ONLY"
    assert state["execution_effect"] == "NONE"
    assert state["shadow_only"] is True


def test_upstream_model_mismatch_fails_closed():
    bad = _state()
    bad["model"] = "WRONG"
    with pytest.raises(ValueError, match="PHASE7_QUALIFICATION_MODEL_MISMATCH"):
        build_target_exit_registry(
            qualification_state=bad,
            tick_size_by_symbol={"TESTUSDT": 0.01},
            evaluated_at=NOW,
        )

def test_s5_phase7_preserves_sonar_generation_lineage_without_authority():
    item = _build()["contexts"][0]
    assert item["target_exit_status"] == "TARGET_EXIT_PLAN_RESEARCH_CANDIDATE"
    assert item["generation_source"] == "SONAR_ACTIONABLE_CANONICAL_BRIDGE"
    assert item["sonar_request_id"] == "SGR-S5"
    assert item["sonar_decision_id"] == "SD-S5"
    assert item["fast_strength_episode_id"] == "FSI-S5"
    assert item["sonar_lineage_decision_authority"] == "NONE"
    assert item["sonar_lineage_used_for_target_exit"] is False



def test_runner_lane_policy_contracts_are_exact():
    from screener_v33.spot_v4.final_target_exit_plan_research_v1 import _exit_policy

    fast = _exit_policy(None, target_count=3, lane="FAST")
    medium = _exit_policy(None, target_count=3, lane="MEDIUM")
    swing = _exit_policy(None, target_count=3, lane="SWING")

    assert (fast["runner_structure_timeframe"], fast["runner_max_hold_seconds"]) == ("5m", 14400)
    assert fast["runner_higher_timeframe_guard"] is None

    assert medium["runner_structure_timeframe"] == "1h"
    assert medium["runner_max_hold_mode"] == "SAME_WIB_DAY"
    assert medium["runner_max_hold_seconds"] is None
    assert medium["runner_higher_timeframe_guard"] is None

    assert swing["runner_structure_timeframe"] == "4h"
    assert swing["runner_higher_timeframe_guard"] == "1d"
    assert swing["runner_max_hold_seconds"] == 30 * 24 * 60 * 60

    for plan in (fast, medium, swing):
        assert plan["runner_invalidation_floor_target_level"] == 2
        assert plan["runner_invalidation_fresh_after_activation"] is True
        assert plan["runner_invalidation_ratchet"] == "NON_DECREASING_LONG"
        assert plan["runner_exit_policy_id"] == "FRESH_STRUCTURE_RATCHET_MAX_HOLD_V2"


def _hybrid_fixture():
    return {"swing": {
      "source_model": "M10_CONFIRMED_SMC_SWING", "timeframe": "15m",
      "bos_confirmed": True, "causal_boundary_verified": True,
      "closed_15m_candle_count": 300, "low": 0.1, "high": 0.12,
      "low_at": "2026-10-28T00:00:00Z", "high_at": "2026-10-29T00:00:00Z",
      "bos_at": "2026-10-30T00:00:00Z",
      "market_data_as_of": "2026-10-31T06:59:59Z"}}


def test_hybrid_recovery_fib_preview_is_independent_and_non_authoritative():
    from datetime import datetime, UTC
    from screener_v33.spot_v4.final_target_exit_plan_research_v1 import _hybrid_target_preview
    a = _hybrid_target_preview(
      entry=0.112, invalid=0.107, tick_size=0.00001,
      evaluated_at=datetime(2026, 10, 31, 7, tzinfo=UTC),
      structural_lines=[{"price": 0.12, "kind": "STRUCTURAL",
        "zone_id": "A", "known_at": "2026-10-29T00:00:00Z"},
        {"price": 0.1205, "kind": "STRUCTURAL",
        "zone_id": "A", "known_at": "2026-10-29T00:00:00Z"}],
      packet=_hybrid_fixture())
    assert a["status"] == "SHADOW_CANDIDATE"
    assert 0.382 <= a["fib_position_ratio"] < 0.618
    assert a["targets"][0]["fib_ratio"] == pytest.approx(0.786)
    assert a["targets"][1]["price"] >= a["targets"][0]["price"] * 1.01 - 1e-12
    assert a["production_target_mutation"] is False


def test_hybrid_shadow_rejects_future_bos_and_incomplete_history():
    from datetime import datetime, UTC
    from screener_v33.spot_v4.final_target_exit_plan_research_v1 import _hybrid_target_preview
    p=_hybrid_fixture()
    kw=dict(entry=0.112, invalid=0.107, tick_size=0.00001,
      evaluated_at=datetime(2026,10,31,7,tzinfo=UTC),structural_lines=[])
    p["swing"]["bos_at"]="2026-11-02T00:00:00Z"
    assert _hybrid_target_preview(**kw,packet=p)["reason"]=="FIB_ANCHOR_CHRONOLOGY_INVALID"
    p["swing"]["bos_at"]="2026-10-30T00:00:00Z"
    p["swing"]["closed_15m_candle_count"]=299
    assert _hybrid_target_preview(**kw,packet=p)["reason"]=="M10_SWING_UNVERIFIED"


def test_hybrid_shadow_cannot_jump_mature_htf_resistance_to_make_tp2():
    from datetime import datetime, UTC
    from screener_v33.spot_v4.final_target_exit_plan_research_v1 import _hybrid_target_preview
    p=_hybrid_fixture()
    p["resistance_zones"]=[{"direction":"RESISTANCE","state":"ACTIVE",
        "maturity_pass":True,"zone_id":"4H-A","timeframe":"4h",
        "bottom":0.114,"base_price":0.115,
        "available_at":"2026-10-30T00:00:00Z"}]
    got=_hybrid_target_preview(entry=0.112,invalid=0.107,tick_size=0.00001,
      evaluated_at=datetime(2026,10,31,7,tzinfo=UTC),
      structural_lines=[],packet=p)
    assert got["status"]=="UNAVAILABLE"
    assert got["reason"]=="NO_INDEPENDENT_TP2"
    assert got["tp1_preview"]["price"]==pytest.approx(0.114)


def test_hybrid_research_annotation_does_not_change_m20_plan():
    ref=_build()["contexts"][0]
    p=_hybrid_fixture()
    p["swing"].update(low_at="2026-09-19T00:00:00Z",
       high_at="2026-09-20T00:00:00Z",
       bos_at="2026-09-21T00:00:00Z",
       market_data_as_of=QUALIFIED_AT)
    p.update(model="SPOT_V4_M10_FIB15M_SHADOW_EVIDENCE_V1",
       status="AVAILABLE", opportunity_id="UO-1", generation_id="UG-1",
       symbol="TESTUSDT", market_context_id=None,market_data_as_of=QUALIFIED_AT)
    evidence={"model":EVIDENCE_MODEL,"contexts":[{
       "opportunity_id":"UO-1","generation_id":"UG-1",
       "causal_identity_verified":True,"evidence_as_of":QUALIFIED_AT,
       "fib15m_shadow":p}]}
    test=_build(target_exit_evidence_state=evidence)["contexts"][0]
    assert test["target_plan"]==ref["target_plan"]
    assert test["exit_plan"]==ref["exit_plan"]
    assert test["target_exit_status"]==ref["target_exit_status"]
    assert test["research_annotations"]["hybrid_target_preview"]["decision_authority"]=="NONE"
    assert test["ready_mutation"] is False



def test_fib_m20_shadows_fail_closed_on_identity_and_future_cutoff():
    baseline=_build()["contexts"][0]
    p=_hybrid_fixture()
    p["swing"].update(low_at="2026-09-19T00:00:00Z",
       high_at="2026-09-20T00:00:00Z",bos_at="2026-09-21T00:00:00Z",
       market_data_as_of=QUALIFIED_AT)
    p.update(model="SPOT_V4_M10_FIB15M_SHADOW_EVIDENCE_V1",
       status="AVAILABLE",opportunity_id="UO-1",generation_id="UG-WRONG",
       symbol="TESTUSDT",market_context_id=None,market_data_as_of=QUALIFIED_AT)
    e={"model":EVIDENCE_MODEL,"contexts":[{
       "opportunity_id":"UO-1","generation_id":"UG-1",
       "causal_identity_verified":True,"evidence_as_of":QUALIFIED_AT,
       "fib15m_shadow":p}]}
    fail=_build(target_exit_evidence_state=e)["contexts"][0]
    assert fail["target_plan"] == baseline["target_plan"]
    assert "hybrid_target_preview" not in fail["research_annotations"]
    p["generation_id"]="UG-1"
    p["market_data_as_of"]="2026-09-22T10:00:01Z"
    assert "hybrid_target_preview" not in _build(target_exit_evidence_state=e)["contexts"][0]["research_annotations"]



def test_m20_hybrid_keeps_5m_snr_known_after_closed_15m_before_m20():
    from datetime import datetime, UTC
    from screener_v33.spot_v4.final_target_exit_plan_research_v1 import _hybrid_target_preview
    p=_hybrid_fixture()
    a=_hybrid_target_preview(entry=.112,invalid=.107,tick_size=.00001,
      evaluated_at=datetime(2026,10,31,7,3,tzinfo=UTC),
      structural_lines=[{"price":.1135,"kind":"STRUCTURAL",
         "zone_id":"FRESH-5M","known_at":"2026-10-31T07:01:00Z"}],
      packet=p)
    assert a["status"]=="SHADOW_CANDIDATE"
    assert a["targets"][0]["kind"]=="STRUCTURAL"
    assert a["targets"][0]["zone_id"]=="FRESH-5M"
    assert a["targets"][0]["price"]==pytest.approx(.1135)
    assert a["targets"][1]["price"]>.114


def test_m20_hybrid_rejects_entry_inside_mature_active_resistance_shadow_only():
    from datetime import datetime, UTC
    from screener_v33.spot_v4.final_target_exit_plan_research_v1 import _hybrid_target_preview
    p=_hybrid_fixture()
    p["resistance_zones"]=[{"direction":"RESISTANCE","state":"ACTIVE",
      "maturity_pass":True,"zone_id":"SUPPLY-4H","timeframe":"4h",
      "bottom":.1119,"base_price":.1123,"top":.1135,
      "available_at":"2026-10-30T00:00:00Z"}]
    a=_hybrid_target_preview(entry=.112,invalid=.107,tick_size=.00001,
       evaluated_at=datetime(2026,10,31,7,3,tzinfo=UTC),
       structural_lines=[],packet=p)
    assert a["status"]=="UNAVAILABLE"
    assert a["reason"]=="ENTRY_INSIDE_MATURE_HTF_RESISTANCE"
    assert a["decision_authority"]=="NONE"



def test_m20_hybrid_annotates_structural_structural_as_preserve_original():
    from datetime import datetime, UTC
    from screener_v33.spot_v4.final_target_exit_plan_research_v1 import _hybrid_target_preview
    r=_hybrid_target_preview(
      entry=.119,invalid=.117,tick_size=.00001,
      evaluated_at=datetime(2026,10,31,7,3,tzinfo=UTC),
      structural_lines=[
        {"price":.122,"kind":"STRUCTURAL","zone_id":"original-zone-a",
         "known_at":"2026-10-30T07:00:00Z"},
        {"price":.124,"kind":"STRUCTURAL","zone_id":"original-zone-b",
         "known_at":"2026-10-30T07:00:00Z"}],
      packet=_hybrid_fixture())
    assert r["status"]=="SHADOW_CANDIDATE"
    assert all(t["kind"]=="STRUCTURAL" for t in r["targets"])
    assert r["research_comparison_policy"]=="PRESERVE_CANONICAL_STRUCTURAL_PATH"
    assert r["shadow_switch_research_candidate"] is False
    assert r["production_target_mutation"] is False


def test_m20_hybrid_fib_augmented_comparison_stays_shadow_only():
    from datetime import datetime, UTC
    from screener_v33.spot_v4.final_target_exit_plan_research_v1 import _hybrid_target_preview
    r=_hybrid_target_preview(
      entry=.112,invalid=.107,tick_size=.00001,
      evaluated_at=datetime(2026,10,31,7,3,tzinfo=UTC),
      structural_lines=[
        {"price":.12,"kind":"STRUCTURAL","zone_id":"original-zone-a",
         "known_at":"2026-10-30T07:00:00Z"},
        {"price":.1205,"kind":"STRUCTURAL","zone_id":"original-zone-a",
         "known_at":"2026-10-30T07:00:00Z"}],
      packet=_hybrid_fixture())
    assert r["status"]=="SHADOW_CANDIDATE"
    assert r["research_comparison_policy"]=="COMPARE_FIB_ADDITIVE_WITH_STRUCTURAL_BASELINE"
    assert r["shadow_switch_research_candidate"] is True
    assert r["decision_authority"]=="NONE"
    assert r["execution_effect"]=="NONE"

