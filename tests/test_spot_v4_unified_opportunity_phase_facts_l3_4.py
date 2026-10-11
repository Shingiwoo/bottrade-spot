"""L3.4: exactly three shadow-only phases from existing Phase3/market owners."""
from datetime import datetime, timedelta, timezone
from copy import deepcopy
import pytest

from screener_v33.spot_v4.unified_opportunity_v1 import (
    derive_movement_phase_facts_v1, replay_movement_stages_v1,
)

UTC=timezone.utc
T=datetime(2026,10,11,11,0,tzinfo=UTC)
def iso(offset=0):
    return (T+timedelta(minutes=offset)).isoformat()

OPP={"symbol":"LUMIAUSDT","opportunity_id":"UO-LUMIA-episode-1",
     "market_context_id":"MC-LUMIA-1"}

def prior(stage):
    return {
        "model":"SPOT_V4_UNIFIED_OPPORTUNITY_MOVEMENT_OBSERVATION_V1",
        **OPP,
        "stage":stage,"evaluated_at":iso(-6),
        "last_source_close_time":iso(-5),
        "first_leg_high":1.2,"base_support":.9,
        "transition_count":3,
        "decision_authority":"NONE",
        "ready_mutation":False,
        "paper_mutation":False,"be_mutation":False,
        "live_order_change":False,
        "base_confirmed_at":iso(-30),
        "first_generation_id":"GEN-ORIGINAL",
    }

def phase3(*, price=1.4, stage="EXPANSION_EXTENDED"):
    bullish=stage=="EXPANSION_EXTENDED"
    # These keys map directly to actual Unified Invalidation Research owner.
    m5={
        "available":True,"closed_bar_only":True,"rsi14":69 if bullish else 39,
        "macd_hist":.012 if bullish else -.012,
        "rsi_slope":2 if bullish else -3,
    }
    m15={
        "available":True,"closed_bar_only":True,"rsi14":73 if bullish else 41,
        "macd_hist":.024 if bullish else -.024,
        "macd_hist_slope":.004 if bullish else -.006,
        "rsi_slope":3 if bullish else -3,
        "price_vs_ema13_pct":5 if bullish else -3,
    }
    flow={
        "available":True,"closed_bar_only":True,
        "rvol_1h_vs_prior3h":1.8 if bullish else .6,
        "taker_buy_ratio_1h":.65 if bullish else .35,
    }
    guard={
        "policy":"FRESH_ENTRY_MOMENTUM_FLOW_GUARD_V1",
        "closed_bar_only":True,
        "momentum_5m":m5,"momentum_15m":m15,"flow":flow,
        "relative_strength":{
            "rs_slope_15m_pp":.7 if bullish else -.7,
            "rs_slope_1h_pp":1 if bullish else -1,
        },
    }
    return {
        "model":"SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1", **OPP,
        "market_data_as_of":iso(),
        "source_cutoffs":{
            "5m_closed_bar_cutoff_at":iso(),
            "15m_closed_bar_cutoff_at":iso(),
        },
        "causal_boundary_verified":True,"future_source_read":False,
        "outcome_source_read":False,"decision_authority":"NONE",
        "execution_effect":"NONE",
        "ready_mutation":False,"paper_mutation":False,"be_mutation":False,
        "live_order_change":False,
        "entry_reference_observed":price,
        "momentum_flow_guard":guard,
        "structure":{
            "15m":{"latest_points":[
                {"kind":"HIGH","label":"LH","confirmed_at":iso(-15)},
                {"kind":"LOW","label":"LL","confirmed_at":iso(-3)},
            ]}
        },
        "thesis_invalidation":{
            "anchor":{"price":1.0,"confirmed_at":iso(-15)}
        },
    }

def market(*, bullish=True):
    return {
        "model":"SPOT_V4_UNIFIED_MARKET_CONTEXT_V1", **OPP,
        "market_data_as_of":iso(),
        "source_cutoffs":{"coin_closed_bar_cutoff_at":iso(),
                          "btc_closed_bar_cutoff_at":iso(),
                          "usdt_d_sample_at":iso(-2)},
        "context_complete":True,"causal_boundary_verified":True,
        "future_source_read":False,"outcome_source_read":False,
        "decision_authority":"NONE","execution_effect":"NONE",
        "ready_mutation":False,"paper_mutation":False,
        "be_mutation":False,"live_order_change":False,
        "relative_strength":{
            "relative_strength_complete":True,
            "rs_slope_15m_pp":.7 if bullish else -.7,
            "rs_slope_1h_pp":1 if bullish else -1,
        },
        "btc":{"btc_stress_state":"NEUTRAL","btc_context_complete":True},
    }

def derive(stage,*,price=None,p=None,c=None,old=None,asof=None):
    bullish=stage in ("ACTIVE_MOVER","SECOND_LEG_REACCELERATION") if price is None else price>=1.3
    state=p if p is not None else phase3(price=1.4 if bullish else .85,
                                        stage="EXPANSION_EXTENDED" if bullish else "BEAR")
    context=c if c is not None else market(bullish=bullish)
    return derive_movement_phase_facts_v1(
        OPP,state,context,old if old is not None else prior(stage),
        evaluated_at=asof if asof is not None else iso(1)
    )

def test_expansion_extended_requires_positive_momentum_rs_flow_and_geometry():
    out=derive("ACTIVE_MOVER")
    assert out["status"]=="PASS_RESEARCH_PHASE_FACT_WATCH_ONLY"
    fact=out["facts"][0]
    assert fact["event_kind"]=="EXPANSION_EXTENDED"
    assert fact["first_leg_high"]==1.4
    assert fact["source_close_time"]==iso()
    assert fact["research_only_thresholds"] is True
    assert fact["decision_authority"]=="NONE"
    assert out["ready_mutation"] is False
    assert out["be_mutation"] is False

def test_second_leg_may_extend_but_does_not_trade():
    out=derive("SECOND_LEG_REACCELERATION")
    assert out["facts"][0]["event_kind"]=="EXPANSION_EXTENDED"
    assert out["paper_mutation"] is False

def test_expansion_rejected_after_prior_post_expansion_bearish_ll_flow_rs():
    p=phase3(price=1.08,stage="BEAR")
    c=market(bullish=False)
    out=derive("POST_EXPANSION",p=p,c=c)
    assert out["facts"][0]["event_kind"]=="EXPANSION_REJECTED"
    assert out["facts"][0]["reason"].startswith("POST_EXPANSION_CLOSE")

def test_ignition_failed_only_after_confirmed_thesis_and_base_breakdown():
    p=phase3(price=.83,stage="BEAR")
    c=market(bullish=False)
    out=derive("EARLY_IGNITION",p=p,c=c)
    assert out["facts"][0]["event_kind"]=="IGNITION_FAILED"
    assert out["decision_authority"]=="NONE"

def test_second_leg_failed_after_new_base_break():
    p=phase3(price=.82,stage="BEAR")
    c=market(bullish=False)
    out=derive("SECOND_LEG_REACCELERATION",p=p,c=c)
    assert out["facts"][0]["event_kind"]=="IGNITION_FAILED"

def test_result_feeds_existing_l31_asof_replay_without_execution_authority():
    old=prior("POST_EXPANSION")
    original=phase3(price=1.08,stage="BEAR")
    out=derive("POST_EXPANSION",p=original,c=market(bullish=False),old=old)
    emitted=out["facts"]
    stage=replay_movement_stages_v1(OPP,emitted,evaluated_at=iso(1),prior_stage=old)
    assert stage["stage"]=="POST_EXPANSION_REJECTION"
    assert stage["ready_mutation"] is False
    assert stage["live_order_change"] is False
    assert stage["transition_count"]==4

@pytest.mark.parametrize("stage",[
    "PRE_GAINER","HEALTHY_PULLBACK","POST_EXPANSION_REJECTION","FAILED_IGNITION",
])
def test_nonapplicable_stage_does_not_invent_phase_event(stage):
    out=derive(stage)
    assert out["status"]=="NO_APPLICABLE_PHASE_TRANSITION"
    assert out["facts"]==[]

@pytest.mark.parametrize("mutator,reason",[
    (lambda p:p.update(symbol="BTCUSDT"),"PHASE3_IDENTITY_CAUSAL_OR_NO_ORDER_GATE_FAILED"),
    (lambda p:p.update(market_context_id="WRONG"),"PHASE3_IDENTITY_CAUSAL_OR_NO_ORDER_GATE_FAILED"),
    (lambda p:p.update(model="SPY"),"PHASE3_IDENTITY_CAUSAL_OR_NO_ORDER_GATE_FAILED"),
    (lambda p:p.update(causal_boundary_verified=False),"PHASE3_IDENTITY_CAUSAL_OR_NO_ORDER_GATE_FAILED"),
    (lambda p:p.update(ready_mutation=True),"PHASE3_IDENTITY_CAUSAL_OR_NO_ORDER_GATE_FAILED"),
    (lambda p:p.update(outcome_source_read=True),"PHASE3_IDENTITY_CAUSAL_OR_NO_ORDER_GATE_FAILED"),
    (lambda p:p.update(paper_mutation=True),"PHASE3_IDENTITY_CAUSAL_OR_NO_ORDER_GATE_FAILED"),
    (lambda p:p.update(be_mutation=True),"PHASE3_IDENTITY_CAUSAL_OR_NO_ORDER_GATE_FAILED"),
    (lambda p:p.update(live_order_change=True),"PHASE3_IDENTITY_CAUSAL_OR_NO_ORDER_GATE_FAILED"),
])
def test_untrusted_phase3_cannot_generate_event(mutator,reason):
    p=phase3()
    mutator(p)
    assert derive("ACTIVE_MOVER",p=p)["blockers"]==[reason]

@pytest.mark.parametrize("mutator",[
    lambda c:c.update(symbol="BTCUSDT"),
    lambda c:c.update(market_context_id="MC-UNKNOWN"),
    lambda c:c.update(model="WRONG"),
    lambda c:c.update(context_complete=False),
    lambda c:c.update(causal_boundary_verified=False),
    lambda c:c.update(ready_mutation=True),
    lambda c:c.update(future_source_read=True),
    lambda c:c.update(outcome_source_read=True),
])
def test_untrusted_market_context_cannot_generate_event(mutator):
    c=market()
    mutator(c)
    assert derive("ACTIVE_MOVER",c=c)["blockers"]==[
        "MARKET_CONTEXT_IDENTITY_OR_CAUSAL_GATE_FAILED"
    ]

@pytest.mark.parametrize("name",[
    "rsi14","macd_hist","rsi_slope"
])
def test_missing_5m_momentum_fields_block(name):
    p=phase3()
    p["momentum_flow_guard"]["momentum_5m"][name]=None
    assert derive("ACTIVE_MOVER",p=p)["blockers"]==[
        "INDICATOR_OR_FLOW_MEASUREMENT_MISSING"
    ]

@pytest.mark.parametrize("name",[
    "macd_hist_slope","price_vs_ema13_pct","rsi14"
])
def test_missing_15m_momentum_fields_block(name):
    p=phase3()
    p["momentum_flow_guard"]["momentum_15m"][name]=None
    assert derive("ACTIVE_MOVER",p=p)["blockers"]==[
        "INDICATOR_OR_FLOW_MEASUREMENT_MISSING"
    ]

def test_taker_weak_even_when_price_extended_no_event():
    p=phase3()
    p["momentum_flow_guard"]["flow"]["taker_buy_ratio_1h"]=.32
    assert derive("ACTIVE_MOVER",p=p)["status"]=="NO_MULTI_FACTOR_PHASE_CONFIRMATION"

def test_rs_negative_even_if_rvol_and_momentum_positive_no_event():
    p=phase3()
    c=market(bullish=False)
    p["momentum_flow_guard"]["relative_strength"]={
        "rs_slope_15m_pp":-.7,"rs_slope_1h_pp":-1}
    assert derive("ACTIVE_MOVER",p=p,c=c)["facts"]==[]

def test_rvol_spike_with_bearish_macd_does_not_promote_extended():
    p=phase3()
    p["momentum_flow_guard"]["momentum_15m"]["macd_hist"]=-.1
    assert derive("ACTIVE_MOVER",p=p)["facts"]==[]

def test_no_rejection_on_taker_alone_without_confirmed_ll():
    p=phase3(price=1.08,stage="BEAR")
    p["structure"]["15m"]["latest_points"]=[]
    assert derive("POST_EXPANSION",p=p,c=market(bullish=False))["facts"]==[]

def test_no_failed_ignition_if_price_still_above_thesis_support():
    p=phase3(price=1.02,stage="BEAR")
    assert derive("EARLY_IGNITION",p=p,c=market(bullish=False))["facts"]==[]

def test_unconfirmed_thesis_anchor_fails_closed():
    p=phase3(price=.83,stage="BEAR")
    p["thesis_invalidation"]["anchor"]["confirmed_at"]=iso(5)
    assert derive("EARLY_IGNITION",p=p,c=market(bullish=False))["blockers"]==[
        "THESIS_ANCHOR_NOT_CAUSALLY_CONFIRMED"
    ]

def test_unconfirmed_future_pivot_fails_closed():
    p=phase3(price=.83,stage="BEAR")
    p["structure"]["15m"]["latest_points"][-1]["confirmed_at"]=iso(5)
    assert derive("EARLY_IGNITION",p=p,c=market(bullish=False))["blockers"]==[
        "PIVOT_CONFIRMATION_AFTER_CLOSED_BAR"
    ]

def test_old_ll_from_before_prior_stage_cannot_be_reused():
    p=phase3(price=.83,stage="BEAR")
    p["structure"]["15m"]["latest_points"][-1]["confirmed_at"]=iso(-6)
    assert derive("EARLY_IGNITION",p=p,c=market(bullish=False))["facts"]==[]

@pytest.mark.parametrize("cutoff",[
    "5m_closed_bar_cutoff_at","15m_closed_bar_cutoff_at"
])
def test_future_closed_candle_blocked(cutoff):
    p=phase3()
    p["source_cutoffs"][cutoff]=iso(5)
    assert derive("ACTIVE_MOVER",p=p)["blockers"]==["NONCAUSAL_STALE_OR_DUPLICATE_SOURCE"]

def test_context_future_cutoff_blocked():
    c=market()
    c["source_cutoffs"]["coin_closed_bar_cutoff_at"]=iso(5)
    assert derive("ACTIVE_MOVER",c=c)["blockers"]==["NONCAUSAL_STALE_OR_DUPLICATE_SOURCE"]

def test_stale_5m_candle_blocked():
    p=phase3()
    p["market_data_as_of"]=iso(-30)
    p["source_cutoffs"]["5m_closed_bar_cutoff_at"]=iso(-30)
    p["source_cutoffs"]["15m_closed_bar_cutoff_at"]=iso(-30)
    assert derive("ACTIVE_MOVER",p=p)["blockers"]==["NONCAUSAL_STALE_OR_DUPLICATE_SOURCE"]

def test_duplicate_same_closed_5m_bar_no_event():
    old=prior("ACTIVE_MOVER")
    old["last_source_close_time"]=iso()
    assert derive("ACTIVE_MOVER",old=old)["facts"]==[]

def test_foreign_opportunity_prior_stage_fails_closed():
    old=prior("ACTIVE_MOVER")
    old["opportunity_id"]="UO-OTHER"
    assert derive("ACTIVE_MOVER",old=old)["blockers"]==[
        "PRIOR_STAGE_IDENTITY_OR_AUTHORITY_INVALID"
    ]

def test_future_prior_stage_timestamp_fails_closed():
    old=prior("ACTIVE_MOVER")
    old["evaluated_at"]=iso(5)
    assert derive("ACTIVE_MOVER",old=old)["blockers"]==[
        "PRIOR_STAGE_TIMESTAMP_INVALID"
    ]

def test_injected_future_tp1_and_pnl_outcomes_ignored():
    p=phase3()
    c=market()
    expected=derive("ACTIVE_MOVER",p=p,c=c)
    p["future_tp1_first"]=True
    p["realized_pnl_usdt"]=9000000
    c["future_max_gain_pct"]=999
    assert derive("ACTIVE_MOVER",p=p,c=c)==expected

def test_payloads_not_mutated_by_adapter():
    p=phase3()
    c=market()
    old=prior("ACTIVE_MOVER")
    pp,cc,oo=deepcopy(p),deepcopy(c),deepcopy(old)
    derive("ACTIVE_MOVER",p=p,c=c,old=old)
    assert (p,c,old)==(pp,cc,oo)


def test_actual_phase3_owner_momentum_flow_producer_contract_keys():
    import pandas as pd
    from screener_v33.spot_v4.unified_invalidation_research_v1 import (
        _momentum_snapshot,_flow_snapshot,_classify_momentum_flow_guard,
    )
    closes=[.9+(i*.005)+(i%6)*.0007 for i in range(100)]
    frame=pd.DataFrame({
        "close":closes,
        "quote_volume":[2000.+i for i in range(100)],
        "taker_buy_quote":[1200.+i*.3 for i in range(100)],
    })
    m5=_momentum_snapshot(frame)
    m15=_momentum_snapshot(frame)
    flow=_flow_snapshot(frame)
    guard=_classify_momentum_flow_guard(
        momentum5=m5,momentum15=m15,flow=flow,
        relative_strength={
            "rs_slope_15m_pp":.7,
            "rs_slope_1h_pp":1.0,
            "coin_vs_btc_1h_pct_points":1.1,
        },
    )
    assert guard["policy"]=="FRESH_ENTRY_MOMENTUM_FLOW_GUARD_V1"
    assert guard["closed_bar_only"] is True
    assert guard["momentum_5m"]["available"] is True
    assert guard["momentum_15m"]["closed_bar_only"] is True
    assert guard["flow"]["available"] is True
    assert guard["flow"]["closed_bar_only"] is True
    assert guard["relative_strength"]["rs_slope_15m_pp"]==.7
    assert guard["relative_strength"]["rs_slope_1h_pp"]==1.0
    # Preserve the real producer's feature contract for the adapter.
    p=phase3()
    p["momentum_flow_guard"]=guard
    result=derive("ACTIVE_MOVER",p=p)
    assert result["decision_authority"]=="NONE"
    assert result["ready_mutation"] is False


def test_btc_riskoff_blocks_expansion_even_with_bullish_flow_and_rs():
    c=market()
    c["btc"]["btc_stress_state"]="RISK_OFF"
    assert derive("ACTIVE_MOVER",c=c)["facts"]==[]


def test_expansion_requires_distance_from_base_not_just_high():
    p=phase3(price=1.4)
    old=prior("ACTIVE_MOVER")
    old["base_support"]=1.19
    out=derive("ACTIVE_MOVER",p=p,old=old)
    assert out["status"]=="NO_MULTI_FACTOR_PHASE_CONFIRMATION"


def test_rsi_overbought_by_itself_is_not_expansion():
    p=phase3()
    p["momentum_flow_guard"]["flow"]["rvol_1h_vs_prior3h"]=.7
    assert p["momentum_flow_guard"]["momentum_15m"]["rsi14"]>70
    assert derive("ACTIVE_MOVER",p=p)["facts"]==[]


def test_missing_confirmed_ll_blocks_failed_ignition_even_with_price_below_support():
    p=phase3(price=.83,stage="BEAR")
    p["structure"]["15m"]["latest_points"][-1]["label"]="HL"
    assert derive("EARLY_IGNITION",p=p,c=market(bullish=False))["facts"]==[]


def test_no_failure_from_bearish_rsi_alone_if_flow_still_bullish():
    p=phase3(price=.83,stage="BEAR")
    p["momentum_flow_guard"]["flow"]["taker_buy_ratio_1h"]=.65
    assert derive("EARLY_IGNITION",p=p,c=market(bullish=False))["facts"]==[]


def test_invalid_taker_ratio_above_one_blocked():
    p=phase3()
    p["momentum_flow_guard"]["flow"]["taker_buy_ratio_1h"]=1.5
    assert derive("ACTIVE_MOVER",p=p)["blockers"]==[
        "INVALID_MOMENTUM_OR_TAKER_BOUNDS"
    ]


def test_missing_market_relative_strength_blocks_downgrade():
    p=phase3(price=.83,stage="BEAR")
    c=market(bullish=False)
    c["relative_strength"]["relative_strength_complete"]=False
    assert derive("EARLY_IGNITION",p=p,c=c)["blockers"]==[
        "RELATIVE_STRENGTH_MISSING_OR_SOURCE_MISMATCH"
    ]



@pytest.mark.parametrize("field",["paper_mutation","be_mutation","live_order_change"])
def test_market_context_no_order_contract(field):
    context=market()
    context[field]=True
    assert derive("ACTIVE_MOVER",c=context)["blockers"]==[
        "MARKET_CONTEXT_IDENTITY_OR_CAUSAL_GATE_FAILED"
    ]


def test_phase3_execution_effect_cannot_advance_stage():
    p=phase3()
    p["execution_effect"]="TRADE"
    assert derive("ACTIVE_MOVER",p=p)["facts"]==[]


def test_prior_be_mutation_cannot_advance_stage():
    old=prior("ACTIVE_MOVER")
    old["be_mutation"]=True
    assert derive("ACTIVE_MOVER",old=old)["facts"]==[]


def test_actual_phase2_market_context_id_is_snapshot_scoped_and_l34_fails_safe():
    from screener_v33.spot_v4.unified_market_context_v1 import _snapshot_id
    one=_snapshot_id(OPP["opportunity_id"],T-timedelta(minutes=15))
    two=_snapshot_id(OPP["opportunity_id"],T)
    assert one != two
    old=prior("ACTIVE_MOVER")
    old["market_context_id"]=one
    p=phase3()
    p["market_context_id"]=two
    context=market()
    context["market_context_id"]=two
    current_opp=dict(OPP,market_context_id=two)
    out=derive_movement_phase_facts_v1(
        current_opp,p,context,old,evaluated_at=iso(1)
    )
    assert out["facts"]==[]
    assert out["blockers"]==["PRIOR_STAGE_IDENTITY_OR_AUTHORITY_INVALID"]



def test_weak_btc_blocks_positive_extension_despite_flow():
    c=market()
    c["btc"]["btc_stress_state"]="WEAK"
    assert derive("ACTIVE_MOVER",c=c)["facts"]==[]


def test_missing_btc_context_does_not_fail_open_bullish():
    c=market()
    c.pop("btc")
    assert derive("ACTIVE_MOVER",c=c)["blockers"]==[
        "BTC_CONTEXT_STATE_OR_COMPLETENESS_INVALID"
    ]


def test_incomplete_btc_context_does_not_fail_open():
    c=market()
    c["btc"]["btc_context_complete"]=False
    assert derive("ACTIVE_MOVER",c=c)["blockers"]==[
        "BTC_CONTEXT_STATE_OR_COMPLETENESS_INVALID"
    ]


def test_btc_closed_bar_from_future_rejected():
    c=market()
    c["source_cutoffs"]["btc_closed_bar_cutoff_at"]=iso(10)
    assert derive("ACTIVE_MOVER",c=c)["blockers"]==[
        "NONCAUSAL_STALE_OR_DUPLICATE_SOURCE"
    ]


def test_btc_stale_source_rejected():
    c=market()
    c["source_cutoffs"]["btc_closed_bar_cutoff_at"]=iso(-30)
    assert derive("ACTIVE_MOVER",c=c)["blockers"]==[
        "NONCAUSAL_STALE_OR_DUPLICATE_SOURCE"
    ]


def test_usdt_d_future_source_not_consumed():
    c=market()
    c["source_cutoffs"]["usdt_d_sample_at"]=iso(15)
    assert derive("ACTIVE_MOVER",c=c)["blockers"]==[
        "NONCAUSAL_STALE_OR_DUPLICATE_SOURCE"
    ]


def test_usdt_d_telemetry_absence_not_automatically_entry_blocking():
    c=market()
    c["source_cutoffs"]["usdt_d_sample_at"]=None
    out=derive("ACTIVE_MOVER",c=c)
    assert out["facts"][0]["event_kind"]=="EXPANSION_EXTENDED"
    assert out["facts"][0]["source_cutoffs"]["usdt_d_sample"] is None
    assert out["facts"][0]["decision_authority"]=="NONE"


def test_phase_receipt_preserves_btc_source_provenance():
    out=derive("ACTIVE_MOVER")
    fact=out["facts"][0]
    assert fact["source_cutoffs"]["btc"]==iso()
    assert fact["source_cutoffs"]["usdt_d_sample"]==iso(-2)
