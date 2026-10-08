from __future__ import annotations

"""Research-only OI adapter for Capital Rotation V2.

Reuses the existing bounded Spot Major-Mover Context derivatives payload.
No Binance request is made here.
"""

from math import isfinite
from typing import Any, Mapping

MODEL = "SPOT_V4_CAPITAL_ROTATION_OI_ADAPTER_V1"
SCHEMA_VERSION = "1.0.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"

RESERVOIR_WEIGHTS = {
    "oi_delta_1h_pct": 0.15,
    "oi_delta_8h_pct": 0.20,
    "oi_delta_24h_pct": 0.30,
    "oi_since_base_pct": 0.35,
}


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _num(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if isfinite(number) else None


def _rows(payload: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    raw = payload.get("rows") or []
    if isinstance(raw, Mapping):
        return [row for row in raw.values() if isinstance(row, Mapping)]
    if isinstance(raw, list):
        return [row for row in raw if isinstance(row, Mapping)]
    return []


def _reservoir_raw(derivatives: Mapping[str, Any]) -> float | None:
    available = [
        (weight, _num(derivatives.get(field)))
        for field, weight in RESERVOIR_WEIGHTS.items()
    ]
    available = [(weight, value) for weight, value in available if value is not None]
    if not available:
        return None
    denominator = sum(weight for weight, _ in available)
    return sum(weight * float(value) for weight, value in available) / denominator


def adapt_oi_row(
    row: Mapping[str, Any],
    *,
    source_model: Any = None,
    source_schema_version: Any = None,
    source_observed_at: Any = None,
    selected_sources: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    symbol = str(row.get("symbol") or "").upper().strip()
    derivatives = _map(row.get("derivatives"))
    availability = str(derivatives.get("availability") or "UNAVAILABLE").upper()

    oi_1h = _num(derivatives.get("oi_delta_1h_pct"))
    oi_8h = _num(derivatives.get("oi_delta_8h_pct"))
    oi_24h = _num(derivatives.get("oi_delta_24h_pct"))
    oi_since_base = _num(derivatives.get("oi_since_base_pct"))
    oi_value = _num(derivatives.get("open_interest_value"))

    if availability == "AVAILABLE" and any(
        value is not None
        for value in (oi_1h, oi_8h, oi_24h, oi_since_base, oi_value)
    ):
        source_status = "AVAILABLE"
    elif availability == "UNAVAILABLE":
        source_status = "UNAVAILABLE_FUTURES"
    else:
        source_status = "MISSING"

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "symbol": symbol,
        "source_status": source_status,
        "source_observed_at": source_observed_at,
        "derivatives_availability": availability,
        "oi_delta_1h_pct": oi_1h,
        "oi_delta_8h_pct": oi_8h,
        "oi_delta_24h_pct": oi_24h,
        "oi_since_base_pct": oi_since_base,
        "open_interest_value": oi_value,
        "oi_reservoir_raw": _reservoir_raw(derivatives),
        # Impulse is intentionally only the shortest current OI horizon.
        "oi_impulse_raw": oi_1h,
        "source_provenance": {
            "major_mover_context_model": source_model,
            "major_mover_context_schema_version": source_schema_version,
            "major_mover_context_observed_at": source_observed_at,
            "admission_sources": list(
                (selected_sources or {}).get(symbol) or []
            ),
            "oi_reservoir_semantics": (
                "WEIGHTED_OI_1H_8H_24H_SINCE_BASE_AVAILABLE_COMPONENTS"
            ),
            "oi_impulse_semantics": "OI_DELTA_1H_ONLY",
            "oi_reservoir_equals_oi_impulse": False,
            "binance_fetch_owner": "SPOT_V4_MAJOR_MOVER_CONTEXT_V1",
        },
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }


def build_oi_adapter_snapshot(
    *,
    major_mover_context: Mapping[str, Any],
) -> dict[str, Any]:
    selected_sources = _map(major_mover_context.get("selected_symbol_sources"))
    rows: dict[str, dict[str, Any]] = {}
    for raw in _rows(major_mover_context):
        symbol = str(raw.get("symbol") or "").upper().strip()
        if not symbol:
            continue
        rows[symbol] = adapt_oi_row(
            raw,
            source_model=major_mover_context.get("model"),
            source_schema_version=major_mover_context.get("schema_version"),
            source_observed_at=major_mover_context.get("observed_at"),
            selected_sources=selected_sources,
        )
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "source_model": major_mover_context.get("model"),
        "source_schema_version": major_mover_context.get("schema_version"),
        "source_observed_at": major_mover_context.get("observed_at"),
        "symbol_count": len(rows),
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "rows": rows,
    }
