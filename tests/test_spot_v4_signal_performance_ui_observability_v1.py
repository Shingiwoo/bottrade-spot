from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_performance_ui_exposes_tp1_through_tp10_filters():
    html = (ROOT / "spot_v4_web/static/performance.html").read_text()
    for level in range(1, 11):
        assert f'value="tp{level}"' in html
        assert f"TP{level}+" in html


def test_performance_table_exposes_lifecycle_times_and_duration():
    html = (ROOT / "spot_v4_web/static/performance.html").read_text()
    for label in ("Decision WIB", "Entry WIB", "Invalid WIB", "Durasi", "MFE / MAE"):
        assert label in html


def test_performance_detail_is_structured_not_raw_json():
    html = (ROOT / "spot_v4_web/static/performance.html").read_text()
    js = (ROOT / "spot_v4_web/static/performance.js").read_text()
    assert '<pre id="detail"' not in html
    assert "JSON.stringify({" not in js
    assert 'class="detail-target-table"' in js
    assert "Jam Hit WIB" in js
    assert "Durasi dari Entry" in js


def test_performance_formats_mfe_mae_as_percent():
    js = (ROOT / "spot_v4_web/static/performance.js").read_text()
    assert 'fmtPct(s.mfe_pct,1) + " / " + fmtPct(s.mae_pct,1)' in js
    assert "value(s.mfe_pct)" not in js


def test_current_move_is_projected_without_ui_market_fetch():
    adapter = (ROOT / "spot_v4_web/adapter.py").read_text()
    app_js = (ROOT / "spot_v4_web/static/app.js").read_text()
    assert '"current_price", "current_move_pct"' in adapter
    assert "s.current_move_pct" in app_js
    assert "BinancePublicClient" not in adapter


def test_paper_lifecycle_persists_current_close_and_move():
    paper = (ROOT / "screener_v33/spot_v4/multi_strategy_paper.py").read_text()
    assert 'result["current_price"] = close' in paper
    assert 'result["current_move_pct"] = (close - fill_price) / fill_price * 100.0' in paper


def test_active_signal_table_shows_duration_since_entry():
    html = (ROOT / "spot_v4_web/static/index.html").read_text()
    js = (ROOT / "spot_v4_web/static/app.js").read_text()
    assert "Durasi Aktif" in html
    assert "function activeDuration(s)" in js
    assert "Durasi sejak entry" in js
