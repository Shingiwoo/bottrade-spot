from __future__ import annotations

import os
from pathlib import Path
import sqlite3

import pytest

from screener_v33.spot_v4.binance_account_performance_v2_store import (
    AccountPerformanceV2Store,
    AccountPerformanceV2StoreError,
    LedgerConflictError,
    SCHEMA_VERSION,
    SQLITE_USER_VERSION,
    SchemaVersionError,
)


def trade(trade_id: int = 1, *, ms: int = 1000, quote: str = "10"):
    return {
        "event_id": f"SPOT_TRADE:AAAUSDT:{trade_id}",
        "source": "BINANCE_SPOT_MY_TRADES",
        "symbol": "AAAUSDT",
        "trade_id": trade_id,
        "order_id": 1000 + trade_id,
        "side": "BUY",
        "price": "1",
        "qty": "10",
        "quote_qty": quote,
        "commission": "0",
        "commission_asset": "USDT",
        "event_time_ms": ms,
        "event_time_wib": "2026-10-04T07:00:00+07:00",
    }


def cashflow():
    return {
        "event_id": "DEPOSIT:d1",
        "event_type": "DEPOSIT",
        "source": "BINANCE_DEPOSIT_HISTORY",
        "asset": "USDT",
        "amount": "20",
        "fee_amount": "0",
        "event_time_ms": 900,
        "event_time_wib": "2026-10-04T06:59:59+07:00",
    }


def a32():
    return {
        "status": "PASS_A3_2_ACCOUNT_TRADE_FILL_LEDGER",
        "window": {"start_ms": 0, "end_ms": 5000},
        "events": [trade()],
    }


def a31():
    return {
        "status": "PASS_A3_1_CASHFLOW_LEDGER",
        "events": [cashflow()],
    }


def performance():
    return {
        "status": "PASS_ACCOUNT_PERFORMANCE_V1",
        "symbol_results": [
            {
                "symbol": "AAAUSDT",
                "accounting_status": "PASS",
                "ending_quantity_from_trade_history": "10",
                "ending_carrying_cost_usdt": "10",
            }
        ],
        "daily_trade_series": [
            {
                "date_wib": "2026-10-03",
                "gross_realized_profit_usdt": "3",
                "gross_realized_loss_usdt": "-1",
                "net_realized_trading_result_usdt": "2",
                "positive_realized_sell_fill_count": 2,
                "negative_realized_sell_fill_count": 1,
                "realized_sell_fill_count": 3,
            }
        ],
    }


def test_fresh_create_schema_permissions_and_safety(tmp_path: Path):
    db = tmp_path / "private" / "account.sqlite3"
    with AccountPerformanceV2Store(db) as store:
        snap = store.schema_snapshot()
        assert snap["schema_version"] == SCHEMA_VERSION
        assert snap["sqlite_user_version"] == SQLITE_USER_VERSION
        assert snap["journal_mode"] == "WAL"
        assert snap["foreign_keys"] == 1
        assert {
            "trade_events",
            "cashflow_events",
            "inventory_state",
            "daily_summary",
            "nav_snapshots",
            "sync_state",
            "bootstrap_runs",
        }.issubset(set(snap["tables"]))
        assert snap["decision_authority"] == "NONE"
        assert snap["order_create"] == "FORBIDDEN"
    assert os.stat(db).st_mode & 0o777 == 0o600
    assert os.stat(db.parent).st_mode & 0o777 == 0o700


def test_migration_is_idempotent(tmp_path: Path):
    db = tmp_path / "a.sqlite3"
    with AccountPerformanceV2Store(db):
        pass
    with AccountPerformanceV2Store(db) as store:
        assert store.schema_snapshot()["sqlite_user_version"] == SQLITE_USER_VERSION
        assert (
            store.connection.execute(
                "SELECT COUNT(*) FROM schema_migrations WHERE version=1"
            ).fetchone()[0]
            == 1
        )


def test_schema_too_new_fails_closed(tmp_path: Path):
    db = tmp_path / "future.sqlite3"
    conn = sqlite3.connect(db)
    conn.execute("PRAGMA user_version = 99")
    conn.close()
    with pytest.raises(SchemaVersionError, match="SQLITE_SCHEMA_TOO_NEW"):
        AccountPerformanceV2Store(db)


def test_duplicate_trade_exact_is_idempotent_and_conflict_fails(tmp_path: Path):
    with AccountPerformanceV2Store(tmp_path / "a.sqlite3") as store:
        assert store.insert_trade_event(trade()) is True
        assert store.insert_trade_event(trade()) is False
        changed = trade()
        changed["quote_qty"] = "11"
        with pytest.raises(LedgerConflictError, match="TRADE_ID_CONFLICT"):
            store.insert_trade_event(changed)
        assert store.counts()["trade_events"] == 1


def test_trade_and_cursor_are_one_transaction_on_crash(tmp_path: Path):
    db = tmp_path / "a.sqlite3"
    with AccountPerformanceV2Store(db) as store:
        with pytest.raises(
            AccountPerformanceV2StoreError,
            match="TEST_INJECTED_BEFORE_CURSOR",
        ):
            store.persist_trade_and_cursor(
                trade(),
                next_from_id=2,
                fail_before_cursor_for_test=True,
            )
        assert store.counts()["trade_events"] == 0
        assert store.get_sync_state("trade_cursor", "AAAUSDT") is None
    with AccountPerformanceV2Store(db) as reopened:
        assert reopened.counts()["trade_events"] == 0
        assert reopened.get_sync_state("trade_cursor", "AAAUSDT") is None


def test_trade_and_cursor_success_and_no_regression(tmp_path: Path):
    with AccountPerformanceV2Store(tmp_path / "a.sqlite3") as store:
        assert store.persist_trade_and_cursor(trade(), next_from_id=2) is True
        assert store.get_sync_state("trade_cursor", "AAAUSDT") == "2"
        later = trade(2, ms=2000, quote="11")
        assert store.persist_trade_and_cursor(later, next_from_id=3) is True
        assert store.get_sync_state("trade_cursor", "AAAUSDT") == "3"


def test_bootstrap_is_idempotent_and_seeds_state(tmp_path: Path):
    with AccountPerformanceV2Store(tmp_path / "a.sqlite3") as store:
        first = store.bootstrap_from_v1_evidence(
            trade_ledger=a32(),
            cashflow_ledger=a31(),
            performance=performance(),
            provenance={"source_sha": "abc123"},
        )
        assert first.status == "PASS_BOOTSTRAP_APPLIED"
        assert first.trade_inserted == 1
        assert first.cashflow_inserted == 1
        assert first.cursor_seeded == 1
        assert first.inventory_seeded == 1
        assert first.daily_seeded == 1
        assert store.get_sync_state("trade_cursor", "AAAUSDT") == "2"
        counts = store.counts()

        second = store.bootstrap_from_v1_evidence(
            trade_ledger=a32(),
            cashflow_ledger=a31(),
            performance=performance(),
            provenance={"source_sha": "different-provenance-is-not-source-evidence"},
        )
        assert second.status == "ALREADY_APPLIED"
        assert store.counts() == counts


def test_bootstrap_does_not_regress_existing_forward_cursor(tmp_path: Path):
    with AccountPerformanceV2Store(tmp_path / "a.sqlite3") as store:
        store.persist_trade_and_cursor(trade(10, ms=6000), next_from_id=11)
        result = store.bootstrap_from_v1_evidence(
            trade_ledger=a32(),
            cashflow_ledger=a31(),
        )
        assert result.status == "PASS_BOOTSTRAP_APPLIED"
        assert store.get_sync_state("trade_cursor", "AAAUSDT") == "11"
        assert store.counts()["trade_events"] == 2


def test_secret_like_field_is_rejected_and_not_written(tmp_path: Path):
    db = tmp_path / "a.sqlite3"
    bad = trade()
    bad["api_key"] = "DO_NOT_STORE"
    with AccountPerformanceV2Store(db) as store:
        with pytest.raises(
            AccountPerformanceV2StoreError,
            match="SECRET_LIKE_FIELD_FORBIDDEN",
        ):
            store.insert_trade_event(bad)
    raw = db.read_bytes()
    assert b"DO_NOT_STORE" not in raw


def test_bootstrap_cutoff_conflict_fails_closed(tmp_path: Path):
    with AccountPerformanceV2Store(tmp_path / "a.sqlite3") as store:
        store.bootstrap_from_v1_evidence(
            trade_ledger=a32(),
            cashflow_ledger=a31(),
        )
        changed = a32()
        changed["events"][0]["quote_qty"] = "999"
        with pytest.raises(LedgerConflictError, match="BOOTSTRAP_CUTOFF_CONFLICT"):
            store.bootstrap_from_v1_evidence(
                trade_ledger=changed,
                cashflow_ledger=a31(),
            )
