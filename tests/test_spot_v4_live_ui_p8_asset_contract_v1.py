"""V4 roots share an exact global CSS source generation.

Only frozen cache-bust assertions migrate; all substantive historical test
expectations still run independently.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = "spot-p4p8-historical-timeline-s6-20261011"


def test_root_and_workspace_share_current_global_css_version():
    root = (ROOT/"spot_v4_web/static/index.html").read_text()
    workspace = (ROOT/"spot_v4_web/static/candidate.html").read_text()
    for html in (root, workspace):
        assert html.count(f"/static/app.css?v={VERSION}") == 1
        assert html.count("/static/app.css?v=") == 1
        assert "/static/app.css?v=10a41" not in html
    assert root.count(f"/static/app.js?v={VERSION}") == 1
    assert root.count("/static/app.js?v=") == 1
    assert workspace.count("/static/candidate-workspace.js?v=spot-p4p8-current-manual-review-m1-20261011") == 1


def test_asset_change_preserves_v4_markers_and_original_navigation():
    root = (ROOT/"spot_v4_web/static/index.html").read_text()
    workspace = (ROOT/"spot_v4_web/static/candidate.html").read_text()
    assert root.count('class="alert-focused-grid ops-trio"') == 1
    assert root.count('class="panel mover-panel"') == 1
    assert root.index('class="panel mover-panel"') < root.index('id="primary4Grid"')
    assert root.index('id="primary4Grid"') < root.index('class="panel comparison-panel trade-decision-panel"')
    for lane in ("FAST","MEDIUM","SWING"):
        assert f'data-decision-lane="{lane}"' in root
    assert 'id="gainerCopyAll"' in root and 'id="loserCopyAll"' in root
    assert 'id="candidateSearchInput"' in workspace
    assert 'id="openCandidateDetailBtn"' in workspace
    assert 'id="armAlertBtn"' in workspace
