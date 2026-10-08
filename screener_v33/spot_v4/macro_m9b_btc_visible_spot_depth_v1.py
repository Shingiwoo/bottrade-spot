from __future__ import annotations

"""Read-only BTC Spot visible order-book depth evidence, NOT liquidation map.

Binance /api/v3/depth limit=100 reports an incomplete and cancelable L2
snapshot. Local receipt time is not an exchange market-data event clock.
"""
from datetime import UTC, datetime
from math import isfinite
from typing import Any, Mapping

SCHEMA="SPOT_V4_M9B_BTC_VISIBLE_SPOT_ORDERBOOK_EVIDENCE_V1"
SOURCE="BINANCE_SPOT_BTCUSDT_DEPTH_L100"
ORIGIN="LOCAL_CLIENT_RESPONSE_RECEIVED_AT_NOT_EXCHANGE_EVENT_TIME"
BANDS=("0.25pct","0.5pct","1pct")
MAX_AGE_SECONDS=120.0

def _positive(value:Any)->float|None:
    if isinstance(value,bool):
        return None
    try:
        num=float(value)
    except (TypeError,ValueError,OverflowError):
        return None
    return num if isfinite(num) and num>0 else None

def _nonnegative(value:Any)->float|None:
    if isinstance(value,bool):
        return None
    try:
        num=float(value)
    except (TypeError,ValueError,OverflowError):
        return None
    return num if isfinite(num) and num>=0 else None

def analyze_btc_visible_spot_depth(raw:Mapping[str,Any]|None,*,as_of:datetime)->dict[str,Any]:
    if not isinstance(as_of,datetime) or as_of.utcoffset() is None:
        raise ValueError("DEPTH_AUDIT_TIMEZONE_REQUIRED")
    as_of=as_of.astimezone(UTC)
    blockers=[]
    source=dict(raw) if isinstance(raw,Mapping) else {}
    if (source.get("status")!="COMPLETE"
        or source.get("source_id")!=SOURCE
        or source.get("source_endpoint")!="/api/v3/depth"
        or source.get("requested_depth_limit")!=100):
        blockers.append("SPOT_L2_BTC_DEPTH_SOURCE_IDENTITY_MISSING")
    if source.get("timestamp_origin")!=ORIGIN:
        blockers.append("LOCAL_OBSERVATION_TIME_PROVENANCE_MISSING")
    if source.get("exchange_last_update_id_kind")!="ORDER_BOOK_SEQUENCE_NOT_TIMESTAMP":
        blockers.append("EXCHANGE_UPDATE_ID_SEMANTIC_MISSING")
    seq=source.get("exchange_last_update_id")
    if isinstance(seq,bool) or not isinstance(seq,int) or seq<=0:
        blockers.append("EXCHANGE_DEPTH_UPDATE_SEQUENCE_INVALID")
    observed=None
    try:
        observed=datetime.fromisoformat(str(source["observed_at_utc"]).replace("Z","+00:00"))
        if observed.utcoffset() is None:
            observed=None
    except (KeyError,TypeError,ValueError,OverflowError):
        pass
    age=None
    if observed is None:
        blockers.append("SPOT_DEPTH_RETRIEVAL_TIMESTAMP_MISSING")
    else:
        observed=observed.astimezone(UTC)
        age=(as_of-observed).total_seconds()
        if not -1<=age<=MAX_AGE_SECONDS:
            blockers.append("SPOT_DEPTH_SNAPSHOT_STALE_OR_FUTURE")
    bid=_positive(source.get("best_bid"))
    ask=_positive(source.get("best_ask"))
    spread=_nonnegative(source.get("spread_pct"))
    if bid is None or ask is None or bid>=ask or spread is None:
        blockers.append("SPOT_DEPTH_BEST_BID_ASK_INVALID")
    elif abs(spread-((ask-bid)/((ask+bid)/2)*100))>1e-6:
        blockers.append("SPOT_DEPTH_SPREAD_NOT_CONSISTENT")
    buckets={}
    prior_bid=0.0
    prior_ask=0.0
    depth=source.get("depth")
    depth=depth if isinstance(depth,Mapping) else {}
    for band in BANDS:
        row=depth.get(band)
        row=row if isinstance(row,Mapping) else {}
        b=_nonnegative(row.get("bid_notional"))
        a=_nonnegative(row.get("ask_notional"))
        share=_nonnegative(row.get("bid_share"))
        if b is None or a is None or b+a<=0 or share is None or share>1:
            blockers.append("SPOT_DEPTH_"+band+"_NOTIONAL_INVALID")
            continue
        if abs(share-b/(a+b))>1e-6:
            blockers.append("SPOT_DEPTH_"+band+"_BID_SHARE_INCONSISTENT")
        if b+1e-5<prior_bid or a+1e-5<prior_ask:
            blockers.append("SPOT_DEPTH_"+band+"_CUMULATIVE_DEPTH_DECREASED")
        prior_bid,prior_ask=b,a
        buckets[band]={
            "bid_quote_notional":b,
            "ask_quote_notional":a,
            "total_quote_notional":b+a,
            "bid_share":share,
            "visible_bid_ask_notional_ratio":b/a if a>0 else None,
        }
    return {
        "schema":SCHEMA,
        "status":"VISIBLE_SPOT_DEPTH_SNAPSHOT_AVAILABLE" if not blockers else "WAIT_VISIBLE_SPOT_DEPTH_SOURCE",
        "source_id":SOURCE,
        "snapshot_observed_at_utc":observed.isoformat() if observed else None,
        "age_seconds_at_packet_capture":age,
        "exchange_last_update_id":seq if isinstance(seq,int) and not isinstance(seq,bool) and seq>0 else None,
        "exchange_last_update_id_is_timestamp":False,
        "timestamp_origin":ORIGIN,
        "best_bid":bid,
        "best_ask":ask,
        "spread_pct":spread,
        "bands":buckets if not blockers else {},
        "blockers":sorted(set(blockers)),
        "market_depth_levels_requested":100,
        "depth_coverage":"VISIBLE_LIMITED_CUMULATIVE_L2_L100_ONLY",
        "historical_orderbook_persistence_verified":False,
        "cancellation_or_spoof_resistance_verified":False,
        "liquidation_cluster_map_available":False,
        "stop_order_map_available":False,
        "institutional_attribution_available":False,
        "m9b_liquidity_context_auto_complete":False,
        "m9b_pre_pricing_auto_complete":False,
        "m9f_reaction_eligible":False,
        "decision_authority":"NONE",
        "execution_effect":"NONE",
    }