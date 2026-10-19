from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timezone, timedelta
from pathlib import Path
from unittest.mock import patch
import json
import pytest
import pandas as pd

from research.bs_coin_structure_regime_s6 import (
    ResearchGeometryProfile, TF_MINUTES, classify_coin_structure,
)
from research.bs_three_ranging_tf_fallback_r4 import (
    MODEL, OWNER_TF, TF_ORDER, RANGES, SAFETY, _profile_for_tf,
    asof_spot_klines, scan_fast_three_ranges,
)

ROOT = Path(__file__).resolve().parents[1]
RECEIPT = ROOT/"research/fixtures/bs_three_ranging_fallback_r4_real_samples_20261019.json"
BASE = ResearchGeometryProfile(
    "EXPERIMENTAL_R1_MID_NOT_CALIBRATED",3,.03,.04,.8,.4,1,5,
)
GEN="R4_CLOSED_SOURCE_TEST"
T0=datetime(2026,10,15,tzinfo=timezone.utc)

def raw(tf="1m", count=90):
    minutes={"1m":1,"5m":5,"15m":15}[tf]
    ms=int(T0.timestamp()*1000)
    step=minutes*60_000
    return [
       [ms+i*step, "10.2","10.5","10.0","10.2","1",
        ms+(i+1)*step-1, "1",2,"0","0","0"] for i in range(count)
    ]

def frame(tf, count=90):
    bars=raw(tf,count)
    return asof_spot_klines(
        bars,timeframe=tf,decision_cutoff=pd.Timestamp(bars[-1][6],unit="ms",tz="UTC"),
        generation_id=GEN,
    )


def stub(tf, valid=False, label=None, reason=None):
    return {
        "timeframe":tf, "valid":valid, "ranging_candidate":label,
        "reason":reason or ("CLOSED_CORRIDOR_CONSISTENT_AT_T0" if valid else
                            "NO_THREE_RANGE_GEOMETRIC_CANDIDATE"),
    }


def scan(mocked, available=("15m","5m","1m")):
    dummy=frame("1m")
    source={tf:dummy for tf in available}
    with patch("research.bs_three_ranging_tf_fallback_r4._tf_observation",
               side_effect=lambda **k: mocked[k["tf"]]) as call:
        out=scan_fast_three_ranges(
            symbol="AMPUSDT",generation_id=GEN,
            decision_cutoff="2026-10-16T00:00:00Z",
            closed_by_tf=source,profile=BASE,
        )
    return out,call.call_count


def test_prefer_15m_and_do_not_inspect_5m_1m_when_owner_range_valid():
    d={"15m":stub("15m",True,"HORIZONTAL_RANGE")}
    out,n=scan(d)
    assert out["range_found"]
    assert out["range_source_tf"]=="15m"
    assert out["range_type"]=="HORIZONTAL_RANGE"
    assert not out["range_is_local_child"]
    assert n==1
    assert out["unchecked_after_first_valid_tf"]==["5m","1m"]


def test_fallback_to_5m_after_nonvalid_15m_even_if_15m_has_invalidated_candidate():
    d={"15m":stub("15m",False,"DESCENDING_CHANNEL","LATEST_PRICE_OUTSIDE_LOCAL_CORRIDOR"),
       "5m":stub("5m",True,"ASCENDING_CHANNEL")}
    out,n=scan(d)
    assert n==2
    assert out["range_source_tf"]=="5m"
    assert out["range_type"]=="ASCENDING_CHANNEL"
    assert out["owner_tf_structure"]==OWNER_TF
    assert out["owner_tf_overridden"] is False
    assert out["range_is_local_child"] is True


def test_fallback_to_1m_only_after_15m_and_5m_not_valid():
    d={"15m":stub("15m"),"5m":stub("5m"),
       "1m":stub("1m",True,"DESCENDING_CHANNEL")}
    out,n=scan(d)
    assert n==3
    assert out["range_source_tf"]=="1m"
    assert out["range_type"]=="DESCENDING_CHANNEL"
    assert out["canonical_ready_allowed"] is False


def test_no_valid_range_is_not_a_trade_skip_or_wait():
    d={tf:stub(tf) for tf in TF_ORDER}
    out,n=scan(d)
    assert n==3
    assert out["range_validity_status"]=="NO_VALID_RANGE"
    assert out["range_source_tf"] is None
    assert out["range_type"] is None
    assert out["range_found"] is False
    assert out["no_valid_range_trade_action"]=="NONE"


def test_source_not_supplied_is_explicit_and_no_forced_range():
    d={"5m":stub("5m")}
    out,n=scan(d,available=("5m",))
    assert out["range_validity_status"]=="NO_VALID_RANGE"
    assert out["checked_timeframes"][0]["reason"]=="SOURCE_NOT_SUPPLIED"
    assert out["checked_timeframes"][2]["reason"]=="SOURCE_NOT_SUPPLIED"


def test_tf_order_immutable_and_three_labels_only():
    assert TF_ORDER==("15m","5m","1m")
    assert RANGES=={"HORIZONTAL_RANGE","ASCENDING_CHANNEL","DESCENDING_CHANNEL"}
    assert TF_MINUTES["1m"]==1


@pytest.mark.parametrize("tf,mul",(("15m",1),("5m",1/3),("1m",1/15)))
def test_threshold_normalized_to_equivalent_15m_duration(tf,mul):
    p=_profile_for_tf(BASE,tf)
    assert p.flat_slope_pct_per_bar==pytest.approx(BASE.flat_slope_pct_per_bar*mul)
    assert p.parallel_tolerance_pct_per_bar==pytest.approx(BASE.parallel_tolerance_pct_per_bar*mul)
    assert p.min_touch_per_side==BASE.min_touch_per_side
    assert p.max_anchor_residual_pct==BASE.max_anchor_residual_pct
    assert p.min_corridor_width_pct==BASE.min_corridor_width_pct


def test_future_outcome_candle_is_excluded_before_price_parse():
    candles=raw("1m",120)
    cutoff=pd.Timestamp(candles[99][6],unit="ms",tz="UTC")
    before=asof_spot_klines(candles,timeframe="1m",
                            decision_cutoff=cutoff,generation_id=GEN)
    candles[118][2]="NOT_AN_OHLC_PRICE"
    after=asof_spot_klines(candles,timeframe="1m",
                           decision_cutoff=cutoff,generation_id=GEN)
    assert len(after)==100
    assert before.equals(after)


def test_current_unclosed_1m_cannot_confirm_latest_pivot():
    candles=raw("1m",100)
    cutoff=pd.Timestamp(candles[-1][0],unit="ms",tz="UTC")
    df=asof_spot_klines(candles,timeframe="1m",decision_cutoff=cutoff,generation_id=GEN)
    assert len(df)==99
    assert df.iloc[-1]["close_time"]<=cutoff


def test_gap_rejected_instead_of_falsely_valid_child():
    candles=raw("1m",100)
    del candles[30]
    with pytest.raises(ValueError,match="GAPPED_CANDLES_NEED_EXPLICIT_EVIDENCE"):
        asof_spot_klines(candles,timeframe="1m",
                          decision_cutoff="2026-10-16T00:00:00Z",generation_id=GEN)


def test_corrupt_15m_generation_not_hidden_by_5m_fallback():
    f15=frame("15m")
    f5=frame("5m")
    f15.loc[4,"generation_id"]="WRONG"
    with pytest.raises(ValueError,match="CANDLE_GENERATION_MISMATCH"):
        scan_fast_three_ranges(symbol="AMPUSDT",generation_id=GEN,
              decision_cutoff="2026-10-16T00:00:00Z",
              closed_by_tf={"15m":f15,"5m":f5},profile=BASE)


def test_explicit_1m_is_research_only_even_on_valid_replay():
    assert not SAFETY["micro_1m_ready_authority"]
    assert not SAFETY["canonical_parent_replacement"]
    assert not SAFETY["no_valid_range_is_trade_veto"]
    assert all(SAFETY[k] is False for k in (
        "ready_mutation","paper_mutation","telegram_mutation",
        "be_mutation","live_order_change","stop_widening",
        "market_outcome_used" if "market_outcome_used" in SAFETY else "selection_uses_outcome",
    ))


def test_replay_public_samples_immutable_identity_and_first_valid_tf():
    data=json.loads(RECEIPT.read_text())
    assert data["model"]==MODEL
    assert data["cohort_count"]==4
    assert data["no_post_ready_outcome_read"]
    assert data["timeframes_order"]==list(TF_ORDER)
    assert len({x["signal_id"] for x in data["rows"]})==4
    actual={x["symbol"]:x for x in data["rows"]}
    mid="EXPERIMENTAL_R1_MID_NOT_CALIBRATED"
    assert set(actual)=={"GMXUSDT","AMPUSDT","EDUUSDT","LDOUSDT"}
    assert (actual["AMPUSDT"]["profiles"][mid]["range_source_tf"],
            actual["AMPUSDT"]["profiles"][mid]["range_type"])==("1m","ASCENDING_CHANNEL")
    assert actual["GMXUSDT"]["profiles"][mid]["range_validity_status"]=="NO_VALID_RANGE"
    assert actual["EDUUSDT"]["profiles"][mid]["range_validity_status"]=="NO_VALID_RANGE"
    assert (actual["LDOUSDT"]["profiles"][mid]["range_source_tf"],
            actual["LDOUSDT"]["profiles"][mid]["range_type"])==("15m","HORIZONTAL_RANGE")
    assert all(x["source_tv_pine_parity_certified"] is False for x in data["rows"])
    for row in data["rows"]:
        for tf,source in row["source_frames"].items():
            assert len(source["raw_response_sha256"])==64
            assert pd.Timestamp(source["last_closed_at"])<=pd.Timestamp(row["ready_at"])
        assert all(x["range_validity_status"] in ("VALID","NO_VALID_RANGE")
                   for x in row["profiles"].values())


def test_amp_local_1m_range_is_observed_for_six_closed_minutes_not_parent_15m():
    data=json.loads(RECEIPT.read_text())
    row=next(r for r in data["rows"] if r["symbol"]=="AMPUSDT")
    mid=row["profiles"]["EXPERIMENTAL_R1_MID_NOT_CALIBRATED"]
    assert [r["timeframe"] for r in mid["checked_timeframes"]]==["15m","5m","1m"]
    item=mid["checked_timeframes"][-1]
    assert item["valid"] is True
    assert item["post_confirmation_closed_bars"]==6
    assert item["breach_count"]==0
    assert item["position_fraction"]==pytest.approx(.7657009)
    assert item["last_both_boundaries_known_at"]<row["ready_at"]


def test_three_experimental_profiles_not_trained_on_sl_or_tp_outcomes():
    data=json.loads(RECEIPT.read_text())
    for row in data["rows"]:
        assert len(row["profiles"])==3
        assert all(p["range_validity_status"]=="VALID" for p in row["profiles"].values()) if row["symbol"]=="AMPUSDT" else True
        assert all(p["range_validity_status"]=="NO_VALID_RANGE" for p in row["profiles"].values()) if row["symbol"] in ("GMXUSDT","EDUUSDT") else True
        assert "first_hit" not in str(row).lower()
