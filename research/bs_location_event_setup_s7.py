from __future__ import annotations

"""S7 observational location/event/setup evidence on existing BS research path.

No canonical READY, no automatic stop/target and no new trading method.
All events are bound to CLOSED 15m or 5m bar as-of an explicit UTC cutoff.
"""

from math import isfinite
from typing import Any, Mapping

import pandas as pd

MODEL = "BS_LOCATION_EVENT_S7_RESEARCH_V1"
SAFETY = {
    "authority": "RESEARCH_ONLY",
    "ready_mutation": False, "paper_mutation": False,
    "telegram_mutation": False, "be_mutation": False,
    "live_order_change": False, "stop_widening": False,
    "new_setup_owner": False, "selection_uses_outcome": False,
}
EVENT_TYPES = {
    "TOUCH", "SUPPORT_HOLD", "SUPPORT_BREAK", "RESISTANCE_BREAK",
    "BOS", "CHOCH", "RECLAIM", "RETEST_HOLD", "RETEST_FAIL",
    "FAILED_RECLAIM", "BREAKDOWN", "SWEEP_REJECTION",
}
BEARISH_FAILURES = {"SUPPORT_BREAK", "RETEST_FAIL", "FAILED_RECLAIM", "BREAKDOWN"}
BULLISH_REACTION = {"SUPPORT_HOLD", "RECLAIM"}


def _t(value: Any) -> pd.Timestamp:
    try:
        ts = pd.Timestamp(value)
    except (TypeError, ValueError) as exc:
        raise ValueError("INVALID_SOURCE_TIMESTAMP") from exc
    if pd.isna(ts) or ts.tzinfo is None:
        raise ValueError("AWARE_UTC_TIME_REQUIRED")
    return ts.tz_convert("UTC")


def _price(value: Any) -> float:
    try:
        x = float(value)
    except (ValueError, TypeError) as exc:
        raise ValueError("INVALID_PRICE") from exc
    if not isfinite(x) or x <= 0:
        raise ValueError("INVALID_PRICE")
    return x


def _closed(frame: pd.DataFrame, cutoff: pd.Timestamp, tf: str,
            generation: str) -> pd.DataFrame:
    required = {"open_time", "close_time", "open", "high", "low", "close",
                "generation_id", "source_version"}
    if not isinstance(frame, pd.DataFrame) or not required <= set(frame.columns):
        raise ValueError("CLOSED_CANDLE_SOURCE_CONTRACT_REQUIRED")
    df = frame.copy()
    df["close_time"] = pd.to_datetime(df["close_time"], utc=True, errors="coerce")
    if df["close_time"].isna().any():
        raise ValueError("INVALID_BAR_TIME")
    df = df.loc[df["close_time"] <= cutoff].copy()
    df["open_time"] = pd.to_datetime(df["open_time"], utc=True, errors="coerce")
    for col in ("open", "high", "low", "close"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    if df[list(required)].isna().any().any():
        raise ValueError("INVALID_CLOSED_CANDLE")
    if not df["generation_id"].eq(generation).all():
        raise ValueError("CANDLE_GENERATION_MISMATCH")
    if not df["source_version"].astype(str).str.len().gt(0).all():
        raise ValueError("CANDLE_SOURCE_VERSION_REQUIRED")
    if df["close_time"].duplicated().any() or not df["close_time"].is_monotonic_increasing:
        raise ValueError("DUPLICATE_OR_UNSORTED_CANDLES")
    if (df["open_time"] >= df["close_time"]).any() or (
        df["high"] < df[["open", "close", "low"]].max(axis=1)
    ).any() or (df["low"] > df[["open", "close", "high"]].min(axis=1)).any():
        raise ValueError("INVALID_OHLC_GEOMETRY")
    if "is_closed" in df:
        flags = df["is_closed"].eq(True).tolist()
        first_open = next((i for i, flag in enumerate(flags) if not flag), len(flags))
        if any(flags[first_open:]):
            raise ValueError("INTERIOR_UNCLOSED_CANDLE")
        df = df.iloc[:first_open].copy()
    return df.reset_index(drop=True)


def _source(receipt: Mapping[str, Any], generation: str,
            cutoff: pd.Timestamp, *, label: str) -> pd.Timestamp:
    if receipt.get("generation_id") != generation or not receipt.get("source_version"):
        raise ValueError(label + "_GENERATION_OR_VERSION_MISMATCH")
    at = _t(receipt.get("observed_at"))
    if at > cutoff:
        raise ValueError(label + "_AFTER_CUTOFF")
    return at


def _zone(raw: Any, name: str) -> dict | None:
    if raw is None:
        return None
    if not isinstance(raw, Mapping):
        raise ValueError("BAD_" + name + "_ZONE")
    bottom, top = _price(raw.get("bottom")), _price(raw.get("top"))
    if bottom > top:
        raise ValueError("INVERTED_" + name + "_ZONE")
    return {"bottom": bottom, "top": top,
            "role_reversal": bool(raw.get("role_reversal", False)),
            "maturity_pass": raw.get("maturity_pass") is True,
            "role_reversed_from": raw.get("role_reversed_from"),
            "role_reversal_observed_at": raw.get("role_reversal_observed_at"),
            "role_reversal_source_version": raw.get("role_reversal_source_version"),
            "role_reversal_generation_id": raw.get("role_reversal_generation_id")}


def _match(a: float, b: float, *, tol_pct: float) -> bool:
    return abs(a - b) / b * 100.0 <= tol_pct


def evaluate_location_setup(
    *,
    symbol: str, generation_id: str, lane: str, decision_cutoff: Any,
    bars_15m: pd.DataFrame, bars_5m: pd.DataFrame,
    geometry: Mapping[str, Any],
    bs_atr_zone: Mapping[str, Any],
    event_receipts: list[Mapping[str, Any]],
    parent_thesis: Mapping[str, Any] | None = None,
    reference_snr20: Mapping[str, Any] | None = None,
    tp1_reference: float | None = None,
    reference_tolerance_pct: float = 0.35,
) -> dict[str, Any]:
    if not isinstance(symbol, str) or not symbol.isascii() or not symbol.endswith("USDT"):
        raise ValueError("SPOT_SYMBOL_REQUIRED")
    if not generation_id:
        raise ValueError("GENERATION_REQUIRED")
    if lane not in ("FAST", "MEDIUM", "SWING"):
        raise ValueError("TRADING_LANE_REQUIRED_NOT_MOTION_MODE")
    if not isfinite(reference_tolerance_pct) or not 0 < reference_tolerance_pct <= 1.0:
        raise ValueError("RESEARCH_REFERENCE_TOLERANCE_INVALID")
    cutoff = _t(decision_cutoff)
    f15 = _closed(bars_15m, cutoff, "15m", generation_id)
    f5 = _closed(bars_5m, cutoff, "5m", generation_id)
    if f5.empty:
        raise ValueError("5M_CLOSED_PRICE_UNAVAILABLE")
    price = _price(f5.iloc[-1]["close"])
    # Guard read-model identity, not a second computation of structure.
    if geometry.get("generation_id") != generation_id or geometry.get("authority") != "RESEARCH_ONLY":
        raise ValueError("S6_GEOMETRY_ID_OR_AUTHORITY_MISMATCH")
    if geometry.get("symbol") != symbol or geometry.get("timeframe") != "15m":
        raise ValueError("S6_STRUCTURE_PARENT_TIMEFRAME_MISMATCH")
    if _t(geometry.get("decision_cutoff")) > cutoff:
        raise ValueError("FUTURE_S6_GEOMETRY")
    if geometry.get("model") != "BS_COIN_STRUCTURE_GEOMETRY_S6_V1":
        raise ValueError("S6_MODEL_UNRECOGNIZED")
    primary = geometry.get("primary_regime")
    if primary not in {
        "UNKNOWN", "HORIZONTAL_RANGE", "ASCENDING_CHANNEL", "DESCENDING_CHANNEL",
        "ASCENDING_TREND", "DESCENDING_TREND", "ASCENDING_TRIANGLE",
        "DESCENDING_TRIANGLE", "SYMMETRICAL_COMPRESSION", "EXPANDING_STRUCTURE",
        "TRANSITION",
    }:
        raise ValueError("UNKNOWN_COIN_REGIME")
    _source(bs_atr_zone, generation_id, cutoff, label="BS_ATR_ZONE")
    support = _zone(bs_atr_zone.get("nearest_support"), "SUPPORT")
    resistance = _zone(bs_atr_zone.get("nearest_resistance"), "RESISTANCE")
    if parent_thesis is not None:
        _source(parent_thesis, generation_id, cutoff, label="PARENT_THESIS")
        parent = parent_thesis.get("parent_thesis")
        if parent not in ("INTACT", "INVALIDATED_AS_OF_CLOSED_CHILD", "UNKNOWN"):
            raise ValueError("PARENT_THESIS_STATE_INVALID")
    else:
        parent = "UNKNOWN"

    # A zone role-reversal flag can be updated after the underlying child
    # retest. Verify its *historical observation time* before consuming it.
    reversed_at = None
    if resistance and resistance["role_reversal"]:
        if (resistance["role_reversal_generation_id"] != generation_id or
                not resistance["role_reversal_source_version"] or
                not resistance["role_reversal_observed_at"]):
            # Missing provenance cannot create a retroactive retest.
            pass
        else:
            reversed_at = _t(resistance["role_reversal_observed_at"])
            if reversed_at > cutoff:
                reversed_at = None
    if reference_snr20 is not None:
        if reference_snr20.get("generation_id") != generation_id or (
            _t(reference_snr20.get("observed_at")) > cutoff
        ):
            raise ValueError("REFERENCE_SNR20_PROVENANCE_MISMATCH")
        if reference_snr20.get("authority") != "RESEARCH_ONLY":
            raise ValueError("REFERENCE_SNR20_MUST_BE_NON_AUTHORITATIVE")

    event_list: list[dict] = []
    for raw in event_receipts:
        observed = _t(raw.get("observed_at"))
        if observed > cutoff:
            continue
        source_tf = raw.get("source_tf")
        if source_tf not in ("15m", "5m"):
            raise ValueError("EVENT_SOURCE_TF_REQUIRED_15M_OR_5M")
        if raw.get("generation_id") != generation_id or not raw.get("source_version"):
            raise ValueError("EVENT_GENERATION_OR_VERSION_MISMATCH")
        kind = raw.get("event")
        if kind not in EVENT_TYPES:
            raise ValueError("UNSUPPORTED_EVENT")
        at = _t(raw.get("candle_close_at"))
        if at > observed:
            raise ValueError("EVENT_OBSERVED_BEFORE_CANDLE_CLOSE")
        df = f15 if source_tf == "15m" else f5
        loc = df.index[df["close_time"] == at]
        if len(loc) != 1:
            raise ValueError("EVENT_NOT_BOUND_TO_CLOSED_CANDLE")
        i = int(loc[0])
        b = df.iloc[i]
        level = _price(raw.get("level"))
        close, high, low = float(b["close"]), float(b["high"]), float(b["low"])
        prev_close = float(df.iloc[i-1]["close"]) if i else None
        is_support = support is not None and _match(level, support["top"],
                                                     tol_pct=reference_tolerance_pct)
        is_resistance = resistance is not None and _match(level, resistance["bottom"],
                                                          tol_pct=reference_tolerance_pct)
        # Exact S/R owner zone level is required; TV script labels do not grant role.
        if kind in {"SUPPORT_HOLD", "TOUCH", "RECLAIM", "SUPPORT_BREAK", "SWEEP_REJECTION"}:
            if not is_support:
                raise ValueError("EVENT_LEVEL_NOT_ACTIVE_SUPPORT")
        if kind in {"RESISTANCE_BREAK", "BOS", "CHOCH"}:
            if not is_resistance:
                raise ValueError("EVENT_LEVEL_NOT_ACTIVE_RESISTANCE")
        if kind in {"RETEST_HOLD", "RETEST_FAIL", "FAILED_RECLAIM"} and not (
            is_support or is_resistance
        ):
            raise ValueError("EVENT_LEVEL_NOT_ACTIVE_ZONE")
        valid = False
        if kind == "TOUCH":
            valid = low <= level <= high
        elif kind in {"SUPPORT_HOLD", "SWEEP_REJECTION", "RETEST_HOLD"}:
            valid = low <= level <= high and close >= level
        elif kind in {"RECLAIM", "RESISTANCE_BREAK", "BOS", "CHOCH"}:
            valid = prev_close is not None and prev_close <= level and close > level
        elif kind in BEARISH_FAILURES:
            valid = prev_close is not None and prev_close >= level and close < level
        if not valid:
            raise ValueError("EVENT_NOT_SUPPORTED_BY_CLOSED_BAR")
        event_list.append({
            "event": kind, "level": level, "source_tf": source_tf,
            "source_version": raw["source_version"],
            "candle_close_at": at.isoformat(), "observed_at": observed.isoformat(),
            "index": i, "matches_support": is_support,
            "matches_resistance": is_resistance,
        })
    event_list.sort(key=lambda e: (e["observed_at"], e["candle_close_at"]))
    if any(a["observed_at"] > b["observed_at"] for a,b in zip(event_list,event_list[1:])):
        raise ValueError("NONCAUSAL_EVENT_ORDER")
    events = [e["event"] for e in event_list]
    # Zone owner has priority; script S1/R1 labels have no authority.
    if resistance and resistance["bottom"] <= price <= resistance["top"]:
        location = "INSIDE_ACTIVE_RESISTANCE"
    elif support and support["bottom"] <= price <= support["top"]:
        location = "AT_SUPPORT"
    elif resistance and _match(price, resistance["bottom"],
                               tol_pct=reference_tolerance_pct):
        location = "AT_RESISTANCE"
    elif support and _match(price, support["top"],
                            tol_pct=reference_tolerance_pct):
        location = "NEAR_SUPPORT"
    elif resistance and price > resistance["top"]:
        location = "BREAKOUT_ABOVE"
    elif support and price < support["bottom"]:
        location = "BREAKOUT_BELOW"
    else:
        location = "MID_RANGE" if support and resistance else "UNCONFIRMED"

    held = any(e["event"] in BULLISH_REACTION for e in event_list)
    breakout = next((e for e in reversed(event_list)
                     if e["event"] in {"RESISTANCE_BREAK","BOS","CHOCH"}
                     and e["matches_resistance"]), None)
    retest = next((e for e in reversed(event_list) if (
        e["event"] == "RETEST_HOLD" and e["matches_resistance"]
        and breakout and e["observed_at"] > breakout["observed_at"]
        and e["candle_close_at"] > breakout["candle_close_at"]
        and reversed_at is not None
        and _t(breakout["observed_at"]) <= reversed_at <= _t(e["observed_at"])
        and resistance and resistance["role_reversal"]
        and resistance["role_reversed_from"] == "RESISTANCE"
    )), None)
    last_break = max((i for i,e in enumerate(event_list)
                      if e["event"] in BEARISH_FAILURES), default=-1)
    last_positive = max((i for i,e in enumerate(event_list)
                         if e["event"] in BULLISH_REACTION |
                         {"RETEST_HOLD","RESISTANCE_BREAK","BOS","CHOCH"}), default=-1)
    child_failed = last_break > last_positive
    if parent == "INVALIDATED_AS_OF_CLOSED_CHILD":
        status = "PARENT_INVALID_OBSERVATION_ONLY"
        setup = None
    elif child_failed:
        status = "EXECUTION_FAILED_WAIT_REENTRY"
        setup = None
    elif primary in {"DESCENDING_CHANNEL","DESCENDING_TREND","DESCENDING_TRIANGLE"} and not breakout:
        status = "LONG_COUNTERTREND_NOT_AUTHORIZED"
        setup = None
    elif location == "INSIDE_ACTIVE_RESISTANCE":
        status = "REFERENCE_RESISTANCE_OVERLAP_RECHECK"
        setup = None
    elif retest:
        status = "RECHECK_EXISTING_QUALIFICATION_ONLY"
        setup = "BREAKOUT_RETEST"
    elif held and location in {"AT_SUPPORT","NEAR_SUPPORT"}:
        status = "RECHECK_EXISTING_QUALIFICATION_ONLY"
        setup = "SUPPORT_BOUNCE"
    elif breakout and location == "BREAKOUT_ABOVE":
        status = "RECHECK_EXISTING_QUALIFICATION_ONLY"
        setup = "SHALLOW_ACCEPTANCE" if lane == "FAST" else None
    elif location == "AT_SUPPORT" and "TOUCH" in events:
        status = "WAIT_REACTION_RESEARCH_ONLY"
        setup = None
    else:
        status = "WAIT_SOURCE_EVIDENCE_RESEARCH_ONLY"
        setup = None
    # No multi-gate AND: support bounce, breakout and retest are distinct paths.
    # No economic pass is implied; price room and invalidation remain existing owners.
    next_resistance = resistance["bottom"] if resistance and resistance["bottom"] > price else None
    room_pct = ((next_resistance / price - 1)*100) if next_resistance else None
    tp1 = _price(tp1_reference) if tp1_reference is not None else None
    barrier = "UNKNOWN_NO_ACTIVE_RESISTANCE" if next_resistance is None else (
        "TP1_BEYOND_NEAREST_RESISTANCE_NEEDS_ACCEPTANCE_EVIDENCE"
        if tp1 is not None and tp1 > next_resistance else
        "TP1_AT_OR_WITHIN_NEAREST_RESISTANCE" if tp1 is not None
        else "TP1_NOT_SUPPLIED"
    )
    return {
        "model": MODEL, "authority": "RESEARCH_ONLY", "safety": dict(SAFETY),
        "symbol": symbol, "lane": lane, "generation_id": generation_id,
        "decision_cutoff": cutoff.isoformat(),
        "price_source_tf": "5m", "price_closed_at": f5.iloc[-1]["close_time"].isoformat(),
        "price_at_t0": price,
        "structure_regime": primary, "global_macro_evaluated": False,
        "parent_thesis": parent, "location": location,
        "active_support": support, "active_resistance": resistance,
        "reference_snr20": ("REFERENCE_ONLY" if reference_snr20 else "UNAVAILABLE"),
        "role_reversal_verified_asof_t0": reversed_at is not None,
        "causal_events": event_list, "latest_child_failed": child_failed,
        "setup_family_observed": setup,
        "research_status": status,
        "room_to_active_resistance_pct": room_pct,
        "barrier_observation": barrier,
        "required_existing_owner_checks": [
            "GLOBAL_BTC_USDTD_MACRO","EXISTING_QUALIFICATION","FLOW_AND_LIQUIDITY",
            "PARENT_AND_CHILD_STRUCTURE","STOP_SCOPE_AND_BUFFER","TARGETS_COST_RR",
            "RS_AND_ANTI_CHASE","CANONICAL_READY_OWNER",
        ],
        "stop_or_tp_mutation": False,
        "parity_status": "S7_SYNTHETIC_ONLY_UNVERIFIED_ON_MARKET",
    }
