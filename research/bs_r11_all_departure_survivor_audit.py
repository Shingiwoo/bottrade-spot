from __future__ import annotations

"""R11: unselected + selected R6 MID base/departure variants, at original T0.

No look-ahead, optimization, trade outcomes, or new qualification owners.
R6 scans overlapping bases; distinguish raw variants vs distinct departure
events and mixed base-specific invalidation verdicts.
"""
from collections import defaultdict, Counter
from datetime import datetime,timezone
from hashlib import sha256
from typing import Any, Mapping, Sequence
import json

import pandas as pd
from research.bs_closed_base_departure_r6 import (
    HYPOTHESES, _slice_research, closed_spot_ohlcv,
)
MODEL="BS_R11_ALL_ORIGINAL_BASE_DEPARTURES_NO_SURVIVOR_FILTER_V1"
SAFETY={
    "authority":"RESEARCH_ONLY","canonical_ready_mutation":False,
    "wait_mutation":False,"sl_tp_mutation":False,"paper_mutation":False,
    "telegram_mutation":False,"be_mutation":False,"live_order_change":False,
    "no_base_trade_veto":False,"demand_certified":False,
    "base_retest_is_entry_confirmation":False,
    "economics_optimization":False,"unselected_retroactive_entry":False,
}

def _time(s:Any)->pd.Timestamp:
    if not isinstance(s,str):
        raise ValueError("AWARE_SOURCE_TIME_REQUIRED")
    try:t=pd.Timestamp(s)
    except Exception as ex:raise ValueError("BAD_SOURCE_TIMESTAMP") from ex
    if t.tzinfo is None:raise ValueError("SOURCE_TIMESTAMP_NAIVE")
    return t.tz_convert("UTC")

def analyze_all_original_departures(
    *,row_identity:Mapping[str,Any],cutoff:str,
    raw_by_tf:Mapping[str,Sequence[Sequence[Any]]],
    expected_source_sha_by_tf:Mapping[str,str],
    original_selected:Mapping[str,Any],
)->dict[str,Any]:
    """Reconstruct ALL R6 MID departure base variants from both child TFs.

    Unlike R6, never filter candidates by invalidated_after_departure.
    R6 original selected state is used ONLY as a strict parity cross-check.
    """
    for key in ("symbol","generation_id","opportunity_id"):
        if not row_identity.get(key):raise ValueError("FROZEN_ORIGINAL_IDENTITY_REQUIRED")
    if set(raw_by_tf)!={"5m","1m"} or set(expected_source_sha_by_tf)!={"5m","1m"}:
        raise ValueError("BOTH_FROZEN_SOURCE_TFS_REQUIRED")
    t0=_time(cutoff)
    original_base=original_selected.get("base")
    selected_tf=original_selected.get("candidate_tf")
    if (selected_tf is None)!=(original_base is None):
        raise ValueError("ORIGINAL_SELECTED_TF_BASE_MISMATCH")
    if selected_tf is not None and selected_tf not in ("5m","1m"):
        raise ValueError("ORIGINAL_SELECTED_TF_INVALID")
    events=[]
    tf_info={}
    original_match=False
    for tf in ("5m","1m"):
        raw=raw_by_tf[tf]
        exact=sha256(json.dumps(raw,separators=(",",":")).encode()).hexdigest()
        if exact!=expected_source_sha_by_tf[tf]:
            raise ValueError("R11_PUBLIC_SPOT_SOURCE_SHA_DRIFT")
        frame=closed_spot_ohlcv(
            raw,timeframe=tf,t0=cutoff,generation_id=row_identity["generation_id"],
        )
        if not frame["is_closed"].eq(True).all() or (frame["close_time"]>t0).any():
            raise ValueError("NONCAUSAL_OR_FORMING_SOURCE")
        if (t0-frame.iloc[-1]["close_time"])>pd.Timedelta(minutes=5 if tf=="5m" else 1):
            raise ValueError("STALE_ORIGINAL_SOURCE")
        _bases,variants=_slice_research(frame,HYPOTHESES[1])
        by_departure=defaultdict(list)
        for c in variants:
            departed=_time(c["departure_closed_at"])
            bottom=float(c["base_bottom"]);top=float(c["base_top"])
            if departed>t0 or not 0<bottom<top:
                raise ValueError("NONCAUSAL_R6_BASE_VARIANT")
            if c.get("first_invalidating_closed_at") and (
                _time(c["first_invalidating_closed_at"])>t0
            ):
                raise ValueError("R6_VARIANT_INVALIDATION_AFTER_CUTOFF")
            post=frame[frame["close_time"]>departed]
            touch=(post["low"]<=top)&(post["high"]>=bottom)
            close_below=(post["close"]<bottom)
            # Each variant retains its OWN base range; event is one departure
            # candle and may contain multiple overlapping source-base windows.
            invalidated=bool(close_below.any())
            if invalidated is not (c["invalidated_after_departure"] is True):
                raise ValueError("R6_PRE_T0_INVALIDATION_PARITY_BROKEN")
            first_break=(post.loc[close_below,"close_time"].iloc[0].isoformat()
                         if invalidated else None)
            if first_break!=c.get("first_invalidating_closed_at"):
                # Normalize equivalent zone times before comparing.
                if not first_break or not c.get("first_invalidating_closed_at") or (
                    _time(first_break)!=_time(c["first_invalidating_closed_at"])
                ):
                    raise ValueError("R6_FIRST_INVALIDATION_PARITY_BROKEN")
            indices=[i for i,hit in enumerate(touch.to_numpy()) if hit]
            closes=post["close"].to_numpy(dtype=float)
            reacts=int(sum(bool(i+1<len(closes) and closes[i+1]>top) for i in indices))
            by_departure[c["departure_closed_at"]].append({
                "base_start_at":c["base_start_at"],
                "base_end_at":c["base_end_at"],
                "base_bottom":c["base_bottom"],
                "base_top":c["base_top"],
                "invalidated_before_cutoff":invalidated,
                "first_invalidating_closed_at":c.get("first_invalidating_closed_at"),
                "closed_retest_candles":len(indices),
                "next_closed_above_base_count":reacts,
                "retest_observed_before_cutoff":bool(indices),
            })
            if selected_tf==tf and original_base is not None:
                if all(_time(c[k])==_time(original_base[k]) for k in (
                    "base_start_at","base_end_at","departure_closed_at",
                )) and (abs(float(c["base_bottom"])-float(original_base["base_bottom"]))<=1e-12):
                    if c["invalidated_after_departure"]:
                        raise ValueError("R6_SELECTED_ORIGINAL_ALREADY_INVALIDATED")
                    original_match=True
        invalidated_variants=sum(v["invalidated_before_cutoff"] for lst in by_departure.values() for v in lst)
        all_events=[]
        for departure in sorted(by_departure,key=lambda v:_time(v)):
            variants_for_event=by_departure[departure]
            survivors=sum(not v["invalidated_before_cutoff"] for v in variants_for_event)
            failures=len(variants_for_event)-survivors
            disposition=(
                "MIXED_BY_BASE_ANCHOR" if survivors and failures else
                "ALL_BASE_VARIANTS_INVALIDATED" if failures else
                "NO_BASE_VARIANT_INVALIDATED"
            )
            all_events.append({
                "tf":tf,"departure_closed_at":_time(departure).isoformat(),
                "variant_count":len(variants_for_event),
                "surviving_variant_count":survivors,
                "invalidated_variant_count":failures,
                "disposition":disposition,
                "any_retest_candidate_variant_count":sum(v["retest_observed_before_cutoff"] for v in variants_for_event),
                "any_retest_next_close_above_base_variant_count":sum(v["next_closed_above_base_count"]>0 for v in variants_for_event),
                "base_anchor_variants":variants_for_event,
            })
        events+=all_events
        tf_info[tf]={
            "original_source_sha256":exact,
            "last_closed_at":frame.iloc[-1]["close_time"].isoformat(),
            "closed_bars":len(frame),
            "unselected_and_selected_raw_departure_base_variants":len(variants),
            "invalidated_base_variants":invalidated_variants,
            "noninvalidated_base_variants":len(variants)-invalidated_variants,
            "distinct_departure_candle_events":len(all_events),
            "departure_events_with_any_invalidated_variant":sum(x["invalidated_variant_count"]>0 for x in all_events),
            "departure_events_all_variants_invalidated":sum(x["disposition"]=="ALL_BASE_VARIANTS_INVALIDATED" for x in all_events),
            "departure_events_mixed_anchor_status":sum(x["disposition"]=="MIXED_BY_BASE_ANCHOR" for x in all_events),
            "raw_base_only_candidates":len(_bases),
        }
    if original_base and original_base.get("departure_closed_at") and not original_match:
        raise ValueError("ORIGINAL_R6_CHOSEN_DEPARTURE_NOT_RECONSTRUCTED")
    # Base-only selection is intentionally not a departure, so never fabricate.
    return {
        "model":MODEL,"authority":"RESEARCH_ONLY",
        "symbol":row_identity["symbol"],
        "generation_id":row_identity["generation_id"],
        "opportunity_id":row_identity["opportunity_id"],
        "original_cutoff":t0.isoformat(),
        "original_selected_candidate_tf":selected_tf,
        "original_selected_had_departure":bool(original_base and original_base.get("departure_closed_at")),
        "original_selected_parity_checked":bool(original_base and original_base.get("departure_closed_at")),
        "timeframes":tf_info,
        "departure_events":events,
        "origin_scope":"R6_UNCALIBRATED_MID_LAST90_CLOSED_BAR_WINDOWS",
        "all_retained_and_invalidated_variants_included":True,
        "overlapping_window_events_not_independent":True,
        "demand_zone_certified":False,
        "trade_ready_action":"NONE",
    }
