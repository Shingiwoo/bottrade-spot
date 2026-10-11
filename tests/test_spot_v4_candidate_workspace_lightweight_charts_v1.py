from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _assets():
    html = (ROOT / "spot_v4_web/static/candidate.html").read_text(encoding="utf-8")
    css = (ROOT / "spot_v4_web/static/candidate-workspace.css").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/candidate-workspace.js").read_text(encoding="utf-8")
    return html, css, js


def test_lwc_v1_vendors_exact_standalone_release_locally():
    vendor = ROOT / "spot_v4_web/static/vendor/lightweight-charts/lightweight-charts-5.2.1.standalone.production.js"
    license_file = ROOT / "spot_v4_web/static/vendor/lightweight-charts/LICENSE"
    notice = ROOT / "spot_v4_web/static/vendor/lightweight-charts/NOTICE"
    assert vendor.exists()
    assert vendor.stat().st_size == 197922
    assert "Apache License" in license_file.read_text(encoding="utf-8")
    assert "TradingView Lightweight Charts" in notice.read_text(encoding="utf-8")


def test_lwc_v1_loads_vendor_before_workspace_and_has_attribution():
    html, _, _ = _assets()
    vendor = "/static/vendor/lightweight-charts/lightweight-charts-5.2.1.standalone.production.js?v=5.2.1"
    app = "/static/candidate-workspace.js?v=spot-p4p8-current-manual-review-m1-20261011"
    assert vendor in html
    assert app in html
    assert html.index(vendor) < html.index(app)
    assert "/static/candidate-workspace.css?v=spot-p4p8-current-manual-review-m1-20261011" in html
    assert 'href="https://www.tradingview.com/"' in html
    assert "TradingView Lightweight Charts™" in html


def test_lwc_v1_replaces_hand_drawn_canvas_surface():
    html, css, js = _assets()
    assert "<canvas id=\"candidateChart" not in html
    for slot in ("A", "B", "C"):
        assert f'id="candidateChart{slot}" class="candidate-chart-surface"' in html
    assert ".candidate-chart-surface" in css
    draw = js.split("function drawChart(slot, payload)", 1)[1].split("async function loadChart", 1)[0]
    assert "getContext(" not in draw
    assert "fillRect(" not in draw
    assert "clearRect(" not in draw


def test_lwc_v1_uses_v5_series_and_interactions():
    _, _, js = _assets()
    assert "L.createChart(surface" in js
    assert "api.addSeries(L.CandlestickSeries" in js
    assert "L.createSeriesMarkers(series" in js
    assert "autoSize:true" in js
    assert "mouseWheel:true" in js
    assert "pressedMouseMove:true" in js
    assert "pinch:true" in js
    assert 'surface.dataset.renderer = "LIGHTWEIGHT_CHARTS_5_2_1"' in js
    assert 'surface.dataset.zoom = "WHEEL_PINCH_AXIS"' in js
    assert 'surface.dataset.pan = "DRAG"' in js


def test_lwc_v1_preserves_snr_and_structure_projection():
    _, _, js = _assets()
    block = js.split("function drawChart(slot, payload)", 1)[1].split("async function loadChart", 1)[0]
    assert "payload?.presentation_overlays || {}" in block
    assert "overlay.snr_levels" in block
    assert "renderer.series.createPriceLine" in block
    assert "L.LineStyle.Dashed" in block
    assert "overlay.pivots" in block
    assert '["HH", "HL", "LH", "LL"].includes(point.label)' in block
    assert "renderer.markers.setMarkers(markerData)" in block
    assert '"atPriceTop"' in block
    assert '"atPriceBottom"' in block


def test_lwc_v1_preserves_backend_only_market_data_boundary():
    html, _, js = _assets()
    lower = js.lower()
    assert "api.binance.com" not in lower
    assert "binance.vision" not in lower
    assert "wss://stream.binance" not in lower
    assert "websocket(" not in lower
    assert "/api/v2/candidate-chart/" in js
    assert "browser_binance_connections" in js
    assert "cdn.jsdelivr.net" not in html.lower()
    assert "unpkg.com" not in html.lower()


def test_lwc_v1_keeps_operator_chart_geometry():
    _, css, _ = _assets()
    block = css.split("/* Chart layout correction v1", 1)[1]
    assert '"chart-a chart-c"' in block
    assert '"chart-b chart-c"' in block
    assert 'grid-template-columns:minmax(300px,1fr) minmax(0,2fr);' in block
