from __future__ import annotations

from datetime import timedelta
import pandas as pd
import pytest

from research.bs_location_event_setup_s7 import SAFETY, evaluate_location_setup

GEN = "S7_SYNTHETIC_CLOSED_GENERATION"
START = pd.Timestamp("2026-10-18T00:00:00Z")
SYMBOL = "AMPUSDT"


def bars(tf, n, close=11.):
    step = 5 if tf == "5m" else 15
    result = []
    for i in range(n):
        t = START.to_pydatetime() + timedelta(minutes=i*step)
        result.append({
            "open_time": t, "close_time": t+timedelta(minutes=step, milliseconds=-1),
            "open": close, "high": close+.5, "low": close-.5, "close": close,
            "generation_id": GEN, "source_version": "TEST_CLOSED_"+tf,
            "is_closed": True,
        })
    return pd.DataFrame(result)


def fixture():
    f15, f5 = bars("15m", 8), bars("5m", 24)
    geometry = {
        "model": "BS_COIN_STRUCTURE_GEOMETRY_S6_V1",
        "authority": "RESEARCH_ONLY",
        "generation_id": GEN, "symbol": SYMBOL, "timeframe": "15m",
        "decision_cutoff": f15.iloc[-1]["close_time"], "primary_regime": "HORIZONTAL_RANGE",
    }
    zones = {
        "generation_id": GEN, "source_version": "BS_ATR_SNR_TEST_RECEIPT",
        "observed_at": f15.iloc[-1]["close_time"],
        "nearest_support": {"bottom":9.7, "top":10.0, "maturity_pass":True},
        "nearest_resistance": {"bottom":12.0, "top":12.2, "maturity_pass":True},
    }
    return f15, f5, geometry, zones


def receipt(frame, tf, i, event, level):
    at = frame.iloc[i]["close_time"]
    return {
        "source_tf": tf, "generation_id": GEN,
        "source_version": "EVENT_CLOSED_"+tf,
        "candle_close_at": at, "observed_at": at,
        "event": event, "level": level,
    }


def run(*, f15=None, f5=None, geometry=None, zones=None, events=None,
        parent=None, cutoff=None, lane="FAST", **kwargs):
    af, mf, g, z = fixture()
    return evaluate_location_setup(
        symbol=SYMBOL, generation_id=GEN, lane=lane,
        decision_cutoff=cutoff if cutoff is not None else (f5 if f5 is not None else mf).iloc[-1]["close_time"],
        bars_15m=af if f15 is None else f15,
        bars_5m=mf if f5 is None else f5,
        geometry=g if geometry is None else geometry,
        bs_atr_zone=z if zones is None else zones,
        event_receipts=events or [],
        parent_thesis=parent, **kwargs,
    )


def test_at_support_bounce_is_recheck_only_without_all_and_events():
    f15, f5, g, z = fixture()
    f5.loc[23, ["low","high","close","open"]] = [9.9,10.3,10.0,10.0]
    out = run(f15=f15, f5=f5, events=[receipt(f5,"5m",23,"SUPPORT_HOLD",10.)])
    assert out["location"] == "AT_SUPPORT"
    assert out["setup_family_observed"] == "SUPPORT_BOUNCE"
    assert out["research_status"] == "RECHECK_EXISTING_QUALIFICATION_ONLY"
    assert out["global_macro_evaluated"] is False
    assert out["stop_or_tp_mutation"] is False


def test_touch_only_is_wait_not_bounce():
    f15, f5, g, z = fixture()
    f5.loc[23, ["open","low","high","close"]] = [10.0,9.9,10.2,10.0]
    out = run(f5=f5, events=[receipt(f5,"5m",23,"TOUCH",10.)])
    assert out["research_status"] == "WAIT_REACTION_RESEARCH_ONLY"
    assert out["setup_family_observed"] is None


def test_compression_midrange_does_not_become_normal_retest():
    f15,f5,g,z=fixture()
    g["primary_regime"] = "SYMMETRICAL_COMPRESSION"
    out=run(geometry=g)
    assert out["location"]=="MID_RANGE"
    assert out["setup_family_observed"] is None
    assert out["research_status"]=="WAIT_SOURCE_EVIDENCE_RESEARCH_ONLY"


def test_historical_tv_s1_label_does_not_override_bs_active_zone():
    f15,f5,g,z=fixture()
    out=run(reference_snr20={
        "authority":"RESEARCH_ONLY","generation_id":GEN,
        "observed_at":f5.iloc[-1]["close_time"],
        "S1":{"price":2.}, "R1":{"price":3.},
    })
    assert out["location"]=="MID_RANGE"
    assert out["reference_snr20"]=="REFERENCE_ONLY"
    assert out["active_resistance"]["bottom"]==12.


def test_fast_shallow_existing_method_when_closed_15m_break_confirmed():
    f15,f5,g,z=fixture()
    f15.loc[4, ["open","high","low","close"]] = [11.0,12.4,10.9,12.3]
    f5.loc[23, ["open","high","low","close"]] = [12.4,12.6,12.2,12.5]
    e=receipt(f15,"15m",4,"RESISTANCE_BREAK",12.)
    out=run(f15=f15,f5=f5,events=[e])
    assert out["location"]=="BREAKOUT_ABOVE"
    assert out["setup_family_observed"]=="SHALLOW_ACCEPTANCE"
    assert out["research_status"]=="RECHECK_EXISTING_QUALIFICATION_ONLY"
    assert out["required_existing_owner_checks"]


def test_medium_break_does_not_masquerade_fast_authority():
    f15,f5,g,z=fixture()
    f15.loc[4, ["open","high","low","close"]] = [11.,12.4,10.9,12.3]
    f5.loc[23, ["open","high","low","close"]] = [12.4,12.6,12.2,12.5]
    out=run(lane="MEDIUM",f15=f15,f5=f5,events=[
        receipt(f15,"15m",4,"RESISTANCE_BREAK",12.)])
    assert out["setup_family_observed"] is None


def test_breakout_retest_requires_role_reversal_and_ordered_closed_events():
    f15,f5,g,z=fixture()
    z["nearest_resistance"].update({
        "role_reversal":True, "role_reversed_from":"RESISTANCE",
        "role_reversal_generation_id":GEN,
        "role_reversal_source_version":"BS_ROLE_REVERSE_TEST_SOURCE",
        "role_reversal_observed_at":f5.iloc[17]["close_time"],
    })
    f15.loc[4, ["open","high","low","close"]] = [11.,12.5,10.8,12.3]
    f5.loc[22, ["open","high","low","close"]] = [12.1,12.4,11.95,12.2]
    f5.loc[23, ["open","high","low","close"]] = [12.2,12.5,12.15,12.3]
    events = [receipt(f15,"15m",4,"RESISTANCE_BREAK",12.),
              receipt(f5,"5m",22,"RETEST_HOLD",12.)]
    out=run(f15=f15,f5=f5,zones=z,events=events)
    assert out["setup_family_observed"]=="BREAKOUT_RETEST"
    assert [e["event"] for e in out["causal_events"]] == [
        "RESISTANCE_BREAK","RETEST_HOLD"]
    z["nearest_resistance"]["role_reversal"]=False
    out2=run(f15=f15,f5=f5,zones=z,events=events)
    assert out2["setup_family_observed"]!="BREAKOUT_RETEST"


def test_wick_only_breakout_is_rejected():
    f15,f5,g,z=fixture()
    f15.loc[4,"high"]=12.5
    with pytest.raises(ValueError,match="EVENT_NOT_SUPPORTED_BY_CLOSED_BAR"):
        run(f15=f15,events=[receipt(f15,"15m",4,"RESISTANCE_BREAK",12.)])


def test_forged_unrelated_reclaim_price_rejected():
    f15,f5,g,z=fixture()
    with pytest.raises(ValueError,match="EVENT_LEVEL_NOT_ACTIVE_SUPPORT"):
        run(events=[receipt(f5,"5m",23,"SUPPORT_HOLD",7.)])


def test_inside_active_resistance_stays_observational():
    f15,f5,g,z=fixture()
    f5.loc[23, ["open","high","low","close"]]=[12.1,12.4,11.9,12.1]
    out=run(f5=f5)
    assert out["location"]=="INSIDE_ACTIVE_RESISTANCE"
    assert out["research_status"]=="REFERENCE_RESISTANCE_OVERLAP_RECHECK"
    assert out["setup_family_observed"] is None


def test_tp1_above_nearest_resistance_flagged_no_auto_target_change():
    f15,f5,g,z=fixture()
    out=run(tp1_reference=13.)
    assert out["barrier_observation"]=="TP1_BEYOND_NEAREST_RESISTANCE_NEEDS_ACCEPTANCE_EVIDENCE"
    assert out["stop_or_tp_mutation"] is False
    assert out["room_to_active_resistance_pct"] > 0


def test_future_bad_event_is_not_accepted_or_poison_prior_snapshot():
    f15,f5,g,z=fixture()
    cutoff=f5.iloc[16]["close_time"]
    z["observed_at"]=cutoff
    g["decision_cutoff"]=cutoff
    baseline=run(f15=f15,f5=f5,zones=z,geometry=g,cutoff=cutoff)
    raw={"observed_at":f5.iloc[23]["close_time"],"generation_id":"future-wrong"}
    out=run(f15=f15,f5=f5,zones=z,geometry=g,cutoff=cutoff,events=[raw])
    assert out["causal_events"]==baseline["causal_events"]
    assert out["research_status"]==baseline["research_status"]


def test_future_ohlc_price_does_not_affect_earlier_asof():
    f15,f5,g,z=fixture()
    cutoff=f5.iloc[16]["close_time"]
    z["observed_at"]=cutoff
    g["decision_cutoff"]=cutoff
    base=run(f15=f15,f5=f5,zones=z,geometry=g,cutoff=cutoff)
    f5.loc[23, "high"]=float("nan")
    replay=run(f15=f15,f5=f5,zones=z,geometry=g,cutoff=cutoff)
    assert base["price_at_t0"]==replay["price_at_t0"]


def test_unclosed_current_5m_cannot_supply_event():
    f15,f5,g,z=fixture()
    f5.loc[23, "is_closed"]=False
    with pytest.raises(ValueError,match="EVENT_NOT_BOUND_TO_CLOSED_CANDLE"):
        run(f5=f5,events=[receipt(f5,"5m",23,"TOUCH",10.)])


def test_generation_mismatch_event_and_canonical_zone_fail_closed():
    f15,f5,g,z=fixture()
    e=receipt(f5,"5m",23,"TOUCH",10.)
    e["generation_id"]="other"
    with pytest.raises(ValueError,match="EVENT_GENERATION_OR_VERSION_MISMATCH"):
        run(events=[e])
    z["generation_id"]="other"
    with pytest.raises(ValueError,match="BS_ATR_ZONE_GENERATION_OR_VERSION_MISMATCH"):
        run(zones=z)


def test_parent_child_failure_distinct_from_parent_thesis_failure():
    f15,f5,g,z=fixture()
    f5.loc[22,["open","high","low","close"]]=[10.1,10.3,9.7,10.2]
    f5.loc[23,["open","high","low","close"]]=[10.2,10.3,9.8,9.9]
    fail=receipt(f5,"5m",23,"SUPPORT_BREAK",10.)
    parent={"generation_id":GEN,"source_version":"PARENT_READ_MODEL",
            "observed_at":f5.iloc[-1]["close_time"],
            "parent_thesis":"INTACT"}
    out=run(f5=f5,parent=parent,events=[fail])
    assert out["research_status"]=="EXECUTION_FAILED_WAIT_REENTRY"
    assert out["parent_thesis"]=="INTACT"
    parent["parent_thesis"]="INVALIDATED_AS_OF_CLOSED_CHILD"
    out2=run(f5=f5,parent=parent,events=[fail])
    assert out2["research_status"]=="PARENT_INVALID_OBSERVATION_ONLY"


def test_descending_unconfirmed_long_not_authorized():
    f15,f5,g,z=fixture()
    g["primary_regime"]="DESCENDING_CHANNEL"
    out=run(geometry=g)
    assert out["research_status"]=="LONG_COUNTERTREND_NOT_AUTHORIZED"


def test_wrong_motion_lane_fails_not_confused_with_trading_lane():
    with pytest.raises(ValueError,match="TRADING_LANE_REQUIRED"):
        run(lane="REACCEL")


def test_no_ready_paper_live_stop_or_service_permission():
    out=run()
    assert out["authority"]=="RESEARCH_ONLY"
    for k in ("ready_mutation","paper_mutation","be_mutation","live_order_change",
              "stop_widening","new_setup_owner"):
        assert SAFETY[k] is False


def test_event_observed_before_closed_candle_fails():
    f15,f5,g,z=fixture()
    e=receipt(f5,"5m",23,"TOUCH",10.)
    e["observed_at"]=f5.iloc[22]["close_time"]
    with pytest.raises(ValueError,match="EVENT_OBSERVED_BEFORE_CANDLE_CLOSE"):
        run(events=[e])




def test_role_reversal_without_historical_provenance_cannot_validate_retest():
    f15,f5,g,z=fixture()
    z["nearest_resistance"].update({
        "role_reversal":True, "role_reversed_from":"RESISTANCE",
    })
    f15.loc[4, ["open","high","low","close"]] = [11.,12.5,10.8,12.3]
    f5.loc[22, ["open","high","low","close"]] = [12.1,12.4,11.95,12.2]
    f5.loc[23, ["open","high","low","close"]] = [12.2,12.5,12.15,12.3]
    events=[receipt(f15,"15m",4,"RESISTANCE_BREAK",12.),
            receipt(f5,"5m",22,"RETEST_HOLD",12.)]
    out=run(f15=f15,f5=f5,zones=z,events=events)
    assert out["setup_family_observed"] != "BREAKOUT_RETEST"
    assert out["role_reversal_verified_asof_t0"] is False


def test_future_role_reversal_does_not_rewrite_past_retest():
    f15,f5,g,z=fixture()
    z["nearest_resistance"].update({
        "role_reversal":True,"role_reversed_from":"RESISTANCE",
        "role_reversal_generation_id":GEN,
        "role_reversal_source_version":"BS_ROLE_REVERSE_DELAYED",
        "role_reversal_observed_at":f5.iloc[-1]["close_time"]+timedelta(hours=1),
    })
    f15.loc[4, ["open","high","low","close"]] = [11.,12.5,10.8,12.3]
    f5.loc[22, ["open","high","low","close"]] = [12.1,12.4,11.95,12.2]
    f5.loc[23, ["open","high","low","close"]] = [12.2,12.5,12.15,12.3]
    out=run(f15=f15,f5=f5,zones=z,events=[
        receipt(f15,"15m",4,"RESISTANCE_BREAK",12.),
        receipt(f5,"5m",22,"RETEST_HOLD",12.),
    ])
    assert out["setup_family_observed"] != "BREAKOUT_RETEST"


def test_wrong_zone_role_reversal_generation_cannot_validate():
    f15,f5,g,z=fixture()
    z["nearest_resistance"].update({
        "role_reversal":True,"role_reversed_from":"RESISTANCE",
        "role_reversal_generation_id":"wrong",
        "role_reversal_source_version":"BS_ROLE_REVERSE",
        "role_reversal_observed_at":f5.iloc[17]["close_time"],
    })
    f15.loc[4, ["open","high","low","close"]] = [11.,12.5,10.8,12.3]
    f5.loc[22, ["open","high","low","close"]] = [12.1,12.4,11.95,12.2]
    f5.loc[23, ["open","high","low","close"]] = [12.2,12.5,12.15,12.3]
    out=run(f15=f15,f5=f5,zones=z,events=[
        receipt(f15,"15m",4,"RESISTANCE_BREAK",12.),
        receipt(f5,"5m",22,"RETEST_HOLD",12.),
    ])
    assert out["setup_family_observed"] != "BREAKOUT_RETEST"
