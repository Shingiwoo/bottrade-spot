from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def test_account_route_and_api_are_read_only():
    app=(ROOT/'spot_v4_web/app.py').read_text()
    assert '@app.get("/account")' in app
    assert '@app.get("/api/v2/account/performance")' in app
    assert 'ACCOUNT_PERFORMANCE_ARTIFACT' in app
    section=app.split('@app.get("/api/v2/account/performance")',1)[1].split('@app.get("/api/v2/sonar")',1)[0]
    assert 'permission_contract' not in section
    assert 'api_key' not in section.lower()
    assert 'decision_authority": "NONE"' in section
    assert 'execution_effect": "NONE"' in section
def test_account_ui_exposes_required_operator_metrics():
    html=(ROOT/'spot_v4_web/static/account.html').read_text()
    js=(ROOT/'spot_v4_web/static/account.js').read_text()
    for label in ('Account NAV','Available Cash','Held Assets','HARI INI','MINGGU INI','BULAN INI','Daily Realized PnL','Trade Scope','Included / Blocked'): assert label in html
    assert '/api/v2/account/performance' in js
    assert 'direct_usdt_deposit_amount' in js
    assert 'total_usdt_cash_out_including_fiat_sell' in js
    assert 'net_realized_trading_result_usdt' in js
    assert 'Cash Out / WD' in html
def test_signal_performance_links_to_account_without_cohort_mixing():
    html=(ROOT/'spot_v4_web/static/performance.html').read_text()
    assert 'href="/account"' in html
    assert 'Signal Performance' in html
    assert 'Actual Binance' not in html
def test_account_ui_has_mobile_layout_and_no_execution_actions():
    css=(ROOT/'spot_v4_web/static/account.css').read_text()
    html=(ROOT/'spot_v4_web/static/account.html').read_text().lower()
    assert '@media(max-width:900px)' in css
    for forbidden in ('place order','buy now','sell now','withdraw now','transfer now'): assert forbidden not in html
