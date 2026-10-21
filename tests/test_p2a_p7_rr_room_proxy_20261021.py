"""Source-exact P7 RR vs room proxy cannot approve an entry or veto."""
import importlib.util
from copy import deepcopy
from pathlib import Path

from spot_v4_web.comparative_market_rs import (
    verified_source_p6_entry_context, verified_p7_rr_room_proxy,
)
from spot_v4_web.comparative_selection import compare_current_candidates

FIXTURE = Path(__file__).resolve().with_name('test_p2a_p6_qualified_risk_observational_20261021.py')
S = importlib.util.spec_from_file_location('p6_source_rr_fixture', FIXTURE)
F = importlib.util.module_from_spec(S)
S.loader.exec_module(F)

def source():
    q=F.source()
    row,market,p6,rs=q
    p6['contexts'][0]['qualification_id']='FQ-TEST'
    p7at='2026-10-20T11:27:38Z'
    rr=(0.676-0.65)/(0.65-0.645)
    rec={
        'model':'SPOT_V4_FINAL_TARGET_EXIT_PLAN_RESEARCH_V1',
        'opportunity_id':row['opportunity_id'],
        'generation_id':row['generation_id'],
        'symbol':row['symbol'],
        'market_context_id':p6['contexts'][0]['market_context_id'],
        'qualification_id':'FQ-TEST',
        'target_exit_status':'TARGET_EXIT_PLAN_RESEARCH_CANDIDATE',
        'target_exit_complete':True,'evaluated_at':p7at,
        'upstream_evaluated_at':p6['evaluated_at'],
        'decision_authority':'RESEARCH_ONLY','execution_effect':'NONE','shadow_only':True,
        'symbol_only_join':False,'retrospective_join':False,
        'future_source_read':False,'outcome_source_read':False,
        'ready_mutation':False,'paper_mutation':False,'live_order_change':False,
        'candidate_entry_reference':0.65,'selected_structural_risk_pct':(0.65-0.645)/0.65*100,
        'target_exit_plan_id':'TE-TEST',
        'target_plan':{
            'entry_reference':0.65,'structural_invalidation':0.645,
            'minimum_tp1_pct':4.0,'room_used_for_decision':False,
            'targets':[{'level':1,'price':0.676,'return_pct':4.0,'rr':rr}]},
        'room_evidence':{
            'authority':'RESEARCH_ANNOTATION','used_for_decision':False,
            'phase7_target_geometry_deferred':True,'room_pct':0.3,
            'room_source':'PHASE2_CAUSAL_4H_HIGH_PROXY_V1'
        },
    }
    p7={
        'model':'SPOT_V4_FINAL_TARGET_EXIT_PLAN_RESEARCH_V1',
        'evaluated_at':p7at,'decision_authority':'RESEARCH_ONLY',
        'execution_effect':'NONE','shadow_only':True,
        'opportunity_identity_preserved':True,'ready_mutation':False,
        'paper_mutation':False,'live_order_change':False,
        'upstream':{'model':'SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1',
                    'evaluated_at':p6['evaluated_at']},
        'contexts':[rec],
    }
    return q,p7

def audit(a):
    q,p7=a
    p6=verified_source_p6_entry_context(
        final_state=q[2],market_state=q[1],evaluated_at=F.FX.NOW,
        verified_rs=q[3],current_rows=[q[0]])
    return verified_p7_rr_room_proxy(
        target_state=p7,p6_state=q[2],evaluated_at=F.FX.NOW,
        original_p6_entry=p6),p6

def test_exact_same_generation_p7_explains_room_not_trade():
    a=source()
    original=deepcopy(a)
    got,p6=audit(a)
    x=got[F.FX.KEY]
    assert x['tp1_research_return_pct']==4.0
    assert x['tp1_research_rr']==5.2
    assert x['room_proxy_pct']==0.3
    assert x['room_proxy_below_tp1'] is True
    assert x['room_research_annotation_only'] and x['room_not_used_for_p7_decision']
    assert x['tp1_not_executable'] and x['rr_not_live_net_of_fees_slippage']
    cmp=compare_current_candidates(
        [a[0][0]],evaluated_at=F.FX.NOW,observational_market_rs=a[0][3],
        observational_p6_entry_context=p6,observational_p7_rr_room=got)
    comp=cmp['primary4_compared'][0]
    assert comp['p7_rr_room_source_observational']==x
    assert comp['entry_plan_authorized'] is False
    assert comp['comparable_rs_flow_risk_available'] is False
    assert cmp['best_coin_now'] is None and cmp['exact_canonical_ready_count']==0
    assert original==a

def test_wrong_generation_or_market_id_never_joins():
    for k in ('generation_id','market_context_id','qualification_id'):
        a=source()
        a[1]['contexts'][0][k]='BAD-ID'
        assert audit(a)[0]=={}

def test_p7_must_be_later_than_p6_and_match_source_lineage():
    a=source()
    a[1]['upstream']['evaluated_at']='2026-10-20T11:26:33Z'
    assert audit(a)[0]=={}
    a=source()
    a[1]['evaluated_at']='2026-10-20T11:27:33Z'
    a[1]['contexts'][0]['evaluated_at']='2026-10-20T11:27:33Z'
    assert audit(a)[0]=={}

def test_no_qualified_p6_risk_no_p7_rr():
    a=source()
    a[0][2]['contexts'][0]['qualification_pass']=False
    assert audit(a)[0]=={}

def test_room_annotation_cannot_be_reinterpreted_as_gate():
    for k,v in (('used_for_decision',True),('authority','CANONICAL')):
        a=source()
        a[1]['contexts'][0]['room_evidence'][k]=v
        assert audit(a)[0]=={}

def test_fake_rr_or_nonfinite_target_fails_closed():
    for k,v in (('rr',100),('price',float('nan')),('return_pct',60.0)):
        a=source()
        a[1]['contexts'][0]['target_plan']['targets'][0][k]=v
        assert audit(a)[0]=={}

def test_p7_policy_source_cannot_emit_orders_or_change_ready():
    for k,v in (('ready_mutation',True),('live_order_change',True),
                ('future_source_read',True),('symbol_only_join',True)):
        a=source()
        a[1]['contexts'][0][k]=v
        assert audit(a)[0]=={}

def test_duplicate_original_opportunity_is_ambiguous():
    a=source()
    a[1]['contexts'].append(deepcopy(a[1]['contexts'][0]))
    assert audit(a)[0]=={}
