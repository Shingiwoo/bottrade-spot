from screener_v33.spot_v4.binance_account_reconciliation_root_cause_v1 import build_reconciliation_root_cause
def trade(symbol,i,t,buyer=True): return {'symbol':symbol,'id':i,'orderId':100+i,'orderListId':-1,'price':'1','qty':'2','quoteQty':'2','commission':'0','commissionAsset':'USDC','time':t,'isBuyer':buyer,'isMaker':False,'isBestMatch':True}
class Fake:
    def __init__(self,with_alt=True): self.trade_request_count=0; self.with_alt=with_alt
    def permission_payload(self): return {'ipRestrict':True,'createTime':1,'enableWithdrawals':False,'enableInternalTransfer':False,'permitsUniversalTransfer':False,'enableVanillaOptions':False,'enableFixApiTrade':False,'enableFixReadOnly':False,'enablePortfolioMarginTrading':False,'enableReading':True,'enableFutures':False,'enableMargin':False,'enableSpotAndMarginTrading':False,'tradingAuthorityExpirationTime':0}
    def exchange_info_payload(self): return {'symbols':[{'symbol':'AAAUSDT','baseAsset':'AAA','quoteAsset':'USDT','status':'TRADING','isSpotTradingAllowed':True},{'symbol':'AAAUSDC','baseAsset':'AAA','quoteAsset':'USDC','status':'TRADING','isSpotTradingAllowed':True}]}
    def trade_rows_through_end(self,symbol,*,end_ms):
        self.trade_request_count+=1; rows=[trade(symbol,1,500,True)] if self.with_alt else []; return rows,{'coverage_complete_through_window_end':True,'coverage_reason':'FROM_ID_ZERO_EXHAUSTED','pages':1,'rows':len(rows),'requests_used':1}
def a40(): return {'status':'PASS_A4_0_ACCOUNTING_RECONCILIATION_GATE','assets':[{'asset':'AAA','classification':'OPENING_QUANTITY_PRESENT_COST_UNKNOWN','reconstructed_opening_residual_quantity':'7'}]}
def a41(): return {'status':'PASS_A4_1_OPENING_BASIS_NONTRADE_EVIDENCE','schema_version':'1.1.0','prefix_coverage_incomplete_symbol_count':0,'window':{'start_ms':1000,'end_ms':2000},'asset_evidence':[{'asset':'AAA','a4_0_classification':'OPENING_QUANTITY_PRESENT_COST_UNKNOWN','symbols':['AAAUSDT'],'evidence_status':'TRADE_DERIVED_BASIS_AVAILABLE_NONTRADE_PROOF_PENDING','trade_derived_opening_quantity':'5','in_window_flexible_reward_amount':'0'}]}
def test_alt_pair_prewindow_buy_can_reconcile_quantity():
    out=build_reconciliation_root_cause(object(),a40_payload=a40(),a41_payload=a41(),client=Fake(True)); assert out['status']=='PASS_A4_2_RECONCILIATION_ROOT_CAUSE_FORENSIC'; assert out['alternate_symbol_count']==1; assert out['forensic_status_counts']=={'QUANTITY_RECONCILED_BY_ALTERNATE_SPOT_PAIRS':1}; assert out['realized_pnl_ready'] is False
def test_no_alt_trade_keeps_gap_blocked():
    out=build_reconciliation_root_cause(object(),a40_payload=a40(),a41_payload=a41(),client=Fake(False)); assert out['forensic_status_counts']=={'NO_ALT_PAIR_TRADE_EVIDENCE_GAP_REMAINS':1}
def test_a41_prefix_must_be_complete():
    p=a41(); p['prefix_coverage_incomplete_symbol_count']=1
    try: build_reconciliation_root_cause(object(),a40_payload=a40(),a41_payload=p,client=Fake())
    except Exception as exc: assert 'A4_1_PREFIX_COVERAGE_INCOMPLETE' in str(exc)
    else: raise AssertionError('must fail closed')


class FakeFourChar(Fake):
    def exchange_info_payload(self):
        return {"symbols":[
            {"symbol":"ARBUSDT","baseAsset":"ARB","quoteAsset":"USDT","status":"TRADING","isSpotTradingAllowed":True},
            {"symbol":"ARBU","baseAsset":"ARB","quoteAsset":"U","status":"TRADING","isSpotTradingAllowed":True},
        ]}

    def trade_rows_through_end(self,symbol,*,end_ms):
        self.trade_request_count += 1
        rows = [{
            "symbol":"ARBU","id":1,"orderId":101,"orderListId":-1,
            "price":"1","qty":"2","quoteQty":"2","commission":"0",
            "commissionAsset":"U","time":500,"isBuyer":True,
            "isMaker":False,"isBestMatch":True,
        }]
        return rows, {
            "coverage_complete_through_window_end": True,
            "coverage_reason": "FROM_ID_ZERO_EXHAUSTED",
            "pages": 1,
            "rows": len(rows),
            "requests_used": 1,
        }


def test_four_char_alt_pair_symbol_is_supported():
    a40_payload = {
        "status":"PASS_A4_0_ACCOUNTING_RECONCILIATION_GATE",
        "assets":[{
            "asset":"ARB",
            "classification":"OPENING_QUANTITY_PRESENT_COST_UNKNOWN",
            "reconstructed_opening_residual_quantity":"7",
        }],
    }
    a41_payload = {
        "status":"PASS_A4_1_OPENING_BASIS_NONTRADE_EVIDENCE",
        "schema_version":"1.1.0",
        "prefix_coverage_incomplete_symbol_count":0,
        "window":{"start_ms":1000,"end_ms":2000},
        "asset_evidence":[{
            "asset":"ARB",
            "a4_0_classification":"OPENING_QUANTITY_PRESENT_COST_UNKNOWN",
            "symbols":["ARBUSDT"],
            "evidence_status":"TRADE_DERIVED_BASIS_AVAILABLE_NONTRADE_PROOF_PENDING",
            "trade_derived_opening_quantity":"5",
            "in_window_flexible_reward_amount":"0",
        }],
    }
    out=build_reconciliation_root_cause(
        object(),
        a40_payload=a40_payload,
        a41_payload=a41_payload,
        client=FakeFourChar(True),
    )
    assert out["alternate_symbol_count"] == 1
    assert out["alternate_trade_event_count"] == 1
    assert out["forensic_status_counts"] == {
        "QUANTITY_RECONCILED_BY_ALTERNATE_SPOT_PAIRS":1
    }


class FakeThreeChar(Fake):
    def exchange_info_payload(self):
        return {"symbols":[
            {"symbol":"REUSDT","baseAsset":"RE","quoteAsset":"USDT","status":"TRADING","isSpotTradingAllowed":True},
            {"symbol":"REU","baseAsset":"RE","quoteAsset":"U","status":"TRADING","isSpotTradingAllowed":True},
        ]}

    def trade_rows_through_end(self,symbol,*,end_ms):
        self.trade_request_count += 1
        rows = [{
            "symbol":"REU","id":1,"orderId":101,"orderListId":-1,
            "price":"1","qty":"2","quoteQty":"2","commission":"0",
            "commissionAsset":"U","time":500,"isBuyer":True,
            "isMaker":False,"isBestMatch":True,
        }]
        return rows, {
            "coverage_complete_through_window_end": True,
            "coverage_reason": "FROM_ID_ZERO_EXHAUSTED",
            "pages": 1,
            "rows": len(rows),
            "requests_used": 1,
        }


def test_three_char_alt_pair_symbol_is_supported():
    a40_payload = {
        "status":"PASS_A4_0_ACCOUNTING_RECONCILIATION_GATE",
        "assets":[{
            "asset":"RE",
            "classification":"OPENING_QUANTITY_PRESENT_COST_UNKNOWN",
            "reconstructed_opening_residual_quantity":"7",
        }],
    }
    a41_payload = {
        "status":"PASS_A4_1_OPENING_BASIS_NONTRADE_EVIDENCE",
        "schema_version":"1.1.0",
        "prefix_coverage_incomplete_symbol_count":0,
        "window":{"start_ms":1000,"end_ms":2000},
        "asset_evidence":[{
            "asset":"RE",
            "a4_0_classification":"OPENING_QUANTITY_PRESENT_COST_UNKNOWN",
            "symbols":["REUSDT"],
            "evidence_status":"TRADE_DERIVED_BASIS_AVAILABLE_NONTRADE_PROOF_PENDING",
            "trade_derived_opening_quantity":"5",
            "in_window_flexible_reward_amount":"0",
        }],
    }
    out=build_reconciliation_root_cause(
        object(),
        a40_payload=a40_payload,
        a41_payload=a41_payload,
        client=FakeThreeChar(True),
    )
    assert out["alternate_symbol_count"] == 1
    assert out["alternate_trade_event_count"] == 1
    assert out["forensic_status_counts"] == {
        "QUANTITY_RECONCILED_BY_ALTERNATE_SPOT_PAIRS":1
    }
