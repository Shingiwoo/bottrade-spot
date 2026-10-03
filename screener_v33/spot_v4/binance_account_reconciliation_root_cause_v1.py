from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any, Mapping, Sequence

from .binance_account_intelligence_security_v1 import AccountIntelligenceCredentials, evaluate_permission_payload
from .binance_account_opening_basis_evidence_v1 import BinanceOpeningBasisReadOnlyClient
from .binance_account_trade_fill_ledger_v1 import TRADE_LIMIT, parse_exchange_info, parse_trade_rows

MODEL='SPOT_V4_BINANCE_ACCOUNT_RECONCILIATION_ROOT_CAUSE_V1'
SCHEMA_VERSION='1.0.0'
PASS_STATUS='PASS_A4_2_RECONCILIATION_ROOT_CAUSE_FORENSIC'
PASS_A40='PASS_A4_0_ACCOUNTING_RECONCILIATION_GATE'
PASS_A41='PASS_A4_1_OPENING_BASIS_NONTRADE_EVIDENCE'
TARGET_EVIDENCE_STATUS='TRADE_DERIVED_BASIS_AVAILABLE_NONTRADE_PROOF_PENDING'
MAX_ALT_SYMBOLS=40
MAX_TRADE_REQUESTS=80
MAX_PAGES_PER_SYMBOL=10
QUANTITY_TOLERANCE=Decimal('0.00000001')

SAFETY={'decision_authority':'NONE','execution_effect':'NONE','order_create':'FORBIDDEN','order_cancel':'FORBIDDEN','transfer_create':'FORBIDDEN','withdraw_create':'FORBIDDEN','ready_mutation':False,'paper_mutation':False,'telegram_mutation':False,'be_mutation':False,'live_order_change':False,'realized_pnl_computation_enabled':False}

class ReconciliationRootCauseError(RuntimeError):
    pass

def _decimal(value:Any,*,field:str)->Decimal:
    try: out=Decimal(str(value))
    except (InvalidOperation,TypeError,ValueError) as exc: raise ReconciliationRootCauseError(f'INVALID_DECIMAL:{field}') from exc
    if not out.is_finite(): raise ReconciliationRootCauseError(f'NONFINITE_DECIMAL:{field}')
    return out

def _fmt(value:Decimal)->str:
    return '0' if value==0 else format(value.normalize(),'f')

@dataclass(slots=True)
class BinanceA42ReadOnlyClient(BinanceOpeningBasisReadOnlyClient):
    max_trade_requests:int=MAX_TRADE_REQUESTS

    def trade_rows_through_end(self,symbol:str,*,end_ms:int):
        before=self.trade_request_count; from_id=0; pages=0; all_rows=[]; seen=set(); complete=False; reason='UNKNOWN'
        while pages < MAX_PAGES_PER_SYMBOL:
            rows=self._request_trade_rows(symbol,(("fromId",str(from_id)),))
            pages+=1
            if not rows:
                complete=True; reason='FROM_ID_ZERO_EXHAUSTED'; break
            validated=[]
            for row in rows:
                try: trade_id=int(row.get('id')); event_ms=int(row.get('time'))
                except (TypeError,ValueError) as exc: raise ReconciliationRootCauseError(f'ALT_TRADE_ID_OR_TIME_INVALID:{symbol}') from exc
                if trade_id < from_id: raise ReconciliationRootCauseError(f'ALT_FROM_ID_REGRESSION:{symbol}:{trade_id}<{from_id}')
                if trade_id in seen: raise ReconciliationRootCauseError(f'ALT_DUPLICATE_TRADE_ID:{symbol}:{trade_id}')
                seen.add(trade_id); validated.append((trade_id,event_ms,row))
            validated.sort(key=lambda x:x[0]); all_rows.extend(x[2] for x in validated)
            if any(event_ms > end_ms for _,event_ms,_ in validated):
                complete=True; reason='ACCOUNTING_WINDOW_END_REACHED'; break
            if len(rows) < TRADE_LIMIT:
                complete=True; reason='FROM_ID_ZERO_EXHAUSTED'; break
            next_from_id=max(x[0] for x in validated)+1
            if next_from_id <= from_id: raise ReconciliationRootCauseError(f'ALT_FROM_ID_NOT_ADVANCING:{symbol}')
            from_id=next_from_id
        else:
            reason='PER_SYMBOL_PAGE_BUDGET_EXCEEDED'
        return all_rows,{'coverage_complete_through_window_end':complete,'coverage_reason':reason,'pages':pages,'rows':len(all_rows),'requests_used':self.trade_request_count-before}

def _validate_inputs(a40:Mapping[str,Any],a41:Mapping[str,Any]):
    if a40.get('status')!=PASS_A40: raise ReconciliationRootCauseError('A4_0_DEPENDENCY_NOT_PASS')
    if a41.get('status')!=PASS_A41: raise ReconciliationRootCauseError('A4_1_DEPENDENCY_NOT_PASS')
    if a41.get('schema_version')!='1.1.0': raise ReconciliationRootCauseError('A4_1_SCHEMA_1_1_0_REQUIRED')
    if a41.get('prefix_coverage_incomplete_symbol_count')!=0: raise ReconciliationRootCauseError('A4_1_PREFIX_COVERAGE_INCOMPLETE')
    w=a41.get('window')
    if not isinstance(w,Mapping): raise ReconciliationRootCauseError('A4_1_WINDOW_NOT_OBJECT')
    try: start_ms=int(w['start_ms']); end_ms=int(w['end_ms'])
    except (KeyError,TypeError,ValueError) as exc: raise ReconciliationRootCauseError('A4_1_WINDOW_INVALID') from exc
    if end_ms<=start_ms: raise ReconciliationRootCauseError('A4_1_WINDOW_ORDER_INVALID')
    return start_ms,end_ms

def _candidate_rows(a41):
    rows=a41.get('asset_evidence')
    if not isinstance(rows,list): raise ReconciliationRootCauseError('A4_1_ASSET_EVIDENCE_NOT_LIST')
    return [r for r in rows if isinstance(r,Mapping) and r.get('evidence_status')==TARGET_EVIDENCE_STATUS]

def _a40_by_asset(a40):
    rows=a40.get('assets')
    if not isinstance(rows,list): raise ReconciliationRootCauseError('A4_0_ASSETS_NOT_LIST')
    out={}
    for r in rows:
        if not isinstance(r,Mapping): raise ReconciliationRootCauseError('A4_0_ASSET_ROW_NOT_OBJECT')
        a=str(r.get('asset') or '').strip().upper()
        if a: out[a]=r
    return out

def _base_delta(events:Sequence[Mapping[str,Any]])->Decimal:
    out=Decimal(0)
    for row in events:
        qty=_decimal(row.get('qty'),field=f"{row.get('event_id')}:qty")
        fee=_decimal(row.get('commission',0),field=f"{row.get('event_id')}:fee")
        base=str(row.get('base_asset') or '').strip().upper(); fee_asset=str(row.get('commission_asset') or '').strip().upper(); side=str(row.get('side') or '').strip().upper()
        if side=='BUY': delta=qty
        elif side=='SELL': delta=-qty
        else: raise ReconciliationRootCauseError('ALT_TRADE_SIDE_INVALID')
        if fee and fee_asset==base: delta-=fee
        out+=delta
    return out

def build_reconciliation_root_cause(credentials:AccountIntelligenceCredentials,*,a40_payload:Mapping[str,Any],a41_payload:Mapping[str,Any],client:BinanceA42ReadOnlyClient|Any|None=None):
    start_ms,end_ms=_validate_inputs(a40_payload,a41_payload)
    candidates=_candidate_rows(a41_payload); a40_rows=_a40_by_asset(a40_payload)
    active=client or BinanceA42ReadOnlyClient(credentials)
    permission=evaluate_permission_payload(active.permission_payload())
    if not permission['accepted']:
        return {'model':MODEL,'schema_version':SCHEMA_VERSION,'status':'FAIL_A4_2_A1_PERMISSION_RECHECK','permission_contract':permission,**SAFETY}
    exchange=parse_exchange_info(active.exchange_info_payload())
    candidate_assets={str(r['asset']).upper() for r in candidates}
    already_scanned={str(s).upper() for r in candidates for s in r.get('symbols',[])}
    alt_by_asset=defaultdict(list)
    for symbol,meta in exchange.items():
        base=str(meta.get('base_asset') or '').upper()
        if base in candidate_assets and symbol not in already_scanned: alt_by_asset[base].append(symbol)
    alt_symbols=sorted({s for rows in alt_by_asset.values() for s in rows})
    if len(alt_symbols)>MAX_ALT_SYMBOLS: raise ReconciliationRootCauseError(f'ALT_SYMBOL_BUDGET_EXCEEDED:{len(alt_symbols)}>{MAX_ALT_SYMBOLS}')
    symbol_coverage={}; events_by_asset=defaultdict(list); complete_symbols=0
    for symbol in alt_symbols:
        raw,meta=active.trade_rows_through_end(symbol,end_ms=end_ms)
        parsed=parse_trade_rows(symbol,raw,exchange_symbols=exchange,quote_assets=())
        selected=[r for r in parsed if int(r['event_time_ms'])<=end_ms]
        base=str(exchange[symbol]['base_asset']).upper(); events_by_asset[base].extend(selected)
        if meta['coverage_complete_through_window_end']: complete_symbols+=1
        symbol_coverage[symbol]={**meta,'selected_through_window_end':len(selected),'prewindow_rows':sum(1 for r in selected if int(r['event_time_ms'])<start_ms),'inwindow_rows':sum(1 for r in selected if start_ms<=int(r['event_time_ms'])<=end_ms)}
    results=[]; counts=Counter()
    for row in candidates:
        asset=str(row['asset']).upper(); residual=_decimal(a40_rows[asset]['reconstructed_opening_residual_quantity'],field=f'{asset}:residual'); usdt_opening=_decimal(row['trade_derived_opening_quantity'],field=f'{asset}:opening'); reward=_decimal(row.get('in_window_flexible_reward_amount',0),field=f'{asset}:reward')
        ev=events_by_asset.get(asset,[]); pre=[e for e in ev if int(e['event_time_ms'])<start_ms]; inw=[e for e in ev if start_ms<=int(e['event_time_ms'])<=end_ms]
        pre_delta=_base_delta(pre); inw_delta=_base_delta(inw); symbols=alt_by_asset.get(asset,[])
        coverage=all(symbol_coverage[s]['coverage_complete_through_window_end'] is True for s in symbols)
        predicted=usdt_opening+pre_delta+inw_delta+reward; gap=residual-predicted
        if not coverage: status='ALT_PAIR_COVERAGE_INCOMPLETE'
        elif abs(gap)<=QUANTITY_TOLERANCE: status='QUANTITY_RECONCILED_BY_ALTERNATE_SPOT_PAIRS'
        elif ev: status='ALT_PAIR_EVIDENCE_FOUND_BUT_GAP_REMAINS'
        else: status='NO_ALT_PAIR_TRADE_EVIDENCE_GAP_REMAINS'
        counts[status]+=1
        results.append({'asset':asset,'a4_0_classification':row.get('a4_0_classification'),'alternate_symbol_count':len(symbols),'alternate_event_count':len(ev),'alternate_prewindow_event_count':len(pre),'alternate_inwindow_event_count':len(inw),'alternate_prefix_base_delta':_fmt(pre_delta),'alternate_inwindow_base_delta':_fmt(inw_delta),'quantity_gap_after_alt_pair_adjustment':_fmt(gap),'quantity_reconciled':abs(gap)<=QUANTITY_TOLERANCE,'forensic_status':status,'realized_pnl_ready':False,'realized_pnl':None})
    return {'model':MODEL,'schema_version':SCHEMA_VERSION,'status':PASS_STATUS,'window':{'start_ms':start_ms,'end_ms':end_ms},'candidate_asset_count':len(candidates),'alternate_symbol_count':len(alt_symbols),'alternate_symbol_coverage_complete_count':complete_symbols,'alternate_symbol_coverage_incomplete_count':len(alt_symbols)-complete_symbols,'trade_request_count':active.trade_request_count,'alternate_trade_event_count':sum(len(v) for v in events_by_asset.values()),'symbol_coverage':symbol_coverage,'asset_results':results,'forensic_status_counts':dict(sorted(counts.items())),'realized_pnl_ready':False,'realized_pnl_ready_asset_count':0,'realized_pnl':None,'overall_completeness':'PARTIAL','next_gate':{'phase':'P6_A4_2_NONTRADE_FLOW_FORENSIC_IF_GAPS_REMAIN','required':any(r['forensic_status']!='QUANTITY_RECONCILED_BY_ALTERNATE_SPOT_PAIRS' for r in results),'realized_pnl_claim_allowed':False},'permission_contract':permission,**SAFETY}
