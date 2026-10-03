from screener_v33.spot_v4.binance_account_dividend_dust_forensic_v1 import build_dividend_dust_forensic
def perm(): return {'ipRestrict':True,'enableReading':True,'enableWithdrawals':False,'enableInternalTransfer':False,'enableMargin':False,'enableFutures':False,'permitsUniversalTransfer':False,'enableVanillaOptions':False,'enableFixApiTrade':False,'enableFixReadOnly':False,'enableSpotAndMarginTrading':False,'enablePortfolioMarginTrading':False}
class Fake:
    def __init__(self,dust=True,div=False): self.dust=dust; self.div=div
    def permission_payload(self): return perm()
    def dividend_rows(self,asset,s,e):
        rows=[{'id':1,'amount':'1','asset':'AAA','divTime':s+1,'enInfo':'x','tranId':11,'direction':1}] if self.div and asset=='AAA' else []
        return rows,{'rows':len(rows),'total':len(rows),'complete':True}
    def dust_rows(self,s,e):
        rows=[{'transId':2,'serviceChargeAmount':'0.01','amount':'2','operateTime':s+2,'transferedAmount':'0.2','fromAsset':'AAA','targetAsset':'BNB'}] if self.dust else []
        return rows,{'batch_rows':1 if rows else 0,'detail_rows':len(rows),'reported_total':len(rows),'completeness':'PARTIAL_RECENT_100_RECORD_CAP'}
def a40(): return {'status':'PASS_A4_0_ACCOUNTING_RECONCILIATION_GATE'}
def a41(): return {'status':'PASS_A4_1_OPENING_BASIS_NONTRADE_EVIDENCE','schema_version':'1.1.0','asset_evidence':[{'asset':'AAA','evidence_status':'TRADE_DERIVED_BASIS_AVAILABLE_NONTRADE_PROOF_PENDING'}]}
def a42(): return {'status':'PASS_A4_2_RECONCILIATION_ROOT_CAUSE_FORENSIC'}
def a421(gap='-2'): return {'status':'PASS_A4_2_1_PREWINDOW_CASHFLOW_FORENSIC','coverage':{'requested_start_ms':1000,'scan_end_ms':2000},'asset_results':[{'asset':'AAA','quantity_gap_after_prewindow_cashflow':gap}]}
def test_dust_source_outflow_can_match_negative_gap_but_stays_partial():
    out=build_dividend_dust_forensic(object(),a40_payload=a40(),a41_payload=a41(),a42_payload=a42(),a421_payload=a421(),client=Fake(dust=True,div=False))
    assert out['forensic_status_counts']=={'QUANTITY_MATCHED_BY_DUST_EVIDENCE_PARTIAL_COVERAGE':1}
    assert out['asset_results'][0]['quantity_gap_after_dust_source_outflow']=='0'
    assert out['realized_pnl_ready'] is False
def test_dividend_is_evidence_only_when_direction_semantics_unresolved():
    out=build_dividend_dust_forensic(object(),a40_payload=a40(),a41_payload=a41(),a42_payload=a42(),a421_payload=a421('-1'),client=Fake(dust=False,div=True))
    assert out['forensic_status_counts']=={'DIVIDEND_EVIDENCE_FOUND_DIRECTION_UNRESOLVED':1}
    assert out['asset_results'][0]['quantity_gap_after_dust_source_outflow']=='-1'
def test_no_evidence_keeps_gap():
    out=build_dividend_dust_forensic(object(),a40_payload=a40(),a41_payload=a41(),a42_payload=a42(),a421_payload=a421('-3'),client=Fake(dust=False,div=False))
    assert out['forensic_status_counts']=={'NO_DIVIDEND_DUST_EVIDENCE_GAP_REMAINS':1}
def test_dependency_fails_closed():
    p=a42();p['status']='FAIL'
    try: build_dividend_dust_forensic(object(),a40_payload=a40(),a41_payload=a41(),a42_payload=p,a421_payload=a421(),client=Fake())
    except Exception as exc: assert 'A4_2_DEPENDENCY_NOT_PASS' in str(exc)
    else: raise AssertionError('must fail closed')
