from __future__ import annotations

"""Fail-closed, read-only BTC source admission for optional M9B previews.

A SOP packet's generated_at is retrieval time, NOT an exchange-observed
timestamp. Only exchange candle/OI/taker record timestamps can establish
freshness. Forming candles do NOT confirm HTF breakouts or final RVOL.
"""
from datetime import UTC, datetime
from typing import Any, Mapping
import hashlib
import json
import math

SCHEMA="SPOT_V4_MACRO_M9B_BTC_QUALITY_V1"
MAX_CAPTURE_AGE_SECONDS=900
MAX_SPOT_5M_BAR_AGE_SECONDS=600
MAX_1H_POSITIONING_AGE_SECONDS=7200
TF_REQUIRED=("D1","4H","1H","15M","5M")
TIMES={"D1":86400,"4H":14400,"1H":3600,"15M":900,"5M":300}
AUTHORITY={"decision_authority":"NONE","ready_effect":"NONE","execution_effect":"NONE"}


def _mapping(value:Any)->Mapping[str,Any]:
    return value if isinstance(value,Mapping) else {}


def _ts(value:Any)->datetime|None:
    try:
        v=datetime.fromisoformat(str(value).replace("Z","+00:00"))
        return v.astimezone(UTC) if v.utcoffset() is not None else None
    except (TypeError,ValueError,OverflowError):
        return None


def _source_millis(value:Any)->datetime|None:
    if isinstance(value,bool):
        return None
    try:
        number=int(value)
        if number<946684800000:
            return None
        return datetime.fromtimestamp(number/1000,UTC)
    except (ValueError,TypeError,OSError,OverflowError):
        return None


def _positive(value:Any)->bool:
    try:
        return not isinstance(value,bool) and math.isfinite(float(value)) and float(value)>0
    except (ValueError,TypeError):
        return False


def _finite(value:Any)->bool:
    try:
        return not isinstance(value,bool) and math.isfinite(float(value))
    except (ValueError,TypeError):
        return False


def _current(exchange_at:datetime|None,as_of:datetime,age:int)->bool:
    return exchange_at is not None and 0<=(as_of-exchange_at).total_seconds()<=age


def assess_m9b_btc_sop_quality(
    packet:Mapping[str,Any]|None, *, as_of:datetime
)->dict[str,Any]:
    if not isinstance(as_of,datetime) or as_of.utcoffset() is None:
        raise ValueError("M9B_BTC_AS_OF_TIMEZONE_REQUIRED")
    now=as_of.astimezone(UTC)
    def make(statuses:dict[str,str], blockers:list[str], **extra:Any)->dict[str,Any]:
        return {
            "schema":SCHEMA,
            "status":"BTC_EVIDENCE_USABLE" if all(x=="COMPLETE" for x in statuses.values())
                else "BTC_EVIDENCE_PARTIAL" if any(x!="UNAVAILABLE" for x in statuses.values())
                else "WAIT_BTC_SOURCE",
            "section_status":statuses,
            "blockers":sorted(set(blockers)),
            "authority":dict(AUTHORITY),
            "m9f_reaction_eligible":False,
            "m9b_weekly_publish_allowed":False,
            "btc_price_kind":"LAST_OBSERVED_FORMING_1H_CANDLE_CLOSE_NOT_LAST_TRADE",
            "price_source":"BINANCE_SPOT_KLINE_1H",
            "network_call_count":0,
            "canonical_macro_pointer_mutation":False,
            **extra,
        }
    unavailable={key:"UNAVAILABLE" for key in (
        "btc_current_state","btc_technical_geometry","btc_spot_futures_flow")}
    if not isinstance(packet,Mapping):
        return make(unavailable,["SOP_BTC_PACKET_MISSING"])
    errors=[]
    if packet.get("packet_version")!="SOP_ANALYSIS_DATA_PACKET_V2":
        errors.append("SOP_PACKET_VERSION_INVALID")
    if packet.get("symbol")!="BTCUSDT":
        errors.append("BTCUSDT_SYMBOL_REQUIRED")
    authority=_mapping(packet.get("authority"))
    if authority.get("decision_authority")!="NONE" or authority.get("execution_effect")!="NONE" or authority.get("read_only") is not True:
        errors.append("SOP_TRADING_AUTHORITY_NOT_NONE")
    provenance=_mapping(packet.get("provenance"))
    claimed=str(provenance.get("packet_sha256") or "")
    if len(claimed)!=64:
        errors.append("SOP_PACKET_HASH_MISSING")
    else:
        body=dict(packet)
        body["provenance"]=dict(provenance)
        body["provenance"].pop("packet_sha256",None)
        calculated=hashlib.sha256(
            json.dumps(body,sort_keys=True,separators=(",",":"),
                       ensure_ascii=False,default=str).encode("utf-8")
        ).hexdigest()
        if calculated!=claimed:
            errors.append("SOP_PACKET_HASH_MISMATCH")
    captured=_ts(packet.get("generated_at"))
    if not _current(captured,now,MAX_CAPTURE_AGE_SECONDS):
        errors.append("SOP_CAPTURE_STALE_OR_FUTURE")
    if errors:
        return make(unavailable,errors,source_packet_sha256=claimed or None)
    assert captured is not None
    from .macro_m9b_btc_visible_spot_depth_v1 import analyze_btc_visible_spot_depth
    visible_spot_depth=analyze_btc_visible_spot_depth(
        _mapping(_mapping(packet.get("flow_positioning")).get("order_book")),
        as_of=captured,
    )
    stage=_mapping(packet.get("candidate_stage_inputs"))
    technical=_mapping(packet.get("technical_smc"))
    tfs=_mapping(technical.get("timeframes"))
    spot_flow=_mapping(_mapping(packet.get("flow_positioning")).get("spot"))
    futures=_mapping(_mapping(packet.get("flow_positioning")).get("futures"))
    from .macro_m9b_btc_participant_positioning_v1 import summarize_btc_participant_positioning_proxy
    participant_positioning=summarize_btc_participant_positioning_proxy(
        futures,as_of=captured,
    )
    oi=_mapping(futures.get("open_interest"))
    taker=_mapping(futures.get("taker_long_short"))
    funding=_mapping(futures.get("funding"))
    claimed_15m_flow=_mapping(_mapping(packet.get("flow_positioning")).get("closed_15m_flow"))
    from .macro_m9b_btc_closed_15m_flow_v1 import summarize_m9b_closed_15m_flow
    # Independently recalculate the receipt from original exchange rows,
    # with the verified SOP packet capture cutoff. Source hash checks above
    # protect the packet body; receipt claims are NOT source authority.
    closed_15m_flow=summarize_m9b_closed_15m_flow(
        _mapping(tfs.get("15M")).get("bars"),
        futures.get("klines_15m"),
        as_of=captured,
    )
    from .macro_m9b_btc_closed_bars_v1 import summarize_m9b_closed_btc_bars
    closed_bar_evidence=summarize_m9b_closed_btc_bars(technical,as_of=captured)
    from .macro_m9b_btc_causal_swing_v1 import summarize_m9b_btc_causal_swings
    causal_swing_evidence=summarize_m9b_btc_causal_swings(technical,as_of=captured)
    leg_errors={"btc_current_state":[],"btc_technical_geometry":[],"btc_spot_futures_flow":[]}
    srcs={}
    forming=[]
    for label in TF_REQUIRED:
        tf=_mapping(tfs.get(label))
        last=_mapping(tf.get("last_bar"))
        candle_open=_source_millis(last.get("open_time"))
        candle_close=_source_millis(last.get("close_time"))
        srcs[label]=candle_open.isoformat() if candle_open else None
        interval=TIMES[label]
        if not _current(candle_open,captured,interval+60):
            leg_errors["btc_technical_geometry"].append("MISSING_OR_STALE_"+label+"_KLINE")
        if candle_open is not None and candle_close is not None:
            if not 0<(candle_close-candle_open).total_seconds()<=interval+2:
                leg_errors["btc_technical_geometry"].append("KLINE_INTERVAL_INVALID_"+label)
            if candle_close>captured:
                forming.append(label)
        else:
            leg_errors["btc_technical_geometry"].append("KLINE_TIMESTAMP_MISSING_"+label)
        if not _positive(last.get("close")):
            leg_errors["btc_technical_geometry"].append("KLINE_PRICE_INVALID_"+label)
    last1h=_mapping(_mapping(tfs.get("1H")).get("last_bar"))
    stage_price=stage.get("current_price")
    if not _positive(stage_price) or not _positive(last1h.get("close")):
        leg_errors["btc_current_state"].append("BTC_PRICE_MISSING")
    elif abs(float(stage_price)-float(last1h["close"]))>1e-8:
        leg_errors["btc_current_state"].append("BTC_PRICE_NOT_ALIGNED_WITH_1H_CANDLE")
    for label in ("1H","5M"):
        open_at=_source_millis(_mapping(_mapping(tfs.get(label)).get("last_bar")).get("open_time"))
        if not _current(open_at,captured,TIMES[label]+60):
            leg_errors["btc_current_state"].append("BTC_PRICE_CANDLE_STALE_OR_FUTURE_"+label)
    closed_spot=_mapping(closed_15m_flow.get("spot"))
    closed_futures=_mapping(closed_15m_flow.get("futures"))
    if (claimed_15m_flow.get("status")=="CLOSED_FLOW_AVAILABLE"
            and closed_15m_flow.get("status")=="CLOSED_FLOW_AVAILABLE"):
        for venue in ("spot","futures"):
            source=_mapping(claimed_15m_flow.get(venue))
            verified=_mapping(closed_15m_flow.get(venue))
            for field in ("last_closed_candle_utc","latest_closed_open_times_ms",
                          "recent_4bar_quote_volume","prior_12bar_quote_volume",
                          "taker_buy_quote_volume_4bar","taker_buy_ratio_4bar"):
                if source.get(field)!=verified.get(field):
                    leg_errors["btc_spot_futures_flow"].append(
                        "CLOSED_15M_SUMMARY_SOURCE_MISMATCH")
                    break
    if (closed_15m_flow.get("schema")!="SPOT_V4_MACRO_M9B_BTC_CLOSED_15M_FLOW_V1"
        or closed_15m_flow.get("status")!="CLOSED_FLOW_AVAILABLE"
        or closed_15m_flow.get("btc_15m_source_window_aligned") is not True
        or closed_15m_flow.get("uses_forming_candles") is not False
        or closed_spot.get("status")!="COMPLETE"
        or closed_futures.get("status")!="COMPLETE"):
        leg_errors["btc_spot_futures_flow"].append("CLOSED_15M_FLOW_UNAVAILABLE_OR_INVALID")
    else:
        if not _positive(closed_spot.get("recent_4bar_quote_volume")):
            leg_errors["btc_spot_futures_flow"].append("CLOSED_SPOT_VOLUME_INVALID")
        if not _positive(closed_spot.get("rvol_4_vs_prior12")):
            leg_errors["btc_spot_futures_flow"].append("CLOSED_SPOT_RVOL_INVALID")
        if not _finite(closed_spot.get("taker_buy_ratio_4bar")) or not 0<=float(closed_spot["taker_buy_ratio_4bar"])<=1:
            leg_errors["btc_spot_futures_flow"].append("CLOSED_SPOT_TAKER_INVALID")
        if not _positive(closed_futures.get("recent_4bar_quote_volume")):
            leg_errors["btc_spot_futures_flow"].append("CLOSED_FUTURES_VOLUME_INVALID")
        if not _finite(closed_futures.get("taker_buy_ratio_4bar")) or not 0<=float(closed_futures["taker_buy_ratio_4bar"])<=1:
            leg_errors["btc_spot_futures_flow"].append("CLOSED_FUTURES_TAKER_INVALID")
        srcs["last_closed_spot_15m"]=closed_spot.get("last_closed_candle_utc")
        srcs["last_closed_futures_15m"]=closed_futures.get("last_closed_candle_utc")
    if futures.get("available") is not True:
        leg_errors["btc_spot_futures_flow"].append("FUTURES_UNAVAILABLE")
    if oi.get("status")!="COMPLETE" or not _positive(oi.get("current_open_interest_value")):
        leg_errors["btc_spot_futures_flow"].append("OI_CURRENT_VALUE_MISSING")
    if not all(_finite(oi.get("change_"+t+"_pct")) for t in ("1h","8h","24h")):
        leg_errors["btc_spot_futures_flow"].append("OI_CHANGE_SERIES_MISSING")
    history=oi.get("history_72h")
    if not isinstance(history,list) or len(history)<25:
        leg_errors["btc_spot_futures_flow"].append("OI_HISTORICAL_24H_WINDOW_INCOMPLETE")
    elif not all(isinstance(row,Mapping) and
                 _positive(row.get("open_interest_value")) and
                 _source_millis(row.get("timestamp")) is not None for row in history):
        leg_errors["btc_spot_futures_flow"].append("OI_HISTORICAL_DATA_INVALID")
    else:
        observed_ms=[int(row["timestamp"]) for row in history]
        if (any(b<=a for a,b in zip(observed_ms,observed_ms[1:]))
                or (observed_ms[-1]-observed_ms[-25])<23*3600000):
            leg_errors["btc_spot_futures_flow"].append("OI_HISTORICAL_WINDOW_NOT_24H")
    last_oi=_source_millis(history[-1].get("timestamp")) if isinstance(history,list) and history and isinstance(history[-1],Mapping) else None
    srcs["futures_oi_1h"]=last_oi.isoformat() if last_oi else None
    if not _current(last_oi,captured,MAX_1H_POSITIONING_AGE_SECONDS):
        leg_errors["btc_spot_futures_flow"].append("OI_EXCHANGE_TIMESTAMP_STALE_OR_MISSING")
    taker_at=_source_millis(taker.get("timestamp"))
    srcs["futures_taker_1h"]=taker_at.isoformat() if taker_at else None
    if taker.get("status")!="COMPLETE" or not _positive(taker.get("buy_sell_ratio")):
        leg_errors["btc_spot_futures_flow"].append("FUTURES_TAKER_UNAVAILABLE")
    if not _current(taker_at,captured,MAX_1H_POSITIONING_AGE_SECONDS):
        leg_errors["btc_spot_futures_flow"].append("FUTURES_TAKER_TIMESTAMP_STALE_OR_MISSING")
    if funding.get("status")!="COMPLETE" or not _finite(funding.get("last_funding_rate_pct")):
        leg_errors["btc_spot_futures_flow"].append("FUNDING_UNAVAILABLE")
    # Native Binance premiumIndex.time dates the mark-price/funding
    # *snapshot*, never the funding settlement. nextFundingTime is future
    # schedule, not proof of a previous paid funding event.
    premium_at=_source_millis(funding.get("premium_snapshot_exchange_time_ms"))
    srcs["futures_premium_snapshot"]=premium_at.isoformat() if premium_at else None
    if (funding.get("premium_snapshot_time_source")!="BINANCE_USDM_PREMIUM_INDEX.time"
            or not _current(premium_at,captured,120)):
        leg_errors["btc_spot_futures_flow"].append("FUNDING_PREMIUM_SNAPSHOT_TIME_MISSING_OR_STALE")
    if funding.get("last_funding_settlement_observed") not in (False,None):
        leg_errors["btc_spot_futures_flow"].append("FUNDING_SETTLEMENT_PROVENANCE_INVALID")
    if not _positive(futures.get("volume_1h_quote")) and closed_futures.get("status")!="COMPLETE":
        leg_errors["btc_spot_futures_flow"].append("FUTURES_VOLUME_UNAVAILABLE")
    statuses={
        key:("COMPLETE" if not reasons else "PARTIAL")
        for key,reasons in leg_errors.items()
    }
    if forming:
        statuses["btc_technical_geometry"]="PARTIAL"
        leg_errors["btc_technical_geometry"].append("UNCONFIRMED_FORMING_TF_CANDLES")
    # The old rolling legacy fields may include forming candles. The M9B
    # admission uses ONLY the separately verified aligned closed-15M subset.
    if closed_15m_flow.get("status")!="CLOSED_FLOW_AVAILABLE":
        statuses["btc_spot_futures_flow"]="PARTIAL"
    blockers=[key+":"+detail for key,values in leg_errors.items() for detail in values]
    return make(
        statuses,blockers,
        source_packet_sha256=claimed,
        closed_bar_evidence=closed_bar_evidence,
        causal_swing_evidence=causal_swing_evidence,
        closed_15m_flow_evidence=dict(closed_15m_flow),
        visible_spot_orderbook_evidence=visible_spot_depth,
        participant_positioning_proxy_evidence=participant_positioning,
        exchange_source_times=srcs,
        forming_candle_timeframes=sorted(forming),
        price_value=float(stage_price) if _positive(stage_price) else None,
        packet_captured_at=captured.isoformat(),
        price_last_trade_verified=False,
        technical_closed_candle_confirmation_verified=not bool(forming),
        futures_history_is_1h_not_5m=True,
        source_error_count=len(packet.get("source_errors") or []),
    )