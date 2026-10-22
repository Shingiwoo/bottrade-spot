"""Read-only exact-current-generation native SMC Pattern / Lane WATCH evidence.

Never treat a historical or cross-episode WATCH packet as Stage/current READY.
The publisher of this optional ledger is the existing BS owner; no sidecars.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import re
from pathlib import Path
import stat

MODEL = 'SPOT_V4_NATIVE_PATTERN_LANE_WATCH_SOURCE_V1'
SCOPE = 'EXACT_CURRENT_NATIVE_BS_WATCH_NOT_READY'
LANES = {'FAST','MEDIUM','SWING'}
TIMEFRAMES = {'15m','1h','4h','1d'}
STATES = {'CONFIRMED','FORMING','FAILED','UNAVAILABLE'}
# Identical canonical 14 labels from lane_parent_thesis_lifecycle_v1; keep
# as a lightweight Web constants mirror without importing market clients.
LABELS = frozenset({
 'DOUBLE_BOTTOM','DOUBLE_TOP','BULLISH_FLAG','BEARISH_FLAG',
 'ASCENDING_TRIANGLE','DESCENDING_TRIANGLE','FALLING_WEDGE',
 'RISING_WEDGE','INVERSE_HEAD_AND_SHOULDERS','HEAD_AND_SHOULDERS',
 'CUP_AND_HANDLE','BEARISH_PENNANT','SYMMETRICAL_TRIANGLE',
 'SYMMETRICAL_PENNANT',
})
MAX_BYTES = 8_000_000
MAX_LINES = 1500
MAX_AGE_SECONDS = 900
# WATCH-only UI/reporting heuristic, not a BUY or structural validity gate.
# Six completed source candles distinguish fresh timing from old geometry.
RECENT_CONFIRMATION_CLOSED_BARS = 6
SOURCE_TF_SECONDS = {'15m':900, '1h':3600, '4h':14400, '1d':86400}


def _utc(v):
    try:
        d=datetime.fromisoformat(str(v).replace('Z','+00:00'))
        return d.astimezone(timezone.utc) if d.tzinfo is not None else None
    except (TypeError,ValueError,OverflowError):
        return None


def _sha(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True,
        separators=(',',':'),allow_nan=False).encode()).hexdigest()


def _index(packet, *, key):
    if not isinstance(packet,dict) or packet.get('model')!=key:
        return None
    values=packet.get('opportunities' if key=='SPOT_V4_UNIFIED_OPPORTUNITY_V1' else 'contexts')
    if not isinstance(values,list) or not values or len(values)>1500:
        return None
    result={}
    for row in values:
        if not isinstance(row,dict) or not isinstance(row.get('opportunity_id'),str):
            return None
        oid=row['opportunity_id']
        if not oid or oid in result:
            return None
        result[oid]=row
    return result


def _source_current(oid, item, sources, now):
    try:
        op,mc,p3,gen=(idx[oid] for idx in sources)
    except KeyError:
        return False
    symbol=item.get('symbol')
    context=item.get('market_context_id')
    observed=_utc(item.get('evaluated_at'))
    market_at=_utc(item.get('market_data_as_of'))
    current_at=_utc(mc.get('market_data_as_of'))
    generation=gen.get('generation')
    if (not isinstance(symbol,str) or not symbol.endswith('USDT') or
        not isinstance(context,str) or not context.startswith('MC-') or
        type(item.get('episode_index')) is not int or item['episode_index']<1 or
        op.get('episode_index')!=item['episode_index'] or
        any(row.get('symbol')!=symbol or row.get('opportunity_id')!=oid
            for row in (op,mc,p3,gen)) or
        any(row.get('market_context_id')!=context for row in (mc,p3,gen)) or
        gen.get('generation_alive') is not True or
        not isinstance(generation,dict) or generation.get('status')!='ACTIVE_RESEARCH' or
        generation.get('generation_id')!=item.get('generation_id') or
        observed is None or market_at is None or current_at is None or
        market_at!=current_at or not market_at<=observed<=now or
        (now-observed).total_seconds()>MAX_AGE_SECONDS or
        (now-market_at).total_seconds()>MAX_AGE_SECONDS):
        return False
    # Require current source model ownership, not symbol-only joins.
    if _utc(p3.get('market_data_as_of')) is None:
        return False
    return True


def _project_receipt(item, sources, now):
    if (not isinstance(item,dict) or item.get('model')!=MODEL or
        item.get('schema_version') not in ('1.0.0','1.1.0') or
        item.get('status')!='PASS_NATIVE_PATTERN_LANE_WATCH_ONLY' or
        item.get('decision_authority')!='NONE' or
        item.get('execution_effect')!='NONE' or
        item.get('canonical_ready_authorized') is not False or
        item.get('stage_carryover_authorized') is not False or
        item.get('historical_stage_promoted') is not False or
        item.get('single_canonical_owner_preserved') is not True or
        any(item.get(k) is not False for k in ('ready_mutation','paper_mutation',
            'telegram_mutation','be_mutation','live_order_change'))):
        return None
    digest=item.get('receipt_id')
    if not isinstance(digest,str) or len(digest)!=64 or any(c not in '0123456789abcdef' for c in digest):
        return None
    contents=dict(item);contents.pop('receipt_id',None)
    if _sha(contents)!=digest:
        return None
    oid=item.get('opportunity_id')
    if not isinstance(oid,str) or not _source_current(oid,item,sources,now):
        return None
    hashes=item.get('source_packet_sha256')
    frames=item.get('pattern_timeframes')
    lanes=item.get('lanes')
    if (not isinstance(frames,dict) or not frames or not set(frames)<=TIMEFRAMES or
        not isinstance(hashes,dict) or not isinstance(lanes,dict) or set(lanes)!=LANES):
        return None
    required={'opportunity','market_context','phase3','generation','native_htf'}
    if '15m' in frames:required.add('fast_15m')
    if item['schema_version']=='1.1.0':
        # The producer signs the separately inspected 15m source even when
        # its timeframe is rejected by geometry. That is PARTIAL FAST, not
        # an excuse to discard the whole signed 1h/4h/1d WATCH observation.
        if item.get('fast_15m_status') is not None:
            required.add('fast_15m')
        if ('15m' in frames and item.get('fast_15m_status') not in
            (None, 'PASS_FAST_15M_WATCH_ONLY')):
            return None
        if item.get('native_status') not in (None,'PASS_NATIVE_CLOSED_HTF_OBSERVATION'):
            return None
        if item.get('lane_watch_status') not in (
            None, 'PASS_ALL_LANES_WATCH_ONLY','PARTIAL_LANE_PATTERN_WATCH_ONLY'):
            return None
    if (not required<=set(hashes) or set(hashes)!=required or
        any(not isinstance(h,str) or len(h)!=64 or
            any(c not in '0123456789abcdef' for c in h) for h in hashes.values())):
        return None
    # Make even a validly hashed receipt useless if owner snapshots rotated
    # or any one of the four original source packets no longer matches.
    current_rows=[idx[oid] for idx in sources]
    if any(hashes[key]!=_sha(row) for key,row in zip(
            ('opportunity','market_context','phase3','generation'),current_rows)):
        return None
    patterns={}
    # Only non-UNAVAILABLE native labels are exposed; these remain WATCH-only.
    # The source receipt and four exact owner packets were verified above.
    pattern_evidence=[]
    timing_by_tf={}
    for tf, source in frames.items():
        if not isinstance(source,dict) or not isinstance(source.get('patterns'),dict):
            return None
        rows=source['patterns']
        if set(rows)!=LABELS or any(
            not isinstance(info,dict) or info.get('pattern_status') not in STATES
            for info in rows.values()):
            return None
        if item.get('schema_version') == '1.1.0':
            # New signed SMC diagnostic codes have NO trading authority.
            # Never treat a valid SHA as proof of a bounded source reason.
            for info in rows.values():
                reason=info.get('status_reason','__MISSING__')
                if (reason is not None and
                    (not isinstance(reason,str) or
                     re.fullmatch(r'[A-Z][A-Z0-9_]{1,95}',reason) is None)):
                    return None
        cutoff=_utc(source.get('closed_bar_cutoff'))
        observed=_utc(item['evaluated_at'])
        if cutoff is None or cutoff>observed:
            return None
        for info in rows.values():
            source_close=_utc(info.get('source_close_time'))
            if source_close is None or source_close>observed:
                return None
            confirmation=info.get('confirmation_close_time')
            if confirmation and (_utc(confirmation) is None or _utc(confirmation)>observed):
                return None
        patterns[tf]=dict(sorted(Counter(x['pattern_status'] for x in rows.values()).items()))
        recency={'recent_bullish':0,'recent_bearish':0,
                 'historical_bullish':0,'historical_bearish':0}
        for label, info in sorted(rows.items()):
            if info['pattern_status'] == 'UNAVAILABLE':
                continue
            evidence={
                'label':label,'timeframe':tf,'status':info['pattern_status'],
                'source_close_time':info['source_close_time'],
                'confirmation_close_time':info.get('confirmation_close_time'),
                'closed_bar_cutoff':source['closed_bar_cutoff'],
            }
            # A structural CONFIRMED may persist long after its trigger candle.
            # Never conflate historical geometry with a new entry trigger.
            # Do not modify the signed source, pattern status, or READY.
            if info['pattern_status']=='CONFIRMED':
                confirm=_utc(info.get('confirmation_close_time'))
                if confirm is None or confirm>cutoff:
                    return None  # not confirmed by this closed candle
                age=(cutoff-confirm).total_seconds()/SOURCE_TF_SECONDS[tf]
                age=round(max(0.0,age),3)
                freshness=('RECENT_CLOSED_BARS' if age<=
                           RECENT_CONFIRMATION_CLOSED_BARS else 'HISTORICAL')
                evidence['confirmation_age_closed_bars']=age
                evidence['confirmation_timing_recency']=freshness
                direction=info.get('direction')
                if direction in ('BULLISH','BEARISH'):
                    key=('recent_' if freshness=='RECENT_CLOSED_BARS'
                         else 'historical_')+direction.lower()
                    recency[key]+=1
            pattern_evidence.append(evidence)
        timing_by_tf[tf]=recency
    lane_status={}
    for name,entry in lanes.items():
        if (not isinstance(entry,dict) or entry.get('status') not in
            ('PASS_OBSERVATIONAL','PARTIAL') or
            entry.get('canonical_ready_authorized') is not False):
            return None
        lane_status[name]=entry['status']
    return {
        'symbol':item['symbol'],'opportunity_id':oid,
        'episode_index':item['episode_index'],
        'market_context_id':item['market_context_id'],
        'generation_id':item['generation_id'],
        'market_data_as_of':item['market_data_as_of'],
        'evaluated_at':item['evaluated_at'],
        'receipt_id':digest,'native_watch_scope':SCOPE,
        'patterns_by_timeframe':patterns,'lane_watch_statuses':lane_status,
        'confirmation_timing_by_timeframe':timing_by_tf,
        'confirmation_recency_window_closed_bars':RECENT_CONFIRMATION_CLOSED_BARS,
        'pattern_evidence':pattern_evidence,
        'pattern_count':sum(len(x['patterns']) for x in frames.values()),
        'canonical_ready':False,
    }


def load_current_native_watch(path: Path, *, opportunities, market_context,
                              phase3, generation, evaluated_at, limit=64):
    """Fail closed. Only regular trusted owner ledger, never isolated archive by default."""
    now=_utc(evaluated_at)
    if now is None:return []
    source_inputs=(
        (opportunities,'SPOT_V4_UNIFIED_OPPORTUNITY_V1'),
        (market_context,'SPOT_V4_UNIFIED_MARKET_CONTEXT_V1'),
        (phase3,'SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1'),
        (generation,'SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1'),
    )
    sources=tuple(_index(packet,key=model) for packet,model in source_inputs)
    if any(index is None for index in sources):return []
    try:
        parent=path.parent.lstat();meta=path.lstat()
        if (not stat.S_ISDIR(parent.st_mode) or parent.st_uid not in (0,979)
            or parent.st_mode & 0o002
            or (parent.st_uid==979 and parent.st_mode & 0o077)
            or path.parent.is_symlink()
            or not stat.S_ISREG(meta.st_mode) or meta.st_uid not in (0,979) or
            (parent.st_uid==979 and meta.st_uid!=979) or
            meta.st_mode & 0o077 or meta.st_nlink!=1 or
            not 0<meta.st_size<=MAX_BYTES or path.is_symlink()):
            return []
        lines=path.read_text(encoding='utf-8').splitlines()
        if len(lines)>MAX_LINES:return []
        result=[]
        seen=set()
        for line in lines:
            item=json.loads(line)
            projected=_project_receipt(item,sources,now)
            if projected is None:
                # Stale receipts are expected; their exclusion must not permit
                # a tampered row to partially publish positive output.
                if not isinstance(item,dict) or not isinstance(item.get('receipt_id'),str):
                    return []
                original=dict(item);rid=original.pop('receipt_id',None)
                if _sha(original)!=rid:return []
                continue
            if projected['receipt_id'] in seen:return []
            seen.add(projected['receipt_id'])
            result.append(projected)
        result.sort(key=lambda row:(row['evaluated_at'],row['receipt_id']))
        return result[-min(max(limit,0),64):] if limit>0 else []
    except (OSError,ValueError,TypeError,UnicodeError,OverflowError):
        return []
