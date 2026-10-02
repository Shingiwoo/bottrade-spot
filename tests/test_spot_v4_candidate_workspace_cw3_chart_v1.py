from pathlib import Path
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def _assets():
    app = (ROOT / "spot_v4_web/app.py").read_text(encoding="utf-8")
    chart = (ROOT / "spot_v4_web/chart_data.py").read_text(encoding="utf-8")
    html = (ROOT / "spot_v4_web/static/candidate.html").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/candidate-workspace.js").read_text(encoding="utf-8")
    css = (ROOT / "spot_v4_web/static/candidate-workspace.css").read_text(encoding="utf-8")
    return app, chart, html, js, css


def test_cw3_backend_endpoint_is_5m_only_bounded_and_read_only():
    app, chart, _, _, _ = _assets()
    assert '@app.get("/api/v2/candidate-chart/{symbol}")' in app
    assert 'interval: str = "5m"' in app
    assert 'limit: int = 180' in app
    assert 'ALLOWED_INTERVALS = {"5m"}' in chart
    assert "MIN_LIMIT = 60" in chart
    assert "MAX_LIMIT = 240" in chart
    assert 'KLINES_URL = "https://api.binance.com/api/v3/klines"' in chart
    assert '"decision_authority": "NONE"' in chart
    assert '"execution_effect": "NONE"' in chart
    assert '"browser_binance_connections": 0' in chart
    assert '"bs_price_lines": False' in chart
    assert '"overlays": []' in chart


def test_cw3_ui_has_exactly_one_5m_chart_and_no_selector_yet():
    _, _, html, js, css = _assets()
    assert 'id="candidateChart5m"' in html
    assert 'id="refreshChart5mBtn"' in html
    assert "5M ACTIVE · CW-3" in html
    assert "no BS Entry/SL/TP lines" in html
    assert "no overlays" in html
    assert 'id="candidateChart15m"' not in html
    assert 'id="candidateChart1h"' not in html
    assert "data-chart-timeframe" not in html
    assert "candidate-workspace-chart-5m" in html
    assert ".candidate-chart-frame" in css
    assert 'fetch(\n      "/api/v2/candidate-chart/"' in js


def test_cw3_browser_never_connects_to_binance_directly():
    _, _, _, js, _ = _assets()
    lower = js.lower()
    assert "api.binance.com" not in lower
    assert "binance.vision" not in lower
    assert "wss://stream.binance" not in lower
    assert "websocket(" not in lower


def test_cw3_chart_request_is_bound_to_symbol_and_workspace_version():
    _, _, _, js, _ = _assets()
    block = js.split("async function loadChart5m", 1)[1].split("function renderWorkspace", 1)[0]
    assert "workspaceState.chartRequestVersion" in block
    assert "AbortController" in block
    assert "selectionVersion !== workspaceState.requestVersion" in block
    assert "workspaceState.symbol !== normalized" in block
    assert 'String(payload?.symbol || "").toUpperCase() !== normalized' in block
    assert 'payload.interval !== "5m"' in block
    assert 'payload?.ui?.browser_binance_connections !== 0' in block
    assert 'payload?.ui?.decision_authority !== "NONE"' in block


def test_cw3_chart_fetch_starts_only_after_valid_workspace_response():
    _, _, _, js, _ = _assets()
    workspace = js.split("async function loadWorkspaceSymbol", 1)[1].split('$("candidateSearchForm")', 1)[0]
    ok = workspace.index("renderWorkspace(payload, source);")
    chart = workspace.index("void loadChart5m(payload.symbol, requestVersion);")
    assert ok >= 0 and chart > ok
    assert 'resetChart5m("Chart 5M blocked · invalid/unsupported symbol.")' in workspace


def test_cw3_chart_module_fake_fetch_parser_and_cache():
    script = r"""
from spot_v4_web.chart_data import SpotKlineCache
rows = []
for i in range(60):
    o = 100.0 + i
    rows.append([
        1700000000000 + i * 300000,
        str(o), str(o + 2), str(o - 1), str(o + 1),
        "12.5", 1700000299999 + i * 300000, "1250", 20, "6", "600", "0"
    ])
calls={"n":0}
def fetcher(url, timeout=8.0):
    calls["n"] += 1
    assert "interval=5m" in url
    assert "limit=60" in url
    return rows
cache=SpotKlineCache()
a=cache.snapshot("TESTUSDT", interval="5m", limit=60, fetcher=fetcher, now_mono=100.0)
b=cache.snapshot("TESTUSDT", interval="5m", limit=60, fetcher=fetcher, now_mono=101.0)
print(__import__("json").dumps({
  "count": a["candle_count"],
  "first_open": a["candles"][0]["open"],
  "last_close": a["candles"][-1]["close"],
  "calls": calls["n"],
  "cache_hit": b["cache"]["hit"],
  "authority": a["ui"]["decision_authority"],
}))
"""
    result = subprocess.run(
        ["python3", "-c", script], cwd=ROOT, capture_output=True, text=True, check=True
    )
    data = json.loads(result.stdout)
    assert data == {
        "count": 60,
        "first_open": 100.0,
        "last_close": 160.0,
        "calls": 1,
        "cache_hit": True,
        "authority": "NONE",
    }
