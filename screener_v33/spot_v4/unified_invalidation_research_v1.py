from __future__ import annotations

"""Research-only Phase 3 invalidation geometry for Unified Opportunity.

Consumes SPOT_V4_UNIFIED_MARKET_CONTEXT_V1 and materializes two distinct
structural concepts for each opportunity:

- generation invalidation: latest causal confirmed 5m swing low;
- thesis invalidation: latest causal confirmed 15m swing low.

The module is intentionally non-authoritative. It does not widen SLs, mutate
entry plans, qualify READY, create paper signals, publish Telegram, hand off to
BE, or create orders.
"""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
import hashlib
import math
from typing import Any, Mapping

from screener_v33.smc import alternating_swing_chain, structure_events
from screener_v33 import support_resistance as snr
from screener_v33.spot_v4.native_htf_structure_v1 import build_native_htf_structure

MODEL = "SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1"
SCHEMA_VERSION = "1.6.0"
UPSTREAM_MODEL = "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1"
EXECUTION_EFFECT = "NONE"
DECISION_AUTHORITY = "NONE"

OPPORTUNITY_MUTATION = False
MARKET_CONTEXT_MUTATION = False
STRATEGY_MUTATION = False
ENTRY_MUTATION = False
INVALIDATION_MUTATION = False
READY_MUTATION = False
PAPER_MUTATION = False
TELEGRAM_MUTATION = False
BE_MUTATION = False
LIVE_ORDER_CHANGE = False

# Research diagnostics only. These are not canonical risk/SL rules.
MICRO_GUARD_BANDS = (
    (0.50, "CRITICAL_MICRO"),
    (0.75, "HIGH_MICRO"),
    (1.00, "ELEVATED_MICRO"),
    (1.25, "WATCH_MICRO"),
)
RESEARCH_THESIS_RISK_CEILING_PCT = 3.0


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


def _iso(value: Any) -> str:
    dt = _parse_dt(value)
    if dt is None:
        raise ValueError(f"TIMESTAMP_INVALID:{value}")
    return dt.isoformat().replace("+00:00", "Z")


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _rsi14(values: list[float]) -> float | None:
    period = 14
    if len(values) < period + 1:
        return None
    gains = losses = 0.0
    for index in range(len(values) - period, len(values)):
        delta = values[index] - values[index - 1]
        if delta >= 0:
            gains += delta
        else:
            losses -= delta
    if losses == 0:
        return 100.0
    rs = (gains / period) / (losses / period)
    return 100.0 - (100.0 / (1.0 + rs))


def _momentum_snapshot(frame: Any) -> dict[str, Any]:
    if frame is None or getattr(frame, "empty", True) or "close" not in frame.columns:
        return {"available": False}
    close = frame["close"].astype(float)
    if len(close) < 35:
        return {"available": False, "bars": len(close)}
    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    line = ema12 - ema26
    signal = line.ewm(span=9, adjust=False).mean()
    hist = line - signal
    ema13 = close.ewm(span=13, adjust=False).mean()
    values = close.tolist()
    rsi = _rsi14(values)
    rsi_prev = _rsi14(values[:-1])
    return {
        "available": True,
        "bars": len(close),
        "rsi14": rsi,
        "rsi_slope": (
            rsi - rsi_prev
            if rsi is not None and rsi_prev is not None
            else None
        ),
        "macd_line": float(line.iloc[-1]),
        "macd_signal": float(signal.iloc[-1]),
        "macd_hist": float(hist.iloc[-1]),
        "macd_hist_prev": float(hist.iloc[-2]),
        "macd_hist_slope": float(hist.iloc[-1] - hist.iloc[-2]),
        "price_vs_ema13_pct": (
            (float(close.iloc[-1]) / float(ema13.iloc[-1]) - 1.0) * 100.0
            if float(ema13.iloc[-1]) != 0.0
            else None
        ),
        "closed_bar_only": True,
    }


def _flow_snapshot(frame5: Any) -> dict[str, Any]:
    required = {"quote_volume", "taker_buy_quote"}
    if (
        frame5 is None
        or getattr(frame5, "empty", True)
        or not required.issubset(set(frame5.columns))
        or len(frame5) < 48
    ):
        return {
            "available": False,
            "source": "BINANCE_SPOT_KLINE_TAKER_PROXY",
            "closed_bar_only": True,
        }
    quote = frame5["quote_volume"].astype(float).tolist()
    buy = frame5["taker_buy_quote"].astype(float).tolist()
    current_1h = sum(quote[-12:])
    prior_3h = sum(quote[-48:-12])
    rvol = (
        current_1h / (prior_3h / 3.0)
        if prior_3h > 0
        else None
    )
    buy_1h = sum(buy[-12:])
    taker_ratio = buy_1h / current_1h if current_1h > 0 else None
    last3 = [
        (b / q if q > 0 else None)
        for b, q in zip(buy[-3:], quote[-3:])
    ]
    valid_last3 = [x for x in last3 if x is not None]
    positive_last3 = sum(x > 0.5 for x in valid_last3)
    negative_last3 = sum(x < 0.5 for x in valid_last3)
    return {
        "available": True,
        "source": "BINANCE_SPOT_KLINE_TAKER_PROXY",
        "closed_bar_only": True,
        "rvol_1h_vs_prior3h": rvol,
        "taker_buy_ratio_1h": taker_ratio,
        "taker_positive_bars_last3": positive_last3,
        "taker_negative_bars_last3": negative_last3,
        "taker_last3_complete": len(valid_last3) == 3,
        "literal_net_capital_flow": False,
    }


def _classify_momentum_flow_guard(
    *,
    momentum5: Mapping[str, Any],
    momentum15: Mapping[str, Any],
    flow: Mapping[str, Any],
    relative_strength: Mapping[str, Any],
) -> dict[str, Any]:
    h5 = _float(momentum5.get("macd_hist"))
    h15 = _float(momentum15.get("macd_hist"))
    s15 = _float(momentum15.get("macd_hist_slope"))
    rsi5_slope = _float(momentum5.get("rsi_slope"))
    rsi15_slope = _float(momentum15.get("rsi_slope"))
    rvol = _float(flow.get("rvol_1h_vs_prior3h"))
    taker = _float(flow.get("taker_buy_ratio_1h"))
    rs15 = _float(relative_strength.get("rs_slope_15m_pp"))
    rs1h = _float(relative_strength.get("rs_slope_1h_pp"))
    rs1h_static = _float(relative_strength.get("coin_vs_btc_1h_pct_points"))

    out: dict[str, Any] = {
        "policy": "FRESH_ENTRY_MOMENTUM_FLOW_GUARD_V1",
        "gate_pass": False,
        "state": "WAIT_MOMENTUM_EVIDENCE",
        "momentum_5m": dict(momentum5),
        "momentum_15m": dict(momentum15),
        "flow": dict(flow),
        "relative_strength": {
            "rs_1h_static_pp": rs1h_static,
            "rs_slope_15m_pp": rs15,
            "rs_slope_1h_pp": rs1h,
        },
        "uses_oi_or_funding_as_hard_gate": False,
        "closed_bar_only": True,
    }
    if momentum5.get("available") is not True or momentum15.get("available") is not True:
        out["state"] = "WAIT_MOMENTUM_EVIDENCE_MISSING"
        return out

    severe_ltf_cooling = bool(
        h15 is not None and h15 < 0
        and s15 is not None and s15 < 0
        and h5 is not None and h5 < 0
    )
    flow_weak = bool(
        flow.get("available") is True
        and rvol is not None and rvol < 1.0
        and taker is not None and taker < 0.5
    )
    flow_recovering = bool(
        flow.get("available") is True
        and (
            (rvol is not None and rvol >= 1.0)
            or (taker is not None and taker > 0.5)
        )
        and int(flow.get("taker_positive_bars_last3") or 0) >= 2
    )
    rs_deteriorating = bool(
        rs15 is not None and rs1h is not None and rs15 < 0 and rs1h < 0
    ) or bool(
        rs1h_static is not None and rs1h_static < 0
        and ((rs15 is not None and rs15 < 0) or (rs1h is not None and rs1h < 0))
    )
    momentum_warning = bool(
        (h15 is not None and h15 < 0)
        or (s15 is not None and s15 < 0)
        or (h5 is not None and h5 < 0)
    )
    reload_turn = bool(
        h5 is not None and h5 > 0
        and rsi5_slope is not None and rsi5_slope > 0
        and s15 is not None and s15 > 0
        and (rsi15_slope is None or rsi15_slope >= 0)
    )

    out.update({
        "severe_ltf_cooling": severe_ltf_cooling,
        "flow_weak": flow_weak,
        "flow_recovering": flow_recovering,
        "rs_deteriorating": rs_deteriorating,
        "momentum_warning": momentum_warning,
        "reload_turn": reload_turn,
    })

    # Two-timeframe MACD deterioration is sufficient to pause fresh entry.
    # This is not a one-indicator cross rule: it requires 15M negative +
    # deteriorating histogram and 5M negative histogram.
    if severe_ltf_cooling:
        out["state"] = "WAIT_COOLING"
        return out

    # Otherwise require cross-family convergence before blocking.
    if momentum_warning and flow_weak and rs_deteriorating:
        out["state"] = "WAIT_FLOW_RS_DETERIORATION"
        return out

    # Negative histogram that is narrowing plus micro RSI recovery and buyer
    # persistence is a reload candidate, not an over-defensive wait.
    if reload_turn and not flow_weak:
        out["gate_pass"] = True
        out["state"] = "RELOAD_READY"
        return out

    healthy_macd = bool(
        h15 is not None and h15 >= 0
        and h5 is not None and h5 >= 0
    )
    if healthy_macd and not (flow_weak and rs_deteriorating):
        out["gate_pass"] = True
        out["state"] = "MOMENTUM_FLOW_HEALTHY"
        return out

    # Mixed evidence remains actionable with caution; S5 structure and S4
    # resistance gates still own location/timing. This avoids confirmation
    # stacking that would make entries systematically late.
    out["gate_pass"] = True
    out["state"] = "MIXED_CONFIRMATION_CAUTION"
    return out


def _label(structure: Mapping[str, Any], key: str) -> str | None:
    value = structure.get(key)
    if isinstance(value, Mapping):
        label = str(value.get("label") or "").upper().strip()
        return label or None
    return None


def _event_direction(structure: Mapping[str, Any]) -> str | None:
    event = structure.get("last_event")
    if not isinstance(event, Mapping):
        return None
    value = str(event.get("direction") or "").upper().strip()
    return value or None


def _classify_execution_readiness_snapshot(
    *,
    tf5: Mapping[str, Any],
    tf15: Mapping[str, Any],
    resistance_gate: Mapping[str, Any] | None = None,
    causal_boundary_verified: bool = True,
) -> dict[str, Any]:
    s5 = tf5.get("structure") if isinstance(tf5.get("structure"), Mapping) else {}
    s15 = tf15.get("structure") if isinstance(tf15.get("structure"), Mapping) else {}
    high5 = _label(s5, "latest_high")
    low5 = _label(s5, "latest_low")
    high15 = _label(s15, "latest_high")
    low15 = _label(s15, "latest_low")
    event5 = _event_direction(s5)
    event15 = _event_direction(s15)
    close5 = _float(tf5.get("last_close"))
    close15 = _float(tf15.get("last_close"))
    ema5 = _float(tf5.get("ema13"))
    ema15 = _float(tf15.get("ema13"))
    hold15 = int(tf15.get("ema13_hold_bars") or 0)
    high5_price = _float(
        (s5.get("latest_high") or {}).get("price")
        if isinstance(s5.get("latest_high"), Mapping)
        else None
    )
    micro_high_reclaim = bool(
        close5 is not None
        and high5_price is not None
        and close5 > high5_price
    )
    above_ema5 = bool(close5 is not None and ema5 is not None and close5 > ema5)
    above_ema15 = bool(close15 is not None and ema15 is not None and close15 > ema15)
    resistance = dict(resistance_gate or {})
    breakout_accepted = bool(resistance.get("accepted_breakout_or_reclaim"))

    out: dict[str, Any] = {
        "policy": "ADAPTIVE_15M_5M_EXECUTION_READINESS_V1",
        "gate_pass": False,
        "state": "WAIT_EXECUTION_EVIDENCE",
        "mode": None,
        "setup_authority_timeframe": "1h",
        "entry_structure_timeframe": "15m",
        "execution_timeframe": "5m",
        "causal_boundary_verified": causal_boundary_verified,
        "latest_5m_high_label": high5,
        "latest_5m_low_label": low5,
        "latest_15m_high_label": high15,
        "latest_15m_low_label": low15,
        "last_5m_event_direction": event5,
        "last_15m_event_direction": event15,
        "close_5m_above_ema13": above_ema5,
        "close_15m_above_ema13": above_ema15,
        "ema13_hold_bars_15m": hold15,
        "micro_high_reclaim_5m": micro_high_reclaim,
        "resistance_breakout_accepted": breakout_accepted,
        "uses_flow_or_momentum_inputs": False,
    }
    if not causal_boundary_verified:
        out["state"] = "WAIT_NONCAUSAL_EXECUTION_EVIDENCE"
        return out

    # 15M is the primary entry structure. A confirmed LL is not an entry-ready
    # LONG structure even if the 1H setup remains alive; wait for a fresh
    # reclaim/HL sequence rather than treating setup validity as timing.
    if low15 == "LL":
        out["state"] = "WAIT_15M_STRUCTURE_RESET"
        return out

    # The primary P0 case: bullish 15M context with 5M LH+LL is not fresh
    # execution readiness. A prior bullish event cannot override the newer
    # confirmed micro deterioration.
    if high5 == "LH" and low5 == "LL":
        out["state"] = "WAIT_5M_BEARISH_STRUCTURE"
        return out

    # Normal retest: 15M structure has not broken and 5M has confirmed HH+HL.
    if low15 == "HL" and high5 == "HH" and low5 == "HL":
        out["gate_pass"] = True
        out["state"] = "EXECUTION_READY_NORMAL_RETEST"
        out["mode"] = "NORMAL_RETEST"
        return out

    # FAST/shallow continuation is allowed without a deep retest only when the
    # resistance gate already proved causal breakout/reclaim acceptance and
    # EMA13 acceptance + micro structure still hold.
    if (
        breakout_accepted
        and above_ema15
        and hold15 >= 4
        and above_ema5
        and (low5 == "HL" or micro_high_reclaim)
    ):
        out["gate_pass"] = True
        out["state"] = "EXECUTION_READY_SHALLOW_ACCEPTANCE"
        out["mode"] = "SHALLOW_ACCEPTANCE"
        return out

    # Re-acceleration: after a reset, a new bullish micro event plus HL and
    # EMA13 reclaim can restore timing without requiring HH+HL to be fully
    # printed first.
    if (
        low15 != "LL"
        and event5 == "BULLISH"
        and low5 == "HL"
        and above_ema5
    ):
        out["gate_pass"] = True
        out["state"] = "EXECUTION_READY_REACCELERATION"
        out["mode"] = "REACCELERATION"
        return out

    if event15 == "BEARISH" and not breakout_accepted:
        out["state"] = "WAIT_15M_RECLAIM"
    else:
        out["state"] = "WAIT_5M_RECLAIM_OR_HL"
    return out


def _technical_execution_snapshot(
    *,
    frame: Any,
    chain: Mapping[str, Any],
    events: Mapping[str, Any],
) -> dict[str, Any]:
    close = frame["close"].astype(float)
    ema13 = close.ewm(span=13, adjust=False).mean()
    latest_close = float(close.iloc[-1])
    latest_ema = float(ema13.iloc[-1])
    hold_bars = 0
    for price, ema in zip(reversed(close.tolist()), reversed(ema13.tolist())):
        if float(price) >= float(ema):
            hold_bars += 1
        else:
            break
    return {
        "last_close": latest_close,
        "ema13": latest_ema,
        "ema13_hold_bars": min(hold_bars, 120),
        "structure": {
            "latest_high": chain.get("latest_high"),
            "latest_low": chain.get("latest_low"),
            "last_event": events.get("last_event"),
            "bias": events.get("bias"),
        },
    }



M10_MTF_TIMEFRAMES = ("1w", "1d", "4h", "1h", "15m", "5m", "1m")


def _compact_zone(zone: Any) -> dict[str, Any] | None:
    if not isinstance(zone, Mapping):
        return None
    return {
        key: zone.get(key)
        for key in (
            "zone_id",
            "timeframe",
            "direction",
            "state",
            "method",
            "base_price",
            "bottom",
            "top",
            "origin_at",
            "available_at",
            "last_touch_at",
            "accepted_retest",
            "role_reversed_from",
        )
        if key in zone
    }


def _unavailable_timeframe(timeframe: str, reason: str, *, source: str) -> dict[str, Any]:
    return {
        "timeframe": timeframe,
        "availability": "UNAVAILABLE",
        "status": "UNAVAILABLE",
        "reason": reason,
        "source": source,
        "causal_boundary_verified": False,
    }


def _multi_timeframe_structure_snapshot(
    *,
    technical5: Mapping[str, Any],
    technical15: Mapping[str, Any],
    native_htf_structure: Mapping[str, Any],
    cutoff5: datetime | None,
    cutoff15: datetime | None,
    as_of: datetime,
    ltf_causal_verified: bool,
    ltf_error: str | None = None,
) -> dict[str, Any]:
    """Compact current M10 structure evidence across the project lane clocks.

    Existing owners are reused only:
    - 1D/4H/1H: SPOT_V4_NATIVE_HTF_STRUCTURE_V1
    - 15M/5M: current M10 LTF structure
    - 1W/1M: explicit unavailable; M10 does not currently publish them.

    This packet is observational. It never promotes Lane, Generation, READY,
    plan, PAPER, Telegram, BE or LIVE authority.
    """
    timeframes: dict[str, dict[str, Any]] = {}

    native_tfs = (
        native_htf_structure.get("timeframes")
        if isinstance(native_htf_structure.get("timeframes"), Mapping)
        else {}
    )
    native_status = str(native_htf_structure.get("status") or "WAIT_HTF_STRUCTURE")
    for timeframe in ("1d", "4h", "1h"):
        payload = (
            native_tfs.get(timeframe)
            if isinstance(native_tfs.get(timeframe), Mapping)
            else {}
        )
        structure = (
            payload.get("structure")
            if isinstance(payload.get("structure"), Mapping)
            else {}
        )
        event = (
            structure.get("last_event")
            if isinstance(structure.get("last_event"), Mapping)
            else {}
        )
        support = (
            payload.get("support_demand")
            if isinstance(payload.get("support_demand"), Mapping)
            else {}
        )
        if (
            native_status == "PASS"
            and payload.get("status") == "PASS"
            and payload.get("available") is True
            and payload.get("causal_boundary_verified") is True
        ):
            timeframes[timeframe] = {
                "timeframe": timeframe,
                "availability": "AVAILABLE",
                "status": "AVAILABLE",
                "source": "SPOT_V4_NATIVE_HTF_STRUCTURE_V1",
                "market_data_as_of": _iso(as_of),
                "closed_bar_cutoff": payload.get("closed_bar_cutoff"),
                "causal_boundary_verified": True,
                "latest_high_label": structure.get("latest_high_label"),
                "latest_low_label": structure.get("latest_low_label"),
                "bias": structure.get("bias"),
                "last_event_kind": event.get("kind"),
                "last_event_direction": event.get("direction"),
                "last_event_level": event.get("level"),
                "fresh_bullish_choch_then_bos": bool(
                    structure.get("fresh_bullish_choch_then_bos")
                ),
                "active_leg": dict(payload.get("active_leg") or {}),
                "support_resistance": {
                    "owner": "MERGED_POINT_IN_TIME_ZONE_ENGINE",
                    "available": support.get("available"),
                    "nearest_support": _compact_zone(support.get("nearest_support")),
                    "nearest_resistance": _compact_zone(support.get("nearest_resistance")),
                    "inside_active_resistance": support.get("inside_active_resistance"),
                    "active_zone_count": support.get("active_zone_count"),
                    "causal_boundary_verified": support.get("causal_boundary_verified"),
                },
            }
        else:
            reason = str(
                payload.get("status")
                or native_htf_structure.get("error")
                or native_status
                or "HTF_STRUCTURE_UNAVAILABLE"
            )
            timeframes[timeframe] = _unavailable_timeframe(
                timeframe,
                reason,
                source="SPOT_V4_NATIVE_HTF_STRUCTURE_V1",
            )

    for timeframe, technical, cutoff in (
        ("15m", technical15, cutoff15),
        ("5m", technical5, cutoff5),
    ):
        structure = (
            technical.get("structure")
            if isinstance(technical.get("structure"), Mapping)
            else {}
        )
        event = (
            structure.get("last_event")
            if isinstance(structure.get("last_event"), Mapping)
            else {}
        )
        if ltf_causal_verified and cutoff is not None and structure:
            timeframes[timeframe] = {
                "timeframe": timeframe,
                "availability": "AVAILABLE",
                "status": "AVAILABLE",
                "source": MODEL,
                "market_data_as_of": _iso(as_of),
                "closed_bar_cutoff": _iso(cutoff),
                "causal_boundary_verified": True,
                "latest_high_label": _label(structure, "latest_high"),
                "latest_low_label": _label(structure, "latest_low"),
                "bias": structure.get("bias"),
                "last_event_kind": event.get("kind"),
                "last_event_direction": event.get("direction"),
                "last_event_level": event.get("level"),
                "last_close": technical.get("last_close"),
                "ema13": technical.get("ema13"),
                "ema13_hold_bars": technical.get("ema13_hold_bars"),
                "support_resistance": {
                    "owner": "M10_SUPPORT_RESISTANCE_GEOMETRY",
                    "scope": "MERGED_5M_15M_AT_ROW_LEVEL",
                },
            }
        else:
            timeframes[timeframe] = _unavailable_timeframe(
                timeframe,
                ltf_error or "M10_LTF_STRUCTURE_UNAVAILABLE",
                source=MODEL,
            )

    timeframes["1w"] = _unavailable_timeframe(
        "1w",
        "M10_OWNER_DOES_NOT_PUBLISH_1W_STRUCTURE",
        source=MODEL,
    )
    timeframes["1m"] = _unavailable_timeframe(
        "1m",
        "M10_OWNER_DOES_NOT_PUBLISH_1M_STRUCTURE",
        source=MODEL,
    )

    ordered = {tf: timeframes[tf] for tf in M10_MTF_TIMEFRAMES}
    return {
        "model": "SPOT_V4_M10_MULTI_TIMEFRAME_STRUCTURE_V1",
        "schema_version": "1.0.0",
        "market_data_as_of": _iso(as_of),
        "timeframes": ordered,
        "available_timeframes": [
            tf for tf, payload in ordered.items()
            if payload.get("availability") == "AVAILABLE"
        ],
        "unavailable_timeframes": [
            tf for tf, payload in ordered.items()
            if payload.get("availability") == "UNAVAILABLE"
        ],
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "lane_mutation": False,
        "generation_mutation": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }


def _resistance_entry_gate(
    *,
    by_timeframe: Mapping[str, Mapping[str, Any]],
    merged: Mapping[str, Any],
    reference: float,
) -> dict[str, Any]:
    nearest = (
        merged.get("nearest_resistance")
        if isinstance(merged.get("nearest_resistance"), Mapping)
        else None
    )
    inside = bool(merged.get("inside_active_resistance"))
    room_pct = _float(merged.get("nearest_resistance_room_pct"))

    gate: dict[str, Any] = {
        "policy": "CAUSAL_ACTIVE_RESISTANCE_ENTRY_GATE_V1",
        "gate_pass": True,
        "state": "CLEAR_NO_ACTIVE_RESISTANCE_CONFLICT",
        "inside_active_resistance": inside,
        "nearest_resistance": dict(nearest) if nearest else None,
        "nearest_resistance_room_pct": room_pct,
        "accepted_breakout_or_reclaim": False,
        "acceptance_mode": None,
        "role_reversal_resistance": bool(
            nearest and nearest.get("role_reversed_from")
        ),
    }

    if inside:
        gate["gate_pass"] = False
        gate["state"] = "WAIT_INSIDE_ACTIVE_RESISTANCE"
        gate["reason"] = (
            "ROLE_REVERSAL_RESISTANCE"
            if gate["role_reversal_resistance"]
            else "ACTIVE_RESISTANCE_CONTAINMENT"
        )
        return gate

    # A touch/wick rejection on the latest closed bar is not a breakout.
    if nearest:
        tf = str(nearest.get("timeframe") or "")
        payload = by_timeframe.get(tf) if isinstance(by_timeframe.get(tf), Mapping) else {}
        latest_at = payload.get("latest_at")
        last_touch_at = nearest.get("last_touch_at")
        bottom = _float(nearest.get("bottom"))
        if (
            latest_at
            and last_touch_at
            and str(latest_at) == str(last_touch_at)
            and bottom is not None
            and reference < bottom
        ):
            gate["gate_pass"] = False
            gate["state"] = "WAIT_RESISTANCE_REJECTION_RECLAIM"
            gate["reason"] = (
                "WICK_REJECTION"
                if int(nearest.get("sweep_episodes") or 0) > 0
                else "TOUCH_REJECTION"
            )
            return gate

    # A broken resistance becomes support in the existing S/R engine. Use that
    # role reversal as causal breakout/reclaim evidence; do not invent a new
    # fixed retest depth.
    reversal_supports: list[dict[str, Any]] = []
    for payload in by_timeframe.values():
        if not isinstance(payload, Mapping):
            continue
        for zone in payload.get("zones") or []:
            if not isinstance(zone, Mapping):
                continue
            if (
                zone.get("state") == "ACTIVE"
                and zone.get("direction") == "SUPPORT"
                and zone.get("role_reversed_from")
            ):
                top = _float(zone.get("top"))
                bottom = _float(zone.get("bottom"))
                if top is not None and bottom is not None and reference > bottom:
                    reversal_supports.append(dict(zone))
    reversal_supports.sort(
        key=lambda z: (
            -min(_float(z.get("top")) or 0.0, reference),
            -(_float(z.get("strength_score")) or 0.0),
        )
    )
    if reversal_supports:
        support = reversal_supports[0]
        top = _float(support.get("top"))
        accepted_retest = support.get("accepted_retest") is True
        maturity_pass = support.get("maturity_pass") is True
        duration_bars = int(support.get("duration_bars") or 0)
        if accepted_retest and maturity_pass:
            gate["state"] = "BREAKOUT_RETEST_ACCEPTED"
            gate["accepted_breakout_or_reclaim"] = True
            gate["acceptance_mode"] = "ROLE_REVERSAL_RETEST_HOLD"
            gate["accepted_support"] = support
        elif top is not None and reference > top and duration_bars >= 1:
            gate["state"] = "SHALLOW_BREAKOUT_HOLD_ACCEPTED"
            gate["accepted_breakout_or_reclaim"] = True
            gate["acceptance_mode"] = "ROLE_REVERSAL_SHALLOW_HOLD"
            gate["accepted_support"] = support
        else:
            gate["gate_pass"] = False
            gate["state"] = "WAIT_BREAKOUT_ACCEPTANCE"
            gate["reason"] = "ROLE_REVERSAL_NOT_YET_ACCEPTED"
            gate["accepted_support"] = support
    return gate


def _support_resistance_geometry(
    *,
    frame5: Any,
    frame15: Any,
    reference: float | None,
    as_of: datetime,
) -> dict[str, Any]:
    if reference is None or reference <= 0:
        return {
            "available": False,
            "causal_boundary_verified": False,
            "reason": "ENTRY_REFERENCE_INVALID",
        }
    by_tf = {
        "5m": snr.build_zones_for_frame(frame5, timeframe="5m"),
        "15m": snr.build_zones_for_frame(frame15, timeframe="15m"),
    }
    merged = snr.recompute_support_resistance(
        by_tf,
        entry_reference=reference,
    )
    nearest_resistance = (
        merged.get("nearest_resistance")
        if isinstance(merged.get("nearest_resistance"), Mapping)
        else None
    )
    short_invalid = None
    short_buffer = None
    if nearest_resistance:
        tf = str(nearest_resistance.get("timeframe") or "")
        atr_value = _float((by_tf.get(tf) or {}).get("atr"))
        top = _float(nearest_resistance.get("top"))
        if atr_value is not None and top is not None and atr_value >= 0:
            short_buffer = atr_value * float(
                snr.CONFIG.get("SNR_INVALIDATION_BUFFER_ATR_MULT", 0.25)
            )
            short_invalid = top + short_buffer
    resistance_entry_gate = _resistance_entry_gate(
        by_timeframe=by_tf,
        merged=merged,
        reference=reference,
    )
    return {
        "schema_version": "1.1.0",
        "policy": "SNR_STRUCTURAL_BUFFER_AT_GENERATION_BOUNDARY_V1",
        "market_data_as_of": _iso(as_of),
        "entry_reference": reference,
        "available": bool(merged.get("available")),
        "causal_boundary_verified": True,
        "nearest_support": merged.get("nearest_support"),
        "nearest_resistance": merged.get("nearest_resistance"),
        "inside_active_resistance": merged.get("inside_active_resistance"),
        "nearest_resistance_room_pct": merged.get("nearest_resistance_room_pct"),
        "room_gate_pass": merged.get("room_gate_pass"),
        "resistance_entry_gate": resistance_entry_gate,
        "support_maturity_gate_pass": merged.get("support_maturity_gate_pass"),
        "structural_invalid_long": merged.get("structural_invalid"),
        "structural_invalid_short": (
            round(short_invalid, 10) if short_invalid is not None else None
        ),
        "long_invalidation_buffer": merged.get("invalidation_buffer"),
        "short_invalidation_buffer": (
            round(short_buffer, 10) if short_buffer is not None else None
        ),
        "source_policy": merged.get("policy"),
    }



# Opt-in, offline M10 Fibonacci research adapter; no extra production klines.
M10_FIB_SHADOW_MODEL = "SPOT_V4_M10_FIB15M_SHADOW_EVIDENCE_V1"


def build_m10_fib15m_shadow_evidence(
    *, frame15: Any, as_of: Any, opportunity_id: str,
    generation_id: str, symbol: str, market_context_id: str | None = None,
) -> dict[str, Any]:
    """Confirm bullish CHoCH -> BOS on 300 closed 15m bars, with pivot chronology."""
    at = _parse_dt(as_of)
    base = {
        "model": M10_FIB_SHADOW_MODEL, "status": "UNAVAILABLE",
        "opportunity_id": opportunity_id, "generation_id": generation_id,
        "symbol": symbol, "market_context_id": market_context_id,
        "decision_authority": "NONE", "execution_effect": "NONE",
        "ready_mutation": False, "production_target_mutation": False,
    }
    def wait(reason: str) -> dict[str, Any]:
        return {**base, "reason": reason}
    if at is None or not opportunity_id or not generation_id or not symbol:
        return wait("IDENTITY_OR_CUTOFF_MISSING")
    if frame15 is None or getattr(frame15, "empty", True) or len(frame15) < 300:
        return wait("INSUFFICIENT_300_CLOSED_15M")
    if "close_time" not in frame15.columns:
        return wait("CLOSE_TIME_MISSING")
    frame = frame15.tail(300).copy().reset_index(drop=True)
    times = [_parse_dt(t) for t in frame["close_time"]]
    if any(t is None or t > at for t in times):
        return wait("FUTURE_OR_INVALID_15M_BAR")
    if any((b - a).total_seconds() != 900 for a, b in zip(times, times[1:])):
        return wait("NONCONTIGUOUS_15M_BARS")
    from screener_v33.smc import confirmed_pivots
    events = structure_events(frame, left=3, right=2)
    if (events.get("fresh_bullish_choch_then_bos") is not True
            or events.get("bias") != "BULLISH"):
        return wait("NO_ACTIVE_BULLISH_CHOCH_BOS")
    choch = events.get("bullish_choch")
    bos = events.get("bullish_bos_after_choch")
    if not isinstance(choch, Mapping) or not isinstance(bos, Mapping):
        return wait("MISSING_CHOCH_BOS_EVENTS")
    if not (choch.get("direction") == bos.get("direction") == "BULLISH"
            and choch.get("kind") == "CHOCH" and bos.get("kind") == "BOS"
            and int(choch["event_index"]) < int(bos["event_index"])):
        return wait("INVALID_CHOCH_BOS_SEQUENCE")
    highs, lows = confirmed_pivots(frame, left=3, right=2)
    high = next((h for h in highs if h.index == bos["pivot_index"]
                 and h.confirmed_index < bos["event_index"]), None)
    if high is None:
        return wait("BROKEN_HIGH_NOT_CONFIRMED")
    low = next((l for l in reversed(lows) if l.index < high.index
                and l.confirmed_index < bos["event_index"]
                and l.price < high.price), None)
    if low is None:
        return wait("PRE_BOS_LOW_NOT_CONFIRMED")
    low_at, high_at = _parse_dt(low.time), _parse_dt(high.time)
    lc, hc = _parse_dt(low.confirmed_at), _parse_dt(high.confirmed_at)
    ba, ca = _parse_dt(bos.get("event_at")), _parse_dt(choch.get("event_at"))
    if None in (low_at, high_at, lc, hc, ba, ca):
        return wait("PIVOT_EVENT_TIMESTAMPS_MISSING")
    if not (low_at < high_at <= hc < ba <= times[-1] <= at
            and lc < ba and ca < ba):
        return wait("PIVOT_BOS_CHRONOLOGY_INVALID")
    return {
        **base, "status": "AVAILABLE",
        "market_data_as_of": _iso(times[-1]),
        "resistance_zones": [],  # Actual point-in-time S/R must be bound separately.
        "swing": {
            "source_model": "M10_CONFIRMED_SMC_SWING", "timeframe": "15m",
            "bos_confirmed": True, "causal_boundary_verified": True,
            "closed_15m_candle_count": 300,
            "low": low.price, "high": high.price,
            "low_at": _iso(low_at), "high_at": _iso(high_at),
            "low_confirmed_at": _iso(lc), "high_confirmed_at": _iso(hc),
            "choch_at": _iso(ca), "bos_at": _iso(ba),
            "market_data_as_of": _iso(times[-1]),
            "bos_pivot_index": high.index,
            "bos_event_index": int(bos["event_index"]),
        },
    }


def _risk_pct(reference: float | None, anchor: float | None) -> float | None:
    if reference in (None, 0) or anchor is None:
        return None
    return (reference - anchor) / reference * 100.0


def _snapshot_id(opportunity_id: str, market_context_id: str) -> str:
    raw = f"{MODEL}|{opportunity_id}|{market_context_id}".encode("utf-8")
    return "INV-" + hashlib.sha256(raw).hexdigest()[:20]


def _latest_close_time(frame: Any) -> datetime | None:
    if frame is None or getattr(frame, "empty", True) or "close_time" not in frame.columns:
        return None
    value = frame["close_time"].iloc[-1]
    if hasattr(value, "to_pydatetime"):
        value = value.to_pydatetime()
    return _parse_dt(value)


def _verify_frame_cutoff(frame: Any, as_of: datetime, label: str) -> None:
    stamp = _latest_close_time(frame)
    if stamp is None:
        raise ValueError(f"PHASE3_FRAME_CUTOFF_MISSING:{label}")
    if stamp > as_of:
        raise ValueError(f"PHASE3_FUTURE_BAR:{label}")


def _anchor(chain: Mapping[str, Any], timeframe: str) -> dict[str, Any] | None:
    latest = chain.get("latest_low")
    if not isinstance(latest, Mapping):
        return None
    price = _float(latest.get("price"))
    if price is None:
        return None
    return {
        "timeframe": timeframe,
        "price": price,
        "label": latest.get("label"),
        "pivot_at": latest.get("time"),
        "confirmed_at": latest.get("confirmed_at"),
        "policy": chain.get("policy"),
    }


def _guard_band(risk_pct: float | None) -> str:
    if risk_pct is None or risk_pct < 0:
        return "NOT_EVALUABLE"
    for ceiling, label in MICRO_GUARD_BANDS:
        if risk_pct <= ceiling:
            return label
    return "CLEAR"


def _research_disposition(
    *,
    context_complete: bool,
    generation_anchor: Mapping[str, Any] | None,
    thesis_anchor: Mapping[str, Any] | None,
    reference: float | None,
    generation_risk: float | None,
    thesis_risk: float | None,
) -> str:
    if not context_complete:
        return "WAIT_CONTEXT"
    if reference is None:
        return "WAIT_REFERENCE_PRICE"
    if generation_anchor is None or thesis_anchor is None:
        return "WAIT_STRUCTURE"
    if generation_risk is None or thesis_risk is None:
        return "WAIT_GEOMETRY"
    if generation_risk <= 0 or thesis_risk <= 0:
        return "ANCHOR_NOT_BELOW_REFERENCE"
    guard = _guard_band(generation_risk)
    if guard != "CLEAR":
        if thesis_risk <= RESEARCH_THESIS_RISK_CEILING_PCT:
            return "DEEPER_STRUCTURAL_ANCHOR_CANDIDATE"
        return "WAIT_RETEST_CANDIDATE"
    if thesis_risk > RESEARCH_THESIS_RISK_CEILING_PCT:
        return "WAIT_RETEST_CANDIDATE"
    return "GENERATION_ANCHOR_ACCEPTABLE_CANDIDATE"


def _recovery_to_generation_gate(
    *,
    base_disposition: str,
    micro_guard_state: str,
    execution_readiness: Mapping[str, Any],
    support_resistance_geometry: Mapping[str, Any],
    momentum_flow_guard: Mapping[str, Any],
) -> dict[str, Any]:
    """Bridge a proven current recovery without converting the 3% research ceiling into authority.

    The 3% thesis-risk ceiling is documented as research telemetry only.  Before
    this repair it could nevertheless make WAIT_RETEST_CANDIDATE terminal for
    M14 even after S4/S5/S6 had all recovered.  This gate is deliberately
    narrow: only already-causal current admission evidence may supersede that
    research-only wait.  M14 freshness, anti-chase, M18/M19 and READY gates
    remain downstream and unchanged.
    """
    execution = dict(execution_readiness or {})
    geometry = dict(support_resistance_geometry or {})
    resistance = (
        dict(geometry.get("resistance_entry_gate") or {})
        if isinstance(geometry.get("resistance_entry_gate"), Mapping)
        else {}
    )
    momentum = dict(momentum_flow_guard or {})
    failures: list[str] = []
    allowed_modes = {"NORMAL_RETEST", "SHALLOW_ACCEPTANCE", "REACCELERATION"}

    if base_disposition != "WAIT_RETEST_CANDIDATE":
        failures.append("BASE_DISPOSITION_NOT_WAIT_RETEST")
    if micro_guard_state != "CLEAR":
        failures.append("MICRO_GUARD_NOT_CLEAR")
    if execution.get("causal_boundary_verified") is not True:
        failures.append("EXECUTION_EVIDENCE_NONCAUSAL")
    if execution.get("gate_pass") is not True:
        failures.append("EXECUTION_READINESS_NOT_READY")
    if str(execution.get("mode") or "") not in allowed_modes:
        failures.append("EXECUTION_MODE_NOT_RECOVERY_MODE")
    if geometry.get("causal_boundary_verified") is not True:
        failures.append("CURRENT_SNR_NONCAUSAL")
    if resistance.get("gate_pass") is not True:
        failures.append("ACTIVE_RESISTANCE_NOT_CLEARED")
    if momentum.get("closed_bar_only") is not True:
        failures.append("MOMENTUM_FLOW_NONCLOSED_BAR")
    if momentum.get("gate_pass") is not True:
        failures.append("MOMENTUM_FLOW_NOT_READY")

    gate_pass = not failures
    return {
        "policy": "M13_RECOVERY_TO_GENERATION_V1",
        "gate_pass": gate_pass,
        "state": (
            "RECOVERY_CONFIRMED_FOR_GENERATION"
            if gate_pass
            else "RECOVERY_NOT_CONFIRMED_FOR_GENERATION"
        ),
        "base_research_disposition": base_disposition,
        "effective_research_disposition": (
            "GENERATION_ANCHOR_ACCEPTABLE_CANDIDATE"
            if gate_pass
            else base_disposition
        ),
        "micro_guard_state": micro_guard_state,
        "execution_state": execution.get("state"),
        "execution_mode": execution.get("mode"),
        "resistance_state": resistance.get("state"),
        "momentum_flow_state": momentum.get("state"),
        "failure_reasons": failures,
        "research_thesis_ceiling_override_only": True,
        "generation_freshness_still_owned_by_m14": True,
        "final_entry_and_ready_gates_unchanged": True,
    }


def _compact_points(chain: Mapping[str, Any], limit: int = 8) -> list[dict[str, Any]]:
    points = chain.get("points")
    if not isinstance(points, list):
        return []
    result: list[dict[str, Any]] = []
    for point in points[-limit:]:
        if not isinstance(point, Mapping):
            continue
        result.append(
            {
                "kind": point.get("kind"),
                "label": point.get("label"),
                "price": point.get("price"),
                "time": point.get("time"),
                "confirmed_at": point.get("confirmed_at"),
            }
        )
    return result


def _build_one(
    *,
    context: Mapping[str, Any],
    client: Any,
    as_of: datetime,
) -> dict[str, Any]:
    opportunity_id = str(context.get("opportunity_id") or "")
    market_context_id = str(context.get("market_context_id") or "")
    symbol = str(context.get("symbol") or "").upper().strip()
    base = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "invalidation_research_id": _snapshot_id(opportunity_id, market_context_id),
        "opportunity_id": opportunity_id,
        "market_context_id": market_context_id,
        "symbol": symbol,
        "side": context.get("side"),
        "source_class": context.get("source_class"),
        "sources": list(context.get("sources") or []),
        "market_context_observed_at": context.get("observed_at"),
        "market_data_as_of": _iso(as_of),
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "shadow_only": True,
        "retrospective_join": False,
        "future_source_read": False,
        "outcome_source_read": False,
        "opportunity_mutation": False,
        "market_context_mutation": False,
        "strategy_mutation": False,
        "entry_mutation": False,
        "invalidation_mutation": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }
    if not opportunity_id or not market_context_id or not symbol:
        return {
            **base,
            "geometry_complete": False,
            "causal_boundary_verified": False,
            "error_code": "PHASE3_IDENTITY_OR_SYMBOL_MISSING",
            "research_disposition": "WAIT_INTEGRITY",
        }

    context_complete = bool(context.get("context_complete"))
    causal_context = bool(context.get("causal_boundary_verified"))
    coin = context.get("coin_context") if isinstance(context.get("coin_context"), Mapping) else {}
    reference = _float(coin.get("latest_closed_5m_price"))
    if not context_complete or not causal_context:
        return {
            **base,
            "entry_reference_observed": reference,
            "context_complete": context_complete,
            "geometry_complete": False,
            "causal_boundary_verified": False,
            "error_code": "PHASE3_UPSTREAM_CONTEXT_INCOMPLETE",
            "research_disposition": "WAIT_CONTEXT",
        }

    try:
        import pandas as pd

        stamp = pd.Timestamp(as_of)
        frame5 = client.get_klines(symbol, "5m", 120, as_of=stamp)
        frame15 = client.get_klines(symbol, "15m", 120, as_of=stamp)
        _verify_frame_cutoff(frame5, as_of, "5m")
        _verify_frame_cutoff(frame15, as_of, "15m")

        chain5 = alternating_swing_chain(frame5, left=2, right=2)
        chain15 = alternating_swing_chain(frame15, left=3, right=2)
        events5 = structure_events(frame5, left=2, right=2)
        events15 = structure_events(frame15, left=3, right=2)
        generation_anchor = _anchor(chain5, "5m")
        thesis_anchor = _anchor(chain15, "15m")
        support_resistance_geometry = _support_resistance_geometry(
            frame5=frame5,
            frame15=frame15,
            reference=reference,
            as_of=as_of,
        )

        technical5 = _technical_execution_snapshot(
            frame=frame5,
            chain=chain5,
            events=events5,
        )
        technical15 = _technical_execution_snapshot(
            frame=frame15,
            chain=chain15,
            events=events15,
        )
        cutoff5 = _latest_close_time(frame5)
        cutoff15 = _latest_close_time(frame15)
        try:
            native_htf_structure = build_native_htf_structure(
                client=client,
                symbol=symbol,
                as_of=as_of,
                include_pattern_evidence=False,
            )
        except Exception as htf_exc:
            native_htf_structure = {
                "model": "SPOT_V4_NATIVE_HTF_STRUCTURE_V1",
                "status": "WAIT_HTF_STRUCTURE_BUILD_ERROR",
                "complete": False,
                "causal_boundary_verified": False,
                "timeframes": {},
                "error": f"{type(htf_exc).__name__}:{htf_exc}",
                "decision_authority": "NONE",
                "execution_effect": "NONE",
            }
        momentum5 = _momentum_snapshot(frame5)
        momentum15 = _momentum_snapshot(frame15)
        flow_snapshot = _flow_snapshot(frame5)
        relative_strength = (
            context.get("relative_strength")
            if isinstance(context.get("relative_strength"), Mapping)
            else {}
        )
        momentum_flow_guard = _classify_momentum_flow_guard(
            momentum5=momentum5,
            momentum15=momentum15,
            flow=flow_snapshot,
            relative_strength=relative_strength,
        )
        execution_readiness = _classify_execution_readiness_snapshot(
            tf5=technical5,
            tf15=technical15,
            resistance_gate=support_resistance_geometry.get("resistance_entry_gate"),
            causal_boundary_verified=True,
        )

        generation_risk = _risk_pct(
            reference,
            _float(generation_anchor.get("price")) if generation_anchor else None,
        )
        thesis_risk = _risk_pct(
            reference,
            _float(thesis_anchor.get("price")) if thesis_anchor else None,
        )
        guard = _guard_band(generation_risk)
        base_disposition = _research_disposition(
            context_complete=context_complete,
            generation_anchor=generation_anchor,
            thesis_anchor=thesis_anchor,
            reference=reference,
            generation_risk=generation_risk,
            thesis_risk=thesis_risk,
        )
        recovery_to_generation_gate = _recovery_to_generation_gate(
            base_disposition=base_disposition,
            micro_guard_state=guard,
            execution_readiness=execution_readiness,
            support_resistance_geometry=support_resistance_geometry,
            momentum_flow_guard=momentum_flow_guard,
        )
        disposition = str(
            recovery_to_generation_gate["effective_research_disposition"]
        )
        geometry_complete = bool(
            reference is not None
            and generation_anchor is not None
            and thesis_anchor is not None
            and generation_risk is not None
            and thesis_risk is not None
            and generation_risk > 0
            and thesis_risk > 0
        )
        error_code = None
        causal_verified = True
    except Exception as exc:
        chain5 = {}
        chain15 = {}
        events5 = {}
        events15 = {}
        technical5 = {}
        technical15 = {}
        cutoff5 = None
        cutoff15 = None
        native_htf_structure = {
            "model": "SPOT_V4_NATIVE_HTF_STRUCTURE_V1",
            "status": "WAIT_M10_LTF_BUILD_FAILED",
            "complete": False,
            "causal_boundary_verified": False,
            "timeframes": {},
            "error": f"{type(exc).__name__}:{exc}",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }
        execution_readiness = {
            "policy": "ADAPTIVE_15M_5M_EXECUTION_READINESS_V1",
            "gate_pass": False,
            "state": "WAIT_NONCAUSAL_EXECUTION_EVIDENCE",
            "causal_boundary_verified": False,
        }
        momentum_flow_guard = {
            "policy": "FRESH_ENTRY_MOMENTUM_FLOW_GUARD_V1",
            "gate_pass": False,
            "state": "WAIT_MOMENTUM_EVIDENCE_MISSING",
            "closed_bar_only": True,
        }
        generation_anchor = None
        thesis_anchor = None
        support_resistance_geometry = {
            "available": False,
            "causal_boundary_verified": False,
            "reason": f"{type(exc).__name__}:{exc}",
        }
        generation_risk = None
        thesis_risk = None
        guard = "NOT_EVALUABLE"
        base_disposition = "WAIT_STRUCTURE"
        recovery_to_generation_gate = {
            "policy": "M13_RECOVERY_TO_GENERATION_V1",
            "gate_pass": False,
            "state": "RECOVERY_NOT_CONFIRMED_FOR_GENERATION",
            "base_research_disposition": base_disposition,
            "effective_research_disposition": base_disposition,
            "micro_guard_state": guard,
            "execution_state": execution_readiness.get("state"),
            "execution_mode": None,
            "resistance_state": None,
            "momentum_flow_state": momentum_flow_guard.get("state"),
            "failure_reasons": ["PHASE3_BUILD_ERROR"],
            "research_thesis_ceiling_override_only": True,
            "generation_freshness_still_owned_by_m14": True,
            "final_entry_and_ready_gates_unchanged": True,
        }
        disposition = base_disposition
        geometry_complete = False
        error_code = f"{type(exc).__name__}:{exc}"
        causal_verified = False

    multi_timeframe_structure = _multi_timeframe_structure_snapshot(
        technical5=technical5,
        technical15=technical15,
        native_htf_structure=native_htf_structure,
        cutoff5=cutoff5,
        cutoff15=cutoff15,
        as_of=as_of,
        ltf_causal_verified=causal_verified,
        ltf_error=error_code,
    )

    return {
        **base,
        "entry_reference_observed": reference,
        "generation_invalidation": {
            "scope": "GENERATION",
            "timeframe": "5m",
            "anchor": generation_anchor,
            "risk_pct_from_reference": generation_risk,
            "canonical_sl": False,
        },
        "thesis_invalidation": {
            "scope": "THESIS",
            "timeframe": "15m",
            "anchor": thesis_anchor,
            "risk_pct_from_reference": thesis_risk,
            "canonical_sl": False,
        },
        "support_resistance_geometry": support_resistance_geometry,
        "execution_readiness": execution_readiness,
        "momentum_flow_guard": momentum_flow_guard,
        "multi_timeframe_structure": multi_timeframe_structure,
        "micro_invalidation_guard": {
            "state": guard,
            "research_bands_pct": [0.50, 0.75, 1.00, 1.25],
            "generation_risk_pct": generation_risk,
            "canonical_threshold": False,
        },
        "wait_retest_candidate": disposition == "WAIT_RETEST_CANDIDATE",
        "deeper_structural_anchor_candidate": (
            disposition == "DEEPER_STRUCTURAL_ANCHOR_CANDIDATE"
        ),
        "research_thesis_risk_ceiling_pct": RESEARCH_THESIS_RISK_CEILING_PCT,
        "base_research_disposition": base_disposition,
        "recovery_to_generation_gate": recovery_to_generation_gate,
        "research_disposition": disposition,
        "structure": {
            "5m": {
                "policy": chain5.get("policy"),
                "retained_pivot_count": chain5.get("retained_pivot_count"),
                "latest_points": _compact_points(chain5),
            },
            "15m": {
                "policy": chain15.get("policy"),
                "retained_pivot_count": chain15.get("retained_pivot_count"),
                "latest_points": _compact_points(chain15),
            },
        },
        "source_cutoffs": {
            "1d_closed_bar_cutoff_at": (
                (native_htf_structure.get("closed_bar_cutoffs") or {}).get("1d")
                if isinstance(native_htf_structure.get("closed_bar_cutoffs"), Mapping)
                else None
            ),
            "4h_closed_bar_cutoff_at": (
                (native_htf_structure.get("closed_bar_cutoffs") or {}).get("4h")
                if isinstance(native_htf_structure.get("closed_bar_cutoffs"), Mapping)
                else None
            ),
            "1h_closed_bar_cutoff_at": (
                (native_htf_structure.get("closed_bar_cutoffs") or {}).get("1h")
                if isinstance(native_htf_structure.get("closed_bar_cutoffs"), Mapping)
                else None
            ),
            "15m_closed_bar_cutoff_at": (
                _iso(cutoff15) if causal_verified and cutoff15 is not None else None
            ),
            "5m_closed_bar_cutoff_at": (
                _iso(cutoff5) if causal_verified and cutoff5 is not None else None
            ),
        },
        "geometry_complete": geometry_complete,
        "causal_boundary_verified": causal_verified,
        "error_code": error_code,
    }


def build_invalidation_registry(
    *,
    market_context_state: Mapping[str, Any],
    client: Any,
    evaluated_at: Any = None,
    upstream_max_age_minutes: float = 15.0,
    max_workers: int = 8,
) -> dict[str, Any]:
    if str(market_context_state.get("model") or "") != UPSTREAM_MODEL:
        raise ValueError("UNIFIED_MARKET_CONTEXT_MODEL_MISMATCH")

    source_observed = _parse_dt(market_context_state.get("observed_at"))
    if source_observed is None:
        raise ValueError("UNIFIED_MARKET_CONTEXT_OBSERVED_AT_INVALID")
    evaluated = _parse_dt(evaluated_at) or datetime.now(UTC)
    age_seconds = (evaluated - source_observed).total_seconds()
    if age_seconds < -1.0:
        raise ValueError("UNIFIED_MARKET_CONTEXT_FROM_FUTURE")
    if age_seconds > float(upstream_max_age_minutes) * 60.0:
        raise ValueError("UNIFIED_MARKET_CONTEXT_SOURCE_STALE")

    contexts = [
        row
        for row in (market_context_state.get("contexts") or [])
        if isinstance(row, Mapping)
    ]
    expected = (market_context_state.get("counts") or {}).get("opportunities")
    if expected is not None and int(expected) != len(contexts):
        raise ValueError("UNIFIED_MARKET_CONTEXT_COUNT_MISMATCH")

    ids = [str(row.get("opportunity_id") or "") for row in contexts]
    if any(not value for value in ids):
        raise ValueError("UNIFIED_MARKET_CONTEXT_OPPORTUNITY_ID_MISSING")
    if len(ids) != len(set(ids)):
        raise ValueError("UNIFIED_MARKET_CONTEXT_OPPORTUNITY_ID_DUPLICATE")

    def worker(row: Mapping[str, Any]) -> dict[str, Any]:
        return _build_one(context=row, client=client, as_of=source_observed)

    if contexts:
        with ThreadPoolExecutor(max_workers=min(max_workers, len(contexts))) as pool:
            rows = list(pool.map(worker, contexts))
    else:
        rows = []

    rows.sort(key=lambda row: (str(row.get("symbol") or ""), row["opportunity_id"]))
    complete = sum(bool(row.get("geometry_complete")) for row in rows)
    htf_complete = sum(
        all(
            (((row.get("multi_timeframe_structure") or {}).get("timeframes") or {}).get(tf) or {}).get("availability")
            == "AVAILABLE"
            for tf in ("1d", "4h", "1h")
        )
        for row in rows
    )
    dispositions = Counter(str(row.get("research_disposition") or "UNKNOWN") for row in rows)
    guards = Counter(
        str((row.get("micro_invalidation_guard") or {}).get("state") or "UNKNOWN")
        for row in rows
    )
    errors = Counter(str(row.get("error_code")) for row in rows if row.get("error_code"))

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(evaluated),
        "market_data_as_of": _iso(source_observed),
        "upstream": {
            "model": UPSTREAM_MODEL,
            "schema_version": market_context_state.get("schema_version"),
            "observed_at": _iso(source_observed),
            "source_snapshot_age_seconds": age_seconds,
            "opportunity_count": len(contexts),
        },
        "counts": {
            "opportunities": len(rows),
            "geometry_complete": complete,
            "geometry_incomplete": len(rows) - complete,
            "htf_structure_complete": htf_complete,
            "htf_structure_incomplete": len(rows) - htf_complete,
            "research_dispositions": dict(sorted(dispositions.items())),
            "micro_guard_states": dict(sorted(guards.items())),
            "errors": dict(sorted(errors.items())),
        },
        "invalidation_semantics": {
            "generation_scope": "LATEST_CONFIRMED_5M_SWING_LOW",
            "thesis_scope": "LATEST_CONFIRMED_15M_SWING_LOW",
            "micro_guard": "RESEARCH_TELEMETRY_ONLY",
            "wait_retest": "RESEARCH_CANDIDATE_ONLY",
            "stop_widening": "FORBIDDEN",
            "canonical_sl_change": False,
        },
        "opportunity_identity_preserved": True,
        "market_context_identity_preserved": True,
        "opportunity_mutation": OPPORTUNITY_MUTATION,
        "market_context_mutation": MARKET_CONTEXT_MUTATION,
        "strategy_mutation": STRATEGY_MUTATION,
        "entry_mutation": ENTRY_MUTATION,
        "invalidation_mutation": INVALIDATION_MUTATION,
        "ready_mutation": READY_MUTATION,
        "paper_mutation": PAPER_MUTATION,
        "telegram_mutation": TELEGRAM_MUTATION,
        "be_mutation": BE_MUTATION,
        "live_order_change": LIVE_ORDER_CHANGE,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "shadow_only": True,
        "contexts": rows,
    }


def _event_signature(row: Mapping[str, Any]) -> tuple[Any, ...]:
    generation = row.get("generation_invalidation")
    thesis = row.get("thesis_invalidation")
    guard = row.get("micro_invalidation_guard")
    generation_anchor = (
        generation.get("anchor") if isinstance(generation, Mapping) else None
    )
    thesis_anchor = thesis.get("anchor") if isinstance(thesis, Mapping) else None
    return (
        row.get("research_disposition"),
        guard.get("state") if isinstance(guard, Mapping) else None,
        generation_anchor.get("price") if isinstance(generation_anchor, Mapping) else None,
        thesis_anchor.get("price") if isinstance(thesis_anchor, Mapping) else None,
        bool(row.get("geometry_complete")),
        row.get("error_code"),
    )


def classify_invalidation_changes(
    prior_state: Mapping[str, Any] | None,
    current_state: Mapping[str, Any],
) -> list[dict[str, Any]]:
    prior = {
        str(row.get("opportunity_id")): row
        for row in ((prior_state or {}).get("contexts") or [])
        if isinstance(row, Mapping) and row.get("opportunity_id")
    }
    events: list[dict[str, Any]] = []
    for row in current_state.get("contexts") or []:
        if not isinstance(row, Mapping):
            continue
        opportunity_id = str(row.get("opportunity_id") or "")
        old = prior.get(opportunity_id)
        if old is None:
            event = "INVALIDATION_GEOMETRY_INITIALIZED"
        elif _event_signature(old) != _event_signature(row):
            event = "INVALIDATION_GEOMETRY_STATE_CHANGED"
        else:
            continue
        events.append(
            {
                "model": MODEL,
                "schema_version": SCHEMA_VERSION,
                "event": event,
                "evaluated_at": current_state.get("evaluated_at"),
                "opportunity_id": opportunity_id,
                "invalidation_research_id": row.get("invalidation_research_id"),
                # Additive owner provenance only: these values already exist
                # in the immutable Phase3 row. Never synthesize missing IDs,
                # replay old events or trigger events on context jitter.
                "market_context_id": row.get("market_context_id"),
                "market_context_observed_at": row.get("market_context_observed_at"),
                "market_data_as_of": row.get("market_data_as_of"),
                "symbol": row.get("symbol"),
                "research_disposition": row.get("research_disposition"),
                "micro_guard_state": (
                    (row.get("micro_invalidation_guard") or {}).get("state")
                ),
                "geometry_complete": bool(row.get("geometry_complete")),
                "error_code": row.get("error_code"),
                "decision_authority": DECISION_AUTHORITY,
                "execution_effect": EXECUTION_EFFECT,
            }
        )
    return events


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "build_invalidation_registry",
    "classify_invalidation_changes",
]
