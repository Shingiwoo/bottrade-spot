"""Immutable as-of FAST target/room comparator: research only, never a READY owner."""
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Mapping

MODEL = "BS_FAST_TARGET_ROOM_RECONCILIATION_R0"

def _when(value):
    try:
        t = datetime.fromisoformat(str(value).replace("Z","+00:00"))
    except (TypeError, ValueError) as e:
        raise ValueError("INVALID_SOURCE_TIME") from e
    if t.utcoffset() is None:
        raise ValueError("TIMEZONE_REQUIRED")
    return t.astimezone(timezone.utc)

def _num(value):
    if isinstance(value, bool):
        raise ValueError("INVALID_PRICE")
    try:
        x = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as e:
        raise ValueError("INVALID_PRICE") from e
    if not x.is_finite() or x <= 0:
        raise ValueError("INVALID_PRICE")
    return x

def _pct(n, d):
    return round(float(n/d*100), 6)

def evaluate(snapshot: Mapping) -> dict:
    keys = ("symbol", "signal_id", "opportunity_id", "generation_id", "plan_hash")
    if any(not isinstance(snapshot.get(k), str) or not snapshot[k] for k in keys):
        raise ValueError("EXACT_IDENTITY_REQUIRED")
    if snapshot.get("lane") not in ("FAST", "MEDIUM", "SWING"):
        raise ValueError("LANE_REQUIRED")
    decision_time = _when(snapshot.get("ready_at"))
    if _when(snapshot.get("quote_at")) > decision_time:
        raise ValueError("FUTURE_QUOTE")
    entry, ask, sl, tp1 = (_num(snapshot.get(k)) for k in
        ("entry_reference", "ask_price", "structural_stop", "canonical_tp1"))
    if not sl < entry < tp1:
        raise ValueError("ORIGINAL_PLAN_GEOMETRY_INVALID")
    result = {
        "model": MODEL, "authority": "RESEARCH_ONLY",
        "ready_mutation": False, "target_mutation": False, "stop_mutation": False,
        "paper_mutation": False, "uses_future_outcome": False,
        "signal_id": snapshot["signal_id"],
        "generation_id": snapshot["generation_id"],
        "plan_hash": snapshot["plan_hash"], "symbol": snapshot["symbol"],
        "lane": snapshot["lane"],
        "tp1_source": snapshot.get("tp1_source"),
        "is_legacy_4pct_target_formula": (
            snapshot.get("tp1_source") == "MAX_4PCT_OR_2R_THEN_TICK_CEIL"),
        "entry_reference": float(entry), "ask_at_ready": float(ask),
        "sl_original": float(sl), "tp1_original": float(tp1),
        "ask_premium_to_reference_pct": _pct(ask-entry, entry),
        "known_resistance": None,
        "barrier_evidence": "MISSING", "tp1_beyond_first_barrier": None,
        "flags": [], "decision": "OBSERVE_NO_READY_OR_TARGET_OVERRIDE",
    }
    if ask > entry:
        result["flags"].append("QUOTE_ABOVE_ENTRY_REFERENCE")
    s = snapshot.get("structure") or {}
    if isinstance(s, Mapping) and s.get("high_15m") == "LH" and (
        s.get("high_5m"), s.get("low_5m")) == ("HH", "HL"):
        result["flags"].append("15M_LH_WITH_5M_HH_HL")
    zone = snapshot.get("nearest_resistance")
    if zone is None:
        result["flags"].append("MISSING_ZONE_IS_UNKNOWN_NOT_CLEAR")
        return result
    if not isinstance(zone, Mapping) or zone.get("state") != "ACTIVE" or zone.get("direction") != "RESISTANCE":
        raise ValueError("ZONE_ROLE_INVALID")
    if zone.get("timeframe") not in ("1m","5m","15m","1h","4h","1d","1w"):
        raise ValueError("ZONE_TF_INVALID")
    if _when(zone.get("available_at")) > decision_time:
        raise ValueError("FUTURE_RESISTANCE")
    low, high = _num(zone.get("bottom")), _num(zone.get("top"))
    if low > high:
        raise ValueError("ZONE_INVERTED")
    result["barrier_evidence"] = "VALID_ASOF"
    result["known_resistance"] = {
        "bottom": float(low), "top": float(high),
        "timeframe": zone["timeframe"],
        "room_entry_to_lower_pct": _pct(low-entry, entry),
        "room_ask_to_lower_pct": _pct(low-ask, ask),
        "room_ask_to_upper_pct": _pct(high-ask, ask),
        "rr_reference_to_lower": round(float((low-entry)/(entry-sl)),6),
    }
    result["tp1_beyond_first_barrier"] = tp1 > low
    if tp1 > low:
        result["flags"].append("ORIGINAL_TP1_ABOVE_NEAREST_ZONE_BOTTOM")
    if ask >= low:
        result["flags"].append("ASK_ALREADY_AT_OR_IN_FIRST_RESISTANCE")
    return result
