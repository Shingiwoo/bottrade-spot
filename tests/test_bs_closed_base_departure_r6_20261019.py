from __future__ import annotations
from copy import deepcopy
from datetime import timedelta
from pathlib import Path
import json

import pandas as pd
import pytest

from research.bs_closed_base_departure_r6 import (
    HYPOTHESES, MODEL, SAFETY, TFS, Hypothesis, _slice_research,
    audit_base_demand_at_t0, closed_spot_ohlcv,
)

ROOT=Path(__file__).resolve().parents[1]
FIX=ROOT/"research/fixtures/bs_r6_base_departure_four_original_ready_20261019.json"
GEN="R6-SYNTHETIC"
START=pd.Timestamp("2026-10-15T08:00:00Z")

def candles(tf="5m",length=100):
    step=300000 if tf=="5m" else 60000
    t=int(START.timestamp()*1000)
    b=[]
    for i in range(length):
        o,h,l,c,q=100.,101.,99.,100.,100.
        if 80<=i<=82:
            o,h,l,c,q=100.1,100.2,99.8,100.,100.
        if i==83:
            o,h,l,c,q=100.15,103.5,100.,103.,290.
        if i>=84:
            o,h,l,c,q=102.,102.4,101.6,102.,100.
        b.append([t+i*step,str(o),str(h),str(l),str(c),"100",
                  t+(i+1)*step-1,str(q),2,"0","0","0"])
    return b

def frame(tf="5m"):
    raw=candles(tf)
    ready=pd.Timestamp(int(raw[-1][6]),unit="ms",tz="UTC")
    return closed_spot_ohlcv(raw,timeframe=tf,t0=ready,generation_id=GEN)

def r5(t0,entry="103.5",sl="99.2",support=None):
    return {
        "model":"BS_R5_ENTRY_SL_STRUCTURE_CONTEXT_V1",
        "symbol":"TESTUSDT","signal_id":"BSP-TEST","generation_id":GEN,
        "opportunity_id":"OP-TEST","plan_hash":"HASH","ready_at":t0.isoformat(),
        "original_entry_reference":entry,"original_execution_sl":sl,
        "support_zone":support,
    }

def run(df=None,profile=None,record=None,tf="5m"):
    f=df if df is not None else frame(tf)
    rec=record or r5(f.iloc[-1]["close_time"])
    return audit_base_demand_at_t0(
        original_r5=rec,closed_child_frames={tf:f},
        profile=profile or HYPOTHESES[1],
    )

def test_true_closed_base_with_two_separated_lows_and_displacement():
    result=run()
    assert result["demand_zone_status"]=="UNVERIFIED_PRICE_VOLUME_DEPARTURE_ORIGIN_CANDIDATE"
    assert result["basing_area_status"]=="RESEARCH_CLOSED_BASE_CANDIDATE"
    assert result["candidate_tf"]=="5m"
    assert result["base_candidate"]["departure_quote_volume_ratio"]>=HYPOTHESES[1].departure_quote_volume_multiplier
    assert result["base_candidate"]["separated_low_touch_count"]>=2
    assert result["risk_band_is_not_demand_proof"] is True
    assert not result["safety"]["demand_flow_certified"]

def test_research_demands_base_with_separated_low_touches():
    f=frame()
    f.loc[80:82,"low"]=[100.0,99.8,100.0]
    bases,departures=_slice_research(f,HYPOTHESES[1])
    assert not any(x["base_start_at"]==f.iloc[80]["open_time"].isoformat() for x in departures)

def test_no_displacement_is_not_demonstrated_demand():
    f=frame()
    f.loc[83,["close","high","quote_volume"]]=[100.1,100.3,100.]
    _,dep=_slice_research(f,HYPOTHESES[1])
    assert not any(x["base_start_at"]==f.iloc[80]["open_time"].isoformat() for x in dep)

def test_weak_quote_volume_not_demand_deviation():
    f=frame()
    f.loc[83,"quote_volume"]=105.
    _,dep=_slice_research(f,HYPOTHESES[1])
    assert not any(x["base_start_at"]==f.iloc[80]["open_time"].isoformat() for x in dep)

def test_invalidation_after_departure_cannot_be_active_demand_origin():
    f=frame()
    f.loc[95,["open","low","close","high"]]=[99.,98.,98.7,100.]
    _,dep=_slice_research(f,HYPOTHESES[1])
    found=[x for x in dep if x["base_start_at"]==f.iloc[80]["open_time"].isoformat()]
    assert len(found)==1
    assert found[0]["invalidated_after_departure"] is True

def test_fallback_to_one_minute_when_five_has_no_evidence():
    f5=frame()
    # Monotonic price advance with no compressing 3-bar base in 5m.
    import numpy as np
    trend=100.+np.arange(len(f5),dtype=float)
    f5["low"]=trend
    f5["high"]=trend+.4
    f5["open"]=trend+.2
    f5["close"]=trend+.2
    f5["quote_volume"]=100.
    f1=frame("1m")
    r=r5(f5.iloc[-1]["close_time"])
    # The 1m series must end at the same frozen T0; otherwise stale is explicit.
    f1=f1.copy()
    shift=f5.iloc[-1]["close_time"]-f1.iloc[-1]["close_time"]
    f1["open_time"]+=shift
    f1["close_time"]+=shift
    result=audit_base_demand_at_t0(original_r5=r,
                    closed_child_frames={"5m":f5,"1m":f1},profile=HYPOTHESES[1])
    assert result["candidate_tf"]=="1m"
    assert result["timeframes_checked"][0]["state"]=="NO_BASE_EVIDENCE"

def test_outcome_never_affects_detection():
    f=frame()
    original=r5(f.iloc[-1]["close_time"])
    first=run(f,record=original)
    original["future_SL_FIRST"]="LOSS"
    original["future_TP1_FIRST"]="WIN"
    assert first==run(f,record=original)

def test_candle_after_original_T0_rejected():
    f=frame()
    rec=r5(f.iloc[-2]["close_time"])
    with pytest.raises(ValueError,match="FUTURE_OR_DUPLICATE_CANDLES"):
        run(f,record=rec)

def test_wrong_generation_fails_no_cross_signal_join():
    f=frame()
    f.loc[80,"generation_id"]="WRONG"
    with pytest.raises(ValueError,match="CANDLE_SOURCE_PROVENANCE_MISMATCH"):
        run(f)

def test_gapped_source_rejected():
    f=frame().drop(index=31).reset_index(drop=True)
    with pytest.raises(ValueError,match="NONCONTIGUOUS_CHILD_SOURCE"):
        run(f)

def test_future_public_bar_excluded_from_5m_ohlcv():
    bars=candles("5m")
    cutoff=pd.Timestamp(int(bars[89][6]),unit="ms",tz="UTC")
    first=closed_spot_ohlcv(bars,timeframe="5m",t0=cutoff,generation_id=GEN)
    bars[98][4]="1000000"
    second=closed_spot_ohlcv(bars,timeframe="5m",t0=cutoff,generation_id=GEN)
    assert first.equals(second)
    assert len(second)==90

def test_quote_volume_forgery_or_missing_fails():
    bars=candles()
    bars[80][7]="nan"
    with pytest.raises(ValueError,match="INVALID_SPOT_QUOTE_VOLUME"):
        closed_spot_ohlcv(bars,timeframe="5m",
                         t0=pd.Timestamp(int(bars[-1][6]),unit="ms",tz="UTC"),
                         generation_id=GEN)
    bars=candles()
    bars[40]=bars[40][:7]
    with pytest.raises(ValueError,match="BINANCE_QUOTE_VOLUME_REQUIRED"):
        closed_spot_ohlcv(bars,timeframe="5m",
                         t0=pd.Timestamp(int(bars[-1][6]),unit="ms",tz="UTC"),
                         generation_id=GEN)

def test_no_original_support_receipt_does_not_prevent_base_study():
    r=run()
    assert r["source_support_zone_overlap"] is None
    assert r["trade_ready_action"]=="NONE"

def test_entry_and_sl_base_relation_are_descriptive_not_veto():
    f=frame()
    o=run(f,record=r5(f.iloc[-1]["close_time"],entry="98.5",sl="98.1"))
    assert o["entry_position_vs_base"]=="BELOW_BASE"
    assert o["sl_position_vs_base"]=="BELOW_BASE"
    assert o["entry_sl_spans_entire_base"] is False
    assert o["trade_ready_action"]=="NONE"

def test_preregistered_sensitivity_not_price_outcome_optimized():
    assert [x.name for x in HYPOTHESES]==[
        "HYPOTHESIS_TIGHT_UNCALIBRATED","HYPOTHESIS_MID_UNCALIBRATED",
        "HYPOTHESIS_WIDE_UNCALIBRATED",
    ]
    with pytest.raises(ValueError,match="BAD_PREREGISTERED_RESEARCH_HYPOTHESIS"):
        Hypothesis("TAMPER",3,15,3,2).checked()

def test_real_original_four_receipts_are_asof_and_uncertified():
    d=json.loads(FIX.read_text())
    assert d["model"]==MODEL and d["cohort_size"]==4
    assert d["no_future_outcome_access"] and d["no_stop_or_ready_changes"]
    assert len({x["signal_id"] for x in d["rows"]})==4
    mid="HYPOTHESIS_MID_UNCALIBRATED"
    by_symbol={x["symbol"]:x for x in d["rows"]}
    assert set(by_symbol)=={"GMXUSDT","GTCUSDT","AMPUSDT","EDUUSDT"}
    assert by_symbol["GMXUSDT"]["hypotheses"][mid]["minutes_since_candidate_evidence_at_t0"]>140
    assert by_symbol["GTCUSDT"]["hypotheses"][mid]["entry_position_vs_base"]=="BELOW_BASE"
    assert by_symbol["AMPUSDT"]["hypotheses"][mid]["entry_sl_spans_entire_base"] is True
    assert by_symbol["EDUUSDT"]["hypotheses"][mid]["sl_position_vs_base"]=="INSIDE_BASE"
    for z in d["rows"]:
        assert not z["demand_certified"]
        assert not z["original_sl_modified"]
        assert z["no_basing_trade_veto"]
        for tf,receipt in z["closed_market_source"].items():
            assert pd.Timestamp(receipt["last_closed_at"])<=pd.Timestamp(z["ready_at"])
            assert len(receipt["raw_public_response_sha256"])==64

def test_safety_hard_block_no_trade_policy_or_demand_certification():
    assert TFS==("5m","1m")
    assert SAFETY["authority"]=="RESEARCH_ONLY"
    for key in ("ready_mutation","paper_mutation","telegram_mutation","be_mutation",
                "live_order_change","stop_widening","new_demand_canonical_owner",
                "no_basing_entry_veto","demand_flow_certified",
                "calibration_uses_trade_outcomes"):
        assert SAFETY[key] is False
