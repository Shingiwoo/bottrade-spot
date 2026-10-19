from __future__ import annotations

"""R1: real Binance Spot as-of replay of the S3->S6->S7 research chain.

This is a diagnostic on immutable READY and CLOSED bars. No trading decisions,
no learning from future outcomes; original BS ATR-zone is read-only.
"""

from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
from typing import Any, Mapping, Sequence
import json

import pandas as pd

from research.tv_hhll_5x5_pine_state_comparator_v2 import compare_hhll
from research.bs_coin_structure_regime_s6 import ResearchGeometryProfile, classify_coin_structure
from research.bs_location_event_setup_s7 import evaluate_location_setup

MODEL = "BS_STRUCTURE_T0_REAL_MARKET_REPLAY_R1"
SAFETY = {
    "ready_mutation": False, "paper_mutation": False, "telegram_mutation": False,
    "be_mutation": False, "live_order_change": False,
    "stop_widening": False, "entry_requalification": False,
    "outcome_access": False, "calibration_from_outcome": False,
}
# Three descriptive sensitivity profiles, not trained thresholds or production defaults.
PROFILES = (
    ResearchGeometryProfile("EXPERIMENTAL_R1_TIGHT_NOT_CALIBRATED", 3, .02, .02, .5, .5, 1, 5),
    ResearchGeometryProfile("EXPERIMENTAL_R1_MID_NOT_CALIBRATED", 3, .03, .04, .8, .4, 1, 5),
    ResearchGeometryProfile("EXPERIMENTAL_R1_WIDE_NOT_CALIBRATED", 3, .04, .06, 1.2, .25, 1, 5),
)


def _ts(raw: str) -> pd.Timestamp:
    ts = pd.Timestamp(raw)
    if pd.isna(ts) or ts.tzinfo is None:
        raise ValueError("AWARE_CUTOFF_REQUIRED")
    return ts.tz_convert("UTC")


def asof_frame(
    raw: Sequence[Sequence[Any]], *, timeframe: str, decision_cutoff: str,
    generation_id: str,
) -> pd.DataFrame:
    if timeframe not in {"15m", "5m"}:
        raise ValueError("FAST_STRUCTURE_15M_5M_ONLY")
    step = 900_000 if timeframe == "15m" else 300_000
    ready = _ts(decision_cutoff)
    records = []
    for b in raw:
        if not isinstance(b, (list,tuple)) or len(b) < 7:
            raise ValueError("BINANCE_SPOT_KLINE_TUPLE_REQUIRED")
        opent, closet = int(b[0]), int(b[6])
        if closet != opent+step-1:
            raise ValueError("BINANCE_STANDARD_KLINE_CLOCK_REQUIRED")
        if pd.to_datetime(closet,unit="ms",utc=True) > ready:
            continue
        records.append({
            "open_time": pd.to_datetime(opent,unit="ms",utc=True),
            "close_time": pd.to_datetime(closet,unit="ms",utc=True),
            "open": float(b[1]), "high": float(b[2]),
            "low": float(b[3]), "close": float(b[4]),
            "generation_id": generation_id,
            "source_version": "BINANCE_SPOT_PUBLIC_ASOF_20261019",
            "is_closed": True,
        })
    if len(records) < 65:
        raise ValueError("MINIMUM_HISTORICAL_CLOSED_BARS_UNAVAILABLE")
    frame = pd.DataFrame.from_records(records)
    if not frame["open_time"].is_monotonic_increasing or frame["open_time"].duplicated().any():
        raise ValueError("SORTED_UNIQUE_SPOT_KLINES_REQUIRED")
    if frame["open_time"].diff().iloc[1:].dt.total_seconds().ne(step / 1000).any():
        raise ValueError("KLINE_GAP_REQUIRES_FAIL_CLOSED")
    if (frame["high"] < frame[["open","close","low"]].max(axis=1)).any() or (
        frame["low"] > frame[["open","close","high"]].min(axis=1)
    ).any():
        raise ValueError("INVALID_SPOT_CLOSED_OHLC")
    return frame


def original_zone_receipt(record: Mapping[str,Any]) -> tuple[dict | None,str]:
    p=record["plan"]
    source=p.get("qualification",{}).get("active_resistance_gate",{})
    if not isinstance(source, Mapping) or not source.get("market_data_as_of") or not source.get("policy"):
        return None, "NO_ORIGINAL_BS_ACTIVE_ZONE_RECEIPT"
    cutoff=_ts(record["ready_at"])
    if _ts(source["market_data_as_of"]) > cutoff:
        return None, "ORIGINAL_ZONE_OBSERVED_AFTER_READY"
    zones={}
    for key,field in (("accepted_support","nearest_support"),("nearest_resistance","nearest_resistance")):
        val=source.get(key)
        if not isinstance(val,Mapping) or val.get("bottom") is None or val.get("top") is None:
            continue
        # Fail closed if origin/available or source evidence happened after READY.
        for stamp in ("available_at","origin_at"):
            if val.get(stamp) and _ts(val[stamp])>cutoff:
                return None,"BS_ZONE_SOURCE_FUTURE_AT_READY"
        if val.get("state") not in (None,"ACTIVE"):
            continue
        zones[field]=dict(val)
    if not zones:
        return None,"NO_BOUNDED_ORIGINAL_BS_ACTIVE_ZONES"
    return {
        "generation_id":record["generation_id"],
        "source_version":source["policy"],
        "observed_at":source["market_data_as_of"],
        **zones,
    }, "ORIGINAL_BS_ACTIVE_ZONE_CAUSAL_ASOF"


def replay_ready_at_t0(
    record: Mapping[str,Any], raw15: Sequence[Sequence[Any]], raw5: Sequence[Sequence[Any]],
) -> dict[str, Any]:
    # No S8/S9 price outcome or first-hit receipt accepted in this API.
    expected=("symbol","signal_id","generation_id","opportunity_id","ready_at","plan_hash","plan")
    if any(not record.get(k) for k in expected):
        raise ValueError("EXACT_ORIGINAL_READY_IDENTITY_REQUIRED")
    plan=record["plan"]
    if record.get("immutable") is not True or record.get("canonical_ready") is not True or (
        record.get("plan_status")!="CANONICAL_READY"
    ):
        raise ValueError("IMMUTABLE_ORIGINAL_READY_ONLY")
    if any(plan.get(k)!=record[k] for k in ("signal_id","generation_id","opportunity_id")):
        raise ValueError("ORIGINAL_READY_PLAN_LINK_BROKEN")
    if record.get("lane")!="FAST":
        raise ValueError("FAST_LANE_ONLY")
    generation=record["generation_id"]
    cutoff=record["ready_at"]
    frame15=asof_frame(raw15,timeframe="15m",decision_cutoff=cutoff,generation_id=generation)
    frame5=asof_frame(raw5,timeframe="5m",decision_cutoff=cutoff,generation_id=generation)
    hhll=compare_hhll(frame15, decision_cutoff=cutoff)
    receipts=[{
        "kind":p["kind"], "price":p["price"], "pivot_time":p["pivot_time"],
        "available_at":p["available_at"], "generation_id":generation,
        "source_tf":"15m", "source_version":"BS_HHLL_S3_UNVERIFIED_TV_PINE_PARITY",
        "right_bars":5,"confirmation":"CONFIRMED_5X5",
    } for p in hhll["points"]]
    outputs={}
    for profile in PROFILES:
        measured=classify_coin_structure(
            symbol=record["symbol"],timeframe="15m",generation_id=generation,
            decision_cutoff=cutoff,closed_bars=frame15,
            confirmed_anchors=receipts,profile=profile,
            event_receipts=[],global_market_regime_ref=plan.get("market_context",{}).get("macro_regime"),
        )
        g=measured["geometry"]
        outputs[profile.profile_id]={
            "regime":measured["primary_regime"],
            "confidence":measured["confidence"],
            "upper_touches":measured["evidence"]["upper_touch_count"],
            "lower_touches":measured["evidence"]["lower_touch_count"],
            "geometry_valid":bool(g and g["residual_fit_valid"] and not g["intersection_or_degenerate"]),
            "width_now_pct":round(g["width_now_pct"],5) if g else None,
            "upper_slope_pct_per_15m_bar":round(g["upper"]["slope_pct_per_bar"],6) if g else None,
            "lower_slope_pct_per_15m_bar":round(g["lower"]["slope_pct_per_bar"],6) if g else None,
            "fit_max_residual_pct":round(max(g["upper"]["max_anchor_residual_pct"],
                                              g["lower"]["max_anchor_residual_pct"]),5) if g else None,
            "upper_confirmed_at":g["upper"]["anchors"][-1]["available_at"] if g else None,
            "lower_confirmed_at":g["lower"]["anchors"][-1]["available_at"] if g else None,
        }
    zone,status=original_zone_receipt(record)
    location=None
    if zone is not None:
        # No fabricated BOS/CHoCH/retest event receipts: S7 must not produce a
        # positive setup without independent closed-event source provenance.
        location=evaluate_location_setup(
            symbol=record["symbol"],generation_id=generation,lane="FAST",
            decision_cutoff=cutoff,bars_15m=frame15,bars_5m=frame5,
            geometry={
                "model":"BS_COIN_STRUCTURE_GEOMETRY_S6_V1",
                "authority":"RESEARCH_ONLY","symbol":record["symbol"],
                "generation_id":generation,"timeframe":"15m",
                "decision_cutoff":cutoff,"primary_regime":outputs[PROFILES[1].profile_id]["regime"]
            },
            bs_atr_zone=zone,event_receipts=[],
            tp1_reference=plan["targets"][0]["price"],
        )
    loc_summary=None if location is None else {
        "state":location["location"],
        "price_at_t0_closed_5m":location["price_at_t0"],
        "original_bs_support_top":location["active_support"]["top"] if location["active_support"] else None,
        "original_bs_resistance_bottom":location["active_resistance"]["bottom"] if location["active_resistance"] else None,
        "resistance_room_pct":location["room_to_active_resistance_pct"],
        "tp1_barrier_diagnostic":location["barrier_observation"],
        "setup_family_observed":location["setup_family_observed"],
        "research_status":location["research_status"],
        "event_receipt_count":len(location["causal_events"]),
        "source_generation":generation,
    }
    return {
        "model":MODEL,"authority":"RESEARCH_ONLY","safety":dict(SAFETY),
        "signal_id":record["signal_id"],"symbol":record["symbol"],
        "generation_id":generation,"opportunity_id":record["opportunity_id"],
        "plan_hash":record["plan_hash"],"ready_at":cutoff,
        "original_entry_mode":plan["entry_plan"].get("execution_mode"),
        "original_macro_label":plan.get("market_context",{}).get("macro_regime"),
        "closed_15m_count":len(frame15),"closed_5m_count":len(frame5),
        "last_15m_closed_at":frame15.iloc[-1]["close_time"].isoformat(),
        "last_5m_closed_at":frame5.iloc[-1]["close_time"].isoformat(),
        "hhll_accepted_points":len(hhll["points"]),
        "hhll_tie_semantics":hhll["tie_handling"],
        "hhll_parity_status":hhll["parity_status"],
        "profiles":outputs,
        "profile_consensus":(len({v["regime"] for v in outputs.values()})==1),
        "bs_active_zone_source_status":status,
        "s7_location":loc_summary,
        "s7_bos_choch_event_status":"NOT_RECONSTRUCTED_NO_CAUSAL_EVENT_RECEIPTS",
        "s4_early_parent_source_status":"NOT_RECONSTRUCTED_NO_CANONICAL_PARENT_EVENT_RECEIPTS",
        "canonical_entry_requalification":"NOT_PERFORMED",
    }



def load_split_receipt(index_path):
    """Verify on-disk SHA-256 for each as-of-only research receipt part."""
    from pathlib import Path
    path=Path(index_path)
    index=json.loads(path.read_text())
    if index.get("model")!=MODEL or index.get("total_rows")!=34:
        raise ValueError("RESEARCH_RECEIPT_INDEX_CONTRACT_REQUIRED")
    rows=[]
    names=set()
    for number,part in enumerate(index.get("part_files",[]),start=1):
        filename=part.get("file")
        if not isinstance(filename,str) or Path(filename).name!=filename or filename in names:
            raise ValueError("BAD_RECEIPT_PART_FILENAME")
        names.add(filename)
        content=(path.parent/filename).read_bytes()
        if sha256(content).hexdigest()!=part.get("sha256"):
            raise ValueError("RECEIPT_PART_DIGEST_MISMATCH")
        part_rows=json.loads(content)
        if part_rows.get("model")!=MODEL or part_rows.get("part_index")!=number:
            raise ValueError("WRONG_RECEIPT_PART_ORDER")
        if len(part_rows.get("rows",[]))!=part.get("row_count"):
            raise ValueError("RECEIPT_PART_COUNT_MISMATCH")
        rows.extend(part_rows["rows"])
    if len(names)!=2 or len(rows)!=34 or len({r["signal_id"] for r in rows})!=34:
        raise ValueError("RECEIPT_COHORT_34_REQUIRED")
    return {**index,"rows":rows}
