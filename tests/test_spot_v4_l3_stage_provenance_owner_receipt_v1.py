"""S8 Unified Opportunity same-owner research Stage receipts; NO READY/BE."""
from copy import deepcopy
from datetime import datetime,timedelta,timezone
from pathlib import Path
import json,hashlib
import pytest

from screener_v33.spot_v4.unified_market_context_v1 import _snapshot_id
from screener_v33.spot_v4.unified_opportunity_v1 import (
    build_stage_provenance_receipt_v1,
)
from test_spot_v4_unified_opportunity_stage_facts_l3_2 import packet,pattern,NOW,CURRENT_CLOSE


def fixture():
    at=NOW
    oid="UO-causal-LUMIA-episode-A"
    mcid=_snapshot_id(oid,at)
    opp={
       "symbol":"LUMIAUSDT","opportunity_id":oid,"episode_index":1,
       "decision_authority":"NONE","ready_mutation":False,
       "paper_mutation":False,"live_order_change":False,
    }
    mc={
       "model":"SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
       "symbol":opp["symbol"],"opportunity_id":oid,"market_context_id":mcid,
       "observed_at":at.isoformat(),"market_data_as_of":at.isoformat(),
       "source_opportunity_evaluated_at":(at-timedelta(seconds=1)).isoformat(),
       "source_cutoffs":{
           "btc_closed_bar_cutoff_at":(at-timedelta(minutes=2)).isoformat(),
           "coin_closed_bar_cutoff_at":(at-timedelta(minutes=2)).isoformat(),
       },
       "causal_boundary_verified":True,"context_complete":True,
       "decision_authority":"NONE","ready_mutation":False,
       "paper_mutation":False,"be_mutation":False,"live_order_change":False,
    }
    phase={
       "model":"SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1",
       "symbol":opp["symbol"],"opportunity_id":oid,"market_context_id":mcid,
       "invalidation_research_id":"IR-BASE-original",
       "market_data_as_of":(at+timedelta(seconds=1)).isoformat(),
       "causal_boundary_verified":True,"geometry_complete":True,
       "source_cutoffs":{
           "5m_closed_bar_cutoff_at":(at-timedelta(minutes=5)).isoformat(),
           "15m_closed_bar_cutoff_at":(at-timedelta(minutes=15)).isoformat(),
       },
       "thesis_invalidation":{
           "scope":"THESIS","canonical_sl":False,
           "anchor":{"price":96,"timeframe":"15m",
                     "confirmed_at":(at-timedelta(minutes=15)).isoformat()},
       },
       "decision_authority":"NONE","ready_mutation":False,
       "paper_mutation":False,"be_mutation":False,"live_order_change":False,
    }
    gen={
       "model":"SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1",
       "symbol":opp["symbol"],"opportunity_id":oid,
       "market_context_id":mcid,
       "invalidation_research_id":phase["invalidation_research_id"],
       "generation_seq":0,"generation_alive":False,"generation":None,
       "evaluated_at":(at+timedelta(seconds=2)).isoformat(),
       "decision_authority":"NONE","ready_mutation":False,
       "paper_mutation":False,"be_mutation":False,"live_order_change":False,
    }
    native=packet()
    assert native["market_data_as_of"]==at.isoformat()
    native["timeframes"]["1h"]["pattern_evidence"]["DOUBLE_BOTTOM"]=pattern(
        status="FORMING",pivot=CURRENT_CLOSE,label="DOUBLE_BOTTOM"
    )
    native["structure_signature"]=["1h:HL:-","4h:BULLISH","1d:RANGE"]
    return (opp,mc,phase,gen,native)


def run(state=None,prior=None,now=None):
    state=state or fixture()
    return build_stage_provenance_receipt_v1(
        *state,evaluated_at=now or (NOW+timedelta(seconds=10)),
        previous_receipt=prior,
    )


def test_positive_original_episode_initial_stage_watch_only_and_hashed_source():
    result=run()
    assert result["status"]=="PASS_CAUSAL_STAGE_RECEIPT_WATCH_ONLY",result
    assert result["stage"]=="PRE_GAINER"
    assert result["previous_stage"]=="UNAVAILABLE"
    assert result["event_kind"]=="BASE_CONFIRMED"
    assert result["pattern_label"]=="DOUBLE_BOTTOM"
    assert result["stage_carryover_authorized"] is False
    for key in ("ready_mutation","paper_mutation","be_mutation","live_order_change"):
        assert result[key] is False
    assert all(len(v)==64 for v in result["source_packet_sha256"].values())
    assert all(len(v)==64 for v in result["source_file_sha256"].values())
    h=result["receipt_id"];raw=dict(result);raw.pop("receipt_id")
    assert hashlib.sha256(json.dumps(raw,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()==h


@pytest.mark.parametrize("mutation,blocker",[
    (lambda s:s[1].update(observed_at=(NOW-timedelta(minutes=40)).isoformat()),
     "EXACT_OWNER_SNAPSHOT_JOIN_FAILED"),
    (lambda s:s[1].update(market_context_id="FORGED"),"EXACT_OWNER_SNAPSHOT_JOIN_FAILED"),
    (lambda s:s[3].update(market_context_id="OLD"),"EXACT_OWNER_SNAPSHOT_JOIN_FAILED"),
    (lambda s:s[4].update(market_data_as_of=(NOW+timedelta(minutes=1)).isoformat()),
     "SOURCE_ASOF_INVALID_OR_STALE"),
    (lambda s:s[2].update(geometry_complete=False),"PHASE3_GENERATION_EXACT_CAUSAL_JOIN_FAILED"),
    (lambda s:s[2]["thesis_invalidation"]["anchor"].update(
       confirmed_at=(NOW+timedelta(minutes=5)).isoformat()),
     "BROKEN_SUPPORT_OR_INVALIDATION"),
    (lambda s:s[2]["source_cutoffs"].update(
       **{"15m_closed_bar_cutoff_at":(NOW+timedelta(minutes=5)).isoformat()}),
     "PHASE3_CAUSAL_CLOSED_BAR_SOURCE_MISSING"),
    (lambda s:s[2]["thesis_invalidation"]["anchor"].update(price=115),
     "BROKEN_SUPPORT_OR_INVALIDATION"),
    (lambda s:s[4]["timeframes"]["1h"]["structure"].update(last_event={
       "event_at":CURRENT_CLOSE.isoformat(),"direction":"BEARISH","kind":"BOS"
    }),"BEARISH_BOS_OR_FUTURE_STRUCTURE"),
])
def test_strict_negative_causes_never_create_stage(mutation,blocker):
    s=fixture()
    mutation(s)
    r=run(s)
    assert r["status"]=="WAIT_CAUSAL_STAGE_PROVENANCE"
    assert r["blockers"][0].startswith(blocker)
    assert "stage" not in r
    assert r["ready_mutation"] is False


def test_duplicate_closed_bar_rejected_before_receipt():
    prior=run()
    r=run(prior=prior)
    assert r["status"]=="WAIT_CAUSAL_STAGE_PROVENANCE"
    assert r["blockers"]==["DUPLICATE_OR_NON_MONOTONIC_CLOSED_BAR"]


def test_edited_prior_receipt_cannot_continue():
    prior=run();prior["stage"]="ACTIVE_MOVER"
    assert run(prior=prior)["blockers"]==["PREVIOUS_RECEIPT_TAMPERED"]


def test_context_rotation_with_same_closed_bar_is_not_duplicate_event():
    prior=run();s=fixture()
    fresh_time=NOW+timedelta(seconds=1)
    s[1]["observed_at"]=fresh_time.isoformat()
    s[1]["market_context_id"]=_snapshot_id(s[0]["opportunity_id"],fresh_time)
    s[1]["market_data_as_of"]=fresh_time.isoformat()
    s[3]["market_context_id"]=s[1]["market_context_id"]
    s[2]["market_context_id"]=s[1]["market_context_id"]
    s[4]["market_data_as_of"]=fresh_time.isoformat()
    r=run(s,prior=prior)
    assert r["blockers"]==["DUPLICATE_OR_NON_MONOTONIC_CLOSED_BAR"]


def test_fresh_next_hour_snapshot_requires_real_new_native_event_for_continuity():
    """Snapshot rotation alone cannot fake an actual new Stage transition."""
    old=run()
    assert old["stage"]=="PRE_GAINER"
    state=fixture()
    next_asof=NOW+timedelta(hours=1)
    oid=state[0]["opportunity_id"]
    new_id=_snapshot_id(oid,next_asof)
    assert new_id!=old["market_context_id"]
    state[1]["market_context_id"]=new_id
    state[1]["observed_at"]=next_asof.isoformat()
    state[1]["market_data_as_of"]=next_asof.isoformat()
    state[1]["source_opportunity_evaluated_at"]=(next_asof-timedelta(seconds=1)).isoformat()
    state[1]["source_cutoffs"]["coin_closed_bar_cutoff_at"]=(next_asof-timedelta(minutes=2)).isoformat()
    state[2]["market_context_id"]=new_id
    state[2]["market_data_as_of"]=(next_asof+timedelta(seconds=1)).isoformat()
    state[3]["market_context_id"]=new_id
    state[3]["evaluated_at"]=(next_asof+timedelta(seconds=2)).isoformat()
    state[4]["market_data_as_of"]=next_asof.isoformat()
    state[4]["timeframes"]["1h"]["closed_bar_cutoff"]=(CURRENT_CLOSE+timedelta(hours=1)).isoformat()
    result=run(state,prior=old,now=next_asof+timedelta(seconds=10))
    assert result["status"]=="WAIT_CAUSAL_STAGE_PROVENANCE"
    assert result["blockers"]==["NO_CAUSAL_NEW_STAGE_EVENT:WAIT_VERIFIED_NATIVE_EVIDENCE"]
    assert result["ready_mutation"] is False
    assert "stage" not in result




def _next_hour_confirmed_snapshot():
    state=fixture()
    asof=NOW+timedelta(hours=1)
    closed=CURRENT_CLOSE+timedelta(hours=1)
    oid=state[0]["opportunity_id"]
    mcid=_snapshot_id(oid,asof)
    context=state[1]
    context["market_context_id"]=mcid
    context["observed_at"]=asof.isoformat()
    context["market_data_as_of"]=asof.isoformat()
    context["source_opportunity_evaluated_at"]=(asof-timedelta(seconds=1)).isoformat()
    context["source_cutoffs"]["coin_closed_bar_cutoff_at"]=(asof-timedelta(minutes=2)).isoformat()
    context["source_cutoffs"]["btc_closed_bar_cutoff_at"]=(asof-timedelta(minutes=2)).isoformat()
    phase,gen,native=state[2:]
    phase["market_context_id"]=gen["market_context_id"]=mcid
    phase["market_data_as_of"]=(asof+timedelta(seconds=1)).isoformat()
    gen["evaluated_at"]=(asof+timedelta(seconds=2)).isoformat()
    native["market_data_as_of"]=asof.isoformat()
    native["timeframes"]["1h"]["closed_bar_cutoff"]=closed.isoformat()
    native["closed_bar_cutoffs"]["1h"]=closed.isoformat()
    for shape in native["timeframes"]["1h"]["pattern_evidence"].values():
        shape["source_close_time"]=closed.isoformat()
    shape=native["timeframes"]["1h"]["pattern_evidence"]["DOUBLE_BOTTOM"]
    shape["pattern_status"]="CONFIRMED"
    shape["confirmation_close_time"]=closed.isoformat()
    return state,asof


def test_signed_same_episode_new_context_and_new_closed_bar_advances_stage():
    first=run()
    state,asof=_next_hour_confirmed_snapshot()
    advanced=run(state,prior=first,now=asof+timedelta(seconds=10))
    assert advanced["status"]=="PASS_CAUSAL_STAGE_RECEIPT_WATCH_ONLY",advanced
    assert advanced["previous_stage"]=="PRE_GAINER"
    assert advanced["stage"]=="EARLY_IGNITION"
    assert advanced["event_kind"]=="FIRST_RECLAIM_ACCEPTED"
    assert advanced["context_snapshot_rollover_verified"] is True
    assert advanced["stage_carryover_authorized"] is True
    assert advanced["previous_market_context_id"]==first["market_context_id"]
    assert advanced["previous_receipt_id"]==first["receipt_id"]
    assert advanced["market_context_id"]!=first["market_context_id"]
    for key in ("ready_mutation","paper_mutation","be_mutation","live_order_change"):
        assert advanced[key] is False
    body=dict(advanced);rid=body.pop("receipt_id")
    assert rid==hashlib.sha256(json.dumps(body,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()


def test_cross_snapshot_false_history_hash_or_episode_rejected():
    first=run()
    state,asof=_next_hour_confirmed_snapshot()
    altered=deepcopy(first)
    altered["source_as_of"]=(NOW+timedelta(hours=20)).isoformat()
    assert run(state,prior=altered,now=asof+timedelta(seconds=10))["blockers"]==["PREVIOUS_RECEIPT_TAMPERED"]
    state[0]["episode_index"]+=1
    result=run(state,prior=first,now=asof+timedelta(seconds=10))
    assert result["status"]=="WAIT_CAUSAL_STAGE_PROVENANCE"
    assert result["blockers"]==["EPISODE_OR_SNAPSHOT_ROTATED_NO_CARRYOVER"]


def test_no_confirmed_source_fact_means_no_stage():
    s=fixture()
    s[4]["timeframes"]["1h"]["pattern_evidence"]["DOUBLE_BOTTOM"]=pattern(
        status="UNAVAILABLE",label="DOUBLE_BOTTOM",
    )
    r=run(s)
    assert r["status"]=="WAIT_CAUSAL_STAGE_PROVENANCE"
    assert r["blockers"]==["NO_CAUSAL_NEW_STAGE_EVENT:NO_NEW_VERIFIED_STAGE_EVENT"]


def test_no_runtime_writes_from_pure_receipt(tmp_path):
    assert list(tmp_path.iterdir())==[]
    assert run()["status"]=="PASS_CAUSAL_STAGE_RECEIPT_WATCH_ONLY"
    assert list(tmp_path.iterdir())==[]
