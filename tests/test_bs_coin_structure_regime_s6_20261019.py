from __future__ import annotations

import pandas as pd
import pytest
from datetime import timedelta

from research.bs_coin_structure_regime_s6 import (
    ResearchGeometryProfile, SAFETY, classify_coin_structure,
)

GEN = "s6-source-generation"
TF = "15m"
T0 = pd.Timestamp("2026-10-10T00:00:00Z")
HIGHS = (20, 60, 100)
LOWS = (40, 80, 120)


def profile(**overrides):
    params = dict(
        profile_id="EXPERIMENTAL_S6_SYNTHETIC_PREREG_1",
        min_touch_per_side=3,
        flat_slope_pct_per_bar=0.015,
        parallel_tolerance_pct_per_bar=0.02,
        max_anchor_residual_pct=0.2,
        min_corridor_width_pct=0.5,
        min_separation_bars=10,
        event_freshness_bars=5,
    )
    params.update(overrides)
    return ResearchGeometryProfile(**params)


def fixture(upper_slope=0., lower_slope=0., n=151, upper_intercept=12.,
            lower_intercept=8.):
    bars = []
    for i in range(n):
        t = T0.to_pydatetime() + timedelta(minutes=i*15)
        hi = upper_intercept+upper_slope*i
        lo = lower_intercept+lower_slope*i
        assert hi > lo, (i, hi, lo)
        mid = (hi+lo)/2
        h = mid+0.15
        l = mid-0.15
        if i in HIGHS:
            h = hi
        if i in LOWS:
            l = lo
        bars.append({
            "open_time": t,
            "close_time": t + timedelta(minutes=15, milliseconds=-1),
            "open": mid, "high": h, "low": l, "close": mid,
            "is_closed": True, "source_version": "S6_SYNTHETIC_CLOSED_V1",
            "generation_id": GEN,
        })
    frame = pd.DataFrame(bars)
    receipts = []
    for idx in HIGHS + LOWS:
        conf = idx+5
        if conf >= n:
            continue
        kind = "HIGH" if idx in HIGHS else "LOW"
        receipts.append({
            "kind": kind, "price": float(frame.iloc[idx]["high" if kind=="HIGH" else "low"]),
            "pivot_time": frame.iloc[idx]["open_time"].isoformat(),
            "available_at": frame.iloc[conf]["close_time"].isoformat(),
            "source_tf": TF, "generation_id": GEN,
            "source_version": "S6_SYNTHETIC_ANCHOR_V1",
            "right_bars": 5, "confirmation": "CONFIRMED_5X5",
        })
    return frame, receipts


def run(upper, lower, *, size=151, receipts=None, frame=None,
        test_profile=None, cutoff=None, **kwargs):
    if frame is None:
        frame, seeded = fixture(upper, lower, n=size)
    else:
        seeded = fixture(upper, lower)[1]
    return classify_coin_structure(
        symbol="AMPUSDT", timeframe=TF, generation_id=GEN,
        decision_cutoff=cutoff or frame.iloc[-1]["close_time"],
        closed_bars=frame,
        confirmed_anchors=seeded if receipts is None else receipts,
        profile=test_profile or profile(),
        **kwargs,
    )


@pytest.mark.parametrize(("up","down","expected"),[
    (0,0,"HORIZONTAL_RANGE"),
    (.015,.015,"ASCENDING_CHANNEL"),
    (-.015,-.015,"DESCENDING_CHANNEL"),
    (0,.015,"ASCENDING_TRIANGLE"),
    (-.015,0,"DESCENDING_TRIANGLE"),
    (-.012,.012,"SYMMETRICAL_COMPRESSION"),
    (.012,-.012,"EXPANDING_STRUCTURE"),
    (.020,.012,"ASCENDING_TREND"),
    (-.020,-.012,"DESCENDING_TREND"),
])
def test_measured_coin_geometry_not_one_microlabel(up,down,expected):
    result = run(up,down)
    assert result["primary_regime"] == expected
    assert result["authority"] == "RESEARCH_ONLY"
    assert result["global_market_regime_evaluated"] is False
    assert result["geometry"]["upper"]["touch_count"] == 3
    assert result["geometry"]["lower"]["touch_count"] == 3
    assert result["confidence"].startswith("OBSERVATIONAL_")


def test_lh_hl_compression_not_relabelled_horizontal_range():
    result=run(-.012,.012)
    assert result["primary_regime"] == "SYMMETRICAL_COMPRESSION"
    assert result["geometry"]["upper"]["slope_pct_per_bar"] < 0
    assert result["geometry"]["lower"]["slope_pct_per_bar"] > 0
    assert result["geometry"]["width_slope_pct_per_bar"] < 0


def test_single_5m_bullish_micro_does_not_authorize_15m_or_ready():
    f,p=fixture()
    result=run(0,0,frame=f,receipts=p)
    assert result["primary_regime"] == "HORIZONTAL_RANGE"
    assert "READY" in result["does_not_set"]
    for k in ("ready_mutation","canonical_structure_replacement","paper_mutation",
              "macro_regime_mutation","live_order_change"):
        assert SAFETY[k] is False
    with pytest.raises(ValueError,match="GAPPED_CANDLES_NEED_EXPLICIT_EVIDENCE"):
        classify_coin_structure(
            symbol="AMPUSDT",timeframe="1m",generation_id=GEN,
            decision_cutoff=f.iloc[-1]["close_time"],closed_bars=f,
            confirmed_anchors=p,profile=profile(),
        )


def test_insufficient_independent_highs_cannot_emit_range():
    f,pts=fixture()
    keep=[p for p in pts if p["pivot_time"] != f.iloc[100]["open_time"].isoformat()]
    res=run(0,0,frame=f,receipts=keep)
    assert res["primary_regime"] == "UNKNOWN"
    assert res["evidence"]["upper_touch_count"] == 2
    assert res["confidence"] == "INSUFFICIENT_GEOMETRY"


def test_anchor_unavailable_until_fifth_right_closed_bar():
    f,pts=fixture()
    cutoff=f.iloc[124]["close_time"]
    res=run(0,0,frame=f,receipts=pts,cutoff=cutoff)
    assert res["evidence"]["lower_touch_count"] == 2
    assert res["primary_regime"] == "UNKNOWN"
    assert any(x["reason"] == "NOT_YET_AVAILABLE_AT_T0"
               for x in res["evidence"]["excluded_future_anchor_receipts"])
    after=run(0,0,frame=f,receipts=pts,cutoff=f.iloc[125]["close_time"])
    assert after["primary_regime"] == "HORIZONTAL_RANGE"


def test_future_bad_candle_does_not_poison_asof_prefix():
    f,p=fixture()
    cutoff=f.iloc[130]["close_time"]
    baseline=run(0,0,frame=f.iloc[:131],receipts=p,cutoff=cutoff)
    f.loc[145,"high"]=float("nan")
    now=run(0,0,frame=f,receipts=p,cutoff=cutoff)
    assert baseline["geometry"] == now["geometry"]
    assert baseline["primary_regime"] == now["primary_regime"]


def test_crossed_line_not_claimed_as_valid_channel():
    f,p=fixture(0,0)
    # Each candle remains individually valid. The extrapolated boundaries
    # from historical high/low anchors cross *later* at the T0 projection.
    for idx in HIGHS:
        f.loc[idx,"high"]=12.-.018*idx
    for idx in LOWS:
        lo=8.+.018*idx
        f.loc[idx,"low"]=lo
        if f.loc[idx,"open"] < lo:
            f.loc[idx,"open"]=lo+.1
            f.loc[idx,"close"]=lo+.1
            f.loc[idx,"high"]=lo+.2
    for receipt in p:
        idx = int((pd.Timestamp(receipt["pivot_time"])-T0).total_seconds()/900)
        receipt["price"]=float(f.loc[idx,"high" if receipt["kind"]=="HIGH" else "low"])
    result=run(0,0,frame=f,receipts=p)
    assert result["primary_regime"] == "UNKNOWN"
    assert result["geometry"]["intersection_or_degenerate"] is True
    assert result["confidence"] == "INVALID_CROSSED_OR_DEGENERATE_GEOMETRY"


def test_outlier_anchor_line_fail_closed_not_invented_channel():
    f,p=fixture(.015,.015)
    k=next(i for i,z in enumerate(p) if z["kind"]=="HIGH" and
           z["pivot_time"]==f.iloc[60]["open_time"].isoformat())
    f.loc[60,"high"] += 1.1
    p[k]["price"]=float(f.iloc[60]["high"])
    result=run(.015,.015,frame=f,receipts=p)
    assert result["primary_regime"] == "UNKNOWN"
    assert result["confidence"] == "POOR_ANCHOR_FIT"


def test_unknown_without_events_does_not_become_transition():
    f,p=fixture()
    poor=[x for x in p if x["kind"]=="LOW"]
    out=run(0,0,frame=f,receipts=poor)
    assert out["primary_regime"]=="UNKNOWN"
    assert out["transition_state"]=="NONE"


def test_breakout_closed_event_is_transition_not_buy():
    f,p=fixture()
    idx=len(f)-1
    f.loc[idx,"close"]=13.
    f.loc[idx,"high"]=13.2
    receipt={
        "source_tf": TF, "generation_id": GEN,
        "source_version": "S6_SYNTHETIC_BREAK_EVENT",
        "candle_close_at": f.iloc[-1]["close_time"],
        "observed_at": f.iloc[-1]["close_time"],
        "event": "RESISTANCE_BREAK", "direction": "UP", "level": 12.,
    }
    out=run(0,0,frame=f,receipts=p,event_receipts=[receipt])
    assert out["primary_regime"]=="TRANSITION"
    assert out["secondary_pattern"]=="HORIZONTAL_RANGE"
    assert out["transition_state"]=="CLOSED_BAR_BOUNDARY_CROSS_OBSERVED"
    assert out["confidence"]=="OBSERVATIONAL_TRANSITION_NOT_ACCEPTANCE_CONFIRMED"
    assert "BUY" in out["does_not_set"]


def test_future_event_cannot_rewrite_past_geometry():
    f,p=fixture()
    event={
        "source_tf":TF,"generation_id":"wrong",
        "observed_at":f.iloc[-1]["close_time"].to_pydatetime()+timedelta(hours=1),
    }
    out=run(0,0,frame=f,receipts=p,event_receipts=[event])
    assert out["primary_regime"]=="HORIZONTAL_RANGE"
    assert out["evidence"]["causal_closed_events"]==[]


def test_unconfirmed_breakout_claim_rejected_by_closed_bar_price():
    f,p=fixture()
    event={
        "source_tf":TF, "generation_id": GEN,
        "source_version":"S6_CLAIM",
        "candle_close_at":f.iloc[-1]["close_time"],
        "observed_at":f.iloc[-1]["close_time"],
        "event":"RESISTANCE_BREAK","direction":"UP","level": 12.0,
    }
    res=run(0,0,frame=f,receipts=p,event_receipts=[event])
    assert res["primary_regime"]=="HORIZONTAL_RANGE"


def test_unconfirmed_pivot_and_forged_five_right_time_fail_closed():
    f,p=fixture()
    forged=[dict(x) for x in p]
    forged[0]["right_bars"]=2
    with pytest.raises(ValueError,match="UNCONFIRMED_PINE_5X5_ANCHOR"):
        run(0,0,frame=f,receipts=forged)
    forged=[dict(x) for x in p]
    forged[0]["available_at"]=f.iloc[24]["close_time"].isoformat()
    with pytest.raises(ValueError,match="FIFTH_RIGHT_CLOSED_CANDLE_REQUIRED"):
        run(0,0,frame=f,receipts=forged)


def test_mismatched_generation_and_price_source_fail_closed():
    f,p=fixture()
    f.loc[3,"generation_id"]="wrong"
    with pytest.raises(ValueError,match="CANDLE_GENERATION_MISMATCH"):
        run(0,0,frame=f,receipts=p)
    f,p=fixture()
    p[0]["price"] +=.5
    with pytest.raises(ValueError,match="ANCHOR_PRICE_NOT_BOUND_TO_CANDLE_WICK"):
        run(0,0,frame=f,receipts=p)


def test_nonindependent_touch_duplicate_fails_closed():
    f,p=fixture()
    p.append(dict(p[0]))
    with pytest.raises(ValueError,match="DUPLICATE_STRUCTURE_ANCHOR"):
        run(0,0,frame=f,receipts=p)


def test_macro_separate_and_opaque_not_assumed_bullish():
    out=run(.015,.015,global_market_regime_ref="EXTERNAL_BTC_USDTD_UNCHECKED")
    assert out["global_market_regime_ref"]=="EXTERNAL_BTC_USDTD_UNCHECKED"
    assert out["global_market_regime_evaluated"] is False
    assert out["primary_regime"]=="ASCENDING_CHANNEL"


def test_profiling_thresholds_explicit_and_not_prod_authority():
    f,p=fixture()
    with pytest.raises(ValueError,match="PROFILE_MUST_EXPLICITLY_BE_EXPERIMENTAL"):
        run(0,0,frame=f,receipts=p,test_profile=profile(profile_id="PRODUCTION"))
    with pytest.raises(ValueError,match="INSUFFICIENT_GEOMETRIC_EVIDENCE_POLICY"):
        run(0,0,frame=f,receipts=p,test_profile=profile(min_touch_per_side=2))
    assert run(0,0,frame=f,receipts=p)["preregistration"].startswith("SYNTHETIC_")




def test_forged_unrelated_breakout_reference_does_not_trigger_transition():
    f,p=fixture()
    idx=len(f)-1
    f.loc[idx,"close"]=13.
    f.loc[idx,"high"]=13.2
    forged={
        "source_tf":TF,"generation_id":GEN,
        "source_version":"S6_FORGED_WRONG_BOUND",
        "candle_close_at":f.iloc[-1]["close_time"],
        "observed_at":f.iloc[-1]["close_time"],
        "event":"RESISTANCE_BREAK", "direction":"UP", "level":4.,
    }
    out=run(0,0,frame=f,receipts=p,event_receipts=[forged])
    assert out["primary_regime"]=="HORIZONTAL_RANGE"
    assert out["evidence"]["rejected_events"][0]["reason"]=="LEVEL_NOT_COIN_BOUNDARY"


def test_failed_or_wick_only_breakout_not_transition():
    f,p=fixture()
    f.loc[len(f)-1,"high"]=14.0
    receipt={
        "source_tf":TF, "generation_id":GEN,
        "source_version":"S6_WICK_ONLY",
        "candle_close_at":f.iloc[-1]["close_time"],
        "observed_at":f.iloc[-1]["close_time"],
        "event":"RESISTANCE_BREAK","direction":"UP","level":12.,
    }
    result=run(0,0,frame=f,receipts=p,event_receipts=[receipt])
    assert result["primary_regime"]=="HORIZONTAL_RANGE"



def test_already_above_the_upper_boundary_not_first_break_transition():
    f,p=fixture()
    for idx in (149,150):
        f.loc[idx,"close"]=13.
        f.loc[idx,"high"]=13.2
    event={
        "source_tf":TF,"generation_id":GEN,
        "source_version":"S6_REPEAT_STALE_CROSS",
        "candle_close_at":f.iloc[-1]["close_time"],
        "observed_at":f.iloc[-1]["close_time"],
        "event":"RESISTANCE_BREAK","direction":"UP","level":12.,
    }
    out=run(0,0,frame=f,receipts=p,event_receipts=[event])
    assert out["primary_regime"]=="HORIZONTAL_RANGE"
    assert out["evidence"]["rejected_events"][0]["reason"]=="NO_FIRST_CLOSED_BOUNDARY_CROSS"


def test_current_bar_unclosed_cannot_authorize_new_transition():
    f,p=fixture()
    f.loc[len(f)-1,"close"]=13.
    f.loc[len(f)-1,"high"]=13.2
    f.loc[len(f)-1,"is_closed"]=False
    event={
        "source_tf":TF,"generation_id":GEN,
        "source_version":"S6_OPEN_BAR_EVENT",
        "candle_close_at":f.iloc[-1]["close_time"],
        "observed_at":f.iloc[-1]["close_time"],
        "event":"RESISTANCE_BREAK","direction":"UP","level":12.,
    }
    with pytest.raises(ValueError,match="EVENT_NOT_BOUND_TO_CLOSED_CANDLE"):
        run(0,0,frame=f,receipts=p,event_receipts=[event])
