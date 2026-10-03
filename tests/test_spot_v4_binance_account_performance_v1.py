from datetime import UTC,datetime
from decimal import Decimal
from screener_v33.spot_v4.binance_account_performance_v1 import _period_boundaries,_realized_events,build_account_performance
def permission(): return {'ipRestrict':True,'enableReading':True,'enableWithdrawals':False,'enableInternalTransfer':False,'enableMargin':False,'enableFutures':False,'permitsUniversalTransfer':False,'enableVanillaOptions':False,'enableFixApiTrade':False,'enableFixReadOnly':False,'enableSpotAndMarginTrading':False,'enablePortfolioMarginTrading':False}
def trade(symbol,i,ms,side,qty,quote): return {'symbol':symbol,'id':i,'orderId':1000+i,'orderListId':-1,'price':str(Decimal(quote)/Decimal(qty)),'qty':str(qty),'quoteQty':str(quote),'commission':'0','commissionAsset':'USDT','time':ms,'isBuyer':side=='BUY','isMaker':False,'isBestMatch':True}
def parsed(eid,ms,side,qty,quote): return {'event_id':eid,'event_time_ms':ms,'event_time_wib':None,'side':side,'qty':str(qty),'quote_qty':str(quote),'commission':'0','commission_asset':'USDT','base_asset':'AAA','quote_asset':'USDT'}
class Fake:
    def __init__(self): self.trade_request_count=0; self.cashflow_request_count=0
    def permission_payload(self): return permission()
    def exchange_info_payload(self): return {'symbols':[{'symbol':'AAAUSDT','baseAsset':'AAA','quoteAsset':'USDT','status':'TRADING','isSpotTradingAllowed':True},{'symbol':'LOWUSDT','baseAsset':'LOW','quoteAsset':'USDT','status':'TRADING','isSpotTradingAllowed':True}]}
    def all_prices_payload(self): return [{'symbol':'AAAUSDT','price':'2'},{'symbol':'LOWUSDT','price':'0.5'}]
    def full_trade_rows_through_end(self,symbol,*,end_ms):
        self.trade_request_count+=1
        if symbol=='LOWUSDT':
            rows=[trade('LOWUSDT',10,1000,'BUY','100','40'),trade('LOWUSDT',11,2000,'SELL','100','50')]
        else:
            rows=[trade('AAAUSDT',1,1000,'BUY','10','10'),trade('AAAUSDT',2,2000,'SELL','5','10')]
        return rows,{'coverage_complete_through_report_end':True,'coverage_reason':'FROM_ID_ZERO_EXHAUSTED','pages':1,'rows':len(rows),'requests_used':1}
    def deposit_rows(self,*,start_ms,end_ms): self.cashflow_request_count+=1; return [{'id':'d1','coin':'USDT','amount':'100','status':1}]
    def withdrawal_rows(self,*,start_ms,end_ms): self.cashflow_request_count+=1; return [{'id':'w1','coin':'USDT','amount':'20','transactionFee':'1','status':6}]
    def fiat_sell_rows(self,*,start_ms,end_ms):
        self.cashflow_request_count+=1
        return [{'orderNo':'f1','sourceAmount':'360000','fiatCurrency':'IDR','obtainAmount':'20.29150544','cryptoCurrency':'USDT','totalFee':'0','status':'Completed','createTime':start_ms+1,'updateTime':start_ms+2}]
def a2():
    end=datetime(2026,10,3,0,44,56,tzinfo=UTC); return {'status':'PASS_A2_CURRENT_SPOT_AND_FLEXIBLE_EARN_NAV','evaluated_at':end.isoformat().replace('+00:00','Z'),'valuation':{'account_nav_usdt':'503','available_cash_usdt':'499'}}
def a32():
    end=int(datetime(2026,10,3,0,44,56,tzinfo=UTC).timestamp()*1000); return {'status':'PASS_A3_2_ACCOUNT_TRADE_FILL_LEDGER','coverage':{'candidate_symbol_trade_history_complete':True},'window':{'start_ms':end-29*24*60*60*1000,'end_ms':end},'events':[{'symbol':'AAAUSDT','side':'SELL','event_time_ms':end-1000},{'symbol':'LOWUSDT','side':'SELL','event_time_ms':end-1000}]}
def test_wac_realized_pnl():
    r,m=_realized_events('AAAUSDT',[parsed('x1',1000,'BUY','10','10'),parsed('x2',2000,'SELL','5','10')]); assert m['status']=='PASS'; assert r[0]['realized_pnl_usdt']=='5'
def test_prior_inventory_blocks_symbol():
    r,m=_realized_events('AAAUSDT',[parsed('x1',1000,'SELL','1','2')]); assert r==[]; assert m['blocker']=='PRIOR_OR_NONTRADE_INVENTORY_REQUIRED'
def test_wib_boundaries():
    end=int(datetime(2026,10,3,0,44,56,tzinfo=UTC).timestamp()*1000); p=_period_boundaries(end); assert p['daily']['label']=='2026-10-03'; assert p['weekly']['label'].startswith('2026-09-28'); assert p['monthly']['label']=='2026-10'
def test_account_performance_includes_closed_trade_below_one_and_separates_fiat_cashout():
    out=build_account_performance(object(),a2_payload=a2(),a32_payload=a32(),client=Fake())
    assert out['status']=='PASS_ACCOUNT_PERFORMANCE_V1'
    assert out['schema_version']=='1.1.0'
    assert out['trade_scope']['report_symbol_count']==2
    assert out['trade_scope']['low_price_report_symbol_count']==1
    assert set(out['included_realized_pnl_symbols'])=={'AAAUSDT','LOWUSDT'}
    assert out['account_snapshot']['account_nav_usdt']=='503'
    for period in out['periods'].values():
        assert period['cashflow']['direct_usdt_deposit_amount']=='100'
        assert period['cashflow']['direct_usdt_withdrawal_amount']=='20'
        assert period['cashflow']['direct_usdt_withdrawal_fee']=='1'
        assert period['cashflow']['fiat_sell_usdt_cash_out']=='20.29150544'
        assert period['cashflow']['total_usdt_cash_out_including_fiat_sell']=='41.29150544'
def test_temporal_mismatch_fails_closed():
    p=a2(); p['evaluated_at']='2026-10-03T02:00:00Z'
    try: build_account_performance(object(),a2_payload=p,a32_payload=a32(),client=Fake())
    except Exception as exc: assert 'A2_A3_2_TEMPORAL_MISMATCH' in str(exc)
    else: raise AssertionError('must fail closed')


def test_sub_one_cut_loss_is_realized_not_filtered():
    rows=[
        parsed('c1',1000,'BUY','18890','267.8602'),
        parsed('c2',2000,'SELL','18871','257.58915'),
    ]
    rows[0]['commission']='18.89'; rows[0]['commission_asset']='AAA'
    rows[1]['commission']='0.25758915'; rows[1]['commission_asset']='USDT'
    realized,meta=_realized_events('AAAUSDT',rows)
    assert meta['status']=='PASS'
    assert len(realized)==1
    pnl=float(realized[0]['realized_pnl_usdt'])
    assert -10.54 < pnl < -10.51


def test_fiat_empty_null_data_with_zero_total_is_empty_history():
    from screener_v33.spot_v4.binance_account_performance_v1 import BinanceAccountPerformanceReadOnlyClient
    class C(BinanceAccountPerformanceReadOnlyClient):
        def __init__(self): pass
        cashflow_request_count=0
        def _signed_get(self,path,params):
            return {"code":"000000","message":"success","data":None,"total":0,"success":True}
    c=C()
    assert c.fiat_sell_rows(start_ms=1,end_ms=2)==[]


def test_fiat_nonlist_nonempty_shape_fails_closed():
    from screener_v33.spot_v4.binance_account_performance_v1 import BinanceAccountPerformanceReadOnlyClient
    class C(BinanceAccountPerformanceReadOnlyClient):
        def __init__(self): pass
        cashflow_request_count=0
        def _signed_get(self,path,params):
            return {"code":"000000","message":"success","data":{"rows":[]},"total":1,"success":True}
    c=C()
    try:
        c.fiat_sell_rows(start_ms=1,end_ms=2)
    except Exception as exc:
        assert "FIAT_PAYMENTS_DATA_NOT_LIST:dict" in str(exc)
        assert "rows" in str(exc)
    else:
        raise AssertionError("must fail closed on undocumented non-list shape")
