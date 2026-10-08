from __future__ import annotations

from math import isfinite
from typing import Any, Mapping

MODEL = "SPOT_V4_CAPITAL_ROTATION_FLOW_ADAPTER_V1"
SCHEMA_VERSION = "1.0.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"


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


def _funding_context(value: float | None) -> str:
    if value is None:
        return "UNAVAILABLE"
    if value < 0:
        return "NEGATIVE"
    if value > 0:
        return "POSITIVE"
    return "FLAT"


def adapt_flow_row(
    row: Mapping[str, Any],
    *,
    source_model: Any = None,
    source_schema_version: Any = None,
    source_observed_at: Any = None,
    selected_sources: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    symbol = str(row.get("symbol") or "").upper().strip()
    derivatives = _map(row.get("derivatives"))

    latest = _num(derivatives.get("taker_buy_sell_ratio"))
    previous = _num(derivatives.get("taker_buy_sell_ratio_previous"))
    persistence = _num(derivatives.get("taker_ratio_persistence"))
    sequence_status = str(
        derivatives.get("taker_sequence_status") or "UNAVAILABLE"
    ).upper()
    buy_flow_state = str(
        derivatives.get("taker_sequence_state") or "UNAVAILABLE"
    ).upper()

    funding_rate_pct = _num(derivatives.get("funding_rate_pct"))
    global_ratio = _num(derivatives.get("global_long_short_ratio"))
    top_account_ratio = _num(
        derivatives.get("top_account_long_short_ratio")
    )
    top_position_ratio = _num(
        derivatives.get("top_position_long_short_ratio")
    )

    any_context = any(
        value is not None
        for value in (
            latest,
            funding_rate_pct,
            global_ratio,
            top_account_ratio,
            top_position_ratio,
        )
    )
    if sequence_status == "COMPLETE" and any_context:
        source_status = "AVAILABLE"
    elif any_context:
        source_status = "PARTIAL"
    else:
        source_status = "UNAVAILABLE_FUTURES"

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "symbol": symbol,
        "source_status": source_status,
        "source_observed_at": source_observed_at,
        "taker_ratio_latest": latest,
        "taker_ratio_previous": previous,
        "taker_ratio_persistence": persistence,
        "taker_sequence_status": sequence_status,
        "buy_flow_state": buy_flow_state,
        "persistent_buy_confirmed": buy_flow_state == "PERSISTENT_BUY",
        "funding_rate_pct": funding_rate_pct,
        "funding_context": _funding_context(funding_rate_pct),
        "global_long_short_ratio": global_ratio,
        "global_long_short_ratio_previous": _num(
            derivatives.get("global_long_short_ratio_previous")
        ),
        "global_long_short_ratio_delta": _num(
            derivatives.get("global_long_short_ratio_delta")
        ),
        "top_account_long_short_ratio": top_account_ratio,
        "top_account_long_short_ratio_previous": _num(
            derivatives.get("top_account_long_short_ratio_previous")
        ),
        "top_account_long_short_ratio_delta": _num(
            derivatives.get("top_account_long_short_ratio_delta")
        ),
        "top_position_long_short_ratio": top_position_ratio,
        "top_position_long_short_ratio_previous": _num(
            derivatives.get("top_position_long_short_ratio_previous")
        ),
        "top_position_long_short_ratio_delta": _num(
            derivatives.get("top_position_long_short_ratio_delta")
        ),
        "source_provenance": {
            "major_mover_context_model": source_model,
            "major_mover_context_schema_version": source_schema_version,
            "major_mover_context_observed_at": source_observed_at,
            "admission_sources": list(
                (selected_sources or {}).get(symbol) or []
            ),
            "taker_persistence_semantics": (
                "TWO_CONSECUTIVE_1H_TAKER_RATIOS_ABOVE_ONE"
            ),
            "single_taker_print_is_confirmation": False,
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


def build_flow_adapter_snapshot(
    *,
    major_mover_context: Mapping[str, Any],
) -> dict[str, Any]:
    selected_sources = _map(major_mover_context.get("selected_symbol_sources"))
    rows: dict[str, dict[str, Any]] = {}
    for raw in _rows(major_mover_context):
        symbol = str(raw.get("symbol") or "").upper().strip()
        if not symbol:
            continue
        rows[symbol] = adapt_flow_row(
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
        "rows": rows,
    }
