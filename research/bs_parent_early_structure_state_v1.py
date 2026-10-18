from __future__ import annotations

"""BS S4 read-only early structure replay. 1H/15M/5M only.

A parent confirmed 5x5 anchor is an INPUT, never reconstructed from an
unclosed parent bar. All provisional observations come from closed child
15m/5m records and causal evidence receipts. No READY/order authority.
"""

from collections.abc import Mapping
from math import isfinite
from typing import Any

import pandas as pd

MODEL = "BS_PARENT_EARLY_STRUCTURE_S4_RESEARCH_V1"
SAFETY = {
    "authority": "RESEARCH_ONLY",
    "ready_mutation": False,
    "paper_mutation": False,
    "telegram_mutation": False,
    "be_mutation": False,
    "live_order_change": False,
    "selection_uses_outcome": False,
}
POSITIVE_EVENTS = {"SUPPORT_HOLD", "RECLAIM", "CHOCH", "BOS", "RETEST_HOLD"}
NEGATIVE_EVENTS = {"SUPPORT_BREAK", "FAILED_RECLAIM", "RETEST_FAIL"}


def _ts(value: Any) -> pd.Timestamp:
    try:
        result = pd.Timestamp(value)
    except (TypeError, ValueError) as exc:
        raise ValueError("INVALID_SOURCE_TIMESTAMP") from exc
    if pd.isna(result) or result.tzinfo is None:
        raise ValueError("UTC_AWARE_TIMESTAMP_REQUIRED")
    return result.tz_convert("UTC")


def _f(value: Any) -> float:
    try:
        result = float(value)
    except (ValueError, TypeError) as exc:
        raise ValueError("INVALID_PRICE") from exc
    if not isfinite(result) or result <= 0:
        raise ValueError("INVALID_PRICE")
    return result


def _closed(frame: pd.DataFrame, cutoff: pd.Timestamp, tf: str) -> pd.DataFrame:
    required = {"open_time", "close_time", "open", "high", "low", "close",
                "generation_id", "source_version"}
    if not isinstance(frame, pd.DataFrame) or not required.issubset(frame.columns):
        raise ValueError("EXPLICIT_OHLC_CLOSE_TIMESTAMPS_REQUIRED")
    data = frame.copy()
    data["close_time"] = pd.to_datetime(data["close_time"], utc=True, errors="coerce")
    if data["close_time"].isna().any():
        raise ValueError("INVALID_CLOSE_TIME")
    data = data.loc[data["close_time"] <= cutoff].copy()
    data["open_time"] = pd.to_datetime(data["open_time"], utc=True, errors="coerce")
    for field in ("open", "high", "low", "close"):
        data[field] = pd.to_numeric(data[field], errors="coerce")
    if data[list(required)].isna().any().any():
        raise ValueError("INVALID_CLOSED_CANDLE")
    if (data["source_version"].astype(str).str.len() == 0).any():
        raise ValueError("CHILD_SOURCE_VERSION_REQUIRED")
    if not data["close_time"].is_monotonic_increasing or data["close_time"].duplicated().any():
        raise ValueError("UNSORTED_OR_DUPLICATE_CLOSED_CANDLE")
    if (data["open_time"] >= data["close_time"]).any():
        raise ValueError("INVALID_BAR_INTERVAL")
    if ((data["high"] < data[["open", "close", "low"]].max(axis=1)) |
        (data["low"] > data[["open", "close", "high"]].min(axis=1))).any():
        raise ValueError("INVALID_OHLC_BOUNDS")
    if "is_closed" in data:
        flags = data["is_closed"].eq(True).tolist()
        first_unclosed = next((i for i, closed in enumerate(flags) if not closed), len(flags))
        if any(flags[first_unclosed:]):
            raise ValueError("INTERIOR_UNCLOSED_BAR")
        data = data.iloc[:first_unclosed].copy()
    # No synthetic calendar alignment is inferred from partial/irregular bars.
    # A missing bar is explicit UNKNOWN, not a manufactured event.
    period = pd.Timedelta("15min" if tf == "15m" else "5min")
    if len(data) > 1 and (data["open_time"].diff().iloc[1:] != period).any():
        raise ValueError("CHILD_GAP_REQUIRES_SEPARATE_PROVENANCE")
    return data.reset_index(drop=True)


def scan_early_structure(
    *,
    symbol: str,
    generation_id: str,
    base: Mapping[str, Any],
    child_15m: pd.DataFrame,
    micro_5m: pd.DataFrame,
    evidence: list[Mapping[str, Any]],
    decision_cutoff: Any,
    parent_confirmation: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Read-only deterministic 1H→15M→5M Early HL/LH state timeline.

    Base must be an independently confirmed 1H parent pivot:
    {"kind":"LOW"|"HIGH", "price", "available_at", "pivot_time",
     "generation_id", "source_tf":"1h", "thesis_invalidation"}.
    Evidence receipts are optional, never inferred from a bullish 5m close.
    """
    if not isinstance(symbol, str) or not symbol.endswith("USDT") or not symbol.isascii():
        raise ValueError("SPOT_CRYPTO_SYMBOL_REQUIRED")
    if not isinstance(generation_id, str) or not generation_id:
        raise ValueError("GENERATION_ID_REQUIRED")
    cutoff = _ts(decision_cutoff)
    if base.get("source_tf") != "1h" or base.get("generation_id") != generation_id:
        raise ValueError("PARENT_SOURCE_OR_GENERATION_MISMATCH")
    if not base.get("source_version"):
        raise ValueError("PARENT_SOURCE_VERSION_REQUIRED")
    if base.get("right_bars") != 5:
        raise ValueError("PARENT_BASE_MUST_BE_CONFIRMED_5X5")
    kind = base.get("kind")
    if kind not in ("LOW", "HIGH"):
        raise ValueError("CONFIRMED_PARENT_PIVOT_KIND_REQUIRED")
    base_price = _f(base.get("price"))
    thesis_level = _f(base.get("thesis_invalidation"))
    base_time = _ts(base.get("available_at"))
    pivot_time = _ts(base.get("pivot_time"))
    if base_time > cutoff or pivot_time >= base_time:
        raise ValueError("UNAVAILABLE_PARENT_CONFIRMATION")
    if pivot_time != pivot_time.floor("h") or (
        base_time < pivot_time + pd.Timedelta("6h") - pd.Timedelta("1ms")
    ):
        raise ValueError("UNPROVEN_PARENT_FIVE_RIGHT_CLOSED_BARS")
    bullish = kind == "LOW"
    if (bullish and thesis_level >= base_price) or (
        not bullish and thesis_level <= base_price
    ):
        raise ValueError("INVALID_THESIS_INVALIDATION_GEOMETRY")

    child = _closed(child_15m, cutoff, "15m")
    micro = _closed(micro_5m, cutoff, "5m")
    if (child["generation_id"] != generation_id).any() or (
        micro["generation_id"] != generation_id
    ).any():
        raise ValueError("CHILD_GENERATION_MISMATCH")
    # A sorted multi-source event log preserves receipt time; no speculative
    # revision of a past snapshot is permitted.
    observations: list[dict[str, Any]] = []
    state = "PARENT_CONFIRMED_BASE"
    parent_thesis = "INTACT"
    extreme: dict[str, Any] | None = None
    swing: dict[str, Any] | None = None
    candidate_version = 0
    failed_version: int | None = None
    provenance_by_tf = {"1h": base["source_version"]}

    def record(next_state: str, t: pd.Timestamp, why: str, source_tf: str,
               *, candle_close_at: pd.Timestamp | None = None,
               pivot_time: pd.Timestamp | None = None,
               source_version: str | None = None,
               **details: Any):
        nonlocal state
        if t > cutoff:
            raise ValueError("EVENT_AFTER_DECISION_CUTOFF")
        state = next_state
        available_at = candle_close_at or t
        original_at = pivot_time or (swing["pivot_time"] if swing is not None
                                     else (extreme["pivot_time"] if extreme is not None
                                           else pivot_time_base))
        observations.append({
            "state": state,
            "observed_at": t.isoformat(),
            "candle_close_at": available_at.isoformat(),
            "available_at": available_at.isoformat(),
            "pivot_time": original_at.isoformat(),
            "source_version": source_version or provenance_by_tf.get(source_tf, "UNKNOWN"),
            "source_tf": source_tf,
            "generation_id": generation_id,
            "candidate_version": candidate_version,
            "reason": why,
            **details,
        })

    pivot_time_base = pivot_time
    record(state, base_time, "EXTERNALLY_CONFIRMED_PARENT_ANCHOR", "1h",
           anchor_price=base_price)
    receipts: dict[pd.Timestamp, list[Mapping[str, Any]]] = {}
    valid_close_set = set(micro["close_time"])
    for row in evidence:
        observed = _ts(row.get("observed_at"))
        if observed > cutoff:  # As-of ignore future receipts, including future bad IDs.
            continue
        if row.get("generation_id") != generation_id:
            raise ValueError("EVENT_GENERATION_MISMATCH")
        if row.get("source_tf") != "5m" or not row.get("source_version"):
            raise ValueError("EVENT_SOURCE_PROVENANCE_REQUIRED")
        event_time = _ts(row.get("candle_close_at"))
        if observed < event_time:
            raise ValueError("EVENT_OBSERVED_BEFORE_CLOSE")
        if event_time not in valid_close_set or event_time <= base_time:
            raise ValueError("EVENT_NOT_BOUND_TO_CLOSED_MICRO_CANDLE")
        if row.get("event") not in POSITIVE_EVENTS | NEGATIVE_EVENTS:
            raise ValueError("UNKNOWN_CAUSAL_EVENT")
        valid_roles = ({"SUPPORT", "RECLAIMED_SUPPORT"} if bullish
                       else {"RESISTANCE", "RECLAIMED_RESISTANCE"})
        if row.get("reference_role") not in valid_roles:
            raise ValueError("EVENT_REFERENCE_ROLE_REQUIRED")
        _f(row.get("level"))
        receipts.setdefault(observed, []).append(row)

    merged: list[tuple[pd.Timestamp, int, str, Any]] = []
    for i, row in child.iterrows():
        t = row["close_time"]
        if t > base_time:
            merged.append((t, 0, "child", row))
    for i, row in micro.iterrows():
        t = row["close_time"]
        if t > base_time:
            merged.append((t, 1, "micro", row))
    for t, events in receipts.items():
        for event in events:
            merged.append((t, 2, "event", event))
    merged.sort(key=lambda item: (item[0], item[1]))

    for time, _, source, row in merged:
        if source in ("child", "micro"):
            provenance_by_tf["15m" if source == "child" else "5m"] = row["source_version"]
        if parent_thesis != "INTACT" and source in ("child", "micro"):
            # Keep only invalid thesis status: subsequent child swings cannot
            # resurrect the parent without an externally confirmed new base.
            continue
        if source == "child":
            # Structural directional extreme uses only CLOSED 15m high/low.
            directional = float(row["high"] if bullish else row["low"])
            counter = float(row["low"] if bullish else row["high"])
            close = float(row["close"])
            if extreme is None:
                if (bullish and directional > base_price) or (
                    not bullish and directional < base_price
                ):
                    extreme = {"price": directional, "at": time, "close": close,
                               "pivot_time": row["open_time"]}
                    candidate_version += 1
                    record("PROVISIONAL_HIGH" if bullish else "PROVISIONAL_LOW",
                           time, "CLOSED_15M_IMPULSE_EXTREME", "15m", extreme_price=directional)
            else:
                exceeded = (directional > extreme["price"] if bullish
                            else directional < extreme["price"])
                if exceeded:
                    if swing is not None:
                        record("REVISED_BY_EXTENSION", time, "NEW_PARENT_DIRECTION_EXTREME",
                               "15m", replaced_candidate_price=swing["price"])
                    extreme = {"price": directional, "at": time, "close": close,
                               "pivot_time": row["open_time"]}
                    swing = None
                    candidate_version += 1
                    record("PROVISIONAL_HIGH" if bullish else "PROVISIONAL_LOW",
                           time, "IMPULSE_EXTREME_REPLACED", "15m", extreme_price=directional)
                else:
                    correction = (close < extreme["close"] and counter < extreme["price"]
                                  if bullish else
                                  close > extreme["close"] and counter > extreme["price"])
                    if correction and swing is None:
                        swing = {"price": counter, "at": time, "supported": False,
                             "pivot_time": row["open_time"]}
                        record("CORRECTION_DEVELOPING", time, "CLOSED_15M_PARENT_CORRECTION",
                               "15m", candidate_price=counter)
                    elif swing is not None:
                        further = counter < swing["price"] if bullish else counter > swing["price"]
                        if further:
                            if swing["supported"]:
                                record("EARLY_FAILED", time, "CANDIDATE_EXTENDED_AFTER_SUPPORT",
                                       "15m", invalidated_price=swing["price"])
                            swing = {"price": counter, "at": time, "supported": False,
                             "pivot_time": row["open_time"]}
                            candidate_version += 1
                            record("CORRECTION_DEVELOPING", time, "REVISED_CORRECTION_EXTREME",
                                   "15m", candidate_price=counter)
        elif source == "micro":
            if swing is not None:
                counter = float(row["low"] if bullish else row["high"])
                if (counter < swing["price"] if bullish else counter > swing["price"]):
                    if swing["supported"]:
                        record("EARLY_FAILED", time, "MICRO_CANDIDATE_BREACH", "5m",
                               invalidated_price=swing["price"])
                    swing = {"price": counter, "at": time, "supported": False,
                             "pivot_time": row["open_time"]}
                    candidate_version += 1
                    record("CORRECTION_DEVELOPING", time, "MICRO_CORRECTION_EXTENSION",
                           "5m", candidate_price=counter)
        else:
            if swing is None:
                continue
            event_type = row["event"]
            level = _f(row["level"])
            close_row = micro.loc[micro["close_time"] == _ts(row["candle_close_at"])]
            candle_close = float(close_row.iloc[0]["close"])
            if event_type in NEGATIVE_EVENTS:
                swing["supported"] = False
                failed_version = candidate_version
                record("EARLY_FAILED", time, event_type, "5m",
                       candle_close_at=_ts(row["candle_close_at"]),
                       source_version=row["source_version"],
                       candidate_price=swing["price"])
            elif parent_thesis != "INTACT" or failed_version == candidate_version:
                record("EARLY_FAILED", time,
                       "PARENT_THESIS_ALREADY_INVALID" if parent_thesis != "INTACT"
                       else "FAILED_CANDIDATE_LOCKED_UNTIL_REVISION", "5m",
                       candle_close_at=_ts(row["candle_close_at"]),
                       source_version=row["source_version"],
                       candidate_price=swing["price"])
            else:
                price_reclaim = candle_close >= level if bullish else candle_close <= level
                if not price_reclaim:
                    failed_version = candidate_version
                    record("EARLY_FAILED", time, "EVENT_LEVEL_NOT_RECLAIMED", "5m",
                           candle_close_at=_ts(row["candle_close_at"]),
                           source_version=row["source_version"],
                           candidate_price=swing["price"])
                elif (swing["price"] > base_price if bullish
                      else swing["price"] < base_price):
                    record("PROVISIONAL_HL" if bullish else "PROVISIONAL_LH",
                           time, event_type + "_CANDIDATE", "5m",
                           candle_close_at=_ts(row["candle_close_at"]),
                           source_version=row["source_version"],
                           candidate_price=swing["price"])
                    swing["supported"] = True
                    record("EARLY_SUPPORTED", time, event_type, "5m",
                           candle_close_at=_ts(row["candle_close_at"]),
                           source_version=row["source_version"],
                           candidate_price=swing["price"],
                           event_candle_close_at=_ts(row["candle_close_at"]).isoformat(),
                           reference_level=level,
                           reference_role=row["reference_role"])
                else:
                    failed_version = candidate_version
                    record("EARLY_FAILED", time, "PARENT_ANCHOR_NOT_HELD", "5m",
                           candle_close_at=_ts(row["candle_close_at"]),
                           source_version=row["source_version"],
                           candidate_price=swing["price"])

        observed_low = None
        if source != "event":
            observed_low = float(row["low"] if bullish else row["high"])
        if observed_low is not None and (
            (bullish and observed_low <= thesis_level) or
            (not bullish and observed_low >= thesis_level)
        ):
            if parent_thesis == "INTACT":
                parent_thesis = "INVALIDATED_AS_OF_CLOSED_CHILD"
                failed_version = candidate_version
                record("EARLY_FAILED", time, "PARENT_THESIS_INVALIDATION_LEVEL_BROKEN",
                       "15m" if source == "child" else "5m",
                       parent_thesis=parent_thesis)

    # Child fail != parent thesis failure; never auto-widen the parent's stop.
    if parent_thesis == "INTACT" and state == "EARLY_FAILED":
        execution_state = "EXECUTION_FAILED_WAIT_REENTRY"
    elif state == "EARLY_SUPPORTED":
        execution_state = "EARLY_SUPPORTED_RECHECK_ONLY"
    else:
        execution_state = "PROVISIONAL_OBSERVATION_ONLY"

    # Explicit, externally evidenced 5x5 confirmation is optional. It cannot
    # be inferred simply from five future hours or from the child candidate.
    if parent_confirmation is not None:
        c = parent_confirmation
        if c.get("source_tf") != "1h" or c.get("generation_id") != generation_id:
            raise ValueError("CONFIRMATION_PROVENANCE_MISMATCH")
        confirmed_at = _ts(c.get("available_at"))
        pivot_at = _ts(c.get("pivot_time"))
        if confirmed_at <= cutoff:
            if not c.get("source_version"):
                raise ValueError("CONFIRMATION_SOURCE_VERSION_REQUIRED")
            if c.get("right_bars") != 5 or confirmed_at < pivot_at + pd.Timedelta("6h") - pd.Timedelta("1ms"):
                raise ValueError("UNPROVEN_PARENT_FIVE_RIGHT_CLOSED_BARS")
            if swing is None or c.get("kind") != ("LOW" if bullish else "HIGH"):
                raise ValueError("PARENT_CONFIRMATION_NOT_MATCHING_CANDIDATE")
            if abs(_f(c.get("price")) - swing["price"]) > 1e-9:
                raise ValueError("PARENT_CONFIRMATION_PRICE_MISMATCH")
            if swing["at"].floor("h") != pivot_at:
                raise ValueError("PARENT_CONFIRMATION_PIVOT_TIME_MISMATCH")
            if parent_thesis != "INTACT":
                raise ValueError("CANNOT_CONFIRM_INVALIDATED_PARENT")
            record("CONFIRMED_5X5", confirmed_at, "EXTERNALLY_CONFIRMED_PARENT_5X5",
                   "1h", pivot_time=pivot_at,
                   source_version=c["source_version"],
                   confirmed_pivot_price=swing["price"])
            execution_state = "CONFIRMED_OBSERVATION_ONLY"

    return {
        "model": MODEL,
        "authority": "RESEARCH_ONLY",
        "safety": dict(SAFETY),
        "symbol": symbol,
        "generation_id": generation_id,
        "parent_tf": "1h",
        "child_tf": "15m",
        "micro_tf": "5m",
        "decision_cutoff": cutoff.isoformat(),
        "state": state,
        "parent_thesis": parent_thesis,
        "execution_state": execution_state,
        "candidate_version": candidate_version,
        "provisional_extreme": extreme,
        "candidate_swing": swing,
        "timeline": observations,
        "provenance": "CLOSED_CHILD_OBSERVATIONS_AND_EXTERNAL_CAUSAL_EVENT_RECEIPTS",
    }
