"""Episode/snapshot separation contract: no carryover authorization or write."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone

import pytest

from screener_v33.spot_v4.unified_market_context_v1 import _snapshot_id
from screener_v33.spot_v4.unified_opportunity_v1 import validate_movement_episode_snapshot_join_v1

T = datetime(2026, 10, 11, 12, 0, tzinfo=timezone.utc)
OID = "UO-LUMIA-EPISODE-VALID"
SYMBOL = "LUMIAUSDT"


def opportunity():
    return {
        "symbol": SYMBOL, "opportunity_id": OID, "episode_index": 94,
        "decision_authority": "NONE", "ready_mutation": False,
        "paper_mutation": False, "live_order_change": False,
    }


def snapshot(at=T):
    return {
        "model": "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
        "symbol": SYMBOL, "opportunity_id": OID,
        "market_context_id": _snapshot_id(OID, at),
        "observed_at": at.isoformat(), "market_data_as_of": at.isoformat(),
        "source_opportunity_evaluated_at": (at-timedelta(seconds=2)).isoformat(),
        "source_cutoffs": {
            "btc_closed_bar_cutoff_at": (at-timedelta(minutes=5)).isoformat(),
            "coin_closed_bar_cutoff_at": (at-timedelta(minutes=5)).isoformat(),
        },
        "causal_boundary_verified": True, "context_complete": True,
        "decision_authority": "NONE", "ready_mutation": False,
        "paper_mutation": False, "be_mutation": False, "live_order_change": False,
    }


def phase(mc):
    return {
        "model": "SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1",
        "symbol": SYMBOL, "opportunity_id": OID,
        "market_context_id": mc["market_context_id"],
        "market_data_as_of": (T+timedelta(seconds=4)).isoformat(),
        "decision_authority": "NONE", "ready_mutation": False,
        "paper_mutation": False, "be_mutation": False, "live_order_change": False,
    }


def generation(mc):
    return {
        "model": "SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1",
        "symbol": SYMBOL, "opportunity_id": OID,
        "market_context_id": mc["market_context_id"],
        "evaluated_at": (T+timedelta(seconds=5)).isoformat(),
        "generation_alive": False, "generation": None,
        "decision_authority": "NONE", "ready_mutation": False,
        "paper_mutation": False, "be_mutation": False, "live_order_change": False,
    }


def join(mc=None, opp=None, prev=None, ph=None, gen=None):
    return validate_movement_episode_snapshot_join_v1(
        opp or opportunity(), mc or snapshot(),
        evaluated_at=T+timedelta(seconds=10), prior_episode=prev,
        phase3=ph, generation=gen,
    )


def test_current_exact_join_validated_without_trade_authority():
    mc=snapshot()
    out=join(mc,ph=phase(mc),gen=generation(mc))
    assert out["status"] == "PASS_CURRENT_SNAPSHOT_JOIN_WATCH_ONLY"
    assert out["market_context_id"] == mc["market_context_id"]
    assert out["stage_carryover_authorized"] is False
    assert out["ready_mutation"] is False


def test_rotating_snapshot_same_episode_is_detected_not_promoted():
    old=snapshot(T-timedelta(minutes=10))
    prev={
        "symbol":SYMBOL, "opportunity_id":OID, "episode_index":94,
        "market_context_id":old["market_context_id"],
        "snapshot_observed_at":old["observed_at"],
        "decision_authority":"NONE",
    }
    result=join(prev=prev)
    assert result["status"]=="PASS_CURRENT_SNAPSHOT_JOIN_WATCH_ONLY"
    assert result["same_episode_as_prior"] is True
    assert result["snapshot_rotated"] is True
    assert result["stage_carryover_authorized"] is False


@pytest.mark.parametrize("modified,expected",[
    ({"opportunity_id":"UO-OTHER"},"MARKET_SNAPSHOT_IDENTITY_INVALID"),
    ({"symbol":"BTCUSDT"},"MARKET_SNAPSHOT_IDENTITY_INVALID"),
    ({"market_context_id":"MC-FORGED"},"MARKET_SNAPSHOT_ID_HASH_MISMATCH"),
    ({"context_complete":False},"MARKET_SNAPSHOT_CAUSAL_OR_AUTHORITY_INVALID"),
    ({"ready_mutation":True},"MARKET_SNAPSHOT_CAUSAL_OR_AUTHORITY_INVALID"),
])
def test_cross_episode_symbol_forged_snapshot_or_missing_source_rejected(modified,expected):
    mc=snapshot();mc.update(modified)
    assert join(mc)["blockers"]==[expected]


@pytest.mark.parametrize("when", [T+timedelta(minutes=2), T-timedelta(minutes=22)])
def test_future_or_stale_current_context_fails_closed(when):
    mc=snapshot(when)
    assert join(mc)["blockers"]==["MARKET_SNAPSHOT_FUTURE_OR_STALE"]


def test_context_candle_from_future_rejected():
    mc=snapshot()
    mc["source_cutoffs"]["btc_closed_bar_cutoff_at"]=(T+timedelta(minutes=1)).isoformat()
    assert join(mc)["blockers"]==["MARKET_CLOSED_BAR_CUTOFF_INVALID:btc_closed_bar_cutoff_at"]


def test_future_or_mismatched_phase3_rejected():
    mc=snapshot()
    p=phase(mc);p["market_context_id"]="MC-OLD"
    assert join(mc,ph=p)["blockers"]==[
        "DOWNSTREAM_CURRENT_SNAPSHOT_JOIN_INVALID:SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1"
    ]


def test_mismatched_generation_snapshot_rejected():
    mc=snapshot()
    g=generation(mc);g["market_context_id"]="MC-PREVIOUS"
    assert join(mc,gen=g)["blockers"]==[
        "DOWNSTREAM_CURRENT_SNAPSHOT_JOIN_INVALID:SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1"
    ]


def test_reused_generation_from_future_fails_closed():
    mc=snapshot()
    g=generation(mc)
    g.update(generation_alive=True,generation={
        "generation_id":"UG-OLD", "started_at":(T+timedelta(minutes=1)).isoformat()
    })
    assert join(mc,gen=g)["blockers"]==["GENERATION_START_TIME_OR_ID_INVALID"]


@pytest.mark.parametrize("old", [
    {"opportunity_id":"UO-OTHER"}, {"symbol":"BTCUSDT"}, {"episode_index":93},
    {"decision_authority":"READY"},
])
def test_different_previous_episode_does_not_carry_over(old):
    prior=snapshot(T-timedelta(minutes=10))
    rec={
        "symbol":SYMBOL,"opportunity_id":OID,"episode_index":94,
        "market_context_id":prior["market_context_id"],
        "snapshot_observed_at":prior["observed_at"],
        "decision_authority":"NONE",
    }
    rec.update(old)
    assert join(prev=rec)["blockers"]==["PRIOR_EPISODE_OR_CHRONOLOGY_MISMATCH"]


def test_repeated_or_future_previous_snapshot_rejected():
    cur=snapshot()
    prev={
        "symbol":SYMBOL,"opportunity_id":OID,"episode_index":94,
        "market_context_id":cur["market_context_id"],
        "snapshot_observed_at":cur["observed_at"],
        "decision_authority":"NONE",
    }
    assert join(prev=prev)["blockers"]==["PRIOR_EPISODE_OR_CHRONOLOGY_MISMATCH"]


def test_wrong_prior_snapshot_hash_rejected():
    prev={
        "symbol":SYMBOL,"opportunity_id":OID,"episode_index":94,
        "market_context_id":"MC-FAKE",
        "snapshot_observed_at":(T-timedelta(minutes=10)).isoformat(),
        "decision_authority":"NONE",
    }
    assert join(prev=prev)["blockers"]==["PRIOR_SNAPSHOT_HASH_INVALID"]


def test_pure_input_and_no_ready_mutation():
    opp=opportunity();mc=snapshot();p=phase(mc);g=generation(mc)
    old=deepcopy((opp,mc,p,g))
    out=join(mc,opp=opp,ph=p,gen=g)
    assert old==(opp,mc,p,g)
    assert out["execution_effect"]=="NONE"
    assert out["stage_carryover_authorized"] is False
    assert all(out[k] is False for k in ("ready_mutation","paper_mutation","be_mutation","live_order_change"))
