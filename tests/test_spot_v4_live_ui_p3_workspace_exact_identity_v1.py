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
        "signal_id":"BSP-A", "plan_hash":"HASH-A",
        "require_exact_identity":"1"
    }
    assert result["selectedQuery"]["generation_id"] == "GEN-Y"
    assert result["selectedQuery"]["plan_hash"] == "HASH-Y"
    assert "generation_id" not in result["symbolOnly"]


def test_p3_workspace_selected_plan_accepts_only_exact_identity():
    js = WORKSPACE.read_text(encoding="utf-8")
    snippet = "function workspaceSourcesFresh" + js.split(
        "function workspaceSourcesFresh", 1
    )[1].split("async function loadWorkspaceSymbol", 1)[0]
    script = snippet + """
const NOW=Date.parse("2026-10-09T06:05:00Z");
const fresh="2026-10-09T06:04:40Z";
const exact={opportunity_id:"OPP-X",generation_id:"GEN-A",signal_id:"BSP-A",plan_hash:"HASH-A"};
const current={symbol:"AAAUSDT",source_evaluated_at:fresh,bs:{source_evaluated_at:fresh},candidate_detail:{source_evaluated_at:fresh,identity:{symbol:"AAAUSDT",...exact}}};
const get=(payload,selected)=>workspaceSelectionIdentityMatches(payload,selected,NOW);
const cases={
 exact:get(current,exact),
 noExpectation:get(current,null),
 partialExact:get(current,{opportunity_id:"OPP-X"}),
 samePlan:get({...current,candidate_detail:{...current.candidate_detail,extended_targets:{available:true,plan_identity:exact}}},exact),
 mixedPlanGeneration:get({...current,candidate_detail:{...current.candidate_detail,extended_targets:{available:true,plan_identity:{...exact,generation_id:"GEN-OLD"}}}},exact),
 mixedPlanHash:get({...current,candidate_detail:{...current.candidate_detail,extended_targets:{available:true,plan_identity:{...exact,plan_hash:"HASH-OLD"}}}},exact),
 planSourceUnknown:get({...current,candidate_detail:{...current.candidate_detail,extended_targets:{available:true}}},exact),
 planSourceIncomplete:get({...current,candidate_detail:{...current.candidate_detail,extended_targets:{available:true,plan_identity:{opportunity_id:"OPP-X",generation_id:"GEN-A"}}}},exact),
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
    assert data["partialExact"] is False  # incomplete tuple can never prove canonical identity
    assert data["samePlan"] is True
    assert data["exactlyFiveMinutes"] is True
    assert all(value is False for key,value in data.items()
               if key not in {"exact","noExpectation","exactlyFiveMinutes","samePlan"})


def test_p3_workspace_stale_plan_never_renders_legacy_plan_and_search_resets():
    js = WORKSPACE.read_text(encoding="utf-8")
    assert "workspaceSelectionIdentityMatches(payload, expectedIdentity, Date.now(), requireExactIdentity)" in js
    assert '$("workspaceDetail").textContent = "Current BS identity or freshness does not verify the selected plan;' in js
    assert '$("openCandidateDetailBtn").disabled = true;' in js
    assert '$("armAlertBtn").disabled = true;' in js
    assert 'resetAllCharts("Charts blocked · selected generation changed.")' in js
    assert 'void loadWorkspaceSymbol(value, "SEARCH", {updateUrl:true})' in js
    assert 'void loadWorkspaceSymbol(initialSymbol, initialSource, {updateUrl:true, expectedIdentity, requireExactIdentity})' in js
    assert 'if (expectedIdentity?.[key]) params.set(key, String(expectedIdentity[key]));' in js


def test_p3_workspace_freshness_requires_source_root_bs_and_detail():
    js = WORKSPACE.read_text(encoding="utf-8")
    block = js.split("function workspaceSourcesFresh",1)[1].split(
        "function workspacePlanGeometryVerified",1
    )[0]
    assert 'fresh(payload?.source_evaluated_at)' in block
    assert 'fresh(payload?.bs?.source_evaluated_at)' in block
    assert 'fresh(payload?.candidate_detail?.source_evaluated_at)' in block
    assert 'nowMs - at <= 300000' in block
    assert 'at <= nowMs + 60000' in block


def test_p3_backend_workspace_separates_rotation_identity_from_paper_plan(monkeypatch):
    import spot_v4_web.app as appmod
    ready = {
        "symbol": "AAAUSDT", "opportunity_id": "OPP-PAPER",
        "generation_id": "GEN-PAPER", "signal_id": "BSP-PAPER",
        "plan_hash": "HASH-PAPER", "position_state": "READY",
        "entry_reference": 1.0, "invalid_below": 0.9,
        "targets": [{"level": 1, "label": "TP1", "price": 1.1, "return_pct": 10}],
    }
    payload = {
        "rotation_candidates": [
            {"symbol": "AAAUSDT", "opportunity_id": "OPP-ROTATION",
             "generation_id": "GEN-ROTATION"}
        ],
        "open_positions": [],
        "ready_pending_positions": [ready],
        "market_movers": {"rank_index": {}},
        "ui": {"source_evaluated_at": "2026-10-09T06:00:00Z"},
    }
    monkeypatch.setattr(appmod, "_snapshot_cached", lambda: payload)
    monkeypatch.setattr(appmod, "_sonar_latest_only_cached", lambda: {"rows": []})
    monkeypatch.setattr(appmod, "_sonar_recent_cached", lambda _: ({}, {}))
    detail = appmod._candidate_deep_detail_payload("AAAUSDT")
    assert detail["identity"]["opportunity_id"] == "OPP-ROTATION"
    assert detail["identity"]["generation_id"] == "GEN-ROTATION"
    assert detail["extended_targets"]["available"] is True
    assert detail["extended_targets"]["plan_identity"] == {
        "opportunity_id": "OPP-PAPER",
        "generation_id": "GEN-PAPER",
        "signal_id": "BSP-PAPER",
        "plan_hash": "HASH-PAPER",
    }


def test_p3_backend_workspace_does_not_invent_plan_identity_without_ready(monkeypatch):
    import spot_v4_web.app as appmod
    payload = {
        "rotation_candidates": [{"symbol":"AAAUSDT","opportunity_id":"OPP-X"}],
        "open_positions": [], "ready_pending_positions": [],
        "market_movers":{"rank_index":{}},
        "ui":{"source_evaluated_at":"2026-10-09T06:00:00Z"},
    }
    monkeypatch.setattr(appmod, "_snapshot_cached", lambda: payload)
    monkeypatch.setattr(appmod, "_sonar_latest_only_cached", lambda: {"rows": []})
    monkeypatch.setattr(appmod, "_sonar_recent_cached", lambda _: ({}, {}))
    detail = appmod._candidate_deep_detail_payload("AAAUSDT")
    assert detail["extended_targets"]["available"] is False
    assert detail["extended_targets"]["plan_identity"] is None



def test_p3_manual_workspace_never_renders_mixed_or_stale_plan_geometry():
    js = WORKSPACE.read_text(encoding="utf-8")
    block = "function workspaceSourcesFresh" + js.split(
        "function workspaceSourcesFresh", 1
    )[1].split("function renderCandidateDetail(", 1)[0]
    script = block + """
const NOW=Date.parse("2026-10-09T06:15:00Z");
const at="2026-10-09T06:14:40Z";
const expected={opportunity_id:"OPP-A",generation_id:"GEN-A",signal_id:"BSP-A",plan_hash:"HASH-A"};
const valid={symbol:"AAAUSDT",source_evaluated_at:at,bs:{source_evaluated_at:at},
 candidate_detail:{identity:{symbol:"AAAUSDT",...expected},source_evaluated_at:at,
 extended_targets:{available:true,plan_identity:{...expected},targets:[{label:"TP1",price:1.2}]}}};
const get=p=>workspacePlanGeometryVerified(p,NOW);
console.log(JSON.stringify({
 exact:get(valid),
 changedRotation:get({...valid,candidate_detail:{...valid.candidate_detail,
   identity:{...valid.candidate_detail.identity,generation_id:"GEN-B"}}}),
 sameSymbolOnly:get({...valid,candidate_detail:{...valid.candidate_detail,
   identity:{symbol:"AAAUSDT"}}}),
 mismatchedPlan:get({...valid,candidate_detail:{...valid.candidate_detail,
   extended_targets:{available:true,plan_identity:{...expected,plan_hash:"HASH-B"}}}}),
 sourceStale:get({...valid,source_evaluated_at:"2026-10-09T06:00:00Z"}),
 detailStale:get({...valid,candidate_detail:{...valid.candidate_detail,source_evaluated_at:null}}),
 missingPlanIdentity:get({...valid,candidate_detail:{...valid.candidate_detail,extended_targets:{available:true}}}),
 noCurrentPlan:get({...valid,candidate_detail:{...valid.candidate_detail,extended_targets:{available:false}}}),
 symbolMismatch:get({...valid,symbol:"BBBUSDT"})
}));
"""
    result = _run(script)
    assert result["exact"] is True
    assert all(value is False for key, value in result.items() if key != "exact")
    assert 'const verifiedPlan = workspacePlanGeometryVerified(payload);' in js
    assert 'const planHtml = verifiedPlan' in js
    assert '["Plan", verifiedPlan ? (payload?.bs?.current_plan || "AVAILABLE") : "NOT VERIFIED"]' in js
    assert 'CURRENT PLAN GEOMETRY = NOT VERIFIED' in js


def test_p3_workspace_observed_paper_targets_are_not_labeled_trade_authority():
    js = WORKSPACE.read_text(encoding="utf-8")
    assert "PAPER Plan Geometry · Read-only" in js
    assert "PAPER plan geometry · observational only. BS/BE ENTRY authorization NOT verified." in js
    assert "<h3>Current Canonical Plan</h3>" not in js
