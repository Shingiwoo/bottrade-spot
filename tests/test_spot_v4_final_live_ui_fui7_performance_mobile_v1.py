from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]


def _read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def _block(text, start, end):
    return text.split(start, 1)[1].split(end, 1)[0]


def test_fui7_root_uses_compact_read_model_not_full_api_latest():
    js = _read("spot_v4_web/static/app.js")
    retry = _block(js, "const LIVE_ROOT_MAX_ATTEMPTS = 3;", "async function loadData(show=false)")
    load = _block(js, "async function loadData(show=false)", "function horizonNum")
    assert 'fetch("/api/v3/live-root"' in retry
    assert 'fetch("/api/latest"' not in retry + load
    assert "/api/v2/candidate-detail/" not in retry + load


def test_fui7_compact_root_endpoint_excludes_heavy_history_and_rank_index(monkeypatch):
    import spot_v4_web.app as appmod

    mover_row = {
        "symbol": "AAAUSDT",
        "price": 1.0,
        "change_1h_pct": 1.0,
        "change_4h_pct": 2.0,
        "change_24h_pct": 3.0,
        "gainer_rank_1h": 1,
        "gainer_rank_delta_1h": 2,
        "gainer_state_1h": "NEW",
        "window_alignment": "MULTI",
        "btc_resilience_badge": {"label": "BTC↓ STRONG", "resilience_score": 80},
        "leader_memory": {"very": "large"},
        "market_pressure_resilience_memory": {"very": "large"},
    }
    windows = {
        w: {
            "window": w,
            "available_count": 200,
            "complete": True,
            "fetch_error": None,
            "gainers": [dict(mover_row, symbol=f"G{i}{w}USDT") for i in range(20)],
            "losers": [dict(mover_row, symbol=f"L{i}{w}USDT") for i in range(20)],
        }
        for w in ("1h", "4h", "24h")
    }
    snapshot = {
        "metadata": {"captured_at_utc": "2026-10-01T00:00:00Z", "top_n": 10},
        "ui": {"status": "FRESH", "source_evaluated_at": "2026-10-01T00:00:00Z"},
        "market_reference": {"btc_usdt_price": 100000},
        "market_pressure": {},
        "unified_counts": {},
        "canonical_ready_count": 0,
        "rotation_candidates": [{"symbol": f"C{i}USDT", "opportunity_id": f"O{i}"} for i in range(10)],
        "ready_pending_positions": [],
        "open_positions": [],
        "signal_history": [{"blob": "x" * 10000} for _ in range(600)],
        "active_signals": [{"blob": "x" * 10000} for _ in range(30)],
        "observation_monitoring": [{"blob": "x" * 10000} for _ in range(30)],
        "market_movers": {
            "model": "SPOT_V4_MARKET_MOVER_ROTATION_V2",
            "schema_version": "2",
            "captured_at_utc": "2026-10-01T00:00:00Z",
            "eligible_count": 200,
            "top_n": 20,
            "multi_window_complete": True,
            "rolling_fetch_errors": {},
            "windows": windows,
            "rank_index": {f"X{i}": {"blob": "x" * 10000} for i in range(300)},
            "gainers": windows["24h"]["gainers"],
            "losers": windows["24h"]["losers"],
        },
    }
    monkeypatch.setattr(appmod, "_snapshot_cached", lambda: snapshot)
    payload = appmod.live_root()

    assert payload["ui"]["root_read_model"] == "SPOT_V4_LIVE_ROOT_COMPACT_V1"
    assert payload["ui"]["decision_authority"] == "NONE"
    assert "signal_history" not in payload
    assert "active_signals" not in payload
    assert "observation_monitoring" not in payload
    assert "rank_index" not in payload["market_movers"]
    assert len(payload["market_movers"]["windows"]["1h"]["gainers"]) == 10
    assert "leader_memory" not in payload["market_movers"]["windows"]["1h"]["gainers"][0]
    assert "market_pressure_resilience_memory" not in payload["market_movers"]["windows"]["1h"]["gainers"][0]
    assert len(json.dumps(payload, separators=(",", ":")).encode()) < 500000


def test_fui7_root_initial_network_contract_has_no_deep_fetch_or_browser_binance():
    js = _read("spot_v4_web/static/app.js")
    assert 'fetch("/api/v3/live-root"' in js
    assert 'fetch("/api/v2/market-movers/live?top_n=10"' in js
    assert '"/api/v2/sonar?page=1&page_size=25&state=all&min_score=0&pulse_only=true"' in js
    assert '"/api/v2/sonar/recent-strong?limit=12&min_peak_score=44&exclude_current_top=true"' in js
    startup = js.split("loadData().finally(scheduleAutoRefresh);", 1)[1]
    assert "loadCandidateDeepDetail(" not in startup
    assert "stream.binance.com" not in js


def test_fui7_rapid_switching_guards_selection_version_abort_and_identity():
    js = _read("spot_v4_web/static/app.js")
    deep = _block(js, "async function loadCandidateDeepDetail(section)", "function copyDetailValuePresent")
    assert "new AbortController()" in deep
    assert "requestSeq !== state.deepDetailRequestSeq" in deep
    assert "selectionVersion !== state.selectionVersion" in deep
    assert "state.selected?.symbol !== symbol" in deep
    assert "deepPayloadMatchesSelection(state.selected, payload)" in deep

    sonar = _block(js, "async function loadCandidateSonar(symbol)", "function selectCandidate")
    assert "requestSeq !== state.detailRequestSeq" in sonar
    assert "selectionVersion !== state.selectionVersion" in sonar
    assert "state.selected?.symbol !== symbol" in sonar
    assert "selectionIdentityMatches" in sonar


def test_fui7_desktop_comparison_has_no_internal_scroll_or_page_width_overflow():
    css = _read("spot_v4_web/static/app.css")
    html = _read("spot_v4_web/static/index.html")
    # V4: Alert | Focused | Movers; separate full-width Board/Rotation.
    trio = _block(css, ".alert-focused-grid.ops-trio {", "}")
    assert "grid-template-columns: minmax(0, 1fr) minmax(0, 1fr) minmax(0, 1.3fr);" in trio
    assert "align-items: start;" in trio
    comparison = _block(css, ".comparison-row {", "}")
    assert "grid-template-columns:minmax(0,1fr);" in comparison
    wrap = _block(css, ".comparison-table-wrap {", "}")
    for entry in ("overflow-x:hidden;", "overflow-y:visible;", "max-height:none;"):
        assert entry in wrap
    assert ".trade-decision-table," in css
    assert ".rotation-source-table {" in css
    assert "min-width:0 !important;" in css
    assert "table-layout:fixed;" in css
    assert html.count('class="panel mover-panel"') == 1
    assert "max-height: 236px;" in _block(css, ".ops-trio .mover-card .table-wrap {", "}")
    assert "@media (max-width: 1159px)" in css
    assert "@media (max-width: 700px)" in css

def test_fui7_mobile_contract_stacks_movers_comparison_and_candidate_detail():
    html = _read("spot_v4_web/static/index.html")
    css = _read("spot_v4_web/static/app.css")
    candidate = _read("spot_v4_web/static/candidate.html")
    candidate_css = _read("spot_v4_web/static/candidate-workspace.css")
    assert '<meta name="viewport" content="width=device-width,initial-scale=1">' in html
    assert 'class="alert-focused-grid ops-trio"' in html
    assert "grid-template-columns: repeat(2, minmax(0, 1fr));" in css
    assert "@media (max-width: 700px)" in css
    assert ".ops-trio .mover-grid {" in css
    assert "grid-template-columns: minmax(0, 1fr);" in css
    assert "@media (max-width:620px)" in css
    assert ".comparison-panel { height:auto; max-height:none; }" in css
    assert ".decision-filter-row { flex-wrap:nowrap; overflow-x:auto;" in css
    assert 'id="candidateDetailModal"' in candidate
    assert 'id="workspaceDetail"' in candidate
    assert "@media (max-width:760px)" in candidate_css
    assert "max-height:94vh;" in candidate_css
    assert ".candidate-detail-trigger {" in candidate_css

def test_fui7_root_visual_contract_absent_legacy_standalone_tables():
    html = _read("spot_v4_web/static/index.html")
    candidate = _read("spot_v4_web/static/candidate.html")
    for forbidden_id in (
        "liveSonarRows", "recentStrongRows", "fastHorizonRows",
        "mediumHorizonRows", "holdHorizonRows", "rotationReviewRows",
        "observationRows", "candidateDetailTitle",
    ):
        assert f'id="{forbidden_id}"' not in html
    for required in ("gainerRows", "loserRows", "decisionBoardRows", "activeRows"):
        assert f'id="{required}"' in html
    assert 'id="rows"' in html
    assert 'id="candidateDetailModal"' in candidate
    assert 'id="openCandidateDetailBtn"' in candidate
    assert 'id="copyCandidateDetailBtn"' in candidate

def test_fui7_assets_versioned():
    html = _read("spot_v4_web/static/index.html")
    assert "/static/app.js?v=spot-p4p8-m1-sonar-scroll-loader-20261011" in html
    assert "/static/app.css?v=spot-p4p8-m1-sonar-scroll-loader-20261011" in html


def test_fui7_live_root_transient_retry_and_render_error_are_separated():
    js = _read("spot_v4_web/static/app.js")
    retry = _block(js, "const LIVE_ROOT_MAX_ATTEMPTS = 3;", "async function loadData(show=false)")
    load = _block(js, "async function loadData(show=false)", "function horizonNum")

    assert "const LIVE_ROOT_RETRYABLE_HTTP = new Set([502, 503, 504]);" in js
    assert "LIVE_ROOT_RETRY_DELAY_MS = [0, 250, 750]" in retry
    assert "attempt < LIVE_ROOT_MAX_ATTEMPTS" in retry
    assert 'fetch("/api/v3/live-root", {' in retry
    assert 'cache: "no-store", signal: controller.signal' in retry
    assert "LIVE_ROOT_FETCH_TIMEOUT_MS = 8000" in retry
    assert "return verifyLiveRootPresentation(await response.json());" in retry
    assert "LIVE_ROOT_COMPLETED_SNAPSHOT_INVALID" in retry

    # A real exhausted API failure still fails closed: no stale canonical data.
    assert "payload = await fetchLiveRootWithRetry();" in load
    assert "state.payload = null;" in load
    assert "tidak memakai data lama" in load
    assert 'state.liveMarketMoverPayload = null;' in load
    assert "API UNAVAILABLE · no trading authority" in load
    assert 'liveRootRefreshInFlight = false;' in load

    # Rendering failures must no longer be mislabeled as an API outage.
    render_error = load.split('console.error("SPOT_V4_WEB_RENDER_ERROR"', 1)[1]
    assert '$("subtitle").textContent = "UI render error";' in render_error
    assert "state.payload = null;" not in render_error
