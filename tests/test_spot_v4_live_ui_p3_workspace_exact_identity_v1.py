"""P3 fail-closed cross-page identity continuity, without entry/alert mutation."""
from pathlib import Path
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]
LIVE = ROOT / "spot_v4_web/static/app.js"
WORKSPACE = ROOT / "spot_v4_web/static/candidate-workspace.js"


def _run(script):
    proc = subprocess.run(["node", "-e", script], cwd=ROOT, check=True,
                          capture_output=True, text=True)
    return json.loads(proc.stdout)


def test_p3_board_to_workspace_preserves_full_readonly_plan_identity():
    js = LIVE.read_text(encoding="utf-8")
    snippet = "function candidateWorkspaceUrl" + js.split(
        "function candidateWorkspaceUrl", 1
    )[1].split("function openCandidateWorkspace", 1)[0]
    script = snippet + """
const plan={symbol:"AAAUSDT",source:"READY_PENDING", opportunity_id:"OPP-X",
 generation_id:"GEN-A",signal_id:"BSP-A",plan_hash:"HASH-A"};
const url=candidateWorkspaceUrl(plan);
const params=new URLSearchParams(url.split("?")[1]);
const selected=candidateWorkspaceUrl({symbol:"AAAUSDT",source:"DECISION_FAST",
 selectionIdentity:{opportunityId:"OPP-Y",generationId:"GEN-Y",signalId:"BSP-Y",planHash:"HASH-Y"}});
const selectedQuery=Object.fromEntries(new URLSearchParams(selected.split("?")[1]));
console.log(JSON.stringify({path:url.split("?")[0],params:Object.fromEntries(params),
 selectedQuery, symbolOnly:candidateWorkspaceUrl({symbol:"AAAU​SDT".replace("​","")})}));
"""
    result = _run(script)
    assert result["path"] == "/candidate"
    assert result["params"] == {
        "symbol":"AAAUSDT", "source":"READY_PENDING",
        "opportunity_id":"OPP-X", "generation_id":"GEN-A",
        "signal_id":"BSP-A", "plan_hash":"HASH-A"
    }
    assert result["selectedQuery"]["generation_id"] == "GEN-Y"
    assert result["selectedQuery"]["plan_hash"] == "HASH-Y"
    assert "generation_id" not in result["symbolOnly"]


def test_p3_workspace_selected_plan_accepts_only_exact_identity():
    js = WORKSPACE.read_text(encoding="utf-8")
    snippet = "function workspaceSelectionIdentityMatches" + js.split(
        "function workspaceSelectionIdentityMatches", 1
    )[1].split("async function loadWorkspaceSymbol", 1)[0]
    script = snippet + """
const NOW=Date.parse("2026-10-09T06:05:00Z");
const fresh="2026-10-09T06:04:40Z";
const exact={opportunity_id:"OPP-X",generation_id:"GEN-A",signal_id:"BSP-A",plan_hash:"HASH-A"};
const current={source_evaluated_at:fresh,bs:{source_evaluated_at:fresh},candidate_detail:{source_evaluated_at:fresh,identity:exact}};
const get=(payload,selected)=>workspaceSelectionIdentityMatches(payload,selected,NOW);
const cases={
 exact:get(current,exact),
 noExpectation:get(current,null),
 partialExact:get(current,{opportunity_id:"OPP-X"}),
 changedOpportunity:get(current,{...exact,opportunity_id:"OPP-NEW"}),
 changedGeneration:get(current,{...exact,generation_id:"GEN-NEW"}),
 changedSignal:get(current,{...exact,signal_id:"BSP-NEW"}),
 changedHash:get(current,{...exact,plan_hash:"HASH-NEW"}),
 missingIdentity:get({candidate_detail:{}},exact),
 blankIdentity:get({candidate_detail:{identity:{}}},exact),
 noDetail:get({},exact),
 onlySymbol:get({symbol:"AAAUSDT"},exact),
 nullPayload:get(null,exact),
 staleRoot:get({...current,source_evaluated_at:"2026-10-09T05:30:00Z"},exact),
 staleBs:get({...current,bs:{source_evaluated_at:"2026-10-09T05:30:00Z"}},exact),
 staleDetail:get({...current,candidate_detail:{...current.candidate_detail,source_evaluated_at:"2026-10-09T05:30:00Z"}},exact),
 missingTimestamp:get({...current,source_evaluated_at:null},exact),
 futureRoot:get({...current,source_evaluated_at:"2026-10-09T06:10:00Z"},exact),
 exactlyFiveMinutes:get({...current,source_evaluated_at:"2026-10-09T06:00:00Z",bs:{source_evaluated_at:"2026-10-09T06:00:00Z"},candidate_detail:{...current.candidate_detail,source_evaluated_at:"2026-10-09T06:00:00Z"}},exact)
};
console.log(JSON.stringify(cases));
"""
    data = _run(script)
    assert data["exact"] is True
    assert data["noExpectation"] is True
    assert data["partialExact"] is True
    assert data["exactlyFiveMinutes"] is True
    assert all(value is False for key,value in data.items()
               if key not in {"exact","noExpectation","partialExact","exactlyFiveMinutes"})


def test_p3_workspace_stale_plan_never_renders_legacy_plan_and_search_resets():
    js = WORKSPACE.read_text(encoding="utf-8")
    assert "workspaceSelectionIdentityMatches(payload, expectedIdentity)" in js
    assert '$("workspaceDetail").textContent = "Current BS identity or freshness does not verify the selected plan;' in js
    assert '$("openCandidateDetailBtn").disabled = true;' in js
    assert '$("armAlertBtn").disabled = true;' in js
    assert 'resetAllCharts("Charts blocked · selected generation changed.")' in js
    assert 'void loadWorkspaceSymbol(value, "SEARCH", {updateUrl:true})' in js
    assert 'void loadWorkspaceSymbol(initialSymbol, initialSource, {updateUrl:true, expectedIdentity})' in js
    assert 'if (expectedIdentity?.[key]) params.set(key, String(expectedIdentity[key]));' in js


def test_p3_workspace_freshness_requires_source_root_bs_and_detail():
    js = WORKSPACE.read_text(encoding="utf-8")
    block = js.split("function workspaceSelectionIdentityMatches",1)[1].split(
        "async function loadWorkspaceSymbol",1
    )[0]
    assert 'fresh(payload?.source_evaluated_at)' in block
    assert 'fresh(payload?.bs?.source_evaluated_at)' in block
    assert 'fresh(payload?.candidate_detail?.source_evaluated_at)' in block
    assert 'nowMs - received <= 300000' in block
    assert 'received <= nowMs + 60000' in block
