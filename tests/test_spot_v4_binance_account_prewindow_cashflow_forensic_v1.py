from datetime import UTC,datetime
from screener_v33.spot_v4.binance_account_prewindow_cashflow_forensic_v1 import build_prewindow_cashflow_forensic
def perm(): return {'ipRestrict':True,'enableReading':True,'enableWithdrawals':False,'enableInternalTransfer':False,'enableMargin':False,'enableFutures':False,'permitsUniversalTransfer':False,'enableVanillaOptions':False,'enableFixApiTrade':False,'enableFixReadOnly':False,'enableSpotAndMarginTrading':False,'enablePortfolioMarginTrading':False}
class Fake:
    def permission_payload(self): return perm()
    def deposit_rows(self,s,e): return []
    def withdrawal_rows(self,s,e): return [{'id':'w1','amount':'2','transactionFee':'0','coin':'AAA','status':6,'network':'X','applyTime':'2026-01-01 00:00:00','completeTime':'2026-01-01 00:01:00','walletType':0,'transferType':0}] if s < 1000 else []
    def transfer_rows(self,t,s,e): return []
def a40(): return {'status':'PASS_A4_0_ACCOUNTING_RECONCILIATION_GATE','assets':[{'asset':'AAA','reconstructed_opening_residual_quantity':'3'}]}
def a41(): return {'status':'PASS_A4_1_OPENING_BASIS_NONTRADE_EVIDENCE','schema_version':'1.1.0','prefix_coverage_incomplete_symbol_count':0,'window':{'start_ms':1000*24*60*60*1000,'end_ms':1001*24*60*60*1000},'asset_evidence':[{'asset':'AAA','evidence_status':'TRADE_DERIVED_BASIS_AVAILABLE_NONTRADE_PROOF_PENDING','trade_derived_opening_quantity':'5'}]}
def a42(): return {'status':'PASS_A4_2_RECONCILIATION_ROOT_CAUSE_FORENSIC'}
def test_withdrawal_can_reconcile_negative_gap():
    class F(Fake):
        def withdrawal_rows(self,s,e): return [{'id':'w1','amount':'2','transactionFee':'0','coin':'AAA','status':6,'network':'X','applyTime':'2026-01-01 00:00:00','completeTime':'2026-01-01 00:01:00','walletType':0,'transferType':0}] if not hasattr(self,'seen') else []
    f=F(); f.seen=True
    # deterministic single event via override counter
    calls={'n':0}
    def wr(s,e):
        calls['n']+=1
        return [{'id':'w1','amount':'2','transactionFee':'0','coin':'AAA','status':6,'network':'X','applyTime':'2026-01-01 00:00:00','completeTime':'2026-01-01 00:01:00','walletType':0,'transferType':0}] if calls['n']==1 else []
    f.withdrawal_rows=wr
    out=build_prewindow_cashflow_forensic(object(),a40_payload=a40(),a41_payload=a41(),a42_payload=a42(),client=f,evaluated_at=datetime(1972,10,1,tzinfo=UTC))
    assert out['forensic_status_counts']=={'QUANTITY_RECONCILED_BY_PREWINDOW_CASHFLOW':1}
    assert out['realized_pnl_ready'] is False
def test_non_success_withdrawal_is_ignored():
    class F(Fake):
        def withdrawal_rows(self,s,e): return [{'id':'w2','amount':'2','transactionFee':'0','coin':'AAA','status':4,'network':'X','applyTime':'2026-01-01 00:00:00','completeTime':'2026-01-01 00:01:00','walletType':0,'transferType':0}]
    out=build_prewindow_cashflow_forensic(object(),a40_payload=a40(),a41_payload=a41(),a42_payload=a42(),client=F(),evaluated_at=datetime(1972,10,1,tzinfo=UTC))
    assert out['forensic_status_counts']=={'NO_PREWINDOW_CASHFLOW_EVIDENCE_GAP_REMAINS':1}
def test_a42_dependency_required():
    p=a42();p['status']='FAIL'
    try: build_prewindow_cashflow_forensic(object(),a40_payload=a40(),a41_payload=a41(),a42_payload=p,client=Fake())
    except Exception as exc: assert 'A4_2_DEPENDENCY_NOT_PASS' in str(exc)
    else: raise AssertionError('must fail closed')
