from pathlib import Path
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def _assets():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    return html, js


def test_fui3_operator_surfaces_route_to_candidate_workspace_after_cw6():
    _, js = _assets()
    assert 'openCandidateWorkspace(row, side === "gainer" ? "MARKET_GAINER" : "MARKET_LOSER")' in js
    assert 'openCandidateWorkspace(c, "ROTATION_SOURCE")' in js
    assert 'openCandidateWorkspace(s, "OPEN_PAPER_POSITION")' in js
    assert 'openCandidateWorkspace(row.plan,"READY_PENDING")' in js
    assert 'openCandidateWorkspace(row.plan,"OPEN_PAPER_POSITION")' in js
    assert 'openCandidateWorkspace(row.candidate,"DECISION_" + row.renderMode)' in js
    assert 'openCandidateWorkspace(row.earlyEvidence,"EARLY_EVIDENCE")' in js
    assert 'openCandidateWorkspace(row, "SONAR_CURRENT_PULSE")' in js
    assert 'openCandidateWorkspace(row, "SONAR_RECENT_STRONG")' in js
    assert 'openCandidateWorkspace(c, meta.source)' in js
    assert 'openCandidateWorkspace(candidate, "ROTATION_REVIEW")' in js
    assert 'window.location.assign(href);' in js


def test_fui3_dedicated_row_controls_do_not_trigger_selection():
    _, js = _assets()
    assert 'copyOne?.addEventListener("click", (ev) => {' in js
    assert 'tr.querySelector(".pin-toggle").addEventListener("click", (ev) => {' in js
    assert 'tr.querySelector(".active-copy").addEventListener("click", (ev) => {' in js
    # all dedicated controls must stop the row click before their own action
    assert js.count("ev.stopPropagation();") >= 3


def test_fui3_selection_identity_contains_current_opportunity_generation_and_plan_identity():
    _, js = _assets()
    block = js.split("function selectionIdentity(row, source)", 1)[1].split("function selectionSourceLabel", 1)[0]
    for token in (
        "symbol:",
        "opportunityId:",
        "generationId:",
        "signalId:",
        "planHash:",
        "viewContext:",
        "selectionVersion",
    ):
        assert token in block


def test_fui3_selection_identity_rejects_same_symbol_new_opportunity_generation_and_mover_window():
    _, js = _assets()
    helpers = "function selectionIdentity(row, source)" + js.split(
        "function selectionIdentity(row, source)", 1
    )[1].split("function deepPayloadMatchesSelection", 1)[0]
    script = """
const state={moverWindow:"1h"};
""" + helpers + """
const base={symbol:"AAAUSDT",opportunity_id:"OPP-1",generation_id:"GEN-1",signal_id:"SIG-1",plan_hash:"PLAN-1"};
const expected=selectionIdentity(base,"ROTATION_SOURCE");
const same=selectionIdentityMatches(expected,{...base},"ROTATION_SOURCE");
const newOpp=selectionIdentityMatches(expected,{...base,opportunity_id:"OPP-2"},"ROTATION_SOURCE");
const newGen=selectionIdentityMatches(expected,{...base,generation_id:"GEN-2"},"ROTATION_SOURCE");
const moverExpected=selectionIdentity({symbol:"AAAUSDT"},"MARKET_GAINER");
state.moverWindow="4h";
const newWindow=selectionIdentityMatches(moverExpected,{symbol:"AAAUSDT"},"MARKET_GAINER");
console.log(JSON.stringify({same,newOpp,newGen,newWindow}));
"""
    result = subprocess.run(["node", "-e", script], cwd=ROOT, capture_output=True, text=True, check=True)
    data = json.loads(result.stdout)
    assert data == {"same": True, "newOpp": False, "newGen": False, "newWindow": False}


def test_fui3_payload_refresh_reconciles_current_row_and_clears_stale_selection():
    _, js = _assets()
    block = js.split("function reconcileSelectedCurrentRow()", 1)[1].split("function selectionSourceLabel", 1)[0]
    assert "currentExternalRow(selected)" in block
    assert "rotationSourceRows(state.payload || {})" in block
    assert "selectionIdentityMatches" in block
    assert "invalidateSelection();" in block
    load = js.split("async function loadData(show=false)", 1)[1].split("function horizonNum", 1)[0]
    assert "state.payload = payload;" in load
    assert "reconcileSelectedCurrentRow();" in load


def test_fui3_external_detail_never_falls_back_to_stale_snapshot():
    _, js = _assets()
    block = js.split("function renderSelectedDetail()", 1)[1].split("function clearCandidateSelection", 1)[0]
    assert "currentExternalRow(state.selected)" in block
    assert "selectionIdentityMatches" in block
    assert "invalidateSelection();" in block
    assert "state.selected.row" not in block


def test_fui3_sonar_async_response_requires_request_seq_selection_version_and_symbol():
    _, js = _assets()
    block = js.split("async function loadCandidateSonar(symbol)", 1)[1].split("function selectCandidate", 1)[0]
    assert "const selectionVersion = state.selectionVersion;" in block
    assert "requestSeq !== state.detailRequestSeq" in block
    assert "selectionVersion !== state.selectionVersion" in block
    assert "state.selected?.symbol !== symbol" in block
    assert "selectionIdentityMatches" in block
    assert "selected.row" not in block


def test_fui3_deep_detail_requires_selection_version_and_identity():
    _, js = _assets()
    cache = js.split("function currentDeepDetail(symbol)", 1)[1].split("function cancelDeepDetailRequest", 1)[0]
    assert "deepPayloadMatchesSelection(state.selected, cached.payload)" in cache

    block = js.split("async function loadCandidateDeepDetail(section)", 1)[1].split(
        "function candidateHumanReadableDetailText", 1
    )[0]
    assert "const selectionVersion = state.selectionVersion;" in block
    assert "selectionVersion !== state.selectionVersion" in block
    assert "deepPayloadMatchesSelection(state.selected, payload)" in block
    assert "payload.source_evaluated_at !== currentSource" in block


def test_fui3_clear_invalidates_async_selection_version_and_deep_request():
    _, js = _assets()
    assert "function nextSelectionVersion()" in js
    assert "state.selectionVersion += 1;" in js
    invalidate = js.split("function invalidateSelection()", 1)[1].split("function reconcileSelectedCurrentRow", 1)[0]
    assert "nextSelectionVersion();" in invalidate
    assert "cancelDeepDetailRequest();" in invalidate
    assert "state.selected = null;" in invalidate
    clear = js.split("function clearCandidateSelection()", 1)[1].split("renderGlossary();", 1)[0]
    assert "invalidateSelection();" in clear


def test_fui3_assets_versioned():
    html, _ = _assets()
    assert "/static/app.js?v=spot-p23-trading-lane-board-six-col-20261010-s5" in html
