from __future__ import annotations
"""R11 immutable 62 cutoff source audit with overlap-aware event counts."""
from collections import Counter
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from typing import Mapping
import json
import pandas as pd
from research.bs_r11_all_departure_survivor_audit import MODEL

def _stamp(x):
    t=pd.Timestamp(x)
    if t.tzinfo is None:raise ValueError("R11_MISSING_TIMEZONE")
    return t.tz_convert("UTC")

def verify_r11_receipt(
    index_path,*,r7_rows,r8_rows,r10_rows,
    r7_index_sha256,r8_index_sha256,r9_index_sha256,r10_index_sha256,
):
    p=Path(index_path)
    header=json.loads(p.read_text())
    if (header.get("model")!=MODEL or header.get("observation_count")!=62 or
        header.get("unique_original_identities")!=48 or
        header.get("actual_two_tf_source_reads")!=124 or
        header.get("profile")!="HYPOTHESIS_MID_UNCALIBRATED" or
        header.get("all_pre_T0_invalidated_base_variants_included") is not True or
        header.get("source_raw_sha_same_as_R7_R8") is not True or
        header.get("no_future_outcomes") is not True or
        header.get("not_independent_sample") is not True or
        header.get("no_canonical_behavior_change") is not True):
        raise ValueError("R11_SOURCE_CONTRACT_MISMATCH")
    if (
        header.get("original_R7_index_sha256")!=r7_index_sha256 or
        header.get("original_R8_index_sha256")!=r8_index_sha256 or
        header.get("original_R9_index_sha256")!=r9_index_sha256 or
        header.get("original_R10_index_sha256")!=r10_index_sha256
    ):
        raise ValueError("R11_ORIGINAL_SOURCE_INDEX_CHANGED")
    parts=header.get("part_files")
    if not isinstance(parts,list) or len(parts)!=2:
        raise ValueError("R11_REQUIRED_TWO_FROZEN_PARTS")
    rows=[]
    names=set()
    for i,meta in enumerate(parts,1):
        name=meta.get("file")
        if not isinstance(name,str) or name in names or Path(name).name!=name:
            raise ValueError("R11_UNSAFE_RECEIPT_FILENAME")
        names.add(name)
        data=(p.parent/name).read_bytes()
        if sha256(data).hexdigest()!=meta.get("sha256") or len(data)!=meta.get("bytes"):
            raise ValueError("R11_RECEIPT_SHA_OR_LENGTH_MISMATCH")
        part=json.loads(data)
        if (part.get("model")!=MODEL or part.get("part_index")!=i
            or meta.get("row_count")!=31 or len(part.get("rows",[]))!=31):
            raise ValueError("R11_RECEIPT_ORDER_OR_COUNT_CHANGED")
        rows+=part["rows"]
    orig10={(x["cohort"],x["id"],x["clock_kind"]):x for x in r10_rows}
    r7={x["signal_id"]:x for x in r7_rows}
    r8={(x["generation_id"],x["opportunity_id"]):x for x in r8_rows}
    if len(orig10)!=62 or len(r7)!=34 or len(r8)!=14 or len(rows)!=62:
        raise ValueError("R11_ORIGINAL_EXACT_COHORT_REQUIRED")
    per={}
    seen=set()
    for r in rows:
        identity=r.get("identity",{})
        k=identity.get("cohort"),identity.get("id"),identity.get("clock_kind")
        if k in seen:raise ValueError("R11_DUPLICATE_ORIGINAL_CUTOFF")
        seen.add(k)
        original=orig10.get(k)
        if not original or r.get("status")!="ALL_CANDIDATE_VARIANTS_AUDITED":
            raise ValueError("R11_NOT_ORIGINAL_R10_MEMBER")
        if any(identity.get(f)!=original.get(f) for f in (
            "cohort","id","symbol","generation_id","opportunity_id",
            "cutoff","clock_kind","original_state",
        )):
            raise ValueError("R11_R10_ORIGINAL_IDENTITY_DRIFT")
        v=r["audit"]
        if (v.get("model")!=MODEL or v.get("authority")!="RESEARCH_ONLY"
            or v.get("symbol")!=identity["symbol"]
            or v.get("generation_id")!=identity["generation_id"]
            or v.get("opportunity_id")!=identity["opportunity_id"]
            or _stamp(v["original_cutoff"])!=_stamp(identity["cutoff"])
            or v.get("all_retained_and_invalidated_variants_included") is not True
            or v.get("overlapping_window_events_not_independent") is not True
            or v.get("demand_zone_certified") is not False
            or v.get("trade_ready_action")!="NONE"):
            raise ValueError("R11_AUDIT_AUTHORITY_OR_SOURCE_CHANGED")
        if identity["cohort"]=="ORIGINAL_READY_34":
            old=r7.get(identity["id"])
            if not old or any(identity.get(f)!=old.get(f) for f in (
                "symbol","generation_id","opportunity_id",
            )) or _stamp(identity["cutoff"])!=_stamp(old["ready_at"]):
                raise ValueError("R11_READY_ORIGINAL_PLAN_DRIFT")
            src=old["source"]
            chosen=old["profiles"]["HYPOTHESIS_MID_UNCALIBRATED"]
        elif identity["cohort"]=="ORIGINAL_FAST_WAIT_14":
            old=r8.get((identity["generation_id"],identity["opportunity_id"]))
            if not old or identity["symbol"]!=old["symbol"] or (
                identity["original_state"]!=old["qualification_status"]
            ):
                raise ValueError("R11_WAIT_ORIGINAL_GENERATION_DRIFT")
            src=old["views"][identity["clock_kind"]]["source"]
            if _stamp(old["views"][identity["clock_kind"]]["t0"])!=_stamp(identity["cutoff"]):
                raise ValueError("R11_WAIT_ASOF_CUTOFF_CHANGED")
            chosen=old["views"][identity["clock_kind"]]["profiles"]["HYPOTHESIS_MID_UNCALIBRATED"]
        else:raise ValueError("R11_UNAUTHORIZED_COHORT")
        base=chosen.get("base",chosen.get("selected_base"))
        selected=bool(base and base.get("departure_closed_at"))
        if (v.get("original_selected_had_departure") is not selected or
            v.get("original_selected_candidate_tf")!=chosen.get("candidate_tf") or
            v.get("original_selected_parity_checked") is not selected):
            raise ValueError("R11_SELECTED_R6_PARITY_CHANGED")
        details=v.get("timeframes")
        if not isinstance(details,dict) or set(details)!={"1m","5m"}:
            raise ValueError("R11_MISSING_EXACT_TFS")
        for tf,detail in details.items():
            if (detail["original_source_sha256"]!=src[tf]["raw_public_response_sha256"]
                or _stamp(detail["last_closed_at"])>_stamp(identity["cutoff"])
                or detail["closed_bars"]<70):
                raise ValueError("R11_ORIGINAL_KLINE_SOURCE_OR_CUTOFF_DRIFT")
        grouped=Counter()
        for event in v.get("departure_events",[]):
            tf=event["tf"]
            key=tf,event["departure_closed_at"]
            if tf not in ("5m","1m") or _stamp(event["departure_closed_at"])>_stamp(identity["cutoff"]):
                raise ValueError("R11_FUTURE_OR_UNAUTHORIZED_EVENT")
            grouped[key]+=1
            variants=event["base_anchor_variants"]
            if (event["variant_count"]!=len(variants) or
                event["variant_count"]!=event["surviving_variant_count"]+event["invalidated_variant_count"]):
                raise ValueError("R11_VARIANTS_INCONSISTENT")
            failed=sum(x["invalidated_before_cutoff"] is True for x in variants)
            if event["invalidated_variant_count"]!=failed:
                raise ValueError("R11_INVALIDATED_VARIANTS_MISSING")
            status=("MIXED_BY_BASE_ANCHOR" if failed and failed<len(variants) else
                    "ALL_BASE_VARIANTS_INVALIDATED" if failed else
                    "NO_BASE_VARIANT_INVALIDATED")
            if event["disposition"]!=status:
                raise ValueError("R11_MIXED_EVENT_DISPOSITION_CHANGED")
            for item in variants:
                if (_stamp(item["base_end_at"])>=_stamp(event["departure_closed_at"]) or
                    _stamp(item["base_start_at"])>=_stamp(item["base_end_at"])):
                    raise ValueError("R11_NONCAUSAL_BASE_WINDOW")
                if item["first_invalidating_closed_at"] and (
                    _stamp(item["first_invalidating_closed_at"])>_stamp(identity["cutoff"])
                ):
                    raise ValueError("R11_POST_CUTOFF_INVALIDATION")
        if any(num!=1 for num in grouped.values()):
            raise ValueError("R11_DUPLICATED_DEPARTURE_TF_EVENT")
        for tf,info in details.items():
            ev=[x for x in v["departure_events"] if x["tf"]==tf]
            if (info["distinct_departure_candle_events"]!=len(ev) or
                info["unselected_and_selected_raw_departure_base_variants"]!=sum(x["variant_count"] for x in ev) or
                info["invalidated_base_variants"]!=sum(x["invalidated_variant_count"] for x in ev) or
                info["noninvalidated_base_variants"]!=sum(x["surviving_variant_count"] for x in ev)):
                raise ValueError("R11_TF_COUNTS_NOT_GROUNDED")
    if seen!=set(orig10):
        raise ValueError("R11_EXACT_R10_OBSERVATIONS_NOT_ALL_PRESENT")
    return {**header,"rows":rows}
