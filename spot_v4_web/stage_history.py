"""Read-only historical WATCH Stage evidence."""
from __future__ import annotations
import hashlib
import json
import stat
from datetime import datetime, timezone
from pathlib import Path

STAGES = frozenset(('PRE_GAINER','EARLY_IGNITION','ACTIVE_MOVER','HEALTHY_PULLBACK',
 'SECOND_LEG_REACCELERATION','POST_EXPANSION','POST_EXPANSION_REJECTION','FAILED_IGNITION'))
SCOPE = 'SIGNED_UNIFIED_BS_WATCH_HISTORY_ONLY'
CURRENT_LIFECYCLE_MAX_AGE_SECONDS = 24 * 3600


def _utc(raw):
    try:
        dt = datetime.fromisoformat(str(raw).replace('Z', '+00:00'))
        return dt.astimezone(timezone.utc) if dt.tzinfo else None
    except (ValueError, TypeError):
        return None


def load_stage_history(path: Path, *, evaluated_at, limit=32, trusted_owner_uid=None, current_lifecycle=False):
    now = _utc(evaluated_at)
    if now is None:
        return []
    try:
        parent, meta = path.parent.lstat(), path.lstat()
        owner_uid = 0 if trusted_owner_uid is None else trusted_owner_uid
        if (type(owner_uid) is not int or owner_uid < 0 or
            not stat.S_ISDIR(parent.st_mode) or parent.st_uid != owner_uid or
            parent.st_mode & 0o002 or not stat.S_ISREG(meta.st_mode) or
            meta.st_uid != owner_uid or meta.st_mode & 0o022 or meta.st_nlink != 1 or
            not 0 < meta.st_size <= 8_000_000):
            return []
        rows = path.read_text(encoding='utf-8').splitlines()
        if len(rows) > 1500:
            return []
        accepted, out = {}, []
        for line in rows:
            raw = json.loads(line)
            if not isinstance(raw, dict):
                return []
            oid, symbol, episode = (raw.get('opportunity_id'),raw.get('symbol'),raw.get('episode_index'))
            rid = raw.get('receipt_id')
            if (raw.get('model') != 'SPOT_V4_STAGE_PROVENANCE_RECEIPT_V1' or
                raw.get('schema_version') != '1.0.0' or
                raw.get('status') != 'PASS_CAUSAL_STAGE_RECEIPT_WATCH_ONLY' or
                raw.get('stage') not in STAGES or
                raw.get('decision_authority') != 'NONE' or
                raw.get('execution_effect') != 'NONE' or
                any(raw.get(k) is not False for k in ('ready_mutation','paper_mutation','be_mutation','live_order_change')) or
                not isinstance(oid,str) or not oid.startswith('UO-') or
                not isinstance(symbol,str) or not symbol.endswith('USDT') or not symbol.isalnum() or
                type(episode) is not int or episode < 1 or
                not isinstance(rid,str) or len(rid) != 64 or rid in accepted):
                return []
            body = dict(raw)
            body.pop('receipt_id')
            digest = hashlib.sha256(json.dumps(body,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
            closed, evaluated = _utc(raw.get('source_close_time')), _utc(raw.get('evaluated_at'))
            if rid != digest or closed is None or evaluated is None or not closed <= evaluated <= now:
                return []
            previous = raw.get('previous_receipt_id')
            if previous is not None:
                parent = accepted.get(previous)
                if (parent is None or any(parent.get(k) != raw.get(k) for k in ('opportunity_id','symbol','episode_index')) or
                    _utc(parent.get('source_close_time')) >= closed):
                    return []
            if raw.get('stage_carryover_authorized') is True:
                if (previous is None or raw.get('context_snapshot_rollover_verified') is not True or
                    raw.get('previous_market_context_id') != accepted[previous].get('market_context_id')):
                    return []
            accepted[rid] = raw
            age_seconds = max(0.0, (now - evaluated).total_seconds())
            current_eligible = age_seconds <= CURRENT_LIFECYCLE_MAX_AGE_SECONDS
            out.append({
                'symbol':symbol, 'opportunity_id':oid, 'episode_index':episode,
                'stage':raw['stage'], 'previous_stage':raw.get('previous_stage'),
                'event_kind':raw.get('event_kind'),
                'pattern_label_at_event':raw.get('pattern_label'),
                'market_context_id':raw.get('market_context_id'),
                'observed_at':evaluated.isoformat(), 'source_close_time':closed.isoformat(),
                'receipt_id':rid, 'history_scope':SCOPE, 'canonical_ready':False,
                # M11 producer only permits signed cross-snapshot continuation
                # from a prior receipt no older than 24h. Keep older receipts
                # traceable as history, but never attest them as current Stage.
                'current_lifecycle_eligible':current_eligible,
                'current_lifecycle_age_seconds':age_seconds,
                'current_lifecycle_status':(
                    'CURRENT_ATTESTATION_WINDOW'
                    if current_eligible
                    else 'STALE_CURRENT_ATTESTATION_WINDOW'
                ),
                'current_lifecycle_reason':(
                    None if current_eligible
                    else 'SIGNED_STAGE_RECEIPT_OVER_24H_CURRENT_ATTESTATION_WINDOW'
                ),
            })
        out.sort(key=lambda r:(r['observed_at'],r['receipt_id']))
        cap = 1500 if current_lifecycle is True else 64
        return out[-min(max(limit,0),cap):] if limit > 0 else []
    except (OSError, UnicodeError, ValueError, TypeError, OverflowError):
        return []
