from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "spot_v4_web/static/index.html"
JS = ROOT / "spot_v4_web/static/app.js"
CSS = ROOT / "spot_v4_web/static/app.css"


def test_k3_live_funnel_shell_is_present_and_primary4_is_focal():
    html = INDEX.read_text(encoding="utf-8")
    assert 'id="primary4Grid"' in html
    assert 'id="windowContextDetail"' in html
    assert 'id="reconciliationGroupRows"' in html
    assert 'data-quick-lens="BEST_NOW"' in html
    assert 'data-quick-lens="NEAR_ENTRY"' in html
    assert 'data-quick-lens="ONE_BLOCKER"' in html
    assert 'data-quick-lens="MULTI_SOURCE"' in html
    assert 'data-quick-lens="NON_CHASE"' in html
    assert 'data-quick-lens="EXTERNAL_LEAD"' in html
    # FPI-6 operator layout intentionally moves Live Alert + Focused Positions
    # above the Primary-4 funnel so the newest alarms/manual positions are visible
    # without scrolling.
    assert html.index('id="customSignalRows"') < html.index('id="focusedPositionRows"')
    assert html.index('id="focusedPositionRows"') < html.index('id="primary4Grid"')
    assert "/static/app.css?v=" in html
    assert "/static/app.js?v=" in html


def test_k3_uses_frozen_wib_priors_without_hard_gate_semantics():
    js = JS.read_text(encoding="utf-8")
    for value in (
        'code: "A", start: 6, end: 9',
        'code: "B", start: 12, end: 15',
        'code: "C", start: 18, end: 21',
        'code: "D", start: 21, end: 24',
    ):
        assert value in js
    assert "historical operator context only" in js
    assert "outside A–D is not NO-TRADE" in js
    assert "A–D >=10% continuation 33.4% vs 27.9% other hours" in js


def test_k3_consumes_existing_live_root_only_and_does_not_add_market_fetcher():
    js = JS.read_text(encoding="utf-8")
    assert "function renderLiveFunnel(payload)" in js
    assert "payload?.candidate_reconciliation?.rows" in js
    assert "payload?.market_reference || {}" in js
    assert "payload?.rotation_candidates" in js
    # K3 rendering is invoked from the existing /api/v3/live-root load path.
    assert 'fetch("/api/v3/live-root"' in js
    k3_start = js.index("function renderWindowContext(payload)")
    k3_end = js.index("function primaryRowForSlot")
    window_context = js[k3_start:k3_end]
    assert "fetch(" not in window_context


def test_k3_quick_lens_is_presentation_only_and_does_not_hide_primary_slots():
    js = JS.read_text(encoding="utf-8")
    assert "function quickLensMatches(row, payload)" in js
    assert 'verifiedNearForPresentation(row, payload)' in js
    assert 'if (lens === "NEAR_ENTRY" && !verifiedNearForPresentation(row, payload)) return false;' in js
    assert "Primary-4 dimmed, not removed." in js
    assert 'card.classList.add("lens-dim")' in js
    assert "renderLiveFunnel(state.payload || {})" in js
    assert "decision_authority" not in js[js.index("function quickLensMatches"):js.index("function renderWindowContext")]


def test_k3_preserves_exact_opportunity_handoff_to_candidate_workspace():
    js = JS.read_text(encoding="utf-8")
    # P3 passes the exact tuple only when complete; discovery rows must
    # never produce synthetic READY identity from a partial opportunity ID.
    assert 'const params = new URLSearchParams({ symbol, source });' in js
    assert 'opportunity_id: selection?.opportunity_id || selection?.opportunityId || identity.opportunity_id || identity.opportunityId' in js
    assert 'const tupleComplete = Object.values(values).every(value => String(value || "").trim());' in js
    assert 'if (tupleComplete && (exactPlanSource || decisionSource)) {' in js
    assert 'if (exactPlanSource) params.set("require_exact_identity", "1");' in js
    assert 'openCandidateWorkspace(row, "PRIMARY4")' in js
    assert 'openCandidateWorkspace(row, "RECONCILIATION_"' in js


def test_k3_mobile_cards_and_grouping_css_exist():
    css = CSS.read_text(encoding="utf-8")
    assert ".primary4-grid" in css
    assert ".primary-candidate-card" in css
    assert ".reconciliation-group-rows" in css
    assert "@media (max-width: 680px)" in css
