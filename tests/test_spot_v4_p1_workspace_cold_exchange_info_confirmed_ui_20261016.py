"""Fail-closed fast cold Workspace; no new scanner, no READY or fake Native."""
from pathlib import Path
from fastapi.testclient import TestClient
from spot_v4_web import app as web


def test_cold_workspace_never_launches_synchronous_exchange_info(monkeypatch):
    calls=[]
    monkeypatch.setattr(web, '_snapshot_cached', lambda: {'ui':{'status':'FRESH'}, 'market_movers':{}})
    monkeypatch.setattr(web.MARKET_MOVER_STREAM,'ensure_started',lambda seed: calls.append('background_started'))
    def symbol_status(symbol,*,refresh_if_empty=False):
        calls.append(('check',symbol,refresh_if_empty))
        if refresh_if_empty:raise AssertionError('COLD_SYNC_SPOT_EXCHANGE_INFO_FORBIDDEN')
        return {'symbol':symbol,'universe_ready':False,'supported':False,
                'fail_closed':True,'source':'BINANCE_SPOT_EXCHANGE_INFO_BACKEND_CACHE'}
    monkeypatch.setattr(web.MARKET_MOVER_STREAM,'symbol_status',symbol_status)
    with TestClient(web.app) as client:
        response=client.get('/api/v2/candidate-workspace/NEARUSDT')
    assert response.status_code==503
    data=response.json()
    assert data['detail']=='SPOT_SYMBOL_UNIVERSE_UNAVAILABLE_FAIL_CLOSED'
    assert data['ui']['decision_authority']=='NONE'
    assert data['ui']['execution_effect']=='NONE'
    assert calls==['background_started',('check','NEARUSDT',False)]


def test_cached_binance_exchange_info_unchanged_symbol_eligibility(monkeypatch):
    monkeypatch.setattr(web,'_snapshot_cached',lambda:{'ui':{'status':'FRESH'}, 'market_movers':{}})
    monkeypatch.setattr(web.MARKET_MOVER_STREAM,'ensure_started',lambda seed:None)
    def ready(sym,*,refresh_if_empty=False):
        assert refresh_if_empty is False
        return {'symbol':sym,'universe_ready':True,'supported':False,
                'fail_closed':False,'source':'BINANCE_SPOT_EXCHANGE_INFO_BACKEND_CACHE'}
    monkeypatch.setattr(web.MARKET_MOVER_STREAM,'symbol_status',ready)
    with TestClient(web.app) as c:r=c.get('/api/v2/candidate-workspace/INVALIDSYMBOLUSDT')
    assert r.status_code==404
    assert r.json()['detail']=='UNSUPPORTED_OR_INVALID_SPOT_USDT_SYMBOL'


def test_existing_primary_and_workspace_native_only_confirmed_are_visible():
    static=Path(__file__).resolve().parents[1]/'spot_v4_web/static'
    js=(static/'app.js').read_text();work=(static/'candidate-workspace.js').read_text()
    assert 'p?.status === "CONFIRMED"' in js
    assert 'p?.status === "CONFIRMED"' in work
    assert 'p.label + " · " + p.timeframe' in js
    assert 'escapeHtml(p.label)' in work and 'escapeHtml(p.timeframe)' in work
    assert '"—"' in js and '—' in work
    assert 'LANE · WATCH ONLY' not in js
    assert 'row.canonical_lane_source === "CURRENT_BS_EXACT_GENERATION"' in js
    assert 'UNCLASSIFIED' in js
    assert 'FIRST SEEN (BS)' in js and 'Movement Stage · Current' in work
    assert 'NOT VERIFIED HERE · canonical READY required' in work

def test_no_runtime_new_endpoints_or_new_strategy_changes():
    root=Path(__file__).resolve().parents[1]
    js=(root/'spot_v4_web/static/app.js').read_text()
    assert '<dt>NATIVE PATTERN · WATCH</dt>' in js
    assert '<dt>LANE</dt>' in js
    text=(root/'spot_v4_web/app.py').read_text()
    part=text.split('def candidate_workspace_context(symbol: str):',1)[1].split('def ',1)[0]
    assert 'symbol_status(normalized, refresh_if_empty=False)' in part
    assert 'SPOT_SYMBOL_UNIVERSE_UNAVAILABLE_FAIL_CLOSED' in part
