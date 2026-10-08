from __future__ import annotations

from datetime import UTC, datetime, timedelta
from screener_v33.spot_v4.macro_reaction_scheduler_v1 import (
    build_m9f_checkpoint_plan, evaluate_m9f_source_gate,
    M9FPlanningError, MAX_CHECKPOINT_DELAY_SECONDS
)
import pytest

T0=datetime(2026,10,9,14,0,tzinfo=UTC)
def event():
    return {
      "schema":"SPOT_V4_MACRO_EVENT_STATE_V1",
      "event_state_id":"MES-TEST","baseline_id":"MW-W41",
      "event_id":"UMICH-CONSUMER-SENTIMENT-PREL-2026-10-09",
      "event_cluster_id":None,
      "scheduled_at_utc":T0.isoformat(),
      "observed_at":(T0+timedelta(seconds=30)).isoformat(),
      "lifecycle":"OFFICIAL_ACTUAL","actual_status":"OFFICIAL_VERIFIED",
      "actual_verified":True,
      "actual_source":{"source_id":"UMICH:MES-TEST"},
    }

def packet(at):
    return {
      "symbol":"BTCUSDT","packet_version":"SOP_ANALYSIS_DATA_PACKET_V2",
      "generated_at":at.isoformat(),
      "flow_positioning":{
        "spot":{"volume_1h_quote":1000000,"taker_buy_ratio_1h":0.52},
        "futures":{
          "open_interest":{"current_open_interest_value":100000000},
          "funding":{"last_funding_rate_pct":0.0},
          "taker_long_short":{"buy_sell_ratio":1.2},
        },
      },
    }

def cross(at):
    return {
      k:{"value":v,"observed_at":at.isoformat(),"source":"TEST:"+k}
      for k,v in (("us2y",4.0),("us10y",4.5),("dxy",99.4),("oil",81.0))
    }

def test_m9f_five_checkpoint_plan_is_pure_and_stable():
    plan=build_m9f_checkpoint_plan(event(),week_id="2026-10-05/2026-10-11")
    jobs=plan["jobs"]
    assert len(jobs)==5
    assert [r["checkpoint"] for r in jobs] == ["T0","T+5M","T+15M","T+1H","T+4H"]
    assert [(datetime.fromisoformat(j["due_at"].replace("Z","+00:00"))-T0).total_seconds() for j in jobs] == [0,300,900,3600,14400]
    assert all(j["job_type"]=="M3_REACTION_CHECKPOINT" for j in jobs)
    assert all(j["decision_authority"]=="NONE" for j in jobs)
    assert plan["pointer_mutation"] is False
    assert plan["network_call_count"]==0
    assert plan==build_m9f_checkpoint_plan(event(),week_id="2026-10-05/2026-10-11")

def test_m9f_wait_official_state_and_no_jobs():
    bad=event()
    bad["actual_verified"]=False
    with pytest.raises(M9FPlanningError,match="M2_OFFICIAL_ACTUAL_REQUIRED"):
        build_m9f_checkpoint_plan(bad,week_id="2026-10-05/2026-10-11")
    assert evaluate_m9f_source_gate(bad,checkpoint="T+5M",observed_at=T0+timedelta(minutes=5),
                                    btc_packet=None,cross_market=None)["status"]=="WAIT_OFFICIAL_ACTUAL"

def test_m9f_not_due_and_expired_dont_use_latest_prices():
    source=T0+timedelta(minutes=4)
    before=evaluate_m9f_source_gate(event(),checkpoint="T+5M",observed_at=source,
                                    btc_packet=packet(source),cross_market=cross(source))
    assert before["status"]=="NOT_DUE"
    after=T0+timedelta(minutes=5,seconds=MAX_CHECKPOINT_DELAY_SECONDS["T+5M"]+1)
    expired=evaluate_m9f_source_gate(event(),checkpoint="T+5M",observed_at=after,
                                     btc_packet=packet(after),cross_market=cross(after))
    assert expired["status"]=="MISSED_NO_CAUSAL_SNAPSHOT"

def test_m9f_requires_full_cross_market_and_flow():
    now=T0+timedelta(minutes=5,seconds=25)
    pkt=packet(now)
    market=cross(now)
    market.pop("us10y")
    gate=evaluate_m9f_source_gate(event(),checkpoint="T+5M",observed_at=now,
                                 btc_packet=pkt,cross_market=market)
    assert gate["status"]=="WAIT_SOURCE" and "US10Y_MISSING_SOURCE" in gate["reasons"]
    pkt["flow_positioning"]["spot"].pop("taker_buy_ratio_1h")
    gate=evaluate_m9f_source_gate(event(),checkpoint="T+5M",observed_at=now,
                                 btc_packet=pkt,cross_market=cross(now))
    assert "BTC_SPOT_FLOW_INCOMPLETE" in gate["reasons"]

def test_m9f_ready_only_with_causal_sources():
    now=T0+timedelta(minutes=5,seconds=20)
    gate=evaluate_m9f_source_gate(event(),checkpoint="T+5M",observed_at=now,
                                 btc_packet=packet(now),cross_market=cross(now))
    assert gate["status"]=="READY_FOR_M3_BUILDER"
    assert gate["reasons"]==[]
    assert gate["decision_authority"]==gate["ready_effect"]==gate["execution_effect"]=="NONE"

def test_m9f_rejects_stale_and_future_feed_and_nonfinite():
    now=T0+timedelta(minutes=5,seconds=20)
    old=now-timedelta(minutes=10)
    gate=evaluate_m9f_source_gate(event(),checkpoint="T+5M",observed_at=now,
                                 btc_packet=packet(old),cross_market=cross(old))
    assert gate["status"]=="WAIT_SOURCE" and "BTC_PACKET_STALE_OR_LOOKAHEAD" in gate["reasons"]
    later=now+timedelta(seconds=1)
    market=cross(later)
    market["dxy"]["value"]=float("nan")
    gate=evaluate_m9f_source_gate(event(),checkpoint="T+5M",observed_at=now,
                                 btc_packet=packet(now),cross_market=market)
    assert "DXY_INVALID_VALUE" in gate["reasons"]
    assert "US2Y_STALE_OR_LOOKAHEAD" in gate["reasons"]

def test_m9f_event_state_from_future_never_backfills():
    e=event()
    e["observed_at"]=(T0+timedelta(minutes=8)).isoformat()
    now=T0+timedelta(minutes=5)
    gate=evaluate_m9f_source_gate(e,checkpoint="T+5M",observed_at=now,
                                 btc_packet=packet(now),cross_market=cross(now))
    assert gate["status"]=="WAIT_OFFICIAL_ACTUAL"
    assert gate["reasons"]==["M2_STATE_FROM_FUTURE"]