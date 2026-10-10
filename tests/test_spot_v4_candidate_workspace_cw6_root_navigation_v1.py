from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def _assets():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    return html, js


def test_cw6_removes_candidate_detail_panel_from_root():
    html, _ = _assets()
    assert "candidate-detail-panel" not in html
    assert 'id="candidateDetailTitle"' not in html
    assert 'id="openCandidateWorkspaceBtn"' not in html
    assert 'id="showDetectionEvidenceBtn"' not in html
    assert 'id="showFullStructureBtn"' not in html
    assert 'id="showExtendedTargetsBtn"' not in html
    assert 'id="clearDetailBtn"' not in html
    assert 'id="copyDetailBtn"' not in html
    assert 'id="detail"' not in html


def test_cw6_all_candidate_context_rows_navigate_to_workspace():
    _, js = _assets()
    required = (
        'openCandidateWorkspace(row, "SONAR_CURRENT_PULSE")',
        'openCandidateWorkspace(row, "SONAR_RECENT_STRONG")',
        'openCandidateWorkspace(row, side === "gainer" ? "MARKET_GAINER" : "MARKET_LOSER")',
        'openCandidateWorkspace(c, "ROTATION_SOURCE")',
        'openCandidateWorkspace(row.plan,"READY_PENDING")',
        'openCandidateWorkspace(row.plan,"OPEN_PAPER_POSITION")',
        'openCandidateWorkspace(row.candidate,"DECISION_" + row.renderMode)',
        'openCandidateWorkspace(row.earlyEvidence,"EARLY_EVIDENCE")',
        'openCandidateWorkspace(s, "OPEN_PAPER_POSITION")',
        'openCandidateWorkspace(c, meta.source)',
        'openCandidateWorkspace(candidate, "ROTATION_REVIEW")',
    )
    for token in required:
        assert token in js


def test_cw6_workspace_url_preserves_symbol_and_presentation_source():
    _, js = _assets()
    block = js.split("function candidateWorkspaceUrl(selection)", 1)[1].split(
        "function syncCandidateWorkspaceButton", 1
    )[0]
    assert 'const source = String(selection?.source || "SEARCH");' in block
    assert 'const params = new URLSearchParams({ symbol, source });' in block
    # Observational rows never synthesize immutable READY identity.
    assert 'const exactPlanSource = source === "READY_PENDING" || source === "OPEN_PAPER_POSITION";' in block
    assert 'if (exactPlanSource) params.set("require_exact_identity", "1");' in block
    assert 'if (tupleComplete && (exactPlanSource || decisionSource)) {' in block
    assert 'return "/candidate?" + params.toString();' in block
    assert "function openCandidateWorkspace(row, source)" in block
    assert "window.location.assign(href);" in block


def test_cw6_root_load_no_longer_calls_removed_candidate_detail_dom():
    _, js = _assets()
    block = js.split("async function loadData(show=false)", 1)[1].split(
        "function horizonNum", 1
    )[0]
    assert "renderSelectedDetail();" not in block
    assert '$("detail")' not in block
    assert "setDeepActionButtonsDisabled" not in block
    assert '$("copyDetailBtn")' not in block
    assert '$("clearDetailBtn")' not in block


def test_cw6_dedicated_controls_still_stop_row_navigation():
    _, js = _assets()
    assert 'copyOne?.addEventListener("click", (ev) => {' in js
    assert 'tr.querySelector(".pin-toggle").addEventListener("click", (ev) => {' in js
    assert 'tr.querySelector(".active-copy").addEventListener("click", (ev) => {' in js
    assert js.count("ev.stopPropagation();") >= 3


def test_cw6_does_not_add_root_candle_preload_or_binance_browser_fetch():
    _, js = _assets()
    load = js.split("async function loadData(show=false)", 1)[1].split(
        "function horizonNum", 1
    )[0]
    assert "/api/v2/candidate-chart/" not in load
    lower = js.lower()
    assert "api.binance.com" not in lower
    assert "binance.vision" not in lower
    assert "wss://stream.binance" not in lower


def test_cw6_app_js_syntax():
    result = subprocess.run(
        ["node", "--check", str(ROOT / "spot_v4_web/static/app.js")],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
