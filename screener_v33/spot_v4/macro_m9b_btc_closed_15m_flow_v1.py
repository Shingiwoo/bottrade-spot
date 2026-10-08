from __future__ import annotations

"""Binance 15M closed-only Spot + USD-M taker/volume evidence for M9B.

Required 16 contiguous *closed* native klines on both venues:
four most recent closed 15M klines vs twelve previous for RVOL.
The venues MUST refer to the same last four exchange candle opens.
No current/forming bar, projected trade signal or inferred funding tick.
"""
from datetime import UTC, datetime
from typing import Any, Mapping, Sequence
import math

SCHEMA="SPOT_V4_MACRO_M9B_BTC_CLOSED_15M_FLOW_V1"
INTERVAL_MS=900_000
MAX_LAST_CLOSE_AGE_MS=INTERVAL_MS+120_000
MIN_BARS=16


def _number(value:Any)->float|None:
    if isinstance(value,bool):
        return None
    try:
        v=float(value)
        return v if math.isfinite(v) else None
    except (TypeError,ValueError,OverflowError):
        return None


def _ms(value:Any)->int|None:
    if isinstance(value,bool):
        return None
    try:
        v=int(value)
        return v if v>=946684800000 else None
    except (TypeError,ValueError,OverflowError):
        return None


def _extract(name:str,rows:Sequence[Mapping[str,Any]]|None,asof_ms:int)->dict[str,Any]:
    if not isinstance(rows,list):
        return {"status":"WAIT_SOURCE","reason":name+"_BARS_REQUIRED"}
    accepted=[]
    previous=None
    for row in rows:
        if not isinstance(row,Mapping):
            return {"status":"WAIT_SOURCE","reason":name+"_ROW_INVALID"}
        opened=_ms(row.get("open_time"))
        closed=_ms(row.get("close_time"))
        if opened is None or closed is None or closed-opened!=INTERVAL_MS-1 or opened%INTERVAL_MS!=0:
            return {"status":"WAIT_SOURCE","reason":name+"_NATIVE_CANDLE_CLOCK_INVALID"}
        if previous is not None and opened-previous!=INTERVAL_MS:
            return {"status":"WAIT_SOURCE","reason":name+"_CANDLE_NOT_CONTIGUOUS"}
        previous=opened
        quote=_number(row.get("quote_volume"))
        buy=_number(row.get("taker_buy_quote"))
        if quote is None or quote<0 or buy is None or buy<0 or buy>quote+1e-7:
            return {"status":"WAIT_SOURCE","reason":name+"_QUOTE_TAKER_INVALID"}
        if closed<=asof_ms:
            accepted.append((opened,closed,quote,buy))
        elif opened>asof_ms:
            return {"status":"WAIT_SOURCE","reason":name+"_FUTURE_CANDLE_OPEN"}
        # Otherwise this is the forming candle: strictly exclude.
    if len(accepted)<MIN_BARS:
        return {"status":"WAIT_SOURCE","reason":name+"_INSUFFICIENT_CLOSED_16_BARS",
                "closed_bar_count":len(accepted)}
    kept=accepted[-MIN_BARS:]
    freshness_ms=asof_ms-kept[-1][1]
    if freshness_ms<0 or freshness_ms>MAX_LAST_CLOSE_AGE_MS:
        return {"status":"WAIT_SOURCE","reason":name+"_LAST_CLOSED_BAR_STALE"}
    recent=kept[-4:]
    previous12=kept[:12]
    volume=sum(row[2] for row in recent)
    taker_buy=sum(row[3] for row in recent)
    baseline=sum(row[2] for row in previous12)
    if volume<=0 or baseline<=0:
        return {"status":"WAIT_SOURCE","reason":name+"_ZERO_VOLUME_WINDOW"}
    return {
        "status":"COMPLETE",
        "source":"BINANCE_SPOT_KLINES_15M" if name=="SPOT" else "BINANCE_USDM_KLINES_15M",
        "last_closed_candle_utc":datetime.fromtimestamp(recent[-1][1]/1000,UTC).isoformat(),
        "first_closed_candle_utc":datetime.fromtimestamp(recent[0][0]/1000,UTC).isoformat(),
        "latest_closed_open_times_ms":[row[0] for row in recent],
        "closed_bar_count":len(accepted),
        "recent_4bar_quote_volume":volume,
        "prior_12bar_quote_volume":baseline,
        "rvol_4_vs_prior12":volume/(baseline/3),
        "taker_buy_quote_volume_4bar":taker_buy,
        "taker_sell_quote_volume_4bar":volume-taker_buy,
        "taker_buy_ratio_4bar":taker_buy/volume,
        "taker_buy_sell_delta_quote_4bar":2*taker_buy-volume,
        "age_after_last_close_seconds":round(freshness_ms/1000,3),
        "all_inputs_closed_15m_candles":True,
    }


def summarize_m9b_closed_15m_flow(
    spot_rows:Sequence[Mapping[str,Any]]|None,
    futures_rows:Sequence[Mapping[str,Any]]|None,
    *,as_of:datetime,
)->dict[str,Any]:
    if not isinstance(as_of,datetime) or as_of.utcoffset() is None:
        raise ValueError("CLOSED_15M_AS_OF_TIMEZONE_REQUIRED")
    asof_ms=int(as_of.astimezone(UTC).timestamp()*1000)
    spot=_extract("SPOT",spot_rows,asof_ms)
    futures=_extract("FUTURES",futures_rows,asof_ms)
    blockers=[]
    if spot.get("status")!="COMPLETE":
        blockers.append(spot.get("reason") or "SPOT_SOURCE_MISSING")
    if futures.get("status")!="COMPLETE":
        blockers.append(futures.get("reason") or "FUTURES_SOURCE_MISSING")
    if not blockers and spot["latest_closed_open_times_ms"]!=futures["latest_closed_open_times_ms"]:
        blockers.append("SPOT_FUTURES_CLOSED_CANDLE_WINDOW_MISMATCH")
    complete=not blockers
    ratio=(futures["recent_4bar_quote_volume"]/spot["recent_4bar_quote_volume"]) if complete else None
    return {
        "schema":SCHEMA,
        "status":"CLOSED_FLOW_AVAILABLE" if complete else "WAIT_CLOSED_FLOW_SOURCE",
        "spot":spot,
        "futures":futures,
        "btc_15m_source_window_aligned":complete,
        "futures_spot_quote_volume_ratio_4bar":ratio,
        "blockers":blockers,
        "uses_forming_candles":False,
        "futures_open_interest_from_this_15m_stream":False,
        "funding_settlement_from_this_15m_stream":False,
        "m9f_reaction_eligible":False,
        "decision_authority":"NONE",
        "execution_effect":"NONE",
    }