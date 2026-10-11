"""P8 QA-only, read-only READY evidence audit. NEVER grants trading authority.

Only the localhost live-root GET is needed for the standard audit. Optional
Binance public market-data GETs require a unique, current canonical READY and
an explicitly supplied sizing/slippage/fee budget. This is NOT BS/BE runtime.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import json
import re
import sys
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT_URL = 'http://127.0.0.1:8877/api/v3/live-root'
BINANCE_PUBLIC = 'https://data-api.binance.vision'
SYMBOL_PATTERN = re.compile(r'^[A-Z0-9]{2,32}USDT$')
IDENTITY = ('opportunity_id', 'generation_id', 'signal_id', 'plan_hash')
FRESH_SECONDS = 300
QUOTE_MAX_SECONDS = 5


def decimal_positive(value):
    try:
        value = Decimal(str(value))
        return value if value.is_finite() and value > 0 else None
    except (InvalidOperation, TypeError, ValueError):
        return None


def timestamp_fresh(value, now, max_seconds=FRESH_SECONDS):
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        instant = datetime.fromisoformat(value.replace('Z', '+00:00'))
        if instant.tzinfo is None:
            return False
        age = (now - instant.astimezone(timezone.utc)).total_seconds()
        return -60 <= age <= max_seconds
    except (TypeError, ValueError, OverflowError):
        return False


def _block(reason, **kwargs):
    return {'verdict': 'BLOCKED', 'reason': reason, 'execution_authority': 'NONE',
            'be_order_authorized': False, 'natural_ready_executable_verified': False,
            **kwargs}


def inspect_ready(root, now, selected_symbol=None):
    """Return one exact current BS/PAPER owner or BLOCKED; never return ENTRY NOW."""
    if not isinstance(root, dict):
        return _block('ROOT_NOT_OBJECT'), None
    ready = root.get('ready_pending_positions')
    open_rows = root.get('open_positions')
    if not isinstance(ready, list) or not isinstance(open_rows, list):
        return _block('CURRENT_POSITION_FEEDS_MALFORMED'), None
    recon = root.get('candidate_reconciliation')
    rows = recon.get('rows') if isinstance(recon, dict) else None
    if not isinstance(rows, list):
        return _block('RECONCILIATION_FEED_MALFORMED'), None
    flagged = [r for r in rows if isinstance(r, dict) and r.get('canonical_ready') is True]
    counts = {'ready_pending_positions': len(ready), 'open_positions': len(open_rows),
              'reconciliation_rows': len(rows), 'reconciliation_ready_flags': len(flagged),
              'cumulative_canonical_ready_count_not_active': root.get('canonical_ready_count')}
    if selected_symbol is not None and not SYMBOL_PATTERN.fullmatch(selected_symbol):
        return _block('INVALID_SELECTED_SYMBOL', counts=counts), None
    if not ready:
        return _block('NO_ACTIVE_PAPER_READY', counts=counts,
                      explanation='Reconciliation READY flag/history cannot substitute for an active PAPER plan.'), None
    matches = [r for r in ready if isinstance(r, dict) and r.get('symbol') == selected_symbol] if selected_symbol else ready
    if selected_symbol and not matches:
        return _block('NO_MATCHING_CURRENT_READY', counts=counts), None
    if len(matches) != 1:
        return _block('MULTIPLE_READY_REQUIRE_EXACT_SYMBOL_OR_UNIQUE_PLAN', counts=counts), None
    p = matches[0]
    if not isinstance(p, dict) or str(p.get('position_state', '')).upper() != 'READY':
        return _block('PAPER_PLAN_NOT_READY', counts=counts), None
    symbol = p.get('symbol')
    if not isinstance(symbol, str) or not SYMBOL_PATTERN.fullmatch(symbol):
        return _block('INVALID_SPOT_SYMBOL', counts=counts), None
    if any(not isinstance(p.get(k), str) or not p[k].strip() for k in IDENTITY):
        return _block('IMMUTABLE_IDENTITY_INCOMPLETE', counts=counts), None
    if any(isinstance(x, dict) and x.get('symbol') == symbol for x in open_rows):
        return _block('DUPLICATE_OPEN_SYMBOL', counts=counts), None
    owners = [r for r in rows if isinstance(r, dict) and r.get('symbol') == symbol and r.get('canonical_ready') is True]
    if len(owners) != 1:
        return _block('AMBIGUOUS_CANONICAL_OWNER', counts=counts), None
    owner = owners[0]
    if any(owner.get(k) != p[k] for k in IDENTITY):
        return _block('OWNER_IDENTITY_MISMATCH', counts=counts), None
    if not (owner.get('current_plan_available') is True
            and owner.get('plan_status') == 'CANONICAL_READY'
            and owner.get('current_ready_identity_source') == 'EXACT_ACTIVE_BS_AND_PAPER_READY'
            and owner.get('canonical_lane_source') == 'CURRENT_BS_EXACT_GENERATION'
            and owner.get('canonical_lane') in ('FAST', 'MEDIUM', 'SWING')
            and owner.get('identity_quality') == 'EXACT_OPPORTUNITY'
            and isinstance(owner.get('source_membership'), list)
            and 'CURRENT_CANONICAL_PLAN' in owner['source_membership']):
        return _block('CURRENT_OWNER_AUTHORITY_UNVERIFIED', counts=counts), None
    ui = root.get('ui')
    if not isinstance(ui, dict) or not timestamp_fresh(ui.get('source_evaluated_at'), now) or not timestamp_fresh(owner.get('evaluated_at'), now):
        return _block('SOURCE_OR_OWNER_STALE', counts=counts), None
    tp = p.get('targets')
    tp1 = decimal_positive(tp[0].get('price')) if isinstance(tp, list) and tp and isinstance(tp[0], dict) else None
    entry = decimal_positive(p.get('entry_reference'))
    invalid = decimal_positive(p.get('invalid_below'))
    lo = decimal_positive(p.get('entry_zone_low'))
    hi = decimal_positive(p.get('entry_zone_high'))
    if not all((tp1, entry, invalid, lo, hi)) or not (invalid < lo <= hi < tp1 and invalid < entry < tp1):
        return _block('IMMUTABLE_ENTRY_GEOMETRY_UNVERIFIED', counts=counts), None
    try:
        hits = int(p.get('highest_tp_hit') or 0)
        if hits < 0: raise ValueError('NEGATIVE_HIT')
    except (ValueError, TypeError, OverflowError):
        return _block('MALFORMED_TP_LIFECYCLE', counts=counts), None
    if p.get('invalid_at') or hits > 0:
        return _block('PLAN_TERMINAL_OR_TP_CONSUMED', counts=counts), None
    return {'verdict': 'NEEDS_INDEPENDENT_SPOT_QUOTE_AND_SIZE', 'reason': 'PLAN_IDENTITY_AND_GEOMETRY_PRESENT',
            'symbol': symbol, 'counts': counts, 'execution_authority': 'NONE',
            'be_order_authorized': False, 'natural_ready_executable_verified': False}, p


def _public_get(path, symbol, **params):
    query = urlencode({'symbol': symbol, **params})
    with urlopen(Request(f'{BINANCE_PUBLIC}{path}?{query}', headers={'Accept': 'application/json'}, method='GET'), timeout=5) as resp:
        if resp.status != 200:
            raise ValueError('PUBLIC_SPOT_HTTP_NON_200')
        return json.load(resp)


def quote_depth_audit(plan, *, now, order_quote_usdt, max_slippage_bps, fee_bps,
                      fetcher=_public_get):
    """Check a bounded hypothetical BUY against public book. Never authorize orders."""
    size = decimal_positive(order_quote_usdt)
    slip = decimal_positive(max_slippage_bps)
    fees = decimal_positive(fee_bps)
    if not all((size, slip, fees)):
        return _block('SIZING_SLIPPAGE_FEE_POLICY_REQUIRED')
    symbol = plan['symbol']
    try:
        ticker = fetcher('/api/v3/ticker/bookTicker', symbol)
        depth = fetcher('/api/v3/depth', symbol, limit=100)
        captured_at = datetime.now(timezone.utc)
        ask = decimal_positive(ticker.get('askPrice'))
        qty = decimal_positive(ticker.get('askQty'))
        levels = depth.get('asks')
        if ticker.get('symbol') != symbol or not isinstance(depth.get('lastUpdateId'), int) or depth['lastUpdateId']<=0:
            return _block('SPOT_SYMBOL_OR_DEPTH_PROVENANCE_INVALID')
        if not ask or not qty or not isinstance(levels, list) or not levels:
            return _block('SPOT_ASK_OR_DEPTH_INVALID')
        book = []
        for row in levels:
            if not isinstance(row, (list, tuple)) or len(row) < 2:
                return _block('SPOT_DEPTH_MALFORMED')
            px = decimal_positive(row[0]); vol = decimal_positive(row[1])
            if not px or not vol:
                return _block('SPOT_DEPTH_MALFORMED')
            book.append((px, vol))
        bids = depth.get('bids')
        bid = decimal_positive(bids[0][0]) if isinstance(bids,list) and bids and isinstance(bids[0],(list,tuple)) else None
        if not bid or bid >= ask:
            return _block('SPOT_BOOK_CROSSED_OR_BID_MISSING')
        if ask != book[0][0] or qty != book[0][1] or any(book[i][0] > book[i+1][0] for i in range(len(book)-1)):
            return _block('SPOT_ASK_DEPTH_DISAGREE')
        if (captured_at-now).total_seconds() > QUOTE_MAX_SECONDS or (now-captured_at).total_seconds() > QUOTE_MAX_SECONDS:
            return _block('SPOT_SNAPSHOT_STALE')
        left = size; base_filled = Decimal('0')
        for px, vol in book:
            quote_covered = min(left, px*vol)
            base_filled += quote_covered/px
            left -= quote_covered
            if left <= 0:break
        if left > 0 or base_filled <= 0:
            return _block('PUBLIC_L2_INSUFFICIENT_FOR_SIZE')
        vwap = size/base_filled
        slippage_bps = (vwap/ask-1)*10000
        if slippage_bps > slip:
            return _block('SLIPPAGE_EXCEEDS_OPERATOR_BUDGET')
        lo = Decimal(str(plan['entry_zone_low']));hi=Decimal(str(plan['entry_zone_high']))
        tp1=Decimal(str(plan['targets'][0]['price']));invalid=Decimal(str(plan['invalid_below']))
        if not (lo <= vwap <= hi):
            return _block('EXECUTABLE_VWAP_OUTSIDE_CANONICAL_ENTRY_ZONE')
        gross_tp = (tp1/vwap-1)*10000
        net_tp = gross_tp - fees
        risk = (vwap-invalid)/vwap*10000 + fees
        if not (net_tp >= 400 and risk > 0 and net_tp/risk >= 2):
            return _block('NET_TP1_OR_2R_ROOM_INSUFFICIENT')
        return {'verdict': 'PUBLIC_QUOTE_DEPTH_QA_ONLY', 'execution_authority': 'NONE',
                'be_order_authorized': False, 'natural_ready_executable_verified': False,
                'reason': 'SYNCHRONOUS_PUBLIC_BOOK_REVIEW_NOT_EXECUTION_AUTHORIZATION',
                'symbol': symbol, 'quote_capture_at_utc': captured_at.isoformat(),
                'last_update_id_present':bool(depth.get('lastUpdateId')),
                'vwap':str(vwap), 'best_ask':str(ask), 'slippage_bps':str(slippage_bps),
                'net_tp1_bps':str(net_tp), 'net_rr':str(net_tp/risk)}
    except (ValueError, TypeError, OSError, KeyError, OverflowError, InvalidOperation) as e:
        return _block('SPOT_PUBLIC_QUOTE_FETCH_OR_PARSE_FAILED', error_type=type(e).__name__)


def main(argv=None):
    parser=argparse.ArgumentParser(description='QA-only P8 current READY evidence; no orders')
    parser.add_argument('--root-json', help='Offline JSON snapshot; otherwise localhost GET only')
    parser.add_argument('--symbol', help='Exact real symbol when several current READY candidates exist')
    parser.add_argument('--public-spot', action='store_true', help='Opt-in public Binance GET only after one exact READY is confirmed')
    parser.add_argument('--order-quote-usdt', type=str)
    parser.add_argument('--max-slippage-bps', type=str)
    parser.add_argument('--fee-bps', type=str)
    args=parser.parse_args(argv)
    try:
        if args.root_json:
            with open(args.root_json,encoding='utf8') as f:root=json.load(f)
        else:
            with urlopen(Request(ROOT_URL,method='GET'), timeout=8) as resp:
                if resp.status != 200:raise ValueError('ROOT_HTTP_ERROR')
                root=json.load(resp)
        now=datetime.now(timezone.utc)
        output,plan=inspect_ready(root,now,args.symbol)
        if plan and args.public_spot:
            check=quote_depth_audit(plan,now=now,order_quote_usdt=args.order_quote_usdt,
                                    max_slippage_bps=args.max_slippage_bps,fee_bps=args.fee_bps)
            output['public_spot_evidence']=check
        elif plan:
            output['public_spot_evidence']=_block('PUBLIC_SPOT_QUOTE_NOT_REQUESTED')
        output['qa_evaluated_at_utc']=now.isoformat()
    except (ValueError, OSError, TypeError, json.JSONDecodeError) as e:
        output=_block('ROOT_GET_OR_JSON_FAILED',error_type=type(e).__name__)
    print(json.dumps(output,sort_keys=True,indent=2,default=str))
    # This read-only evidence collector NEVER grants READY/ENTRY/order authority.
    # A nonzero exit prevents CI from confusing QA evidence with P8 release PASS.
    return 2


if __name__=='__main__':sys.exit(main())
