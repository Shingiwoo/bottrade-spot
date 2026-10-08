from __future__ import annotations

from datetime import UTC,datetime,timedelta
from importlib.util import spec_from_file_location,module_from_spec
from pathlib import Path
import hashlib,json,sys
import pytest

from screener_v33.spot_v4.macro_m9b_btc_closed_15m_flow_v1 import summarize_m9b_closed_15m_flow

NOW=datetime(2026,10,8,8,30,30,tzinfo=UTC)
REPO=Path(__file__).parents[1]


def bars(asof=NOW,quote=1000.0,buy_ratio=.6,count=20):
    current_open=(int(asof.timestamp())//900)*900
    ret=[]
    for i in range(count):
        st=(current_open-(count-1-i)*900)*1000
        ret.append({
            "open_time":st,"close_time":st+900_000-1,
            "quote_volume":float(quote),
            "taker_buy_quote":float(quote)*buy_ratio,
            "close":100000.0,
        })
    return ret


def fixture():
    p=REPO/"tests/test_spot_v4_macro_m9b_btc_quality_v1.py"
    spec=spec_from_file_location("m9b_closed15m_quality_fixture",p)
    m=module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
    return m.packet()


def rehash(obj):
    obj["provenance"].pop("packet_sha256",None)
    obj["provenance"]["packet_sha256"]=hashlib.sha256(json.dumps(
        obj,sort_keys=True,separators=(",",":"),ensure_ascii=False,default=str
    ).encode("utf-8")).hexdigest()


def test_four_closed_spot_and_usdm_bars_aligned_and_forming_ignored():
    spot=bars(quote=1000,buy_ratio=.60)
    fut=bars(quote=2500,buy_ratio=.35)
    out=summarize_m9b_closed_15m_flow(spot,fut,as_of=NOW)
    assert out["status"]=="CLOSED_FLOW_AVAILABLE"
    assert out["btc_15m_source_window_aligned"] is True
    assert out["uses_forming_candles"] is False
    assert out["spot"]["closed_bar_count"]==19
    assert out["futures"]["closed_bar_count"]==19
    assert out["spot"]["recent_4bar_quote_volume"]==4000
    assert out["futures"]["recent_4bar_quote_volume"]==10000
    assert out["futures_spot_quote_volume_ratio_4bar"]==2.5
    assert out["spot"]["taker_buy_ratio_4bar"]==pytest.approx(.6)
    assert out["futures"]["taker_buy_ratio_4bar"]==pytest.approx(.35)
    assert out["spot"]["taker_buy_sell_delta_quote_4bar"]==pytest.approx(800)
    assert out["spot"]["rvol_4_vs_prior12"]==pytest.approx(1)
    assert out["spot"]["last_closed_candle_utc"]==out["futures"]["last_closed_candle_utc"]
    assert out["funding_settlement_from_this_15m_stream"] is False
    assert out["m9f_reaction_eligible"] is False


def test_forming_candle_volume_magnitude_does_not_change_result():
    a=bars();b=bars(quote=1300)
    before=summarize_m9b_closed_15m_flow(a,b,as_of=NOW)
    a[-1]["quote_volume"]=100000000
    a[-1]["taker_buy_quote"]=100000000
    b[-1]["quote_volume"]=70000000
    b[-1]["taker_buy_quote"]=0
    after=summarize_m9b_closed_15m_flow(a,b,as_of=NOW)
    assert after["spot"]["recent_4bar_quote_volume"]==before["spot"]["recent_4bar_quote_volume"]
    assert after["futures"]["taker_buy_ratio_4bar"]==before["futures"]["taker_buy_ratio_4bar"]


@pytest.mark.parametrize("mod,reason",[
    ("missing","FUTURES_INSUFFICIENT_CLOSED_16_BARS"),
    ("gap","FUTURES_CANDLE_NOT_CONTIGUOUS"),
    ("bad_taker","FUTURES_QUOTE_TAKER_INVALID"),
    ("future","FUTURES_FUTURE_CANDLE_OPEN"),
])
def test_invalid_futures_cannot_claim_complete(mod,reason):
    spot=bars();fut=bars()
    if mod=="missing":fut=fut[-14:]
    elif mod=="gap":
        fut[-5]["open_time"]+=900000
        fut[-5]["close_time"]+=900000
    elif mod=="bad_taker":fut[-4]["taker_buy_quote"]=fut[-4]["quote_volume"]+50
    elif mod=="future":
        fut[-1]["open_time"]+=900000
        fut[-1]["close_time"]+=900000
    out=summarize_m9b_closed_15m_flow(spot,fut,as_of=NOW)
    assert out["status"]=="WAIT_CLOSED_FLOW_SOURCE"
    assert reason in out["blockers"] or (
        mod=="future" and "FUTURES_CANDLE_NOT_CONTIGUOUS" in out["blockers"])


def test_spot_and_futures_different_closed_hours_rejected():
    spot=bars()
    fut=bars(asof=NOW-timedelta(minutes=30))
    out=summarize_m9b_closed_15m_flow(spot,fut,as_of=NOW)
    assert out["status"]=="WAIT_CLOSED_FLOW_SOURCE"
    assert "SPOT_FUTURES_CLOSED_CANDLE_WINDOW_MISMATCH" in out["blockers"]


def test_stale_last_close_rejected():
    start=NOW-timedelta(minutes=40)
    out=summarize_m9b_closed_15m_flow(bars(asof=start),bars(asof=start),as_of=NOW)
    assert out["status"]=="WAIT_CLOSED_FLOW_SOURCE"
    assert "SPOT_LAST_CLOSED_BAR_STALE" in out["blockers"]


def test_negative_or_nan_taker_ratio_never_accepted():
    for bad in (-10,float("nan"),float("inf")):
        a=bars()
        a[-10]["taker_buy_quote"]=bad
        d=summarize_m9b_closed_15m_flow(a,bars(),as_of=NOW)
        assert d["status"]=="WAIT_CLOSED_FLOW_SOURCE"


def test_missing_exact_timezone_rejected():
    with pytest.raises(ValueError,match="TIMEZONE_REQUIRED"):
        summarize_m9b_closed_15m_flow(bars(),bars(),as_of=datetime(2026,10,8,8,30))


def test_btc_quality_recomputes_from_native_spot_and_usdm_data():
    from screener_v33.spot_v4.macro_m9b_btc_quality_v1 import assess_m9b_btc_sop_quality
    from screener_v33.spot_v4.macro_weekly_source_packet_v1 import build_weekly_source_packet
    packet=fixture()
    spot=bars()
    future=bars(quote=2000,buy_ratio=.45)
    packet["technical_smc"]["timeframes"]["15M"]["bars"]=spot
    packet["technical_smc"]["timeframes"]["15M"]["last_bar"]=spot[-1]
    packet["flow_positioning"]["futures"]["klines_15m"]=future
    packet["flow_positioning"]["closed_15m_flow"]=summarize_m9b_closed_15m_flow(spot,future,as_of=NOW)
    funding=packet["flow_positioning"]["futures"]["funding"]
    funding.update({
      "premium_snapshot_exchange_time_ms":int((NOW-timedelta(seconds=7)).timestamp()*1000),
      "premium_snapshot_time_source":"BINANCE_USDM_PREMIUM_INDEX.time",
      "last_funding_settlement_observed":False,
    })
    rehash(packet)
    quality=assess_m9b_btc_sop_quality(packet,as_of=NOW)
    assert quality["closed_15m_flow_evidence"]["status"]=="CLOSED_FLOW_AVAILABLE"
    assert "CLOSED_15M_FLOW_UNAVAILABLE_OR_INVALID" not in str(quality["blockers"])
    assert "ROLLING_SPOT_VOLUME_INCLUDES_FORMING_CANDLES" not in str(quality["blockers"])
    assert quality["closed_15m_flow_evidence"]["spot"]["recent_4bar_quote_volume"]==4000
    m9b=build_weekly_source_packet(
        week_id="2026-10-05/2026-10-11",
        generated_at=NOW.isoformat(),btc_sop_packet=packet,btc_source_quality=quality,
    )
    assert m9b["btc_spot_futures_flow"]["closed_15m_flow_evidence"]["status"]=="CLOSED_FLOW_AVAILABLE"
    assert m9b["completeness"]["gate_status"]!="READY_FOR_REASONING"


def test_forged_flow_receipt_does_not_override_source_rows():
    from screener_v33.spot_v4.macro_m9b_btc_quality_v1 import assess_m9b_btc_sop_quality
    packet=fixture()
    sp=bars();ft=bars()
    packet["technical_smc"]["timeframes"]["15M"]["bars"]=sp
    packet["flow_positioning"]["futures"]["klines_15m"]=ft
    claimed=summarize_m9b_closed_15m_flow(sp,ft,as_of=NOW)
    claimed["spot"]["taker_buy_ratio_4bar"]=.9999
    packet["flow_positioning"]["closed_15m_flow"]=claimed
    rehash(packet)
    quality=assess_m9b_btc_sop_quality(packet,as_of=NOW)
    assert "CLOSED_15M_SUMMARY_SOURCE_MISMATCH" in str(quality["blockers"])
    assert quality["section_status"]["btc_spot_futures_flow"]=="PARTIAL"


def test_collector_reuses_existing_futures_kline_endpoint_no_new_polling():
    source=(REPO/"scripts/spot_v4_sop_analysis_data_packet_v2.py").read_text()
    assert 'lambda: _futures_klines(symbol, "15m", 20)' in source
    assert '"klines_15m": futures_15m' in source
    assert 'CLOSED_15M_MODEL.summarize_m9b_closed_15m_flow' in source