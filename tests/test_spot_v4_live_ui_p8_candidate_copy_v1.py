"""P8 relocated Candidate Detail Copy must be observational, fresh, and fail closed."""
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
JS = ROOT / "spot_v4_web/static/candidate-workspace.js"
HTML = ROOT / "spot_v4_web/static/candidate.html"


def _js_eval(source: str) -> dict:
    result = subprocess.run(
        ["node", "-e", source], cwd=ROOT, check=True, text=True, capture_output=True
    )
    return json.loads(result.stdout)


def test_candidate_copy_uses_actual_fresh_source_and_only_exact_paper_geometry():
    js = JS.read_text(encoding="utf-8")
    functions = "function workspaceSourcesFresh" + js.split(
        "function workspaceSourcesFresh", 1
    )[1].split("function renderCandidateDetail(payload)", 1)[0]
    runner = r'''
const NOW=Date.parse("2026-10-09T11:30:00Z");
const at="2026-10-09T11:29:45Z";
const workspaceState={symbol:"AAAUSDT",source:"SEARCH"};
const fmtPrice=v=>String(v);
const fmtPct=v=>String(v)+"%";
const ids={opportunity_id:"OPP-A",generation_id:"GEN-A",signal_id:"BSP-A",plan_hash:"HASH-A"};
const data={
 symbol:"AAAUSDT",symbol_status:{supported:true},
 source_evaluated_at:at,bs:{source_evaluated_at:at,current_candidate:true,current_plan:"AVAILABLE"},
 candidate_detail:{source_evaluated_at:at,identity:{symbol:"AAAUSDT",...ids},
 detection_evidence:{sonar:{current_state:"WATCH"},early_evidence:{available:true,current_bs_joined:false}},
 full_structure:{structure_1h:"UP",room_to_30d_high_pct:12,root_blocker:{code:"WAIT_RETEST"}},
 extended_targets:{available:true,plan_identity:ids,targets:[{label:"TP1",price:1.2,return_pct:20}]}
 }};
const copy=p=>candidateWorkspaceCopyText(p,NOW);
const exact=copy(data);
const mixed=copy({...data,candidate_detail:{...data.candidate_detail,
 extended_targets:{...data.candidate_detail.extended_targets,plan_identity:{...ids,generation_id:"GEN-Z"}}}});
const stale=copy({...data,source_evaluated_at:"2026-10-09T11:00:00Z"});
const missing=copy({...data,bs:{...data.bs,source_evaluated_at:null}});
const foreign=copy({...data,symbol:"BBBUSDT"});
const blocked=copy({...data,candidate_detail:{...data.candidate_detail,
 extended_targets:{available:false,targets:[{label:"TP1",price:1.2}]}}});
console.log(JSON.stringify({exact,mixed,stale,missing,foreign,blocked}));
'''
    data = _js_eval(functions + runner)
    assert data["exact"].startswith("BOTTRADE SPOT — CANDIDATE DETAIL\n")
    assert "01 CURRENT CONDITION" in data["exact"]
    assert "02 SONAR / EARLY DETECTION" in data["exact"]
    assert "03 CURRENT ACTIONABILITY" in data["exact"]
    assert "04 NEXT CONDITION" in data["exact"]
    assert "05 SIGNAL / TRADE PLAN" in data["exact"]
    assert "06 RISK / TARGET / ROOM" in data["exact"]
    assert "TP1 (PAPER only): 1.2" in data["exact"]
    assert "ENTRY NOW: NOT AUTHORIZED" in data["exact"]
    assert "TP1" not in data["mixed"]
    assert "NOT ACTIVE / NO CURRENT PLAN GEOMETRY" in data["mixed"]
    assert "TP1" not in data["blocked"]
    assert data["stale"] == "" and data["missing"] == "" and data["foreign"] == ""


def test_workspace_copy_is_disabled_during_load_and_refuses_stale_requests():
    js = JS.read_text(encoding="utf-8")
    html = HTML.read_text(encoding="utf-8")
    assert html.count('id="copyCandidateDetailBtn"') == 1
    assert html.count('id="candidateDetailCopyStatus"') == 1
    assert 'role="status" aria-live="polite"' in html
    assert "workspaceState.detailForCopy = null;" in js
    assert "workspaceState.detailCopyVersion = -1;" in js
    assert 'closeWorkspaceModal("candidateDetailModal");' in js
    assert '$("copyCandidateDetailBtn").disabled = true;' in js
    assert "$(\"copyCandidateDetailBtn\").disabled = !candidateWorkspaceCopyText(payload);" in js
    assert "workspaceState.detailCopyVersion === token" in js
    assert "token === workspaceState.requestVersion" in js
    assert "COPY UNAVAILABLE · SALIN MANUAL" in js
    assert 'window.prompt("Pilih teks untuk salin manual", text);' in js
    assert 'void copyCandidateWorkspaceDetail();' in js


def test_valid_spot_symbol_does_not_mask_stale_bs_snapshot_status():
    js = JS.read_text(encoding="utf-8")
    html = HTML.read_text(encoding="utf-8")
    assert 'const sourceFresh = workspaceSourcesFresh(payload);' in js
    assert 'BINANCE SPOT USDT · VALID · SOURCE STALE' in js
    assert 'sourceFresh ? (payload?.bs?.current_plan || "NONE") : "SOURCE STALE"' in js
    assert 'Candidate Detail / BS Context — ' in js
    assert 'CANDIDATE EVIDENCE · READ-ONLY' in html
    assert "const verifiedPlan = workspacePlanGeometryVerified(payload);" in js
