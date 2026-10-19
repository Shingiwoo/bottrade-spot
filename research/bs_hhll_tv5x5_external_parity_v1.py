from __future__ import annotations

"""External Pine HHLL5x5 label audit (research-only, never certifies TV origin).

Compare original Pine plotshape labels from an independently captured export,
not an export re-created from the BS comparator itself. No entry/SL authority.
"""
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any, Mapping, Sequence

MODEL = 'BS_HHLL_TV5X5_EXTERNAL_PARITY_AUDIT_V1'
LABELS = {'HH', 'HL', 'LH', 'LL'}
TFS = {'1m', '5m', '15m', '1h', '4h', '1d', '1w'}
SAFETY = {
    'canonical_ready_mutation': False, 'stop_mutation': False,
    'paper_mutation': False, 'telegram_mutation': False,
    'be_mutation': False, 'live_order_change': False,
    'pine_export_origin_automatically_verified': False,
    'missing_export_counts_as_parity_pass': False,
}


def _time(x: Any) -> datetime:
    if not isinstance(x, str):
        raise ValueError('AWARE_TIMESTAMP_REQUIRED')
    try:
        t = datetime.fromisoformat(x.replace('Z', '+00:00'))
    except ValueError as exc:
        raise ValueError('INVALID_TIMESTAMP') from exc
    if t.tzinfo is None:
        raise ValueError('TIMEZONE_REQUIRED')
    return t.astimezone(timezone.utc)


def _price(x: Any) -> Decimal:
    try:
        d = Decimal(str(x))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError('INVALID_PIVOT_PRICE') from exc
    if not d.is_finite() or d <= 0:
        raise ValueError('INVALID_PIVOT_PRICE')
    return d


def _sha(x: Any) -> bool:
    return isinstance(x, str) and len(x) == 64 and all(c in '0123456789abcdef' for c in x)


def _events(rows: Sequence[Mapping[str, Any]], cutoff: datetime, source: str):
    if not isinstance(rows, list):
        raise ValueError('EVENT_LIST_REQUIRED')
    out = {}
    for row in rows:
        if not isinstance(row, Mapping):
            raise ValueError('INVALID_EVENT_ROW')
        label, kind = row.get('label'), row.get('kind')
        if label not in LABELS or kind not in ('HIGH', 'LOW'):
            raise ValueError('LABEL_AND_KIND_REQUIRED')
        if (kind == 'HIGH') != (label in ('HH', 'LH')):
            raise ValueError('PINE_LABEL_KIND_CONTRADICTION')
        pivot, available = _time(row.get('pivot_time')), _time(row.get('available_at'))
        if pivot >= available or available > cutoff:
            raise ValueError('POST_CUTOFF_OR_NONCAUSAL_PIVOT')
        if source == 'bs' and (row.get('confirmed_index') - row.get('pivot_index') != 5):
            raise ValueError('BS_PIVOT_NOT_CONFIRMED_5_RIGHT_BARS')
        key = pivot.isoformat(), kind
        if key in out:
            raise ValueError('DUPLICATE_PIVOT_EVENT')
        out[key] = {'pivot_time': pivot.isoformat(), 'available_at': available.isoformat(),
                    'price': _price(row.get('price')), 'kind': kind, 'label': label}
    return out


def audit_external_pine_labels(*, manifest: Mapping[str, Any], bs_comparator: Mapping[str, Any],
                               tv_export: Mapping[str, Any] | None) -> dict[str, Any]:
    """An exact source/identity comparison; matching is not TradingView certification."""
    for k in ('symbol', 'generation_id', 'source_ohlcv_sha256', 'tv_script_sha256',
              'decision_cutoff', 'timeframe', 'price_tick'):
        if not manifest.get(k):
            raise ValueError('EXACT_SOURCE_MANIFEST_REQUIRED')
    if manifest['timeframe'] not in TFS or not manifest['symbol'].endswith('USDT'):
        raise ValueError('INVALID_SYMBOL_OR_TIMEFRAME')
    if not _sha(manifest['source_ohlcv_sha256']) or not _sha(manifest['tv_script_sha256']):
        raise ValueError('SOURCE_SHA256_REQUIRED')
    cutoff = _time(manifest['decision_cutoff'])
    tick = _price(manifest['price_tick'])
    if (bs_comparator.get('model') != 'TV_HHLL_V6_5X5_CAUSAL_STATE_COMPARATOR' or
        bs_comparator.get('decision_authority') != 'NONE' or
        bs_comparator.get('left') != 5 or bs_comparator.get('right') != 5 or
        bs_comparator.get('max_lookback') != 300 or
        _time(bs_comparator.get('decision_cutoff')) != cutoff):
        raise ValueError('BS_COMPARATOR_OR_CUTOFF_MISMATCH')
    bs_points = bs_comparator.get('points')
    if not isinstance(bs_points, list):
        raise ValueError('BS_POINTS_REQUIRED')
    for p in bs_points:
        if _time(p['available_at']) > cutoff:
            raise ValueError('BS_FUTURE_PIVOT')
    actual = _events([p for p in bs_points if p.get('label') is not None], cutoff, 'bs')
    baseline = {'model': MODEL, 'authority': 'RESEARCH_ONLY', 'symbol': manifest['symbol'],
                'timeframe': manifest['timeframe'], 'generation_id': manifest['generation_id'],
                'decision_cutoff': cutoff.isoformat(), 'bs_labeled_events': len(actual),
                'external_labeled_events': None, 'discrepancies': [],
                'pass_claim_allowed': False, 'ready_mutation': False, 'stop_mutation': False,
                'source_ohlcv_sha256': manifest['source_ohlcv_sha256'],
                'tv_script_sha256': manifest['tv_script_sha256']}
    if tv_export is None:
        return {**baseline, 'status': 'BLOCKED_EXTERNAL_TV_EXPORT_MISSING',
                'next_action': 'CAPTURE_GENUINE_PINE_LABEL_EVENTS_WITH_ORIGINAL_CLOSE_TIMES'}
    if (tv_export.get('origin') != 'OPERATOR_CAPTURED_TRADINGVIEW_PINE' or
        tv_export.get('symbol') != manifest['symbol'] or
        tv_export.get('timeframe') != manifest['timeframe'] or
        tv_export.get('generation_id') != manifest['generation_id'] or
        tv_export.get('source_ohlcv_sha256') != manifest['source_ohlcv_sha256'] or
        tv_export.get('tv_script_sha256') != manifest['tv_script_sha256'] or
        _time(tv_export.get('decision_cutoff')) != cutoff or
        tv_export.get('complete_labeled_events') is not True):
        raise ValueError('TV_EXPORT_UNVERIFIED_SCOPE_OR_INCOMPLETE')
    expected = _events(tv_export.get('labeled_events'), cutoff, 'tv')
    diff = []
    for key in sorted(set(actual) | set(expected)):
        b, t = actual.get(key), expected.get(key)
        if not b:
            diff.append({'type': 'TV_EVENT_MISSING_IN_BS', 'event': t})
        elif not t:
            diff.append({'type': 'BS_EVENT_ABSENT_IN_TV', 'event': b})
        else:
            if b['label'] != t['label']:
                diff.append({'type': 'LABEL_MISMATCH', 'key': key, 'bs': b['label'], 'tv': t['label']})
            if b['available_at'] != t['available_at']:
                diff.append({'type': 'AVAILABLE_AT_MISMATCH', 'key': key,
                             'bs': b['available_at'], 'tv': t['available_at']})
            if abs(b['price'] - t['price']) > tick / 2:
                diff.append({'type': 'PRICE_MISMATCH', 'key': key,
                             'bs': str(b['price']), 'tv': str(t['price'])})
    # Two empty label lists cannot establish HHLL parity: no event was compared.
    # A typed 'origin' field is NOT cryptographic proof of TradingView capture.
    status = ('DIFFERENCES_FOUND' if diff else
              'INSUFFICIENT_COMPARABLE_EVENTS_FOR_PARITY' if not actual and not expected else
              'PROVISIONAL_MATCH_ORIGIN_NOT_INDEPENDENTLY_VERIFIED')
    return {**baseline, 'status': status,
            'external_labeled_events': len(expected), 'discrepancies': diff,
            'operator_export_origin_independently_verified': False}
