from __future__ import annotations

"""R7 source-bound descriptive evidence quality; no trading/flow authority."""

from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from statistics import median
from typing import Any, Mapping
import json

from research.bs_closed_base_departure_r6 import HYPOTHESES

MODEL="BS_R7_ORIGINAL_34_BASE_DEPARTURE_SENSITIVITY_V1"
NO_CERTIFIED_DEMAND=True
SAFETY={
    "authority":"RESEARCH_ONLY", "ready_mutation":False,
    "stop_widening":False,"paper_mutation":False,
    "telegram_mutation":False,"be_mutation":False,
    "live_order_change":False,"no_base_trade_veto":False,
    "demand_flow_certified":False,"classification_from_outcome":False,
    "new_entry_admission":False,
}
EXPECTED_HYPOTHESES=tuple(p.name for p in HYPOTHESES)


def aware_time(raw:Any)->datetime:
    if not isinstance(raw,str):
        raise ValueError("SOURCE_TIMESTAMP_REQUIRED")
    try:dt=datetime.fromisoformat(raw.replace("Z","+00:00"))
    except ValueError as exc:raise ValueError("INVALID_TIME") from exc
    if dt.tzinfo is None:raise ValueError("SOURCE_TIME_NAIVE")
    return dt.astimezone(timezone.utc)


def load_and_verify_r7(index_path,original_r5_rows):
    index_file=Path(index_path)
    header=json.loads(index_file.read_text())
    if header.get("model")!=MODEL or header.get("cohort_size")!=34 or (
        header.get("not_independent_outcome_blind_holdout") is not True
    ) or header.get("no_trade_outcomes_accessed") is not True:
        raise ValueError("UNTRUSTED_R7_INDEX")
    parts=header.get("part_files",[])
    if len(parts)!=2:
        raise ValueError("EXPECTED_TWO_HASH_BOUND_SOURCE_PARTS")
    rows=[];seen_files=set()
    for pos,meta in enumerate(parts,1):
        name=meta.get("file")
        if not isinstance(name,str) or Path(name).name!=name or name in seen_files:
            raise ValueError("UNSAFE_OR_DUPLICATE_PART_FILE")
        seen_files.add(name)
        raw=(index_file.parent/name).read_bytes()
        if sha256(raw).hexdigest()!=meta.get("sha256"):
            raise ValueError("R7_SOURCE_PART_SHA256_MISMATCH")
        part=json.loads(raw)
        if part.get("part_index")!=pos or part.get("model")!=MODEL or (
            len(part.get("rows",[]))!=meta.get("row_count") or len(part["rows"])!=17
        ):
            raise ValueError("R7_SOURCE_PART_ORDER_OR_LENGTH_INVALID")
        rows+=part["rows"]
    old={x["signal_id"]:x for x in original_r5_rows}
    if len(old)!=34 or len(rows)!=34 or len({x["signal_id"] for x in rows})!=34 or (
        {x["signal_id"] for x in rows}!=set(old)
    ):
        raise ValueError("R7_FROZEN_34_MEMBER_MISMATCH")
    for item in rows:
        original=old[item["signal_id"]]
        if any(item.get(k)!=original.get(k) for k in (
            "symbol","signal_id","generation_id","opportunity_id","plan_hash",
            "ready_at","original_entry_reference","original_execution_sl",
        )):
            raise ValueError("R7_ORIGINAL_PLAN_ID_OR_LEVEL_CHANGED")
        t0=aware_time(item["ready_at"])
        if item.get("original_sl_modified") is not False or (
            item.get("demand_flow_certified") is not False
        ):
            raise ValueError("R7_UNAUTHORIZED_CLAIM_OR_STOP_MUTATION")
        if set(item.get("profiles",{}))!=set(EXPECTED_HYPOTHESES):
            raise ValueError("R7_HYPOTHESIS_FAMILY_CHANGED")
        for tf,source in item.get("source",{}).items():
            if tf not in ("5m","1m") or len(source.get("raw_public_response_sha256",""))!=64 or (
                aware_time(source["last_closed_at"])>t0
            ):
                raise ValueError("R7_SOURCE_NOT_CAUSAL_OR_UNVERIFIED")
        if set(item.get("source",{}))!={"5m","1m"}:
            raise ValueError("R7_CLOSED_SOURCE_BOTH_TF_REQUIRED")
        for hypo in item["profiles"].values():
            if hypo.get("certified_demand_flow") is not False or (
                hypo.get("trade_ready_action")!="NONE"
            ):
                raise ValueError("R7_PROFILE_HAS_TRADE_AUTHORITY")
            base=hypo.get("base")
            if base:
                if aware_time(base["base_end_at"])>t0 or (
                    base.get("departure_closed_at") and
                    aware_time(base["departure_closed_at"])>t0
                ):
                    raise ValueError("R7_FUTURE_BASE_OR_DEPARTURE")
                if hypo["candidate_tf"] not in ("5m","1m"):
                    raise ValueError("R7_MISSING_CANDIDATE_TF")
                if hypo.get("minutes_since_candidate_evidence_at_t0") is None or (
                    hypo["minutes_since_candidate_evidence_at_t0"]<0
                ):
                    raise ValueError("R7_NONCAUSAL_AGE")
            elif hypo.get("candidate_tf") is not None:
                raise ValueError("R7_MISSING_BASE_BUT_TF_CLAIMED")
    return {**header,"rows":rows}


def evidence_quality_summary(rows:list[Mapping[str,Any]]):
    if len(rows)!=34:
        raise ValueError("R7_34_REQUIRED")
    output={}
    for name in EXPECTED_HYPOTHESES:
        profile=[x["profiles"][name] for x in rows]
        candidates=[r for r in profile if r["base"] is not None]
        departed=[r for r in profile if
                  r["demand_zone_status"]=="UNVERIFIED_PRICE_VOLUME_DEPARTURE_ORIGIN_CANDIDATE"]
        states=Counter(r["demand_zone_status"] for r in profile)
        if sum(states.values())!=34:
            raise ValueError("PROFILE_ROW_COUNT_INVALID")
        ages=[r["minutes_since_candidate_evidence_at_t0"] for r in candidates]
        output[name]={
            "original_34_ready_count":34,
            "possible_departure_candidate_count":len(departed),
            "candidate_without_departure_count":states["NOT_ESTABLISHED_NO_DEPARTURE"],
            "no_base_evidence_count":states["NOT_ESTABLISHED_NO_CLOSED_CANDIDATE"],
            "source_support_overlap_yes":sum(r["source_support_zone_overlap"] is True for r in candidates),
            "source_support_overlap_no":sum(r["source_support_zone_overlap"] is False for r in candidates),
            "source_support_not_provided":sum(r["source_support_zone_overlap"] is None for r in candidates),
            "source_support_overlap_with_entry_above_stop_below":sum(
                r["source_support_zone_overlap"] is True and
                r["entry_position_vs_base"]=="ABOVE_BASE" and
                r["sl_position_vs_base"]=="BELOW_BASE" for r in candidates
            ),
            "entry_sl_entire_base_spanned_count":sum(r["entry_sl_spans_entire_base"] is True for r in candidates),
            "original_stop_inside_candidate_base_count":sum(r["sl_position_vs_base"]=="INSIDE_BASE" for r in candidates),
            "historical_invalidated_candidates_observed":sum(
                d.get("invalidated_candidate_count",0)
                for r in profile for d in r.get("timeframes_checked",[])
            ),
            "symbols_with_historical_invalidation_evidence":sum(
                any(d.get("invalidated_candidate_count",0)>0 for d in r.get("timeframes_checked",[]))
                for r in profile
            ),
            "median_candidate_age_at_ready_min":median(ages) if ages else None,
            "candidate_age_over_60m_observations":sum(a>60 for a in ages),
            "demand_certified_count":0,
            "trade_veto_from_missing_base_count":0,
        }
    return output
