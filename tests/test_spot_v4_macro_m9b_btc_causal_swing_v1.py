from __future__ import annotations
from datetime import UTC,datetime,timedelta
from copy import deepcopy
import math
import pytest

from screener_v33.spot_v4.macro_m9b_btc_causal_swing_v1 import summarize_m9b_btc_causal_swings
from screener_v33.spot_v4.macro_m9b_btc_closed_bars_v1 import SIZES

NOW=datetime(2026,10,8,9,24,32,tzinfo=UTC)

def fixture():
    out={}
    epoch=int(NOW.timestamp())
    for name,step in SIZES.items():
        start=epoch//step*step
        bars=[]
        for i in range(60):
            t=(start-(59-i)*step)*1000
            center=1000+25*math.sin(i*math.pi/4)
            bars.append({"open_time":t,"close_time":t+step*1000-1,
                         "high":center+2,"low":center-2,"close":center,
                         "quote_volume":1000})
        out[name]={"status":"COMPLETE","last_bar":bars[-1],"bars":bars}
    return {"timeframes":out}

def test_eight_timeframes_yield_causally_confirmed_swing_inputs():
    d=summarize_m9b_btc_causal_swings(fixture(),as_of=NOW)
    assert d["schema"]=="SPOT_V4_MACRO_M9B_BTC_CAUSAL_SWING_EVIDENCE_V1"
    assert d["timeframe_count_with_pivots"]==8
    assert d["status"]=="CAUSAL_STRUCTURE_INPUTS_AVAILABLE"
    assert d["m9b_technical_auto_complete"] is False
    assert d["bos_choch_final"]=="REQUIRES_REASONING"
    for tf,row in d["timeframes"].items():
        assert row["status"]=="CAUSAL_SWING_INPUTS_AVAILABLE"
        assert row["confirmed_pivot_count"]>=2
        for pivot in (row["latest_confirmed_high"],row["latest_confirmed_low"]):
            assert datetime.fromisoformat(pivot["confirmed_at"])<=NOW
            assert datetime.fromisoformat(pivot["pivot_at"])<datetime.fromisoformat(pivot["confirmed_at"])
        assert row["entry_permission"]=="NONE"

def test_wick_above_pivot_with_close_below_is_not_break():
    f=fixture()
    bars=f["timeframes"]["15M"]["bars"]
    before=summarize_m9b_btc_causal_swings(f,as_of=NOW)["timeframes"]["15M"]
    pivot=before["latest_confirmed_high"]["price"]
    bars[-2]["high"]=pivot+6
    bars[-2]["close"]=pivot-2
    data=summarize_m9b_btc_causal_swings(f,as_of=NOW)["timeframes"]["15M"]
    assert "WICK_ABOVE_PIVOT_CLOSE_NOT_CONFIRMED" in data["recent_wick_only_evidence"]
    assert data["bos_choch_classification"]=="REQUIRES_REASONING"

def test_break_close_requires_prior_confirmed_pivot_and_later_candle():
    f=fixture()
    bars=f["timeframes"]["15M"]["bars"]
    old=summarize_m9b_btc_causal_swings(f,as_of=NOW)["timeframes"]["15M"]
    level=old["latest_confirmed_high"]["price"]
    bars[-2]["close"]=level+4
    bars[-2]["high"]=max(bars[-2]["high"],level+5)
    bars[-2]["low"]=min(bars[-2]["low"],level-7)
    d=summarize_m9b_btc_causal_swings(f,as_of=NOW)["timeframes"]["15M"]
    assert d["latest_closed_break_event"] is not None
    event=d["latest_closed_break_event"]
    assert event["event"]=="CLOSED_BODY_BREAK_UP"
    assert event["confirmation"]=="MECHANICAL_ONLY_BOS_CHOCH_NOT_INFERRED"
    assert datetime.fromisoformat(event["pivot_confirmed_at"])<datetime.fromisoformat(event["break_close_at"])

def test_missing_source_or_gap_is_not_pivot_verified():
    f=fixture()
    f["timeframes"]["15M"]["bars"][-20]["open_time"]+=900000
    d=summarize_m9b_btc_causal_swings(f,as_of=NOW)
    assert d["timeframes"]["15M"]["status"]=="WAIT_CLOSED_CANDLE_SOURCE"
    assert d["m9b_technical_auto_complete"] is False

def test_forming_candle_extreme_does_not_change_closed_pivots():
    f=fixture()
    base=summarize_m9b_btc_causal_swings(f,as_of=NOW)
    f["timeframes"]["1H"]["bars"][-1]["high"]=1_000_000
    f["timeframes"]["1H"]["bars"][-1]["low"]=.01
    after=summarize_m9b_btc_causal_swings(f,as_of=NOW)
    assert after["timeframes"]["1H"]==base["timeframes"]["1H"]

def test_uses_timezone_aware_as_of():
    with pytest.raises(ValueError):
        summarize_m9b_btc_causal_swings(fixture(),as_of=datetime(2026,10,8,9))


def test_btc_m9b_packet_provenance_embeds_swing_evidence_without_automatic_ready():
    import hashlib,json,sys
    from importlib.util import spec_from_file_location,module_from_spec
    from pathlib import Path
    root=Path(__file__).parents[1]
    spec=spec_from_file_location("m9b_causal_btc_quality_fixture",root/"tests/test_spot_v4_macro_m9b_btc_quality_v1.py")
    m=module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
    btc=m.packet()
    btc["generated_at"]=NOW.isoformat()
    btc["technical_smc"]=fixture()
    btc["candidate_stage_inputs"]["current_price"]=float(btc["technical_smc"]["timeframes"]["1H"]["last_bar"]["close"])
    btc["provenance"].pop("packet_sha256",None)
    btc["provenance"]["packet_sha256"]=hashlib.sha256(json.dumps(
        btc,sort_keys=True,separators=(",",":"),ensure_ascii=False,default=str).encode()).hexdigest()
    from screener_v33.spot_v4.macro_m9b_btc_quality_v1 import assess_m9b_btc_sop_quality
    from screener_v33.spot_v4.macro_weekly_source_packet_v1 import build_weekly_source_packet
    quality=assess_m9b_btc_sop_quality(btc,as_of=NOW)
    assert quality["causal_swing_evidence"]["timeframe_count_with_pivots"]==8
    weekly=build_weekly_source_packet(
        week_id="2026-10-05/2026-10-11",
        generated_at=NOW.isoformat(),btc_sop_packet=btc,btc_source_quality=quality)
    evidence=weekly["btc_technical_geometry"]["causal_swing_evidence"]
    assert evidence["timeframe_count_with_pivots"]==8
    assert evidence["m9b_technical_auto_complete"] is False
    assert weekly["btc_technical_geometry"]["status"]=="PARTIAL"
    assert weekly["completeness"]["gate_status"]!="READY_FOR_REASONING"