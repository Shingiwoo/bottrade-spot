from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from screener_v33.spot_v4.binance_account_performance_v1 import _realized_events
from screener_v33.spot_v4.binance_account_performance_v2_accounting import (
    process_symbol_accounting,
    reconcile_accounting_state,
)
from screener_v33.spot_v4.binance_account_performance_v2_store import (
    AccountPerformanceV2Store,
    SCHEMA_VERSION,
    SQLITE_USER_VERSION,
)

def event(tid, side, qty, quote, *, fee="0", fee_asset="USDT", ms=1000):
    return {
        "event_id":f"SPOT_TRADE:AAAUSDT:{tid}",
        "source":"BINANCE_SPOT_MY_TRADES",
        "symbol":"AAAUSDT","base_asset":"AAA","quote_asset":"USDT",
        "trade_id":tid,"order_id":100+tid,"side":side,
        "price":str(Decimal(quote)/Decimal(qty)),
        "qty":str(qty),"quote_qty":str(quote),
        "commission":str(fee),"commission_asset":fee_asset,
        "event_time_ms":ms,"event_time_wib":None,
    }

def insert(store,*rows):
    for row in rows:
        store.insert_trade_event(row)

def last_realized(store):
    row=store.connection.execute(
        "SELECT * FROM realized_pnl_events ORDER BY trade_id DESC LIMIT 1"
    ).fetchone()
    return dict(row) if row else None

def test_schema_v22_has_accounting_tables(tmp_path: Path):
    with AccountPerformanceV2Store(tmp_path/"a.sqlite3") as s:
        snap=s.schema_snapshot()
        assert snap["schema_version"]==SCHEMA_VERSION=="2.2.0"
        assert snap["sqlite_user_version"]==SQLITE_USER_VERSION==3
        assert {"realized_pnl_events","accounting_blocks"}.issubset(snap["tables"])

def test_prior_day_buy_current_day_sell_persists_wac(tmp_path: Path):
    db=tmp_path/"a.sqlite3"
    with AccountPerformanceV2Store(db) as s:
        insert(s,event(1,"BUY","10","100",ms=1000),event(2,"SELL","4","48",ms=86401000))
        first=process_symbol_accounting(s,"AAAUSDT")
        assert first["status"]=="PASS"
        assert first["ending_quantity"]=="6"
        assert first["ending_carrying_cost_usdt"]=="60"
        assert last_realized(s)["realized_pnl_usdt"]=="8"
    with AccountPerformanceV2Store(db) as s:
        second=process_symbol_accounting(s,"AAAUSDT")
        assert second["applied_count"]==0
        assert s.connection.execute("SELECT COUNT(*) FROM realized_pnl_events").fetchone()[0]==1

def test_partial_sells_preserve_wac(tmp_path: Path):
    with AccountPerformanceV2Store(tmp_path/"a.sqlite3") as s:
        insert(s,event(1,"BUY","10","100"),event(2,"BUY","10","200",ms=2000),
               event(3,"SELL","5","100",ms=3000),event(4,"SELL","5","50",ms=4000))
        out=process_symbol_accounting(s,"AAAUSDT")
        rows=s.connection.execute(
            "SELECT realized_pnl_usdt,cost_basis_usdt FROM realized_pnl_events ORDER BY trade_id"
        ).fetchall()
        assert [r["cost_basis_usdt"] for r in rows]==["75","75"]
        assert [r["realized_pnl_usdt"] for r in rows]==["25","-25"]
        assert out["ending_quantity"]=="10"
        assert out["ending_carrying_cost_usdt"]=="150"

def test_base_and_quote_fees_match_v1_semantics(tmp_path: Path):
    rows=[
        event(1,"BUY","10","100",fee="1",fee_asset="AAA",ms=1000),
        event(2,"SELL","4","52",fee="2",fee_asset="USDT",ms=2000),
    ]
    v1_realized,v1_state=_realized_events("AAAUSDT",rows)
    with AccountPerformanceV2Store(tmp_path/"a.sqlite3") as s:
        insert(s,*rows)
        out=process_symbol_accounting(s,"AAAUSDT")
        r=last_realized(s)
        assert r["realized_pnl_usdt"]==v1_realized[0]["realized_pnl_usdt"]
        assert r["cost_basis_usdt"]==v1_realized[0]["cost_basis_usdt"]
        assert out["ending_quantity"]==v1_state["ending_quantity_from_trade_history"]
        assert out["ending_carrying_cost_usdt"]==v1_state["ending_carrying_cost_usdt"]

def test_quote_buy_and_base_sell_fees_match_v1(tmp_path: Path):
    rows=[
        event(1,"BUY","10","100",fee="1",fee_asset="USDT",ms=1000),
        event(2,"SELL","4","52",fee="0.5",fee_asset="AAA",ms=2000),
    ]
    v1_realized,v1_state=_realized_events("AAAUSDT",rows)
    with AccountPerformanceV2Store(tmp_path/"a.sqlite3") as s:
        insert(s,*rows)
        out=process_symbol_accounting(s,"AAAUSDT")
        r=last_realized(s)
        assert r["realized_pnl_usdt"]==v1_realized[0]["realized_pnl_usdt"]
        assert out["ending_quantity"]==v1_state["ending_quantity_from_trade_history"]
        assert out["ending_carrying_cost_usdt"]==v1_state["ending_carrying_cost_usdt"]

def test_third_asset_fee_fails_closed(tmp_path: Path):
    with AccountPerformanceV2Store(tmp_path/"a.sqlite3") as s:
        insert(s,event(1,"BUY","10","100",fee="0.01",fee_asset="BNB"))
        out=process_symbol_accounting(s,"AAAUSDT")
        assert out["status"]=="BLOCKED"
        assert out["blocker"]=="THIRD_ASSET_FEE_REQUIRES_HISTORICAL_VALUATION"
        assert s.connection.execute("SELECT COUNT(*) FROM inventory_state").fetchone()[0]==0
        assert s.connection.execute("SELECT COUNT(*) FROM accounting_blocks").fetchone()[0]==1

def test_cashflow_separate_from_trading_pnl(tmp_path: Path):
    with AccountPerformanceV2Store(tmp_path/"a.sqlite3") as s:
        s.insert_cashflow_event({
            "event_id":"DEPOSIT:d1","event_type":"DEPOSIT",
            "source":"BINANCE_DEPOSIT_HISTORY","asset":"USDT",
            "amount":"1000","fee_amount":"0","event_time_ms":900,
        })
        insert(s,event(1,"BUY","10","100"),event(2,"SELL","10","110",ms=2000))
        out=process_symbol_accounting(s,"AAAUSDT")
        rec=reconcile_accounting_state(s)
        assert out["realized_net_usdt"]=="10"
        assert rec["cashflow_event_count"]==1
        assert rec["cashflow_economic_treatment"]=="SEPARATE_FROM_TRADING_PNL"

def test_bootstrap_seed_marks_last_applied_trade(tmp_path: Path):
    trade={
        "status":"PASS_A3_2_ACCOUNT_TRADE_FILL_LEDGER",
        "window":{"start_ms":0,"end_ms":5000},
        "events":[event(10,"BUY","10","100",ms=4000)],
    }
    cash={"status":"PASS_A3_1_CASHFLOW_LEDGER","events":[]}
    perf={
        "status":"PASS_ACCOUNT_PERFORMANCE_V1",
        "symbol_results":[{
            "symbol":"AAAUSDT","accounting_status":"PASS",
            "ending_quantity_from_trade_history":"10",
            "ending_carrying_cost_usdt":"100",
        }],
        "daily_trade_series":[],
    }
    with AccountPerformanceV2Store(tmp_path/"a.sqlite3") as s:
        s.bootstrap_from_v1_evidence(trade_ledger=trade,cashflow_ledger=cash,performance=perf)
        inv=s.connection.execute("SELECT * FROM inventory_state WHERE symbol='AAAUSDT'").fetchone()
        assert inv["last_applied_trade_id"]==10
        assert process_symbol_accounting(s,"AAAUSDT")["applied_count"]==0
        s.insert_trade_event(event(11,"SELL","5","60",ms=6000))
        assert process_symbol_accounting(s,"AAAUSDT")["realized_net_usdt"]=="10"
