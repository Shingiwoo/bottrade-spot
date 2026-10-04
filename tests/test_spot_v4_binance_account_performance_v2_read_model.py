from __future__ import annotations

from pathlib import Path

from screener_v33.spot_v4.binance_account_performance_v2_read_model import (
    build_read_model, ingest_nav_snapshot, nav_freshness,
)
from screener_v33.spot_v4.binance_account_performance_v2_store import AccountPerformanceV2Store


def seed_day(s,date,gp,gl,net,pos,neg,sells,dep="0",wd="0",fiat="0"):
    with s.transaction() as c:
        c.execute("""INSERT INTO daily_summary(
          date_wib,gross_realized_profit_usdt,gross_realized_loss_usdt,
          trading_fees_usdt,net_realized_trading_result_usdt,
          positive_decisive_count,negative_decisive_count,realized_sell_fill_count,
          external_deposit_usdt,external_withdrawal_usdt,fiat_cash_out_usdt,
          summary_updated_at,is_final
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?, 'x',1)""",
        (date,str(gp),str(gl),"0",str(net),pos,neg,sells,str(dep),str(wd),str(fiat)))


def test_weekly_monthly_are_local_daily_aggregates(tmp_path: Path):
    with AccountPerformanceV2Store(tmp_path/"a.sqlite3") as s:
        seed_day(s,"2026-09-30","10","-2","8",2,1,3)
        seed_day(s,"2026-10-01","5","-5","0",1,1,2,"100","0","0")
        seed_day(s,"2026-10-04","4","0","4",1,0,1,"0","20","3")
        out=build_read_model(s,as_of_ms=1791069113108)
        assert out["history_query_used"] is False
        assert out["periods"]["weekly"]["trading"]["net_realized_trading_result_usdt"]=="12"
        assert out["periods"]["weekly"]["trading"]["win_rate_pct"]==66.6667
        assert out["periods"]["weekly"]["trading"]["profit_factor"]=="2.714285714285714285714285714"
        assert out["periods"]["monthly"]["trading"]["net_realized_trading_result_usdt"]=="4"
        assert out["periods"]["monthly"]["cashflow"]["direct_usdt_deposit_amount"]=="100"
        assert out["periods"]["monthly"]["cashflow"]["total_usdt_cash_out_including_fiat_sell"]=="23"


def test_nav_freshness_thresholds():
    now=1_000_000
    assert nav_freshness(now-300_000,now)["status"]=="FRESH"
    assert nav_freshness(now-300_001,now)["status"]=="DEGRADED"
    assert nav_freshness(now-900_000,now)["status"]=="DEGRADED"
    assert nav_freshness(now-900_001,now)["status"]=="STALE"
    assert nav_freshness(None,now)["status"]=="STALE"


def test_nav_snapshot_ingest_and_read_model(tmp_path: Path):
    snap={
      "status":"PASS_A2_CURRENT_SPOT_AND_FLEXIBLE_EARN_NAV",
      "model":"SPOT_V4_BINANCE_ACCOUNT_CURRENT_SNAPSHOT_V1",
      "evaluated_at":"2026-10-04T10:00:00Z",
      "valuation":{"account_nav_usdt":"500","available_cash_usdt":"450","held_asset_value_usdt":"50"}
    }
    asof=1791108120000
    with AccountPerformanceV2Store(tmp_path/"a.sqlite3") as s:
        a=ingest_nav_snapshot(s,snap)
        b=ingest_nav_snapshot(s,snap)
        assert a["inserted"] is True and b["inserted"] is False
        out=build_read_model(s,as_of_ms=asof)
        assert out["account_snapshot"]["account_nav_usdt"]=="500"
        assert out["ui"]["status"]=="FRESH"


def test_period_parity_tolerance_is_explicit_and_tight():
    from screener_v33.spot_v4.binance_account_performance_v2_read_model import (
        PERIOD_PARITY_ABS_TOLERANCE_USDT,
        period_amount_within_parity_tolerance,
    )
    assert str(PERIOD_PARITY_ABS_TOLERANCE_USDT) == "1E-24"
    assert period_amount_within_parity_tolerance(
        "1.00000000000000000000000000",
        "1.00000000000000000000000002",
    )
    assert not period_amount_within_parity_tolerance(
        "1.00000000000000000000000000",
        "1.00000000000000000000001",
    )
