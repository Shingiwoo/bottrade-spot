from __future__ import annotations

"""Causal native HTF structure evidence for Spot V4 MEDIUM/SWING.

This module is evidence-only. It computes closed-candle 1H/4H/D1 market
structure using the existing SMC and Support/Resistance producers. It has no
Lane, READY, PAPER, Telegram, BE, or LIVE authority.
"""

from datetime import UTC, datetime, timedelta
from typing import Any, Mapping

from screener_v33 import support_resistance as snr
from screener_v33.smc import alternating_swing_chain, double_reversal_pattern, flag_continuation_pattern, triangle_continuation_pattern, wedge_reversal_pattern, head_shoulders_reversal_pattern, cup_handle_pattern, bearish_pennant_pattern, symmetrical_consolidation_pattern, structure_events


MODEL = "SPOT_V4_NATIVE_HTF_STRUCTURE_V1"
SCHEMA_VERSION = "1.1.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"

HTF_SPECS: dict[str, dict[str, int]] = {
    "1h": {"limit": 160, "left": 3, "right": 3},
    "4h": {"limit": 180, "left": 3, "right": 3},
    "1d": {"limit": 180, "left": 3, "right": 2},
}
MIN_BARS = 40


def _parse_dt(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        dt = value
    else:
        try:
            dt = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
        except (TypeError, ValueError):
            return None
    if dt.tzinfo is None or dt.utcoffset() is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _iso(value: Any) -> str | None:
    dt = _parse_dt(value)
    return dt.isoformat().replace("+00:00", "Z") if dt else None


def _latest_close_time(frame: Any) -> datetime | None:
    if frame is None or getattr(frame, "empty", True):
        return None
    if "close_time" not in frame:
        return None
    value = frame["close_time"].iloc[-1]
    if hasattr(value, "to_pydatetime"):
        value = value.to_pydatetime()
    return _parse_dt(value)


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number == number else None


def _label(payload: Any) -> str | None:
    if not isinstance(payload, Mapping):
        return None
    value = str(payload.get("label") or "").upper().strip()
    return value or None


def _active_leg(
    chain: Mapping[str, Any],
    events: Mapping[str, Any],
    *,
    latest_close: float,
) -> dict[str, Any]:
    points = [item for item in (chain.get("points") or []) if isinstance(item, Mapping)]
    origin = points[-1] if points else None
    last_event = events.get("last_event") if isinstance(events.get("last_event"), Mapping) else None

    if isinstance(origin, Mapping):
        kind = str(origin.get("kind") or "").upper()
        origin_price = _float(origin.get("price"))
        if kind == "LOW":
            direction = "UP_FROM_CONFIRMED_LOW"
        elif kind == "HIGH":
            direction = "DOWN_FROM_CONFIRMED_HIGH"
        else:
            direction = "UNKNOWN"
    else:
        origin_price = None
        direction = "UNKNOWN"

    move_pct = None
    if origin_price not in (None, 0):
        move_pct = (latest_close / float(origin_price) - 1.0) * 100.0

    return {
        "direction": direction,
        "origin": dict(origin) if isinstance(origin, Mapping) else None,
        "latest_close": latest_close,
        "move_pct_from_origin": round(move_pct, 6) if move_pct is not None else None,
        "last_structure_event": dict(last_event) if isinstance(last_event, Mapping) else None,
    }


def _closed_bar_snapshot(frame: Any, index: int) -> dict[str, Any] | None:
    if frame is None or getattr(frame, "empty", True) or len(frame) <= abs(index):
        return None
    row = frame.iloc[index]
    return {
        "open": _float(row.get("open")),
        "high": _float(row.get("high")),
        "low": _float(row.get("low")),
        "close": _float(row.get("close")),
        "close_time": _iso(row.get("close_time")),
    }


def _continuation_state(frame: Any, chain: Mapping[str, Any]) -> dict[str, Any]:
    """Direction-neutral structure continuation facts, no Lane authority."""
    high = chain.get("latest_high") if isinstance(chain.get("latest_high"), Mapping) else None
    low = chain.get("latest_low") if isinstance(chain.get("latest_low"), Mapping) else None
    base = {
        "available": False,
        "latest_swing_kind": None,
        "latest_confirmed_high_broken_after": None,
        "latest_confirmed_low_broken_after": None,
        "upside_extension_active": None,
        "downside_extension_active": None,
    }
    if not isinstance(high, Mapping) or not isinstance(low, Mapping):
        return base
    try:
        hi_idx = int(high.get("index"))
        lo_idx = int(low.get("index"))
    except (TypeError, ValueError):
        return base
    hi_price = _float(high.get("price"))
    lo_price = _float(low.get("price"))
    if hi_price is None or lo_price is None or hi_idx < 0 or lo_idx < 0:
        return base

    highs_after = [
        _float(v) for v in frame["high"].iloc[hi_idx + 1:].tolist()
    ] if "high" in frame else []
    lows_after = [
        _float(v) for v in frame["low"].iloc[lo_idx + 1:].tolist()
    ] if "low" in frame else []
    high_broken = any(v is not None and v > hi_price for v in highs_after)
    low_broken = any(v is not None and v < lo_price for v in lows_after)
    high_label = _label(high)
    low_label = _label(low)
    latest_kind = "HIGH" if hi_idx > lo_idx else "LOW" if lo_idx > hi_idx else "SAME_INDEX"

    # A persisted LL/HH label is not by itself proof that the trend is still
    # extending now. Use the closed bars after the confirmed pivot plus the
    # latest closed-bar extreme. If price has stopped pressing the old LL/HH,
    # that higher-timeframe trend can remain labelled bearish/bullish while
    # its continuation is no longer active.
    latest_bar_low = _float(frame["low"].iloc[-1]) if "low" in frame else None
    latest_bar_high = _float(frame["high"].iloc[-1]) if "high" in frame else None
    downside_extension = bool(
        low_label == "LL"
        and (
            low_broken
            or (latest_bar_low is not None and latest_bar_low <= lo_price)
        )
    )
    upside_extension = bool(
        high_label == "HH"
        and (
            high_broken
            or (latest_bar_high is not None and latest_bar_high >= hi_price)
        )
    )
    return {
        "available": True,
        "latest_swing_kind": latest_kind,
        "latest_confirmed_high_broken_after": high_broken,
        "latest_confirmed_low_broken_after": low_broken,
        "upside_extension_active": upside_extension,
        "downside_extension_active": downside_extension,
    }


def _sr_snapshot(frame: Any, *, timeframe: str, latest_close: float) -> dict[str, Any]:
    zones = snr.build_zones_for_frame(
        frame,
        timeframe=timeframe,
        include_pivots=True,
        include_donchian=False,
    )
    merged = snr.recompute_support_resistance(
        {timeframe: zones},
        entry_reference=latest_close,
    )
    short_invalid = None
    nearest_resistance = (
        merged.get("nearest_resistance")
        if isinstance(merged.get("nearest_resistance"), Mapping)
        else None
    )
    atr_value = _float(zones.get("atr"))
    resistance_top = _float(nearest_resistance.get("top")) if nearest_resistance else None
    if atr_value is not None and resistance_top is not None and atr_value >= 0:
        short_invalid = resistance_top + atr_value * float(
            snr.CONFIG.get("SNR_INVALIDATION_BUFFER_ATR_MULT", 0.25)
        )
    return {
        "available": bool(merged.get("available")),
        "policy": merged.get("policy"),
        "nearest_support": merged.get("nearest_support"),
        "nearest_support_candidate": merged.get("nearest_support_candidate"),
        "nearest_resistance": merged.get("nearest_resistance"),
        "support_maturity_gate_pass": merged.get("support_maturity_gate_pass"),
        "inside_active_resistance": merged.get("inside_active_resistance"),
        "structural_invalid_long": merged.get("structural_invalid"),
        "structural_invalid_short": round(short_invalid, 10) if short_invalid is not None else None,
        "active_zone_count": merged.get("active_zone_count"),
        "causal_boundary_verified": True,
    }


def _timeframe_snapshot(
    frame: Any,
    *,
    timeframe: str,
    left: int,
    right: int,
    as_of: datetime,
    include_pattern_evidence: bool = True,
) -> dict[str, Any]:
    cutoff = _latest_close_time(frame)
    if cutoff is None:
        return {
            "timeframe": timeframe,
            "available": False,
            "status": "WAIT_CLOSED_BAR_CUTOFF",
            "causal_boundary_verified": False,
        }
    if cutoff > as_of:
        return {
            "timeframe": timeframe,
            "available": False,
            "status": "WAIT_FUTURE_CLOSED_BAR",
            "closed_bar_cutoff": _iso(cutoff),
            "causal_boundary_verified": False,
        }
    if frame is None or getattr(frame, "empty", True) or len(frame) < MIN_BARS:
        return {
            "timeframe": timeframe,
            "available": False,
            "status": "WAIT_INSUFFICIENT_CLOSED_BARS",
            "closed_bar_cutoff": _iso(cutoff),
            "bar_count": int(len(frame)) if frame is not None else 0,
            "minimum_bars": MIN_BARS,
            "causal_boundary_verified": True,
        }

    latest_close = _float(frame["close"].iloc[-1])
    if latest_close is None or latest_close <= 0:
        return {
            "timeframe": timeframe,
            "available": False,
            "status": "WAIT_LATEST_CLOSE_INVALID",
            "closed_bar_cutoff": _iso(cutoff),
            "causal_boundary_verified": True,
        }

    chain = alternating_swing_chain(frame, left=left, right=right)
    events = structure_events(frame, left=left, right=right)
    latest_high = chain.get("latest_high") if isinstance(chain.get("latest_high"), Mapping) else None
    latest_low = chain.get("latest_low") if isinstance(chain.get("latest_low"), Mapping) else None

    snapshot = {
        "timeframe": timeframe,
        "available": bool(chain.get("available") or events.get("available")),
        "status": "PASS",
        "bar_count": int(len(frame)),
        "closed_bar_cutoff": _iso(cutoff),
        "causal_boundary_verified": True,
        "latest_close": latest_close,
        "latest_closed_bar": _closed_bar_snapshot(frame, -1),
        "previous_closed_bar": _closed_bar_snapshot(frame, -2),
        "structure_continuation": _continuation_state(frame, chain),
        "structure": {
            "policy": chain.get("policy"),
            "latest_high": dict(latest_high) if latest_high else None,
            "latest_low": dict(latest_low) if latest_low else None,
            "latest_high_label": _label(latest_high),
            "latest_low_label": _label(latest_low),
            "bias": events.get("bias"),
            "last_event": events.get("last_event"),
            "fresh_bullish_choch_then_bos": bool(events.get("fresh_bullish_choch_then_bos")),
        },
        "active_leg": _active_leg(chain, events, latest_close=latest_close),
        # Observational shape only: no canonical lane/strategy/READY authority.
        # Keep the result bound to this exact HTF closed-candle packet.
        "pattern_evidence": ({
            label: double_reversal_pattern(
                frame, timeframe=timeframe, pattern_label=label,
                as_of=cutoff, left=left, right=right,
            )
            for label in ("DOUBLE_BOTTOM", "DOUBLE_TOP")
        } | {
            label: flag_continuation_pattern(
                frame, timeframe=timeframe, pattern_label=label,
                as_of=cutoff, left=left, right=right,
            )
            for label in ("BULLISH_FLAG", "BEARISH_FLAG")
        } | {
            label: triangle_continuation_pattern(
                frame, timeframe=timeframe, pattern_label=label,
                as_of=cutoff, left=left, right=right,
            )
            for label in ("ASCENDING_TRIANGLE", "DESCENDING_TRIANGLE")
        } | {
            label: wedge_reversal_pattern(
                frame, timeframe=timeframe, pattern_label=label,
                as_of=cutoff, left=left, right=right,
            )
            for label in ("FALLING_WEDGE", "RISING_WEDGE")
        } | {
            label: head_shoulders_reversal_pattern(
                frame, timeframe=timeframe, pattern_label=label,
                as_of=cutoff, left=left, right=right,
            )
            for label in ("INVERSE_HEAD_AND_SHOULDERS", "HEAD_AND_SHOULDERS")
        } | {
            "CUP_AND_HANDLE": cup_handle_pattern(
                frame, timeframe=timeframe, as_of=cutoff, left=left, right=right,
            ),
            "BEARISH_PENNANT": bearish_pennant_pattern(
                frame, timeframe=timeframe, as_of=cutoff, left=left, right=right,
            ),
        } | {
            label: symmetrical_consolidation_pattern(
                frame, timeframe=timeframe, pattern_label=label,
                as_of=cutoff, left=left, right=right,
            )
            for label in ("SYMMETRICAL_TRIANGLE", "SYMMETRICAL_PENNANT")
        } if include_pattern_evidence else {}),
        "pattern_evidence_status": (
            "EVALUATED" if include_pattern_evidence else "SKIPPED_BY_CALLER"
        ),
        "support_demand": _sr_snapshot(frame, timeframe=timeframe, latest_close=latest_close),
    }
    return snapshot


def _structure_signature(timeframes: Mapping[str, Any]) -> list[str]:
    output: list[str] = []
    for timeframe in ("1h", "4h", "1d"):
        payload = timeframes.get(timeframe) if isinstance(timeframes.get(timeframe), Mapping) else {}
        structure = payload.get("structure") if isinstance(payload.get("structure"), Mapping) else {}
        event = structure.get("last_event") if isinstance(structure.get("last_event"), Mapping) else {}
        output.append(
            ":".join(
                [
                    timeframe,
                    str(structure.get("latest_high_label") or "-"),
                    str(structure.get("latest_low_label") or "-"),
                    str(structure.get("bias") or "-"),
                    str(event.get("direction") or "-"),
                    str(event.get("kind") or "-"),
                    str(event.get("level") or "-"),
                ]
            )
        )
    return output


def build_native_htf_structure(
    *,
    client: Any,
    symbol: str,
    as_of: Any,
    include_pattern_evidence: bool = True,
) -> dict[str, Any]:
    observed_at = _parse_dt(as_of)
    normalized_symbol = str(symbol or "").upper().strip()
    base: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "symbol": normalized_symbol or None,
        "market_data_as_of": _iso(observed_at),
        "status": "WAIT_HTF_STRUCTURE",
        "complete": False,
        "causal_boundary_verified": False,
        "timeframes": {},
        "structure_signature": [],
        "lane_decision_used": False,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "future_source_read": False,
        "outcome_source_read": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }
    if not normalized_symbol or observed_at is None:
        base["status"] = "WAIT_SYMBOL_OR_AS_OF"
        return base

    import pandas as pd

    frames: dict[str, Any] = {}
    try:
        for timeframe, spec in HTF_SPECS.items():
            frames[timeframe] = client.get_klines(
                normalized_symbol,
                timeframe,
                int(spec["limit"]),
                as_of=pd.Timestamp(observed_at),
            )
    except Exception as exc:
        base["status"] = "WAIT_HTF_FETCH"
        base["error"] = f"{type(exc).__name__}:{exc}"
        return base

    # Verify every HTF boundary before deriving any structure. A single future
    # bar invalidates the whole packet so partial leaked evidence cannot escape.
    cutoffs = {tf: _latest_close_time(frame) for tf, frame in frames.items()}
    if any(value is not None and value > observed_at for value in cutoffs.values()):
        base["status"] = "WAIT_INTEGRITY_FUTURE_CLOSED_BAR"
        base["closed_bar_cutoffs"] = {tf: _iso(value) for tf, value in cutoffs.items()}
        return base

    snapshots: dict[str, Any] = {}
    for timeframe, spec in HTF_SPECS.items():
        snapshots[timeframe] = _timeframe_snapshot(
            frames[timeframe],
            timeframe=timeframe,
            left=int(spec["left"]),
            right=int(spec["right"]),
            as_of=observed_at,
            include_pattern_evidence=include_pattern_evidence,
        )

    complete = all(
        isinstance(snapshots.get(tf), Mapping)
        and snapshots[tf].get("status") == "PASS"
        and snapshots[tf].get("available") is True
        and snapshots[tf].get("causal_boundary_verified") is True
        for tf in HTF_SPECS
    )
    base.update({
        "status": "PASS" if complete else "WAIT_HTF_STRUCTURE",
        "complete": complete,
        "causal_boundary_verified": complete,
        "timeframes": snapshots,
        "structure_signature": _structure_signature(snapshots),
        "closed_bar_cutoffs": {
            tf: snapshots[tf].get("closed_bar_cutoff")
            for tf in HTF_SPECS
        },
        "thesis_roles": {
            "MEDIUM": {
                "setup": "4h",
                "parent_thesis": "1h",
                "entry_structure": "15m",
                "execution_precision": "5m",
            },
            "SWING": {
                "bias": "1w_existing_conditional_source",
                "confirmation": "1d",
                "entry_trigger": "4h",
                "parent_thesis_invalidation": "4h_then_1d",
                "sub_4h_precision": "NOT_CANONICAL",
            },
        },
    })
    return base


# Optional FAST 15m source: uses existing 14 Native HTF shape detectors,
# but is NEVER part of the existing MEDIUM/SWING native HTF completeness.
FAST_15M_PATTERN_MODEL_V1 = "SPOT_V4_FAST_15M_PATTERN_EVIDENCE_V1"
FAST_15M_SPECS_V1 = {"limit": 160, "left": 3, "right": 3}


def build_fast_15m_pattern_evidence_v1(
    *,
    client: Any,
    symbol: str,
    opportunity_id: str,
    market_context_id: str,
    episode_index: int,
    as_of: Any,
) -> dict[str, Any]:
    """Opt-in causal 15m geometry, no new detectors, no trading authority.

    Fetches exactly one public Spot kline interval only when called.
    No caller in the active pipelines is changed by this function.
    """
    observed = _parse_dt(as_of)
    sym = str(symbol or "").upper().strip()
    oid = str(opportunity_id or "").strip()
    mcid = str(market_context_id or "").strip()
    result = {
        "model": FAST_15M_PATTERN_MODEL_V1,
        "schema_version": "1.0.0",
        "status": "WAIT_FAST_15M_SOURCE",
        "symbol": sym or None,
        "opportunity_id": oid or None,
        "market_context_id": mcid or None,
        "episode_index": episode_index,
        "market_data_as_of": _iso(observed),
        "snapshot": None,
        "causal_boundary_verified": False,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "be_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
    }
    if (
        not sym or not oid or not mcid
        or observed is None
        or type(episode_index) is not int or episode_index < 1
    ):
        result["status"] = "WAIT_FAST_15M_IDENTITY"
        return result
    try:
        import pandas as pd
        frame = client.get_klines(
            sym, "15m", FAST_15M_SPECS_V1["limit"],
            as_of=pd.Timestamp(observed),
        )
        if (
            frame is None or getattr(frame, "empty", True)
            or "close_time" not in frame
            or len(frame) < MIN_BARS
        ):
            result["status"] = "WAIT_FAST_15M_CLOSED_BARS"
            return result
        closes = [_parse_dt(value) for value in frame["close_time"]]
        if (
            any(dt is None or dt > observed for dt in closes)
            or any(x >= y for x, y in zip(closes, closes[1:]))
        ):
            result["status"] = "WAIT_FAST_15M_CAUSAL_CHRONOLOGY"
            return result
        cutoff = closes[-1]
        if observed - cutoff > timedelta(minutes=30):
            result["status"] = "WAIT_FAST_15M_STALE_CANDLE"
            return result
        snapshot = _timeframe_snapshot(
            frame, timeframe="15m",
            left=FAST_15M_SPECS_V1["left"],
            right=FAST_15M_SPECS_V1["right"],
            as_of=observed,
        )
    except (ValueError, TypeError, KeyError, AttributeError, OSError) as exc:
        result["status"] = "WAIT_FAST_15M_FETCH_OR_SHAPE"
        result["error_type"] = type(exc).__name__
        return result
    if (
        snapshot.get("status") != "PASS"
        or snapshot.get("available") is not True
        or snapshot.get("causal_boundary_verified") is not True
        or len(snapshot.get("pattern_evidence") or {}) != 14
        or any(
            item.get("timeframe") != "15m"
            or item.get("pattern_label") != label
            or item.get("causal_boundary_verified") is not True
            or _parse_dt(item.get("source_close_time")) != cutoff
            or item.get("decision_authority") != "NONE"
            or item.get("ready_mutation") is not False
            for label, item in (snapshot.get("pattern_evidence") or {}).items()
        )
    ):
        result["status"] = "WAIT_FAST_15M_UNVERIFIED_PATTERN_PACKET"
        return result
    result.update({
        "status": "PASS_FAST_15M_WATCH_ONLY",
        "snapshot": snapshot,
        "causal_boundary_verified": True,
        "closed_bar_cutoff": _iso(cutoff),
    })
    return result


WEEKLY_STRUCTURE_MODEL_V1 = "SPOT_V4_NATIVE_WEEKLY_STRUCTURE_V1"
WEEKLY_STRUCTURE_SPEC_V1 = {"limit": 160, "left": 3, "right": 2}


def build_native_weekly_structure_v1(
    *,
    client: Any,
    symbol: str,
    as_of: Any,
) -> dict[str, Any]:
    """Opt-in 1W closed-candle structural evidence, without decision authority.

    This function is deliberately NOT included in the global HTF fetch loop:
    it must only be called for an explicitly selected SWING opportunity.
    """
    observed = _parse_dt(as_of)
    sym = str(symbol or "").upper().strip()
    result: dict[str, Any] = {
        "model": WEEKLY_STRUCTURE_MODEL_V1,
        "schema_version": "1.0.0",
        "timeframe": "1w",
        "symbol": sym or None,
        "market_data_as_of": _iso(observed),
        "status": "WAIT_WEEKLY_STRUCTURE",
        "available": False,
        "causal_boundary_verified": False,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }
    if not sym or observed is None:
        result["status"] = "WAIT_WEEKLY_IDENTITY"
        return result
    try:
        import pandas as pd

        frame = client.get_klines(
            sym, "1w", WEEKLY_STRUCTURE_SPEC_V1["limit"],
            as_of=pd.Timestamp(observed),
        )
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        result["status"] = "WAIT_WEEKLY_FETCH"
        result["error_type"] = type(exc).__name__
        return result

    if frame is None or getattr(frame, "empty", True) or "close_time" not in frame:
        result["status"] = "WAIT_WEEKLY_CLOSED_BARS"
        return result
    closes = [_parse_dt(value) for value in frame["close_time"]]
    if any(value is None for value in closes):
        result["status"] = "WAIT_WEEKLY_CLOSED_BAR_CHRONOLOGY"
        return result
    if any(value >= other for value, other in zip(closes, closes[1:])):
        result["status"] = "WAIT_WEEKLY_CLOSED_BAR_CHRONOLOGY"
        return result
    if closes[-1] > observed or any(value > observed for value in closes):
        result["status"] = "WAIT_WEEKLY_FUTURE_CLOSED_BAR"
        return result
    if observed - closes[-1] > timedelta(days=14):
        result["status"] = "WAIT_WEEKLY_STALE_CLOSED_BAR"
        return result

    try:
        snapshot = _timeframe_snapshot(
            frame,
            timeframe="1w",
            left=WEEKLY_STRUCTURE_SPEC_V1["left"],
            right=WEEKLY_STRUCTURE_SPEC_V1["right"],
            as_of=observed,
            include_pattern_evidence=False,
        )
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        result["status"] = "WAIT_WEEKLY_STRUCTURE_BUILD"
        result["error_type"] = type(exc).__name__
        return result

    result.update(snapshot)
    result["model"] = WEEKLY_STRUCTURE_MODEL_V1
    result["schema_version"] = "1.0.0"
    result["symbol"] = sym
    result["market_data_as_of"] = _iso(observed)
    result["decision_authority"] = "NONE"
    result["execution_effect"] = "NONE"
    result["ready_mutation"] = False
    result["paper_mutation"] = False
    result["telegram_mutation"] = False
    result["be_mutation"] = False
    result["live_order_change"] = False
    return result


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "HTF_SPECS",
    "build_native_htf_structure",
    "WEEKLY_STRUCTURE_MODEL_V1",
    "build_native_weekly_structure_v1",
    "FAST_15M_PATTERN_MODEL_V1",
    "build_fast_15m_pattern_evidence_v1",
]
