from __future__ import annotations

"""Dual invalidation helpers for Spot V4 lane-native qualification.

Execution invalidation and thesis invalidation are separate concepts:
- execution invalidation protects the current entry attempt;
- thesis invalidation describes failure of the higher-timeframe lane thesis.

The HTF thesis boundary is never an automatic economic stop-widening instruction.
"""

from typing import Any, Mapping


MODEL = "SPOT_V4_DUAL_INVALIDATION_V1"
SCHEMA_VERSION = "1.0.0"

LANE_EXECUTION_TIMEFRAMES = {
    "FAST": ("5m", "15m"),
    "MEDIUM": ("15m", "5m"),
    "SWING": ("1h", "15m", "5m"),
}
LANE_THESIS_TIMEFRAMES = {
    "FAST": ("15m",),
    "MEDIUM": ("1h", "4h"),
    "SWING": ("4h", "1d"),
}


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number == number else None


def _side(value: Any) -> str:
    normalized = str(value or "").upper().strip()
    if normalized in {"BUY", "LONG"}:
        return "LONG"
    if normalized in {"SELL", "SHORT"}:
        return "SHORT"
    return normalized


def risk_pct(*, entry: Any, anchor: Any, side: Any) -> float | None:
    reference = _float(entry)
    invalid = _float(anchor)
    normalized_side = _side(side)
    if reference in (None, 0) or invalid is None or reference <= 0 or invalid <= 0:
        return None
    if normalized_side == "LONG":
        if invalid >= reference:
            return None
        return (reference - invalid) / reference * 100.0
    if normalized_side == "SHORT":
        if invalid <= reference:
            return None
        return (invalid - reference) / reference * 100.0
    return None


def build_native_htf_invalidation_candidates(
    *,
    native_htf_structure: Mapping[str, Any] | None,
    side: Any,
) -> list[dict[str, Any]]:
    packet = native_htf_structure if isinstance(native_htf_structure, Mapping) else {}
    if (
        packet.get("status") != "PASS"
        or packet.get("complete") is not True
        or packet.get("causal_boundary_verified") is not True
    ):
        return []

    normalized_side = _side(side)
    if normalized_side not in {"LONG", "SHORT"}:
        return []

    timeframes = (
        packet.get("timeframes")
        if isinstance(packet.get("timeframes"), Mapping)
        else {}
    )
    output: list[dict[str, Any]] = []
    for timeframe in ("1h", "4h", "1d"):
        snapshot = timeframes.get(timeframe)
        if not isinstance(snapshot, Mapping):
            continue
        if (
            snapshot.get("status") != "PASS"
            or snapshot.get("available") is not True
            or snapshot.get("causal_boundary_verified") is not True
        ):
            continue
        support = (
            snapshot.get("support_demand")
            if isinstance(snapshot.get("support_demand"), Mapping)
            else {}
        )
        key = (
            "structural_invalid_long"
            if normalized_side == "LONG"
            else "structural_invalid_short"
        )
        price = _float(support.get(key))
        if price is None or price <= 0:
            continue

        structure = (
            snapshot.get("structure")
            if isinstance(snapshot.get("structure"), Mapping)
            else {}
        )
        last_event = (
            structure.get("last_event")
            if isinstance(structure.get("last_event"), Mapping)
            else {}
        )
        boundary = (
            support.get("nearest_support")
            if normalized_side == "LONG"
            else support.get("nearest_resistance")
        )
        if not isinstance(boundary, Mapping):
            boundary = None

        output.append({
            "scope": "NATIVE_HTF_STRUCTURE",
            "timeframe": timeframe,
            "anchor": {
                "price": price,
                "timeframe": timeframe,
                "label": f"{timeframe.upper()}_THESIS_BUFFERED_INVALIDATION",
                "pivot_at": boundary.get("origin_at") if boundary else None,
                "confirmed_at": boundary.get("available_at") if boundary else snapshot.get("closed_bar_cutoff"),
                "structure_event_at": last_event.get("event_at"),
                "structure_event_kind": last_event.get("kind"),
                "structure_event_direction": last_event.get("direction"),
            },
            "canonical_sl": False,
            "automatic_stop_widening": False,
            "stop_widening": "FORBIDDEN",
            "provenance": "S2_NATIVE_HTF_SNR_BUFFERED_STRUCTURE",
            "causal_boundary_verified": True,
        })
    return output


def select_candidate(
    *,
    candidates: list[Mapping[str, Any]],
    allowed_timeframes: tuple[str, ...],
    entry_reference: Any,
    side: Any,
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    normalized_side = _side(side)
    entry = _float(entry_reference)
    normalized: list[dict[str, Any]] = []
    for value in candidates:
        if not isinstance(value, Mapping):
            continue
        anchor = value.get("anchor")
        if not isinstance(anchor, Mapping):
            continue
        timeframe = str(value.get("timeframe") or anchor.get("timeframe") or "").lower()
        price = _float(anchor.get("price"))
        if timeframe not in allowed_timeframes or price is None:
            continue
        rpct = risk_pct(entry=entry, anchor=price, side=normalized_side)
        if rpct is None or rpct <= 0:
            continue
        item = dict(value)
        item["timeframe"] = timeframe
        item["anchor"] = dict(anchor)
        item["risk_pct_from_entry"] = rpct
        normalized.append(item)

    by_tf: dict[str, dict[str, Any]] = {}
    for item in normalized:
        by_tf.setdefault(str(item["timeframe"]), item)
    selected = next((by_tf[tf] for tf in allowed_timeframes if tf in by_tf), None)
    return selected, {
        "allowed_timeframes": list(allowed_timeframes),
        "available_timeframes": sorted(by_tf),
        "selected_timeframe": selected.get("timeframe") if selected else None,
        "selected_scope": selected.get("scope") if selected else None,
        "selected_provenance": selected.get("provenance") if selected else None,
        "selected_risk_pct": selected.get("risk_pct_from_entry") if selected else None,
        "fallback_used": bool(
            selected and selected.get("timeframe") != allowed_timeframes[0]
        ),
        "fail_closed": selected is None,
    }


def select_thesis_invalidation(
    *,
    lane: Any,
    candidates: list[Mapping[str, Any]],
    entry_reference: Any,
    side: Any,
    risk_ceiling_pct: Any = None,
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    normalized_lane = str(lane or "").upper().strip()
    allowed = LANE_THESIS_TIMEFRAMES.get(normalized_lane)
    if allowed is None:
        return None, {
            "status": "WAIT_LANE",
            "lane": normalized_lane or None,
            "fail_closed": True,
        }

    selected, selection = select_candidate(
        candidates=candidates,
        allowed_timeframes=allowed,
        entry_reference=entry_reference,
        side=side,
    )
    selection.update({
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "lane": normalized_lane,
        "role": "THESIS_INVALIDATION",
        "automatic_stop_widening": False,
        "economic_stop_mutation": False,
    })
    if selected is None:
        selection["status"] = "WAIT_THESIS_INVALIDATION_EVIDENCE"
        return None, selection

    selected = dict(selected)
    selected["source_scope"] = selected.get("scope")
    selected["scope"] = "THESIS"
    selected["role"] = "THESIS_INVALIDATION"
    selected["automatic_stop_widening"] = False
    selected["economic_stop_mutation"] = False

    ceiling = _float(risk_ceiling_pct)
    selected_risk = _float(selected.get("risk_pct_from_entry"))
    selection["risk_ceiling_pct"] = ceiling
    selection["risk_ceiling_source"] = (
        "EXACT_GENERATION_LANE_RISK_POLICY"
        if ceiling is not None
        else None
    )
    if (
        normalized_lane in {"MEDIUM", "SWING"}
        and ceiling is not None
        and selected_risk is not None
        and selected_risk > ceiling + 1e-12
    ):
        selection["status"] = "WAIT_BETTER_ENTRY"
        selection["risk_gate_pass"] = False
        selection["reason"] = "THESIS_STRUCTURAL_RISK_EXCEEDS_LANE_CAP"
        return selected, selection

    selection["status"] = "PASS"
    selection["risk_gate_pass"] = True
    selection["reason"] = "THESIS_INVALIDATION_CAUSAL_AND_RISK_ACCEPTABLE"
    return selected, selection


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "LANE_EXECUTION_TIMEFRAMES",
    "LANE_THESIS_TIMEFRAMES",
    "risk_pct",
    "build_native_htf_invalidation_candidates",
    "select_candidate",
    "select_thesis_invalidation",
]
