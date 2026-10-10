from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime, timedelta
import pytest

from screener_v33.spot_v4.macro_m9f_binance_btc_5m_v1 import (
    build_m9f_btc_binance_5m_evidence,
    M9FBinanceSourceError,
    project_btc_binance_5m_to_m3_evidence,
)

AT=datetime(2026,10,8,6,5,40,tzinfo=UTC)
def ms(d): return int(d.timestamp()*1000)


def raw():
    start=AT.replace(minute=0,second=0,microsecond=0)-timedelta(minutes=60)
    bars=[]
    for i in range(13):
        op=start+timedelta(minutes=i*5)
        # 05:00, 05:05, ..., 06:00; 13 closed bars at AT 06:05:40
        bars.append([ms(op),"100000","100050","99800",str(100000+i),"0.12",
                     ms(op)+299999,"1000",123,"0.01","550","0"])
    oi=[{"symbol":"BTCUSDT","sumOpenInterestValue":"8000000000","timestamp":ms(AT-timedelta(seconds=45))}]
    premium={"symbol":"BTCUSDT","time":ms(AT-timedelta(seconds=25)),"lastFundingRate":"-0.0000123"}
    taker=[{"buySellRatio":"1.13","timestamp":ms(AT-timedelta(seconds=85))}]
    captured={name:AT-timedelta(seconds=4) for name in
              ("spot_5m","futures_oi_5m","futures_funding","futures_taker_5m")}
    return {"spot_klines":bars,"futures_oi_rows":oi,"premium_index":premium,
            "futures_taker_rows":taker,"retrieved_at_by_source":captured}


def evaluate(inputs=None,at=AT):
    return build_m9f_btc_binance_5m_evidence(as_of=at,**(inputs or raw()))


def test_all_four_exchange_timestamped_legs_can_be_valid():
    result=evaluate()
    assert result["status"]=="SOURCE_READY",result["reasons"]
    assert result["source_count"]==4
    assert result["btc_flow"]["spot"]["bar_count"]==12
    assert result["btc_flow"]["spot"]["volume_1h_quote"]==12000.0
    assert result["btc_flow"]["spot"]["taker_buy_ratio_1h"]==.55
    assert result["btc_flow"]["funding"]["last_funding_rate_pct"]==pytest.approx(-0.00123)
    assert result["btc_flow"]["open_interest"]["current_open_interest_value"]==8_000_000_000
    assert result["btc_flow"]["futures_taker"]["buy_sell_ratio"]==1.13
    assert all(x["timestamp_class"]=="EXCHANGE_REPORTED" for x in result["source_manifest"].values())
    assert result["decision_authority"]==result["ready_effect"]==result["execution_effect"]=="NONE"
    assert result["publisher_enabled"] is False and result["m3_published"] is False


def test_forming_bar_must_not_enter_completed_one_hour_flow():
    payload=raw()
    forming=deepcopy(payload["spot_klines"][-1])
    forming[0]=ms(AT.replace(minute=5,second=0,microsecond=0))
    forming[6]=forming[0]+299999
    forming[7]="99999999"
    forming[10]="88888888"
    payload["spot_klines"].append(forming)
    result=evaluate(payload)
    assert result["status"]=="SOURCE_READY"
    assert result["btc_flow"]["spot"]["volume_1h_quote"]==12000


def test_missing_12_closed_bars_cannot_pass():
    payload=raw()
    payload["spot_klines"]=payload["spot_klines"][-11:]
    result=evaluate(payload)
    assert result["status"]=="WAIT_SOURCE"
    assert any("12_CLOSED_5M_BARS" in s for s in result["reasons"])
    assert result["btc_flow"] is None


def test_discontinuous_bar_history_cannot_pass():
    payload=raw()
    payload["spot_klines"].pop(5)
    result=evaluate(payload)
    assert result["status"]=="WAIT_SOURCE"
    assert any("NOT_CONTIGUOUS" in s for s in result["reasons"])


@pytest.mark.parametrize("leg",["futures_oi_rows","premium_index","futures_taker_rows"])
def test_future_exchangetimestamp_is_blocked(leg):
    payload=raw()
    late=ms(AT+timedelta(seconds=25))
    if leg=="futures_oi_rows":payload[leg][-1]["timestamp"]=late
    elif leg=="premium_index":payload[leg]["time"]=late
    else:payload[leg][-1]["timestamp"]=late
    result=evaluate(payload)
    assert result["status"]=="WAIT_SOURCE"
    assert result["btc_flow"] is None
    assert any("LOOKAHEAD" in s for s in result["reasons"])


@pytest.mark.parametrize("leg",["futures_oi_rows","premium_index","futures_taker_rows"])
def test_stale_exchangetimestamp_is_blocked(leg):
    payload=raw()
    old=ms(AT-timedelta(minutes=10))
    if leg=="futures_oi_rows":payload[leg][-1]["timestamp"]=old
    elif leg=="premium_index":payload[leg]["time"]=old
    else:payload[leg][-1]["timestamp"]=old
    result=evaluate(payload)
    assert result["status"]=="WAIT_SOURCE"
    assert any("SOURCE_TOO_OLD" in s for s in result["reasons"])


def test_spot_kline_future_close_in_old_window_is_excluded():
    payload=raw()
    # Every one of the 13 bars closes strictly after capture time.
    payload["retrieved_at_by_source"]["spot_5m"]=AT-timedelta(hours=2)
    result=evaluate(payload)
    assert result["status"]=="WAIT_SOURCE"
    assert any("SPOT_12_CLOSED_5M_BARS" in s for s in result["reasons"])


def test_false_spot_volume_and_taker_ratio_are_rejected():
    payload=raw()
    payload["spot_klines"][-1][10]="1300"
    result=evaluate(payload)
    assert result["status"]=="WAIT_SOURCE"
    assert any("SPOT_KLINE_TAKER_EXCEEDS_VOLUME" in s for s in result["reasons"])


def test_unverified_funding_and_wrong_btc_symbol_block():
    payload=raw()
    payload["premium_index"]["symbol"]="ETHUSDT"
    assert evaluate(payload)["status"]=="WAIT_SOURCE"
    payload=raw()
    payload["premium_index"]["lastFundingRate"]=None
    assert evaluate(payload)["status"]=="WAIT_SOURCE"


def test_capture_timestamp_from_future_fails():
    payload=raw()
    payload["retrieved_at_by_source"]["futures_oi_5m"]=AT+timedelta(seconds=1)
    result=evaluate(payload)
    assert result["status"]=="WAIT_SOURCE"
    assert any("LOOKAHEAD" in s for s in result["reasons"])


def test_market_source_cannot_publish_m3_without_crossmarket():
    result=evaluate()
    assert result["status"]=="SOURCE_READY"
    assert "cross_market_evidence" not in result
    assert result["m3_published"] is False
    assert result["network_call_count"] == 0


def test_missing_binance_market_source_must_be_wait_source():
    payload=raw()
    payload["futures_taker_rows"]=[]
    result=evaluate(payload)
    assert result["status"]=="WAIT_SOURCE"
    assert result["source_count"]==3


def _fallback_raw():
    sample=raw()
    sample["futures_taker_rows"]=[{
        "buySellRatio":"1.12",
        "timestamp":ms(AT-timedelta(minutes=7)),
    }]
    last=deepcopy(sample["spot_klines"][-1])
    last[7]="2000"
    last[10]="1100"
    sample["futures_klines"]=[last]
    sample["retrieved_at_by_source"]["futures_kline_5m"]=AT-timedelta(seconds=3)
    return sample


def test_stale_native_taker_can_use_closed_futures_kline_provenance():
    result=evaluate(_fallback_raw())
    assert result["status"]=="SOURCE_READY", result["reasons"]
    assert result["source_count"]==4
    assert result["btc_flow"]["futures_taker"]["value_kind"]=="KLINE_QUOTE_TAKER_BUY_SELL_RATIO"
    assert result["btc_flow"]["futures_taker"]["buy_sell_ratio"]==pytest.approx(1100/900)
    assert "KLINE_QUOTE_TAKER_5M" in result["source_manifest"]["futures_taker_5m"]["source_record_id"]
    assert result["m3_published"] is False


def test_futures_kline_fallback_must_be_closed_not_live_candle():
    payload=_fallback_raw()
    bar=payload["futures_klines"][-1]
    bar[0]=ms(AT.replace(minute=5,second=0,microsecond=0))
    bar[6]=bar[0]+299999
    result=evaluate(payload)
    assert result["status"]=="WAIT_SOURCE"
    assert any("FUTURES_KLINE_5M_NO_CLOSED_BAR" in s for s in result["reasons"])


def test_futures_kline_fallback_must_have_seller_liquidity():
    payload=_fallback_raw()
    payload["futures_klines"][0][10]=payload["futures_klines"][0][7]
    result=evaluate(payload)
    assert result["status"]=="WAIT_SOURCE"
    assert any("FUTURES_KLINE_TAKER_SIDE_ZERO" in s for s in result["reasons"])


def test_futures_kline_quote_ratio_has_distinct_definition():
    payload=_fallback_raw()
    result=evaluate(payload)
    assert result["status"]=="SOURCE_READY"
    assert result["btc_flow"]["futures_taker"]["value_kind"] != "NATIVE_TAKER_LONG_SHORT_RATIO"


def test_native_taker_still_prefers_native_with_same_data():
    payload=_fallback_raw()
    payload["futures_taker_rows"][-1]["timestamp"]=ms(AT-timedelta(seconds=50))
    result=evaluate(payload)
    assert result["status"]=="SOURCE_READY"
    assert result["btc_flow"]["futures_taker"]["buy_sell_ratio"]==1.12
    assert "KLINE" not in result["source_manifest"]["futures_taker_5m"]["source_record_id"]


def _live_oi_fallback_raw():
    sample=_fallback_raw()
    sample["futures_oi_rows"][-1]["timestamp"]=ms(AT-timedelta(minutes=8))
    sample["premium_index"]["markPrice"]="80000"
    sample["futures_oi_live"]={
        "symbol":"BTCUSDT", "openInterest":"101000",
        "time":ms(AT-timedelta(seconds=18)),
    }
    sample["retrieved_at_by_source"]["futures_oi_live"]=AT-timedelta(seconds=4)
    return sample


def test_stale_5m_oi_can_use_live_native_contracts_with_mark_estimate():
    result=evaluate(_live_oi_fallback_raw())
    assert result["status"]=="SOURCE_READY",result["reasons"]
    assert result["source_count"]==4
    oi=result["btc_flow"]["open_interest"]
    assert oi["open_interest_base_asset"]==101000
    assert oi["mark_price_usdt"]==80000
    assert oi["current_open_interest_value"]==8_080_000_000
    assert oi["value_native_exchange"] is False
    assert oi["value_kind"]=="ESTIMATED_USDT_NOTIONAL_AT_MARK_PRICE"
    assert "futures_oi_live" in result["source_manifest"]
    assert "futures_oi_5m" not in result["source_manifest"]


def test_live_oi_wrong_symbol_fails_closed():
    payload=_live_oi_fallback_raw()
    payload["futures_oi_live"]["symbol"]="ETHUSDT"
    result=evaluate(payload)
    assert result["status"]=="WAIT_SOURCE"
    assert any("LIVE_OI_SOURCE_MISSING_OR_SYMBOL_INVALID" in r for r in result["reasons"])


def test_live_oi_mark_price_timestamps_must_align():
    payload=_live_oi_fallback_raw()
    payload["premium_index"]["time"]=ms(AT-timedelta(minutes=3))
    result=evaluate(payload)
    assert result["status"]=="WAIT_SOURCE"
    assert any("LIVE_OI_MARK_TIME_MISMATCH" in r for r in result["reasons"])


def test_live_oi_fails_when_mark_missing_not_guessed():
    payload=_live_oi_fallback_raw()
    payload["premium_index"].pop("markPrice")
    result=evaluate(payload)
    assert result["status"]=="WAIT_SOURCE"
    assert any("mark_price" in r.lower() for r in result["reasons"])


def test_both_live_fallbacks_are_explicit_not_fabricated():
    result=evaluate(_live_oi_fallback_raw())
    assert result["status"]=="SOURCE_READY"
    assert result["btc_flow"]["futures_taker"]["value_kind"]=="KLINE_QUOTE_TAKER_BUY_SELL_RATIO"
    assert result["btc_flow"]["open_interest"]["value_kind"]=="ESTIMATED_USDT_NOTIONAL_AT_MARK_PRICE"
    assert result["m3_published"] is False

def test_m9f_binance_source_pure_projection_to_existing_m3_builder():
    from screener_v33.spot_v4.macro_reaction_snapshot_v1 import build_reaction_snapshot
    captured=evaluate(_live_oi_fallback_raw())
    assert captured["status"]=="SOURCE_READY"
    btc=project_btc_binance_5m_to_m3_evidence(captured)
    assert btc["btc"]["price"]>0
    assert len(btc["source_manifest"])==4
    assert btc["futures"]["open_interest"]["value_kind"]=="ESTIMATED_USDT_NOTIONAL_AT_MARK_PRICE"
    assert btc["futures"]["taker_ratio_value_kind"]=="KLINE_QUOTE_TAKER_BUY_SELL_RATIO"
    event_at=AT-timedelta(minutes=5,seconds=10)
    event={
        "schema":"SPOT_V4_MACRO_EVENT_STATE_V1",
        "event_state_id":"MES-CONTROLLED-M9F",
        "baseline_id":"MW-CONTROLLED",
        "event_id":"M9F-CONTROLLED-EVENT",
        "scheduled_at_utc":event_at.isoformat(),
        "event_cluster_id":None,
    }
    reaction=build_reaction_snapshot(
        event,checkpoint="T+5M",observed_at=AT.isoformat(),
        btc_evidence=btc,cross_market_evidence={},
        technical_acceptance="UNRESOLVED",
    )
    assert reaction["checkpoint"]=="T+5M"
    assert reaction["event_id"]=="M9F-CONTROLLED-EVENT"
    assert reaction["btc"]["price"]==btc["btc"]["price"]
    assert all(reaction["cross_market"][k]["status"]=="UNAVAILABLE" for k in ("us2y","us10y","dxy","oil"))
    assert len(reaction["source_manifest"])==4
    assert reaction["decision_authority"]==reaction["ready_effect"]==reaction["execution_effect"]=="NONE"


def test_m9f_projection_rejects_wait_source_without_printing_prices():
    sample=evaluate()
    sample["status"]="WAIT_SOURCE"
    sample["btc_flow"]=None
    with pytest.raises(M9FBinanceSourceError,match="VALIDATED_SOURCE_REQUIRED"):
        project_btc_binance_5m_to_m3_evidence(sample)


def test_m9f_projection_rejects_source_timestamp_future():
    sample=evaluate()
    sample["source_manifest"]["spot_5m"]["source_observed_at"]=(AT+timedelta(seconds=2)).isoformat()
    with pytest.raises(M9FBinanceSourceError,match="LEG_NOT_CAUSAL"):
        project_btc_binance_5m_to_m3_evidence(sample)


def test_m9f_projection_rejects_missing_cross_source_binding():
    sample=evaluate()
    sample["source_manifest"].pop("futures_funding")
    with pytest.raises(M9FBinanceSourceError,match="SOURCE_MANIFEST_INCOMPLETE"):
        project_btc_binance_5m_to_m3_evidence(sample)