from __future__ import annotations

from copy import deepcopy
from datetime import UTC,datetime,timedelta
import pytest
from screener_v33.spot_v4.macro_m9b_btc_closed_bars_v1 import (
    SCHEMA,SIZES,MIN_CLOSED_BARS,summarize_m9b_closed_btc_bars,
)

AT=datetime(2026,10,8,8,54,32,tzinfo=UTC)


def good():
    data={}
    epoch=int(AT.timestamp())
    for name,size in SIZES.items():
        latest_open=epoch//size*size
        bars=[]
        for i in range(60):
            start=(latest_open-(59-i)*size)*1000
            close=100_000+0.4*i
            bars.append({
                "open_time":start,
                "close_time":start+size*1000-1,
                "high":close+7,"low":close-6,"close":close,
                "quote_volume":1000+i,
            })
        data[name]={"status":"COMPLETE","bars":bars,"last_bar":bars[-1]}
    return {"timeframes":data,"status":"COMPLETE"}


def test_eight_timeframes_drop_forming_candle_and_expose_closed_only_inputs():
    data=summarize_m9b_closed_btc_bars(good(),as_of=AT)
    assert data["schema"]==SCHEMA
    assert data["status"]=="CLOSED_BAR_EVIDENCE_AVAILABLE"
    assert data["complete_timeframe_count"]==8
    assert data["technical_geometry_promotion_allowed"] is False
    for name,size in SIZES.items():
        item=data["timeframes"][name]
        assert item["status"]=="CLOSED_CANDLES_VALID"
        assert item["closed_bar_count"]==59
        assert item["latest_closed_price"]==pytest.approx(100_000+.4*58)
        assert item["ema13_sample_warmup"]>0
        assert item["ema21_sample_warmup"]>0
        assert item["ema50_sample_warmup"]>0
        assert 0<=item["rsi14_simple"]<=100
        assert item["atr14_simple"]>0
        assert item["smc_bos_choch"]=="REQUIRES_REASONING"
        assert datetime.fromisoformat(item["latest_confirmed_close_utc"])<=AT
    assert data["m9f_reaction_eligible"] is False
    assert data["decision_authority"]=="NONE"


def test_no_fabricated_candle_when_one_technical_timeframe_missing():
    source=good()
    source["timeframes"].pop("6H")
    data=summarize_m9b_closed_btc_bars(source,as_of=AT)
    assert data["status"]=="PARTIAL"
    assert data["complete_timeframe_count"]==7
    assert data["timeframes"]["6H"]["reason"]=="INSUFFICIENT_CLOSED_BARS"


def test_rejects_duplicate_or_gap_timestamps():
    for bad in ("duplicate","gap"):
        src=good()
        bars=src["timeframes"]["15M"]["bars"]
        if bad=="duplicate":
            bars[-30]["open_time"]=bars[-31]["open_time"]
        else:
            bars[-30]["open_time"]+=1_800_000
        bars[-30]["close_time"]=bars[-30]["open_time"]+900_000-1
        out=summarize_m9b_closed_btc_bars(src,as_of=AT)
        assert out["timeframes"]["15M"]["status"]=="PARTIAL"
        assert out["timeframes"]["15M"]["reason"]=="NONCONTIGUOUS_OR_DUPLICATED_BARS"
        assert out["status"]=="PARTIAL"


def test_invalid_price_or_volume_fails_closed():
    for row_bad in ({"high":-1},{"low":101000},{"quote_volume":-1},{"close":"NaN"}):
        src=good()
        src["timeframes"]["1H"]["bars"][-5].update(row_bad)
        out=summarize_m9b_closed_btc_bars(src,as_of=AT)
        assert out["timeframes"]["1H"]["reason"]=="INVALID_OHLCV"
        assert out["status"]=="PARTIAL"


def test_future_bar_is_rejected_not_filtered_as_forming():
    src=good()
    src["timeframes"]["5M"]["bars"][-1]["open_time"]=int((AT+timedelta(minutes=10)).timestamp()*1000)
    src["timeframes"]["5M"]["bars"][-1]["close_time"]=src["timeframes"]["5M"]["bars"][-1]["open_time"]+300_000-1
    out=summarize_m9b_closed_btc_bars(src,as_of=AT)
    assert out["timeframes"]["5M"]["reason"] in ("NONCONTIGUOUS_OR_DUPLICATED_BARS","FUTURE_CANDLE_OPEN")


def test_insufficient_closed_bars_cannot_claim_complete():
    src=good()
    src["timeframes"]["D1"]["bars"]=src["timeframes"]["D1"]["bars"][-25:]
    out=summarize_m9b_closed_btc_bars(src,as_of=AT)
    assert out["timeframes"]["D1"]["reason"]=="INSUFFICIENT_CLOSED_BARS"
    assert out["status"]=="PARTIAL"


def test_no_timezone_means_no_causal_clock():
    with pytest.raises(ValueError,match="TIMEZONE_REQUIRED"):
        summarize_m9b_closed_btc_bars(good(),as_of=datetime(2026,10,8,8,54))


def test_closed_timeframe_context_does_not_override_m9b_smc_completeness():
    from importlib.util import spec_from_file_location,module_from_spec
    from pathlib import Path
    root=Path(__file__).parents[1]
    path=root/"tests/test_spot_v4_macro_m9b_btc_quality_v1.py"
    spec=spec_from_file_location("m9b_closed_btc_cross_fixture",path)
    m=module_from_spec(spec);spec.loader.exec_module(m)
    source=m.packet()
    source["technical_smc"]=good()
    source["generated_at"]=AT.isoformat()
    # Price references the forming 1H bar's recorded close, not last trade.
    source["candidate_stage_inputs"]["current_price"]=source["technical_smc"]["timeframes"]["1H"]["last_bar"]["close"]
    import hashlib,json
    source["provenance"].pop("packet_sha256")
    source["provenance"]["packet_sha256"]=hashlib.sha256(json.dumps(source,sort_keys=True,separators=(",",":"),ensure_ascii=False,default=str).encode()).hexdigest()
    from screener_v33.spot_v4.macro_m9b_btc_quality_v1 import assess_m9b_btc_sop_quality
    result=assess_m9b_btc_sop_quality(source,as_of=AT)
    assert result["closed_bar_evidence"]["status"]=="CLOSED_BAR_EVIDENCE_AVAILABLE"
    assert result["section_status"]["btc_technical_geometry"]=="PARTIAL"
    assert "UNCONFIRMED_FORMING_TF_CANDLES" in str(result["blockers"])
    from screener_v33.spot_v4.macro_weekly_source_packet_v1 import build_weekly_source_packet
    packet=build_weekly_source_packet(week_id="2026-10-05/2026-10-11",generated_at=AT.isoformat(),btc_sop_packet=source,btc_source_quality=result)
    assert packet["btc_technical_geometry"]["closed_bar_evidence"]["complete_timeframe_count"]==8
    assert packet["completeness"]["section_status"]["btc_technical_geometry"]=="PARTIAL"
    assert packet["btc_technical_geometry"]["status"]=="PARTIAL"