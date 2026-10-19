from __future__ import annotations

"""R2 read-only original BS acceptance receipt vs CLOSED public spot candles.

Do not transform original zone/event summaries into Pine-certified BOS/CHoCH.
Source receipt attestation and independent price-bar corroboration are separate
columns. No trading authority, outcome features or mutation.
"""

from datetime import datetime, timezone
from hashlib import sha256
import json
from typing import Any, Mapping, Sequence

from research.bs_real_market_structure_t0_replay_r1 import asof_frame

MODEL = "BS_R2_ORIGINAL_PRODUCER_ACCEPTANCE_ASOF_AUDIT_V1"
AUTHORITY = "RESEARCH_ONLY"
SAFETY = {
    "ready_mutation": False, "paper_mutation": False, "telegram_mutation": False,
    "be_mutation": False, "live_order_change": False, "stop_widening": False,
    "canonical_setup_overwrite": False, "original_event_label_overwrite": False,
    "hindsight_outcome_join": False, "tv_export_parity_certified": False,
}
EXPECTED_STATES = {
    "BREAKOUT_RETEST_ACCEPTED": "ROLE_REVERSAL_RETEST_HOLD",
    "SHALLOW_BREAKOUT_HOLD_ACCEPTED": "ROLE_REVERSAL_SHALLOW_HOLD",
    "CLEAR_NO_ACTIVE_RESISTANCE_CONFLICT": None,
}


def _ts(v: Any) -> datetime:
    if not isinstance(v,str):
        raise ValueError("SOURCE_TIMESTAMP_REQUIRED")
    try:
        d=datetime.fromisoformat(v.replace("Z","+00:00"))
    except (TypeError,ValueError) as exc:
        raise ValueError("INVALID_SOURCE_TIMESTAMP") from exc
    if d.tzinfo is None:
        raise ValueError("SOURCE_TIMESTAMP_MUST_BE_TZ_AWARE")
    return d.astimezone(timezone.utc)


def _price(v: Any) -> float:
    try:
        a=float(v)
    except (TypeError,ValueError) as exc:
        raise ValueError("INVALID_ZONE_PRICE") from exc
    if not (0<a<float("inf")):
        raise ValueError("INVALID_ZONE_PRICE")
    return a


def _zone_provenance(z: Mapping[str,Any], ready: datetime, kind: str) -> dict:
    if not isinstance(z, Mapping):
        raise ValueError("ORIGINAL_ZONE_RECEIPT_REQUIRED")
    if z.get("state") != "ACTIVE" or z.get("direction") != kind:
        raise ValueError("NON_ACTIVE_OR_WRONG_DIRECTION_ZONE")
    tf=z.get("timeframe")
    if tf not in ("5m","15m"):
        raise ValueError("UNSUPPORTED_ZONE_SOURCE_TF")
    if not isinstance(z.get("zone_id"),str) or not z["zone_id"]:
        raise ValueError("ORIGINAL_ZONE_ID_REQUIRED")
    bottom,top=map(_price,(z.get("bottom"),z.get("top")))
    if bottom>top:
        raise ValueError("ZONE_INVERTED")
    if not z.get("available_at"):
        raise ValueError("ZONE_AVAILABLE_AT_REQUIRED")
    available=_ts(z["available_at"])
    if available>ready:
        raise ValueError("ZONE_AVAILABLE_AFTER_READY")
    origin=_ts(z["origin_at"]) if z.get("origin_at") else None
    if origin and origin>available:
        raise ValueError("ZONE_ORIGIN_AFTER_AVAILABLE")
    last_touch=_ts(z["last_touch_at"]) if z.get("last_touch_at") else None
    if last_touch and (last_touch>ready or last_touch<available):
        raise ValueError("NONCAUSAL_LAST_TOUCH")
    return {
        "source_tf":tf, "zone_id":z["zone_id"],
        "bottom":bottom,"top":top,
        "available_at":available.isoformat(),
        "last_touch_at":last_touch.isoformat() if last_touch else None,
        "touch_episodes":z.get("touch_episodes"),
        "role_reversal":z.get("role_reversal") is True,
        "role_reversed_from":z.get("role_reversed_from"),
        "accepted_retest":z.get("accepted_retest") is True,
        "method":z.get("method"),
        "maturity_pass":z.get("maturity_pass") is True,
    }


def _touch_candle(
    z: Mapping[str,Any], frames: Mapping[str,Any],
) -> dict:
    """Corroborate a documented last_touch with exactly one closed candle.

    This proves touch geometry only, not BOS, acceptance flow or role reversal.
    """
    when=z.get("last_touch_at")
    if when is None:
        return {"status":"NO_LAST_TOUCH_TIMESTAMP", "candle_close_at":None}
    frame=frames[z["source_tf"]]
    hits=frame.loc[frame["close_time"] == when]
    if len(hits)!=1:
        return {"status":"NO_MATCHING_CLOSED_TF_CANDLE", "candle_close_at":when}
    candle=hits.iloc[0]
    lo,hi,cl=map(float,(candle["low"],candle["high"],candle["close"]))
    intersect=(lo<=z["top"] and hi>=z["bottom"])
    return {
        "status":"CLOSED_CANDLE_ZONE_INTERSECTION_CORROBORATED" if intersect
                 else "SOURCE_TOUCH_VS_CANDLE_MISMATCH",
        "candle_close_at":when,
        "low":lo,"high":hi,"close":cl,
        "close_at_or_above_zone_bottom":cl>=z["bottom"],
        "closed_candle_corroborates_break_or_retest":False,
    }


def audit_original_acceptance(
    record: Mapping[str,Any], raw15:Sequence[Sequence[Any]],
    raw5:Sequence[Sequence[Any]],
) -> dict:
    required=("symbol","signal_id","generation_id","opportunity_id","plan_hash",
              "ready_at","plan")
    if any(not record.get(k) for k in required):
        raise ValueError("EXACT_IMMUTABLE_READY_ID_REQUIRED")
    if record.get("canonical_ready") is not True or record.get("immutable") is not True or record.get("lane")!="FAST":
        raise ValueError("ORIGINAL_FAST_CANONICAL_READY_REQUIRED")
    plan=record["plan"]
    if any(plan.get(k)!=record[k] for k in ("signal_id","generation_id","opportunity_id")):
        raise ValueError("READY_SOURCE_ID_MISMATCH")
    ready=_ts(record["ready_at"])
    qual=plan.get("qualification",{})
    gate=qual.get("active_resistance_gate")
    if not isinstance(gate,Mapping):
        raise ValueError("EXISTING_BS_GATE_RECEIPT_REQUIRED")
    observed=_ts(gate.get("market_data_as_of"))
    if observed>ready:
        raise ValueError("ACCEPTANCE_RECEIPT_AFTER_READY")
    if not gate.get("policy"):
        raise ValueError("ORIGINAL_GATE_SOURCE_VERSION_REQUIRED")
    state=gate.get("state")
    if state not in EXPECTED_STATES:
        raise ValueError("UNRECOGNIZED_ORIGINAL_BS_ACCEPTANCE_STATE")
    if gate.get("acceptance_mode")!=EXPECTED_STATES[state]:
        raise ValueError("SOURCE_ACCEPTANCE_STATE_MODE_CONTRADICTION")
    expected_accepted=state!="CLEAR_NO_ACTIVE_RESISTANCE_CONFLICT"
    if (gate.get("accepted_breakout_or_reclaim") is True)!=expected_accepted:
        raise ValueError("SOURCE_ACCEPTANCE_FLAG_CONTRADICTION")
    frames={
        "15m":asof_frame(raw15,timeframe="15m",decision_cutoff=record["ready_at"],generation_id=record["generation_id"]),
        "5m":asof_frame(raw5,timeframe="5m",decision_cutoff=record["ready_at"],generation_id=record["generation_id"]),
    }
    support=gate.get("accepted_support")
    nearest=gate.get("nearest_resistance")
    prov=_zone_provenance(support,ready,"SUPPORT") if support else None
    nearest_prov=_zone_provenance(nearest,ready,"RESISTANCE") if nearest else None
    for z in (prov,nearest_prov):
        if z is not None and _ts(z["available_at"])>observed:
            raise ValueError("ZONE_NOT_AVAILABLE_AT_SOURCE_GATE_OBSERVATION")
        if z is not None and z.get("last_touch_at") and _ts(z["last_touch_at"])>observed:
            raise ValueError("TOUCH_AFTER_SOURCE_GATE_OBSERVATION")
    if expected_accepted:
        if prov is None:
            raise ValueError("ACCEPTED_SOURCE_REQUIRES_SUPPORT_ZONE")
        if not prov["role_reversal"] or not prov["role_reversed_from"]:
            raise ValueError("ACCEPTED_SOURCE_REQUIRES_ROLE_REVERSAL_LINEAGE")
        if prov["method"] not in ("ROLE_REVERSAL","PIVOT+ROLE_REVERSAL"):
            raise ValueError("ACCEPTED_SOURCE_REQUIRES_RECORDED_ROLE_REVERSAL_METHOD")
        if prov["accepted_retest"] != (state=="BREAKOUT_RETEST_ACCEPTED"):
            raise ValueError("RETEST_AND_SHALLOW_SOURCE_MISMATCH")
        if state=="BREAKOUT_RETEST_ACCEPTED" and not prov["maturity_pass"]:
            raise ValueError("RETEST_CLAIM_REQUIRES_MATURE_SUPPORT")
        # SHALLOW_BREAKOUT_HOLD_ACCEPTED deliberately needs NO retest and may
        # legitimately have maturity_pass=False, as documented by original BS.
        # Do not upgrade this producer label to an accepted retest.
    touch=_touch_candle(prov,frames) if prov else {
        "status":"NO_ACCEPTED_SUPPORT_ZONE", "candle_close_at":None,
    }
    # Source claim is NOT independent producer breakout candle or Pine TV export.
    return {
        "model":MODEL,"authority":AUTHORITY,"safety":dict(SAFETY),
        "symbol":record["symbol"],"signal_id":record["signal_id"],
        "generation_id":record["generation_id"],
        "opportunity_id":record["opportunity_id"],"plan_hash":record["plan_hash"],
        "ready_at":ready.isoformat(),
        "source_policy":gate["policy"],
        "original_source_observed_at":observed.isoformat(),
        "original_acceptance_state":state,"original_acceptance_mode":gate["acceptance_mode"],
        "source_claim_accepted":expected_accepted,
        "source_claim_accepted_retest":state=="BREAKOUT_RETEST_ACCEPTED",
        "source_shallow_without_completed_retest":state=="SHALLOW_BREAKOUT_HOLD_ACCEPTED",
        "original_15m_last_event_direction":(
            qual.get("execution_readiness_gate") or {}).get("last_15m_event_direction"),
        "original_5m_last_event_direction":(
            qual.get("execution_readiness_gate") or {}).get("last_5m_event_direction"),
        "accepted_support_provenance":prov,
        "nearest_resistance_provenance":nearest_prov,
        "last_touch_closed_candle_check":touch,
        "last_closed_15m_at":frames["15m"].iloc[-1]["close_time"].isoformat(),
        "last_closed_5m_at":frames["5m"].iloc[-1]["close_time"].isoformat(),
        "bos_choch_candle_producer_parity":"NOT_VERIFIED_ORIGINAL_EVENT_INDEX_ABSENT",
        "tradingview_pine_export_parity":"NOT_VERIFIED_NO_TV_EXPORT_RECEIPT",
        "s7_source_event_ready":"NO_NORMATIVE_EVENT_GENERATED",
        "does_not_rewrite":["READY","WAIT","SKIP","SL","TP","PAPER","TELEGRAM","BE","LIVE"],
    }



def load_split_acceptance_receipt(index_path):
    """Read two SHA-bound 17-case research data parts, never a mutable registry."""
    from pathlib import Path
    path=Path(index_path)
    index=json.loads(path.read_text())
    if index.get("model")!=MODEL or index.get("cohort")!=34:
        raise ValueError("RESEARCH_RECEIPT_INDEX_CONTRACT_REQUIRED")
    files=index.get("part_files")
    if not isinstance(files,list) or len(files)!=2:
        raise ValueError("TWO_RECEIPT_PARTS_REQUIRED")
    rows=[]
    seen=set()
    for idx,entry in enumerate(files,1):
        name=entry.get("file")
        if not isinstance(name,str) or Path(name).name!=name or name in seen:
            raise ValueError("INVALID_RECEIPT_FILENAME")
        seen.add(name)
        raw=(path.parent/name).read_bytes()
        if sha256(raw).hexdigest()!=entry.get("sha256"):
            raise ValueError("RECEIPT_SHA256_MISMATCH")
        part=json.loads(raw)
        if part.get("model")!=MODEL or part.get("part_index")!=idx:
            raise ValueError("RECEIPT_PART_ORDER_MISMATCH")
        if len(part.get("rows",[]))!=17 or entry.get("row_count")!=17:
            raise ValueError("RECEIPT_PART_LENGTH_MISMATCH")
        rows+=part["rows"]
    if len(rows)!=34 or len({x["signal_id"] for x in rows})!=34:
        raise ValueError("EXACT_34_IMMUTABLE_SIGNAL_RECEIPTS_REQUIRED")
    return {**index,"rows":rows}
