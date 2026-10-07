from __future__ import annotations

"""Shadow adapter from the preserved Trendline20 research engine to Session-2 evidence.

The Trendline20 calculation itself remains owned by
research.tv_trendline_snr_reference_v1. This module only normalizes the
already-calculated geometry by timeframe, maps it to the Session-2 evidence
vocabulary, and mirrors existing horizontal S/R descriptively.

It has no canonical READY, PAPER, Telegram, BE, or live-order authority.
"""

from copy import deepcopy
import math
from typing import Any, Mapping

from research.tv_trendline_snr_reference_v1 import (
    DEFAULT_PERIOD,
    TRENDLINE_MODEL,
    trendline20_close_body_reference,
)
from screener_v33.spot_v4.confluence_evidence_contract_v1 import (
    validate_evidence_item,
    validate_exact_identity,
)

MODEL = "SPOT_V4_CONFLUENCE_TRENDLINE_EVIDENCE_ADAPTER_V1"
SCHEMA_VERSION = "1.0.0"
DECISION_AUTHORITY = "RESEARCH_SHADOW_ONLY"
EXECUTION_EFFECT = "NONE"
EVIDENCE_ROLE = "CONFIRMATION"

SUPPORTED_TIMEFRAMES = frozenset({"4H", "1H", "15M", "5M"})
TF_MILLISECONDS = {
    "4H": 4 * 60 * 60 * 1000,
    "1H": 60 * 60 * 1000,
    "15M": 15 * 60 * 1000,
    "5M": 5 * 60 * 1000,
}

SAFETY = {
    "trendline_engine_reimplemented": False,
    "canonical_snr_replacement": False,
    "universal_hard_gate": False,
    "touch_equals_buy": False,
    "strategy_mutation": False,
    "profile_mutation": False,
    "entry_mutation": False,
    "invalidation_mutation": False,
    "target_mutation": False,
    "ready_mutation": False,
    "paper_mutation": False,
    "telegram_mutation": False,
    "be_mutation": False,
    "live_order_change": False,
}


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _line_state(price: float | None, line_price: float | None) -> str:
    if price is None or line_price is None:
        return "UNAVAILABLE"
    if price > line_price:
        return "ABOVE"
    if price < line_price:
        return "BELOW"
    return "AT"


def _normalized_slope(
    slope_price_per_ms: Any,
    *,
    timeframe: str,
    latest_price: float | None,
) -> float | None:
    slope = _float(slope_price_per_ms)
    if slope is None or latest_price in (None, 0):
        return None
    return slope * TF_MILLISECONDS[timeframe] / float(latest_price) * 100.0


def _trend_direction(
    upper_slope_pct_per_bar: float | None,
    lower_slope_pct_per_bar: float | None,
) -> str:
    upper = upper_slope_pct_per_bar
    lower = lower_slope_pct_per_bar
    if upper is None and lower is None:
        return "UNAVAILABLE"
    if upper is not None and lower is not None:
        if upper > 0 and lower > 0:
            return "ASCENDING_CHANNEL"
        if upper < 0 and lower < 0:
            return "DESCENDING_CHANNEL"
        if upper < 0 and lower > 0:
            return "COMPRESSION"
        if upper == 0 and lower == 0:
            return "FLAT"
        return "MIXED"
    if lower is not None:
        if lower > 0:
            return "ASCENDING_SUPPORT"
        if lower < 0:
            return "DESCENDING_SUPPORT"
        return "FLAT_SUPPORT"
    if upper is not None and upper > 0:
        return "ASCENDING_RESISTANCE"
    if upper is not None and upper < 0:
        return "DESCENDING_RESISTANCE"
    return "FLAT_RESISTANCE"


def _horizontal_snapshot(horizontal_snr: Mapping[str, Any] | None) -> dict[str, Any]:
    snr = horizontal_snr if isinstance(horizontal_snr, Mapping) else {}
    support = snr.get("nearest_support")
    resistance = snr.get("nearest_resistance")
    return {
        "source": "EXISTING_CANONICAL_HORIZONTAL_SNR",
        "nearest_support": deepcopy(support) if isinstance(support, Mapping) else None,
        "nearest_resistance": deepcopy(resistance) if isinstance(resistance, Mapping) else None,
        "inside_active_resistance": snr.get("inside_active_resistance"),
        "nearest_resistance_room_pct": snr.get("nearest_resistance_room_pct"),
        "room_threshold_pct": snr.get("room_threshold_pct"),
        "room_threshold_pass": snr.get("room_threshold_pass"),
        "room_gate_policy": snr.get("room_gate_policy"),
        "room_gate_pass": snr.get("room_gate_pass"),
        "support_maturity_gate_pass": snr.get("support_maturity_gate_pass"),
        "canonical_snr_replacement": False,
    }


def _classify_reference(
    reference: Mapping[str, Any],
    *,
    timeframe: str,
    side: str,
) -> dict[str, Any]:
    latest = _float(reference.get("latest_price"))
    upper = _float(reference.get("upper_tl_price_now"))
    lower = _float(reference.get("lower_tl_price_now"))
    upper_slope = _normalized_slope(
        reference.get("upper_tl_slope"),
        timeframe=timeframe,
        latest_price=latest,
    )
    lower_slope = _normalized_slope(
        reference.get("lower_tl_slope"),
        timeframe=timeframe,
        latest_price=latest,
    )

    upper_break = reference.get("upper_break_confirmed") is True
    upper_retest = reference.get("upper_retest_hold") is True
    lower_break = reference.get("lower_break_confirmed") is True
    lower_reclaim = reference.get("lower_reclaim_confirmed") is True

    upper_state = _line_state(latest, upper)
    lower_state = _line_state(latest, lower)

    long_ascending_support_hold = bool(
        lower is not None
        and lower_slope is not None
        and lower_slope > 0
        and lower_state in {"ABOVE", "AT"}
        and not (lower_break and not lower_reclaim)
    )
    short_descending_resistance_hold = bool(
        upper is not None
        and upper_slope is not None
        and upper_slope < 0
        and upper_state in {"BELOW", "AT"}
        and not upper_break
    )

    if side == "LONG":
        adverse = bool(lower_break and not lower_reclaim)
        supportive = bool(
            lower_reclaim
            or (upper_break and upper_retest)
            or long_ascending_support_hold
        )
        if adverse:
            state = "CONTRADICT"
            location_state = "BREAKDOWN"
            reason = "LONG_LOWER_TRENDLINE_BREAK_NOT_RECLAIMED"
        elif supportive:
            state = "CONFIRM"
            if lower_reclaim:
                location_state = "RECLAIM"
                reason = "LONG_LOWER_TRENDLINE_RECLAIM_CONFIRMED"
            elif upper_break and upper_retest:
                location_state = "RETEST_HOLD"
                reason = "LONG_UPPER_TRENDLINE_BREAK_RETEST_HOLD"
            else:
                location_state = "HOLD"
                reason = "LONG_ASCENDING_DYNAMIC_SUPPORT_HOLD"
        elif upper_break or lower_break:
            state = "DEVELOPING"
            location_state = "TOUCH" if upper_break else "BREAKDOWN"
            reason = "LONG_TRENDLINE_TRANSITION_DEVELOPING"
        else:
            state = "NEUTRAL"
            location_state = (
                "HOLD"
                if lower_state in {"ABOVE", "AT"} and lower is not None
                else "TOUCH"
            )
            reason = "LONG_TRENDLINE_GEOMETRY_NEUTRAL"
    else:
        adverse = bool((upper_break and upper_retest) or lower_reclaim)
        supportive = bool(
            (lower_break and not lower_reclaim)
            or short_descending_resistance_hold
        )
        if adverse:
            state = "CONTRADICT"
            if lower_reclaim:
                location_state = "RECLAIM"
                reason = "SHORT_LOWER_TRENDLINE_RECLAIM_AGAINST_THESIS"
            else:
                location_state = "RETEST_HOLD"
                reason = "SHORT_UPPER_BREAK_RETEST_HOLD_AGAINST_THESIS"
        elif supportive:
            state = "CONFIRM"
            if lower_break and not lower_reclaim:
                location_state = "BREAKDOWN"
                reason = "SHORT_LOWER_TRENDLINE_BREAK_CONFIRMED"
            else:
                location_state = "HOLD"
                reason = "SHORT_DESCENDING_DYNAMIC_RESISTANCE_HOLD"
        elif upper_break or lower_break:
            state = "DEVELOPING"
            location_state = "TOUCH"
            reason = "SHORT_TRENDLINE_TRANSITION_DEVELOPING"
        else:
            state = "NEUTRAL"
            location_state = (
                "HOLD"
                if upper_state in {"BELOW", "AT"} and upper is not None
                else "TOUCH"
            )
            reason = "SHORT_TRENDLINE_GEOMETRY_NEUTRAL"

    break_direction = (
        "BOTH"
        if upper_break and lower_break
        else "UPPER"
        if upper_break
        else "LOWER"
        if lower_break
        else None
    )

    return {
        "state": state,
        "reason": reason,
        "trendline_available": bool(reference.get("available")),
        "trend_direction": _trend_direction(upper_slope, lower_slope),
        "trend_slope_normalized_pct_per_bar": {
            "upper": round(upper_slope, 9) if upper_slope is not None else None,
            "lower": round(lower_slope, 9) if lower_slope is not None else None,
        },
        "upper_line_state": upper_state,
        "lower_line_state": lower_state,
        "supportive": supportive,
        "adverse": adverse,
        "break_confirmed": bool(upper_break or lower_break),
        "break_direction": break_direction,
        "upper_break_confirmed": upper_break,
        "lower_break_confirmed": lower_break,
        "reclaim_confirmed": lower_reclaim,
        "retest_hold": upper_retest,
        "failed_retest": None,
        "failed_retest_status": "UNAVAILABLE_IN_PRESERVED_REFERENCE_V1",
        "location_state": location_state,
        "distance_to_line_pct": {
            "upper": _float(reference.get("price_vs_upper_pct")),
            "lower": _float(reference.get("price_vs_lower_pct")),
        },
        "dynamic_support": {
            "price": lower,
            "state": lower_state,
            "slope_pct_per_bar": (
                round(lower_slope, 9) if lower_slope is not None else None
            ),
        } if lower is not None else None,
        "dynamic_resistance": {
            "price": upper,
            "state": upper_state,
            "slope_pct_per_bar": (
                round(upper_slope, 9) if upper_slope is not None else None
            ),
        } if upper is not None else None,
    }


def adapt_trendline_reference(
    reference: Mapping[str, Any],
    *,
    identity: Mapping[str, Any],
    timeframe: str,
    observed_at: Any,
    freshness_status: str = "FRESH",
    horizontal_snr: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    exact_identity = validate_exact_identity(identity)
    tf = str(timeframe or "").upper().strip()
    if tf not in SUPPORTED_TIMEFRAMES:
        raise ValueError("CONFLUENCE_TRENDLINE_TIMEFRAME_UNSUPPORTED")

    if str(reference.get("model") or "") != TRENDLINE_MODEL:
        raise ValueError("CONFLUENCE_TRENDLINE_REFERENCE_MODEL_MISMATCH")
    safety = reference.get("safety") if isinstance(reference.get("safety"), Mapping) else {}
    if str(safety.get("authority") or "") != "RESEARCH_ONLY":
        raise ValueError("CONFLUENCE_TRENDLINE_REFERENCE_AUTHORITY_MISMATCH")

    available = reference.get("available") is True
    horizontal = _horizontal_snapshot(horizontal_snr)

    if available:
        classified = _classify_reference(
            reference,
            timeframe=tf,
            side=exact_identity["side"],
        )
        state = classified["state"]
        freshness = str(freshness_status or "").upper()
        reason = str(classified["reason"])
        causal_verified = True
    else:
        classified = {
            "trendline_available": False,
            "trend_direction": "UNAVAILABLE",
            "trend_slope_normalized_pct_per_bar": {"upper": None, "lower": None},
            "upper_line_state": "UNAVAILABLE",
            "lower_line_state": "UNAVAILABLE",
            "supportive": False,
            "adverse": False,
            "break_confirmed": False,
            "break_direction": None,
            "upper_break_confirmed": False,
            "lower_break_confirmed": False,
            "reclaim_confirmed": False,
            "retest_hold": False,
            "failed_retest": None,
            "failed_retest_status": "UNAVAILABLE_IN_PRESERVED_REFERENCE_V1",
            "location_state": "TOUCH",
            "distance_to_line_pct": {"upper": None, "lower": None},
            "dynamic_support": None,
            "dynamic_resistance": None,
        }
        state = "UNAVAILABLE"
        freshness = "UNAVAILABLE"
        reason = "TRENDLINE20_ACTIVE_ANCHOR_FAMILY_UNAVAILABLE"
        causal_verified = reference.get("decision_cutoff") is not None

    value = {
        **classified,
        "reference_model": reference.get("model"),
        "reference_schema_version": reference.get("schema_version"),
        "reference_period": reference.get("period"),
        "reference_source": reference.get("source"),
        "reference_decision_cutoff": reference.get("decision_cutoff"),
        "reference_causal_invariant": reference.get("causal_invariant"),
        "horizontal_snr": horizontal,
        "dynamic_horizontal_pairing": {
            "dynamic_support_plus_horizontal_support": bool(
                classified.get("dynamic_support") is not None
                and horizontal.get("nearest_support") is not None
            ),
            "dynamic_resistance_plus_horizontal_resistance": bool(
                classified.get("dynamic_resistance") is not None
                and horizontal.get("nearest_resistance") is not None
            ),
            "interpretation": "DESCRIPTIVE_ONLY_NO_PROXIMITY_THRESHOLD",
        },
        "canonical_snr_replacement": False,
        "universal_hard_gate": False,
        "touch_equals_buy": False,
    }

    evidence_item = validate_evidence_item({
        "evidence_name": "TRENDLINE20_DYNAMIC_GEOMETRY",
        "source_owner": "PRESERVED_TV_TRENDLINE20_RESEARCH",
        "source_model": str(reference.get("model") or TRENDLINE_MODEL),
        "source_schema_version": str(reference.get("schema_version") or "1.0.0"),
        "timeframe": tf,
        "source_event_at": reference.get("decision_cutoff"),
        "observed_at": observed_at,
        "state": state,
        "role": EVIDENCE_ROLE,
        "freshness_status": freshness,
        "causal_boundary_verified": causal_verified,
        "future_source_read": False,
        "outcome_source_read": False,
        "reason": reason,
        "value": value,
    })

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "identity": exact_identity,
        "timeframe": tf,
        "reference": deepcopy(dict(reference)),
        "evidence_item": evidence_item,
        "horizontal_snr": horizontal,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "shadow_only": True,
        **SAFETY,
    }


def build_trendline_evidence_from_frame(
    frame: Any,
    *,
    identity: Mapping[str, Any],
    timeframe: str,
    decision_cutoff: Any,
    observed_at: Any,
    period: int = DEFAULT_PERIOD,
    freshness_status: str = "FRESH",
    horizontal_snr: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Run the preserved Trendline20 engine, then adapt its output."""

    reference = trendline20_close_body_reference(
        frame,
        decision_cutoff=decision_cutoff,
        period=period,
    )
    return adapt_trendline_reference(
        reference,
        identity=identity,
        timeframe=timeframe,
        observed_at=observed_at,
        freshness_status=freshness_status,
        horizontal_snr=horizontal_snr,
    )
