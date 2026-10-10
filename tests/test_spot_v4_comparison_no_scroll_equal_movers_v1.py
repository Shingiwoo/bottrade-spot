from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def _block(text, start, end):
    return text.split(start, 1)[1].split(end, 1)[0]


def test_comparison_desktop_panels_are_auto_height_without_internal_scroll():
    css = _read("spot_v4_web/static/app.css")
    # First occurrence only sets width; the second is the desktop auto-height
    # contract. Later matching selectors are deliberately mobile overrides.
    panel = css.split(".comparison-panel {", 2)[2].split("}", 1)[0]
    wrap = _block(css, ".comparison-table-wrap {", "}")
    assert "height:auto;" in panel
    assert "height:348px;" not in panel
    assert "overflow-x:hidden;" in wrap
    assert "overflow-y:visible;" in wrap
    assert "overflow:auto;" not in wrap


def test_comparison_desktop_tables_fit_panel_width_without_horizontal_scroll():
    css = _read("spot_v4_web/static/app.css")
    block = _block(css, ".trade-decision-table,", "}")
    assert ".rotation-source-table {" in block
    assert "width:100%;" in block
    assert "min-width:0 !important;" in block
    assert "table-layout:fixed;" in block
    assert "white-space:normal;" in css
    assert "overflow-wrap:anywhere;" in css


def test_comparison_rows_remain_bounded_by_read_models():
    js = _read("spot_v4_web/static/app.js")
    rotation = _block(js, "function renderRows(payload) {", "function readyPendingRows(payload)")
    decision = _block(js, "function decisionBoardView(payload) {", "function renderDecisionFilterState()")
    assert "const rows = validRows.slice(0, 10);" in rotation
    assert "return rows.slice(0,8);" in decision


def test_comparison_mobile_keeps_bounded_scroll_fallback():
    css = _read("spot_v4_web/static/app.css")
    assert "@media (max-width:620px)" in css
    assert "max-height:360px;" in css
    assert "overflow:auto;" in css
    assert "min-width:590px !important;" in css
    assert "min-width:640px !important;" in css


def test_market_mover_gainer_and_loser_body_rows_share_fixed_height():
    css = _read("spot_v4_web/static/app.css")
    assert ".mover-table tbody tr { height:27px; }" in css


def test_market_mover_both_sides_still_render_exact_top_10():
    js = _read("spot_v4_web/static/app.js")
    block = _block(js, "function renderMoverSide(rows, side, windowName, targetId) {", "function renderMarketMovers(payload) {")
    assert "const visible = (rows || []).slice(0, 10);" in block


def test_layout_fix_css_asset_is_versioned():
    html = _read("spot_v4_web/static/index.html")
    assert "/static/app.css?v=spot-p23-trading-lane-board-six-col-20261010-s5" in html
