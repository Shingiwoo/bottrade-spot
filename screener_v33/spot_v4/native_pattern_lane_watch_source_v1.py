"""Existing Unified BS Opportunity owner: 14-pattern / 3-lane WATCH evidence.

This builds an independent observational packet from ALREADY FETCHED native
1h/4h/1d and optionally fresh 15m closed market facts. It does not score,
qualify, mutate Stage/READY or route orders. Records are episode/current-
context bound, can be appended only by the existing Stage owner under its lock.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import re
from typing import Any, Mapping

from screener_v33.spot_v4.lane_parent_thesis_lifecycle_v1 import (
    build_lane_pattern_confluence_watch_v1,
)

MODEL = "SPOT_V4_NATIVE_PATTERN_LANE_WATCH_SOURCE_V1"
SCHEMA_VERSION = "1.1.0"


def _ts(value: Any) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return parsed.astimezone(timezone.utc) if parsed.tzinfo else None
    except (ValueError, TypeError):
        return None


def _hash(payload: Mapping[str, Any]) -> str:
    return hashlib.sha256(json.dumps(dict(payload), sort_keys=True,
        separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def _verified_source_geometry_reason(
    item: Mapping[str, Any] | Any, closed_bar_cutoff: Any,
) -> str | None:
    """Project a bounded original SMC causal reason, never infer WHY/BUY.

    An unverified/future individual pattern cannot contribute a diagnostic
    even if the surrounding native timeframe itself was accepted. Legacy
    items without a detector reason are explicitly UNKNOWN (None).
    """
    if not isinstance(item, Mapping) or item.get("causal_boundary_verified") is not True:
        return None
    source_time = _ts(item.get("source_close_time"))
    cutoff_time = _ts(closed_bar_cutoff)
    if not source_time or not cutoff_time or source_time > cutoff_time:
        return None
    reason = item.get("status_reason")
    if (isinstance(reason, str)
        and re.fullmatch(r"[A-Z][A-Z0-9_]{1,95}", reason)):
        return reason
    return None


def build_native_pattern_lane_watch_source_v1(
    *, opportunity: Mapping[str, Any], market_context: Mapping[str, Any],
    phase3: Mapping[str, Any], generation: Mapping[str, Any],
    native_htf: Mapping[str, Any], fast_15m: Mapping[str, Any] | None,
    evaluated_at: Any,
) -> dict[str, Any]:
    oid=opportunity.get("opportunity_id")
    symbol=opportunity.get("symbol")
    episode=opportunity.get("episode_index")
    mcid=market_context.get("market_context_id")
    asof=market_context.get("market_data_as_of")
    now=_ts(evaluated_at)
    source_at=_ts(asof)
    child=generation.get("generation")
    gid=child.get("generation_id") if isinstance(child,Mapping) else None
    base={
        "model":MODEL,"schema_version":SCHEMA_VERSION,
        "status":"WAIT_CAUSAL_NATIVE_OR_CURRENT_GENERATION",
        "opportunity_id":oid,"symbol":symbol,
        "episode_index":episode,"market_context_id":mcid,
        "generation_id":gid,"market_data_as_of":source_at.isoformat() if source_at else None,
        "evaluated_at":now.isoformat() if now else None,
        "native_status":None,"fast_15m_status":None,
        "native_closed_bar_cutoffs":{},"pattern_timeframes":{},"lanes":{},
        "decision_authority":"NONE","execution_effect":"NONE",
        "ready_mutation":False,"paper_mutation":False,"telegram_mutation":False,
        "be_mutation":False,"live_order_change":False,
        "canonical_ready_authorized":False,"stage_carryover_authorized":False,
        "historical_stage_promoted":False,"single_canonical_owner_preserved":True,
    }
    def denied(reason: str):
        base["reason"]=reason
        base["receipt_id"]=_hash(base)
        return base
    if (not isinstance(oid,str) or not oid.startswith("UO-")
        or not isinstance(symbol,str) or not symbol.endswith("USDT")
        or not isinstance(mcid,str) or not mcid.startswith("MC-")
        or type(episode) is not int or episode<1 or
        source_at is None or now is None or
        not source_at <= now or (now-source_at).total_seconds()>900):
        return denied("IDENTITY_OR_TIME_INVALID")
    if (any(row.get("opportunity_id")!=oid or row.get("symbol")!=symbol
            or row.get("market_context_id")!=mcid
            for row in (market_context,phase3,generation))
        or generation.get("model")!="SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1"
        or phase3.get("model")!="SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1"
        or market_context.get("model")!="SPOT_V4_UNIFIED_MARKET_CONTEXT_V1"
        or _ts(phase3.get("market_data_as_of")) is None
        or not source_at <= _ts(phase3.get("market_data_as_of")) <= now):
        return denied("EXACT_OWNER_LINEAGE_MISMATCH")
    if (generation.get("generation_alive") is not True
        or not isinstance(child,Mapping)
        or child.get("status")!="ACTIVE_RESEARCH"
        or not isinstance(gid,str) or not gid.startswith("UG-")):
        return denied("CURRENT_GENERATION_MISSING")
    if (native_htf.get("symbol")!=symbol
        or _ts(native_htf.get("market_data_as_of"))!=source_at
        or native_htf.get("model")!="SPOT_V4_NATIVE_HTF_STRUCTURE_V1"
        or native_htf.get("status")!="PASS"
        or native_htf.get("complete") is not True
        or native_htf.get("causal_boundary_verified") is not True
        or native_htf.get("decision_authority")!="NONE"
        or native_htf.get("ready_mutation") is not False):
        return denied("NATIVE_HTF_CAUSAL_SOURCE_NOT_COMPLETE")
    base["native_status"]="PASS_NATIVE_CLOSED_HTF_OBSERVATION"
    base["native_closed_bar_cutoffs"]=dict(native_htf.get("closed_bar_cutoffs") or {})
    if fast_15m is not None:
        base["fast_15m_status"]=fast_15m.get("status")
    watch=build_lane_pattern_confluence_watch_v1(
        native_htf=native_htf,
        opportunity_id=oid,market_context_id=mcid,episode_index=episode,
        symbol=symbol,market_data_as_of=source_at,evaluated_at=now,
        generation_id=gid,fast_15m=fast_15m)
    if (watch.get("status") not in (
        "PARTIAL_LANE_PATTERN_WATCH_ONLY","PASS_ALL_LANES_WATCH_ONLY")
        or set(watch.get("lanes") or {})!={"FAST","MEDIUM","SWING"}
        or any(watch.get(k) is not False for k in (
            "ready_mutation","paper_mutation","be_mutation","live_order_change"))
        or watch.get("decision_authority")!="NONE"):
        return denied("THREE_LANE_SOURCE_UNATTESTED")
    base["status"]="PASS_NATIVE_PATTERN_LANE_WATCH_ONLY"
    base["lanes"]=watch["lanes"]
    base["lane_watch_status"]=watch["status"]
    # Only project per-timeframe pattern facts the existing lane validator
    # accepted. Do not leak invalid/future candle labels through a PARTIAL
    # watch packet: such timeframes are missing, not current evidence.
    verified_timeframes={
        tf for lane in watch["lanes"].values()
        for tf,summary in lane["confirmation_by_timeframe"].items()
        if summary.get("source_status")=="CAUSALLY_VERIFIED"
    }
    base["source_packet_sha256"]={
        "opportunity":_hash(opportunity),"market_context":_hash(market_context),
        "phase3":_hash(phase3),"generation":_hash(generation),
        "native_htf":_hash(native_htf),
    }
    if fast_15m is not None:
        base["source_packet_sha256"]["fast_15m"]=_hash(fast_15m)
    base["pattern_timeframes"]={
        tf:{"closed_bar_cutoff":packet.get("closed_bar_cutoff"),
            "patterns":{label:{
                "pattern_status":item.get("pattern_status"),
                "status_reason":_verified_source_geometry_reason(item, packet.get("closed_bar_cutoff")),
                "direction":item.get("direction"),
                "source_close_time":item.get("source_close_time"),
                "confirmation_close_time":item.get("confirmation_close_time"),
            } for label,item in (packet.get("pattern_evidence") or {}).items()}}
        for tf,packet in native_htf["timeframes"].items()
        if tf in verified_timeframes
    }
    if ("15m" in verified_timeframes and fast_15m is not None
        and fast_15m.get("status")=="PASS_FAST_15M_WATCH_ONLY"):
        packet=fast_15m["snapshot"]
        base["pattern_timeframes"]["15m"]={
            "closed_bar_cutoff":packet.get("closed_bar_cutoff"),
            "patterns":{label:{
                "pattern_status":item.get("pattern_status"),
                "status_reason":_verified_source_geometry_reason(item, packet.get("closed_bar_cutoff")),
                "direction":item.get("direction"),
                "source_close_time":item.get("source_close_time"),
                "confirmation_close_time":item.get("confirmation_close_time"),
            } for label,item in (packet.get("pattern_evidence") or {}).items()}}
    base["receipt_id"]=_hash(base)
    return base
