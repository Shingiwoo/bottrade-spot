from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _assets():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    css = (ROOT / "spot_v4_web/static/app.css").read_text(encoding="utf-8")
    return html, css


def test_cw1_root_surfaces_are_stacked_full_width_and_ordered():
    html, css = _assets()
    decision = html.index("<h2>Trade Decision Board</h2>")
    rotation = html.index("<h2>Rotation Candidates</h2>")
    paper = html.index("<h2>Open PAPER Positions</h2>")
    detail = html.index('id="candidateDetailTitle"')
    assert decision < rotation < paper < detail
    assert 'class="comparison-row candidate-workflow-stack"' in html
    assert "grid-template-columns:minmax(0,1fr);" in css
    assert "grid-template-columns:minmax(0,1fr) minmax(0,1fr);" not in css
    assert ".candidate-workflow-stack > .comparison-panel {" in css


def test_cw1_is_presentation_only_and_does_not_start_cw2_or_charts():
    html, css = _assets()
    assert "Full-width decision surface." in html
    assert "Full-width detailed source candidate view." in html
    assert 'id="candidateDetailTitle"' in html
    assert "/candidate?symbol=" not in html
    assert "candlestick" not in html.lower()
    assert "kline" not in html.lower()
    assert "candidate-workspace-chart" not in css.lower()
