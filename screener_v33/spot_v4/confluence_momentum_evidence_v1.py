from __future__ import annotations

"""Shadow adapter from SOP multi-TF momentum packet to Session-2 evidence."""

from typing import Any, Mapping

from screener_v33.spot_v4.confluence_evidence_contract_v1 import (
    validate_evidence_item,
    validate_exact_identity,
)
from screener_v33.spot_v4.sop_momentum_packet_v1 import REQUIRED_TFS

MODEL = "SPOT_V4_CONFLUENCE_MOMENTUM_EVIDENCE_ADAPTER_V1"
SCHEMA_VERSION = "1.0.0"
DECISION_AUTHORITY = "RESEARCH_SHADOW_ONLY"
EXECUTION_EFFECT = "NONE"

CONTEXT_TFS = {"D1", "12H", "8H", "6H"}


def _num(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _mechanical_state(row: Mapping[str, Any], side: str) -> tuple[str, str]:
    if row.get("candle_closed") is not True or row.get("status") not in {"COMPLETE", "PARTIAL"}:
        return "UNAVAILABLE", "MOMENTUM_CLOSED_CANDLE_DATA_UNAVAILABLE"
    line = _num(row.get("macd_line"))
    signal = _num(row.get("macd_signal"))
    hist = _num(row.get("macd_histogram"))
    slope = _num(row.get("macd_histogram_slope"))
    if None in {line, signal, hist, slope}:
        return "UNAVAILABLE", "MOMENTUM_MACD_FIELDS_PARTIAL"

    bullish_expand = line > signal and hist > 0 and slope >= 0
    bearish_expand = line < signal and hist < 0 and slope <= 0
    if side == "LONG":
        if bullish_expand:
            return "CONFIRM", "LONG_MACD_BULLISH_EXPANDING"
        if bearish_expand:
            return "CONTRADICT", "LONG_MACD_BEARISH_EXPANDING"
    else:
        if bearish_expand:
            return "CONFIRM", "SHORT_MACD_BEARISH_EXPANDING"
        if bullish_expand:
            return "CONTRADICT", "SHORT_MACD_BULLISH_EXPANDING"

    if (hist > 0 and slope < 0) or (hist < 0 and slope > 0):
        return "DEVELOPING", "MACD_MOMENTUM_COOLING_OR_RELOAD"
    return "NEUTRAL", "MACD_MOMENTUM_MIXED"


def adapt_momentum_packet(
    momentum_packet: Mapping[str, Any],
    *,
    identity: Mapping[str, Any],
    observed_at: Any,
) -> dict[str, Any]:
    exact = validate_exact_identity(identity)
    rows = momentum_packet.get("timeframes")
    if not isinstance(rows, Mapping):
        raise ValueError("CONFLUENCE_MOMENTUM_TIMEFRAMES_INVALID")

    evidence = []
    for tf in REQUIRED_TFS:
        row = rows.get(tf)
        if not isinstance(row, Mapping):
            raise ValueError(f"CONFLUENCE_MOMENTUM_TF_MISSING:{tf}")
        state, reason = _mechanical_state(row, exact["side"])
        role = "CONTEXT_RISK_MODIFIER" if tf in CONTEXT_TFS else "CONFIRMATION"
        freshness = "UNAVAILABLE" if state == "UNAVAILABLE" else "FRESH"
        evidence.append(validate_evidence_item({
            "evidence_name": "RSI_MACD_MOMENTUM",
            "source_owner": "SOP_ANALYSIS_DATA_PACKET_V2",
            "source_model": str(momentum_packet.get("model") or "SPOT_V4_SOP_MOMENTUM_PACKET_V1"),
            "source_schema_version": str(momentum_packet.get("schema_version") or "1.0.0"),
            "timeframe": tf,
            "source_event_at": row.get("source_event_at"),
            "observed_at": observed_at,
            "state": state,
            "role": role,
            "freshness_status": freshness,
            "causal_boundary_verified": row.get("candle_closed") is True,
            "future_source_read": False,
            "outcome_source_read": False,
            "reason": reason,
            "value": {
                "rsi14": row.get("rsi14"),
                "rsi_slope": row.get("rsi_slope"),
                "macd_line": row.get("macd_line"),
                "macd_signal": row.get("macd_signal"),
                "macd_histogram": row.get("macd_histogram"),
                "macd_histogram_prev": row.get("macd_histogram_prev"),
                "macd_histogram_slope": row.get("macd_histogram_slope"),
                "macd_zero_line_state": row.get("macd_zero_line_state"),
                "candle_closed": row.get("candle_closed"),
                "all_timeframes_must_agree": False,
            },
        }))

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "identity": exact,
        "evidence_items": evidence,
        "all_timeframes_must_agree": False,
        "score": None,
        "vote": None,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "shadow_only": True,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }


__all__ = ["MODEL", "SCHEMA_VERSION", "adapt_momentum_packet"]
