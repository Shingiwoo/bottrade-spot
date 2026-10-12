"""Source-only FAST 15M reuse of the existing 14 closed-bar SMC detectors."""
from copy import deepcopy

import pandas as pd

from screener_v33.spot_v4.native_htf_structure_v1 import (
    build_fast_15m_pattern_evidence_v1,
)
from test_spot_v4_l4_three_lane_pattern_confluence_watch_v1 import run as build_lanes


AS_OF="2026-10-12T01:00:00Z"
PATTERNS=(
    "DOUBLE_BOTTOM","DOUBLE_TOP","BULLISH_FLAG","BEARISH_FLAG",
    "ASCENDING_TRIANGLE","DESCENDING_TRIANGLE","FALLING_WEDGE",
    "RISING_WEDGE","INVERSE_HEAD_AND_SHOULDERS","HEAD_AND_SHOULDERS",
    "CUP_AND_HANDLE","BEARISH_PENNANT","SYMMETRICAL_TRIANGLE",
    "SYMMETRICAL_PENNANT",
)


class ClosedSpot15m:
    def __init__(self, *, future_interior=False, duplicate=False, stale=False):
        self.calls=[]
        self.future_interior=future_interior
        self.duplicate=duplicate
        self.stale=stale

    def get_klines(self,symbol,interval,limit,as_of=None):
        self.calls.append((symbol,interval,limit,as_of))
        assert symbol=="TESTUSDT" and interval=="15m"
        assert limit==160 and as_of is not None
        end=pd.Timestamp(AS_OF)-pd.Timedelta(minutes=45 if self.stale else 15)
        times=pd.date_range(end=end,periods=limit,freq="15min",tz="UTC").to_list()
        if self.future_interior:
            times[45]=pd.Timestamp(AS_OF)+pd.Timedelta(minutes=15)
        if self.duplicate:
            times[55]=times[54]
        shape=[0,1.4,3,1.2,-0.8,-2.0,-0.2,0.8]
        closes=[100+0.55*(i//len(shape))+shape[i%len(shape)] for i in range(limit)]
        return pd.DataFrame({
            "open":[v-0.1 for v in closes],
            "high":[v+0.45 for v in closes],
            "low":[v-0.45 for v in closes],
            "close":closes,
            "volume":[1000+i for i in range(limit)],
            "close_time":pd.to_datetime(times,utc=True),
        })


def evidence(client=None,**kw):
    opts=dict(client=client or ClosedSpot15m(),symbol="TESTUSDT",
        opportunity_id="UO-123",market_context_id="MC-123",
        episode_index=1,as_of=AS_OF)
    opts.update(kw)
    return build_fast_15m_pattern_evidence_v1(**opts)


def test_exact_existing_14_detectors_native_closed_15m_not_synthetic():
    client=ClosedSpot15m()
    pkt=evidence(client)
    assert pkt["status"]=="PASS_FAST_15M_WATCH_ONLY",pkt
    assert len(client.calls)==1
    assert pkt["snapshot"]["timeframe"]=="15m"
    assert pkt["snapshot"]["closed_bar_cutoff"]=="2026-10-12T00:45:00Z"
    assert set(pkt["snapshot"]["pattern_evidence"])==set(PATTERNS)
    for label,item in pkt["snapshot"]["pattern_evidence"].items():
        assert item["pattern_label"]==label
        assert pd.Timestamp(item["source_close_time"])==pd.Timestamp(pkt["snapshot"]["closed_bar_cutoff"])
        assert item["decision_authority"]=="NONE"
        assert item["ready_mutation"] is False
    assert pkt["ready_mutation"] is pkt["paper_mutation"] is pkt["be_mutation"] is False
    assert pkt["live_order_change"] is False


def test_fast_only_complete_on_exact_15m_provenance():
    pkt=evidence()
    full=build_lanes(generation_id=None,fast_15m=pkt)
    assert full["status"]=="PASS_ALL_LANES_WATCH_ONLY",full
    assert full["lanes"]["FAST"]["status"]=="PASS_OBSERVATIONAL"
    assert len(full["lanes"]["FAST"]["patterns"])==28
    assert full["lanes"]["SWING"]["confirmed_bullish"]==1
    assert full["ready_mutation"] is full["paper_mutation"] is False


def test_fast_packet_different_context_or_episode_rejected_without_other_lane_loss():
    pkt=evidence()
    for key,value in (("market_context_id","MC-wrong"),("episode_index",99),
                      ("market_data_as_of","2026-10-12T00:59:59Z"),
                      ("symbol","OTHERSYMBOL")):
        changed=deepcopy(pkt)
        changed[key]=value
        result=build_lanes(fast_15m=changed)
        assert result["lanes"]["FAST"]["status"]=="PARTIAL"
        assert result["lanes"]["FAST"]["missing_or_invalid"]==[
            "15m:INVALID_FAST_SOURCE_OR_EXACT_IDENTITY"
        ]
        assert result["lanes"]["SWING"]["status"]=="PASS_OBSERVATIONAL"


def test_future_middle_bar_duplicate_and_stale_closed_bar_are_rejected():
    for kind,status in (
      ("future_interior","WAIT_FAST_15M_CAUSAL_CHRONOLOGY"),
      ("duplicate","WAIT_FAST_15M_CAUSAL_CHRONOLOGY"),
      ("stale","WAIT_FAST_15M_STALE_CANDLE"),
    ):
        pkt=evidence(ClosedSpot15m(**{kind:True}))
        assert pkt["status"]==status
        assert pkt["snapshot"] is None
        assert pkt["causal_boundary_verified"] is False


def test_invalid_identity_does_not_fetch_at_all():
    client=ClosedSpot15m()
    for kwargs in ({"symbol":""},{"market_context_id":""},{"episode_index":0}):
        assert evidence(client,**kwargs)["status"]=="WAIT_FAST_15M_IDENTITY"
    assert client.calls==[]


def test_source_unavailable_is_not_lookahead_or_http_fallback():
    class Unavailable:
        def get_klines(self,*a,**kw):
            raise OSError("OFFLINE_ONLY")
    r=evidence(Unavailable())
    assert r["status"]=="WAIT_FAST_15M_FETCH_OR_SHAPE"
    assert r["error_type"]=="OSError"
    assert r["snapshot"] is None



def test_fast_packet_with_trading_authority_claim_is_rejected():
    packet=evidence()
    for key,bad in (("decision_authority","BUY"),
                    ("paper_mutation",True),("be_mutation",True),
                    ("telegram_mutation",True),("live_order_change",True)):
        forged=deepcopy(packet)
        forged[key]=bad
        result=build_lanes(fast_15m=forged)
        assert result["lanes"]["FAST"]["status"]=="PARTIAL"
        assert result["lanes"]["SWING"]["status"]=="PASS_OBSERVATIONAL"
