from __future__ import annotations

from copy import deepcopy

import pytest

from screener_v33.spot_v4.canonical_bs_plan_ready_v1 import (
    AUTHORITY_MODE,
    MODEL,
    build_canonical_plan_registry,
    classify_canonical_plan_changes,
)

NOW = "2026-09-22T11:00:00Z"


def _opportunity_state():
    return {
        "model": "SPOT_V4_UNIFIED_OPPORTUNITY_V1",
        "schema_version": "1.0.0",
        "evaluated_at": "2026-09-22T10:59:40Z",
        "opportunities": [{
            "opportunity_id": "UO-1",
            "symbol": "TESTUSDT",
            "side": "LONG",
            "first_seen_at": "2026-09-22T10:00:00Z",
            "source_class": "BOTH",
            "sources": ["PURE_BS", "FRESH_ROTATION"],
            "source_count": 2,
            "source_provenance": [{
                "source": "PURE_BS",
                "payload": {"peak_move_pct": 99.0},
            }],
        }],
    }


def _market_state():
    return {
        "model": "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
        "schema_version": "1.0.0",
        "observed_at": "2026-09-22T10:59:41Z",
        "contexts": [{
            "opportunity_id": "UO-1",
            "market_context_id": "MC-1",
            "symbol": "TESTUSDT",
            "context_complete": True,
            "causal_boundary_verified": True,
            "market_data_as_of": "2026-09-22T10:59:40Z",
            "observed_at": "2026-09-22T10:59:41Z",
            "macro_regime": "BTC_NEUTRAL_USDTD_FALLING",
            "btc": {"btc_stress_state": "NEUTRAL"},
            "usdt_d": {"usdt_d_context_complete": True},
            "relative_strength": {"relative_strength_1h_state": "OUTPERFORMING"},
            "coin_context": {"from_1h_high_pct": -5.0},
            "source_cutoffs": {"coin_closed_bar_cutoff_at": "2026-09-22T10:59:39Z"},
        }],
    }


def _qualification_state():
    return {
        "model": "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1",
        "schema_version": "1.0.0",
        "evaluated_at": "2026-09-22T10:59:50Z",
        "contexts": [{
            "qualification_id": "FQ-1",
            "opportunity_id": "UO-1",
            "generation_id": "UG-1",
            "generation_seq": 1,
            "entry_policy_id": "EP-1",
            "market_context_id": "MC-1",
            "symbol": "TESTUSDT",
            "side": "LONG",
            "lane": "FAST",
            "strategy_id": "MOMENTUM",
            "profile_id": "FAST_EXPLOSIVE",
            "qualification_status": "QUALIFIED_RESEARCH_CANDIDATE",
            "candidate_entry_reference": 100.0,
            "candidate_invalidation": {
                "scope": "GENERATION",
                "anchor": {"price": 98.0, "timeframe": "5m"},
            },
            "generation_risk_pct": 2.0,
            "anti_chase": {"state": "CLEAR"},
            "room_evidence": {"room_pct": 12.0},
            "risk_policy": {"generation_risk_pct": 2.0, "risk_max_pct": 3.0},
            "owner_conflict": {"state": None, "conflict": False},
            "liquidity": {"exchange_status": "TRADING", "bid_price": 99.9, "ask_price": 100.0},
            "reason_codes": ["PHASE5_ENTRYABLE", "MINIMUM_ROOM_MET"],
        }],
    }


def _target_state(status="TARGET_EXIT_PLAN_RESEARCH_CANDIDATE"):
    return {
        "model": "SPOT_V4_FINAL_TARGET_EXIT_PLAN_RESEARCH_V1",
        "schema_version": "1.0.0",
        "evaluated_at": "2026-09-22T10:59:55Z",
        "contexts": [{
            "target_exit_plan_id": "TE-1",
            "qualification_id": "FQ-1",
            "opportunity_id": "UO-1",
            "generation_id": "UG-1",
            "generation_seq": 1,
            "symbol": "TESTUSDT",
            "side": "LONG",
            "lane": "FAST",
            "strategy_id": "MOMENTUM",
            "profile_id": "FAST_EXPLOSIVE",
            "target_exit_status": status,
            "target_exit_complete": status == "TARGET_EXIT_PLAN_RESEARCH_CANDIDATE",
            "target_plan": {
                "entry_reference": 100.0,
                "structural_invalidation": 98.0,
                "risk_pct": 2.0,
                "minimum_tp1_pct": 4.0,
                "room_pct": 12.0,
                "tick_size": 0.01,
                "target_count": 3,
                "targets": [
                    {"level": 1, "price": 104.0, "return_pct": 4.0, "rr": 2.0},
                    {"level": 2, "price": 108.0, "return_pct": 8.0, "rr": 4.0},
                    {"level": 3, "price": 112.0, "return_pct": 12.0, "rr": 6.0},
                ],
            },
            "exit_plan": {
                "exit_policy_id": "STANDARD_60_20_20_REFERENCE_V1",
                "allocations": [
                    {"target_level": 1, "fraction": 0.6},
                    {"target_level": 2, "fraction": 0.2},
                    {"target_level": 3, "fraction": 0.2},
                ],
                "allocation_sum": 1.0,
                "runner_allowed": False,
                "trailing_allowed": False,
                "stop_management_policy_id": "STRUCTURAL_INVALIDATION_UNCHANGED_UNTIL_EXIT_V1",
            },
        }],
    }


def _prior_empty():
    return {
        "activation_watermark": "2026-09-22T10:58:00Z",
        "pre_activation_complete_keys": [],
        "contexts": [],
    }


def _build(*, target=None, qualification=None, market=None, opportunity=None, prior="default", now=NOW):
    return build_canonical_plan_registry(
        target_exit_state=target or _target_state(),
        qualification_state=qualification or _qualification_state(),
        market_context_state=market or _market_state(),
        opportunity_state=opportunity or _opportunity_state(),
        prior_state=_prior_empty() if prior == "default" else prior,
        evaluated_at=now,
    )


def test_complete_exact_generation_builds_pending_plan_not_ready():
    state = _build()
    row = state["contexts"][0]
    assert state["model"] == MODEL
    assert state["authority_mode"] == "CANONICAL_PENDING"
    assert row["plan_status"] == "CANONICAL_PLAN_CANDIDATE"
    assert row["plan_complete"] is True
    assert row["canonical_ready"] is False
    assert row["immutable"] is False
    assert row["ready_mutation"] is False
    assert row["plan"]["targets"][0]["price"] == pytest.approx(104.0)
    assert row["plan"]["exit_profile"] == "STANDARD_60_20_20_REFERENCE_V1"
    assert row["plan"]["entry_plan"]["entry_reference"] == pytest.approx(100.0)
    assert row["plan_hash"]
    assert row["signal_id"].startswith("BSP-")


def test_source_provenance_excludes_post_discovery_payload():
    plan = _build()["contexts"][0]["plan"]
    assert "peak_move_pct" not in repr(plan["source_provenance"])
    assert plan["source_provenance"]["sources"] == ["PURE_BS", "FRESH_ROTATION"]


def test_noncomplete_phase7_waits():
    row = _build(target=_target_state("WAIT_FINAL_QUALIFICATION"))["contexts"][0]
    assert row["plan_status"] == "WAIT_TARGET_EXIT_PLAN"
    assert row["plan_complete"] is False


def test_initial_activation_freezes_existing_complete_plan():
    state = build_canonical_plan_registry(
        target_exit_state=_target_state(),
        qualification_state=_qualification_state(),
        market_context_state=_market_state(),
        opportunity_state=_opportunity_state(),
        evaluated_at=NOW,
    )
    row = state["contexts"][0]
    assert state["pre_activation_complete_keys"] == ["UO-1|UG-1"]
    assert row["plan_status"] == "OBSERVE_PRE_ACTIVATION_COMPLETE_PLAN"


def test_requires_exact_qualification_identity():
    q = _qualification_state()
    q["contexts"][0]["generation_id"] = "UG-WRONG"
    row = _build(qualification=q)["contexts"][0]
    assert row["plan_status"] == "WAIT_PLAN_INTEGRITY"
    assert "EXACT_PHASE6_QUALIFICATION_MISSING" in row["reason_codes"]


def test_requires_market_context_id_parity():
    m = _market_state()
    m["contexts"][0]["market_context_id"] = "MC-WRONG"
    row = _build(market=m)["contexts"][0]
    assert row["plan_status"] == "WAIT_PLAN_INTEGRITY"
    assert "MARKET_CONTEXT_ID_MISMATCH" in row["reason_codes"]


def test_rejects_entry_geometry_mismatch():
    t = _target_state()
    t["contexts"][0]["target_plan"]["entry_reference"] = 101.0
    row = _build(target=t)["contexts"][0]
    assert row["plan_status"] == "WAIT_PLAN_INTEGRITY"
    assert "ENTRY_INVALIDATION_GEOMETRY_MISMATCH" in row["reason_codes"]


def test_rejects_bad_exit_allocation_sum():
    t = _target_state()
    t["contexts"][0]["exit_plan"]["allocation_sum"] = 0.8
    row = _build(target=t)["contexts"][0]
    assert row["plan_status"] == "WAIT_PLAN_INTEGRITY"
    assert "EXIT_ALLOCATION_SUM_INVALID" in row["reason_codes"]


def test_candidate_is_frozen_on_repeat_cycle():
    first = _build(now="2026-09-22T11:00:00Z")
    second_target = deepcopy(_target_state())
    second_target["evaluated_at"] = "2026-09-22T11:04:55Z"
    second = _build(
        target=second_target,
        prior=first,
        now="2026-09-22T11:05:00Z",
    )
    before = first["contexts"][0]
    after = second["contexts"][0]
    assert after["plan_hash"] == before["plan_hash"]
    assert after["decision_at"] == before["decision_at"]
    assert after["plan"] == before["plan"]
    assert classify_canonical_plan_changes(first, second) == []


def test_events_are_nonexecuting():
    current = _build()
    events = classify_canonical_plan_changes(None, current)
    assert len(events) == 1
    assert events[0]["event_type"] == "CANONICAL_PLAN_PENDING_INITIALIZED"
    assert events[0]["execution_effect"] == "NONE"
    assert events[0]["ready_mutation"] is False


def test_contract_tuple_is_complete():
    contracts = _build()["contexts"][0]["contract_versions"]
    required = {
        "universe_contract",
        "discovery_contract",
        "opportunity_contract",
        "market_context_contract",
        "lane_strategy_contract",
        "profile_contract",
        "entry_contract",
        "qualification_contract",
        "target_exit_contract",
        "ready_plan_contract",
    }
    assert required <= set(contracts)
    assert "CANONICAL_PENDING" in contracts["ready_plan_contract"]


def test_all_mutation_guards_remain_false():
    state = _build()
    assert state["authority_mode"] == AUTHORITY_MODE
    assert state["decision_authority"] == "NONE"
    assert state["execution_effect"] == "NONE"
    assert state["shadow_only"] is True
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


def test_upstream_staleness_fails_closed():
    t = _target_state()
    t["evaluated_at"] = "2026-09-22T10:00:00Z"
    with pytest.raises(ValueError, match="PHASE8_UPSTREAM_STALE"):
        _build(target=t)


def test_model_mismatch_fails_closed():
    t = _target_state()
    t["model"] = "WRONG"
    with pytest.raises(ValueError, match="PHASE8_TARGET_EXIT_MODEL_MISMATCH"):
        _build(target=t)


def test_incomplete_phase6_wait_row_without_generation_does_not_abort_registry():
    qualification = _qualification_state()
    qualification["contexts"].append({
        "qualification_id": "FQ-WAIT",
        "opportunity_id": "UO-WAIT",
        "generation_id": None,
        "symbol": "WAITUSDT",
        "qualification_status": "WAIT_ENTRY_POLICY",
    })
    state = _build(qualification=qualification)
    assert state["contexts"][0]["plan_status"] == "CANONICAL_PLAN_CANDIDATE"
