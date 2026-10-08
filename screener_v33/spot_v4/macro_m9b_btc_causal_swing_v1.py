from __future__ import annotations

"""Causal closed-candle pivot and structure-break EVIDENCE for BTC M9B.

Confirmed pivot requires 2 CLOSED left + 2 CLOSED right candles. A
structure break requires a later CLOSED candle body closing across a
previously confirmed pivot. Wick-only = no break. BOS vs CHoCH semantic
label is deliberately deferred to human/reasoning; NO trade authority.
"""
from datetime import UTC, datetime
from typing import Any, Mapping
from .macro_m9b_btc_closed_bars_v1 import SIZES, summarize_m9b_closed_btc_bars

SCHEMA="SPOT_V4_MACRO_M9B_BTC_CAUSAL_SWING_EVIDENCE_V1"
LEFT=2
RIGHT=2

def _stamp(ms:int)->str:
    return datetime.fromtimestamp(ms/1000,UTC).isoformat()

def summarize_m9b_btc_causal_swings(technical:Mapping[str,Any]|None,*,as_of:datetime)->dict[str,Any]:
    verified=summarize_m9b_closed_btc_bars(technical,as_of=as_of)
    cutoff=int(as_of.astimezone(UTC).timestamp()*1000)
    frames=technical.get("timeframes") if isinstance(technical,Mapping) else {}
    frames=frames if isinstance(frames,Mapping) else {}
    reports={}
    for name in SIZES:
        status=(verified["timeframes"].get(name) or {})
        if status.get("status")!="CLOSED_CANDLES_VALID":
            reports[name]={"status":"WAIT_CLOSED_CANDLE_SOURCE","reason":status.get("reason"),
                           "pivot_confirmation":"UNAVAILABLE","break_evidence":"UNAVAILABLE"}
            continue
        raw=(frames.get(name) or {}).get("bars") if isinstance(frames.get(name),Mapping) else []
        closed=[b for b in raw if isinstance(b,Mapping) and int(b["close_time"])<=cutoff]
        # All OHLC/time validation is independently performed by the
        # strict closed-bars verifier above BEFORE these rows are consumed.
        pivots=[]
        for i in range(LEFT,len(closed)-RIGHT):
            high=float(closed[i]["high"])
            low=float(closed[i]["low"])
            left=closed[i-LEFT:i]
            right=closed[i+1:i+RIGHT+1]
            if all(high>float(b["high"]) for b in left+right):
                pivots.append({"kind":"HIGH","price":high,
                    "pivot_at":_stamp(int(closed[i]["close_time"])),
                    "confirmed_at":_stamp(int(closed[i+RIGHT]["close_time"])),
                    "confirmed_index":i+RIGHT})
            if all(low<float(b["low"]) for b in left+right):
                pivots.append({"kind":"LOW","price":low,
                    "pivot_at":_stamp(int(closed[i]["close_time"])),
                    "confirmed_at":_stamp(int(closed[i+RIGHT]["close_time"])),
                    "confirmed_index":i+RIGHT})
        pivots.sort(key=lambda row:(row["confirmed_index"],row["kind"]))
        high_pivots=[p for p in pivots if p["kind"]=="HIGH"]
        low_pivots=[p for p in pivots if p["kind"]=="LOW"]
        labels=[]
        for subset,direction in ((high_pivots,"HIGH"),(low_pivots,"LOW")):
            for a,b in zip(subset,subset[1:]):
                if b["price"]==a["price"]: lab="EQUAL_HIGH" if direction=="HIGH" else "EQUAL_LOW"
                elif direction=="HIGH":lab="HH" if b["price"]>a["price"] else "LH"
                else:lab="HL" if b["price"]>a["price"] else "LL"
                labels.append({"label":lab,"pivot_at":b["pivot_at"],"confirmed_at":b["confirmed_at"],"price":b["price"]})
        # Confirmed swing levels are only actionable as *mechanical break
        # evidence* in a later close; never allow same-bar pivot confirm.
        events=[]
        for i in range(1,len(closed)):
            close=float(closed[i]["close"])
            prior=float(closed[i-1]["close"])
            active=[p for p in pivots if p["confirmed_index"]<i]
            for direction,kind,comparison in (("UP","HIGH",lambda v,l:v>l),("DOWN","LOW",lambda v,l:v<l)):
                eligible=[p for p in active if p["kind"]==kind]
                if not eligible:continue
                pivot=eligible[-1]
                level=pivot["price"]
                if comparison(close,level) and not comparison(prior,level):
                    events.append({"event":"CLOSED_BODY_BREAK_"+direction,
                        "break_close_at":_stamp(int(closed[i]["close_time"])),
                        "break_close":close,"reference_pivot_price":level,
                        "pivot_at":pivot["pivot_at"],"pivot_confirmed_at":pivot["confirmed_at"],
                        "confirmation":"MECHANICAL_ONLY_BOS_CHOCH_NOT_INFERRED"})
        recent=closed[-1]
        current_high=high_pivots[-1] if high_pivots else None
        current_low=low_pivots[-1] if low_pivots else None
        wick_only=[]
        if current_high and float(recent["high"])>current_high["price"] and float(recent["close"])<=current_high["price"]:
            wick_only.append("WICK_ABOVE_PIVOT_CLOSE_NOT_CONFIRMED")
        if current_low and float(recent["low"])<current_low["price"] and float(recent["close"])>=current_low["price"]:
            wick_only.append("WICK_BELOW_PIVOT_CLOSE_NOT_CONFIRMED")
        reports[name]={
            "status":"CAUSAL_SWING_INPUTS_AVAILABLE" if high_pivots and low_pivots else "WAIT_CONFIRMED_SWINGS",
            "last_closed_at":status["latest_confirmed_close_utc"],
            "confirmed_pivot_count":len(pivots),
            "recent_pivot_labels":labels[-8:],
            "latest_confirmed_high":current_high,
            "latest_confirmed_low":current_low,
            "latest_closed_break_event":events[-1] if events else None,
            "recent_wick_only_evidence":wick_only,
            "all_breaks_require_prior_pivot_confirmation":True,
            "bos_choch_classification":"REQUIRES_REASONING",
            "entry_permission":"NONE",
        }
    return {
        "schema":SCHEMA,
        "status":"CAUSAL_STRUCTURE_INPUTS_AVAILABLE" if all(x["status"]=="CAUSAL_SWING_INPUTS_AVAILABLE" for x in reports.values()) else "PARTIAL",
        "timeframes":reports,
        "timeframe_count_with_pivots":sum(x["status"]=="CAUSAL_SWING_INPUTS_AVAILABLE" for x in reports.values()),
        "m9b_technical_auto_complete":False,
        "smc_classification_authority":"NONE",
        "bos_choch_final":"REQUIRES_REASONING",
        "m9f_reaction_eligible":False,
        "decision_authority":"NONE",
        "execution_effect":"NONE",
    }