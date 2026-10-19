from __future__ import annotations

"""R10: source-locked, T0-causal post-departure base retest observations.

Selected candidates are PRE-FILTERED by R6 to have no close below base low.
Therefore 'no close-below' is tautological and NOT a support validation.
This module instead distinguishes untested from touched and next-bar reaction.
"""
from datetime import datetime, timezone
from decimal import Decimal,InvalidOperation
from hashlib import sha256
from typing import Any,Mapping,Sequence
import json

MODEL="BS_R10_POST_DEPARTURE_BASE_RETEST_ASOF_V1"
SAFETY={
 "authority":"RESEARCH_ONLY","ready_mutation":False,"wait_mutation":False,
 "stop_mutation":False,"paper_mutation":False,"telegram_mutation":False,
 "be_mutation":False,"live_order_change":False,
 "no_retest_entry_veto":False,"support_certified":False,
 "demand_certified":False,"post_cutoff_outcome_used":False,
 "requalified_original_R6_candidate":False,
}

def _time(value:Any)->datetime:
    if not isinstance(value,str):raise ValueError("AWARE_TIME_STRING_REQUIRED")
    try:t=datetime.fromisoformat(value.replace("Z","+00:00"))
    except ValueError as e:raise ValueError("INVALID_TIMESTAMP") from e
    if t.tzinfo is None:raise ValueError("TIME_WITH_TIMEZONE_REQUIRED")
    return t.astimezone(timezone.utc)

def _pos(v:Any)->Decimal:
    try:p=Decimal(str(v))
    except (InvalidOperation,ValueError,TypeError) as e:raise ValueError("INVALID_PRICE") from e
    if not p.is_finite() or p<=0:raise ValueError("INVALID_PRICE")
    return p

def analyze_retest_after_departure(
    *,raw_klines:Sequence[Sequence[Any]],source_sha256:str,
    candidate:Mapping[str,Any],cutoff:str,timeframe:str,
)->dict[str,Any]:
    if timeframe not in ("1m","5m"):raise ValueError("FAST_CHILD_TF_ONLY")
    if not isinstance(candidate,Mapping) or not candidate.get("departure_closed_at"):
        raise ValueError("R10_REQUIRES_ORIGINAL_SELECTED_DEPARTURE")
    exact=sha256(json.dumps(raw_klines,separators=(",",":")).encode()).hexdigest()
    if source_sha256!=exact:raise ValueError("R10_SOURCE_DRIFT_FROM_ORIGINAL_SHA")
    t0=_time(cutoff);depart=_time(candidate["departure_closed_at"])
    start=_time(candidate["base_start_at"]);end=_time(candidate["base_end_at"])
    bottom=_pos(candidate["base_bottom"]);top=_pos(candidate["base_top"])
    if not bottom<top or not start<end<depart<=t0:
        raise ValueError("INVALID_BASE_DEPARTURE_OR_CUTOFF")
    step=60000 if timeframe=="1m" else 300000
    candles=[];prior_open=None
    for x in raw_klines:
        if not isinstance(x,(list,tuple)) or len(x)<12:
            raise ValueError("ORIGINAL_BINANCE_KLINE_TUPLE_REQUIRED")
        o,c=int(x[0]),int(x[6])
        if c!=o+step-1 or (prior_open is not None and o!=prior_open+step):
            raise ValueError("KLINE_GAP_OR_WRONG_TF")
        prior_open=o
        closed=datetime.fromtimestamp(c/1000,timezone.utc)
        if closed>t0:continue
        op,hi,lo,cl=(_pos(x[z]) for z in (1,2,3,4))
        if not lo<=min(op,cl)<=max(op,cl)<=hi:
            raise ValueError("IMPOSSIBLE_ORIGINAL_CANDLE_OHLC")
        candles.append({"close_at":closed,"open":op,"high":hi,"low":lo,"close":cl})
    if len(candles)<65:raise ValueError("INSUFFICIENT_CAUSAL_CLOSED_CANDLES")
    dep_idx=[i for i,b in enumerate(candles) if b["close_at"]==depart]
    if len(dep_idx)!=1:raise ValueError("SOURCE_DEPARTURE_CLOSED_BAR_MISSING")
    dep_idx=dep_idx[0]
    if candles[dep_idx]["close"]<=top:
        raise ValueError("DEPARTURE_CLOSE_NOT_ABOVE_BASE")
    post=candles[dep_idx+1:]
    touch=[i for i,b in enumerate(post) if b["low"]<=top and b["high"]>=bottom]
    close_in=[i for i,b in enumerate(post) if bottom<=b["close"]<=top]
    invalid=[i for i,b in enumerate(post) if b["close"]<bottom]
    wicked=[i for i,b in enumerate(post) if b["low"]<bottom]
    reaction=[i for i in touch if i+1<len(post) and post[i+1]["close"]>top]
    episodes=sum(i==0 or i-1 not in touch for i in touch)
    status=(
       "ORIGINAL_R6_SELECTED_CANDIDATE_INCONSISTENT_CLOSE_BELOW" if invalid
       else "BASE_NOT_RETESTED_AFTER_DEPARTURE" if not touch
       else "RETEST_NEXT_CLOSED_BAR_ABOVE_BASE" if reaction
       else "RETEST_PENDING_NEXT_CLOSED_BAR" if touch[-1]==len(post)-1
       else "RETEST_WITHOUT_NEXT_BAR_RECLAIM"
    )
    return {
        "model":MODEL,"authority":"RESEARCH_ONLY","source_tf":timeframe,
        "cutoff":t0.isoformat(),"departure_closed_at":depart.isoformat(),
        "source_sha256":exact,"base_bottom":str(bottom),"base_top":str(top),
        "post_departure_closed_bars":len(post),
        "post_departure_minutes_to_t0":round((t0-depart).total_seconds()/60,5),
        "post_departure_closed_retest_bar_count":len(touch),
        "post_departure_retest_episode_count":episodes,
        "post_departure_closed_inside_base_count":len(close_in),
        "post_departure_wick_below_base_count":len(wicked),
        "post_departure_close_below_base_count":len(invalid),
        "post_departure_next_closed_above_base_count":len(reaction),
        "first_retest_closed_at":post[touch[0]]["close_at"].isoformat() if touch else None,
        "last_retest_closed_at":post[touch[-1]]["close_at"].isoformat() if touch else None,
        "status":status,
        "r6_selection_already_requires_no_close_below_base":True,
        "independent_support_validation":False,
        "certified_demand_zone":False,
        "certified_support_zone":False,
        "trade_ready_action":"NONE",
    }



def load_verified_r10_receipt(index_path,*,original_r9_rows,original_r9_sha256,
                              original_r7_sha256,original_r8_sha256):
    """SHA-bound 62 observations; join exact R9 original identities/cutoffs.

    R6 active candidate selection already removes close below base; this is
    descriptive post-departure RETEST telemetry, NOT independent validation.
    """
    from pathlib import Path
    index_path=Path(index_path)
    index=json.loads(index_path.read_text())
    if (index.get("model")!=MODEL or index.get("observation_count")!=62
        or index.get("verified_original_selected_departures")!=54
        or index.get("cohort_ready")!=34 or index.get("cohort_wait")!=14
        or index.get("wait_cutoffs")!=2
        or index.get("preselected_no_close_below_base_tautology_acknowledged") is not True
        or index.get("independent_support_validation") is not False
        or index.get("no_future_outcomes") is not True
        or index.get("no_production_change") is not True
        or index.get("comparison_matched_or_outcome_blind") is not False):
        raise ValueError("R10_RESEARCH_CONTRACT_INVALID")
    if (index["original_R9_index_sha256"]!=original_r9_sha256 or
        index["original_R7_index_sha256"]!=original_r7_sha256 or
        index["original_R8_index_sha256"]!=original_r8_sha256):
        raise ValueError("R10_ORIGINAL_SOURCE_INDEX_DRIFT")
    parts=index.get("part_files")
    if not isinstance(parts,list) or len(parts)!=2:
        raise ValueError("R10_TWO_SOURCE_PARTS_REQUIRED")
    all_rows=[]
    known=set()
    for i,meta in enumerate(parts,1):
        filename=meta.get("file")
        if not isinstance(filename,str) or filename in known or Path(filename).name!=filename:
            raise ValueError("R10_UNSAFE_PART_FILENAME")
        known.add(filename)
        raw=(index_path.parent/filename).read_bytes()
        if sha256(raw).hexdigest()!=meta.get("sha256"):
            raise ValueError("R10_RECEIPT_PART_SHA_DRIFT")
        group=json.loads(raw)
        if (group.get("model")!=MODEL or group.get("part_index")!=i
            or meta.get("row_count")!=31 or len(group.get("rows",[]))!=31):
            raise ValueError("R10_PART_ORDER_OR_LENGTH_CHANGED")
        all_rows.extend(group["rows"])
    old={(x["cohort"],x["id"],x["clock_kind"]):x for x in original_r9_rows}
    if len(old)!=62 or len(all_rows)!=62:
        raise ValueError("R10_62_SOURCE_REQUIRED")
    seen=set();departs=0
    for item in all_rows:
        key=(item["cohort"],item["id"],item["clock_kind"])
        if key in seen:raise ValueError("R10_DUPLICATE_ORIGINAL_OBSERVATION")
        seen.add(key)
        r9=old.get(key)
        if r9 is None or any(item.get(k)!=r9.get(k) for k in (
            "cohort","id","clock_kind","symbol","generation_id",
            "opportunity_id","cutoff","original_state"
        )):
            raise ValueError("R10_ORIGINAL_CUTOFF_OR_ID_CHANGED")
        v=item.get("retest")
        if r9["status"]=="TAKER_SHARE_OBSERVED":
            departs+=1
            source=r9["evidence"]
            if (item["source_status"]!="REPLAYED" or not isinstance(v,dict)
                or v.get("model")!=MODEL or v.get("source_tf")!=source["source_tf"]
                or v.get("source_sha256")!=source["raw_source_sha256"]
                or _time(v["cutoff"])!=_time(item["cutoff"])
                or _time(v["departure_closed_at"])!=_time(source["departure_closed_at"])
                or v.get("r6_selection_already_requires_no_close_below_base") is not True
                or v.get("independent_support_validation") is not False
                or v.get("certified_demand_zone") is not False
                or v.get("certified_support_zone") is not False
                or v.get("trade_ready_action")!="NONE"
                or v.get("status") not in (
                   "BASE_NOT_RETESTED_AFTER_DEPARTURE",
                   "RETEST_NEXT_CLOSED_BAR_ABOVE_BASE",
                   "RETEST_PENDING_NEXT_CLOSED_BAR",
                   "RETEST_WITHOUT_NEXT_BAR_RECLAIM",
                   "ORIGINAL_R6_SELECTED_CANDIDATE_INCONSISTENT_CLOSE_BELOW",
                )):
                raise ValueError("R10_SOURCE_RETEST_CONTRACT_CHANGED")
            if v["post_departure_closed_retest_bar_count"]<v["post_departure_retest_episode_count"]:
                raise ValueError("R10_RETEST_COUNT_IMPOSSIBLE")
            if v["status"]=="BASE_NOT_RETESTED_AFTER_DEPARTURE" and v["post_departure_closed_retest_bar_count"]!=0:
                raise ValueError("R10_FAKE_UNTESTED_BASE")
            if v["status"]=="RETEST_NEXT_CLOSED_BAR_ABOVE_BASE" and v["post_departure_next_closed_above_base_count"]<=0:
                raise ValueError("R10_FAKE_NEXT_BAR_RESPONSE")
            if v["first_retest_closed_at"] and _time(v["first_retest_closed_at"])>_time(item["cutoff"]):
                raise ValueError("R10_FUTURE_RETEST_LEAK")
        elif v is not None or item["source_status"]!=r9["status"]:
            raise ValueError("R10_FAKE_OR_MISSING_ORIGINAL_R6_DEPARTURE")
    if seen!=set(old) or departs!=54:
        raise ValueError("R10_COHORT_MEMBER_OR_DEPARTURE_DRIFT")
    return {**index,"rows":all_rows}
