from __future__ import annotations

"""P6 Account Performance V2 persistent SQLite ledger foundation.

P1 owns durable storage, schema/versioning, atomic dedupe/cursor primitives and
bootstrap from already-accepted V1 evidence. It intentionally does not fetch
Binance data and does not compute new realized PnL. Incremental REST ingestion
is P2; stream ingestion is P3; persistent WAC accounting is P4; daily
aggregation/rollover is P5.
"""

from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
import hashlib
import json
import os
from pathlib import Path
import sqlite3
from typing import Any, Iterator, Mapping, Sequence

MODEL = "SPOT_V4_BINANCE_ACCOUNT_PERFORMANCE_V2_STORE"
SCHEMA_VERSION = "2.2.0"
SQLITE_USER_VERSION = 3

PASS_A31 = "PASS_A3_1_CASHFLOW_LEDGER"
PASS_A32 = "PASS_A3_2_ACCOUNT_TRADE_FILL_LEDGER"
PASS_PERFORMANCE_V1 = "PASS_ACCOUNT_PERFORMANCE_V1"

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

_SECRET_TOKENS = (
    "api_key",
    "apikey",
    "secret_key",
    "secretkey",
    "signature",
    "x-mbx-apikey",
    "credential",
    "private_key",
)


class AccountPerformanceV2StoreError(RuntimeError):
    pass


class SchemaVersionError(AccountPerformanceV2StoreError):
    pass


class LedgerConflictError(AccountPerformanceV2StoreError):
    pass


class BootstrapEvidenceError(AccountPerformanceV2StoreError):
    pass


def _utc_now_iso() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _canonical_json(value: Any) -> str:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )


def _sha256_json(value: Any) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8")).hexdigest()


def _assert_no_secret_material(value: Any, *, path: str = "root") -> None:
    if isinstance(value, Mapping):
        for key, child in value.items():
            normalized = str(key).lower().replace("-", "_")
            if any(token.replace("-", "_") in normalized for token in _SECRET_TOKENS):
                raise AccountPerformanceV2StoreError(
                    f"SECRET_LIKE_FIELD_FORBIDDEN:{path}.{key}"
                )
            _assert_no_secret_material(child, path=f"{path}.{key}")
    elif isinstance(value, (list, tuple)):
        for index, child in enumerate(value):
            _assert_no_secret_material(child, path=f"{path}[{index}]")


def _as_nonnegative_int(value: Any, *, field: str) -> int:
    try:
        out = int(value)
    except (TypeError, ValueError) as exc:
        raise AccountPerformanceV2StoreError(f"INVALID_INTEGER:{field}") from exc
    if out < 0:
        raise AccountPerformanceV2StoreError(f"NEGATIVE_INTEGER:{field}")
    return out


def _as_decimal_text(value: Any, *, field: str, allow_negative: bool = False) -> str:
    try:
        out = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise AccountPerformanceV2StoreError(f"INVALID_DECIMAL:{field}") from exc
    if not out.is_finite() or (not allow_negative and out < 0):
        raise AccountPerformanceV2StoreError(f"INVALID_DECIMAL:{field}")
    if out == 0:
        return "0"
    return format(out.normalize(), "f")


def _normalize_symbol(value: Any) -> str:
    out = str(value or "").strip().upper()
    if not out or len(out) > 30 or not out.isalnum():
        raise AccountPerformanceV2StoreError(f"INVALID_SYMBOL:{out or 'MISSING'}")
    return out


def _normalize_side(value: Any) -> str:
    out = str(value or "").strip().upper()
    if out not in {"BUY", "SELL"}:
        raise AccountPerformanceV2StoreError(f"INVALID_SIDE:{out or 'MISSING'}")
    return out


def _normalize_trade_event(event: Mapping[str, Any]) -> dict[str, Any]:
    _assert_no_secret_material(event)
    source = str(event.get("source") or "BINANCE_SPOT_MY_TRADES").strip().upper()
    symbol = _normalize_symbol(event.get("symbol"))
    trade_id = _as_nonnegative_int(event.get("trade_id"), field="trade_id")
    order_id = _as_nonnegative_int(event.get("order_id"), field="order_id")
    event_time_ms = _as_nonnegative_int(
        event.get("event_time_ms"), field="event_time_ms"
    )
    normalized = {
        "source": source,
        "symbol": symbol,
        "trade_id": trade_id,
        "order_id": order_id,
        "side": _normalize_side(event.get("side")),
        "price": _as_decimal_text(event.get("price"), field="price"),
        "qty": _as_decimal_text(event.get("qty"), field="qty"),
        "quote_qty": _as_decimal_text(event.get("quote_qty"), field="quote_qty"),
        "commission": _as_decimal_text(event.get("commission", 0), field="commission"),
        "commission_asset": (
            str(event.get("commission_asset") or "").strip().upper() or None
        ),
        "event_time_ms": event_time_ms,
        "event_time_wib": str(event.get("event_time_wib") or "").strip() or None,
    }
    if Decimal(normalized["price"]) <= 0 or Decimal(normalized["qty"]) <= 0:
        raise AccountPerformanceV2StoreError(
            f"TRADE_PRICE_OR_QTY_NONPOSITIVE:{symbol}:{trade_id}"
        )
    normalized["dedupe_key"] = _sha256_json(normalized)
    normalized["payload_json"] = _canonical_json(dict(event))
    return normalized


def _normalize_cashflow_event(event: Mapping[str, Any]) -> dict[str, Any]:
    _assert_no_secret_material(event)
    event_id = str(event.get("event_id") or "").strip()
    event_type = str(event.get("event_type") or "").strip().upper()
    asset = str(event.get("asset") or "").strip().upper()
    source = str(
        event.get("source")
        or (f"BINANCE_CASHFLOW_{event_type}" if event_type else "")
    ).strip().upper()
    if not source or not event_id or not event_type or not asset:
        raise AccountPerformanceV2StoreError("CASHFLOW_IDENTITY_INCOMPLETE")
    event_time_ms_raw = event.get("event_time_ms")
    event_time_ms = (
        None
        if event_time_ms_raw is None
        else _as_nonnegative_int(event_time_ms_raw, field="event_time_ms")
    )
    amount = event.get("amount")
    if amount is None:
        amount = event.get("source_amount")
    if amount is None:
        amount = event.get("obtain_amount")
    if amount is None:
        raise AccountPerformanceV2StoreError(
            f"CASHFLOW_AMOUNT_MISSING:{source}:{event_id}"
        )
    normalized = {
        "source": source,
        "event_id": event_id,
        "event_type": event_type,
        "asset": asset,
        "amount": _as_decimal_text(amount, field="amount"),
        "fee_asset": str(event.get("fee_asset") or asset).strip().upper() or None,
        "fee_amount": _as_decimal_text(
            event.get("fee_amount", event.get("fee", 0)), field="fee_amount"
        ),
        "event_time_ms": event_time_ms,
        "event_time_wib": str(event.get("event_time_wib") or "").strip() or None,
    }
    normalized["dedupe_key"] = _sha256_json(normalized)
    normalized["payload_json"] = _canonical_json(dict(event))
    return normalized


def _validate_date_wib(value: Any) -> str:
    out = str(value or "").strip()
    try:
        datetime.strptime(out, "%Y-%m-%d")
    except ValueError as exc:
        raise AccountPerformanceV2StoreError(
            f"INVALID_WIB_DATE:{out or 'MISSING'}"
        ) from exc
    return out


@dataclass(frozen=True, slots=True)
class BootstrapResult:
    status: str
    bootstrap_end_ms: int
    source_hash: str
    trade_inserted: int
    cashflow_inserted: int
    cursor_seeded: int
    inventory_seeded: int
    daily_seeded: int

    def as_dict(self) -> dict[str, Any]:
        return {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "status": self.status,
            "bootstrap_end_ms": self.bootstrap_end_ms,
            "source_hash": self.source_hash,
            "trade_inserted": self.trade_inserted,
            "cashflow_inserted": self.cashflow_inserted,
            "cursor_seeded": self.cursor_seeded,
            "inventory_seeded": self.inventory_seeded,
            "daily_seeded": self.daily_seeded,
            **SAFETY,
        }


class AccountPerformanceV2Store:
    def __init__(self, path: str | os.PathLike[str]) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        try:
            os.chmod(self.path.parent, 0o700)
        except PermissionError:
            pass
        self.connection = sqlite3.connect(
            self.path,
            timeout=10,
            isolation_level=None,
        )
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection.execute("PRAGMA busy_timeout = 10000")
        self.connection.execute("PRAGMA synchronous = FULL")
        self.connection.execute("PRAGMA journal_mode = WAL")
        self._migrate()
        try:
            os.chmod(self.path, 0o600)
        except PermissionError:
            pass

    def close(self) -> None:
        self.connection.close()

    def __enter__(self) -> "AccountPerformanceV2Store":
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            yield self.connection
        except BaseException:
            self.connection.execute("ROLLBACK")
            raise
        else:
            self.connection.execute("COMMIT")

    def _migrate(self) -> None:
        current = int(self.connection.execute("PRAGMA user_version").fetchone()[0])
        if current > SQLITE_USER_VERSION:
            raise SchemaVersionError(
                f"SQLITE_SCHEMA_TOO_NEW:{current}>{SQLITE_USER_VERSION}"
            )
        if current == 0:
            now = _utc_now_iso()
            safe_now = now.replace("'", "''")
            safe_schema = SCHEMA_VERSION.replace("'", "''")
            self.connection.executescript(
                f"""
                BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version INTEGER PRIMARY KEY,
                    applied_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS meta (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS trade_events (
                    source TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    trade_id INTEGER NOT NULL,
                    order_id INTEGER NOT NULL,
                    side TEXT NOT NULL CHECK(side IN ('BUY','SELL')),
                    price TEXT NOT NULL,
                    qty TEXT NOT NULL,
                    quote_qty TEXT NOT NULL,
                    commission TEXT NOT NULL,
                    commission_asset TEXT,
                    event_time_ms INTEGER NOT NULL,
                    event_time_wib TEXT,
                    ingested_at TEXT NOT NULL,
                    dedupe_key TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    PRIMARY KEY(source, symbol, trade_id)
                );
                CREATE INDEX IF NOT EXISTS idx_trade_events_time
                    ON trade_events(event_time_ms);
                CREATE INDEX IF NOT EXISTS idx_trade_events_symbol_time
                    ON trade_events(symbol, event_time_ms);
                CREATE TABLE IF NOT EXISTS cashflow_events (
                    source TEXT NOT NULL,
                    event_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    asset TEXT NOT NULL,
                    amount TEXT NOT NULL,
                    fee_asset TEXT,
                    fee_amount TEXT NOT NULL,
                    event_time_ms INTEGER,
                    event_time_wib TEXT,
                    ingested_at TEXT NOT NULL,
                    dedupe_key TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    PRIMARY KEY(source, event_id)
                );
                CREATE INDEX IF NOT EXISTS idx_cashflow_events_time
                    ON cashflow_events(event_time_ms);
                CREATE TABLE IF NOT EXISTS inventory_state (
                    symbol TEXT PRIMARY KEY,
                    quantity TEXT NOT NULL,
                    carrying_cost_usdt TEXT NOT NULL,
                    average_cost_usdt TEXT,
                    last_applied_trade_id INTEGER,
                    last_applied_event_time_ms INTEGER,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS nav_snapshots (
                    snapshot_at_ms INTEGER PRIMARY KEY,
                    snapshot_at_wib TEXT,
                    account_nav_usdt TEXT NOT NULL,
                    available_cash_usdt TEXT NOT NULL,
                    held_asset_value_usdt TEXT NOT NULL,
                    source TEXT NOT NULL,
                    ingested_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS sync_state (
                    namespace TEXT NOT NULL,
                    state_key TEXT NOT NULL,
                    state_value TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY(namespace, state_key)
                );
                CREATE TABLE IF NOT EXISTS daily_summary (
                    date_wib TEXT PRIMARY KEY,
                    gross_realized_profit_usdt TEXT NOT NULL DEFAULT '0',
                    gross_realized_loss_usdt TEXT NOT NULL DEFAULT '0',
                    trading_fees_usdt TEXT NOT NULL DEFAULT '0',
                    net_realized_trading_result_usdt TEXT NOT NULL DEFAULT '0',
                    positive_decisive_count INTEGER NOT NULL DEFAULT 0,
                    negative_decisive_count INTEGER NOT NULL DEFAULT 0,
                    realized_sell_fill_count INTEGER NOT NULL DEFAULT 0,
                    external_deposit_usdt TEXT NOT NULL DEFAULT '0',
                    external_withdrawal_usdt TEXT NOT NULL DEFAULT '0',
                    fiat_cash_out_usdt TEXT NOT NULL DEFAULT '0',
                    opening_nav_usdt TEXT,
                    closing_nav_usdt TEXT,
                    available_cash_usdt TEXT,
                    held_asset_value_usdt TEXT,
                    first_event_ms INTEGER,
                    last_event_ms INTEGER,
                    summary_updated_at TEXT NOT NULL,
                    is_final INTEGER NOT NULL DEFAULT 0 CHECK(is_final IN (0,1)),
                    source_hash TEXT
                );
                CREATE TABLE IF NOT EXISTS stream_events (
                    dedupe_key TEXT PRIMARY KEY,
                    event_type TEXT NOT NULL,
                    event_time_ms INTEGER NOT NULL,
                    payload_json TEXT NOT NULL,
                    ingested_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_stream_events_type_time
                    ON stream_events(event_type, event_time_ms);
                CREATE TABLE IF NOT EXISTS realized_pnl_events (
                    symbol TEXT NOT NULL,
                    trade_id INTEGER NOT NULL,
                    event_time_ms INTEGER NOT NULL,
                    proceeds_usdt TEXT NOT NULL,
                    cost_basis_usdt TEXT NOT NULL,
                    realized_pnl_usdt TEXT NOT NULL,
                    fee_asset TEXT,
                    fee_amount TEXT NOT NULL,
                    method TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY(symbol, trade_id)
                );
                CREATE INDEX IF NOT EXISTS idx_realized_pnl_events_time
                    ON realized_pnl_events(event_time_ms);
                CREATE TABLE IF NOT EXISTS accounting_blocks (
                    symbol TEXT PRIMARY KEY,
                    trade_id INTEGER,
                    reason TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS bootstrap_runs (
                    bootstrap_end_ms INTEGER PRIMARY KEY,
                    source_hash TEXT NOT NULL,
                    provenance_json TEXT NOT NULL,
                    completed_at TEXT NOT NULL
                );
                INSERT OR IGNORE INTO schema_migrations(version, applied_at)
                    VALUES (1, '{safe_now}');
                INSERT OR IGNORE INTO schema_migrations(version, applied_at)
                    VALUES (2, '{safe_now}');
                INSERT OR IGNORE INTO schema_migrations(version, applied_at)
                    VALUES (3, '{safe_now}');
                INSERT OR REPLACE INTO meta(key, value, updated_at)
                    VALUES ('schema_version', '{safe_schema}', '{safe_now}');
                PRAGMA user_version = {SQLITE_USER_VERSION};
                COMMIT;
                """
            )
        if current == 1:
            now = _utc_now_iso()
            safe_now = now.replace("'", "''")
            safe_schema = SCHEMA_VERSION.replace("'", "''")
            self.connection.executescript(
                f"""
                BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS stream_events (
                    dedupe_key TEXT PRIMARY KEY,
                    event_type TEXT NOT NULL,
                    event_time_ms INTEGER NOT NULL,
                    payload_json TEXT NOT NULL,
                    ingested_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_stream_events_type_time
                    ON stream_events(event_type, event_time_ms);
                INSERT OR IGNORE INTO schema_migrations(version, applied_at)
                    VALUES (2, '{safe_now}');
                INSERT OR REPLACE INTO meta(key, value, updated_at)
                    VALUES ('schema_version', '{safe_schema}', '{safe_now}');
                PRAGMA user_version = 2;
                COMMIT;
                """
            )
            current = 2
        if current == 2:
            now = _utc_now_iso()
            safe_now = now.replace("'", "''")
            safe_schema = SCHEMA_VERSION.replace("'", "''")
            self.connection.executescript(
                f"""
                BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS realized_pnl_events (
                    symbol TEXT NOT NULL,
                    trade_id INTEGER NOT NULL,
                    event_time_ms INTEGER NOT NULL,
                    proceeds_usdt TEXT NOT NULL,
                    cost_basis_usdt TEXT NOT NULL,
                    realized_pnl_usdt TEXT NOT NULL,
                    fee_asset TEXT,
                    fee_amount TEXT NOT NULL,
                    method TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY(symbol, trade_id)
                );
                CREATE INDEX IF NOT EXISTS idx_realized_pnl_events_time
                    ON realized_pnl_events(event_time_ms);
                CREATE TABLE IF NOT EXISTS accounting_blocks (
                    symbol TEXT PRIMARY KEY,
                    trade_id INTEGER,
                    reason TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                INSERT OR IGNORE INTO schema_migrations(version, applied_at)
                    VALUES (3, '{safe_now}');
                INSERT OR REPLACE INTO meta(key, value, updated_at)
                    VALUES ('schema_version', '{safe_schema}', '{safe_now}');
                PRAGMA user_version = 3;
                COMMIT;
                """
            )
        stored = self.connection.execute(
            "SELECT value FROM meta WHERE key='schema_version'"
        ).fetchone()
        if stored is None or stored["value"] != SCHEMA_VERSION:
            raise SchemaVersionError(
                f"SCHEMA_VERSION_MISMATCH:{stored['value'] if stored else 'MISSING'}"
            )

    def schema_snapshot(self) -> dict[str, Any]:
        tables = [
            row["name"]
            for row in self.connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' "
                "AND name NOT LIKE 'sqlite_%' ORDER BY name"
            )
        ]
        return {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "sqlite_user_version": int(
                self.connection.execute("PRAGMA user_version").fetchone()[0]
            ),
            "journal_mode": str(
                self.connection.execute("PRAGMA journal_mode").fetchone()[0]
            ).upper(),
            "foreign_keys": int(
                self.connection.execute("PRAGMA foreign_keys").fetchone()[0]
            ),
            "tables": tables,
            **SAFETY,
        }

    def _insert_trade_locked(
        self,
        conn: sqlite3.Connection,
        event: Mapping[str, Any],
        *,
        ingested_at: str,
    ) -> bool:
        normalized = _normalize_trade_event(event)
        existing = conn.execute(
            "SELECT dedupe_key FROM trade_events "
            "WHERE source=? AND symbol=? AND trade_id=?",
            (
                normalized["source"],
                normalized["symbol"],
                normalized["trade_id"],
            ),
        ).fetchone()
        if existing is not None:
            if existing["dedupe_key"] != normalized["dedupe_key"]:
                raise LedgerConflictError(
                    "TRADE_ID_CONFLICT:"
                    f"{normalized['source']}:{normalized['symbol']}:{normalized['trade_id']}"
                )
            return False
        conn.execute(
            """
            INSERT INTO trade_events(
                source,symbol,trade_id,order_id,side,price,qty,quote_qty,
                commission,commission_asset,event_time_ms,event_time_wib,
                ingested_at,dedupe_key,payload_json
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                normalized["source"],
                normalized["symbol"],
                normalized["trade_id"],
                normalized["order_id"],
                normalized["side"],
                normalized["price"],
                normalized["qty"],
                normalized["quote_qty"],
                normalized["commission"],
                normalized["commission_asset"],
                normalized["event_time_ms"],
                normalized["event_time_wib"],
                ingested_at,
                normalized["dedupe_key"],
                normalized["payload_json"],
            ),
        )
        return True

    def insert_trade_event(self, event: Mapping[str, Any]) -> bool:
        with self.transaction() as conn:
            return self._insert_trade_locked(
                conn, event, ingested_at=_utc_now_iso()
            )

    def _set_sync_state_locked(
        self,
        conn: sqlite3.Connection,
        namespace: str,
        state_key: str,
        state_value: str,
        *,
        updated_at: str,
        monotonic_int: bool = False,
    ) -> bool:
        prior = conn.execute(
            "SELECT state_value FROM sync_state WHERE namespace=? AND state_key=?",
            (namespace, state_key),
        ).fetchone()
        if prior is not None and monotonic_int:
            try:
                if int(state_value) < int(prior["state_value"]):
                    return False
            except ValueError as exc:
                raise AccountPerformanceV2StoreError(
                    f"NON_INTEGER_MONOTONIC_STATE:{namespace}:{state_key}"
                ) from exc
        conn.execute(
            """
            INSERT INTO sync_state(namespace,state_key,state_value,updated_at)
            VALUES (?,?,?,?)
            ON CONFLICT(namespace,state_key) DO UPDATE SET
                state_value=excluded.state_value,
                updated_at=excluded.updated_at
            """,
            (namespace, state_key, state_value, updated_at),
        )
        return True

    def persist_trade_and_cursor(
        self,
        event: Mapping[str, Any],
        *,
        next_from_id: int,
        fail_before_cursor_for_test: bool = False,
    ) -> bool:
        normalized = _normalize_trade_event(event)
        next_id = _as_nonnegative_int(next_from_id, field="next_from_id")
        if next_id <= normalized["trade_id"]:
            raise AccountPerformanceV2StoreError(
                f"CURSOR_MUST_ADVANCE:{next_id}<={normalized['trade_id']}"
            )
        now = _utc_now_iso()
        with self.transaction() as conn:
            inserted = self._insert_trade_locked(
                conn, normalized, ingested_at=now
            )
            if fail_before_cursor_for_test:
                raise AccountPerformanceV2StoreError(
                    "TEST_INJECTED_BEFORE_CURSOR"
                )
            self._set_sync_state_locked(
                conn,
                "trade_cursor",
                normalized["symbol"],
                str(next_id),
                updated_at=now,
                monotonic_int=True,
            )
            return inserted

    def get_sync_state(self, namespace: str, state_key: str) -> str | None:
        row = self.connection.execute(
            "SELECT state_value FROM sync_state WHERE namespace=? AND state_key=?",
            (namespace, state_key),
        ).fetchone()
        return None if row is None else str(row["state_value"])

    def _insert_cashflow_locked(
        self,
        conn: sqlite3.Connection,
        event: Mapping[str, Any],
        *,
        ingested_at: str,
    ) -> bool:
        normalized = _normalize_cashflow_event(event)
        existing = conn.execute(
            "SELECT dedupe_key FROM cashflow_events WHERE source=? AND event_id=?",
            (normalized["source"], normalized["event_id"]),
        ).fetchone()
        if existing is not None:
            if existing["dedupe_key"] != normalized["dedupe_key"]:
                raise LedgerConflictError(
                    f"CASHFLOW_ID_CONFLICT:{normalized['source']}:{normalized['event_id']}"
                )
            return False
        conn.execute(
            """
            INSERT INTO cashflow_events(
                source,event_id,event_type,asset,amount,fee_asset,fee_amount,
                event_time_ms,event_time_wib,ingested_at,dedupe_key,payload_json
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                normalized["source"],
                normalized["event_id"],
                normalized["event_type"],
                normalized["asset"],
                normalized["amount"],
                normalized["fee_asset"],
                normalized["fee_amount"],
                normalized["event_time_ms"],
                normalized["event_time_wib"],
                ingested_at,
                normalized["dedupe_key"],
                normalized["payload_json"],
            ),
        )
        return True

    def insert_cashflow_event(self, event: Mapping[str, Any]) -> bool:
        with self.transaction() as conn:
            return self._insert_cashflow_locked(
                conn, event, ingested_at=_utc_now_iso()
            )

    def _seed_inventory_locked(
        self,
        conn: sqlite3.Connection,
        rows: Sequence[Mapping[str, Any]],
        *,
        updated_at: str,
        max_trade_state_by_symbol: Mapping[str, tuple[int, int]] | None = None,
    ) -> int:
        count = 0
        for row in rows:
            if str(row.get("accounting_status") or "").upper() != "PASS":
                continue
            symbol = _normalize_symbol(row.get("symbol"))
            quantity = _as_decimal_text(
                row.get("ending_quantity_from_trade_history", 0),
                field=f"{symbol}:quantity",
            )
            carrying = _as_decimal_text(
                row.get("ending_carrying_cost_usdt", 0),
                field=f"{symbol}:carrying_cost",
            )
            qty_dec = Decimal(quantity)
            avg = (
                None
                if qty_dec == 0
                else _as_decimal_text(
                    Decimal(carrying) / qty_dec,
                    field=f"{symbol}:average_cost",
                )
            )
            existing = conn.execute(
                "SELECT quantity,carrying_cost_usdt FROM inventory_state WHERE symbol=?",
                (symbol,),
            ).fetchone()
            if existing is not None:
                if (
                    existing["quantity"] != quantity
                    or existing["carrying_cost_usdt"] != carrying
                ):
                    raise LedgerConflictError(
                        f"BOOTSTRAP_INVENTORY_CONFLICT:{symbol}"
                    )
                continue
            state = (max_trade_state_by_symbol or {}).get(symbol)
            conn.execute(
                """
                INSERT INTO inventory_state(
                    symbol,quantity,carrying_cost_usdt,average_cost_usdt,
                    last_applied_trade_id,last_applied_event_time_ms,updated_at
                ) VALUES (?,?,?,?,?,?,?)
                """,
                (
                    symbol,
                    quantity,
                    carrying,
                    avg,
                    state[0] if state else None,
                    state[1] if state else None,
                    updated_at,
                ),
            )
            count += 1
        return count

    def _seed_daily_locked(
        self,
        conn: sqlite3.Connection,
        rows: Sequence[Mapping[str, Any]],
        *,
        source_hash: str,
        updated_at: str,
    ) -> int:
        count = 0
        for row in rows:
            date_wib = _validate_date_wib(row.get("date_wib"))
            values = {
                "gross_realized_profit_usdt": _as_decimal_text(
                    row.get("gross_realized_profit_usdt", 0),
                    field=f"{date_wib}:gross_profit",
                ),
                "gross_realized_loss_usdt": _as_decimal_text(
                    row.get("gross_realized_loss_usdt", 0),
                    field=f"{date_wib}:gross_loss",
                    allow_negative=True,
                ),
                "net_realized_trading_result_usdt": _as_decimal_text(
                    row.get("net_realized_trading_result_usdt", 0),
                    field=f"{date_wib}:net",
                    allow_negative=True,
                ),
                "positive_decisive_count": _as_nonnegative_int(
                    row.get("positive_realized_sell_fill_count", 0),
                    field=f"{date_wib}:positive_count",
                ),
                "negative_decisive_count": _as_nonnegative_int(
                    row.get("negative_realized_sell_fill_count", 0),
                    field=f"{date_wib}:negative_count",
                ),
                "realized_sell_fill_count": _as_nonnegative_int(
                    row.get("realized_sell_fill_count", 0),
                    field=f"{date_wib}:sell_count",
                ),
            }
            existing = conn.execute(
                "SELECT * FROM daily_summary WHERE date_wib=?", (date_wib,)
            ).fetchone()
            if existing is not None:
                for key, value in values.items():
                    if str(existing[key]) != str(value):
                        raise LedgerConflictError(
                            f"BOOTSTRAP_DAILY_CONFLICT:{date_wib}:{key}"
                        )
                continue
            conn.execute(
                """
                INSERT INTO daily_summary(
                    date_wib,gross_realized_profit_usdt,gross_realized_loss_usdt,
                    trading_fees_usdt,net_realized_trading_result_usdt,
                    positive_decisive_count,negative_decisive_count,
                    realized_sell_fill_count,external_deposit_usdt,
                    external_withdrawal_usdt,fiat_cash_out_usdt,
                    summary_updated_at,is_final,source_hash
                ) VALUES (?,?,?,'0',?,?,?,?,'0','0','0',?,1,?)
                """,
                (
                    date_wib,
                    values["gross_realized_profit_usdt"],
                    values["gross_realized_loss_usdt"],
                    values["net_realized_trading_result_usdt"],
                    values["positive_decisive_count"],
                    values["negative_decisive_count"],
                    values["realized_sell_fill_count"],
                    updated_at,
                    source_hash,
                ),
            )
            count += 1
        return count

    def bootstrap_from_v1_evidence(
        self,
        *,
        trade_ledger: Mapping[str, Any],
        cashflow_ledger: Mapping[str, Any],
        performance: Mapping[str, Any] | None = None,
        provenance: Mapping[str, Any] | None = None,
    ) -> BootstrapResult:
        _assert_no_secret_material(trade_ledger, path="trade_ledger")
        _assert_no_secret_material(cashflow_ledger, path="cashflow_ledger")
        if performance is not None:
            _assert_no_secret_material(performance, path="performance")
        if trade_ledger.get("status") != PASS_A32:
            raise BootstrapEvidenceError("A3_2_EVIDENCE_NOT_PASS")
        if cashflow_ledger.get("status") != PASS_A31:
            raise BootstrapEvidenceError("A3_1_EVIDENCE_NOT_PASS")
        if performance is not None and performance.get("status") != PASS_PERFORMANCE_V1:
            raise BootstrapEvidenceError("PERFORMANCE_V1_EVIDENCE_NOT_PASS")
        window = trade_ledger.get("window")
        if not isinstance(window, Mapping):
            raise BootstrapEvidenceError("A3_2_WINDOW_NOT_OBJECT")
        bootstrap_end_ms = _as_nonnegative_int(
            window.get("end_ms"), field="bootstrap_end_ms"
        )
        trade_events = trade_ledger.get("events")
        cashflow_events = cashflow_ledger.get("events")
        if not isinstance(trade_events, list):
            raise BootstrapEvidenceError("A3_2_EVENTS_NOT_LIST")
        if not isinstance(cashflow_events, list):
            raise BootstrapEvidenceError("A3_1_EVENTS_NOT_LIST")

        source_hash = _sha256_json(
            {
                "bootstrap_end_ms": bootstrap_end_ms,
                "trade_events": trade_events,
                "cashflow_events": cashflow_events,
                "performance": performance,
            }
        )
        prior = self.connection.execute(
            "SELECT source_hash FROM bootstrap_runs WHERE bootstrap_end_ms=?",
            (bootstrap_end_ms,),
        ).fetchone()
        if prior is not None:
            if prior["source_hash"] != source_hash:
                raise LedgerConflictError(
                    f"BOOTSTRAP_CUTOFF_CONFLICT:{bootstrap_end_ms}"
                )
            return BootstrapResult(
                "ALREADY_APPLIED",
                bootstrap_end_ms,
                source_hash,
                0,
                0,
                0,
                0,
                0,
            )

        now = _utc_now_iso()
        trade_inserted = 0
        cashflow_inserted = 0
        cursor_seeded = 0
        inventory_seeded = 0
        daily_seeded = 0

        with self.transaction() as conn:
            max_trade_id_by_symbol: dict[str, int] = {}
            max_trade_state_by_symbol: dict[str, tuple[int, int]] = {}
            for event in trade_events:
                if not isinstance(event, Mapping):
                    raise BootstrapEvidenceError("A3_2_EVENT_NOT_OBJECT")
                normalized = _normalize_trade_event(event)
                if normalized["event_time_ms"] > bootstrap_end_ms:
                    raise BootstrapEvidenceError(
                        "A3_2_EVENT_AFTER_BOOTSTRAP_CUTOFF"
                    )
                if self._insert_trade_locked(conn, normalized, ingested_at=now):
                    trade_inserted += 1
                max_trade_id_by_symbol[normalized["symbol"]] = max(
                    max_trade_id_by_symbol.get(normalized["symbol"], -1),
                    normalized["trade_id"],
                )
                prior_state = max_trade_state_by_symbol.get(normalized["symbol"])
                candidate_state = (
                    normalized["trade_id"],
                    normalized["event_time_ms"],
                )
                if prior_state is None or candidate_state[0] > prior_state[0]:
                    max_trade_state_by_symbol[normalized["symbol"]] = candidate_state
            for event in cashflow_events:
                if not isinstance(event, Mapping):
                    raise BootstrapEvidenceError("A3_1_EVENT_NOT_OBJECT")
                normalized = _normalize_cashflow_event(event)
                if (
                    normalized["event_time_ms"] is not None
                    and normalized["event_time_ms"] > bootstrap_end_ms
                ):
                    raise BootstrapEvidenceError(
                        "A3_1_EVENT_AFTER_BOOTSTRAP_CUTOFF"
                    )
                if self._insert_cashflow_locked(conn, normalized, ingested_at=now):
                    cashflow_inserted += 1
            for symbol, max_trade_id in sorted(max_trade_id_by_symbol.items()):
                prior_cursor = conn.execute(
                    "SELECT state_value FROM sync_state "
                    "WHERE namespace='trade_cursor' AND state_key=?",
                    (symbol,),
                ).fetchone()
                next_id = max_trade_id + 1
                if prior_cursor is not None:
                    try:
                        next_id = max(next_id, int(prior_cursor["state_value"]))
                    except ValueError as exc:
                        raise AccountPerformanceV2StoreError(
                            f"INVALID_EXISTING_CURSOR:{symbol}"
                        ) from exc
                self._set_sync_state_locked(
                    conn,
                    "trade_cursor",
                    symbol,
                    str(next_id),
                    updated_at=now,
                    monotonic_int=True,
                )
                self._set_sync_state_locked(
                    conn,
                    "accounting_cursor",
                    symbol,
                    str(max_trade_id),
                    updated_at=now,
                    monotonic_int=True,
                )
                cursor_seeded += 1

            if performance is not None:
                symbol_results = performance.get("symbol_results", [])
                daily_rows = performance.get("daily_trade_series", [])
                if not isinstance(symbol_results, list):
                    raise BootstrapEvidenceError(
                        "PERFORMANCE_SYMBOL_RESULTS_NOT_LIST"
                    )
                if not isinstance(daily_rows, list):
                    raise BootstrapEvidenceError(
                        "PERFORMANCE_DAILY_SERIES_NOT_LIST"
                    )
                inventory_seeded = self._seed_inventory_locked(
                    conn,
                    symbol_results,
                    updated_at=now,
                    max_trade_state_by_symbol=max_trade_state_by_symbol,
                )
                daily_seeded = self._seed_daily_locked(
                    conn,
                    daily_rows,
                    source_hash=source_hash,
                    updated_at=now,
                )

            provenance_payload = {
                "bootstrap_end_ms": bootstrap_end_ms,
                "source_hash": source_hash,
                "provenance": dict(provenance or {}),
            }
            _assert_no_secret_material(provenance_payload, path="provenance")
            conn.execute(
                """
                INSERT INTO bootstrap_runs(
                    bootstrap_end_ms,source_hash,provenance_json,completed_at
                ) VALUES (?,?,?,?)
                """,
                (
                    bootstrap_end_ms,
                    source_hash,
                    _canonical_json(provenance_payload),
                    now,
                ),
            )
            self._set_sync_state_locked(
                conn,
                "bootstrap",
                "bootstrap_end_ms",
                str(bootstrap_end_ms),
                updated_at=now,
                monotonic_int=True,
            )
            self._set_sync_state_locked(
                conn,
                "bootstrap",
                "source_hash",
                source_hash,
                updated_at=now,
            )

        return BootstrapResult(
            "PASS_BOOTSTRAP_APPLIED",
            bootstrap_end_ms,
            source_hash,
            trade_inserted,
            cashflow_inserted,
            cursor_seeded,
            inventory_seeded,
            daily_seeded,
        )

    def insert_stream_event(
        self,
        event: Mapping[str, Any],
    ) -> bool:
        _assert_no_secret_material(event, path="stream_event")
        event_type = str(event.get("e") or "").strip()
        if not event_type:
            raise AccountPerformanceV2StoreError("STREAM_EVENT_TYPE_MISSING")
        event_time_ms = _as_nonnegative_int(
            event.get("E"), field="stream_event_time_ms"
        )
        payload_json = _canonical_json(dict(event))
        dedupe_key = _sha256_json({
            "event_type": event_type,
            "event_time_ms": event_time_ms,
            "payload": dict(event),
        })
        now = _utc_now_iso()
        with self.transaction() as conn:
            prior = conn.execute(
                "SELECT 1 FROM stream_events WHERE dedupe_key=?",
                (dedupe_key,),
            ).fetchone()
            if prior is not None:
                return False
            conn.execute(
                """
                INSERT INTO stream_events(
                    dedupe_key,event_type,event_time_ms,payload_json,ingested_at
                ) VALUES (?,?,?,?,?)
                """,
                (dedupe_key, event_type, event_time_ms, payload_json, now),
            )
        return True

    def counts(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for table in (
            "trade_events",
            "cashflow_events",
            "stream_events",
            "realized_pnl_events",
            "accounting_blocks",
            "inventory_state",
            "daily_summary",
            "nav_snapshots",
            "sync_state",
            "bootstrap_runs",
        ):
            out[table] = int(
                self.connection.execute(
                    f"SELECT COUNT(*) FROM {table}"
                ).fetchone()[0]
            )
        return out
