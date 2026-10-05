from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def test_reporting_v2_sections_present():
    html=(ROOT/"spot_v4_web/static/account.html").read_text()
    for label in ("Cumulative Realized PnL","Portfolio Allocation","Laporan Harian","Laporan Mingguan","Laporan Bulanan","Daily Realized PnL"):
        assert label in html
    for ident in ('id="pnlTrend"','id="allocationDonut"','id="dailyReportRows"','id="weeklyBars"','id="monthlyCalendar"'):
        assert ident in html

def test_reporting_v2_uses_only_existing_local_read_model_fields():
    js=(ROOT/"spot_v4_web/static/account.js").read_text()
    assert "/api/v2/account/performance" in js
    for field in ("daily_trade_series","net_realized_trading_result_usdt","gross_realized_profit_usdt","gross_realized_loss_usdt","trading_fees_usdt","realized_sell_fill_count","positive_decisive_count","negative_decisive_count","external_deposit_usdt","external_withdrawal_usdt","fiat_cash_out_usdt","account_nav_usdt","available_cash_usdt","held_asset_value_usdt"):
        assert field in js
    assert "accountSnapshot" not in js
    assert "api.binance.com" not in js

def test_reporting_v2_weekly_monthly_are_local_derivations():
    js=(ROOT/"spot_v4_web/static/account.js").read_text()
    assert "function aggregate(rows)" in js
    assert "function renderWeekly(rows,reportDate)" in js
    assert "function renderMonthly(rows,reportDate)" in js
    assert "mondayOf(reportDate)" in js

def test_reporting_v2_responsive_and_no_execution_actions():
    html=(ROOT/"spot_v4_web/static/account.html").read_text().lower()
    css=(ROOT/"spot_v4_web/static/account.css").read_text()
    assert "@media(max-width:900px)" in css
    assert "@media(max-width:560px)" in css
    for forbidden in ("place order","buy now","sell now","withdraw now","transfer now"):
        assert forbidden not in html

def test_reporting_v2_js_dom_ids_exist_in_html():
    import re
    html=(ROOT/"spot_v4_web/static/account.html").read_text()
    js=(ROOT/"spot_v4_web/static/account.js").read_text()
    static_ids=set(re.findall(r'\$\("([^"]+)"\)',js))
    dynamic_suffixes=("Label","Pnl","Meta","Deposit","Wd","WeekPnl","WeekMeta")
    static_ids={x for x in static_ids if not x.endswith(dynamic_suffixes)}
    html_ids=set(re.findall(r'id="([^"]+)"',html))
    assert static_ids-html_ids==set()
