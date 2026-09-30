from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_live_root_removes_only_redundant_observation_monitoring_card():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    assert "<h2>Observation Monitoring</h2>" not in html
    assert "Buka Observation" not in html
    assert 'href="/observation"' in html
    assert "Open PAPER Positions" in html
    assert "<h2>Candidate Detail</h2>" in html


def test_ui1_shared_selection_shell_covers_live_surfaces_without_new_authority():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    css = (ROOT / "spot_v4_web/static/app.css").read_text(encoding="utf-8")

    assert 'id="clearDetailBtn"' in html
    assert 'function selectExternalCandidate(row, source)' in js
    assert 'selectExternalCandidate(row, "SONAR_CURRENT_PULSE")' in js
    assert 'side === "gainer" ? "MARKET_GAINER" : "MARKET_LOSER"' in js
    assert 'selectExternalCandidate(s, "OPEN_PAPER_POSITION")' in js
    assert 'function clearCandidateSelection()' in js
    assert 'state.moverWindow = button.dataset.moverWindow || "1h"' in js
    assert 'window.location.href = "/sonar"' not in js
    assert "Selection shell only — tidak membuat Entry / SL / TP / READY baru." in js
    assert ".live-sonar-row.selected" in css


def test_ui1_external_selection_refreshes_detail_without_becoming_rotation_authority():
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    assert 'if (state.selected && !state.selected.external)' in js
    assert 'currentExternalRow(state.selected) || state.selected.row' in js
    assert 'Current BS Candidate</span><strong>NOT IN CURRENT ROTATION BOARD' in js
    assert 'source="ROTATION"' in js
