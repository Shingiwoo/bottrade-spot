from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _assets():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    css = (ROOT / "spot_v4_web/static/app.css").read_text(encoding="utf-8")
    return html, js, css


def test_fui2a_one_screen_comparison_order_and_identity_are_explicit():
    html, _, _ = _assets()
    movers = html.index('Market Movers · Gainer / Loser')
    primary = html.index('<h2>Four Priority Candidates</h2>')
    decision = html.index('<h2>Trade Decision Board <span')
    rotation = html.index('<h2>Rotation Candidates</h2>')
    paper = html.index('<h2>Open PAPER Positions</h2>')
    assert movers < primary < decision < rotation < paper
    assert 'class="alert-focused-grid ops-trio"' in html
    assert html.count('class="panel mover-panel"') == 1
    assert html.count('class="comparison-row candidate-workflow-stack"') == 2
    assert 'class="comparison-row candidate-workflow-stack"' in html
    assert "Pilih gaya trading, baca alasan dan kondisi berikutnya." in html
    assert "Hanya rencana BS dengan identitas current terverifikasi" in html
    assert "Full-width detailed source candidate view." in html
    assert "Broader current BS/Fresh Rotation pool" in html
    workspace = (ROOT / "spot_v4_web/static/candidate.html").read_text(encoding="utf-8")
    assert 'id="candidateDetailModal"' in workspace
    assert 'id="workspaceDetail"' in workspace
    assert 'id="candidateDetailTitle"' not in html

def test_fui2a_shell_is_preserved_and_activated_only_by_fui2b_read_model():
    html, js, _ = _assets()
    assert 'id="decisionBoardRows"' in html
    assert 'data-decision-lane="FAST"' in html
    assert 'data-decision-lane="MEDIUM"' in html
    assert 'data-decision-lane="SWING"' in html
    assert 'data-decision-mode="ROTATION"' not in html
    assert 'data-decision-action="ENTRY"' in html
    decision_shell = html.split('class="decision-filter-shell"', 1)[1].split('class="table-wrap comparison-table-wrap"', 1)[0]
    assert "disabled>" not in decision_shell
    assert "function decisionBoardView(payload)" in js
    assert "function renderDecisionBoard(payload)" in js


def test_fui2a_rotation_source_table_is_compact_and_bounded():
    html, js, _ = _assets()
    for heading in ("Coin", "Score", "Stage / Status", "Flow", "Freshness", "Move / Room"):
        assert f"<th>{heading}</th>" in html
    for removed in ("D1 / EMA50", "RS24/BTC", "RS7/BTC", "Taker Buy"):
        assert f"<th>{removed}</th>" not in html

    block = js.split("function renderRows(payload)", 1)[1].split("function renderActiveRows(payload)", 1)[0]
    assert ".slice(0, 10)" in block
    assert "change_1h_pct" in block
    assert "change_4h_pct" in block
    assert "room_to_30d_high_pct" in block
    assert 'openCandidateWorkspace(c, "ROTATION_SOURCE")' in block
    assert 'rotationSourceStatus' in block


def test_fui2a_desktop_stack_expands_full_width_without_internal_scroll():
    _, _, css = _assets()
    assert ".comparison-row {" in css
    assert "grid-template-columns:minmax(0,1fr);" in css
    assert ".candidate-workflow-stack > .comparison-panel {" in css
    assert ".comparison-panel {" in css
    assert "height:auto;" in css
    assert ".comparison-table-wrap {" in css
    assert "overflow-x:hidden;" in css
    assert "overflow-y:visible;" in css
    assert ".trade-decision-table," in css
    assert ".rotation-source-table {" in css
    assert "min-width:0 !important;" in css
    assert "table-layout:fixed;" in css
    assert ".mover-panel .mover-grid .table-wrap {" in css
    assert "max-height:none;" in css
    assert "overflow-y:visible;" in css
    assert "max-height:320px;" in css
    assert "@media (max-width:1100px)" in css


def test_fui2a_keeps_old_diagnostic_tables_absent_from_root():
    html, _, _ = _assets()
    for text in (
        "Sonar · Current Pulse Top 8",
        "Sonar · Recent Strong Detections",
        "Decision Horizons",
        "FAST · NEXT 15–60 MIN",
        "MEDIUM · NEXT 2–8 HOURS",
        "HOLD / FRESH TODAY · 8–24H",
        "Rotation / Replacement Review",
    ):
        assert text not in html


def test_fui2a_assets_are_versioned():
    html, _, _ = _assets()
    assert "/static/app.js?v=spot-p23-trading-lane-board-six-col-20261010-s5" in html
    assert "/static/app.css?v=spot-p23-trading-lane-board-six-col-20261010-s5" in html
