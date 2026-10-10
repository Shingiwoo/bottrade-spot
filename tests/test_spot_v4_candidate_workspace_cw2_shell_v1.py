from pathlib import Path
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def _assets():
    app = (ROOT / "spot_v4_web/app.py").read_text(encoding="utf-8")
    market = (ROOT / "spot_v4_web/market_stream.py").read_text(encoding="utf-8")
    root_html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    root_js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    html = (ROOT / "spot_v4_web/static/candidate.html").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/candidate-workspace.js").read_text(encoding="utf-8")
    css = (ROOT / "spot_v4_web/static/candidate-workspace.css").read_text(encoding="utf-8")
    return app, market, root_html, root_js, html, js, css


def test_cw2_candidate_route_and_shell_are_explicit():
    app, _, _, _, html, _, _ = _assets()
    assert '@app.get("/candidate")' in app
    assert 'FileResponse(STATIC / "candidate.html")' in app
    assert 'id="candidateSearchForm"' in html
    assert "BTC/USDT" in html
    assert "USDT.D" in html
    assert 'id="candidateDetailDisclosure"' not in html
    assert 'id="candidateDetailModal"' in html
    assert 'id="openCandidateDetailBtn"' in html
    assert "3 backend charts" in html
    assert 'id="candidateChartA"' in html


def test_cw2_symbol_normalization_and_search_are_universal():
    _, _, _, _, _, js, _ = _assets()
    block = "function normalizeCandidateSymbol" + js.split("function normalizeCandidateSymbol", 1)[1].split("function fmtPrice", 1)[0]
    script = block + """
console.log(JSON.stringify({
  movr: normalizeCandidateSymbol(" movr "),
  full: normalizeCandidateSymbol("MOVRUSDT"),
  hemi: normalizeCandidateSymbol("hemi"),
  unicodeBase: normalizeCandidateSymbol("币安人生"),
  unicodeFull: normalizeCandidateSymbol("币安人生USDT"),
  bad: normalizeCandidateSymbol("MOVR/USDT"),
}));
"""
    result = subprocess.run(["node", "-e", script], cwd=ROOT, capture_output=True, text=True, check=True)
    assert json.loads(result.stdout) == {
        "movr": "MOVRUSDT",
        "full": "MOVRUSDT",
        "hemi": "HEMIUSDT",
        "unicodeBase": "币安人生USDT",
        "unicodeFull": "币安人生USDT",
        "bad": None,
    }
    assert 'fetch("/api/v2/candidate-workspace/"' in js


def test_cw2_symbol_validation_is_backend_only_and_fail_closed():
    app, market, _, _, _, js, _ = _assets()
    assert "def symbol_status(" in market
    assert '"source": "BINANCE_SPOT_EXCHANGE_INFO_BACKEND_CACHE"' in market
    assert '"browser_binance_connections": 0' in market
    assert "refresh_if_empty=True" in app
    assert "SPOT_SYMBOL_UNIVERSE_UNAVAILABLE_FAIL_CLOSED" in app
    assert "UNSUPPORTED_OR_INVALID_SPOT_USDT_SYMBOL" in app
    assert "WebSocket(" not in js
    assert "binance.com" not in js.lower()
    assert "binance.vision" not in js.lower()


def test_cw2_chart_only_symbol_never_synthesizes_plan():
    app, _, _, _, _, js, _ = _assets()
    assert '"current_candidate": candidate_present' in app
    assert '"current_plan": "AVAILABLE" if plan_available else "NONE"' in app
    assert "CURRENT PLAN GEOMETRY = NOT VERIFIED · plan identity or freshness missing/mismatched. No Entry / SL / TP from this observation." in js
    assert '"charts_active": False' in app
    assert '"alerts_active": True' in app
    assert '"alerts_model": "SPOT_V4_BROWSER_LOCAL_ALERT1_V1"' in app


def test_cw2_has_stale_request_protection():
    _, _, _, _, _, js, _ = _assets()
    assert "requestVersion: 0" in js
    assert "const requestVersion = ++workspaceState.requestVersion;" in js
    assert "if (requestVersion !== workspaceState.requestVersion) return;" in js
    assert 'String(payload?.symbol || "").toUpperCase() !== normalized' in js


def test_cw2_workspace_survives_cw6_root_detail_retirement():
    _, _, root_html, root_js, candidate_html, _, _ = _assets()
    assert 'id="openCandidateWorkspaceBtn"' not in root_html
    assert "candidate-detail-panel" not in root_html
    assert "function candidateWorkspaceUrl(selection)" in root_js
    assert "function openCandidateWorkspace(row, source)" in root_js
    assert 'return "/candidate?" + params.toString();' in root_js
    assert "window.location.assign(href);" in root_js
    assert "/static/app.js?v=spot-p23-trading-lane-board-six-col-20261010-s5" in root_html
    assert 'id="candidateSearchForm"' in candidate_html


def test_cw2_responsive_shell_still_has_no_three_chart_grid():
    _, _, _, _, _, _, css = _assets()
    assert ".candidate-workspace-status-grid" in css
    assert "@media (max-width:760px)" in css
    assert ".workspace-detail-grid" in css
    assert ".candidate-multichart-grid" in css
