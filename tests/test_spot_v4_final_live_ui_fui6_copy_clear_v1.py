from pathlib import Path
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def _assets():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    return html, js


def _block(js, start, end):
    return js.split(start, 1)[1].split(end, 1)[0]


def test_fui6_copy_header_and_sections_follow_v3_human_readable_contract():
    _, js = _assets()
    block = _block(js, "function candidateHumanReadableDetailText(selection) {", "function renderCandidateDetailV2")
    assert "BOTTRADE SPOT — CANDIDATE DETAIL" in block
    for label in (
        "01 CURRENT CONDITION",
        "02 SONAR / EARLY DETECTION",
        "03 CURRENT ACTIONABILITY",
        "04 NEXT CONDITION",
        "05 SIGNAL / TRADE PLAN",
        "06 RISK / TARGET / ROOM",
    ):
        assert label in block
    assert "JSON.stringify" not in block
    assert "Loaded: NO" not in block
    assert "Cache Identity:" not in block


def test_fui6_copy_uses_current_selection_only_and_never_stale_external_snapshot():
    _, js = _assets()
    context = _block(js, "function copyDetailCurrentContext(selection) {", "function copyDetailMarketFreshness")
    assert "currentExternalRow(selection)" in context
    assert "selectionIdentityMatches" in context
    assert "return null" in context
    assert "selection.row" not in context

    script = """
const state={payload:{}};
const currentExternalRow=s=>({symbol:s.symbol,opportunity_id:"NEW"});
const selectionIdentityMatches=(expected,row,source)=>false;
const rotationCandidateForSymbol=s=>null;
const currentRealPlan=p=>false;
const currentRealPlanForSymbol=s=>null;
""" + "function copyDetailCurrentContext(selection) {" + context + """
console.log(JSON.stringify(copyDetailCurrentContext({symbol:"AAAUSDT",external:true,source:"MARKET_GAINER",selectionIdentity:{opportunityId:"OLD"}})));
"""
    out = subprocess.run(["node", "-e", script], cwd=ROOT, capture_output=True, text=True, check=True)
    assert json.loads(out.stdout) is None


def test_fui6_copy_filters_missing_values_instead_of_placeholder_rows():
    _, js = _assets()
    helper = "function copyDetailValuePresent(value) {" + _block(
        js, "function copyDetailValuePresent(value) {", "function copyDetailCurrentContext"
    )
    assert 'value !== "—"' in helper
    assert 'value !== "-"' in helper

    script = helper + """
console.log(JSON.stringify([
  copyDetailValuePresent(null),
  copyDetailValuePresent(undefined),
  copyDetailValuePresent(""),
  copyDetailValuePresent("—"),
  copyDetailValuePresent("-"),
  copyDetailValuePresent(0),
  copyDetailValuePresent("READY")
]));
"""
    out = subprocess.run(["node", "-e", script], cwd=ROOT, capture_output=True, text=True, check=True)
    assert json.loads(out.stdout) == [False, False, False, False, False, True, True]

    block = _block(js, "function candidateHumanReadableDetailText(selection) {", "function renderCandidateDetailV2")
    assert "plan.fill_price != null" in block
    assert "plan.strategy_id || null" in block
    assert "plan.profile_id || null" in block
    assert "hasMfe && hasMae" in block


def test_fui6_copy_real_plan_and_geometry_sections_are_independently_gated():
    _, js = _assets()
    block = _block(js, "function candidateHumanReadableDetailText(selection) {", "function renderCandidateDetailV2")
    assert "if (detailPlanEvidenceSafe(plan)) {" in block
    assert "if (detailPlanEvidenceSafe(plan) && planHasValidGeometry(plan)) {" in block
    assert block.index("05 SIGNAL / TRADE PLAN") < block.index("06 RISK / TARGET / ROOM")


def test_fui6_copy_deep_output_includes_only_explicitly_loaded_section():
    _, js = _assets()
    block = _block(js, "function candidateHumanReadableDetailText(selection) {", "function renderCandidateDetailV2")
    assert "deepCached?.lastSection" in block
    assert 'deepSection === "detection"' in block
    assert 'deepSection === "structure"' in block
    assert 'deepSection === "targets"' in block
    assert "DEEP DETAIL — DETECTION EVIDENCE" in block
    assert "DEEP DETAIL — FULL STRUCTURE" in block
    assert "DEEP DETAIL — EXTENDED TARGETS" in block
    assert "Cache Identity:" not in block


def test_fui6_positive_target_geometry_required_for_ui_plan_geometry():
    _, js = _assets()
    block = _block(js, "function planHasValidGeometry(plan) {", "function detailSonarRow")
    assert "Number(target.price) > 0" in block


def test_fui6_clear_only_invalidates_selection_and_preserves_root_filters():
    _, js = _assets()
    block = "function clearCandidateSelection() {" + _block(
        js, "function clearCandidateSelection() {", "renderGlossary();"
    )
    for forbidden in ("state.moverWindow =", "state.decisionMode =", "state.decisionAction ="):
        assert forbidden not in block
    assert "renderHorizonDecisionModel" not in block
    assert "renderRotationReview" not in block

    script = """
const state={selected:{symbol:"AAAUSDT"},moverWindow:"4h",decisionMode:"ROTATION",decisionAction:"NEAR",payload:{}};
const calls=[];
const invalidateSelection=()=>{state.selected=null;calls.push("invalidate")};
const renderRows=x=>calls.push("rows");
const renderDecisionBoard=x=>calls.push("board");
const renderMarketMovers=x=>calls.push("movers");
const renderActiveRows=x=>calls.push("active");
const renderSelectedDetail=()=>calls.push("detail");
""" + block + """
clearCandidateSelection();
console.log(JSON.stringify({state,calls}));
"""
    out = subprocess.run(["node", "-e", script], cwd=ROOT, capture_output=True, text=True, check=True)
    data = json.loads(out.stdout)
    assert data["state"]["selected"] is None
    assert data["state"]["moverWindow"] == "4h"
    assert data["state"]["decisionMode"] == "ROTATION"
    assert data["state"]["decisionAction"] == "NEAR"
    assert data["calls"] == ["invalidate", "rows", "board", "movers", "active", "detail"]


def test_fui6_copy_handler_refuses_empty_stale_copy():
    # V4 uses the dedicated /candidate Workspace modal instead of the legacy
    # root inline copyDetailBtn. Preserve the original fail-closed intent.
    workspace = (ROOT / "spot_v4_web/static/candidate-workspace.js").read_text(encoding="utf-8")
    html = (ROOT / "spot_v4_web/static/candidate.html").read_text(encoding="utf-8")
    assert html.count('id="copyCandidateDetailBtn"') == 1
    assert "function candidateWorkspaceCopyText(payload, nowMs=Date.now())" in workspace
    assert "workspaceSourcesFresh(payload, nowMs)" in workspace
    assert "workspacePlanGeometryVerified(payload, nowMs)" in workspace
    assert 'workspaceState.detailCopyVersion === token' in workspace
    assert 'token === workspaceState.requestVersion' in workspace
    assert 'workspaceState.detailForCopy = null;' in workspace
    assert 'if (!text || $("candidateDetailModal")?.hidden)' in workspace
    assert 'void copyCandidateWorkspaceDetail();' in workspace


def test_fui6_asset_versioned():
    html, _ = _assets()
    assert "/static/app.js?v=spot-p23-trading-lane-board-six-col-20261010-s5" in html
