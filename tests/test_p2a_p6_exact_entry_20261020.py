import copy
import unittest
from spot_v4_web.comparative_market_rs import verified_source_p6_entry_context
from spot_v4_web.comparative_selection import compare_current_candidates

NOW="2026-10-20T11:27:40Z"
OBSERVED="2026-10-20T11:26:33Z"
FINISHED="2026-10-20T11:27:34Z"
KEY="UO-TEST-EXACT"
MC="MC-TEST-EXACT"
GEN="UG-TEST-EXACT"

def fixture():
    present={
        'symbol':'CVXUSDT','opportunity_id':KEY,'episode_index':7,
        'identity_quality':'EXACT_OPPORTUNITY','source_membership':['PURE_BS'],
        'generation_id':GEN,'canonical_ready':False,
        'current_ready_identity_source':None,'current_plan_available':False,
        'current_disposition':'NEAR_ENTRY','included_in_primary_4':True,
        'primary4_slot':1,
        'operational_explanation':{'why':{'text':'WAIT current BS'},'blocker':{'code':'WAIT_RETEST'},'next':{'condition':'HEALTHY_RETEST_ACCEPTANCE'}},
    }
    market={'model':'SPOT_V4_UNIFIED_MARKET_CONTEXT_V1','observed_at':OBSERVED,
        'contexts':[{'opportunity_id':KEY,'symbol':'CVXUSDT','market_context_id':MC}]}
    p6row={'opportunity_id':KEY,'symbol':'CVXUSDT','market_context_id':MC,
        'generation_id':GEN,'entry_policy_status':'WAIT_RETEST',
        'entry_execution_readiness':{
            'causal_boundary_verified':True,'state':'WAIT_5M_BEARISH_STRUCTURE',
            'entry_structure_timeframe':'15m','execution_timeframe':'5m',
            'gate_pass':False
        },
        'entry_support_resistance_geometry':{'causal_boundary_verified':True,'market_data_as_of':OBSERVED},
        'evaluated_at':FINISHED,'decision_authority':'RESEARCH_ONLY',
        'execution_effect':'NONE','shadow_only':True,'ready_mutation':False,
        'paper_mutation':False,'live_order_change':False,'retrospective_join':False,
        'future_source_read':False,'outcome_source_read':False,'qualification_pass':False,
        'qualification_status':'WAIT_ENTRY_POLICY'}
    final={'model':'SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1','evaluated_at':FINISHED,
        'decision_authority':'RESEARCH_ONLY','execution_effect':'NONE','shadow_only':True,
        'opportunity_identity_preserved':True,'ready_mutation':False,
        'paper_mutation':False,'live_order_change':False,
        'upstream':{'market_model':'SPOT_V4_UNIFIED_MARKET_CONTEXT_V1'},'contexts':[p6row]}
    rs={KEY:{'opportunity_id':KEY,'market_context_id':MC,'observed_at':OBSERVED,
        'decision_authority':'NONE','generation_bound':False,'episode_bound':False}}
    return present,market,final,rs

def project(q):
    row, market, final, rs = q
    return verified_source_p6_entry_context(final_state=final,market_state=market,
         evaluated_at=NOW,verified_rs=rs,current_rows=[row])

class ExactP6Tests(unittest.TestCase):
    def test_positive_exact_generation_snapshot_is_only_research(self):
        q=fixture()
        got=project(q)
        self.assertEqual(got[KEY]['entry_policy_status'],'WAIT_RETEST')
        self.assertEqual(got[KEY]['entry_execution_readiness_state'],'WAIT_5M_BEARISH_STRUCTURE')
        self.assertTrue(got[KEY]['evidence_only'])
        self.assertFalse(got[KEY]['ready_authority'])
        self.assertEqual(got[KEY]['decision_authority'],'NONE')
        x=compare_current_candidates([q[0]],evaluated_at=NOW,
            observational_market_rs=q[3],observational_p6_entry_context=got)
        item=x['primary4_compared'][0]
        self.assertTrue(item['p6_entry_evidence_exact_current_generation'])
        self.assertEqual(item['p6_source_alignment_status'],'P6_ENTRY_OBSERVED_FLOW_UNVERIFIED')
        self.assertFalse(item['entry_plan_authorized'])
        self.assertIsNone(x['best_coin_now'])
        self.assertEqual(item['p6_entry_evidence_source_observational']['entry_policy_status'],'WAIT_RETEST')

    def test_wrong_generation_denied(self):
        q=fixture();q[2]['contexts'][0]['generation_id']='UG-OTHER'
        self.assertEqual(project(q),{})

    def test_wrong_market_context_denied(self):
        q=fixture();q[2]['contexts'][0]['market_context_id']='MC-OTHER'
        self.assertEqual(project(q),{})

    def test_future_and_old_packet_denied(self):
        q=fixture();q[2]['evaluated_at']="2026-10-20T11:30:00Z"
        self.assertEqual(project(q),{})
        q=fixture();q[1]['observed_at']="2026-10-20T10:26:33Z"
        self.assertEqual(project(q),{})

    def test_invalid_lookahead_and_shadow_denied(self):
        q=fixture();q[2]['contexts'][0]['future_source_read']=True
        self.assertEqual(project(q),{})
        q=fixture();q[2]['shadow_only']=False
        self.assertEqual(project(q),{})

    def test_missing_geometry_denied(self):
        q=fixture();q[2]['contexts'][0]['entry_support_resistance_geometry']['causal_boundary_verified']=False
        self.assertEqual(project(q),{})

    def test_silent_no_match_keeps_no_trade(self):
        q=fixture()
        q[0]['generation_id']='UG-DIFFERENT'
        got=project(q)
        self.assertEqual(got,{})
        cmp=compare_current_candidates([q[0]],evaluated_at=NOW,observational_market_rs=q[3],
            observational_p6_entry_context=got)
        self.assertFalse(cmp['primary4_compared'][0]['p6_entry_evidence_exact_current_generation'])
        self.assertFalse(cmp['primary4_compared'][0]['entry_plan_authorized'])

if __name__=='__main__':unittest.main()
