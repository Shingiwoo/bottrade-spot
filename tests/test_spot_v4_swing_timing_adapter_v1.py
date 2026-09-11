from __future__ import annotations
import importlib.util, json, tempfile, unittest
from pathlib import Path
MODULE=Path(__file__).resolve().parents[1]/"research"/"spot_v4_swing_timing_adapter_v1.py"
spec=importlib.util.spec_from_file_location("swing",MODULE); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

def prov(*, bos=True, trigger_at="2026-09-11T01:20:00Z", trigger_tf="5m"):
    p={"model":m.PROVENANCE_MODEL,"schema_version":"1.1.0","native_forward_observability":True,
       "historical_reconstruction":False,"selection_uses_outcome":False,"execution_effect":"NONE",
       "identity":{"detection_id":"DET-1","symbol":"ABCUSDT"},"decision_at":"2026-09-11T01:30:00Z",
       "entry_trigger_at":trigger_at,"entry_trigger_tf":trigger_tf,"entry_trigger_type":"TEST_TRIGGER","entry_trigger_price":1.02,
       "channels":[{"timeframe":"15m","bullish_choch":{"event_at":"2026-09-11T01:00:00Z","price":1.0,"event_id":"c"},
                    "bullish_bos_after_choch":{"event_at":"2026-09-11T01:15:00Z","price":1.01,"event_id":"b"} if bos else None}]}
    p["provenance_sha256"]=m._sha(p)
    return p

def route(*, eligible=True,lane="SWING",sha="prov"):
    return {"symbol":"ABCUSDT","detection_id":"DET-1","signal_id":"MSP-1","primary_cell":"SWING_MOMENTUM" if lane=="SWING" else "FAST_MOMENTUM",
            "primary_lane":lane,"primary_strategy":"MOMENTUM","p2_promotable":eligible,"ready_allowed":False,"execution_effect":"NONE",
            "state":m.P3_PASS_STATE if eligible else "BLOCKED_BY_P2_ARBITRATION","p4_shadow_eligible":eligible,"provenance_sha256":sha}

def p3(routes):
    return {"model":m.P3_MODEL,"source_integrity":"PASS","execution_effect":"NONE","ready_allowed":False,"p4_shadow_only":True,
            "selection_uses_outcome":False,"historical_structure_reconstruction":False,"production_mutation":False,"strategy_mutation":False,
            "ready_mutation":False,"paper_execution_mutation":False,"telegram_mutation":False,"live_order_change":False,"routes":routes,
            "observed_at":"2026-09-11T01:31:00Z","gate_sha256":"g","p4_shadow_eligible_count":sum(r.get("p4_shadow_eligible") is True for r in routes)}

def macro(*, cutoff="2026-09-11T00:59:59Z", complete=True):
    return {"model":m.MACRO_MODEL,"detection_id":"DET-1","symbol":"ABCUSDT","context_complete":complete,"execution_effect":"NONE",
            "production_mutation":False,"strategy_mutation":False,"ready_mutation":False,"telegram_mutation":False,
            "detection_executable_fill_at":"2026-09-11T01:05:00Z","macro_regime":"TEST","btc":{"btc_stress_state":"NEUTRAL"},
            "relative_strength":{"relative_strength_complete":True,"coin_closed_bar_cutoff_at":cutoff,"coin_ret_1h_pct":2.0,"coin_ret_4h_pct":3.0,
                                 "coin_vs_btc_1h_pct_points":2.5,"coin_vs_btc_4h_pct_points":3.5}}

class T(unittest.TestCase):
    def run_case(self, pr, *, pv=None, mc=None):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); sd=root/'signals'; mr=root/'macro'; sd.mkdir(); (mr/'registrations').mkdir(parents=True)
            if pv is not None:
                (sd/'MSP-1.json').write_text(json.dumps({"signal_id":"MSP-1","symbol":"ABCUSDT","structure_provenance":pv}))
            if mc is not None: (mr/'registrations'/'DET-1.json').write_text(json.dumps(mc))
            return m.run_adapter(pr,signal_dir=sd,macro_root=mr,observed_at="2026-09-11T01:31:00Z")
    def test_safe_swing_opens_window(self):
        pv=prov(); r=route(sha=pv['provenance_sha256']); o=self.run_case(p3([r]),pv=pv,mc=macro())
        self.assertEqual(o['integrity'],'PASS'); self.assertEqual(o['swing_timing_reviewable_count'],1)
        self.assertEqual(o['routes'][0]['state'],'SWING_TIMING_ENTRY_WINDOW_OPEN')
    def test_upstream_blocked(self):
        o=self.run_case(p3([route(eligible=False)])); self.assertEqual(o['routes'][0]['state'],'UPSTREAM_BLOCKED')
    def test_non_swing_out_of_scope(self):
        o=self.run_case(p3([route(lane='FAST')])); self.assertEqual(o['routes'][0]['state'],'OUT_OF_SCOPE_NON_SWING')
    def test_missing_macro_waits(self):
        pv=prov(); o=self.run_case(p3([route(sha=pv['provenance_sha256'])]),pv=pv)
        self.assertEqual(o['routes'][0]['state'],'SWING_TIMING_WAIT_HTF_CONTEXT')
    def test_future_htf_context_fails(self):
        pv=prov(); o=self.run_case(p3([route(sha=pv['provenance_sha256'])]),pv=pv,mc=macro(cutoff='2026-09-11T01:10:00Z'))
        self.assertEqual(o['integrity'],'FAIL'); self.assertIn('HTF_CONTEXT_AFTER_DETECTION',o['routes'][0]['errors'])
    def test_missing_15m_bos_waits(self):
        pv=prov(bos=False); o=self.run_case(p3([route(sha=pv['provenance_sha256'])]),pv=pv,mc=macro())
        self.assertEqual(o['routes'][0]['state'],'SWING_TIMING_WAIT_15M_STRUCTURE')
    def test_trigger_before_bos_waits(self):
        pv=prov(trigger_at='2026-09-11T01:10:00Z'); o=self.run_case(p3([route(sha=pv['provenance_sha256'])]),pv=pv,mc=macro())
        self.assertEqual(o['routes'][0]['state'],'SWING_TIMING_WAIT_TRIGGER_AFTER_15M_STRUCTURE')
    def test_provenance_hash_mismatch_fails(self):
        pv=prov(); o=self.run_case(p3([route(sha='other')]),pv=pv,mc=macro())
        self.assertEqual(o['integrity'],'FAIL'); self.assertIn('PROVENANCE_SHA256_MISMATCH',o['routes'][0]['errors'])
    def test_schema_11_required(self):
        pv=prov(); pv['schema_version']='1.0.0'; pv['provenance_sha256']=m._sha({k:v for k,v in pv.items() if k!='provenance_sha256'})
        o=self.run_case(p3([route(sha=pv['provenance_sha256'])]),pv=pv,mc=macro()); self.assertEqual(o['integrity'],'FAIL')
    def test_no_authority(self):
        pv=prov(); o=self.run_case(p3([route(sha=pv['provenance_sha256'])]),pv=pv,mc=macro())
        for k in ('production_mutation','strategy_mutation','ready_mutation','paper_execution_mutation','telegram_mutation','live_order_change','selection_uses_outcome','historical_structure_reconstruction','market_fetch','ready_allowed','canonical_ready_eligible'):
            self.assertFalse(o[k])
if __name__=='__main__': unittest.main()
