"""R1 read-only multi-lane coin lifecycle context. No signal or trading authority."""
from datetime import datetime, timezone
from math import isfinite
from typing import Mapping

MODEL = "BS_LANE_LIFECYCLE_CONTEXT_R1"
LANES = {"FAST": ("15m","5m","1m"), "MEDIUM": ("4h","1h","15m"), "SWING": ("1w","1d","4h")}
TF = ("1m","3m","5m","15m","1h","4h","1d","1w")
MICRO = ("1m","3m","5m")

def utc(value):
    try: t=datetime.fromisoformat(str(value).replace("Z","+00:00"))
    except (TypeError,ValueError) as ex: raise ValueError("TIMESTAMP_INVALID") from ex
    if t.utcoffset() is None: raise ValueError("TIMESTAMP_TZ_REQUIRED")
    return t.astimezone(timezone.utc)

def check_time(value, cutoff):
    if value is not None and utc(value)>cutoff: raise ValueError("FUTURE_SOURCE_FORBIDDEN")

def numeric(value):
    if value is None or isinstance(value,bool): return None
    try: x=float(value)
    except (TypeError,ValueError): return None
    return x if isfinite(x) else None

def external(states, symbol, mcid, generation, cutoff):
    result={}
    if states is None: return result
    if not isinstance(states,Mapping): raise ValueError("TIMEFRAME_MAP_REQUIRED")
    for tf, r in states.items():
        if tf not in TF or not isinstance(r,Mapping) or r.get("symbol")!=symbol or r.get("timeframe")!=tf:
            raise ValueError("TIMEFRAME_SYMBOL_INVALID")
        if r.get("market_context_id")!=mcid: raise ValueError("MARKET_CONTEXT_ID_MISMATCH")
        if generation is not None and r.get("generation_id")!=generation: raise ValueError("GENERATION_MISMATCH")
        if not r.get("source_version"): raise ValueError("SOURCE_VERSION_REQUIRED")
        closed=utc(r.get("closed_bar_at")); observed=utc(r.get("observed_at"))
        if closed>observed or observed>cutoff: raise ValueError("FUTURE_OR_UNCLOSED_RECEIPT")
        m={k:r.get(k) or "UNKNOWN" for k in ("regime","phase","price_location","zone_type","structure_confirmation")}
        m["source_version"]=r["source_version"];m["closed_bar_at"]=r["closed_bar_at"]
        m["evidence_status"]="UPSTREAM_REPORTED_NOT_INDEPENDENTLY_CERTIFIED"
        if symbol=="BTCUSDT" and tf in MICRO:
            ev=r.get("micro_reversal_event")
            if ev is not None and (ev not in ("REBOUND_CONFIRMED","NO_REBOUND") or not r.get("event_id")):
                raise ValueError("BTC_MICRO_EVENT_INVALID_OR_ID_MISSING")
            m["micro_reversal_event"]=ev or "UNKNOWN"
        result[tf]=m
    return result

def evaluate(signal, *, coin_timeframes=None, btc_timeframes=None):
    for k in ("symbol","signal_id","generation_id","opportunity_id","plan_hash"):
        if not isinstance(signal.get(k),str) or not signal[k]: raise ValueError("IMMUTABLE_IDENTITY_REQUIRED")
    p=signal.get("plan") or {};lane=p.get("lane")
    if lane not in LANES: raise ValueError("CANONICAL_LANE_INVALID")
    cutoff=utc(signal.get("ready_at"));check_time(p.get("decision_at"),cutoff)
    mc=p.get("market_context") or {};mcid=mc.get("market_context_id")
    if not mcid: raise ValueError("MARKET_CONTEXT_ID_REQUIRED")
    for k in ("observed_at","market_data_as_of"):check_time(mc.get(k),cutoff)
    rs=mc.get("relative_strength") or {};btc=mc.get("btc") or {}
    check_time(rs.get("coin_closed_bar_cutoff_at"),cutoff)
    check_time(btc.get("btc_closed_bar_cutoff_at"),cutoff)
    q=p.get("qualification") or {};er=q.get("execution_readiness_gate") or {}
    mf=q.get("momentum_flow_gate") or {};flow=mf.get("flow") or {}
    res=q.get("active_resistance_gate") or {};check_time(res.get("market_data_as_of"),cutoff)
    zone=res.get("nearest_resistance")
    if isinstance(zone,Mapping):check_time(zone.get("available_at"),cutoff)
    state={tf:{"regime":"UNKNOWN","phase":"UNKNOWN","price_location":"UNKNOWN",
               "zone_type":"UNKNOWN","structure_confirmation":"UNKNOWN",
               "evidence_status":"MISSING"} for tf in TF}
    state.update(external(coin_timeframes,signal["symbol"],mcid,signal["generation_id"],cutoff))
    if er.get("causal_boundary_verified") is True:
        for tf in ("15m","5m"):
            high=er.get("latest_"+tf+"_high_label");low=er.get("latest_"+tf+"_low_label")
            if high in ("HH","LH") and low in ("HL","LL"):
                state[tf]["original_hhll"]={"high":high,"low":low}
                if state[tf]["evidence_status"]=="MISSING":state[tf]["evidence_status"]="PARTIAL_HHLL_ONLY"
    bstate=external(btc_timeframes,"BTCUSDT",mcid,None,cutoff)
    complete_htf=all(tf in bstate and bstate[tf]["regime"]!="UNKNOWN" for tf in ("1h","4h"))
    bearish=all(bstate[t]["regime"]=="BEARISH" for t in ("1h","4h")) if complete_htf else None
    rebounds=[tf for tf in MICRO if bstate.get(tf,{}).get("micro_reversal_event")=="REBOUND_CONFIRMED"]
    missing_micro=[tf for tf in MICRO if bstate.get(tf,{}).get("micro_reversal_event","UNKNOWN")=="UNKNOWN"]
    relative={tf:numeric(rs.get("coin_vs_btc_"+tf+"_pct_points")) for tf in ("5m","15m","1h","4h","24h")}
    slopes={tf:numeric(rs.get("rs_slope_"+tf+"_pp")) for tf in ("15m","1h","4h")}
    ratio=numeric(flow.get("taker_buy_ratio_1h"));rvol=numeric(flow.get("rvol_1h_vs_prior3h"))
    buyer_ok=(mf.get("closed_bar_only") is True and flow.get("closed_bar_only") is True and
              flow.get("source")=="BINANCE_SPOT_KLINE_TAKER_PROXY" and flow.get("literal_net_capital_flow") is False and
              ratio is not None and 0<=ratio<=1 and rvol is not None and rvol>=0)
    flags=[]
    if numeric(btc.get("btc_ret_5m_pct")) is not None and numeric(btc.get("btc_ret_5m_pct"))>0 and not rebounds:
        flags.append("BTC_POSITIVE_5M_RETURN_NOT_REVERSAL_PROOF")
    if bearish and rebounds:flags.append("BTC_HTF_BEARISH_MICRO_REBOUND_REPORTED")
    if state["15m"].get("original_hhll",{}).get("high")=="LH" and state["5m"].get("original_hhll",{}).get("high")=="HH":
        flags.append("15M_LH_5M_HH_IS_NOT_PARENT_BOS")
    if zone is None:flags.append("RESISTANCE_UNKNOWN_NOT_CLEAR")
    lane_complete=all(all(state[t][k]!="UNKNOWN" for k in ("regime","phase","price_location")) for t in LANES[lane])
    if not lane_complete:flags.append("LANE_LIFECYCLE_INCOMPLETE")
    return {"model":MODEL,"authority":"RESEARCH_ONLY","signal_unchanged":True,
            "ready_mutation":False,"stop_mutation":False,"target_mutation":False,"paper_mutation":False,
            "telegram_mutation":False,"be_mutation":False,"live_order_change":False,
            "execution_capability":"NONE","signal_id":signal["signal_id"],"generation_id":signal["generation_id"],
            "opportunity_id":signal["opportunity_id"],"plan_hash":signal["plan_hash"],"symbol":signal["symbol"],
            "market_context_id":mcid,"decision_cutoff":signal["ready_at"],"lane":lane,
            "lane_timeframes":dict(zip(("bias","confirmation","entry_timing"),LANES[lane])),
            "coin_timeframes":state,"lane_lifecycle_complete":lane_complete,
            "btc":{"htf_regime_bearish":bearish,"micro_rebound_reported":rebounds,"micro_unknown":missing_micro,
                   "source_5m_return_pct":numeric(btc.get("btc_ret_5m_pct")),"timeframes":bstate},
            "relative_strength":{"pp":relative,"slope_pp":slopes,"forward_rs":"NOT_KNOWN_AT_T0"},
            "buyer_participation":{"available":buyer_ok,
                "taker_buy_ratio_1h":ratio if buyer_ok else None,"rvol_1h_vs_prior3h":rvol if buyer_ok else None,
                "source":"BINANCE_SPOT_KLINE_TAKER_PROXY" if buyer_ok else "UNAVAILABLE",
                "literal_net_capital_flow":False},
            "nearest_resistance":dict(zone) if isinstance(zone,Mapping) else None,
            "signal_revalidation":"NOT_PERFORMED_NO_POST_READY_LIFECYCLE_EVENT",
            "suggested_entry":"NONE_RESEARCH_ONLY","flags":flags}
