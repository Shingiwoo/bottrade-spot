from __future__ import annotations

"""R5: classify relationship of ORIGINAL Entry/SL to BS support, NOT a new trade gate.

A risk band is not automatically a demand/basing/ranging zone. Original source
attestation is required, checked at original T0 and never requalified.
"""

from decimal import Decimal, InvalidOperation
from datetime import datetime, timezone
from typing import Any, Mapping

MODEL="BS_R5_ENTRY_SL_STRUCTURE_CONTEXT_V1"
SAFETY={
    "authority":"RESEARCH_ONLY",
    "ready_mutation":False,"paper_mutation":False,"telegram_mutation":False,
    "be_mutation":False,"live_order_change":False,"stop_widening":False,
    "demand_inferred_from_entry_sl":False,"basing_certified_from_zone_age":False,
    "missing_range_trade_veto":False,"canonical_support_owner_replaced":False,
    "trade_setup_requalified":False,"post_ready_outcome_used":False,
}

def _utc(x:Any)->datetime:
    if not isinstance(x,str):
        raise ValueError("AWARE_TIMESTAMP_REQUIRED")
    try: value=datetime.fromisoformat(x.replace("Z","+00:00"))
    except ValueError as e: raise ValueError("INVALID_SOURCE_TIMESTAMP") from e
    if value.tzinfo is None:raise ValueError("AWARE_TIMESTAMP_REQUIRED")
    return value.astimezone(timezone.utc)

def _price(x:Any)->Decimal:
    try: v=Decimal(str(x))
    except (InvalidOperation,TypeError,ValueError) as e:
        raise ValueError("INVALID_PRICE") from e
    if not v.is_finite() or v<=0:raise ValueError("INVALID_PRICE")
    return v

def _loc(price:Decimal,low:Decimal,high:Decimal)->str:
    if price<low:return "BELOW_ZONE"
    if price>high:return "ABOVE_ZONE"
    return "INSIDE_ZONE"

def audit_entry_sl_structure_context(
    record:Mapping[str,Any],
    source_attestation:Mapping[str,Any],
    *,
    range_evidence:Mapping[str,Any] | None=None,
)->dict[str,Any]:
    required=("symbol","signal_id","generation_id","opportunity_id",
              "plan_hash","ready_at")
    if any(not record.get(k) for k in required):
        raise ValueError("EXACT_IMMUTABLE_READY_ID_REQUIRED")
    if record.get("immutable") is not True or record.get("canonical_ready") is not True or (
        record.get("plan_status")!="CANONICAL_READY" or record.get("lane")!="FAST"
    ):
        raise ValueError("ORIGINAL_FAST_IMMUTABLE_READY_ONLY")
    plan=record.get("plan")
    if not isinstance(plan,Mapping) or any(plan.get(k)!=record[k] for k in (
        "signal_id","generation_id","opportunity_id"
    )):
        raise ValueError("ORIGINAL_PLAN_LINK_MISMATCH")
    t0=_utc(record["ready_at"])
    src=source_attestation
    if src.get("model")!="BS_R2_ORIGINAL_PRODUCER_ACCEPTANCE_ASOF_AUDIT_V1":
        raise ValueError("SOURCE_ATTESTATION_MUST_BE_R2")
    if any(src.get(k)!=record[k] for k in
           ("symbol","signal_id","generation_id","opportunity_id","plan_hash")):
        raise ValueError("CROSS_GENERATION_SOURCE_ATTESTATION")
    if _utc(src.get("ready_at"))!=t0:
        raise ValueError("SOURCE_ATTESTATION_WRONG_READY_CUTOFF")
    source_at=_utc(src.get("original_source_observed_at"))
    if source_at>t0:
        raise ValueError("FUTURE_SOURCE_ATTESTATION")
    original_gate=plan.get("qualification",{}).get("active_resistance_gate")
    if not isinstance(original_gate,Mapping):
        raise ValueError("EXISTING_BS_GATE_REQUIRED")
    if (original_gate.get("policy")!=src.get("source_policy")
            or _utc(original_gate.get("market_data_as_of"))!=source_at
            or original_gate.get("state")!=src.get("original_acceptance_state")):
        raise ValueError("SOURCE_ORIGINAL_GATE_POLICY_TIME_STATE_CONFLICT")
    anchor=plan["invalidation"]["selected"]["anchor"]
    selected=plan["invalidation"]["selected"]
    entry,stop=_price(plan["entry_plan"]["entry_reference"]),_price(anchor["price"])
    if not stop<entry or selected.get("scope")!="EXECUTION" or selected.get("stop_widening")!="FORBIDDEN":
        raise ValueError("FROZEN_EXECUTION_SL_CONTRACT_MISMATCH")
    if anchor.get("confirmed_at") and _utc(anchor["confirmed_at"])>t0:
        raise ValueError("STOP_ANCHOR_NOT_CONFIRMED_AT_READY")
    base={
        "model":MODEL,"safety":dict(SAFETY),"authority":"RESEARCH_ONLY",
        **{k:record[k] for k in required},
        "original_entry_reference":str(entry),
        "original_execution_sl":str(stop),
        "entry_sl_price_distance":str(entry-stop),
        "entry_sl_risk_pct":round(float((entry-stop)/entry*100),7),
        "execution_sl_scope":selected["scope"],
        "execution_sl_provenance":selected.get("provenance"),
        "execution_sl_anchor_label":anchor.get("label"),
        "execution_sl_anchor_tf":anchor.get("timeframe"),
        "execution_sl_anchor_confirmed_at":anchor.get("confirmed_at"),
        "source_observed_at":source_at.isoformat(),
        "original_bs_acceptance_state":src["original_acceptance_state"],
        "support_zone_status":"NO_ACCEPTED_SUPPORT_IN_THIS_BS_GATE",
        "support_zone":None,
        "entry_position_vs_support":"UNAVAILABLE",
        "sl_position_vs_support":"UNAVAILABLE",
        "entry_sl_spans_full_support_zone":None,
        "entry_sl_support_relationship":"NO_SOURCE_SUPPORT_COMPARISON",
        "sl_distance_below_support_bottom_pct_of_entry":None,
        "demand_zone_status":"NOT_CERTIFIED_NO_ORIGIN_DISPLACEMENT_FLOW_RECEIPT",
        "basing_area_status":"NOT_CERTIFIED_NO_CLOSED_BASE_AND_DEPARTURE_REPLAY",
        "source_zone_duration_bars":None,
        "source_candle_touch_status":src.get("last_touch_closed_candle_check",{}).get("status"),
        "entry_sl_is_range":"NOT_DEMONSTRATED_BY_RISK_BAND",
        "entry_sl_is_support_zone":"NOT_ASSUMED",
        "execution_stop_equals_generation_anchor":None,
        "range_evidence_state":"NOT_PROVIDED",
        "range_source_tf":None,
        "range_diagnostic_only":True,
        "analysis_continuation":"CONTINUE_EXISTING_STRUCTURE_AND_ENTRY_REVIEW",
        "canonical_ready_action":"NONE",
    }
    candidate=plan.get("invalidation",{}).get("generation_candidate",{}).get("anchor",{})
    if candidate.get("price") is not None:
        base["execution_stop_equals_generation_anchor"]=(stop==_price(candidate["price"]))
    zone=original_gate.get("accepted_support")
    witness=src.get("accepted_support_provenance")
    if zone is not None:
        if not isinstance(zone,Mapping) or not isinstance(witness,Mapping):
            raise ValueError("MISSING_SOURCE_SUPPORT_ATTESTATION")
        for k in ("zone_id","timeframe","direction","state","available_at","last_touch_at"):
            a=zone.get(k)
            b=(witness.get("source_tf") if k=="timeframe" else witness.get(k))
            if k=="direction":
                if a!="SUPPORT":raise ValueError("WRONG_SUPPORT_DIRECTION")
                continue
            if k=="state":
                if a!="ACTIVE":raise ValueError("INACTIVE_SOURCE_SUPPORT_ZONE")
                continue
            if k in ("available_at","last_touch_at"):
                if (a is None)!=(b is None):
                    raise ValueError("SOURCE_SUPPORT_TIMESTAMP_MISMATCH")
                if a is not None and _utc(a)!=_utc(b):
                    raise ValueError("SOURCE_SUPPORT_TIMESTAMP_MISMATCH")
            elif a!=b:
                raise ValueError("SOURCE_SUPPORT_ZONE_ID_OR_TF_CONFLICT")
        if _utc(zone["available_at"])>source_at:
            raise ValueError("SUPPORT_ZONE_NOT_AVAILABLE_AT_GATE_ASOF")
        if zone.get("last_touch_at") and _utc(zone["last_touch_at"])>source_at:
            raise ValueError("SUPPORT_LAST_TOUCH_AFTER_GATE_ASOF")
        lower,upper=_price(zone["bottom"]),_price(zone["top"])
        if lower>upper or (lower!=_price(witness["bottom"]) or upper!=_price(witness["top"])):
            raise ValueError("ORIGINAL_SUPPORT_BOUNDS_CONFLICT")
        touch=base["source_candle_touch_status"]
        if touch not in ("CLOSED_CANDLE_ZONE_INTERSECTION_CORROBORATED",
                         "NO_LAST_TOUCH_TIMESTAMP","NO_MATCHING_CLOSED_TF_CANDLE",
                         "SOURCE_TOUCH_VS_CANDLE_MISMATCH"):
            raise ValueError("UNRECOGNIZED_CANDLE_TOUCH_EVIDENCE")
        epos,spos=_loc(entry,lower,upper),_loc(stop,lower,upper)
        spans=(stop<lower and entry>upper)
        relationship=(
            "RISK_BAND_SPANS_SOURCE_SUPPORT_ZONE" if spans else
            "ENTRY_AND_SL_BOTH_BELOW_SOURCE_SUPPORT" if epos=="BELOW_ZONE" and spos=="BELOW_ZONE" else
            "RISK_BAND_PARTIALLY_OVERLAPS_SOURCE_SUPPORT" if stop<=upper and entry>=lower else
            "RISK_BAND_OUTSIDE_SOURCE_SUPPORT"
        )
        age=zone.get("duration_bars")
        base.update({
            "support_zone_status":"ORIGINAL_BS_ACTIVE_SUPPORT_ATTESTED",
            "support_zone":{
                "zone_id":zone["zone_id"],"source_tf":zone["timeframe"],
                "bottom":str(lower),"top":str(upper),
                "available_at":_utc(zone["available_at"]).isoformat(),
                "last_touch_at":_utc(zone["last_touch_at"]).isoformat()
                               if zone.get("last_touch_at") else None,
                "role_reversal_source_claim":zone.get("role_reversal") is True,
                "accepted_retest_source_claim":zone.get("accepted_retest") is True,
            },
            "source_zone_duration_bars":age,
            "entry_position_vs_support":epos,
            "sl_position_vs_support":spos,
            "entry_sl_spans_full_support_zone":spans,
            "entry_sl_support_relationship":relationship,
            "sl_distance_below_support_bottom_pct_of_entry":round(
                float((lower-stop)/entry*100),7) if stop<lower else None,
        })
    elif witness is not None:
        raise ValueError("WITNESS_FOR_ABSENT_SUPPORT_ZONE")
    if range_evidence is not None:
        if (range_evidence.get("symbol")!=record["symbol"]
            or range_evidence.get("signal_id")!=record["signal_id"]
            or range_evidence.get("generation_id")!=record["generation_id"]
            or range_evidence.get("plan_hash")!=record["plan_hash"]
            or _utc(range_evidence.get("ready_at"))!=t0):
            raise ValueError("CROSS_GENERATION_RANGE_EVIDENCE")
        profiles=range_evidence.get("profiles",{})
        chosen=profiles.get("EXPERIMENTAL_R1_MID_NOT_CALIBRATED",{})
        status=chosen.get("range_validity_status")
        if status not in ("VALID","NO_VALID_RANGE"):
            raise ValueError("UNRECOGNIZED_LOCAL_RANGE_STATUS")
        base["range_evidence_state"]=status
        base["range_source_tf"]=chosen.get("range_source_tf")
        # Missing range always continues; valid range also does not prove a
        # demand zone or justify modifying an existing execution stop.
    return base



def load_split_r5_receipt(index_path):
    """Read SHA-bound R5 as-of research data in 17-row parts."""
    from pathlib import Path
    import hashlib, json
    fp=Path(index_path)
    index=json.loads(fp.read_text())
    if index.get("model")!=MODEL or index.get("cohort")!=34 or index.get("total_rows")!=34:
        raise ValueError("R5_RECEIPT_INDEX_CONTRACT_REQUIRED")
    parts=index.get("part_files")
    if not isinstance(parts,list) or len(parts)!=2:
        raise ValueError("R5_TWO_PARTS_REQUIRED")
    items=[];names=set()
    for i,part in enumerate(parts,1):
        name=part.get("file")
        if not isinstance(name,str) or Path(name).name!=name or name in names:
            raise ValueError("R5_RECEIPT_FILENAME_MISMATCH")
        names.add(name)
        buf=(fp.parent/name).read_bytes()
        if hashlib.sha256(buf).hexdigest()!=part.get("sha256"):
            raise ValueError("R5_RECEIPT_DIGEST_MISMATCH")
        group=json.loads(buf)
        if group.get("model")!=MODEL or group.get("part_index")!=i or len(group.get("rows",[]))!=17:
            raise ValueError("R5_RECEIPT_ORDER_OR_LENGTH_MISMATCH")
        items.extend(group["rows"])
    if len(items)!=34 or len({r["signal_id"] for r in items})!=34:
        raise ValueError("R5_SOURCE_IDS_NOT_UNIQUE")
    return {**index,"rows":items}
