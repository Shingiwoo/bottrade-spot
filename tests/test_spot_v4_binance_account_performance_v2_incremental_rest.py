from __future__ import annotations

import pytest

from screener_v33.spot_v4.binance_account_cashflow_ledger_v1 import SPOT_TRANSFER_TYPES
from screener_v33.spot_v4.binance_account_performance_v2_incremental_rest import (
    GAP_MAX_TRADE_REQUESTS,
    NORMAL_MAX_TRADE_REQUESTS,
    IncrementalRestError,
    import_sanitized_fiat_provenance,
    parse_fiat_sell_rows,
    run_cashflow_incremental_cycle,
    run_trade_incremental_cycle,
)
from screener_v33.spot_v4.binance_account_performance_v2_store import AccountPerformanceV2Store


def permissions():
    return {
        "ipRestrict": True, "enableReading": True, "enableWithdrawals": False,
        "enableInternalTransfer": False, "enableMargin": False, "enableFutures": False,
        "permitsUniversalTransfer": False, "enableVanillaOptions": False,
        "enableFixApiTrade": False, "enableFixReadOnly": False,
        "enableSpotAndMarginTrading": False, "enablePortfolioMarginTrading": False,
    }


def bootstrap_trade(trade_id=1, symbol="AAAUSDT"):
    return {
        "event_id": f"SPOT_TRADE:{symbol}:{trade_id}",
        "source": "BINANCE_SPOT_MY_TRADES", "symbol": symbol,
        "trade_id": trade_id, "order_id": 100 + trade_id, "side": "BUY",
        "price": "1", "qty": "1", "quote_qty": "1", "commission": "0",
        "commission_asset": "USDT", "event_time_ms": 1000 + trade_id,
        "event_time_wib": "2026-10-04T07:00:00+07:00",
    }


def raw_trade(trade_id, buyer=True):
    return {
        "symbol": "AAAUSDT", "id": trade_id, "orderId": 500 + trade_id,
        "orderListId": -1, "price": "2", "qty": "3", "quoteQty": "6",
        "commission": "0.003", "commissionAsset": "AAA", "time": 2000 + trade_id,
        "isBuyer": buyer, "isMaker": False, "isBestMatch": True,
    }


class FakeTradeClient:
    def __init__(self, pages):
        self.pages = list(pages)
        self.trade_request_count = 0
        self.max_trade_requests = 80
        self.from_ids = []
    def permission_payload(self): return permissions()
    def _request_trade_rows(self, symbol, extra=()):
        if self.trade_request_count >= self.max_trade_requests:
            raise IncrementalRestError("FAKE_BUDGET_EXCEEDED")
        self.trade_request_count += 1
        self.from_ids.append((symbol, int(dict(extra)["fromId"])))
        return self.pages.pop(0) if self.pages else []


def seeded_store(path):
    store = AccountPerformanceV2Store(path)
    store.persist_trade_and_cursor(bootstrap_trade(1), next_from_id=2)
    return store


def test_new_fill_appended_once_and_cursor_advances(tmp_path):
    with seeded_store(tmp_path/"a.sqlite3") as store:
        c=FakeTradeClient([[raw_trade(2)]])
        out=run_trade_incremental_cycle(store, client=c)
        assert out["rows_inserted"] == 1
        assert c.from_ids == [("AAAUSDT",2)]
        assert store.get_sync_state("trade_cursor","AAAUSDT") == "3"


def test_second_no_change_uses_current_cursor_zero_rows(tmp_path):
    with seeded_store(tmp_path/"a.sqlite3") as store:
        run_trade_incremental_cycle(store, client=FakeTradeClient([[raw_trade(2)]]))
        c=FakeTradeClient([[]])
        out=run_trade_incremental_cycle(store, client=c)
        assert c.from_ids == [("AAAUSDT",3)]
        assert out["rows_received"] == 0 and out["rows_inserted"] == 0
        assert out["historical_replay"] is False


def test_duplicate_page_zero_duplicate_economics(tmp_path):
    with seeded_store(tmp_path/"a.sqlite3") as store:
        run_trade_incremental_cycle(store, client=FakeTradeClient([[raw_trade(2)]]))
        store.connection.execute("UPDATE sync_state SET state_value='2' WHERE namespace='trade_cursor' AND state_key='AAAUSDT'")
        out=run_trade_incremental_cycle(store, client=FakeTradeClient([[raw_trade(2)]]))
        assert out["rows_inserted"] == 0
        assert store.counts()["trade_events"] == 2
        assert store.get_sync_state("trade_cursor","AAAUSDT") == "3"


def test_restart_resumes_from_committed_cursor(tmp_path):
    db=tmp_path/"a.sqlite3"
    with seeded_store(db) as store:
        run_trade_incremental_cycle(store, client=FakeTradeClient([[raw_trade(2)]]))
    with AccountPerformanceV2Store(db) as store:
        c=FakeTradeClient([[raw_trade(3,False)]])
        run_trade_incremental_cycle(store, client=c)
        assert c.from_ids == [("AAAUSDT",3)]
        assert store.get_sync_state("trade_cursor","AAAUSDT") == "4"


def test_unseeded_symbol_fails_closed(tmp_path):
    with seeded_store(tmp_path/"a.sqlite3") as store:
        c=FakeTradeClient([[]])
        with pytest.raises(IncrementalRestError, match="UNSEEDED_TRADE_CURSOR"):
            run_trade_incremental_cycle(store, client=c, symbols=["NEWUSDT"])
        assert c.trade_request_count == 0


def test_normal_and_gap_budgets_hard_capped(tmp_path):
    with AccountPerformanceV2Store(tmp_path/"a.sqlite3") as store:
        for i in range(25):
            s=f"A{i}USDT"
            store.persist_trade_and_cursor(bootstrap_trade(i+1,s), next_from_id=i+2)
        n=FakeTradeClient([[]]*25)
        out=run_trade_incremental_cycle(store, client=n)
        assert out["requests_used"] == NORMAL_MAX_TRADE_REQUESTS
        g=FakeTradeClient([[]]*25)
        out2=run_trade_incremental_cycle(store, client=g, mode="GAP_RECOVERY")
        assert out2["requests_used"] == GAP_MAX_TRADE_REQUESTS


class FakeCashflowClient:
    def __init__(self, fail=False):
        self.fail=fail; self.windows=[]
    def permission_payload(self): return permissions()
    def deposit_rows(self,s,e):
        self.windows.append(("deposit",s,e))
        return [{"id":"d1","coin":"USDT","amount":"10","status":1,"insertTime":1_095_000,"completeTime":1_095_001,"walletType":0}]
    def withdrawal_rows(self,s,e):
        self.windows.append(("withdraw",s,e)); return []
    def fiat_sell_rows(self,s,e):
        self.windows.append(("fiat",s,e)); return []
    def transfer_rows(self,t,s,e):
        self.windows.append((t,s,e))
        if self.fail and t == SPOT_TRANSFER_TYPES[2]:
            raise IncrementalRestError("INJECTED_TRANSFER_FAILURE")
        return []


def seed_bootstrap(store,v):
    with store.transaction() as conn:
        store._set_sync_state_locked(conn,"bootstrap","bootstrap_end_ms",str(v),updated_at="2026-10-04T00:00:00Z",monotonic_int=True)


def test_cashflow_overlap_dedup_checkpoint(tmp_path):
    with AccountPerformanceV2Store(tmp_path/"a.sqlite3") as store:
        seed_bootstrap(store,1_000_000)
        c1=FakeCashflowClient()
        a=run_cashflow_incremental_cycle(store,client=c1,end_ms=1_100_000,overlap_ms=10_000)
        assert a["rows_inserted"] == 1
        c2=FakeCashflowClient()
        b=run_cashflow_incremental_cycle(store,client=c2,end_ms=1_200_000,overlap_ms=10_000)
        assert b["rows_inserted"] == 0
        assert store.counts()["cashflow_events"] == 1
        assert store.get_sync_state("cashflow","last_end_ms") == "1200000"


def test_cashflow_failure_no_checkpoint_or_partial_write(tmp_path):
    with AccountPerformanceV2Store(tmp_path/"a.sqlite3") as store:
        seed_bootstrap(store,1_000_000)
        with pytest.raises(IncrementalRestError, match="INJECTED_TRANSFER_FAILURE"):
            run_cashflow_incremental_cycle(store,client=FakeCashflowClient(True),end_ms=1_100_000)
        assert store.get_sync_state("cashflow","last_end_ms") is None
        assert store.counts()["cashflow_events"] == 0


def test_fiat_sell_rows_parse_success_and_hash_identity():
    rows=[{
        "orderNo":"abc123","status":"Completed",
        "createTime":1791046800000,
        "obtainAmount":"20.29150544","cryptoCurrency":"USDT",
        "sourceAmount":"300000","fiatCurrency":"IDR",
        "totalFee":"1000","price":"14784.2",
    }]
    out=parse_fiat_sell_rows(rows)
    assert len(out)==1
    e=out[0]
    assert e["event_type"]=="FIAT_SELL"
    assert e["asset"]=="USDT"
    assert e["amount"]=="20.29150544"
    assert e["effective_for_external_flow"] is True
    assert e["event_time_ms"]==1791046800000
    assert e["event_id"].startswith("FIAT_SELL:")
    assert "abc123" not in e["event_id"]


def test_fiat_sell_rows_accept_sanitized_order_hash_and_excludes_failed():
    h="a"*64
    out=parse_fiat_sell_rows([{
        "order_hash":h,"status":"FAILED",
        "createTime":1791046800000,
        "obtainAmount":"1","cryptoCurrency":"USDT",
        "sourceAmount":"1","fiatCurrency":"IDR","totalFee":"0","price":"1",
    }])
    assert out[0]["event_id"]=="FIAT_SELL:"+h
    assert out[0]["effective_for_external_flow"] is False


def test_import_sanitized_fiat_provenance_idempotent(tmp_path):
    payload={
        "weekly_usdt":"57.29150544",
        "monthly_usdt":"20.29150544",
        "by_wib_date":{"2026-09-29":"37.0","2026-10-02":"20.29150544"},
        "rows":[
            {"order_hash":"1"*64,"status":"COMPLETED","createTime":1790697600000,
             "obtainAmount":"37.0","cryptoCurrency":"USDT","sourceAmount":"1",
             "fiatCurrency":"IDR","totalFee":"0","price":"1"},
            {"order_hash":"2"*64,"status":"SUCCESSFUL","createTime":1790956800000,
             "obtainAmount":"20.29150544","cryptoCurrency":"USDT","sourceAmount":"1",
             "fiatCurrency":"IDR","totalFee":"0","price":"1"},
        ],
    }
    with AccountPerformanceV2Store(tmp_path/"a.sqlite3") as store:
        a=import_sanitized_fiat_provenance(store,payload)
        b=import_sanitized_fiat_provenance(store,payload)
        assert a["rows_inserted"]==2
        assert b["rows_inserted"]==0
        rows=store.connection.execute(
            "SELECT event_type,asset,amount FROM cashflow_events ORDER BY event_time_ms"
        ).fetchall()
        assert [(r["event_type"],r["asset"],r["amount"]) for r in rows]==[
            ("FIAT_SELL","USDT","37"),
            ("FIAT_SELL","USDT","20.29150544"),
        ]
