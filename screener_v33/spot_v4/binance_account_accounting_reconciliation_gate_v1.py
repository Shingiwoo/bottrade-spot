from __future__ import annotations

"""P6/A4.0 read-only accounting reconciliation gate.

This stage does not compute realized PnL. It reconciles a point-in-time current
economic quantity against trade and account-scope cashflow deltas over one
strictly aligned accounting window. Temporal misalignment fails closed.
"""

from collections import Counter, defaultdict
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import Any, Mapping

MODEL = "SPOT_V4_BINANCE_ACCOUNT_ACCOUNTING_RECONCILIATION_GATE_V1"
SCHEMA_VERSION = "1.1.0"
PASS_STATUS = "PASS_A4_0_ACCOUNTING_RECONCILIATION_GATE"

PASS_A2 = "PASS_A2_CURRENT_SPOT_AND_FLEXIBLE_EARN_NAV"
PASS_A31 = "PASS_A3_1_CASHFLOW_LEDGER"
PASS_A32 = "PASS_A3_2_ACCOUNT_TRADE_FILL_LEDGER"

QUANTITY_TOLERANCE = Decimal("0.00000001")
MAX_TEMPORAL_ALIGNMENT_MS = 5 * 60 * 1000

SAFETY = {
    "decision_authority": "NONE",
    "execution_effect": "NONE",
    "order_create": "FORBIDDEN",
    "order_cancel": "FORBIDDEN",
    "transfer_create": "FORBIDDEN",
    "withdraw_create": "FORBIDDEN",
    "ready_mutation": False,
    "paper_mutation": False,
    "telegram_mutation": False,
    "be_mutation": False,
    "live_order_change": False,
    "realized_pnl_computation_enabled": False,
}


class AccountingReconciliationError(RuntimeError):
    pass


def _decimal(value: Any, *, field: str) -> Decimal:
    try:
        out = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise AccountingReconciliationError(f"INVALID_DECIMAL:{field}") from exc
    if not out.is_finite():
        raise AccountingReconciliationError(f"NONFINITE_DECIMAL:{field}")
    return out


def _fmt(value: Decimal) -> str:
    if value == 0:
        return "0"
    return format(value.normalize(), "f")


def _asset(value: Any, *, field: str) -> str:
    asset = str(value or "").strip().upper()
    if not asset:
        raise AccountingReconciliationError(f"MISSING_ASSET:{field}")
    return asset


def _iso_to_ms(value: Any, *, field: str) -> int:
    text = str(value or "").strip()
    if not text:
        raise AccountingReconciliationError(f"MISSING_TIMESTAMP:{field}")
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError as exc:
        raise AccountingReconciliationError(f"INVALID_TIMESTAMP:{field}") from exc
    if dt.tzinfo is None:
        raise AccountingReconciliationError(f"NAIVE_TIMESTAMP:{field}")
    return int(dt.astimezone(UTC).timestamp() * 1000)


def _window_bounds(payload: Mapping[str, Any], *, label: str) -> tuple[int, int]:
    window = payload.get("window")
    if not isinstance(window, Mapping):
        raise AccountingReconciliationError(f"{label}_WINDOW_NOT_OBJECT")
    try:
        start_ms = int(window["start_ms"])
        end_ms = int(window["end_ms"])
    except (KeyError, TypeError, ValueError) as exc:
        raise AccountingReconciliationError(f"{label}_WINDOW_INVALID") from exc
    if start_ms < 0 or end_ms < start_ms:
        raise AccountingReconciliationError(f"{label}_WINDOW_ORDER_INVALID")
    return start_ms, end_ms


def validate_temporal_alignment(
    a2_payload: Mapping[str, Any],
    a31_payload: Mapping[str, Any],
    a32_payload: Mapping[str, Any],
    *,
    max_alignment_ms: int = MAX_TEMPORAL_ALIGNMENT_MS,
) -> dict[str, Any]:
    if max_alignment_ms < 0:
        raise AccountingReconciliationError("INVALID_MAX_TEMPORAL_ALIGNMENT_MS")
    if a2_payload.get("status") != PASS_A2:
        raise AccountingReconciliationError("A2_DEPENDENCY_NOT_PASS")
    if a31_payload.get("status") != PASS_A31:
        raise AccountingReconciliationError("A3_1_DEPENDENCY_NOT_PASS")
    if a32_payload.get("status") != PASS_A32:
        raise AccountingReconciliationError("A3_2_DEPENDENCY_NOT_PASS")

    a2_snapshot_ms = _iso_to_ms(a2_payload.get("evaluated_at"), field="A2.evaluated_at")
    a31_start_ms, a31_end_ms = _window_bounds(a31_payload, label="A3_1")
    a32_start_ms, a32_end_ms = _window_bounds(a32_payload, label="A3_2")

    lag_ms = a2_snapshot_ms - a32_end_ms
    if abs(lag_ms) > max_alignment_ms:
        raise AccountingReconciliationError(
            f"TEMPORAL_ALIGNMENT_A2_A3_2_EXCEEDED:{lag_ms}ms>{max_alignment_ms}ms"
        )
    if a31_start_ms > a32_start_ms or a31_end_ms < a32_end_ms:
        raise AccountingReconciliationError(
            "A3_1_WINDOW_DOES_NOT_COVER_A3_2_WINDOW"
        )

    return {
        "status": "PASS_TEMPORAL_ALIGNMENT",
        "a2_snapshot_ms": a2_snapshot_ms,
        "a3_1_window_start_ms": a31_start_ms,
        "a3_1_window_end_ms": a31_end_ms,
        "a3_2_window_start_ms": a32_start_ms,
        "a3_2_window_end_ms": a32_end_ms,
        "a2_minus_a3_2_end_ms": lag_ms,
        "max_alignment_ms": max_alignment_ms,
        "cashflow_filter_window_start_ms": a32_start_ms,
        "cashflow_filter_window_end_ms": a32_end_ms,
    }


def extract_current_economic_quantities(
    a2_payload: Mapping[str, Any],
) -> dict[str, Decimal]:
    if a2_payload.get("status") != PASS_A2:
        raise AccountingReconciliationError("A2_DEPENDENCY_NOT_PASS")
    valuation = a2_payload.get("valuation")
    if not isinstance(valuation, Mapping):
        raise AccountingReconciliationError("A2_VALUATION_NOT_OBJECT")

    out: dict[str, Decimal] = defaultdict(Decimal)

    spot = valuation.get("spot")
    if not isinstance(spot, Mapping) or not isinstance(spot.get("balances"), list):
        raise AccountingReconciliationError("A2_SPOT_BALANCES_NOT_LIST")
    for row in spot["balances"]:
        if not isinstance(row, Mapping):
            raise AccountingReconciliationError("A2_SPOT_BALANCE_ROW_NOT_OBJECT")
        asset = _asset(row.get("asset"), field="A2_SPOT")
        qty = _decimal(row.get("total"), field=f"A2_SPOT:{asset}:total")
        if qty < 0:
            raise AccountingReconciliationError(f"NEGATIVE_CURRENT_QTY:{asset}")
        out[asset] += qty

    flexible = valuation.get("simple_earn_flexible")
    if not isinstance(flexible, Mapping) or not isinstance(
        flexible.get("positions"), list
    ):
        raise AccountingReconciliationError("A2_FLEXIBLE_POSITIONS_NOT_LIST")
    for row in flexible["positions"]:
        if not isinstance(row, Mapping):
            raise AccountingReconciliationError("A2_FLEXIBLE_ROW_NOT_OBJECT")
        asset = _asset(row.get("asset"), field="A2_FLEXIBLE")
        qty = _decimal(
            row.get("total_amount"),
            field=f"A2_FLEXIBLE:{asset}:total_amount",
        )
        if qty < 0:
            raise AccountingReconciliationError(f"NEGATIVE_CURRENT_QTY:{asset}")
        out[asset] += qty

    return dict(out)


def extract_cashflow_scope_deltas(
    a31_payload: Mapping[str, Any],
    *,
    start_ms: int | None = None,
    end_ms: int | None = None,
) -> tuple[dict[str, Decimal], dict[str, int]]:
    if a31_payload.get("status") != PASS_A31:
        raise AccountingReconciliationError("A3_1_DEPENDENCY_NOT_PASS")
    if (start_ms is None) != (end_ms is None):
        raise AccountingReconciliationError("CASHFLOW_FILTER_WINDOW_INCOMPLETE")
    if start_ms is not None and (start_ms < 0 or end_ms is None or end_ms < start_ms):
        raise AccountingReconciliationError("CASHFLOW_FILTER_WINDOW_INVALID")

    events = a31_payload.get("events")
    if not isinstance(events, list):
        raise AccountingReconciliationError("A3_1_EVENTS_NOT_LIST")

    delta: dict[str, Decimal] = defaultdict(Decimal)
    counts = Counter()

    for row in events:
        if not isinstance(row, Mapping):
            raise AccountingReconciliationError("A3_1_EVENT_NOT_OBJECT")
        if start_ms is not None:
            try:
                event_ms = int(row.get("event_time_ms"))
            except (TypeError, ValueError) as exc:
                raise AccountingReconciliationError(
                    "A3_1_EVENT_TIME_INVALID"
                ) from exc
            if event_ms < start_ms or event_ms > end_ms:
                counts["OUTSIDE_A3_2_WINDOW_IGNORED"] += 1
                continue

        asset = _asset(row.get("asset"), field="A3_1")
        amount = _decimal(row.get("amount", 0), field=f"A3_1:{asset}:amount")
        if amount < 0:
            raise AccountingReconciliationError(f"NEGATIVE_CASHFLOW_AMOUNT:{asset}")
        event_type = str(row.get("event_type") or "").strip().upper()

        if event_type == "DEPOSIT":
            delta[asset] += amount
            counts["DEPOSIT"] += 1
        elif event_type == "WITHDRAWAL":
            fee = _decimal(
                row.get("fee_amount", 0),
                field=f"A3_1:{asset}:fee_amount",
            )
            fee_asset = str(row.get("fee_asset") or "").strip().upper()
            total_out = amount + (fee if fee_asset in ("", asset) else Decimal(0))
            delta[asset] -= total_out
            counts["WITHDRAWAL"] += 1
            if fee and fee_asset not in ("", asset):
                counts["UNSUPPORTED_THIRD_ASSET_WITHDRAW_FEE"] += 1
        elif event_type == "INTERNAL_TRANSFER":
            direction = str(row.get("spot_direction") or "").strip().upper()
            if direction == "IN":
                delta[asset] += amount
            elif direction == "OUT":
                delta[asset] -= amount
            else:
                raise AccountingReconciliationError(
                    f"INVALID_SPOT_DIRECTION:{direction or 'MISSING'}"
                )
            counts[f"INTERNAL_TRANSFER_{direction}"] += 1
        else:
            counts["UNSUPPORTED_EVENT_TYPE"] += 1

    return dict(delta), dict(counts)


def extract_trade_base_deltas(
    a32_payload: Mapping[str, Any],
) -> tuple[dict[str, Decimal], dict[str, Any]]:
    if a32_payload.get("status") != PASS_A32:
        raise AccountingReconciliationError("A3_2_DEPENDENCY_NOT_PASS")
    coverage = a32_payload.get("coverage")
    if not isinstance(coverage, Mapping):
        raise AccountingReconciliationError("A3_2_COVERAGE_NOT_OBJECT")
    if coverage.get("candidate_symbol_trade_history_complete") is not True:
        raise AccountingReconciliationError("A3_2_CANDIDATE_COVERAGE_NOT_COMPLETE")

    events = a32_payload.get("events")
    if not isinstance(events, list):
        raise AccountingReconciliationError("A3_2_EVENTS_NOT_LIST")

    delta: dict[str, Decimal] = defaultdict(Decimal)
    fill_counts = Counter()
    third_fee_assets: set[str] = set()
    symbols: set[str] = set()

    seen_ids: set[str] = set()
    for row in events:
        if not isinstance(row, Mapping):
            raise AccountingReconciliationError("A3_2_EVENT_NOT_OBJECT")
        event_id = str(row.get("event_id") or "")
        if not event_id:
            raise AccountingReconciliationError("A3_2_EVENT_ID_MISSING")
        if event_id in seen_ids:
            raise AccountingReconciliationError(f"A3_2_DUPLICATE_EVENT_ID:{event_id}")
        seen_ids.add(event_id)

        base = _asset(row.get("base_asset"), field=f"A3_2:{event_id}:base")
        quote = _asset(row.get("quote_asset"), field=f"A3_2:{event_id}:quote")
        symbol = str(row.get("symbol") or "").strip().upper()
        if not symbol:
            raise AccountingReconciliationError(f"A3_2_SYMBOL_MISSING:{event_id}")
        symbols.add(symbol)

        qty = _decimal(row.get("qty"), field=f"A3_2:{event_id}:qty")
        fee = _decimal(row.get("commission", 0), field=f"A3_2:{event_id}:commission")
        if qty <= 0 or fee < 0:
            raise AccountingReconciliationError(f"A3_2_QTY_OR_FEE_INVALID:{event_id}")

        fee_asset = str(row.get("commission_asset") or "").strip().upper()
        side = str(row.get("side") or "").strip().upper()
        if side == "BUY":
            base_delta = qty
            fill_counts["BUY"] += 1
        elif side == "SELL":
            base_delta = -qty
            fill_counts["SELL"] += 1
        else:
            raise AccountingReconciliationError(f"A3_2_SIDE_INVALID:{event_id}")

        if fee:
            if fee_asset == base:
                base_delta -= fee
                fill_counts["FEE_BASE"] += 1
            elif fee_asset == quote:
                fill_counts["FEE_QUOTE"] += 1
            else:
                fill_counts["FEE_THIRD"] += 1
                third_fee_assets.add(fee_asset or "MISSING")

        delta[base] += base_delta

    meta = {
        "fill_count": len(events),
        "buy_fill_count": fill_counts["BUY"],
        "sell_fill_count": fill_counts["SELL"],
        "base_fee_fill_count": fill_counts["FEE_BASE"],
        "quote_fee_fill_count": fill_counts["FEE_QUOTE"],
        "third_fee_fill_count": fill_counts["FEE_THIRD"],
        "third_fee_assets": sorted(third_fee_assets),
        "symbol_count_with_fills": len(symbols),
        "event_identity_unique": len(seen_ids) == len(events),
    }
    return dict(delta), meta


def build_accounting_reconciliation_gate(
    *,
    a2_payload: Mapping[str, Any],
    a31_payload: Mapping[str, Any],
    a32_payload: Mapping[str, Any],
    quantity_tolerance: Decimal = QUANTITY_TOLERANCE,
    max_temporal_alignment_ms: int = MAX_TEMPORAL_ALIGNMENT_MS,
) -> dict[str, Any]:
    if quantity_tolerance <= 0:
        raise AccountingReconciliationError("INVALID_QUANTITY_TOLERANCE")

    temporal = validate_temporal_alignment(
        a2_payload,
        a31_payload,
        a32_payload,
        max_alignment_ms=max_temporal_alignment_ms,
    )

    current = extract_current_economic_quantities(a2_payload)
    cashflow_delta, cashflow_meta = extract_cashflow_scope_deltas(
        a31_payload,
        start_ms=temporal["a3_2_window_start_ms"],
        end_ms=temporal["a3_2_window_end_ms"],
    )
    trade_delta, trade_meta = extract_trade_base_deltas(a32_payload)

    assets = sorted(trade_delta)
    rows: list[dict[str, Any]] = []
    class_counts = Counter()
    third_fee_block = trade_meta["third_fee_fill_count"] > 0

    for asset in assets:
        current_qty = current.get(asset, Decimal(0))
        known_trade_delta = trade_delta.get(asset, Decimal(0))
        known_scope_flow_delta = cashflow_delta.get(asset, Decimal(0))
        residual = current_qty - known_trade_delta - known_scope_flow_delta

        blockers = ["NONTRADE_FLOW_COVERAGE_UNAVAILABLE"]
        if third_fee_block and asset in set(trade_meta["third_fee_assets"]):
            classification = "THIRD_ASSET_FEE_VALUATION_REQUIRED"
            blockers.append("THIRD_ASSET_FEE_VALUATION_REQUIRED")
        elif residual < -quantity_tolerance:
            classification = "UNRECONCILED_NEGATIVE_OPENING_RESIDUAL"
            blockers.append("NEGATIVE_OPENING_RESIDUAL")
        elif abs(residual) <= quantity_tolerance:
            classification = "SELF_CONTAINED_ZERO_OPENING"
        else:
            classification = "OPENING_QUANTITY_PRESENT_COST_UNKNOWN"
            blockers.append("OPENING_COST_BASIS_UNKNOWN")

        class_counts[classification] += 1
        rows.append({
            "asset": asset,
            "classification": classification,
            "completeness": "PARTIAL",
            "current_economic_quantity": _fmt(current_qty),
            "known_trade_base_delta": _fmt(known_trade_delta),
            "known_account_scope_cashflow_delta": _fmt(known_scope_flow_delta),
            "reconstructed_opening_residual_quantity": _fmt(residual),
            "quantity_tolerance": _fmt(quantity_tolerance),
            "realized_pnl_ready": False,
            "realized_pnl": None,
            "blockers": blockers,
        })

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": PASS_STATUS,
        "overall_completeness": "PARTIAL",
        "realized_pnl_ready": False,
        "realized_pnl_ready_asset_count": 0,
        "realized_pnl": None,
        "realized_pnl_method": "NOT_COMPUTED_A4_0_RECONCILIATION_GATE",
        "planned_cost_basis_method": "MOVING_WEIGHTED_AVERAGE_COST",
        "nontrade_flow_coverage": "UNAVAILABLE",
        "temporal_alignment": temporal,
        "source_contract": {
            "a2_status": a2_payload.get("status"),
            "a3_1_status": a31_payload.get("status"),
            "a3_2_status": a32_payload.get("status"),
            "a3_2_candidate_symbol_trade_history_complete": True,
            "a3_2_account_wide_trade_history_complete": bool(
                a32_payload.get("coverage", {}).get("account_wide_trade_history_complete")
            ),
        },
        "aggregate": {
            "asset_count_with_fills": len(assets),
            "fill_count": trade_meta["fill_count"],
            "buy_fill_count": trade_meta["buy_fill_count"],
            "sell_fill_count": trade_meta["sell_fill_count"],
            "base_fee_fill_count": trade_meta["base_fee_fill_count"],
            "quote_fee_fill_count": trade_meta["quote_fee_fill_count"],
            "third_fee_fill_count": trade_meta["third_fee_fill_count"],
            "third_fee_asset_count": len(trade_meta["third_fee_assets"]),
            "cashflow_event_type_counts": cashflow_meta,
            "classification_counts": dict(sorted(class_counts.items())),
        },
        "assets": rows,
        "next_gate": {
            "phase": "P6_A4_1_OPENING_BASIS_AND_NONTRADE_FLOW_EVIDENCE",
            "required": True,
            "realized_pnl_claim_allowed": False,
        },
        **SAFETY,
    }
