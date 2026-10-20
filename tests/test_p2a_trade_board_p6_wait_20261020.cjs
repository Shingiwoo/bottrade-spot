const {test} = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const source = readFileSync(path.resolve(__dirname,'../spot_v4_web/static/app.js'),'utf8');
const begin=source.indexOf('function decisionBoardExactP6WaitEvidence(');
const end=source.indexOf('function decisionBoardPlanLines(',begin);
assert.ok(begin>0 && end>begin);
const segment=source.slice(begin,end);
const now=Date.parse('2026-10-20T11:55:00Z');
class FixedDate extends Date {static now(){return now;}}
const context=vm.createContext({Date:FixedDate,Number,Array,String});
vm.runInContext(segment,context);
const fn=context.decisionBoardExactP6WaitEvidence;
const widget=context.decisionBoardCurrentEvidence;
function fixture(){
 const recon={
  identity_quality:'EXACT_OPPORTUNITY',canonical_lane_source:'CURRENT_BS_EXACT_GENERATION',
  canonical_lane:'FAST', canonical_ready:false, source_membership:['PURE_BS','CURRENT_CANONICAL_PLAN'],
  symbol:'CVXUSDT',opportunity_id:'UO-1',generation_id:'UG-1',
  plan_status:'WAIT_ENTRY_POLICY'
 };
 const p={
  source:'ORIGINAL_BS_P6_EXACT_GENERATION_SAME_MARKET_CONTEXT_RESEARCH',
  opportunity_id:'UO-1',generation_id:'UG-1',market_context_id:'MC-1',
  market_context_observed_at:'2026-10-20T11:53:20Z',p6_evaluated_at:'2026-10-20T11:54:10Z',
  evidence_only:true,decision_authority:'NONE',execution_effect:'NONE',
  ready_authority:false,qualification_pass:false,structural_risk_not_authorized:true,
  entry_policy_status:'WAIT_RETEST',entry_execution_readiness_state:'WAIT_5M_BEARISH_STRUCTURE',
  entry_structure_timeframe:'15m',execution_timeframe:'5m'
 };
 const payload={ui:{source_evaluated_at:'2026-10-20T11:54:08Z'},
  candidate_reconciliation:{comparative_selection:{primary4_compared:[{
   symbol:'CVXUSDT',opportunity_id:'UO-1',generation_id:'UG-1',
   identity_verified:true,p6_entry_evidence_exact_current_generation:true,
   canonical_ready_identity_verified:false,entry_plan_authorized:false,p6_entry_evidence_source_observational:p
  }]}}};
 const row={kind:'CANONICAL_WAIT',symbol:'CVXUSDT',reconciliation:recon};
 return {row,payload,p};
}
test('unverified discovery canonical_ready hint must not suppress real P6 WAIT',()=>{
 const d=fixture();d.row.reconciliation.canonical_ready=true;
 assert.equal(fn(d.row,d.payload,now).policy,'WAIT_RETEST');
});
test('only exact current P6 research WAIT is shown, never trade plan',()=>{
 const {row,payload}=fixture();
 assert.deepEqual({...fn(row,payload,now)},{policy:'WAIT_RETEST',structure:'WAIT_5M_BEARISH_STRUCTURE'});
 const display=widget(row,payload);
 assert.equal(display[0],'BS CURRENT · P6 RESEARCH');
 assert.match(display[1],/SL\/RR belum disahkan/);
 assert.doesNotMatch(display[1],/ENTRY NOW|BUY|SL \d/);
});
for(const [name,mutate] of [
 ['wrong generation',({row})=>{row.reconciliation.generation_id='UG-WRONG'}],
 ['wrong opportunity',({row})=>{row.reconciliation.opportunity_id='UO-WRONG'}],
 ['false source proof',({payload})=>{payload.candidate_reconciliation.comparative_selection.primary4_compared[0].p6_entry_evidence_exact_current_generation=false}],
 ['verified active READY identity cannot be shadow overridden',({row})=>{row.reconciliation.current_ready_identity_source='EXACT_ACTIVE_BS_AND_PAPER_READY'}],
 ['comparator verifies READY',({payload})=>{payload.candidate_reconciliation.comparative_selection.primary4_compared[0].canonical_ready_identity_verified=true}],
 ['wrong source marker',({p})=>{p.source='OTHER_SOURCE'}],
 ['wrong trading authority',({p})=>{p.ready_authority=true}],
 ['future P6',({p})=>{p.p6_evaluated_at='2026-10-20T12:08:00Z'}],
 ['expired P6',({p})=>{p.p6_evaluated_at='2026-10-20T11:40:00Z'}],
 ['negative P6 geometry flag',({p})=>{p.structural_risk_not_authorized=false}],
 ['entryable research cannot become WAIT',({p})=>{p.entry_policy_status='ENTRYABLE_RESEARCH_CANDIDATE'}],
 ['stale UI',({payload})=>{payload.ui.source_evaluated_at='2026-10-20T11:30:00Z'}],
 ['no comparative source',({payload})=>{delete payload.candidate_reconciliation.comparative_selection}],
 ['duplicate focus proof',({payload})=>{const rows=payload.candidate_reconciliation.comparative_selection.primary4_compared;rows.push({...rows[0]})}]
 ]){
 test('fail closed on '+name,()=>{const d=fixture();mutate(d);assert.equal(fn(d.row,d.payload,now),null)});
}
