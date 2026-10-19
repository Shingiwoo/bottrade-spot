from __future__ import annotations

"""R6 original-READY as-of 5m->1m basing/departure candidate audit.

Strictly observation, not a new canonical demand/entry owner. Candle volume is
a proxy and cannot prove aggressive buy flow or institutional demand.
"""

from dataclasses import dataclass
from typing import Any, Mapping
from math import isfinite

import pandas as pd

from research.bs_three_ranging_tf_fallback_r4 import TF_MIN, asof_spot_klines
from research.bs_entry_sl_support_demand_base_r5 import _utc

MODEL="BS_R6_ORIGINAL_READY_BASE_DEPARTURE_DIAGNOSTIC_V1"
TFS=("5m","1m")
SAFETY={
    "authority":"RESEARCH_ONLY","ready_mutation":False,"paper_mutation":False,
    "telegram_mutation":False,"be_mutation":False,"live_order_change":False,
    "stop_widening":False,"new_demand_canonical_owner":False,
    "no_basing_entry_veto":False,"demand_flow_certified":False,
    "calibration_uses_trade_outcomes":False,
}

@dataclass(frozen=True)
class Hypothesis:
    name: str
    base_candles: int
    width_to_prior_median_tr_max: float
    departure_atr_multiplier: float
    departure_quote_volume_multiplier: float
    max_departure_lag_bars: int=3
    def checked(self):
        if (self.base_candles not in (3,5) or
            not (0<self.width_to_prior_median_tr_max<=5) or
            not (0<self.departure_atr_multiplier<=5) or
            not (0<self.departure_quote_volume_multiplier<=5) or
            self.max_departure_lag_bars!=3):
            raise ValueError("BAD_PREREGISTERED_RESEARCH_HYPOTHESIS")

# Sensitivity ONLY. These are named exploratory thresholds, NOT SOP defaults,
# NOT optimized by S8/S9 target/stop outcomes or any market hindsight.
HYPOTHESES=(
    Hypothesis("HYPOTHESIS_TIGHT_UNCALIBRATED",3,1.5,1.2,1.8),
    Hypothesis("HYPOTHESIS_MID_UNCALIBRATED",3,2.0,0.8,1.3),
    Hypothesis("HYPOTHESIS_WIDE_UNCALIBRATED",5,2.5,0.5,1.1),
)

def closed_spot_ohlcv(raw, *, timeframe: str, t0: Any, generation_id: str):
    """Use R4 causal closed OHLC, then source original Binance quote-volume."""
    if timeframe not in TFS:
        raise ValueError("R6_FAST_CHILD_5M_1M_ONLY")
    frame=asof_spot_klines(raw,timeframe=timeframe,
                            decision_cutoff=t0,generation_id=generation_id)
    source_map={int(b[0]):b for b in raw}
    q=[]
    for timestamp in frame["open_time"]:
        ms=int(timestamp.timestamp()*1000)
        item=source_map[ms]
        if len(item)<8:
            raise ValueError("BINANCE_QUOTE_VOLUME_REQUIRED")
        val=float(item[7])
        if not isfinite(val) or val<0:
            raise ValueError("INVALID_SPOT_QUOTE_VOLUME")
        q.append(val)
    frame=frame.copy()
    frame["quote_volume"]=q
    if len(frame)<70:
        raise ValueError("NOT_ENOUGH_CLOSED_OHLCV")
    return frame

def _slice_research(df:pd.DataFrame, profile:Hypothesis):
    """Independent bounded scan, no signal-level outcome information."""
    profile.checked()
    d=df.reset_index(drop=True)
    if len(d)<70:
        return [],[]
    op,hi,lo,cl,vol=(d[x].astype(float).to_numpy() for x in
                      ("open","high","low","close","quote_volume"))
    # True range, ratio assessed against 20 *pre-base* closed bars.
    prev_close=[cl[0]]+list(cl[:-1])
    tr=[max(h-l,abs(h-p),abs(l-p)) for h,l,p in zip(hi,lo,prev_close)]
    candidates=[]
    basing=[]
    n=profile.base_candles
    # Bounded to most recent 90 closed bars, no retroactive rewrites to T0.
    for start in range(max(20,len(d)-90),len(d)-n):
        end=start+n
        reference_tr=float(pd.Series(tr[start-20:start]).median())
        ref_vol=float(pd.Series(vol[start-20:start]).median())
        if not (reference_tr>0 and ref_vol>0):
            continue
        support=float(min(lo[start:end]))
        resistance=float(max(hi[start:end]))
        width=resistance-support
        if width<=0 or width>profile.width_to_prior_median_tr_max*reference_tr:
            continue
        # Test at least two distinct lows in the lower quarter, at least one
        # intervening bar. Not a production-level support certification.
        low_touch=[i for i in range(start,end)
                   if lo[i] <= support+width*.25]
        separated=any(j-i>=2 for i in low_touch for j in low_touch)
        if not separated:
            continue
        base={
            "base_source_tf":None,
            "base_start_at":d.iloc[start]["open_time"].isoformat(),
            "base_end_at":d.iloc[end-1]["close_time"].isoformat(),
            "base_bottom":support,"base_top":resistance,
            "base_width_pct":round(width/max(support,1e-30)*100,6),
            "width_vs_prior_median_true_range":round(width/reference_tr,6),
            "separated_low_touch_count":len(low_touch),
            "latest_base_index":end-1,
        }
        # Only a CLOSED breakout candle within fixed following 3 bars can
        # establish PRICE_VOLUME_DEPARTURE_CANDIDATE, not true demand flow.
        departures=[]
        for idx in range(end,min(end+profile.max_departure_lag_bars,len(d))):
            if cl[idx]>resistance+profile.departure_atr_multiplier*reference_tr:
                ratio=float(vol[idx]/ref_vol)
                if ratio >= profile.departure_quote_volume_multiplier:
                    departures.append((idx,ratio))
        if not departures:
            basing.append(base)
            continue
        breakout_idx,volume_ratio=departures[0]
        # Check all future-to-departure *but pre-T0* closed candles: do not
        # claim an active demand origin after it was invalidated.
        breached=next((j for j in range(breakout_idx+1,len(d))
                       if cl[j]<support),None)
        c={
            **base,
            "departure_closed_at":d.iloc[breakout_idx]["close_time"].isoformat(),
            "departure_close":float(cl[breakout_idx]),
            "departure_quote_volume_ratio":round(volume_ratio,5),
            "departure_above_base_pct":round((float(cl[breakout_idx])-resistance)/resistance*100,6),
            "invalidated_after_departure":breached is not None,
            "first_invalidating_closed_at":d.iloc[breached]["close_time"].isoformat() if breached is not None else None,
        }
        candidates.append(c)
    return basing,candidates

def audit_base_demand_at_t0(
    *, original_r5:Mapping[str,Any],
    closed_child_frames:Mapping[str,pd.DataFrame],
    profile:Hypothesis,
)->dict[str,Any]:
    if original_r5.get("model")!="BS_R5_ENTRY_SL_STRUCTURE_CONTEXT_V1":
        raise ValueError("ORIGINAL_R5_CONTEXT_REQUIRED")
    for k in ("symbol","signal_id","generation_id","opportunity_id","plan_hash","ready_at"):
        if not original_r5.get(k):
            raise ValueError("FROZEN_R5_ID_REQUIRED")
    profile.checked()
    t0=pd.Timestamp(_utc(original_r5["ready_at"]))
    detail=[]
    chosen=None
    for tf in TFS:
        if tf not in closed_child_frames:
            detail.append({"timeframe":tf,"state":"SOURCE_NOT_SUPPLIED"})
            continue
        df=closed_child_frames[tf]
        if "quote_volume" not in df:
            raise ValueError("QUOTE_VOLUME_NOT_GROUNDED")
        if not df["is_closed"].eq(True).all() or not df["generation_id"].eq(
                original_r5["generation_id"]).all():
            raise ValueError("CANDLE_SOURCE_PROVENANCE_MISMATCH")
        if (df["close_time"]>t0).any() or df["close_time"].duplicated().any():
            raise ValueError("FUTURE_OR_DUPLICATE_CANDLES")
        if not df["open_time"].is_monotonic_increasing or (
            df["open_time"].diff().iloc[1:].dt.total_seconds()!=60*TF_MIN[tf]).any():
            raise ValueError("NONCONTIGUOUS_CHILD_SOURCE")
        if t0-df.iloc[-1]["close_time"]>pd.Timedelta(minutes=TF_MIN[tf]):
            detail.append({"timeframe":tf,"state":"STALE_CHILD_CLOSED_SOURCE"})
            continue
        bases,departures=_slice_research(df,profile)
        active=[x for x in departures if not x["invalidated_after_departure"]]
        # Latest active, never pick 'best performer' or trade outcome.
        picked=active[-1] if active else None
        # Basing ongoing only if end near READY and still closed price inside
        # base bounds; otherwise an old base is not a current base.
        recent=[b for b in bases if
                len(df)-1-b["latest_base_index"]<=3 and
                b["base_bottom"]<=float(df.iloc[-1]["close"])<=b["base_top"]]
        latest_base=recent[-1] if recent else None
        detail.append({
            "timeframe":tf,"state":"PRICE_VOLUME_DEPARTURE_CANDIDATE" if picked else
                      "CURRENT_BASING_CANDIDATE" if latest_base else "NO_BASE_EVIDENCE",
            "closed_bars":len(df),
            "candidate_count":len(departures),
            "invalidated_candidate_count":sum(x["invalidated_after_departure"] for x in departures),
            "base_candidate_count":len(bases),
        })
        if picked:
            chosen={**picked,"base_source_tf":tf}
            break
        if latest_base:
            chosen={**latest_base,"base_source_tf":tf}
            break
    support=original_r5.get("support_zone")
    overlap=None
    if chosen and isinstance(support,Mapping):
        zlo,zhi=float(support["bottom"]),float(support["top"])
        overlap=max(zlo,float(chosen["base_bottom"]))<=min(zhi,float(chosen["base_top"]))
    departure=chosen is not None and "departure_closed_at" in chosen
    basing=chosen is not None and not departure
    base_entry_relation="NO_CANDIDATE"
    base_sl_relation="NO_CANDIDATE"
    original_entry=float(original_r5["original_entry_reference"])
    original_stop=float(original_r5["original_execution_sl"])
    gap_minutes=None
    band_spans_base=None
    if chosen:
        bottom,top=chosen["base_bottom"],chosen["base_top"]
        if original_stop>=original_entry:
            raise ValueError("ORIGINAL_EXECUTION_STOP_GEOMETRY_INVALID")
        def side(p):
            return "BELOW_BASE" if p<bottom else "ABOVE_BASE" if p>top else "INSIDE_BASE"
        base_entry_relation=side(original_entry)
        base_sl_relation=side(original_stop)
        band_spans_base=original_stop<bottom and original_entry>top
        stamp=chosen["departure_closed_at"] if departure else chosen["base_end_at"]
        gap_minutes=round((t0-pd.Timestamp(stamp)).total_seconds()/60,5)
        if gap_minutes<0:
            raise ValueError("BASE_OR_DEPARTURE_NOT_YET_AVAILABLE_AT_READY")
    return {
        "model":MODEL,"safety":dict(SAFETY),"authority":"RESEARCH_ONLY",
        **{k:original_r5[k] for k in
           ("symbol","signal_id","generation_id","opportunity_id","plan_hash","ready_at")},
        "owner_tf_structure":"15m","candidate_tf":chosen["base_source_tf"] if chosen else None,
        "demand_zone_status":(
            "UNVERIFIED_PRICE_VOLUME_DEPARTURE_ORIGIN_CANDIDATE" if departure else
            "NOT_ESTABLISHED_NO_DEPARTURE" if basing else "NOT_ESTABLISHED_NO_CLOSED_CANDIDATE"),
        "basing_area_status":"RESEARCH_CLOSED_BASE_CANDIDATE" if chosen else "NOT_ESTABLISHED",
        "source_support_zone_overlap":overlap,
        "minutes_since_candidate_evidence_at_t0":gap_minutes,
        "entry_position_vs_base":base_entry_relation,
        "sl_position_vs_base":base_sl_relation,
        "entry_sl_spans_entire_base":band_spans_base,
        "risk_band_is_not_demand_proof":True,
        "evidence_status":"NO_CERTIFIED_DEMAND_FLOW_OR_REAL_ORDERBOOK",
        "base_candidate":chosen,"profile_id":profile.name,
        "timeframes_checked":detail,
        "no_valid_range_trade_action":"NONE",
        "trade_ready_action":"NONE",
    }
