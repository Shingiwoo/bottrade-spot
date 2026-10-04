from __future__ import annotations

"""P6 Account Performance V2 persistent WAC accounting state."""

from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import Any, Mapping

from .binance_account_performance_v2_store import AccountPerformanceV2Store

MODEL = "SPOT_V4_BINANCE_ACCOUNT_PERFORMANCE_V2_ACCOUNTING"
SCHEMA_VERSION = "2.2.0"
EPSILON = Decimal("0.00000001")
QUOTE_ASSET = "USDT"
PERSISTENT_OPENING_BASIS_REASON = "OPENING_BASIS_REQUIRED_POSITIVE_CURRENT_QTY"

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
}

class AccountingError(RuntimeError):
    pass

def _d(value: Any, *, field: str) -> Decimal:
    try:
        out = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise AccountingError(f"INVALID_DECIMAL:{field}") from exc
    if not out.is_finite():
        raise AccountingError(f"NONFINITE_DECIMAL:{field}")
    return out

def _fmt(value: Decimal) -> str:
    return "0" if value == 0 else format(value.normalize(), "f")

def _now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")

def _base_asset(symbol: str) -> str:
    symbol = str(symbol).strip().upper()
    if not symbol.endswith(QUOTE_ASSET) or len(symbol) <= len(QUOTE_ASSET):
        raise AccountingError(f"UNSUPPORTED_QUOTE_ASSET:{symbol}")
    return symbol[:-len(QUOTE_ASSET)]

def seed_opening_basis_guards_from_a2(
    store: AccountPerformanceV2Store,
    a2_payload: Mapping[str, Any],
) -> dict[str, Any]:
    if a2_payload.get("status") != "PASS_A2_CURRENT_SPOT_AND_FLEXIBLE_EARN_NAV":
        raise AccountingError("A2_DEPENDENCY_NOT_PASS")
    valuation=a2_payload.get("valuation")
    if not isinstance(valuation, Mapping):
        raise AccountingError("A2_VALUATION_NOT_OBJECT")
    totals: dict[str, Decimal] = {}
    spot=valuation.get("spot")
    if not isinstance(spot, Mapping) or not isinstance(spot.get("balances"), list):
        raise AccountingError("A2_SPOT_BALANCES_NOT_LIST")
    for row in spot["balances"]:
        if not isinstance(row, Mapping):
            raise AccountingError("A2_SPOT_BALANCE_ROW_NOT_OBJECT")
        asset=str(row.get("asset") or "").strip().upper()
        if not asset:
            raise AccountingError("A2_SPOT_ASSET_MISSING")
        totals[asset]=totals.get(asset, Decimal(0))+_d(row.get("total",0),field=f"A2_SPOT:{asset}:total")
    flexible=valuation.get("simple_earn_flexible")
    if not isinstance(flexible, Mapping) or not isinstance(flexible.get("positions"), list):
        raise AccountingError("A2_FLEXIBLE_POSITIONS_NOT_LIST")
    for row in flexible["positions"]:
        if not isinstance(row, Mapping):
            raise AccountingError("A2_FLEXIBLE_ROW_NOT_OBJECT")
        asset=str(row.get("asset") or "").strip().upper()
        if not asset:
            raise AccountingError("A2_FLEXIBLE_ASSET_MISSING")
        totals[asset]=totals.get(asset, Decimal(0))+_d(row.get("total_amount",0),field=f"A2_FLEXIBLE:{asset}:total_amount")

    now=_now()
    seeded=0
    already=0
    zero_current=0
    with store.transaction() as conn:
        cursor_rows=conn.execute(
            "SELECT state_key,state_value FROM sync_state WHERE namespace='accounting_cursor' ORDER BY state_key"
        ).fetchall()
        for row in cursor_rows:
            symbol=str(row["state_key"]).strip().upper()
            if conn.execute("SELECT 1 FROM inventory_state WHERE symbol=?",(symbol,)).fetchone() is not None:
                continue
            base=_base_asset(symbol)
            current_qty=totals.get(base,Decimal(0))
            if current_qty <= EPSILON:
                zero_current += 1
                continue
            prior=conn.execute("SELECT reason FROM accounting_blocks WHERE symbol=?",(symbol,)).fetchone()
            if prior is not None:
                already += 1
                continue
            conn.execute(
                "INSERT INTO accounting_blocks(symbol,trade_id,reason,created_at) VALUES (?,?,?,?)",
                (symbol,int(row["state_value"]),PERSISTENT_OPENING_BASIS_REASON,now),
            )
            seeded += 1
    return {
        "status":"PASS_OPENING_BASIS_GUARD",
        "guard_seeded_count":seeded,
        "guard_already_present_count":already,
        "zero_current_unseeded_count":zero_current,
        **SAFETY,
    }


def _block(store, symbol: str, trade_id: int | None, reason: str) -> None:
    with store.transaction() as conn:
        conn.execute(
            """INSERT INTO accounting_blocks(symbol,trade_id,reason,created_at)
               VALUES (?,?,?,?)
               ON CONFLICT(symbol) DO UPDATE SET
                 trade_id=excluded.trade_id,
                 reason=excluded.reason,
                 created_at=excluded.created_at""",
            (symbol, trade_id, reason, _now()),
        )

def _clear_block_locked(conn, symbol: str) -> None:
    conn.execute("DELETE FROM accounting_blocks WHERE symbol=?", (symbol,))

def process_symbol_accounting(store: AccountPerformanceV2Store, symbol: str) -> dict[str, Any]:
    symbol = str(symbol).strip().upper()
    base = _base_asset(symbol)
    persistent = store.connection.execute(
        "SELECT trade_id,reason FROM accounting_blocks WHERE symbol=?", (symbol,)
    ).fetchone()
    if persistent is not None and str(persistent["reason"]) == PERSISTENT_OPENING_BASIS_REASON:
        return {
            "status":"BLOCKED",
            "symbol":symbol,
            "blocker":PERSISTENT_OPENING_BASIS_REASON,
            "blocked_trade_id":persistent["trade_id"],
            "applied_count":0,
            "realized_count":0,
            **SAFETY,
        }
    inv = store.connection.execute(
        "SELECT * FROM inventory_state WHERE symbol=?", (symbol,)
    ).fetchone()
    quantity = _d(inv["quantity"], field=f"{symbol}:inventory_qty") if inv else Decimal(0)
    carrying = _d(inv["carrying_cost_usdt"], field=f"{symbol}:carrying") if inv else Decimal(0)
    inv_last_applied = (
        int(inv["last_applied_trade_id"])
        if inv is not None and inv["last_applied_trade_id"] is not None
        else None
    )
    accounting_cursor_text = store.get_sync_state("accounting_cursor", symbol)
    accounting_cursor = int(accounting_cursor_text) if accounting_cursor_text is not None else None
    candidates = [v for v in (inv_last_applied, accounting_cursor) if v is not None]
    last_applied = max(candidates) if candidates else None
    if last_applied is None:
        rows = store.connection.execute(
            "SELECT * FROM trade_events WHERE symbol=? ORDER BY trade_id", (symbol,)
        ).fetchall()
    else:
        rows = store.connection.execute(
            "SELECT * FROM trade_events WHERE symbol=? AND trade_id>? ORDER BY trade_id",
            (symbol, last_applied),
        ).fetchall()

    applied = 0
    realized_count = 0
    realized_net = Decimal(0)

    for row in rows:
        trade_id = int(row["trade_id"])
        side = str(row["side"]).upper()
        qty = _d(row["qty"], field=f"{symbol}:{trade_id}:qty")
        quote_qty = _d(row["quote_qty"], field=f"{symbol}:{trade_id}:quote_qty")
        fee = _d(row["commission"], field=f"{symbol}:{trade_id}:fee")
        fee_asset = str(row["commission_asset"] or "").strip().upper()

        if fee and fee_asset not in {base, QUOTE_ASSET}:
            reason = "THIRD_ASSET_FEE_REQUIRES_HISTORICAL_VALUATION"
            _block(store, symbol, trade_id, reason)
            return {
                "status":"BLOCKED","symbol":symbol,"blocker":reason,
                "blocked_trade_id":trade_id,"fee_asset":fee_asset,
                "applied_count":applied,"realized_count":realized_count,**SAFETY
            }

        now = _now()
        if side == "BUY":
            received = qty - (fee if fee_asset == base else Decimal(0))
            cost = quote_qty + (fee if fee_asset == QUOTE_ASSET else Decimal(0))
            if received <= 0:
                reason = "NONPOSITIVE_BASE_RECEIVED"
                _block(store, symbol, trade_id, reason)
                return {"status":"BLOCKED","symbol":symbol,"blocker":reason,**SAFETY}
            quantity += received
            carrying += cost
            avg = carrying / quantity if quantity else None
            with store.transaction() as conn:
                conn.execute(
                    """INSERT INTO inventory_state(
                         symbol,quantity,carrying_cost_usdt,average_cost_usdt,
                         last_applied_trade_id,last_applied_event_time_ms,updated_at
                       ) VALUES (?,?,?,?,?,?,?)
                       ON CONFLICT(symbol) DO UPDATE SET
                         quantity=excluded.quantity,
                         carrying_cost_usdt=excluded.carrying_cost_usdt,
                         average_cost_usdt=excluded.average_cost_usdt,
                         last_applied_trade_id=excluded.last_applied_trade_id,
                         last_applied_event_time_ms=excluded.last_applied_event_time_ms,
                         updated_at=excluded.updated_at""",
                    (symbol,_fmt(quantity),_fmt(carrying),_fmt(avg) if avg is not None else None,
                     trade_id,int(row["event_time_ms"]),now),
                )
                store._set_sync_state_locked(
                    conn,
                    "accounting_cursor",
                    symbol,
                    str(trade_id),
                    updated_at=now,
                    monotonic_int=True,
                )
                _clear_block_locked(conn, symbol)
            applied += 1
            last_applied = trade_id
            continue

        if side != "SELL":
            reason = "INVALID_SIDE"
            _block(store, symbol, trade_id, reason)
            return {"status":"BLOCKED","symbol":symbol,"blocker":reason,**SAFETY}

        disposed = qty + (fee if fee_asset == base else Decimal(0))
        proceeds = quote_qty - (fee if fee_asset == QUOTE_ASSET else Decimal(0))
        if quantity <= 0 or disposed > quantity + EPSILON:
            reason = "PRIOR_OR_NONTRADE_INVENTORY_REQUIRED"
            _block(store, symbol, trade_id, reason)
            return {
                "status":"BLOCKED","symbol":symbol,"blocker":reason,
                "blocked_trade_id":trade_id,"applied_count":applied,**SAFETY
            }

        avg = carrying / quantity
        cost_removed = avg * disposed
        pnl = proceeds - cost_removed
        quantity -= disposed
        carrying -= cost_removed
        if abs(quantity) <= EPSILON:
            quantity = Decimal(0)
            carrying = Decimal(0)
        avg_after = carrying / quantity if quantity else None

        with store.transaction() as conn:
            if conn.execute(
                "SELECT 1 FROM realized_pnl_events WHERE symbol=? AND trade_id=?",
                (symbol,trade_id),
            ).fetchone() is not None:
                raise AccountingError(
                    f"REALIZED_EVENT_ALREADY_EXISTS_WITH_UNAPPLIED_CURSOR:{symbol}:{trade_id}"
                )
            conn.execute(
                """INSERT INTO realized_pnl_events(
                     symbol,trade_id,event_time_ms,proceeds_usdt,cost_basis_usdt,
                     realized_pnl_usdt,fee_asset,fee_amount,method,created_at
                   ) VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (symbol,trade_id,int(row["event_time_ms"]),_fmt(proceeds),_fmt(cost_removed),
                 _fmt(pnl),fee_asset or None,_fmt(fee),"PERSISTENT_WAC_V1_PARITY",now),
            )
            conn.execute(
                """INSERT INTO inventory_state(
                     symbol,quantity,carrying_cost_usdt,average_cost_usdt,
                     last_applied_trade_id,last_applied_event_time_ms,updated_at
                   ) VALUES (?,?,?,?,?,?,?)
                   ON CONFLICT(symbol) DO UPDATE SET
                     quantity=excluded.quantity,
                     carrying_cost_usdt=excluded.carrying_cost_usdt,
                     average_cost_usdt=excluded.average_cost_usdt,
                     last_applied_trade_id=excluded.last_applied_trade_id,
                     last_applied_event_time_ms=excluded.last_applied_event_time_ms,
                     updated_at=excluded.updated_at""",
                (symbol,_fmt(quantity),_fmt(carrying),_fmt(avg_after) if avg_after is not None else None,
                 trade_id,int(row["event_time_ms"]),now),
            )
            store._set_sync_state_locked(
                conn,
                "accounting_cursor",
                symbol,
                str(trade_id),
                updated_at=now,
                monotonic_int=True,
            )
            _clear_block_locked(conn, symbol)

        applied += 1
        realized_count += 1
        realized_net += pnl
        last_applied = trade_id

    return {
        "status":"PASS","symbol":symbol,"applied_count":applied,
        "realized_count":realized_count,"realized_net_usdt":_fmt(realized_net),
        "ending_quantity":_fmt(quantity),"ending_carrying_cost_usdt":_fmt(carrying),
        "last_applied_trade_id":last_applied,**SAFETY
    }

def reconcile_accounting_state(store: AccountPerformanceV2Store) -> dict[str, Any]:
    duplicate_realized = int(store.connection.execute(
        "SELECT COUNT(*) FROM (SELECT symbol,trade_id,COUNT(*) c "
        "FROM realized_pnl_events GROUP BY symbol,trade_id HAVING c>1)"
    ).fetchone()[0])
    blocks = [dict(row) for row in store.connection.execute(
        "SELECT symbol,trade_id,reason,created_at FROM accounting_blocks ORDER BY symbol"
    ).fetchall()]
    regressions = []
    for row in store.connection.execute(
        "SELECT symbol,last_applied_trade_id FROM inventory_state "
        "WHERE last_applied_trade_id IS NOT NULL"
    ).fetchall():
        max_id = store.connection.execute(
            "SELECT MAX(trade_id) FROM trade_events WHERE symbol=?", (row["symbol"],)
        ).fetchone()[0]
        if max_id is not None and int(row["last_applied_trade_id"]) > int(max_id):
            regressions.append(str(row["symbol"]))
    return {
        "status":"PASS" if not duplicate_realized and not regressions else "FAIL",
        "duplicate_realized_events":duplicate_realized,
        "inventory_cursor_regressions":regressions,
        "blocked_symbols":blocks,
        "cashflow_event_count":int(store.connection.execute(
            "SELECT COUNT(*) FROM cashflow_events"
        ).fetchone()[0]),
        "cashflow_economic_treatment":"SEPARATE_FROM_TRADING_PNL",
        **SAFETY
    }

def run_accounting_cycle(store: AccountPerformanceV2Store) -> dict[str, Any]:
    symbols = [str(row["symbol"]) for row in store.connection.execute(
        "SELECT DISTINCT symbol FROM trade_events ORDER BY symbol"
    ).fetchall()]
    results = [process_symbol_accounting(store, symbol) for symbol in symbols]
    reconciliation = reconcile_accounting_state(store)
    unexpected_blocks=[
        r for r in results
        if r["status"] != "PASS" and r.get("blocker") != PERSISTENT_OPENING_BASIS_REASON
    ]
    known_opening_basis_blocks=sum(
        1 for r in results
        if r["status"] != "PASS" and r.get("blocker") == PERSISTENT_OPENING_BASIS_REASON
    )
    return {
        "model":MODEL,"schema_version":SCHEMA_VERSION,
        "status":"PASS_P4_ACCOUNTING" if not unexpected_blocks
                 and reconciliation["status"]=="PASS" else "BLOCKED_P4_ACCOUNTING",
        "symbol_count":len(symbols),"symbol_results":results,
        "known_opening_basis_block_count":known_opening_basis_blocks,
        "reconciliation":reconciliation,**SAFETY
    }
