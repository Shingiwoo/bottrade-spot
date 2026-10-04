from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from .binance_account_performance_v2_accounting import (
    PERSISTENT_OPENING_BASIS_REASON,
    reconcile_accounting_state,
)
from .binance_account_performance_v2_store import AccountPerformanceV2Store

MODEL = "SPOT_V4_BINANCE_ACCOUNT_PERFORMANCE_V2_RECONCILIATION"
SCHEMA_VERSION = "1.0.0"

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


def run_nightly_reconciliation(
    store: AccountPerformanceV2Store,
    *,
    max_nav_age_ms: int = 15 * 60 * 1000,
    as_of_ms: int | None = None,
) -> dict[str, Any]:
    now_ms = int(datetime.now(UTC).timestamp() * 1000) if as_of_ms is None else int(as_of_ms)
    reasons: list[str] = []

    accounting = reconcile_accounting_state(store)
    if accounting["status"] != "PASS":
        reasons.append("ACCOUNTING_RECONCILIATION_FAILED")
    known_opening_basis_blocks = [
        row for row in accounting["blocked_symbols"]
        if str(row.get("reason")) == PERSISTENT_OPENING_BASIS_REASON
    ]
    unexpected_blocks = [
        row for row in accounting["blocked_symbols"]
        if str(row.get("reason")) != PERSISTENT_OPENING_BASIS_REASON
    ]
    if unexpected_blocks:
        reasons.append("ACCOUNTING_BLOCKS_PRESENT")

    cursor_rows = store.connection.execute(
        "SELECT state_key,state_value FROM sync_state WHERE namespace='trade_cursor'"
    ).fetchall()
    trade_cursors = {str(r["state_key"]): int(r["state_value"]) for r in cursor_rows}
    accounting_rows = store.connection.execute(
        "SELECT state_key,state_value FROM sync_state WHERE namespace='accounting_cursor'"
    ).fetchall()
    accounting_cursors = {str(r["state_key"]): int(r["state_value"]) for r in accounting_rows}

    missing_trade_cursor = []
    accounting_lag = []
    for row in store.connection.execute(
        "SELECT symbol,MAX(trade_id) AS max_trade_id FROM trade_events GROUP BY symbol"
    ).fetchall():
        symbol = str(row["symbol"])
        max_id = int(row["max_trade_id"])
        tcur = trade_cursors.get(symbol)
        if tcur is None or tcur <= max_id:
            missing_trade_cursor.append(symbol)
        acur = accounting_cursors.get(symbol)
        blocked = store.connection.execute(
            "SELECT 1 FROM accounting_blocks WHERE symbol=?", (symbol,)
        ).fetchone()
        if blocked is None and (acur is None or acur < max_id):
            accounting_lag.append(symbol)

    if missing_trade_cursor:
        reasons.append("TRADE_CURSOR_COVERAGE_FAILED")
    if accounting_lag:
        reasons.append("ACCOUNTING_CURSOR_LAG")

    duplicates = {}
    for name, key in (
        ("trade_events", "source,symbol,trade_id"),
        ("cashflow_events", "source,event_id"),
        ("realized_pnl_events", "symbol,trade_id"),
    ):
        count = int(store.connection.execute(
            f"SELECT COUNT(*) FROM (SELECT {key},COUNT(*) c FROM {name} "
            f"GROUP BY {key} HAVING c>1)"
        ).fetchone()[0])
        duplicates[name] = count
        if count:
            reasons.append(f"DUPLICATE_{name.upper()}")

    nav = store.connection.execute(
        "SELECT snapshot_at_ms FROM nav_snapshots ORDER BY snapshot_at_ms DESC LIMIT 1"
    ).fetchone()
    nav_age_ms = None if nav is None else max(0, now_ms - int(nav["snapshot_at_ms"]))
    if nav_age_ms is None or nav_age_ms > max_nav_age_ms:
        reasons.append("NAV_STALE_OR_MISSING")

    nonfinal_old = [
        str(r["date_wib"]) for r in store.connection.execute(
            "SELECT date_wib FROM daily_summary WHERE is_final=0 AND date_wib < "
            "date(datetime(?/1000,'unixepoch','+7 hours'))",
            (now_ms,),
        ).fetchall()
    ]
    if nonfinal_old:
        reasons.append("PRIOR_DAILY_ROW_NOT_FINAL")

    full_replay_required = bool(reasons)
    status = (
        "PASS_NIGHTLY_BOUNDED_RECONCILIATION"
        if not reasons
        else "ESCALATE_FULL_REPLAY_REQUIRED"
    )
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": status,
        "evaluated_at": datetime.fromtimestamp(now_ms/1000, tz=UTC).isoformat().replace("+00:00","Z"),
        "full_replay_required": full_replay_required,
        "full_replay_executed": False,
        "escalation_reasons": sorted(set(reasons)),
        "trade_cursor_symbol_count": len(trade_cursors),
        "accounting_cursor_symbol_count": len(accounting_cursors),
        "missing_trade_cursor_symbols": missing_trade_cursor,
        "accounting_lag_symbols": accounting_lag,
        "duplicate_groups": duplicates,
        "nav_age_ms": nav_age_ms,
        "max_nav_age_ms": max_nav_age_ms,
        "prior_nonfinal_daily_rows": nonfinal_old,
        "known_opening_basis_block_count": len(known_opening_basis_blocks),
        "unexpected_accounting_block_count": len(unexpected_blocks),
        "accounting": accounting,
        **SAFETY,
    }
