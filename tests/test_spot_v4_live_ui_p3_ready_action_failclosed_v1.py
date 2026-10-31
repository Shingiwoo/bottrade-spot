"""P3 S01: test exact current READY actionability, no invented price/zone."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = ROOT / "spot_v4_web/static/app.js"


def test_p3_ready_action_requires_exact_current_owner_quote_and_zone():
    js = JS.read_text(encoding="utf-8")
    # Evaluate the actual browser policy function, without a network or clock dependency.
    block = "function decisionActionForReady(plan, payload, nowMs=Date.now())" + js.split(
        "function decisionActionForReady(plan, payload, nowMs=Date.now())", 1
    )[1].split("function decisionActionForOpen(", 1)[0]
    script = """
const planHasValidGeometry=p=>Boolean(p&&Number(p.entry_reference)>0&&Number(p.invalid_below)>0
 &&(p.targets||[]).some(t=>Number.isFinite(Number(t.price))&&Number(t.price)>0));
""" + block + """
const NOW=Date.parse("2026-10-09T04:40:00Z");
const plan={
 symbol:"FIXUSDT",position_state:"READY",signal_id:"BSP-exact",
 opportunity_id:"UO-exact",generation_id:"UG-exact",plan_hash:"hash-exact",
 entry_reference:10,entry_zone_low:9.90,entry_zone_high:10.01,
 invalid_below:9,targets:[{price:10.5}],highest_tp_hit:0
};
const owner={
 symbol:"FIXUSDT",canonical_ready:true,current_plan_available:true,plan_status:"CANONICAL_READY",
 current_ready_identity_source:"EXACT_ACTIVE_BS_AND_PAPER_READY",
 canonical_lane_source:"CURRENT_BS_EXACT_GENERATION",canonical_lane:"FAST",
 identity_quality:"EXACT_OPPORTUNITY",source_membership:["CURRENT_CANONICAL_PLAN"],
 signal_id:"BSP-exact",opportunity_id:"UO-exact",generation_id:"UG-exact",
 plan_hash:"hash-exact",evaluated_at:"2026-10-09T04:39:30Z"
};
const root={
 open_positions:[],ready_pending_positions:[plan],candidate_reconciliation:{rows:[owner]},
 ui:{source_evaluated_at:"2026-10-09T04:39:30Z"},
 market_movers:{captured_at_utc:"2026-10-09T04:39:45Z",gainers:[{symbol:"FIXUSDT",price:9.98}],losers:[]}
};
const run=(p=plan,r=root)=>decisionActionForReady(p,r,NOW).status;
const tests={
 good:run(),
 no_ready:run({...plan,position_state:"WAIT"}),
 missing_plan_hash:run({...plan,plan_hash:null}),
 wrong_generation:run({...plan,generation_id:"UG-other"}),
 wrong_hash:run({...plan,plan_hash:"hash-other"}),
 old_ready:run(plan,{...root,candidate_reconciliation:{rows:[{...owner,canonical_ready:false}]}}),
 missing_owner:run(plan,{...root,candidate_reconciliation:{rows:[]}}),
 ambiguous_owner:run(plan,{...root,candidate_reconciliation:{rows:[owner,owner]}}),
 plan_not_current:run(plan,{...root,candidate_reconciliation:{rows:[{...owner,current_plan_available:false}]}}),
 historical_source:run(plan,{...root,ui:{source_evaluated_at:"2026-10-09T03:00:00Z"}}),
 stale_owner:run(plan,{...root,candidate_reconciliation:{rows:[{...owner,evaluated_at:"2026-10-09T03:00:00Z"}]}}),
 stale_quote:run(plan,{...root,market_movers:{...root.market_movers,captured_at_utc:"2026-10-09T03:00:00Z"}}),
 missing_quote:run(plan,{...root,market_movers:{...root.market_movers,gainers:[]}}),
 quote_wrong_symbol:run(plan,{...root,market_movers:{...root.market_movers,gainers:[{symbol:"OTHERUSDT",price:9.98}]}}),
 conflicting_quote:run(plan,{...root,market_movers:{...root.market_movers,losers:[{symbol:"FIXUSDT",price:10.22}]}}),
 outside_zone:run(plan,{...root,market_movers:{...root.market_movers,gainers:[{symbol:"FIXUSDT",price:10.20}]}}),
 missing_zone:run({...plan,entry_zone_low:null}),
 invalidated_quote:run(plan,{...root,market_movers:{...root.market_movers,gainers:[{symbol:"FIXUSDT",price:8.99}]}}),
 consumed_tp1:run(plan,{...root,market_movers:{...root.market_movers,gainers:[{symbol:"FIXUSDT",price:10.51}]}}),
 consumed_history:run({...plan,highest_tp_hit:1}),
 open_duplicate:run(plan,{...root,open_positions:[{symbol:"FIXUSDT",position_state:"OPEN"}]}),
 malformed_open_source:run(plan,{...root,open_positions:{symbol:"FIXUSDT"}}),
 absent_open_feed:run(plan,{...root,open_positions:null}),
 absent_ready_feed:run(plan,{...root,ready_pending_positions:null}),
 mismatched_ready_peer:run(plan,{...root,ready_pending_positions:[{...plan,plan_hash:"hash-old"}]}),
 duplicate_ready_peers:run(plan,{...root,ready_pending_positions:[plan,{...plan}]}),
 missing_read_model_authority:run(plan,{...root,candidate_reconciliation:{rows:[{...owner,current_ready_identity_source:null}]}}),
 wrong_lane_authority:run(plan,{...root,candidate_reconciliation:{rows:[{...owner,canonical_lane_source:"HISTORY_ONLY"}]}}),
 legacy_hold_not_swing:run(plan,{...root,candidate_reconciliation:{rows:[{...owner,canonical_lane:"HOLD"}]}}),
 symbol_only_identity:run(plan,{...root,candidate_reconciliation:{rows:[{...owner,identity_quality:"SYMBOL_ONLY"}]}}),
 missing_membership:run(plan,{...root,candidate_reconciliation:{rows:[{...owner,source_membership:[]}]}}),
 missing_canonical_status:run(plan,{...root,candidate_reconciliation:{rows:[{...owner,plan_status:"WAIT"}]}})
};
const reasons={
 malformed_open:decisionActionForReady(plan,{...root,open_positions:{symbol:"FIXUSDT"}},NOW).reason,
 duplicate_ready:decisionActionForReady(plan,{...root,ready_pending_positions:[plan,{...plan}]},NOW).reason,
 absent_bs_provenance:decisionActionForReady(plan,{...root,candidate_reconciliation:{rows:[{...owner,current_ready_identity_source:null}]}},NOW).reason
};
console.log(JSON.stringify({tests,reasons}));
"""
    proc = subprocess.run(["node", "-e", script], cwd=ROOT, capture_output=True, text=True, check=True)
    output = json.loads(proc.stdout)
    result = output["tests"]
    assert output["reasons"] == {
        "malformed_open":"CURRENT POSITION SOURCE UNVERIFIED",
        "duplicate_ready":"AMBIGUOUS PAPER READY PLAN",
        "absent_bs_provenance":"CURRENT BS PLAN NOT VERIFIED",
    }
    assert result["good"] == "WAIT"  # All identity/zone checks pass, but source lacks executable best ask.
    assert result["invalidated_quote"] == "SKIP"
    assert result["consumed_tp1"] == "SKIP"
    assert result["consumed_history"] == "SKIP"
    assert all(value == "WAIT" for key, value in result.items() if key not in {
        "good", "invalidated_quote", "consumed_tp1", "consumed_history"
    }), result


def test_p3_board_does_not_claim_unverified_ready_is_entry():
    js = JS.read_text(encoding="utf-8")
    assert "decisionActionForReady(row.plan, payload)" in js
    assert "decisionBoardPlanLines(row,payload)" in js
    assert 'if (row.kind === "READY") return row.action?.reason' in js
    assert 'if (row.kind === "READY") return row.action?.next' in js
    assert 'Array.isArray(movers.gainers) ? movers.gainers : []' in js
    assert 'Array.isArray(movers.losers) ? movers.losers : []' in js
    assert "plan.entry_zone_low" in js and "plan.entry_zone_high" in js
    assert "EXECUTABLE BUY QUOTE NOT VERIFIED" in js
    assert 'status:"ENTRY NOW"' not in js.split("function decisionActionForReady(",1)[1].split("function decisionActionForOpen(",1)[0]
    assert 'entryNow: verdict.filter === "ENTRY" ? "YES · CURRENT PLAN" : "NO · VERIFY CURRENT PRICE / PLAN"' in js
    assert 'const verdict = decisionActionForReady(plan, state.payload || {});' in js
    assert 'if (verdict.filter !== "ENTRY") return [' in js


def test_p3_skip_filter_keeps_existing_invalid_extended_reasons():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    js = JS.read_text(encoding="utf-8")
    assert 'data-decision-action="SKIP"' in html
    assert '{status:"INVALID",filter:"SKIP",className:"invalid"}' in js
    assert '{status:"EXTENDED",filter:"SKIP",className:"extended"}' in js
    assert 'return skip("ENTRY INVALIDATED OR TP1 CONSUMED"' in js


def test_p3_near_requires_current_exact_generation_and_accepted_retest():
    js = JS.read_text(encoding="utf-8")
    block = "function decisionCurrentGenerationForCandidate" + js.split(
        "function decisionCurrentGenerationForCandidate", 1
    )[1].split("// P3 read-only execution guard", 1)[0]
    script = """
const rootBlocker=c=>c?.root||null;
const candidateRotationStrength=c=>({antiChase:false});
const decisionExpectedStart=(c,mode)=>"30–60m";
const decisionStartRank=x=>2;
const decisionImmediateFlow=c=>({rank:0});
const horizonNum=(value,fallback=0)=>Number(value??fallback);
const decisionStructureRank=c=>1;
const decisionSonarSupport=c=>false;
""" + block + """
const NOW=Date.parse("2026-10-09T05:02:00Z");
const c={symbol:"TOKENUSDT",opportunity_id:"UO-exact",root:{
 status:"WAIT_RETEST",code:"STRUCTURAL_RETEST_REQUIRED",blocker_class:"ACCEPTED"
},rs_24h_vs_btc_pct:2};
const owner={symbol:"TOKENUSDT",opportunity_id:"UO-exact",generation_id:"UG-current",
 canonical_lane_source:"CURRENT_BS_EXACT_GENERATION",canonical_lane:"FAST",
 identity_quality:"EXACT_OPPORTUNITY",source_membership:["CURRENT_CANONICAL_PLAN"],
 current_disposition:"NEAR_ENTRY",canonical_ready:false,current_plan_available:false,
 operational_explanation:{blocker:{code:"WAIT_RETEST",specific:true}},
 evaluated_at:"2026-10-09T05:01:20Z"};
const p={ui:{source_evaluated_at:"2026-10-09T05:01:30Z"},
 candidate_reconciliation:{rows:[owner]}};
const get=(cc=c,pp=p)=>decisionActionForCandidate(cc,"FAST",
 decisionCurrentGenerationForCandidate(cc,pp,NOW)).status;
const statuses={
 good:get(),
 absent_generation:get(c,{...p,candidate_reconciliation:{rows:[{...owner,generation_id:null}]}}),
 wrong_opp:get({...c,opportunity_id:"UO-other"}),
 wrong_generation:get({...c,generation_id:"UG-old"}),
 ambiguous_generation:get(c,{...p,candidate_reconciliation:{rows:[owner,owner]}}),
 symbol_only:get(c,{...p,candidate_reconciliation:{rows:[{...owner,identity_quality:"SYMBOL_ONLY"}]}}),
 research_only:get({...c,root:{...c.root,blocker_class:"RESEARCH"}}),
 early_generation_only:get(c,{...p,candidate_reconciliation:{rows:[{...owner,canonical_lane_source:null}]}}),
 legacy_horizon_only:get(c,{...p,candidate_reconciliation:{rows:[{...owner,canonical_lane:null}]}}),
 owner_only_historical:get(c,{...p,candidate_reconciliation:{rows:[{...owner,current_disposition:"HISTORY_ONLY"}]}}),
 already_ready:get(c,{...p,candidate_reconciliation:{rows:[{...owner,canonical_ready:true}]}}),
 no_specific_trigger:get(c,{...p,candidate_reconciliation:{rows:[{...owner,operational_explanation:{blocker:{code:"WAIT_GEOMETRY",specific:false}}}]}}),
 stale_bs:get(c,{...p,ui:{source_evaluated_at:"2026-10-09T04:30:00Z"}}),
 stale_owner:get(c,{...p,candidate_reconciliation:{rows:[{...owner,evaluated_at:"2026-10-09T04:30:00Z"}]}}),
 no_owner:get(c,{...p,candidate_reconciliation:{rows:[]}}),
 no_opportunity:get({...c,opportunity_id:null})
};
console.log(JSON.stringify(statuses));
"""
    result = subprocess.run(["node","-e",script], cwd=ROOT, capture_output=True, text=True, check=True)
    actual = json.loads(result.stdout)
    assert actual["good"] == "NEAR ENTRY"
    assert all(value in {"WATCH", "WAIT"} for key, value in actual.items() if key != "good"), actual


def test_p3_near_why_next_use_only_verified_reconciliation():
    js = JS.read_text(encoding="utf-8")
    assert "decisionCurrentGenerationForCandidate(row.candidate, payload)" in js
    assert "decisionActionForCandidate(row.candidate,renderMode,currentGeneration)" in js
    assert 'row.action?.filter === "NEAR" && row.reconciliation?.operational_explanation?.why?.text' in js
    assert 'row.action?.filter === "NEAR" && row.reconciliation?.operational_explanation?.next?.text' in js


def test_p3_detail_copy_never_exposes_unverified_ready_plan_numbers():
    js = JS.read_text(encoding="utf-8")
    assert 'function detailPlanEvidenceSafe(plan, payload=state.payload || {})' in js
    assert 'return decisionActionForReady(plan, payload).filter === "ENTRY"' in js
    assert 'function detailSignalPlanHtml(plan) {\n  if (!detailPlanEvidenceSafe(plan)) return "";' in js
    assert 'function detailRiskHtml(c, plan) {\n  if (!detailPlanEvidenceSafe(plan) || !planHasValidGeometry(plan)) return "";' in js
    assert 'if (detailPlanEvidenceSafe(plan)) {\n    const targets' in js
    copy_block = js.split("function candidateHumanReadableDetailText(selection) {",1)[1].split("function renderCandidateDetailV2(",1)[0]
    assert 'if (detailPlanEvidenceSafe(plan) && planHasValidGeometry(plan)) {' in copy_block
    assert 'if (currentRealPlan(plan) && planHasValidGeometry(plan)) {' not in copy_block
    block = "function detailPlanEvidenceSafe(plan, payload=state.payload || {})" + js.split(
        "function detailPlanEvidenceSafe(plan, payload=state.payload || {})",1
    )[1].split("function detailExpectedMoveText(",1)[0]
    script = """
const state={payload:{}};
const isCapitalActiveState=value=>["OPEN","PARTIAL_TP1_60","RUNNER_ACTIVE_20"].includes(String(value||"").toUpperCase());
const currentRealPlan=p=>Boolean(p&&(["READY"].includes(String(p?.position_state||"").toUpperCase())||isCapitalActiveState(p?.position_state))&&p.signal_id);
const decisionActionForReady=(p,payload)=>({filter:payload.quoteValid?"ENTRY":"WAIT"});
""" + block + """
const ready={signal_id:"BSP-test",position_state:"READY"};
const open={signal_id:"BSP-open",position_state:"OPEN"};
console.log(JSON.stringify({
 missing:detailPlanEvidenceSafe(null),
 unverified:detailPlanEvidenceSafe(ready,{quoteValid:false}),
 verified_fixture:detailPlanEvidenceSafe(ready,{quoteValid:true}),
 open_position:detailPlanEvidenceSafe(open,{quoteValid:false}),
 archived:detailPlanEvidenceSafe({...ready,position_state:"CLOSED"},{quoteValid:true})
}));
"""
    proc = subprocess.run(["node","-e",script], cwd=ROOT, capture_output=True, text=True, check=True)
    data = json.loads(proc.stdout)
    assert data == {"missing":False,"unverified":False,"verified_fixture":True,
                    "open_position":True,"archived":False}


def test_p3_empty_action_tabs_explain_why_no_actionable_signal():
    js = JS.read_text(encoding="utf-8")
    assert "Belum ada NEAR dengan generation, freshness, dan trigger BS yang terverifikasi." in js
    assert "Belum ada ENTRY NOW: current immutable plan dan executable quote belum terverifikasi." in js
    assert 'state.decisionAction === "NEAR"' in js
    assert 'state.decisionAction === "ENTRY"' in js
