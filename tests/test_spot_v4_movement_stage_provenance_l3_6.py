"""L3.6: source-only closed-bar stage proposal, NEVER real stage carryover."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone

import pytest

from screener_v33.spot_v4.unified_market_context_v1 import _snapshot_id
from screener_v33.spot_v4.unified_opportunity_v1 import (
    review_movement_stage_provenance_v1,
)

NOW = datetime(2026, 10, 11, 12, 0, tzinfo=timezone.utc)
COINS = ("LUMIAUSDT", "MBLUSDT", "STRKUSDT", "CHIPUSDT")


def stamp(offset=0):
    return (NOW + timedelta(minutes=offset)).isoformat()


def fixture(symbol="LUMIAUSDT", *, kind="SECOND_LEG_RECLAIM_ACCEPTED"):
    oid = "UO-CAUSAL-" + symbol
    old_mc = _snapshot_id(oid, NOW - timedelta(minutes=10))
    new_mc = _snapshot_id(oid, NOW)
    owner = {
        "symbol": symbol, "opportunity_id": oid, "episode_index": 12,
        "decision_authority": "NONE", "ready_mutation": False,
        "paper_mutation": False, "live_order_change": False,
    }
    ctx = {
        "model": "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1", "symbol": symbol,
        "opportunity_id": oid, "market_context_id": new_mc,
        "observed_at": stamp(), "market_data_as_of": stamp(),
        "source_opportunity_evaluated_at": stamp(-1),
        "source_cutoffs": {
            "btc_closed_bar_cutoff_at": stamp(-5),
            "coin_closed_bar_cutoff_at": stamp(-5),
        },
        "causal_boundary_verified": True, "context_complete": True,
        "decision_authority": "NONE", "ready_mutation": False,
        "paper_mutation": False, "be_mutation": False, "live_order_change": False,
    }
    prior_episode = {
        "symbol": symbol, "opportunity_id": oid, "episode_index": 12,
        "market_context_id": old_mc, "snapshot_observed_at": stamp(-10),
        "decision_authority": "NONE",
    }
    prior_stage = {
        "model": "SPOT_V4_UNIFIED_OPPORTUNITY_MOVEMENT_OBSERVATION_V1",
        "symbol": symbol, "opportunity_id": oid, "market_context_id": old_mc,
        "stage": "HEALTHY_PULLBACK", "evaluated_at": stamp(-10),
        "last_source_close_time": stamp(-60),
        "base_support": 90, "first_leg_high": 120, "first_generation_id": "G-FIRST",
        "decision_authority": "NONE", "ready_mutation": False,
        "paper_mutation": False, "be_mutation": False, "live_order_change": False,
    }
    generation = {
        "model": "SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1",
        "symbol": symbol, "opportunity_id": oid,
        "market_context_id": new_mc, "evaluated_at": stamp(),
        "generation_alive": True, "lifecycle_state": "ACTIVE_RESEARCH",
        "generation": {
            "generation_id": "G-SECOND", "parent_generation_id": "G-FIRST",
            "status": "ACTIVE_RESEARCH", "started_at": stamp(-5),
        },
        "decision_authority": "NONE", "ready_mutation": False,
        "paper_mutation": False, "be_mutation": False, "live_order_change": False,
    }
    phase3 = {
        "model": "SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1",
        "symbol": symbol, "opportunity_id": oid, "market_context_id": new_mc,
        "market_data_as_of": stamp(),
        "causal_boundary_verified": True,
        "geometry_complete": True,
        "source_cutoffs": {
            "5m_closed_bar_cutoff_at": stamp(-5),
            "15m_closed_bar_cutoff_at": stamp(-15),
        },
        "thesis_invalidation": {
            "scope": "THESIS", "timeframe": "15m", "canonical_sl": False,
            "anchor": {"price": 95, "timeframe": "15m",
                       "confirmed_at": stamp(-15), "label": "HL"},
        },
        "structure": {"15m": {"latest_points": [
            {"kind": "HIGH", "label": "HH", "confirmed_at": stamp(-30)},
            {"kind": "LOW", "label": "HL", "confirmed_at": stamp(-15)},
        ]}},
        "decision_authority": "NONE", "ready_mutation": False,
        "paper_mutation": False, "be_mutation": False, "live_order_change": False,
    }
    shape = {
        "pattern_label": "DOUBLE_BOTTOM", "timeframe": "1h",
        "source_close_time": stamp(), "causal_boundary_verified": True,
        "decision_authority": "NONE", "ready_mutation": False,
        "pivot_anchors": [{"confirmed_at": stamp(-60), "kind": "LOW"}],
        "pattern_status": "CONFIRMED", "direction": "BULLISH",
        "confirmation_close_time": stamp(),
        "pivot_confirmation_time": stamp(-60),
    }
    frame = {
        "timeframe": "1h", "status": "PASS", "available": True,
        "causal_boundary_verified": True,
        "closed_bar_cutoff": stamp(), "latest_close": 110,
        "structure": {
            "last_event": None,
            "latest_low": {"label": "HL", "confirmed_at": stamp()},
        },
        "pattern_evidence": {"DOUBLE_BOTTOM": shape},
    }
    frames = {
        "1h": frame,
        "4h": {"timeframe": "4h", "status": "PASS", "available": True,
               "causal_boundary_verified": True, "closed_bar_cutoff": stamp(-120)},
        "1d": {"timeframe": "1d", "status": "PASS", "available": True,
               "causal_boundary_verified": True, "closed_bar_cutoff": stamp(-16*60)},
    }
    native = {
        "model": "SPOT_V4_NATIVE_HTF_STRUCTURE_V1", "symbol": symbol,
        "market_data_as_of": stamp(), "status": "PASS", "complete": True,
        "causal_boundary_verified": True,
        "timeframes": frames,
        "closed_bar_cutoffs": {tf: item["closed_bar_cutoff"] for tf,item in frames.items()},
        "decision_authority": "NONE", "ready_mutation": False,
        "paper_mutation": False, "be_mutation": False, "live_order_change": False,
    }
    fact = {
        "event_kind": kind, "symbol": symbol, "opportunity_id": oid,
        "market_context_id": new_mc, "source_close_time": stamp(),
        "timeframe": "1h", "close_price": 110, "closed_bar_validated": True,
        "generation_id": "G-SECOND", "native_model": "SPOT_V4_NATIVE_HTF_STRUCTURE_V1",
        "native_market_data_as_of": stamp(),
        "execution_effect": "NONE",
        "source_timeframe_cutoffs": native["closed_bar_cutoffs"].copy(),
        "pattern_label": "DOUBLE_BOTTOM", "reclaim_level": 105,
        "decision_authority": "NONE",
    }
    receipt = {
        "model": "SPOT_V4_UNIFIED_OPPORTUNITY_STAGE_FACT_ADAPTER_V1",
        "status": "PASS_CAUSAL_STAGE_FACT_WATCH_ONLY",
        "evaluated_at": stamp(),
        "source_close_time": stamp(),
        "symbol": symbol, "opportunity_id": oid,
        "market_context_id": new_mc, "decision_authority": "NONE",
        "ready_mutation": False, "facts": [fact],
    }
    return dict(opportunity=owner, current_market_context=ctx, phase3=phase3,
                native_htf=native, prior_stage=prior_stage,
                prior_episode=prior_episode, stage_fact_receipt=receipt,
                generation=generation)


def review(state):
    return review_movement_stage_provenance_v1(
        **state, evaluated_at=NOW + timedelta(seconds=10),
    )


@pytest.mark.parametrize("symbol", COINS)
def test_each_coin_rotated_context_positive_is_partial_never_carryover(symbol):
    result = review(fixture(symbol))
    assert result["status"] == "PARTIAL_CAUSAL_TRANSITION_PROPOSAL_NO_CARRYOVER"
    assert result["prior_stage"] == "HEALTHY_PULLBACK"
    assert result["candidate_stage"] == "SECOND_LEG_REACCELERATION"
    assert result["prior_market_context_id"] != result["current_market_context_id"]
    assert result["stage_carryover_authorized"] is False
    assert result["transition_applied"] is False
    assert result["requires_complete_intervening_structure_history"] is True
    assert result["decision_authority"] == "NONE"
    for flag in ("ready_mutation","paper_mutation","telegram_mutation","be_mutation",
                 "live_order_change"):
        assert result[flag] is False


def test_broken_support_blocks_older_bullish_stage():
    s=fixture()
    s["native_htf"]["timeframes"]["1h"]["latest_close"]=89
    s["stage_fact_receipt"]["facts"][0]["close_price"]=89
    assert review(s)["blockers"] == ["SUPPORT_BREACH_INVALIDATES_PRIOR_STAGE"]


@pytest.mark.parametrize("kind", ["BOS", "CHOCH", "CHoCH"])
def test_bearish_bos_choch_blocks_positive_stage_even_above_support(kind):
    s=fixture()
    s["native_htf"]["timeframes"]["1h"]["structure"]["last_event"]={
        "kind":kind, "direction":"BEARISH", "event_at":stamp(),
    }
    assert review(s)["blockers"]==["BEARISH_CHOCH_OR_BOS_INVALIDATES_STAGE"]


def test_false_reclaim_not_closed_confirmation():
    s=fixture()
    s["native_htf"]["timeframes"]["1h"]["pattern_evidence"]["DOUBLE_BOTTOM"]["confirmation_close_time"]=stamp(-60)
    assert review(s)["blockers"]==["FALSE_OR_UNCONFIRMED_RECLAIM"]


def test_false_reclaim_price_below_level():
    s=fixture()
    s["stage_fact_receipt"]["facts"][0]["reclaim_level"]=112
    assert review(s)["blockers"]==["FALSE_RECLAIM_LEVEL"]


def test_current_market_snapshot_stale_fails_closed():
    s=fixture()
    s["current_market_context"]["observed_at"]=stamp(-30)
    assert review(s)["blockers"]==["MARKET_SNAPSHOT_FUTURE_OR_STALE"]


def test_cross_episode_block():
    s=fixture()
    s["prior_episode"]["opportunity_id"]="UO-OTHER"
    assert review(s)["blockers"]==["PRIOR_EPISODE_OR_CHRONOLOGY_MISMATCH"]


def test_cross_symbol_block():
    s=fixture()
    s["prior_stage"]["symbol"]="BTCUSDT"
    assert review(s)["blockers"]==["PRIOR_STAGE_ASOF_EPISODE_OR_AUTHORITY_INVALID"]


def test_generation_expired_block():
    s=fixture()
    s["generation"]["generation_alive"]=False
    s["generation"]["lifecycle_state"]="EXPIRED"
    assert review(s)["blockers"]==["GENERATION_EXPIRED_STALE_OR_UNBOUND"]


def test_generation_reuse_or_unbound_parent_block():
    s=fixture()
    s["generation"]["generation"]["generation_id"]="G-FIRST"
    s["stage_fact_receipt"]["facts"][0]["generation_id"]="G-FIRST"
    assert review(s)["blockers"]==["GENERATION_EXPIRED_STALE_OR_UNBOUND"]


def test_15m_new_lower_low_is_adverse_not_safe_continuation():
    s=fixture()
    s["phase3"]["structure"]["15m"]["latest_points"].append(
        {"kind":"LOW","label":"LL","confirmed_at":stamp(-5)}
    )
    assert review(s)["blockers"]==["NEW_BEARISH_LOWER_LOW_INVALIDATES_STAGE"]


def test_thesis_invalidation_breached_even_if_old_support_holds():
    s=fixture()
    s["phase3"]["thesis_invalidation"]["anchor"]["price"]=115
    assert review(s)["blockers"]==["THESIS_INVALIDATION_OR_CONFIRMATION_FAILED"]


def test_future_15m_pivot_refused():
    s=fixture()
    s["phase3"]["structure"]["15m"]["latest_points"][0]["confirmed_at"]=stamp(5)
    assert review(s)["blockers"]==["PHASE3_15M_PIVOT_FUTURE"]


def test_future_native_1h_refused():
    s=fixture()
    s["native_htf"]["closed_bar_cutoffs"]["1h"]=stamp(60)
    assert review(s)["blockers"]==["NATIVE_HTF_CLOSED_FRAME_INVALID:1h"]


def test_prior_source_time_after_prior_snapshot_refused():
    s=fixture()
    s["prior_stage"]["last_source_close_time"]=stamp(-5)
    assert review(s)["blockers"]==["PRIOR_STAGE_ASOF_EPISODE_OR_AUTHORITY_INVALID"]


def test_fact_snapshot_context_mismatch_refused():
    s=fixture()
    s["stage_fact_receipt"]["market_context_id"]="MC-OLD"
    assert review(s)["blockers"]==["CURRENT_STAGE_FACT_RECEIPT_INVALID"]


def test_fake_fact_native_cutoff_refused():
    s=fixture()
    s["stage_fact_receipt"]["facts"][0]["source_timeframe_cutoffs"]["1h"]=stamp(-60)
    assert review(s)["blockers"]==["STAGE_FACT_FRAME_PROVENANCE_INVALID"]


def test_event_without_mature_confirmed_pivot_refused():
    s=fixture()
    s["native_htf"]["timeframes"]["1h"]["pattern_evidence"]["DOUBLE_BOTTOM"]["pivot_confirmation_time"]=stamp()
    assert review(s)["blockers"]==["FALSE_OR_UNCONFIRMED_RECLAIM"]


def test_opposite_bilateral_breakout_refused():
    s=fixture()
    f=s["stage_fact_receipt"]["facts"][0]
    f["pattern_label"]="SYMMETRICAL_PENNANT"
    s["native_htf"]["timeframes"]["1h"]["pattern_evidence"]["SYMMETRICAL_PENNANT"]={
        "pattern_label":"SYMMETRICAL_PENNANT","timeframe":"1h",
        "source_close_time":stamp(),"causal_boundary_verified":True,
        "decision_authority":"NONE","ready_mutation":False,
        "pivot_anchors":[{"kind":"LOW","confirmed_at":stamp(-60)}],
        "pattern_status":"CONFIRMED","direction":"BULLISH",
        "confirmation_close_time":stamp(),"pivot_confirmation_time":stamp(-60),
        "breakout_direction":"BEARISH",
    }
    assert review(s)["blockers"]==["FALSE_OR_UNCONFIRMED_RECLAIM"]


def test_unauthorised_prior_stage_does_not_cross_snapshot():
    s=fixture()
    s["prior_stage"]["ready_mutation"]=True
    assert review(s)["blockers"]==["PRIOR_STAGE_ASOF_EPISODE_OR_AUTHORITY_INVALID"]


def test_replay_does_not_mutate_any_source():
    s=fixture()
    before=deepcopy(s)
    review(s)
    assert s==before


def test_first_reclaim_prior_pre_gainer_proposes_early_ignition_only():
    s=fixture(kind="FIRST_RECLAIM_ACCEPTED")
    s["prior_stage"]["stage"]="PRE_GAINER"
    s["generation"]=None
    r=review(s)
    assert r["status"]=="PARTIAL_CAUSAL_TRANSITION_PROPOSAL_NO_CARRYOVER"
    assert r["candidate_stage"]=="EARLY_IGNITION"
    assert r["stage_carryover_authorized"] is False


def test_impulse_requires_confirmed_bullish_bos():
    s=fixture(kind="IMPULSE_CONTINUATION_ACCEPTED")
    s["prior_stage"]["stage"]="EARLY_IGNITION"
    s["generation"]=None
    s["native_htf"]["timeframes"]["1h"]["structure"]["last_event"]={
        "kind":"BOS","direction":"BULLISH","event_at":stamp(),
        "pivot_confirmed_at":stamp(-60),"level":105,
    }
    r=review(s)
    assert r["candidate_stage"]=="ACTIVE_MOVER"
    assert r["stage_carryover_authorized"] is False
    s["native_htf"]["timeframes"]["1h"]["structure"]["last_event"]["kind"]="CHOCH"
    assert review(s)["blockers"]==["BULLISH_BOS_NOT_CONFIRMED"]


def test_pullback_higher_low_is_a_partial_observation_only():
    s=fixture(kind="PULLBACK_SUPPORT_HELD")
    s["prior_stage"]["stage"]="ACTIVE_MOVER"
    s["generation"]=None
    r=review(s)
    assert r["candidate_stage"]=="HEALTHY_PULLBACK"
    assert r["stage_carryover_authorized"] is False
    s["native_htf"]["timeframes"]["1h"]["structure"]["latest_low"]["label"]="LL"
    assert review(s)["blockers"]==["HIGHER_LOW_SUPPORT_NOT_CONFIRMED"]

def test_fact_receipt_cannot_be_future_dated():
    s=fixture()
    s["stage_fact_receipt"]["evaluated_at"]=stamp(1)
    assert review(s)["blockers"]==["CURRENT_STAGE_FACT_RECEIPT_INVALID"]


def test_fact_cannot_hide_different_native_snapshot():
    s=fixture()
    s["stage_fact_receipt"]["facts"][0]["native_market_data_as_of"]=stamp(-15)
    assert review(s)["blockers"]==["STAGE_FACT_SOURCE_PARITY_INVALID"]


def test_fact_cannot_request_trade_effect():
    s=fixture()
    s["stage_fact_receipt"]["facts"][0]["execution_effect"]="READY"
    assert review(s)["blockers"]==["STAGE_FACT_SOURCE_PARITY_INVALID"]


def test_fact_receipt_source_bar_must_match_native():
    s=fixture()
    s["stage_fact_receipt"]["source_close_time"]=stamp(-60)
    assert review(s)["blockers"]==["CURRENT_STAGE_FACT_RECEIPT_INVALID"]



def test_missing_phase3_geometry_fails_closed():
    s=fixture()
    s["phase3"]["geometry_complete"]=False
    assert review(s)["blockers"]==["PHASE3_CLOSED_SOURCE_OR_GEOMETRY_UNATTESTED"]


def test_phase3_future_5m_candle_fails_closed():
    s=fixture()
    s["phase3"]["source_cutoffs"]["5m_closed_bar_cutoff_at"]=stamp(15)
    assert review(s)["blockers"]==["PHASE3_CLOSED_SOURCE_OR_GEOMETRY_UNATTESTED"]


def test_unconfirmed_pattern_pivot_anchor_fails_closed():
    s=fixture()
    s["native_htf"]["timeframes"]["1h"]["pattern_evidence"]["DOUBLE_BOTTOM"]["pivot_anchors"][0]["confirmed_at"]=stamp(2)
    assert review(s)["blockers"]==["FALSE_OR_UNCONFIRMED_RECLAIM"]


def test_unauthorised_pattern_evidence_fails_closed():
    s=fixture()
    s["native_htf"]["timeframes"]["1h"]["pattern_evidence"]["DOUBLE_BOTTOM"]["ready_mutation"]=True
    assert review(s)["blockers"]==["FALSE_OR_UNCONFIRMED_RECLAIM"]
