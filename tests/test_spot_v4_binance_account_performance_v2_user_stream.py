from __future__ import annotations

import hashlib
import hmac
from pathlib import Path
import sqlite3
from urllib.parse import urlencode

import pytest

from screener_v33.spot_v4.binance_account_intelligence_security_v1 import AccountIntelligenceCredentials
from screener_v33.spot_v4.binance_account_performance_v2_store import (
    AccountPerformanceV2Store,
    SCHEMA_VERSION,
    SQLITE_USER_VERSION,
)
from screener_v33.spot_v4.binance_account_performance_v2_user_stream import (
    build_signed_subscription_request,
    mark_stream_disconnected,
    process_stream_event,
    run_gap_recovery_once,
)


def permissions():
    return {
        "ipRestrict": True, "enableReading": True, "enableWithdrawals": False,
        "enableInternalTransfer": False, "enableMargin": False, "enableFutures": False,
        "permitsUniversalTransfer": False, "enableVanillaOptions": False,
        "enableFixApiTrade": False, "enableFixReadOnly": False,
        "enableSpotAndMarginTrading": False, "enablePortfolioMarginTrading": False,
    }


def seed_trade(store, symbol, trade_id):
    store.persist_trade_and_cursor({
        "event_id": f"SPOT_TRADE:{symbol}:{trade_id}",
        "source": "BINANCE_SPOT_MY_TRADES",
        "symbol": symbol,
        "trade_id": trade_id,
        "order_id": 1000 + trade_id,
        "side": "BUY",
        "price": "1",
        "qty": "1",
        "quote_qty": "1",
        "commission": "0",
        "commission_asset": "USDT",
        "event_time_ms": 1000 + trade_id,
        "event_time_wib": None,
    }, next_from_id=trade_id + 1)


def test_signed_subscription_request_hmac_and_secret_not_exposed():
    creds = AccountIntelligenceCredentials("api-key", "super-secret")
    request = build_signed_subscription_request(
        creds, timestamp_ms=1234567890, request_id="x"
    )
    assert request["method"] == "userDataStream.subscribe.signature"
    assert request["params"]["apiKey"] == "api-key"
    payload = urlencode(sorted({
        "apiKey": "api-key",
        "recvWindow": 5000,
        "timestamp": 1234567890,
    }.items()))
    expected = hmac.new(
        b"super-secret", payload.encode(), hashlib.sha256
    ).hexdigest()
    assert request["params"]["signature"] == expected
    assert "super-secret" not in str(request)


def test_current_schema_has_stream_events(tmp_path: Path):
    with AccountPerformanceV2Store(tmp_path/"a.sqlite3") as store:
        snap = store.schema_snapshot()
        assert snap["schema_version"] == SCHEMA_VERSION
        assert snap["sqlite_user_version"] == SQLITE_USER_VERSION
        assert "stream_events" in snap["tables"]


def test_legacy_user_version_one_migrates_to_current(tmp_path: Path):
    db = tmp_path/"a.sqlite3"
    with AccountPerformanceV2Store(db) as store:
        store.connection.execute("DROP TABLE stream_events")
        store.connection.execute("DELETE FROM schema_migrations WHERE version=2")
        store.connection.execute("UPDATE meta SET value='2.0.0' WHERE key='schema_version'")
        store.connection.execute("PRAGMA user_version=1")
    with AccountPerformanceV2Store(db) as store:
        assert store.schema_snapshot()["sqlite_user_version"] == SQLITE_USER_VERSION
        assert "stream_events" in store.schema_snapshot()["tables"]


def execution_report(symbol="MANUALUSDT", trade_id=77):
    return {
        "e": "executionReport", "E": 2000, "T": 1999,
        "s": symbol, "S": "BUY", "x": "TRADE",
        "i": 9001, "t": trade_id, "L": "2", "l": "3", "Y": "6",
        "n": "0.003", "N": "MANUAL",
    }


def test_execution_report_persists_fill_once_and_captures_unknown_symbol(tmp_path: Path):
    with AccountPerformanceV2Store(tmp_path/"a.sqlite3") as store:
        first = process_stream_event(store, execution_report())
        second = process_stream_event(store, execution_report())
        assert first["trade_inserted"] is True
        assert second["trade_inserted"] is False
        assert store.get_sync_state("trade_cursor", "MANUALUSDT") == "78"
        assert store.counts()["trade_events"] == 1
        assert store.counts()["stream_events"] == 1


def test_account_event_evidence_is_deduped(tmp_path: Path):
    event = {
        "e": "outboundAccountPosition", "E": 3000, "u": 2999,
        "B": [{"a":"USDT","f":"10","l":"0"}],
    }
    with AccountPerformanceV2Store(tmp_path/"a.sqlite3") as store:
        a = process_stream_event(store, event)
        b = process_stream_event(store, event)
        assert a["evidence_inserted"] is True
        assert b["evidence_inserted"] is False
        assert store.counts()["stream_events"] == 1


def test_stream_termination_marks_gap_recovery(tmp_path: Path):
    with AccountPerformanceV2Store(tmp_path/"a.sqlite3") as store:
        seed_trade(store, "AAAUSDT", 10)
        out = process_stream_event(
            store, {"e":"eventStreamTerminated","E":4000}
        )
        assert out["status"] == "STREAM_TERMINATED"
        assert store.get_sync_state("stream","recovery_required") == "1"
        assert "AAAUSDT" in store.get_sync_state("stream","gap_symbols_json")


class FakeTrade:
    def __init__(self):
        self.trade_request_count=0
        self.max_trade_requests=80
        self.calls=[]
    def permission_payload(self): return permissions()
    def _request_trade_rows(self,symbol,extra=()):
        self.trade_request_count += 1
        self.calls.append((symbol,int(dict(extra)["fromId"])))
        return []


class FakeCash:
    def permission_payload(self): return permissions()
    def deposit_rows(self,s,e): return []
    def withdrawal_rows(self,s,e): return []
    def fiat_sell_rows(self,s,e): return []
    def transfer_rows(self,t,s,e): return []


def test_gap_recovery_batches_all_seeded_symbols_then_clears(tmp_path: Path):
    with AccountPerformanceV2Store(tmp_path/"a.sqlite3") as store:
        for i in range(25):
            seed_trade(store, f"A{i}USDT", 100+i)
        with store.transaction() as conn:
            store._set_sync_state_locked(
                conn,"bootstrap","bootstrap_end_ms","1000000",
                updated_at="2026-10-04T00:00:00Z",monotonic_int=True
            )
        mark_stream_disconnected(store,reason="TEST",at_ms=1_000_001)
        trade = FakeTrade()
        first = run_gap_recovery_once(
            store,trade_client=trade,cashflow_client=FakeCash(),
            cashflow_end_ms=1_000_100
        )
        assert first["status"] == "PASS_GAP_RECOVERY_CONTINUE"
        assert first["remaining_symbols"] == 5
        second = run_gap_recovery_once(
            store,trade_client=trade,cashflow_client=FakeCash(),
            cashflow_end_ms=1_000_200
        )
        assert second["status"] == "PASS_GAP_RECOVERY_COMPLETE"
        assert second["remaining_symbols"] == 0
        assert store.get_sync_state("stream","recovery_required") == "0"
        assert len(trade.calls) == 25
