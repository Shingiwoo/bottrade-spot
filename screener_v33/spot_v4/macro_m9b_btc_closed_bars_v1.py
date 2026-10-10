from __future__ import annotations

"""Binance BTC closed-candle observations for M9B evidence, NOT SMC signals.

Retains actual exchange OHLCV close timestamps. Drops ALL forming candles
before deriving EMA, RSI, ATR and last/prior 20-bar geometry. A 60-bar
sample is a limited EMA warmup, not a full-history technical calculation.
No BOS/CHoCH, candle re-entry, or trading authority is conferred.
"""
from datetime import UTC, datetime
from typing import Any, Mapping
import math

SCHEMA="SPOT_V4_M9B_BINANCE_BTC_CLOSED_BARS_V1"
SIZES={"D1":86400,"12H":43200,"8H":28800,"6H":21600,"4H":14400,"1H":3600,"15M":900,"5M":300}
MIN_CLOSED_BARS=51


def _safe_number(value:Any, positive:bool=False)->float|None:
    if isinstance(value,bool):
        return None
    try:
        n=float(value)
        if math.isfinite(n) and (n>0 or not positive):
            return n
    except (TypeError,ValueError,OverflowError):
        pass
    return None


def _millis(value:Any)->int|None:
    if isinstance(value,bool):
        return None
    try:
        n=int(value)
        return n if n>=946684800000 else None
    except (TypeError,ValueError,OverflowError):
        return None


def _ema(closes:list[float],length:int)->float:
    alpha=2/(length+1)
    value=closes[0]
    for close in closes[1:]:
        value=alpha*close+(1-alpha)*value
    return value


def summarize_m9b_closed_btc_bars(
    technical:Mapping[str,Any]|None, *, as_of:datetime
)->dict[str,Any]:
    if not isinstance(as_of,datetime) or as_of.utcoffset() is None:
        raise ValueError("BTC_CLOSED_BAR_AS_OF_TIMEZONE_REQUIRED")
    asof_ms=int(as_of.astimezone(UTC).timestamp()*1000)
    timeframes=(technical or {}).get("timeframes") if isinstance(technical,Mapping) else None
    timeframes=timeframes if isinstance(timeframes,Mapping) else {}
    result={}
    for label,seconds in SIZES.items():
        item=timeframes.get(label)
        payload=item if isinstance(item,Mapping) else {}
        bars=payload.get("bars")
        entries=bars if isinstance(bars,list) else []
        accepted=[]
        reason=None
        previous_open=None
        for row in entries:
            if not isinstance(row,Mapping):
                reason="BAR_OBJECT_INVALID";break
            start=_millis(row.get("open_time"))
            end=_millis(row.get("close_time"))
            if start is None or end is None or end-start!=seconds*1000-1:
                reason="CANDLE_EXCHANGE_CLOCK_INVALID";break
            if previous_open is not None and start-previous_open!=seconds*1000:
                reason="NONCONTIGUOUS_OR_DUPLICATED_BARS";break
            previous_open=start
            high=_safe_number(row.get("high"),positive=True)
            low=_safe_number(row.get("low"),positive=True)
            close=_safe_number(row.get("close"),positive=True)
            volume=_safe_number(row.get("quote_volume"))
            if (high is None or low is None or close is None or volume is None
                    or volume<0 or not low<=close<=high):
                reason="INVALID_OHLCV";break
            if end<=asof_ms:
                accepted.append((start,end,high,low,close,volume))
            elif start>asof_ms:
                reason="FUTURE_CANDLE_OPEN";break
        if reason is None and len(accepted)<MIN_CLOSED_BARS:
            reason="INSUFFICIENT_CLOSED_BARS"
        if reason is None:
            last=accepted[-1]
            elapsed=(asof_ms-last[1])/1000
            if elapsed<0 or elapsed>seconds+120:
                reason="LAST_CLOSED_CANDLE_STALE_OR_FUTURE"
        if reason is not None:
            result[label]={
                "status":"PARTIAL",
                "reason":reason,
                "closed_bar_count":len(accepted),
                "latest_confirmed_close_utc":None,
                "smc_bos_choch":"REQUIRES_REASONING",
            }
            continue
        # Indicators are computed only from the fixed 60-element source slice
        # minus forming bars. Explicitly label EMA warmup as truncated.
        close_values=[x[4] for x in accepted]
        latest=close_values[-1]
        delta=[close_values[i]-close_values[i-1] for i in range(len(close_values)-14,len(close_values))]
        gains=sum(max(0,d) for d in delta)/14
        losses=sum(max(0,-d) for d in delta)/14
        rsi=100.0 if losses==0 else 100-100/(1+gains/losses)
        changes=[]
        for a,b in zip(accepted[-15:-1],accepted[-14:]):
            changes.append(max(b[2]-b[3],abs(b[2]-a[4]),abs(b[3]-a[4])))
        current20=accepted[-20:]
        previous20=accepted[-40:-20]
        top=max(x[2] for x in current20)
        bottom=min(x[3] for x in current20)
        prev_top=max(x[2] for x in previous20)
        prev_bottom=min(x[3] for x in previous20)
        result[label]={
            "status":"CLOSED_CANDLES_VALID",
            "closed_bar_count":len(accepted),
            "latest_confirmed_close_utc":datetime.fromtimestamp(accepted[-1][1]/1000,UTC).isoformat(),
            "latest_closed_price":latest,
            "ema13_sample_warmup":round(_ema(close_values,13),8),
            "ema21_sample_warmup":round(_ema(close_values,21),8),
            "ema50_sample_warmup":round(_ema(close_values,50),8),
            "rsi14_simple":round(rsi,6),
            "atr14_simple":round(sum(changes)/14,8),
            "last20_high":top,
            "last20_low":bottom,
            "prior20_high":prev_top,
            "prior20_low":prev_bottom,
            "higher_high_input":top>prev_top,
            "higher_low_input":bottom>prev_bottom,
            "lower_high_input":top<prev_top,
            "lower_low_input":bottom<prev_bottom,
            "closed_breakout_above_prior20_high":latest>prev_top,
            "closed_breakdown_below_prior20_low":latest<prev_bottom,
            "smc_bos_choch":"REQUIRES_REASONING",
            "reason":None,
        }
    complete=all(x["status"]=="CLOSED_CANDLES_VALID" for x in result.values())
    return {
        "schema":SCHEMA,
        "status":"CLOSED_BAR_EVIDENCE_AVAILABLE" if complete else "PARTIAL",
        "timeframes":result,
        "complete_timeframe_count":sum(x["status"]=="CLOSED_CANDLES_VALID" for x in result.values()),
        "required_timeframe_count":len(SIZES),
        "all_values_from_exchange_confirmed_closed_bars":True if complete else False,
        "ema_sample_warmup_limited":True,
        "bos_choch_reasoning_required":True,
        "technical_geometry_promotion_allowed":False,
        "decision_authority":"NONE",
        "execution_effect":"NONE",
        "m9f_reaction_eligible":False,
    }