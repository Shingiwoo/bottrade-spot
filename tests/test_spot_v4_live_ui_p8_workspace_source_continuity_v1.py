"""P8 cross-page source identity: discovery observation != exact PAPER/READY plan."""
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
ROOT_JS = (ROOT / "spot_v4_web/static/app.js")
WORKSPACE_JS = (ROOT / "spot_v4_web/static/candidate-workspace.js")


def run_js(source):
    result = subprocess.run(["node", "-e", source], cwd=ROOT, capture_output=True,
                            text=True, check=True)
    return json.loads(result.stdout)


def test_cross_page_navigation_does_not_promote_rotation_or_movers_to_plan():
    js = ROOT_JS.read_text(encoding="utf-8")
    func = "function candidateWorkspaceUrl" + js.split(
        "function candidateWorkspaceUrl", 1
    )[1].split("function openCandidateWorkspace", 1)[0]
    out = run_js(func + r'''
const exact={symbol:"AAAUSDT",opportunity_id:"OPP",generation_id:"GEN",signal_id:"SIG",plan_hash:"HASH"};
const query=x=>Object.fromEntries(new URLSearchParams(candidateWorkspaceUrl(x).split("?")[1]));
const results={
 ready:query({...exact,source:"READY_PENDING"}),
 open:query({...exact,source:"OPEN_PAPER_POSITION"}),
 partialReady:query({...exact,signal_id:null,source:"READY_PENDING"}),
 rotation:query({...exact,source:"ROTATION_SOURCE"}),
 review:query({...exact,source:"ROTATION_REVIEW"}),
 mover:query({...exact,source:"MARKET_GAINER"}),
 loser:query({...exact,source:"MARKET_LOSER"}),
 partialDecision:query({...exact,generation_id:null,source:"DECISION_FAST"}),
 exactDecision:query({...exact,source:"DECISION_FAST"}),
 symbolOnly:query({symbol:"AAAUSDT",source:"FOCUSED_POSITION"}),
 invalid:candidateWorkspaceUrl({symbol:"NOT/USDT",source:"READY_PENDING"}),
 blank:candidateWorkspaceUrl({symbol:"",source:"READY_PENDING"})
};
console.log(JSON.stringify(results));
''')
    assert out["ready"]["require_exact_identity"] == "1"
    assert out["open"]["require_exact_identity"] == "1"
    for source in ("ready", "open"):
        assert all(out[source][key] == value for key, value in (
            ("opportunity_id", "OPP"), ("generation_id", "GEN"),
            ("signal_id", "SIG"), ("plan_hash", "HASH")))
    assert out["partialReady"] == {
        "symbol": "AAAUSDT", "source": "READY_PENDING",
        "require_exact_identity": "1"}
    for source in ("rotation", "review", "mover", "loser", "partialDecision"):
        assert "opportunity_id" not in out[source]
        assert "generation_id" not in out[source]
        assert "plan_hash" not in out[source]
        assert out[source]["symbol"] == "AAAUSDT"
    assert out["exactDecision"]["generation_id"] == "GEN"
    assert out["symbolOnly"] == {"symbol":"AAAUSDT","source":"FOCUSED_POSITION"}
    assert out["invalid"] is None and out["blank"] is None


def test_workspace_requires_full_tuple_and_current_selected_symbol():
    js = WORKSPACE_JS.read_text(encoding="utf-8")
    func = "function workspaceSelectionIdentityMatches" + js.split(
        "function workspaceSelectionIdentityMatches", 1
    )[1].split("async function loadWorkspaceSymbol", 1)[0]
    out = run_js('''
const workspaceSourcesFresh=()=>true;
const workspacePlanGeometryVerified=()=>true;
''' + func + r'''
const id={opportunity_id:"OPP",generation_id:"GEN",signal_id:"SIG",plan_hash:"HASH"};
const current={symbol:"AAAUSDT",candidate_detail:{identity:{symbol:"AAAUSDT",...id}}};
const get=(expected,strict=false,p=current)=>workspaceSelectionIdentityMatches(p,expected,Date.now(),strict);
console.log(JSON.stringify({
 exact:get(id,true),
 manual:get(null,false),
 missingStrict:get(null,true),
 emptyStrict:get({},true),
 partial:get({opportunity_id:"OPP"}),
 partialStrict:get({opportunity_id:"OPP"},true),
 changedGeneration:get({...id,generation_id:"OLD"},true),
 wrongSymbol:get(id,true,{...current,candidate_detail:{identity:{symbol:"BBBUSDT",...id}}}),
 matchedDecision:get(id,false)
}));
''')
    assert out["exact"] is True and out["manual"] is True
    assert out["matchedDecision"] is True
    for case in ("missingStrict", "emptyStrict", "partial", "partialStrict", "changedGeneration", "wrongSymbol"):
        assert out[case] is False


def test_workspace_query_strict_flag_survives_initial_load_and_fail_close():
    js = WORKSPACE_JS.read_text(encoding="utf-8")
    assert 'initialParams.get("require_exact_identity") === "1"' in js
    assert 'if (requireExactIdentity) params.set("require_exact_identity", "1")' in js
    assert "workspaceSelectionIdentityMatches(payload, expectedIdentity, Date.now(), requireExactIdentity)" in js
    assert "SELECTION STALE · FAIL CLOSED" in js
    assert "resetAllCharts(\"Charts blocked · selected generation changed.\")" in js
    assert '$("openCandidateDetailBtn").disabled = true' in js
    assert '$("armAlertBtn").disabled = true' in js
