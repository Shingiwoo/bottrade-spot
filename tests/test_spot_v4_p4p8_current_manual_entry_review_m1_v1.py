"""P4/P8 M1 current read-model display, separate from historical/canonical READY."""
from pathlib import Path
R=Path(__file__).resolve().parents[1]/"spot_v4_web/static"
H=(R/"candidate.html").read_text()
J=(R/"candidate-workspace.js").read_text()
CSS=(R/"candidate-workspace.css").read_text()

def test_existing_workspace_contains_current_source_review_without_new_engine():
    for field in ("candidateManualReview","candidateManualVerdict","candidateManualPrice",
                  "candidateManualMomentum","candidateManualFlow","candidateManualStructure",
                  "candidateManualRs","candidateManualMacro","candidateManualRoom",
                  "candidateManualWhyNext","candidateManualAsOf","candidateManualRefreshBtn",
                  "candidateManualDetailBtn"):
        assert 'id="'+field+'"' in H
    assert 'candidateHistoryModal' in H and 'candidateHistoryRows' in H
    assert '.candidate-manual-review' in CSS
    assert 'Buka Detail BS' in H and 'Perbarui Data' in H
    assert 'Historical DIRECT_ENTRY ≠ canonical READY' in H
    assert 'PAPER/BE/LIVE' in H
    assert 'spot-p4p8-current-manual-review-m1-20261011' in H

def test_verified_closed_candles_exclude_partial_future_and_gapped():
    start=J.index('function manualReviewClosedChart(')
    end=J.index('function manualReviewRender(',start)
    snippet=J[start:end]
    for needle in ('captured_at_utc','open_time_ms','close_time_ms',
                   't-o===ms-1','t<captured','t<nowMs',
                   'Number(last.open_time_ms)-Number(prev.open_time_ms)!==ms',
                   'nowMs-Number(last.close_time_ms)>ms+300000',
                   'decision_authority!=="NONE"','execution_effect!=="NONE"',
                   'browser_binance_connections!==0','overlay_bs_authority!==false',
                   'source!=="BINANCE_SPOT_REST_KLINES"','payload?.symbol!==workspaceState.symbol'):
        assert needle in snippet
    assert 'candles.at(-1).close' not in snippet
    assert 'ready' not in snippet.lower()

def test_manual_source_freshness_canonical_and_macro_gates():
    start=J.index('function manualReviewRender(')
    end=J.index('function manualReviewReset(',start)
    snippet=J[start:end]
    for field in ('workspaceSourcesFresh(payload)','source_status==="FRESH"',
                  'ui?.decision_authority==="NONE"','ui?.execution_effect==="NONE"',
                  'current_bs_joined===true','current_bs_status',
                  'current_blockers','full_structure','volume_accel_1h',
                  'rs_24h_vs_btc_pct','room_to_30d_high_pct',
                  'macro.updated_at','macro.usdt_d_sample_at',
                  'usdt_d_context_complete===true','btc_context_complete===true',
                  'RECHECK_REQUIRED','DATA_UNAVAILABLE','ENTRY NOW'):
        assert field in snippet or field=='ENTRY NOW'
    assert 'canonical_ready=true' not in snippet
    assert 'new WebSocket(' not in snippet
    assert 'https://api.binance' not in snippet

def test_no_new_market_requests_and_refresh_reuses_existing_get():
    assert 'loadWorkspaceSymbol(workspaceState.symbol,"MANUAL_REVIEW_REFRESH"' in J
    assert 'loadAllCharts(payload.symbol, requestVersion)' in J
    assert 'state.payload = payload;\n  manualReviewRender();' in J
    assert 'manualReviewReset();' in J
    assert 'candidateManualDetailBtn' in J
    assert 'id="primary4Grid"' not in H # distinct existing Live Monitor remains separate
    assert 'candidateHistorySource' in H


def test_chart_pivot_and_resistance_require_confirmed_projection_not_future():
    begin=J.index("function manualReviewChartProjection(")
    end=J.index("function manualReviewRender(",begin)
    x=J[begin:end]
    for token in ('overlay.model!=="PRESENTATION_CANDLE_PROJECTION_V1"',
                  'overlay.source!=="CHART_CANDLES_ONLY"',
                  'overlay.method?.confirmed_only!==true',
                  'confirmation_bars_right',
                  'Number(v.open_time_ms)<=cutoff',
                  'Number(v.last_touch_time_ms)<=Date.parse(closed.closedAt)',
                  'v?.side==="RESISTANCE"',
                  'v.touch_count>=1'):
        assert token in x
    assert "Chart resistance & room observasional, BUKAN target eksekusi" in J
    assert 'usdt.usdt_d_credential_mode' in J
    assert 'WAIT_TARGET_EXIT_PLAN:"menunggu target/exit plan dari BS"' in J
