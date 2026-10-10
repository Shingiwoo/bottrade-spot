from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_market_mover_renderer_is_bounded_to_top_10_each_side():
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    block = js.split("function renderMoverSide(rows, side, windowName, targetId) {", 1)[1].split(
        "function renderMarketMovers(payload) {", 1
    )[0]
    assert "const visible = (rows || []).slice(0, 10);" in block


def test_market_mover_desktop_shows_all_top_10_without_vertical_height_cap():
    css = (ROOT / "spot_v4_web/static/app.css").read_text(encoding="utf-8")
    rule = css.split(".mover-panel .mover-grid .table-wrap {", 1)[1].split("}", 1)[0]
    assert "max-height:none;" in rule
    assert "overflow-y:visible;" in rule
    assert "max-height:220px;" not in rule


def test_market_mover_mobile_remains_bounded_and_scrollable():
    css = (ROOT / "spot_v4_web/static/app.css").read_text(encoding="utf-8")
    expected = """@media (max-width:900px) {
  .mover-panel .mover-grid .table-wrap {
    max-height:320px;
    overflow-y:auto;
  }
}"""
    assert expected in css


def test_market_mover_css_asset_version_bumped():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    assert "/static/app.css?v=spot-p23-trading-lane-board-six-col-20261010-s5" in html
