from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from screener_v33.spot_v4.binance_account_performance_v2_daily import refresh_daily_summary
from screener_v33.spot_v4.binance_account_performance_v2_store import AccountPerformanceV2Store


def trade(store, symbol, tid, side, price, qty, ms, fee="0", fee_asset="USDT"):
    quote = Decimal(str(price)) * Decimal(str(qty))
    store.insert_trade_event({
        "source":"BINANCE_SPOT_MY_TRADES","symbol":symbol,"trade_id":tid,
        "order_id":1000+tid,"side":side,"price":str(price),"qty":str(qty),
        "quote_qty":str(quote),"commission":str(fee),"commission_asset":fee_asset,
        "event_time_ms":ms,"event_time_wib":None,
    })


def realized(store, symbol, tid, pnl, ms):
    with store.transaction() as conn:
        conn.execute(
            """INSERT INTO realized_pnl_events(
                symbol,trade_id,event_time_ms,proceeds_usdt,cost_basis_usdt,
                realized_pnl_usdt,fee_asset,fee_amount,method,created_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (symbol,tid,ms,"0","0",str(pnl),"USDT","0","TEST","2026-10-04T00:00:00Z"),
        )


def test_wib_boundary_and_rollover(tmp_path: Path):
    with AccountPerformanceV2Store(tmp_path/"a.sqlite3") as s:
        realized(s,"AAAUSDT",1,"5",1791046799999)   # 2026-10-03 23:59:59.999 WIB
        realized(s,"AAAUSDT",2,"7",1791046800000)   # 2026-10-04 00:00:00 WIB
        out=refresh_daily_summary(s,as_of_ms=1791046801000)
        rows={r["date_wib"]:r for r in out["rows"]}
        assert rows["2026-10-03"]["net_realized_trading_result_usdt"]=="5"
        assert rows["2026-10-03"]["status"]=="FINAL"
        assert rows["2026-10-04"]["net_realized_trading_result_usdt"]=="7"
        assert rows["2026-10-04"]["status"]=="PROVISIONAL"


def test_midnight_does_not_reset_cursors_or_inventory(tmp_path: Path):
    with AccountPerformanceV2Store(tmp_path/"a.sqlite3") as s:
        trade(s,"AAAUSDT",10,"BUY","1","10",1791046700000)
        s.persist_trade_and_cursor({
            "source":"BINANCE_SPOT_MY_TRADES","symbol":"BBBUSDT","trade_id":20,
            "order_id":20,"side":"BUY","price":"1","qty":"1","quote_qty":"1",
            "commission":"0","commission_asset":"USDT","event_time_ms":1791046700000,
            "event_time_wib":None,
        },next_from_id=21)
        with s.transaction() as conn:
            conn.execute(
                """INSERT INTO inventory_state(
                    symbol,quantity,carrying_cost_usdt,average_cost_usdt,
                    last_applied_trade_id,last_applied_event_time_ms,updated_at
                ) VALUES ('AAAUSDT','10','10','1',10,1791046700000,'x')"""
            )
            s._set_sync_state_locked(conn,"accounting_cursor","AAAUSDT","10",updated_at="x",monotonic_int=True)
        before_trade=s.get_sync_state("trade_cursor","BBBUSDT")
        before_acct=s.get_sync_state("accounting_cursor","AAAUSDT")
        before_inv=dict(s.connection.execute("SELECT * FROM inventory_state WHERE symbol='AAAUSDT'").fetchone())
        refresh_daily_summary(s,as_of_ms=1791046801000)
        assert s.get_sync_state("trade_cursor","BBBUSDT")==before_trade
        assert s.get_sync_state("accounting_cursor","AAAUSDT")==before_acct
        after_inv=dict(s.connection.execute("SELECT * FROM inventory_state WHERE symbol='AAAUSDT'").fetchone())
        assert after_inv==before_inv


def test_deposit_withdraw_and_internal_transfer_separate_from_trading(tmp_path: Path):
    with AccountPerformanceV2Store(tmp_path/"a.sqlite3") as s:
        realized(s,"AAAUSDT",1,"10",1791046800500)
        for e in [
            {"event_id":"DEPOSIT:d","event_type":"DEPOSIT","source":"BINANCE_DEPOSIT_HISTORY",
             "asset":"USDT","amount":"100","fee_amount":"0","event_time_ms":1791046800600,
             "effective_for_external_flow":True},
            {"event_id":"WITHDRAWAL:w","event_type":"WITHDRAWAL","source":"BINANCE_WITHDRAW_HISTORY",
             "asset":"USDT","amount":"20","fee_amount":"1","event_time_ms":1791046800700,
             "effective_for_external_flow":True},
            {"event_id":"INTERNAL_TRANSFER:t","event_type":"INTERNAL_TRANSFER","source":"BINANCE_TRANSFER",
             "asset":"USDT","amount":"50","fee_amount":"0","event_time_ms":1791046800800,
             "effective_for_external_flow":False},
        ]:
            s.insert_cashflow_event(e)
        row=refresh_daily_summary(s,as_of_ms=1791046801000)["rows"][-1]
        assert row["net_realized_trading_result_usdt"]=="10"
        assert row["external_deposit_usdt"]=="100"
        assert row["external_withdrawal_usdt"]=="21"
        assert row["fiat_cash_out_usdt"]=="0"


def test_fee_primitive_base_and_quote(tmp_path: Path):
    with AccountPerformanceV2Store(tmp_path/"a.sqlite3") as s:
        trade(s,"AAAUSDT",1,"BUY","2","10",1791046800100,fee="1",fee_asset="AAA")
        trade(s,"AAAUSDT",2,"SELL","3","2",1791046800200,fee="0.5",fee_asset="USDT")
        row=refresh_daily_summary(s,as_of_ms=1791046801000)["rows"][-1]
        assert row["trading_fees_usdt"]=="2.5"


def test_bootstrap_current_day_baseline_is_idempotent_and_provisional(tmp_path: Path):
    trade_ledger={"status":"PASS_A3_2_ACCOUNT_TRADE_FILL_LEDGER","window":{"start_ms":0,"end_ms":1791069113108},"events":[]}
    cash={"status":"PASS_A3_1_CASHFLOW_LEDGER","events":[]}
    perf={"status":"PASS_ACCOUNT_PERFORMANCE_V1","symbol_results":[],"daily_trade_series":[{
        "date_wib":"2026-10-04","gross_realized_profit_usdt":"3.1",
        "gross_realized_loss_usdt":"0","net_realized_trading_result_usdt":"3.1",
        "positive_realized_sell_fill_count":1,"negative_realized_sell_fill_count":0,
        "realized_sell_fill_count":1,
    }]}
    with AccountPerformanceV2Store(tmp_path/"a.sqlite3") as s:
        s.bootstrap_from_v1_evidence(trade_ledger=trade_ledger,cashflow_ledger=cash,performance=perf)
        a=refresh_daily_summary(s,as_of_ms=1791069113108)
        b=refresh_daily_summary(s,as_of_ms=1791069113108)
        row=a["rows"][-1]
        assert row["net_realized_trading_result_usdt"]=="3.1"
        assert row["status"]=="PROVISIONAL"
        assert b["rows"][-1]["net_realized_trading_result_usdt"]=="3.1"
        assert b["rows_changed"]==0
