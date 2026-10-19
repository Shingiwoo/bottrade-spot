from __future__ import annotations

"""R9: Spot kline taker-buy quote share at exact R6/R7/R8 departure candles.

A *measured taker buy fraction* is NOT a certified demand zone or evidence of
resting liquidity absorption; only public closed as-of kline fields 7 and 10.
"""

from datetime import datetime,timezone
from decimal import Decimal,InvalidOperation
from hashlib import sha256
from math import isfinite
from typing import Any,Mapping,Sequence
import json

MODEL="BS_R9_SPOT_CLOSED_DEPARTURE_TAKER_QUOTE_EVIDENCE_V1"
SAFETY={
    "authority":"RESEARCH_ONLY","ready_mutation":False,
    "wait_mutation":False,"sl_tp_mutation":False,
    "paper_mutation":False,"telegram_mutation":False,
    "be_mutation":False,"live_order_change":False,
    "flow_proxy_is_certified_demand":False,
    "flow_absence_is_trade_veto":False,
    "source_cutoff_override":False,
    "post_t0_outcome_used":False,
}

def _utc(value:Any)->datetime:
    if not isinstance(value,str):raise ValueError("TIMESTAMP_REQUIRED")
    try:stamp=datetime.fromisoformat(value.replace("Z","+00:00"))
    except ValueError as e:raise ValueError("BAD_TIMESTAMP") from e
    if stamp.tzinfo is None:raise ValueError("AWARE_TIMESTAMP_REQUIRED")
    return stamp.astimezone(timezone.utc)

def _dec(value:Any)->Decimal:
    try:result=Decimal(str(value))
    except (TypeError,InvalidOperation,ValueError) as e:
        raise ValueError("INVALID_KLINE_VOLUME_FIELD") from e
    if not result.is_finite() or result<0:
        raise ValueError("INVALID_KLINE_VOLUME_FIELD")
    return result

def _share(taker:Decimal,whole:Decimal):
    return float(taker/whole) if whole>0 else None

def _aggregate(bars):
    quote=sum((q[0] for q in bars),Decimal(0))
    taker=sum((q[1] for q in bars),Decimal(0))
    if quote<=0:return None
    return _share(taker,quote)

def audit_taker_share_on_departure(
    *, raw_klines:Sequence[Sequence[Any]], expected_source_sha256:str,
    candidate:Mapping[str,Any], cutoff:str,timeframe:str,
)->dict[str,Any]:
    if timeframe not in ("5m","1m"):
        raise ValueError("R9_FAST_CHILD_TF_ONLY")
    if not isinstance(candidate,Mapping) or not candidate.get("departure_closed_at"):
        raise ValueError("R9_REQUIRES_ORIGINAL_DEPARTURE_CANDIDATE")
    if len(expected_source_sha256)!=64:
        raise ValueError("ORIGINAL_SOURCE_SHA_REQUIRED")
    digest=sha256(json.dumps(raw_klines,separators=(",",":")).encode()).hexdigest()
    if digest!=expected_source_sha256:
        raise ValueError("R9_SOURCE_DRIFT_FROM_R7_OR_R8_HASH")
    cutoff_at=_utc(cutoff)
    base_start=_utc(candidate["base_start_at"])
    base_end=_utc(candidate["base_end_at"])
    departure=_utc(candidate["departure_closed_at"])
    if not base_start<base_end<departure<=cutoff_at:
        raise ValueError("NONCAUSAL_BASE_OR_DEPARTURE_TIMESTAMPS")
    bars=[]
    step=60_000 if timeframe=="1m" else 300_000
    prev_open=None
    for x in raw_klines:
        if not isinstance(x,(tuple,list)) or len(x)<12:
            raise ValueError("BINANCE_SPOT_12_KLINE_FIELDS_REQUIRED")
        o,c=int(x[0]),int(x[6])
        if c!=o+step-1:
            raise ValueError("WRONG_SPOT_TF_CLOSE_TIME")
        if prev_open is not None and o!=prev_open+step:
            raise ValueError("KLINE_SOURCE_GAP_OR_ORDERING")
        prev_open=o
        tm=datetime.fromtimestamp(c/1000,tz=timezone.utc)
        if tm>cutoff_at:
            continue
        quote,taker_quote=_dec(x[7]),_dec(x[10])
        base,taker_base=_dec(x[5]),_dec(x[9])
        if (taker_quote>quote or taker_base>base or
            (quote==0 and taker_quote!=0) or (base==0 and taker_base!=0)):
            raise ValueError("TAKER_VOLUME_EXCEEDS_CANDLE_TOTAL")
        trades=int(x[8])
        if trades<0:
            raise ValueError("INVALID_SPOT_TRADE_COUNT")
        bars.append((tm,(quote,taker_quote),trades))
    if len(bars)<65:
        raise ValueError("INSUFFICIENT_CLOSED_CANDLES")
    departure_indices=[i for i,(at,_,_) in enumerate(bars) if at==departure]
    if len(departure_indices)!=1:
        raise ValueError("ORIGINAL_DEPARTURE_CLOSED_BAR_NOT_IN_SOURCE")
    ix=departure_indices[0]
    # Binance base_start_at is OPEN time; map base exact open-time
    # via close-time step. Correct the start using source candle duration.
    earliest=base_start.timestamp()*1000+step-1
    base_candles=[i for i,(at,_,_) in enumerate(bars)
                  if int(at.timestamp()*1000)>=int(earliest) and at<=base_end]
    if (not base_candles or base_candles[-1]>=ix or
        base_candles!=list(range(base_candles[0],base_candles[-1]+1))):
        raise ValueError("MISSING_OR_GAPPED_BASE_CANDLES")
    first=base_candles[0]
    prior=bars[first-20:first]
    if len(prior)!=20:
        raise ValueError("MISSING_PREBASE_REFERENCE_20_CLOSED_BARS")
    departure_quote=bars[ix][1][0]
    if departure_quote<=0:
        raise ValueError("ZERO_DEPARTURE_QUOTE_VOLUME")
    base_pairs=[bars[i][1] for i in base_candles]
    pre_pairs=[a[1] for a in prior]
    departure_share=_share(*bars[ix][1][::-1])
    baseline_share=_aggregate(pre_pairs)
    base_share=_aggregate(base_pairs)
    quote_20=sum((q for q,_ in pre_pairs),Decimal(0))
    return {
        "model":MODEL,"authority":"RESEARCH_ONLY",
        "source_tf":timeframe,"cutoff":cutoff_at.isoformat(),
        "raw_source_sha256":digest,
        "departure_closed_at":departure.isoformat(),
        "departure_quote_volume":str(departure_quote),
        "departure_taker_buy_quote_volume":str(bars[ix][1][1]),
        "departure_trades":bars[ix][2],
        "departure_taker_buy_quote_share":round(departure_share,8),
        "prior_20_quote_weighted_taker_buy_share":(
            round(baseline_share,8) if baseline_share is not None else None),
        "base_quote_weighted_taker_buy_share":(
            round(base_share,8) if base_share is not None else None),
        "departure_minus_prior20_taker_share":(
            round(departure_share-baseline_share,8) if baseline_share is not None else None),
        "departure_vs_prior20_mean_quote_volume":(
            round(float(departure_quote/(quote_20/20)),6) if quote_20>0 else None),
        "departure_taker_buy_share_above_half":departure_share>0.5,
        "base_closed_candles":len(base_candles),
        "prior_reference_closed_candles":20,
        "flow_proxy_status":"PUBLIC_SPOT_CANDLE_AGGRESSOR_BUY_VOLUME_PROXY_ONLY",
        "demand_zone_certified":False,
        "proves_liquidity_absorption":False,
        "trade_ready_action":"NONE",
    }



def load_verified_r9_receipt(
    index_path, *, original_r7_rows, original_r8_rows,
    original_r7_sha256, original_r8_sha256, original_r8_freeze_sha256,
):
    """Validate R9 replay against frozen original R7 and R8 exact IDs/cutoffs.

    Never treat an original WAIT status as a true negative or invent an Entry/SL
    for non-READY rows. Receipt SHA protects the data, exact previous IDs protect
    the *meaning* of the observations.
    """
    from pathlib import Path
    p=Path(index_path)
    index=json.loads(p.read_text())
    if index.get("model")!=MODEL or index.get("observation_count")!=62 or (
        index.get("original_ready_count")!=34 or index.get("original_wait_count")!=14
        or index.get("wait_cutoff_count")!=2 or
        index.get("verified_source_request_count")!=54
        or index.get("no_trade_outcomes_read") is not True
        or index.get("not_matched_independent_holdout") is not True
        or index.get("not_certified_demand") is not True
        or index.get("no_production_mutations") is not True
    ):
        raise ValueError("R9_AUDIT_CONTRACT_INVALID")
    if (
        index["source_R7_index_sha256"]!=original_r7_sha256 or
        index["source_R8_index_sha256"]!=original_r8_sha256 or
        index["source_R8_frozen_identity_sha256"]!=original_r8_freeze_sha256
    ):
        raise ValueError("R9_ORIGINAL_FROZEN_SOURCE_DRIFT")
    meta=index.get("part_files")
    if not isinstance(meta,list) or len(meta)!=2:
        raise ValueError("R9_EXPECT_TWO_HASH_PARTS")
    rows=[]; filenames=set()
    for ix,part in enumerate(meta,1):
        filename=part.get("file")
        if not isinstance(filename,str) or filename in filenames or Path(filename).name!=filename:
            raise ValueError("R9_UNSAFE_SOURCE_PART")
        filenames.add(filename)
        raw=(p.parent/filename).read_bytes()
        if sha256(raw).hexdigest()!=part["sha256"]:
            raise ValueError("R9_PART_SHA_MISMATCH")
        data=json.loads(raw)
        if (data.get("model")!=MODEL or data.get("part_index")!=ix or
            part.get("row_count")!=31 or len(data.get("rows",[]))!=31):
            raise ValueError("R9_PART_ORDER_OR_SIZE_CHANGED")
        rows+=data["rows"]
    r7={x["signal_id"]:x for x in original_r7_rows}
    r8={(x["generation_id"],x["opportunity_id"]):x for x in original_r8_rows}
    if len(r7)!=34 or len(r8)!=14 or len(rows)!=62:
        raise ValueError("R9_ORIGINAL_COHORT_CHANGED")
    keys=set()
    for x in rows:
        key=(x["cohort"],x["id"],x["clock_kind"])
        if key in keys:raise ValueError("R9_DUPLICATE_OBSERVATION")
        keys.add(key)
        if x["cohort"]=="ORIGINAL_READY_34":
            original=r7.get(x["id"])
            if (original is None or x["clock_kind"]!="ORIGINAL_READY" or
                any(x.get(k)!=original.get(k) for k in (
                    "symbol","generation_id","opportunity_id")) or
                _utc(x["cutoff"])!=_utc(original["ready_at"]) or
                x["original_state"]!="CANONICAL_READY"):
                raise ValueError("R9_READY_SOURCE_IDENTITY_CHANGED")
            origin=original["profiles"]["HYPOTHESIS_MID_UNCALIBRATED"]
            expected_c=origin.get("base")
            expected_tf=origin.get("candidate_tf")
            src=original["source"]
        elif x["cohort"]=="ORIGINAL_FAST_WAIT_14":
            gen,opp=x["generation_id"],x["opportunity_id"]
            original=r8.get((gen,opp))
            if (not original or x["id"]!=gen+"_"+opp or
                x["symbol"]!=original["symbol"] or
                x["original_state"]!=original["qualification_status"] or
                x["clock_kind"] not in ("SOURCE_FROZEN_EVIDENCE","WAIT_DECISION")):
                raise ValueError("R9_WAIT_SOURCE_IDENTITY_CHANGED")
            view=original["views"][x["clock_kind"]]
            if _utc(x["cutoff"])!=_utc(view["t0"]):
                raise ValueError("R9_WAIT_SOURCE_CUTOFF_CHANGED")
            origin=view["profiles"]["HYPOTHESIS_MID_UNCALIBRATED"]
            expected_c=origin.get("selected_base")
            expected_tf=origin.get("candidate_tf")
            src=view["source"]
        else:
            raise ValueError("R9_UNAUTHORIZED_COHORT")
        expected_departure=expected_c.get("departure_closed_at") if expected_c else None
        evidence=x.get("evidence")
        if evidence:
            if (x.get("status")!="TAKER_SHARE_OBSERVED" or
                not expected_departure or
                evidence.get("model")!=MODEL or
                evidence.get("demand_zone_certified") is not False or
                evidence.get("proves_liquidity_absorption") is not False or
                evidence.get("trade_ready_action")!="NONE" or
                evidence["source_tf"]!=expected_tf or
                evidence["raw_source_sha256"]!=src[expected_tf]["raw_public_response_sha256"] or
                _utc(evidence["departure_closed_at"])!=_utc(expected_departure) or
                _utc(evidence["cutoff"])!=_utc(x["cutoff"]) or
                evidence["prior_reference_closed_candles"]!=20 or
                not 0<=evidence["departure_taker_buy_quote_share"]<=1 or
                evidence["departure_taker_buy_share_above_half"]!=(
                    evidence["departure_taker_buy_quote_share"]>0.5
                )):
                raise ValueError("R9_TAKER_FLOW_EVIDENCE_CONTRACT_CHANGED")
        else:
            if expected_departure or x.get("status") not in (
                "BASE_ONLY_NO_DEPARTURE","NO_BASE_CANDIDATE"):
                raise ValueError("R9_MISSING_KNOWN_DEPARTURE_SOURCE")
    if len(keys)!=62:
        raise ValueError("R9_INCOMPLETE_SOURCE_COHORT")
    return {**index,"rows":rows}
