from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_live_root_removes_only_redundant_observation_monitoring_card():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    workspace = (ROOT / "spot_v4_web/static/candidate.html").read_text(encoding="utf-8")
    assert "<h2>Observation Monitoring</h2>" not in html
    assert "Buka Observation" not in html
    assert 'href="/observation"' in html
    assert "Open PAPER Positions" in html
    assert 'id="candidateDetailTitle"' not in html
    assert 'id="candidateDetailModal"' in workspace
    assert 'aria-modal="true"' in workspace
    assert 'id="workspaceDetail"' in workspace

def test_ui1_shared_selection_shell_covers_live_surfaces_without_new_authority():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    workspace = (ROOT / "spot_v4_web/static/candidate.html").read_text(encoding="utf-8")
    workspace_js = (ROOT / "spot_v4_web/static/candidate-workspace.js").read_text(encoding="utf-8")
    assert 'id="navMenu"' in html
    assert 'id="candidateDetailModal"' in workspace
    assert 'id="copyCandidateDetailBtn"' in workspace
    assert 'function openCandidateWorkspace(row, source)' in js
    for source in ('"SONAR_CURRENT_PULSE"', '"MARKET_GAINER"', '"MARKET_LOSER"', '"ROTATION_SOURCE"', '"OPEN_PAPER_POSITION"'):
        assert source in js
    assert 'function workspaceSelectionIdentityMatches(' in workspace_js
    assert 'function workspacePlanGeometryVerified(' in workspace_js
    assert 'const exactPlanSource = source === "READY_PENDING" || source === "OPEN_PAPER_POSITION"' in js
    assert 'if (exactPlanSource) params.set("require_exact_identity", "1")' in js
    assert 'window.location.assign(href)' in js
    assert 'window.location.href = "/sonar"' not in js

def test_ui1_external_selection_refreshes_detail_without_becoming_rotation_authority():
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    assert "function reconcileSelectedCurrentRow()" in js
    assert "currentExternalRow(selected)" in js
    assert "selectionIdentityMatches" in js
    assert "invalidateSelection();" in js
    assert "currentExternalRow(state.selected) || state.selected.row" not in js
    assert 'renderCandidateDetailV2(null, source' in js
    assert 'source="ROTATION"' in js
