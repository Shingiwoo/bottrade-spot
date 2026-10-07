from __future__ import annotations

"""Research-only room/resistance adapter for Capital Rotation V2.

Reuses Spot Fast Qualification / SNR evidence. It does not recalculate
support-resistance zones and has no READY or execution authority.
"""

from copy import deepcopy
from math import isfinite
from typing import Any, Mapping

MODEL = "SPOT_V4_CAPITAL_ROTATION_ROOM_ADAPTER_V1"
SCHEMA_VERSION = "1.0.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"

MAJOR_HTF_TIMEFRAMES = {"4H", "6H", "8H", "12H", "1D", "D1", "1W", "W1"}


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


def adapt_room_row(
    fast_row: Mapping[str, Any],
    *,
    fast_source_model: Any = None,
    fast_source_schema_version: Any = None,
) -> dict[str, Any]:
    symbol = str(fast_row.get("symbol") or "").upper().strip()
    sr = _map(fast_row.get("support_resistance"))
    target = _map(fast_row.get("target_feasibility"))
    authority = _map(sr.get("fast_resistance_authority"))
    nearest = _map(sr.get("nearest_resistance"))

    nearest_supply = (
        deepcopy(dict(nearest))
        if str(nearest.get("direction") or "").upper() == "RESISTANCE"
        else None
    )
    nearest_tf = str(nearest.get("timeframe") or "").upper()
    major_htf_supply = (
        deepcopy(dict(nearest_supply))
        if nearest_supply is not None and nearest_tf in MAJOR_HTF_TIMEFRAMES
        else None
    )

    room_pct = _num(sr.get("nearest_resistance_room_pct"))
    inside = sr.get("inside_active_resistance")
    gate_pass = sr.get("fast_resistance_gate_pass")
    hard_block = authority.get("hard_block")
    authority_state = (
        str(authority.get("state") or "").upper() or None
    )

    open_room_no_active_resistance = bool(
        authority_state == "NO_ACTIVE_RESISTANCE"
        and nearest_supply is None
        and room_pct is None
    )

    evidence_available = bool(
        room_pct is not None
        or nearest_supply is not None
        or authority_state is not None
        or target.get("status")
    )

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "symbol": symbol,
        "source_status": (
            "AVAILABLE"
            if symbol and evidence_available
            else "MISSING"
        ),
        "source_evaluated_at": fast_row.get("evaluated_at"),
        "nearest_supply": nearest_supply,
        "major_htf_supply": major_htf_supply,
        "room_pct": room_pct,
        "inside_active_resistance": (
            bool(inside) if isinstance(inside, bool) else None
        ),
        "resistance_gate_pass": (
            bool(gate_pass) if isinstance(gate_pass, bool) else None
        ),
        "resistance_authority_state": authority_state,
        "hard_block": (
            bool(hard_block) if isinstance(hard_block, bool) else None
        ),
        "open_room_no_active_resistance": open_room_no_active_resistance,
        "target_feasibility_status": target.get("status"),
        "target_edge_pct": _num(target.get("target_edge_pct")),
        "tp1_floor_pct": _num(target.get("tp1_floor_pct")),
        "structural_risk_pct": _num(target.get("structural_risk_pct")),
        "room_distance_hard_gate": (
            bool(target.get("room_distance_hard_gate"))
            if isinstance(target.get("room_distance_hard_gate"), bool)
            else None
        ),
        # B3 must not relabel the separate sector-map move-consumed metric.
        "move_consumed_pct": None,
        "source_provenance": {
            "fast_qualification_model": (
                fast_source_model or fast_row.get("model")
            ),
            "fast_qualification_schema_version": (
                fast_source_schema_version
                or fast_row.get("schema_version")
            ),
            "fast_qualification_evaluated_at": fast_row.get("evaluated_at"),
            "room_source": "FAST_QUALIFICATION_SUPPORT_RESISTANCE",
            "room_field": "nearest_resistance_room_pct",
            "resistance_authority_source": (
                "FAST_QUALIFICATION_FAST_RESISTANCE_AUTHORITY"
            ),
            "target_feasibility_source": "FAST_QUALIFICATION",
            "major_htf_supply_semantics": (
                "NEAREST_RESISTANCE_ONLY_WHEN_TIMEFRAME_IS_4H_OR_HIGHER"
            ),
            "move_consumed_pct_owner": "CAPITAL_ROTATION_SECTOR_MAP_V1",
        },
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }


def build_room_adapter_snapshot(
    *,
    fast_qualification: Mapping[str, Any],
) -> dict[str, Any]:
    rows: dict[str, dict[str, Any]] = {}
    for row in _rows(fast_qualification):
        symbol = str(row.get("symbol") or "").upper().strip()
        if not symbol:
            continue
        rows[symbol] = adapt_room_row(
            row,
            fast_source_model=fast_qualification.get("model"),
            fast_source_schema_version=fast_qualification.get("schema_version"),
        )

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "source_model": fast_qualification.get("model"),
        "source_schema_version": fast_qualification.get("schema_version"),
        "source_evaluated_at": fast_qualification.get("evaluated_at"),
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
