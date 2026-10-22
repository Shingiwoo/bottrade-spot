from copy import deepcopy
from screener_v33.spot_v4.lane_parent_thesis_lifecycle_v1 import build_lane_pattern_confluence_watch_v1 as watch

LABELS=("DOUBLE_BOTTOM","DOUBLE_TOP","BULLISH_FLAG","BEARISH_FLAG","ASCENDING_TRIANGLE","DESCENDING_TRIANGLE","FALLING_WEDGE","RISING_WEDGE","INVERSE_HEAD_AND_SHOULDERS","HEAD_AND_SHOULDERS","CUP_AND_HANDLE","BEARISH_PENNANT","SYMMETRICAL_TRIANGLE","SYMMETRICAL_PENNANT")

def packet():
    cutoffs={"1h":"2026-10-12T00:00:00Z","4h":"2026-10-12T00:00:00Z","1d":"2026-10-11T00:00:00Z"}
    frames={}
    for tf,close in cutoffs.items():
        evidence={}
        for label in LABELS:
            is_bear=tf=="1h" and label=="DOUBLE_TOP"
            is_bull=tf=="1d" and label=="DOUBLE_BOTTOM"
            status="CONFIRMED" if is_bear or is_bull else "UNAVAILABLE"
            evidence[label]={"pattern_label":label,"timeframe":tf,"pattern_status":status,
              "direction":"BEARISH" if is_bear else "BULLISH" if is_bull else "UNRESOLVED",
              "source_close_time":close,"confirmation_close_time":close if status=="CONFIRMED" else None,
              "pivot_confirmation_time":"2026-10-10T00:00:00Z" if status=="CONFIRMED" else None,
              "pivot_anchors":[{"confirmed_at":"2026-10-10T00:00:00Z"}] if status=="CONFIRMED" else [],
              "causal_boundary_verified":True,"decision_authority":"NONE","ready_mutation":False}
        frames[tf]={"status":"PASS","causal_boundary_verified":True,
           "closed_bar_cutoff":close,"pattern_evidence":evidence}
    return {"model":"SPOT_V4_NATIVE_HTF_STRUCTURE_V1","symbol":"TESTUSDT",
       "market_data_as_of":"2026-10-12T01:00:00Z","status":"PASS","complete":True,
       "causal_boundary_verified":True,"timeframes":frames}

def run(pkt=None,**kw):
    args=dict(native_htf=packet() if pkt is None else pkt,
       symbol="TESTUSDT",opportunity_id="UO-123",market_context_id="MC-123",
       episode_index=1,generation_id=None,market_data_as_of="2026-10-12T01:00:00Z",
       evaluated_at="2026-10-12T01:00:08Z")
    args.update(kw)
    return watch(**args)

def test_fast_missing_15m_does_not_erase_valid_swing_bullish():
    d=run()
    assert d["status"]=="PARTIAL_LANE_PATTERN_WATCH_ONLY"
    assert d["lanes"]["FAST"]["missing_or_invalid"]==["15m:DATA_UNAVAILABLE"]
    assert d["lanes"]["MEDIUM"]["status"]=="PASS_OBSERVATIONAL"
    assert d["lanes"]["SWING"]["status"]=="PASS_OBSERVATIONAL"
    assert d["lanes"]["MEDIUM"]["confirmed_bearish_risk_watch"]==1
    assert d["lanes"]["SWING"]["confirmed_bearish_risk_watch"]==0
    assert d["lanes"]["SWING"]["confirmed_bullish"]==1
    assert all(v["cross_lane_invalidation"] is False and v["canonical_ready_authorized"] is False for v in d["lanes"].values())
    assert all(d[k] is False for k in ("ready_mutation","paper_mutation","be_mutation","live_order_change"))

def test_no_synthetic_fast_15m_from_1h():
    d=run()
    assert all(v["timeframe"]!="15m" for v in d["lanes"]["FAST"]["patterns"])

def test_future_daily_candle_blocks_only_swing():
    pkt=packet()
    pkt["timeframes"]["1d"]["closed_bar_cutoff"]="2026-10-13T00:00:00Z"
    d=run(pkt)
    assert d["lanes"]["SWING"]["status"]=="PARTIAL"
    assert d["lanes"]["MEDIUM"]["status"]=="PASS_OBSERVATIONAL"

def test_identity_stale_and_missing_inputs_fail_closed():
    for kw in ({"symbol":"OTHERUSDT"},{"market_context_id":""},
               {"episode_index":0},{"evaluated_at":"2026-10-12T01:16:00Z"},
               {"market_data_as_of":"2026-10-12T00:00:00Z"}):
        d=run(**kw)
        assert d["status"]=="WAIT_CAUSAL_SOURCE" and d["lanes"]=={}

def test_uncausal_pattern_does_not_count_positive():
    pkt=packet()
    pkt["timeframes"]["1d"]["pattern_evidence"]["DOUBLE_BOTTOM"]["causal_boundary_verified"]=False
    d=run(pkt)
    assert d["lanes"]["SWING"]["confirmed_bullish"]==0
    assert d["lanes"]["SWING"]["status"]=="PARTIAL"

def test_generation_reference_cannot_promote_old_stage():
    d=run(generation_id="G-123")
    assert d["stage_carryover_authorized"] is False
    assert d["decision_authority"]=="NONE"
    assert d["lanes"]["SWING"]["confirmed_bullish"]==1

def fast_source(native=None, *, episode=1, context="MC-123"):
    """Separate FAST 15m closed candle, never an HTF timeframe alias."""
    pkt=packet() if native is None else native
    tf=deepcopy(pkt["timeframes"]["1h"])
    tf["closed_bar_cutoff"]="2026-10-12T00:45:00Z"
    for r in tf["pattern_evidence"].values():
        r["timeframe"]="15m"
        r["source_close_time"]="2026-10-12T00:45:00Z"
        if r["confirmation_close_time"]:
            r["confirmation_close_time"]="2026-10-12T00:45:00Z"
    return {"model":"SPOT_V4_FAST_15M_PATTERN_EVIDENCE_V1",
        "status":"PASS_FAST_15M_WATCH_ONLY","symbol":"TESTUSDT",
        "opportunity_id":"UO-123","market_context_id":context,
        "episode_index":episode,"market_data_as_of":"2026-10-12T01:00:00Z",
        "snapshot":tf,"causal_boundary_verified":True,
        "decision_authority":"NONE","execution_effect":"NONE",
        "ready_mutation":False,"paper_mutation":False,"be_mutation":False,
        "telegram_mutation":False,"live_order_change":False}


def test_embedded_htf_15m_cannot_complete_fast_without_separate_source():
    pkt=packet()
    pkt["timeframes"]["15m"]=fast_source(pkt)["snapshot"]
    d=run(pkt)
    assert d["status"]=="PARTIAL_LANE_PATTERN_WATCH_ONLY"
    assert d["lanes"]["FAST"]["missing_or_invalid"]==["15m:DATA_UNAVAILABLE"]
    assert d["lanes"]["MEDIUM"]["status"]=="PASS_OBSERVATIONAL"
    assert d["lanes"]["SWING"]["confirmed_bullish"]==1
    assert all(v["canonical_ready_authorized"] is False for v in d["lanes"].values())


def test_attested_external_fast_15m_source_can_complete_watch_only():
    pkt=packet()
    d=run(pkt,fast_15m=fast_source(pkt))
    assert d["status"]=="PASS_ALL_LANES_WATCH_ONLY"
    assert d["lanes"]["FAST"]["status"]=="PASS_OBSERVATIONAL"
    assert d["lanes"]["SWING"]["confirmed_bullish"]==1
    assert all(v["canonical_ready_authorized"] is False for v in d["lanes"].values())


def test_stale_external_fast_source_must_not_fallback_to_embedded_htf_15m():
    pkt=packet()
    pkt["timeframes"]["15m"]=fast_source(pkt)["snapshot"]
    d=run(pkt,fast_15m=fast_source(pkt,episode=2))
    assert d["lanes"]["FAST"]["status"]=="PARTIAL"
    assert d["lanes"]["FAST"]["missing_or_invalid"]==[
        "15m:INVALID_FAST_SOURCE_OR_EXACT_IDENTITY"]
    assert d["lanes"]["SWING"]["confirmed_bullish"]==1


def test_unrecognized_label_fails_closed_even_when_count_is_14():
    pkt=packet()
    item=pkt["timeframes"]["4h"]["pattern_evidence"].pop("DOUBLE_TOP")
    pkt["timeframes"]["4h"]["pattern_evidence"]["INVENTED_SIGNAL"]=dict(item,pattern_label="INVENTED_SIGNAL")
    d=run(pkt)
    assert d["lanes"]["MEDIUM"]["status"]=="PARTIAL"
    assert d["lanes"]["MEDIUM"]["confirmed_bearish_risk_watch"]==1
    assert d["lanes"]["SWING"]["status"]=="PARTIAL"


def test_bilateral_confirmed_without_explicit_breakout_direction_fails():
    pkt=packet()
    x=pkt["timeframes"]["1d"]["pattern_evidence"]["SYMMETRICAL_TRIANGLE"]
    x.update(
      pattern_status="CONFIRMED",
      direction="BULLISH",
      confirmation_close_time="2026-10-11T00:00:00Z",
      pivot_confirmation_time="2026-10-10T00:00:00Z",
      pivot_anchors=[{"confirmed_at":"2026-10-10T00:00:00Z"}],
    )
    d=run(pkt)
    assert d["lanes"]["SWING"]["status"]=="PARTIAL"
    assert d["lanes"]["SWING"]["confirmed_bullish"]==0


def test_future_pivot_confirmation_cannot_make_swing_positive():
    pkt=packet()
    row=pkt["timeframes"]["1d"]["pattern_evidence"]["DOUBLE_BOTTOM"]
    row["pivot_confirmation_time"]="2026-10-13T00:00:00Z"
    d=run(pkt)
    assert d["lanes"]["SWING"]["status"]=="PARTIAL"
    assert d["lanes"]["SWING"]["confirmed_bullish"]==0
    assert d["lanes"]["MEDIUM"]["status"]=="PASS_OBSERVATIONAL"


def test_future_pivot_anchor_cannot_be_counted():
    pkt=packet()
    row=pkt["timeframes"]["1h"]["pattern_evidence"]["DOUBLE_TOP"]
    row["pivot_anchors"][0]["confirmed_at"]="2026-10-14T00:00:00Z"
    d=run(pkt)
    assert d["lanes"]["MEDIUM"]["status"]=="PARTIAL"
    assert d["lanes"]["MEDIUM"]["confirmed_bearish_risk_watch"]==0
    assert d["lanes"]["SWING"]["status"]=="PASS_OBSERVATIONAL"


def test_confirmed_pattern_without_actual_pivots_is_not_accepted():
    pkt=packet()
    pkt["timeframes"]["1d"]["pattern_evidence"]["DOUBLE_BOTTOM"]["pivot_anchors"]=[]
    d=run(pkt)
    assert d["lanes"]["SWING"]["status"]=="PARTIAL"
    assert d["lanes"]["SWING"]["confirmed_bullish"]==0


def test_htf_1h_confirmation_does_not_become_fast_15m_confirmation():
    pkt=packet()
    first=pkt["timeframes"]["1h"]["pattern_evidence"]["DOUBLE_TOP"]
    first.update(direction="BULLISH",pattern_status="CONFIRMED",
        confirmation_close_time="2026-10-12T00:00:00Z")
    pkt["timeframes"]["15m"]=fast_source(pkt)["snapshot"]
    got=run(pkt)
    assert got["status"]=="PARTIAL_LANE_PATTERN_WATCH_ONLY"
    assert got["lanes"]["FAST"]["confirmed_bullish"]==1  # 1h context only
    assert got["lanes"]["FAST"]["confirmation_by_timeframe"]["1h"]["confirmed_bullish"]==1
    assert got["lanes"]["FAST"]["confirmation_by_timeframe"]["15m"]["source_status"]=="DATA_UNAVAILABLE"
    assert got["lanes"]["FAST"]["confirmation_by_timeframe"]["15m"]["confirmed_bullish"]==0
    assert got["lanes"]["FAST"]["canonical_ready_authorized"] is False


def test_missing_fast_15m_source_is_not_equivalent_to_no_confirmed_pattern():
    got=run()
    tf=got["lanes"]["FAST"]["confirmation_by_timeframe"]["15m"]
    assert tf["source_status"]=="DATA_UNAVAILABLE"
    assert tf["confirmed_bullish"]==0
    assert got["lanes"]["FAST"]["status"]=="PARTIAL"


def test_anchor_after_declared_pivot_confirmation_time_is_not_causal():
    pkt=packet()
    evidence=pkt["timeframes"]["1d"]["pattern_evidence"]["DOUBLE_BOTTOM"]
    evidence["pivot_confirmation_time"]="2026-10-10T00:00:00Z"
    evidence["pivot_anchors"][0]["confirmed_at"]="2026-10-10T08:00:00Z"
    result=run(pkt)
    assert result["lanes"]["SWING"]["status"]=="PARTIAL"
    assert result["lanes"]["SWING"]["confirmed_bullish"]==0
    assert result["lanes"]["MEDIUM"]["status"]=="PASS_OBSERVATIONAL"
