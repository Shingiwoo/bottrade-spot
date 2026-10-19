from __future__ import annotations

"""R8: exact original FAST WAIT diagnostic, WITHOUT inventing an R5 READY plan.

Research-only source-bound closed OHLCV, same R6 hypotheses, two separate
causal cutoffs. WAIT != failed trade and cannot serve as true-negative label.
"""

from datetime import datetime, timezone
from typing import Any,Mapping
import pandas as pd

from research.bs_closed_base_departure_r6 import (
    HYPOTHESES,TFS,Hypothesis,_slice_research,closed_spot_ohlcv,
)
MODEL="BS_R8_EXACT_FAST_WAIT_TWO_CUTOFF_BASE_DIAGNOSTIC_V1"
SOURCE_MODEL="BS_R8_EXACT_QUALIFICATION_WAIT_NONREADY_SNAPSHOT_V1"
SAFETY={
  "research_only":True,"canonical_ready_mutation":False,
  "wait_status_mutation":False,"stop_mutation":False,
  "paper_mutation":False,"telegram_mutation":False,
  "be_mutation":False,"live_order_change":False,
  "nonready_label_is_true_negative":False,
  "no_base_is_trade_veto":False,"demand_flow_certified":False,
  "fake_r5_plan_constructed":False,"future_trade_outcome_access":False,
}


def _utc(s:Any)->datetime:
    if not isinstance(s,str):raise ValueError("EXACT_AWARE_SOURCE_TIME_REQUIRED")
    try:v=datetime.fromisoformat(s.replace("Z","+00:00"))
    except ValueError as e:raise ValueError("INVALID_SOURCE_TIMESTAMP") from e
    if v.tzinfo is None:raise ValueError("SOURCE_TIMESTAMP_NAIVE")
    return v.astimezone(timezone.utc)


def validate_original_wait_source(row:Mapping[str,Any]) -> tuple[datetime,datetime]:
    for k in ("symbol","generation_id","opportunity_id","lane",
              "qualification_status","qualification_evaluated_at",
              "identity_evidence_as_of","identity_frozen_at"):
        if not row.get(k):raise ValueError("EXACT_FROZEN_WAIT_SOURCE_REQUIRED")
    if not row["symbol"].endswith("USDT") or row["lane"]!="FAST" or (
        not row["qualification_status"].startswith("WAIT_")
    ) or row.get("source_type")!="ORIGINAL_UNIFIED_FINAL_QUALIFICATION_WAIT":
        raise ValueError("NOT_AUTHENTIC_FAST_WAIT_SOURCE")
    if row.get("source_feature_status")!="PASS":
        raise ValueError("ORIGINAL_SOURCE_FEATURE_STATUS_NOT_PASS")
    evidence=_utc(row["identity_evidence_as_of"])
    frozen=_utc(row["identity_frozen_at"])
    decision=_utc(row["qualification_evaluated_at"])
    if not evidence<=frozen<=decision:
        raise ValueError("NONCAUSAL_SOURCE_IDENTITY_DECISION_CLOCK")
    if row.get("closed_source_5m_as_of") and _utc(row["closed_source_5m_as_of"])>evidence:
        raise ValueError("FUTURE_PRODUCER_CLOSED_5M")
    return evidence,decision


def audit_nonready_closed_base(
    *,row:Mapping[str,Any],t0:Any,
    source_frames:Mapping[str,pd.DataFrame],profile:Hypothesis,
)->dict:
    evidence,decision=validate_original_wait_source(row)
    timestamp=pd.Timestamp(_utc(t0))
    if timestamp not in (pd.Timestamp(evidence),pd.Timestamp(decision)):
        raise ValueError("REPLAY_T0_MUST_BE_SOURCE_FROZEN_OR_QUALIFICATION")
    profile.checked()
    details=[]
    chosen=None
    selected_tf=None
    selected_kind=None
    for tf in TFS:
        if tf not in source_frames:
            details.append({"tf":tf,"state":"SOURCE_NOT_PROVIDED"})
            continue
        df=source_frames[tf]
        if not isinstance(df,pd.DataFrame) or len(df)<70:
            raise ValueError("INVALID_CHILD_CANDLE_SOURCE")
        required=("close_time","open_time","generation_id","is_closed","quote_volume")
        if any(col not in df for col in required):
            raise ValueError("CHILD_SOURCE_FIELDS_REQUIRED")
        if (not df["generation_id"].eq(row["generation_id"]).all()
            or not df["is_closed"].eq(True).all()
            or (df["close_time"]>timestamp).any()
            or df["close_time"].duplicated().any()
            or not df["open_time"].is_monotonic_increasing):
            raise ValueError("NONCAUSAL_OR_CROSS_GENERATION_WAIT_SOURCE")
        expected_step=300 if tf=="5m" else 60
        if (df["open_time"].diff().iloc[1:].dt.total_seconds()!=expected_step).any():
            raise ValueError("GAPPED_WAIT_SOURCE")
        age=(timestamp-df.iloc[-1]["close_time"]).total_seconds()
        if age>expected_step or age<0:
            details.append({"tf":tf,"state":"STALE_WAIT_SOURCE"})
            continue
        bases,departures=_slice_research(df,profile)
        active=[v for v in departures if not v["invalidated_after_departure"]]
        candidate=active[-1] if active else None
        recent=[b for b in bases if
                len(df)-1-b["latest_base_index"]<=3
                and b["base_bottom"]<=float(df.iloc[-1]["close"])<=b["base_top"]]
        candidate_base=recent[-1] if recent else None
        state=("UNVERIFIED_DEPARTURE_CANDIDATE" if candidate else
               "BASE_WITHOUT_DEPARTURE_CANDIDATE" if candidate_base
               else "NO_BASE_CANDIDATE")
        details.append({
            "tf":tf,"state":state,
            "closed_bars":len(df),
            "last_closed_at":df.iloc[-1]["close_time"].isoformat(),
            "invalidated_prior_candidate_observations":sum(x["invalidated_after_departure"] for x in departures),
            "departures_detected_in_search":len(departures),
            "pre_departure_base_candidates":len(bases),
        })
        if candidate is not None or candidate_base is not None:
            chosen=candidate if candidate is not None else candidate_base
            selected_tf=tf
            selected_kind=state
            break
    age_mins=None
    if chosen:
        when=chosen.get("departure_closed_at",chosen.get("base_end_at"))
        stamp=_utc(when)
        if stamp>timestamp:raise ValueError("FUTURE_BASE_EVIDENCE_NOT_ALLOWED")
        age_mins=round((timestamp-pd.Timestamp(stamp)).total_seconds()/60,5)
    return {
        "model":MODEL,"authority":"RESEARCH_ONLY",
        "symbol":row["symbol"],"generation_id":row["generation_id"],
        "opportunity_id":row["opportunity_id"],
        "original_qualification_status":row["qualification_status"],
        "original_qualification_reason_codes":list(row.get("qualification_reason_codes") or []),
        "original_qualification_evaluated_at":decision.isoformat(),
        "original_evidence_as_of":evidence.isoformat(),
        "t0":timestamp.isoformat(),
        "t0_kind":"SOURCE_FROZEN_EVIDENCE" if timestamp==pd.Timestamp(evidence) else "WAIT_DECISION",
        "original_evidence_age_at_wait_minutes":round((decision-evidence).total_seconds()/60,5),
        "detection":selected_kind or "NO_BASE_CANDIDATE",
        "candidate_tf":selected_tf,
        "minutes_since_candidate_evidence_at_t0":age_mins,
        "selected_base":None if chosen is None else {
            k:chosen.get(k) for k in (
                "base_start_at","base_end_at","base_bottom","base_top",
                "departure_closed_at","departure_quote_volume_ratio",
                "invalidated_after_departure",
            )
        },
        "timeframes_checked":details,
        "original_entry_sl_available":False,
        "support_owner_comparison_available":False,
        "true_negative_label":False,
        "demand_zone_certified":False,
        "trade_status_mutation":"NONE",
    }
