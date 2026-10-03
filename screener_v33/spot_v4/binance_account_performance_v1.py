from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from decimal import Decimal, InvalidOperation
from typing import Any, Mapping, Sequence
from zoneinfo import ZoneInfo

from .binance_account_intelligence_security_v1 import AccountIntelligenceCredentials, evaluate_permission_payload
from .binance_account_trade_fill_ledger_v1 import BinanceTradeFillReadOnlyClient, TRADE_LIMIT, parse_exchange_info, parse_trade_rows
from .binance_account_cashflow_ledger_v1 import DEPOSIT_PATH, WITHDRAW_PATH, DEPOSIT_WITHDRAW_PAGE_SIZE

MODEL='SPOT_V4_BINANCE_ACCOUNT_PERFORMANCE_V1'
SCHEMA_VERSION='1.0.0'
PASS_STATUS='PASS_ACCOUNT_PERFORMANCE_V1'
PASS_A2='PASS_A2_CURRENT_SPOT_AND_FLEXIBLE_EARN_NAV'
PASS_A32='PASS_A3_2_ACCOUNT_TRADE_FILL_LEDGER'
WIB=ZoneInfo('Asia/Jakarta')
MIN_DETAIL_PRICE_USDT=Decimal('1')
MAX_HISTORY_PAGES_PER_SYMBOL=20
MAX_TRADE_REQUESTS=60
MAX_CASHFLOW_PAGES=20
SAFETY={'decision_authority':'NONE','execution_effect':'NONE','order_create':'FORBIDDEN','order_cancel':'FORBIDDEN','transfer_create':'FORBIDDEN','withdraw_create':'FORBIDDEN','ready_mutation':False,'paper_mutation':False,'telegram_mutation':False,'be_mutation':False,'live_order_change':False}

class AccountPerformanceError(RuntimeError): pass

def _dec(value:Any,*,field_name:str)->Decimal:
    try: out=Decimal(str(value))
    except (InvalidOperation,TypeError,ValueError) as exc: raise AccountPerformanceError(f'INVALID_DECIMAL:{field_name}') from exc
    if not out.is_finite(): raise AccountPerformanceError(f'NONFINITE_DECIMAL:{field_name}')
    return out

def _fmt(value:Decimal)->str: return '0' if value==0 else format(value.normalize(),'f')
def _ms(dt:datetime)->int: return int(dt.astimezone(UTC).timestamp()*1000)

def _parse_utc(value:Any,*,field_name:str)->datetime:
    raw=str(value or '').strip()
    if not raw: raise AccountPerformanceError(f'MISSING_TIMESTAMP:{field_name}')
    try: return datetime.fromisoformat(raw.replace('Z','+00:00')).astimezone(UTC)
    except ValueError as exc: raise AccountPerformanceError(f'INVALID_TIMESTAMP:{field_name}') from exc

def _period_boundaries(end_ms:int)->dict[str,dict[str,Any]]:
    end_utc=datetime.fromtimestamp(end_ms/1000,tz=UTC); end_wib=end_utc.astimezone(WIB)
    day_start=end_wib.replace(hour=0,minute=0,second=0,microsecond=0)
    week_start=day_start-timedelta(days=day_start.weekday())
    month_start=day_start.replace(day=1)
    return {
      'daily':{'start_ms':_ms(day_start),'end_ms':end_ms,'label':day_start.date().isoformat(),'definition':'CURRENT_WIB_CALENDAR_DAY'},
      'weekly':{'start_ms':_ms(week_start),'end_ms':end_ms,'label':f'{week_start.date().isoformat()}..{end_wib.date().isoformat()}','definition':'WEEK_TO_DATE_MONDAY_WIB'},
      'monthly':{'start_ms':_ms(month_start),'end_ms':end_ms,'label':end_wib.strftime('%Y-%m'),'definition':'MONTH_TO_DATE_WIB'},
    }

@dataclass(slots=True)
class BinanceAccountPerformanceReadOnlyClient(BinanceTradeFillReadOnlyClient):
    max_trade_requests:int=MAX_TRADE_REQUESTS
    cashflow_request_count:int=field(default=0,init=False)

    def full_trade_rows_through_end(self,symbol:str,*,end_ms:int):
        before=self.trade_request_count; from_id=0; pages=0; rows_all=[]; seen=set(); complete=False; reason='UNKNOWN'
        while pages<MAX_HISTORY_PAGES_PER_SYMBOL:
            rows=self._request_trade_rows(symbol,(("fromId",str(from_id)),)); pages+=1
            if not rows: complete=True; reason='FROM_ID_ZERO_EXHAUSTED'; break
            checked=[]
            for row in rows:
                try: trade_id=int(row.get('id')); event_ms=int(row.get('time'))
                except (TypeError,ValueError) as exc: raise AccountPerformanceError(f'TRADE_ID_OR_TIME_INVALID:{symbol}') from exc
                if trade_id<from_id: raise AccountPerformanceError(f'TRADE_ID_REGRESSION:{symbol}:{trade_id}<{from_id}')
                if trade_id in seen: raise AccountPerformanceError(f'DUPLICATE_TRADE_ID:{symbol}:{trade_id}')
                seen.add(trade_id); checked.append((trade_id,event_ms,row))
            checked.sort(key=lambda x:x[0]); rows_all.extend(x[2] for x in checked)
            if any(t>end_ms for _,t,_ in checked): complete=True; reason='REPORT_END_REACHED'; break
            if len(rows)<TRADE_LIMIT: complete=True; reason='FROM_ID_ZERO_EXHAUSTED'; break
            nxt=max(x[0] for x in checked)+1
            if nxt<=from_id: raise AccountPerformanceError(f'TRADE_ID_NOT_ADVANCING:{symbol}')
            from_id=nxt
        else: reason='PER_SYMBOL_HISTORY_PAGE_BUDGET_EXCEEDED'
        return rows_all,{'coverage_complete_through_report_end':complete,'coverage_reason':reason,'pages':pages,'rows':len(rows_all),'requests_used':self.trade_request_count-before}

    def _wallet_rows(self,path:str,*,start_ms:int,end_ms:int):
        rows=[]; offset=0
        for _ in range(MAX_CASHFLOW_PAGES):
            self.cashflow_request_count+=1
            body=self._signed_get(path,(("startTime",str(start_ms)),("endTime",str(end_ms)),("offset",str(offset)),("limit",str(DEPOSIT_WITHDRAW_PAGE_SIZE))))
            if not isinstance(body,list): raise AccountPerformanceError(f'WALLET_HISTORY_NOT_LIST:{path}')
            rows.extend(body)
            if len(body)<DEPOSIT_WITHDRAW_PAGE_SIZE: return rows
            offset+=DEPOSIT_WITHDRAW_PAGE_SIZE
        raise AccountPerformanceError(f'WALLET_HISTORY_PAGE_LIMIT:{path}')

    def deposit_rows(self,*,start_ms:int,end_ms:int): return self._wallet_rows(DEPOSIT_PATH,start_ms=start_ms,end_ms=end_ms)
    def withdrawal_rows(self,*,start_ms:int,end_ms:int): return self._wallet_rows(WITHDRAW_PATH,start_ms=start_ms,end_ms=end_ms)

def _validate_inputs(a2:Mapping[str,Any],a32:Mapping[str,Any])->int:
    if a2.get('status')!=PASS_A2: raise AccountPerformanceError('A2_DEPENDENCY_NOT_PASS')
    if a32.get('status')!=PASS_A32: raise AccountPerformanceError('A3_2_DEPENDENCY_NOT_PASS')
    cov=a32.get('coverage')
    if not isinstance(cov,Mapping) or cov.get('candidate_symbol_trade_history_complete') is not True: raise AccountPerformanceError('A3_2_CANDIDATE_COVERAGE_INCOMPLETE')
    end_ms=int(_parse_utc(a2.get('evaluated_at'),field_name='A2_EVALUATED_AT').timestamp()*1000)
    w=a32.get('window')
    if not isinstance(w,Mapping): raise AccountPerformanceError('A3_2_WINDOW_NOT_OBJECT')
    try: a32_end=int(w['end_ms'])
    except (KeyError,TypeError,ValueError) as exc: raise AccountPerformanceError('A3_2_WINDOW_INVALID') from exc
    if abs(end_ms-a32_end)>5*60*1000: raise AccountPerformanceError(f'A2_A3_2_TEMPORAL_MISMATCH:{end_ms-a32_end}ms')
    return end_ms

def _ticker_prices(payload:Any)->dict[str,Decimal]:
    if not isinstance(payload,list): raise AccountPerformanceError('TICKER_PRICE_RESPONSE_NOT_LIST')
    out={}
    for row in payload:
        if not isinstance(row,Mapping): continue
        symbol=str(row.get('symbol') or '').strip().upper()
        if symbol and row.get('price') is not None: out[symbol]=_dec(row['price'],field_name=f'TICKER:{symbol}')
    if not out: raise AccountPerformanceError('TICKER_PRICE_MAP_EMPTY')
    return out

def _symbol_universe(a32,exchange,prices):
    events=a32.get('events')
    if not isinstance(events,list): raise AccountPerformanceError('A3_2_EVENTS_NOT_LIST')
    symbols=sorted({str(r.get('symbol') or '').upper() for r in events if isinstance(r,Mapping) and r.get('symbol')})
    counts=Counter(str(r.get('symbol') or '').upper() for r in events if isinstance(r,Mapping) and r.get('symbol'))
    eligible=[]; low=[]; unpriced=[]; unsupported=[]
    for symbol in symbols:
        meta=exchange.get(symbol)
        if meta is None: raise AccountPerformanceError(f'SYMBOL_MISSING_FROM_EXCHANGE_INFO:{symbol}')
        if str(meta.get('quote_asset') or '').upper()!='USDT': unsupported.append(symbol); continue
        price=prices.get(symbol)
        if price is None: unpriced.append(symbol)
        elif price<MIN_DETAIL_PRICE_USDT: low.append(symbol)
        else: eligible.append(symbol)
    return {'eligible_symbols':eligible,'low_price_symbols':low,'unpriced_symbols':unpriced,'unsupported_quote_symbols':unsupported,'eligible_fill_count_in_a3_2':sum(counts[s] for s in eligible),'low_price_fill_count_in_a3_2':sum(counts[s] for s in low),'unpriced_fill_count_in_a3_2':sum(counts[s] for s in unpriced),'unsupported_quote_fill_count_in_a3_2':sum(counts[s] for s in unsupported)}

def _realized_events(symbol:str,events:Sequence[Mapping[str,Any]]):
    quantity=Decimal(0); carrying=Decimal(0); realized=[]; blocker=None
    for row in sorted(events,key=lambda x:(int(x['event_time_ms']),str(x['event_id']))):
        qty=_dec(row['qty'],field_name=f"{row['event_id']}:qty"); quote_qty=_dec(row['quote_qty'],field_name=f"{row['event_id']}:quote_qty"); fee=_dec(row.get('commission',0),field_name=f"{row['event_id']}:fee")
        base=str(row['base_asset']).upper(); quote=str(row['quote_asset']).upper(); fee_asset=str(row.get('commission_asset') or '').upper()
        if fee and fee_asset not in (base,quote): blocker='THIRD_ASSET_FEE_REQUIRES_HISTORICAL_VALUATION'; break
        if row['side']=='BUY':
            received=qty-(fee if fee_asset==base else Decimal(0)); cost=quote_qty+(fee if fee_asset==quote else Decimal(0))
            if received<=0: blocker='NONPOSITIVE_BASE_RECEIVED'; break
            quantity+=received; carrying+=cost; continue
        if row['side']!='SELL': blocker='INVALID_SIDE'; break
        disposed=qty+(fee if fee_asset==base else Decimal(0)); proceeds=quote_qty-(fee if fee_asset==quote else Decimal(0))
        if quantity<=0 or disposed>quantity+Decimal('0.00000001'): blocker='PRIOR_OR_NONTRADE_INVENTORY_REQUIRED'; break
        avg=carrying/quantity; cost_removed=avg*disposed; pnl=proceeds-cost_removed; quantity-=disposed; carrying-=cost_removed
        if abs(quantity)<=Decimal('0.00000001'): quantity=Decimal(0); carrying=Decimal(0)
        realized.append({'symbol':symbol,'event_id':row['event_id'],'event_time_ms':int(row['event_time_ms']),'event_time_wib':row.get('event_time_wib'),'side':'SELL','proceeds_usdt':_fmt(proceeds),'cost_basis_usdt':_fmt(cost_removed),'realized_pnl_usdt':_fmt(pnl)})
    return realized,{'status':'PASS' if blocker is None else 'BLOCKED','blocker':blocker,'ending_quantity_from_trade_history':_fmt(quantity),'ending_carrying_cost_usdt':_fmt(carrying),'realized_sell_event_count':len(realized)}

def _aggregate_trade_period(realized_events,*,start_ms:int,end_ms:int):
    rows=[r for r in realized_events if start_ms<=int(r['event_time_ms'])<=end_ms]; pnls=[_dec(r['realized_pnl_usdt'],field_name=f"{r['event_id']}:pnl") for r in rows]
    gp=sum((x for x in pnls if x>0),Decimal(0)); gl=sum((-x for x in pnls if x<0),Decimal(0)); net=sum(pnls,Decimal(0)); pos=sum(1 for x in pnls if x>0); neg=sum(1 for x in pnls if x<0)
    return {'realized_sell_fill_count':len(rows),'positive_realized_sell_fill_count':pos,'negative_realized_sell_fill_count':neg,'flat_realized_sell_fill_count':len(rows)-pos-neg,'gross_realized_profit_usdt':_fmt(gp),'gross_realized_loss_usdt':_fmt(-gl),'net_realized_trading_result_usdt':_fmt(net),'win_rate_pct':round(pos/(pos+neg)*100,4) if pos+neg else None,'profit_factor':_fmt(gp/gl) if gl>0 else (None if gp==0 else 'INF')}

def _aggregate_asset_amounts(rows,*,asset_key,amount_key):
    out=defaultdict(Decimal)
    for row in rows:
        asset=str(row.get(asset_key) or '').strip().upper()
        if not asset: raise AccountPerformanceError('CASHFLOW_ASSET_MISSING')
        out[asset]+=_dec(row.get(amount_key),field_name=f'CASHFLOW:{asset}:{amount_key}')
    return {a:_fmt(v) for a,v in sorted(out.items())}

def _cashflow_period(client,*,start_ms,end_ms):
    deps=[r for r in client.deposit_rows(start_ms=start_ms,end_ms=end_ms) if int(r.get('status'))==1]
    wds=[r for r in client.withdrawal_rows(start_ms=start_ms,end_ms=end_ms) if int(r.get('status'))==6]
    dep=_aggregate_asset_amounts(deps,asset_key='coin',amount_key='amount'); wd=_aggregate_asset_amounts(wds,asset_key='coin',amount_key='amount'); fee=_aggregate_asset_amounts(wds,asset_key='coin',amount_key='transactionFee')
    dep_u=_dec(dep.get('USDT',0),field_name='USDT_DEP'); wd_u=_dec(wd.get('USDT',0),field_name='USDT_WD'); fee_u=_dec(fee.get('USDT',0),field_name='USDT_WD_FEE')
    return {'deposit_count':len(deps),'withdrawal_count':len(wds),'deposits_by_asset':dep,'withdrawals_by_asset':wd,'withdrawal_fees_by_asset':fee,'direct_usdt_deposit_amount':_fmt(dep_u),'direct_usdt_withdrawal_amount':_fmt(wd_u),'direct_usdt_withdrawal_fee':_fmt(fee_u),'direct_usdt_wallet_outflow':_fmt(wd_u+fee_u),'economic_treatment':{'deposit':'EXTERNAL_CAPITAL_IN_NOT_TRADING_PROFIT','withdrawal':'EXTERNAL_CAPITAL_OUT_NOT_TRADING_LOSS','withdrawal_fee':'WALLET_EXTRACTION_COST_NOT_TRADING_PNL','non_usdt_flow_valuation':'NOT_CONVERTED_TO_USDT_IN_V1'}}

def build_account_performance(credentials:AccountIntelligenceCredentials,*,a2_payload:Mapping[str,Any],a32_payload:Mapping[str,Any],client:BinanceAccountPerformanceReadOnlyClient|Any|None=None):
    end_ms=_validate_inputs(a2_payload,a32_payload); active=client or BinanceAccountPerformanceReadOnlyClient(credentials)
    permission=evaluate_permission_payload(active.permission_payload())
    if not permission['accepted']: return {'model':MODEL,'schema_version':SCHEMA_VERSION,'status':'FAIL_ACCOUNT_PERFORMANCE_A1_PERMISSION_RECHECK','permission_contract':permission,**SAFETY}
    exchange=parse_exchange_info(active.exchange_info_payload()); prices=_ticker_prices(active.all_prices_payload()); universe=_symbol_universe(a32_payload,exchange,prices)
    realized=[]; symbol_results=[]
    for symbol in universe['eligible_symbols']:
        raw,cov=active.full_trade_rows_through_end(symbol,end_ms=end_ms); parsed=parse_trade_rows(symbol,raw,exchange_symbols=exchange,quote_assets=('USDT',)); selected=[r for r in parsed if int(r['event_time_ms'])<=end_ms]
        if not cov['coverage_complete_through_report_end']:
            symbol_results.append({'symbol':symbol,'current_price_usdt':_fmt(prices[symbol]),'status':'EXCLUDED_FROM_REALIZED_PNL','blocker':'FULL_TRADE_HISTORY_COVERAGE_INCOMPLETE','history_coverage':cov,'history_fill_count':len(selected),'realized_sell_event_count':0}); continue
        reals,acct=_realized_events(symbol,selected); status='INCLUDED_IN_REALIZED_PNL' if acct['status']=='PASS' else 'EXCLUDED_FROM_REALIZED_PNL'
        if acct['status']=='PASS': realized.extend(reals)
        symbol_results.append({'symbol':symbol,'current_price_usdt':_fmt(prices[symbol]),'history_coverage':cov,'history_fill_count':len(selected),**acct,'status':status,'accounting_status':acct['status']})
    periods=_period_boundaries(end_ms); period_results={}
    for name,b in periods.items(): period_results[name]={**b,'trading':_aggregate_trade_period(realized,start_ms=int(b['start_ms']),end_ms=int(b['end_ms'])),'cashflow':_cashflow_period(active,start_ms=int(b['start_ms']),end_ms=int(b['end_ms']))}
    daily_map=defaultdict(list)
    for row in realized:
        day=datetime.fromtimestamp(int(row['event_time_ms'])/1000,tz=UTC).astimezone(WIB).date().isoformat(); daily_map[day].append(row)
    daily=[]
    for day,rows in sorted(daily_map.items()):
        start=datetime.fromisoformat(day).replace(tzinfo=WIB); finish=start+timedelta(days=1)-timedelta(milliseconds=1); daily.append({'date_wib':day,**_aggregate_trade_period(rows,start_ms=_ms(start),end_ms=_ms(finish))})
    val=a2_payload.get('valuation')
    if not isinstance(val,Mapping): raise AccountPerformanceError('A2_VALUATION_NOT_OBJECT')
    nav=_dec(val.get('account_nav_usdt'),field_name='A2_NAV'); cash=_dec(val.get('available_cash_usdt'),field_name='A2_CASH')
    included=[r['symbol'] for r in symbol_results if r['status']=='INCLUDED_IN_REALIZED_PNL']; blocked=[{'symbol':r['symbol'],'blocker':r['blocker']} for r in symbol_results if r['status']=='EXCLUDED_FROM_REALIZED_PNL']
    report_start=int(a32_payload['window']['start_ms'])
    for item in period_results.values(): item['trade_discovery_period_complete']=int(item['start_ms'])>=report_start
    return {'model':MODEL,'schema_version':SCHEMA_VERSION,'status':PASS_STATUS,'report_end_ms':end_ms,'report_end_wib':datetime.fromtimestamp(end_ms/1000,tz=UTC).astimezone(WIB).isoformat(),'account_snapshot':{'account_nav_usdt':_fmt(nav),'available_cash_usdt':_fmt(cash),'held_asset_value_usdt':_fmt(nav-cash),'source':'A2_BINANCE_SPOT_PLUS_FLEXIBLE_EARN'},'trade_scope':{'detail_price_filter_usdt':_fmt(MIN_DETAIL_PRICE_USDT),'price_filter_basis':'CURRENT_USDT_TICKER_AT_REPORT_RUN','coin_below_1_usdt_policy':'EXCLUDED_FROM_DETAILED_REALIZED_TRADE_PNL','coin_below_1_usdt_nav_policy':'STILL_INCLUDED_IN_ACCOUNT_NAV','eligible_symbol_count':len(universe['eligible_symbols']),'included_realized_pnl_symbol_count':len(included),'blocked_realized_pnl_symbol_count':len(blocked),'low_price_excluded_symbol_count':len(universe['low_price_symbols']),'unpriced_excluded_symbol_count':len(universe['unpriced_symbols']),'eligible_fill_count_in_a3_2':universe['eligible_fill_count_in_a3_2'],'low_price_excluded_fill_count_in_a3_2':universe['low_price_fill_count_in_a3_2']},'included_realized_pnl_symbols':included,'blocked_realized_pnl_symbols':blocked,'symbol_results':symbol_results,'periods':period_results,'daily_trade_series':daily,'cashflow_semantics':{'deposit':'REMAINS_DEPOSIT_NOT_TRADING_PROFIT','withdrawal':'REMAINS_WITHDRAWAL_NOT_TRADING_LOSS','internal_transfer':'NOT_INCLUDED_AS_EXTERNAL_CASHFLOW'},'result_scope':{'realized_trading_result':'PARTIAL' if blocked else 'COMPLETE_FOR_CURRENT_PRICE_GE_1_USDT_SCOPE','account_total_return':'NOT_COMPUTED_WITHOUT_PERIOD_OPENING_NAV_SNAPSHOT','unrealized_pnl':'NOT_INCLUDED_IN_REALIZED_TRADING_RESULT'},'trade_request_count':active.trade_request_count,'cashflow_request_count':active.cashflow_request_count,'permission_contract':permission,**SAFETY}
