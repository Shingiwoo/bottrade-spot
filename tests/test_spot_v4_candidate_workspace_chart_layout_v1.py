from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _assets():
    html = (ROOT / "spot_v4_web/static/candidate.html").read_text(encoding="utf-8")
    css = (ROOT / "spot_v4_web/static/candidate-workspace.css").read_text(encoding="utf-8")
    return html, css


def test_chart_layout_v1_uses_operator_geometry():
    _, css = _assets()
    block = css.split("/* Chart layout correction v1", 1)[1]
    assert 'grid-template-columns:minmax(300px,1fr) minmax(0,2fr);' in block
    assert 'grid-template-areas:' in block
    assert '"chart-a chart-c"' in block
    assert '"chart-b chart-c"' in block
    assert '[data-chart-slot="A"]' in block
    assert 'grid-area:chart-a;' in block
    assert '[data-chart-slot="B"]' in block
    assert 'grid-area:chart-b;' in block
    assert '[data-chart-slot="C"]' in block
    assert 'grid-area:chart-c;' in block


def test_chart_layout_v1_right_chart_spans_full_height():
    _, css = _assets()
    block = css.split("/* Chart layout correction v1", 1)[1]
    assert 'height:clamp(620px,72vh,860px);' in block
    assert '[data-chart-slot="C"] .candidate-chart-frame' in block
    assert 'min-height:500px;' in block
    assert 'flex:1 1 auto;' in block
    assert 'height:auto;' in block


def test_chart_layout_v1_mobile_remains_single_column():
    _, css = _assets()
    block = css.split("@media (max-width:1000px)", 1)[1]
    assert 'grid-template-columns:1fr;' in block
    assert 'height:auto;' in block
    assert 'grid-area:auto;' in block


def test_chart_layout_v1_defaults_and_controls_preserved():
    html, _ = _assets()
    assert 'data-chart-tf-label="A">5M</span>' in html
    assert 'data-chart-tf-label="B">15M</span>' in html
    assert 'data-chart-tf-label="C">1H</span>' in html
    assert html.count("data-chart-tf-trigger=") == 3
    assert html.count("data-chart-interval-option=") == 18


def test_chart_layout_v1_cache_busts_assets():
    html, _ = _assets()
    assert "/static/candidate-workspace.css?v=spot-p4p8-current-manual-review-m1-20261011" in html
    assert "/static/candidate-workspace.js?v=spot-p4p8-current-manual-review-m1-20261011" in html
