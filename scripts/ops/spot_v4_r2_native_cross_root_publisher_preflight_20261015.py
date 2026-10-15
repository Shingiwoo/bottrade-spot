#!/usr/bin/env python3
"""Read-only R2 S8 -> Web Native WATCH owner/source alignment preflight.

Does not connect to Binance, start units, publish ledgers, change READY, or
rewrite the active BS. Fail closed until both independently evolving source
roots attest the SAME exact current 4-way Opportunity episode+Generation.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess

SOURCE_SHA = '5fa1d5ee355d768b8b19e2865023fd224c0c8c87'
RELEASE = Path('/opt/bottrade-spot/releases') / SOURCE_SHA
WEB_RELEASE_SHA = '00f66adb26d98fe831c51b214eb7703c54347a3d'
S8_RESEARCH = Path('/var/lib/bottrade-spot-s8/bs/research')
WEB_RESEARCH = Path('/home/coin_screener_v4_0_0_rc1_1/research')
WEB_POINTER = Path('/home/coin_screener_v4_0_0_rc1_1/presentation/current')
MAX_SOURCE_BYTES = 2_000_000
MAX_AGE_SECONDS = 900
SOURCES = (
    ('spot_v4_unified_opportunity_v1', 'SPOT_V4_UNIFIED_OPPORTUNITY_V1', 'opportunities'),
    ('spot_v4_unified_market_context_v1', 'SPOT_V4_UNIFIED_MARKET_CONTEXT_V1', 'contexts'),
    ('spot_v4_unified_invalidation_research_v1', 'SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1', 'contexts'),
    ('spot_v4_unified_generation_requalification_v1', 'SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1', 'contexts'),
)
PINS = {
    'scripts/spot_v4_strategy_matrix_shadow_v1.py': 'fa58aad08bf110f8338d35f54c223230878239fd3d03a6c5a14bb780ac941da8',
    'scripts/spot_v4_unified_opportunity_v1.py': '352cbf86f909f9a6d5ad9cce2eb9472cf29a59ade25e47a864fdb2d32ab66057',
    'screener_v33/spot_v4/native_pattern_lane_watch_source_v1.py': 'cd01a7bc1840d77dcbad3eeff99fa3e0689dfa056e5abc8e1e148112d6c36c20',
    'spot_v4_web/native_watch_read_model.py': '8d096c729a679931ded052452a408e2e2316271c982d5ef3390af0ad4d4398dc',
}
CANDIDATES = (
    'spot-s8-unified-bs-paper.service', 'spot-s8-signal-dev-paper.service',
    'spot-s8-public-market-bs.service', 'spot-s8-public-market-paper.service',
    'spot-s8-telegram-notifier.service',
)
TIMERS = (
    'spot-v4-unified-bs-v1.timer', 'spot-v4-canonical-signal-dev-paper-v1.timer',
    'spot-v4-storage-housekeeping.timer',
)


def _utc(value):
    try:
        dt = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
        return dt.astimezone(timezone.utc) if dt.tzinfo else None
    except (ValueError, TypeError, OverflowError):
        return None


def _hash(row):
    return hashlib.sha256(json.dumps(row, sort_keys=True, separators=(',', ':'),
                                      allow_nan=False).encode()).hexdigest()


def _read_source(root, folder, model, collection):
    file = root / folder / 'latest.json'
    parent = file.parent.lstat()
    meta = file.lstat()
    if (not stat.S_ISDIR(parent.st_mode) or parent.st_mode & 0o002
        or not stat.S_ISREG(meta.st_mode) or meta.st_mode & 0o002
        or meta.st_nlink != 1 or not 0 < meta.st_size <= MAX_SOURCE_BYTES
        or file.is_symlink() or file.parent.is_symlink()):
        raise ValueError('UNTRUSTED_SOURCE_FILE')
    data = json.loads(file.read_text(encoding='utf-8'))
    if not isinstance(data, dict) or data.get('model') != model:
        raise ValueError('SOURCE_MODEL_MISMATCH')
    rows = data.get(collection)
    if not isinstance(rows, list) or not 1 <= len(rows) <= 1500:
        raise ValueError('SOURCE_COHORT_INVALID')
    indexed = {}
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get('opportunity_id'), str):
            raise ValueError('SOURCE_ROW_INVALID')
        ident = row['opportunity_id']
        if not ident or ident in indexed:
            raise ValueError('SOURCE_DUPLICATE_OPPORTUNITY')
        indexed[ident] = row
    return indexed


def _active_candidates(packets, now):
    opportunity, market, phase3, generation = packets
    observations = {}
    for oid, op in opportunity.items():
        try:
            mc, p3, gen = market[oid], phase3[oid], generation[oid]
        except KeyError:
            continue
        nested = gen.get('generation')
        asof = _utc(mc.get('market_data_as_of'))
        stage_asof = _utc(p3.get('market_data_as_of'))
        if (any(row.get('opportunity_id') != oid or row.get('symbol') != op.get('symbol')
                for row in (mc, p3, gen))
            or not isinstance(op.get('symbol'), str)
            or not op['symbol'].endswith('USDT')
            or type(op.get('episode_index')) is not int
            or op['episode_index'] < 1
            or not isinstance(mc.get('market_context_id'), str)
            or any(row.get('market_context_id') != mc['market_context_id'] for row in (p3, gen))
            or gen.get('generation_alive') is not True
            or not isinstance(nested, dict) or nested.get('status') != 'ACTIVE_RESEARCH'
            or not isinstance(nested.get('generation_id'), str)
            or asof is None or stage_asof is None
            or not asof <= stage_asof <= now
            or (now - asof).total_seconds() > MAX_AGE_SECONDS):
            continue
        key = (oid, op['symbol'], op['episode_index'], mc['market_context_id'], nested['generation_id'])
        observations[key] = tuple(_hash(row) for row in (op, mc, p3, gen))
    return observations


def audit_cross_root(*, s8_packets, web_packets, now):
    """Evaluate in-memory data; never copy, publish, or substitute an owner."""
    if now.tzinfo is None:
        raise ValueError('UTC_NOW_REQUIRED')
    current_s8 = _active_candidates(s8_packets, now)
    current_web = _active_candidates(web_packets, now)
    overlap = set(current_s8) & set(current_web)
    complete = sum(current_s8[key] == current_web[key] for key in overlap)
    result = {
        'model': 'SPOT_V4_R2_NATIVE_CROSS_ROOT_PUBLICATION_PREFLIGHT_V1',
        'status': ('PASS_EXACT_CURRENT_SOURCE_ALIGNMENT_NOT_PUBLICATION'
                   if complete > 0 else 'BLOCKED_NO_EXACT_CURRENT_SOURCE_ALIGNMENT'),
        's8_exact_current_active_generations': len(current_s8),
        'web_exact_current_active_generations': len(current_web),
        'matching_identity_count': len(overlap),
        'matching_four_packet_source_hash_count': complete,
        'owner_bridge_authorized': False,
        'native_web_publication_performed': False,
        'paper_mutation': False, 'ready_mutation': False,
        'be_mutation': False, 'live_order_change': False,
        'execution_effect': 'NONE',
    }
    return result


def preflight(*, now=None, s8_root=S8_RESEARCH, web_root=WEB_RESEARCH):
    if os.geteuid() != 0:
        raise ValueError('ROOT_READONLY_ATTESTATION_REQUIRED')
    if Path('/etc/bottrade-spot-s8/APPROVED_FOR_PAPER_CUTOVER').exists():
        raise ValueError('PAPER_MARKER_PRESENT')
    if WEB_POINTER.resolve() != Path('/home/coin_screener_v4_0_0_rc1_1/presentation/releases') / WEB_RELEASE_SHA:
        raise ValueError('WEB_RELEASE_DRIFT')
    for folder in (RELEASE, RELEASE / 'app', RELEASE / 'venv'):
        meta = folder.lstat()
        if folder.is_symlink() or not stat.S_ISDIR(meta.st_mode) or meta.st_uid != 0 or meta.st_mode & 0o022:
            raise ValueError('IMMUTABLE_RELEASE_UNTRUSTED')
    for rel, expected in PINS.items():
        file = RELEASE / 'app' / rel
        meta = file.lstat()
        if (file.is_symlink() or not stat.S_ISREG(meta.st_mode) or meta.st_uid != 0
            or meta.st_mode & 0o022 or hashlib.sha256(file.read_bytes()).hexdigest() != expected):
            raise ValueError('IMMUTABLE_SOURCE_PIN_MISMATCH')
    for name in TIMERS:
        if subprocess.run(['systemctl', 'is-active', '--quiet', name], check=False).returncode != 0:
            raise ValueError('ORIGINAL_TIMER_NOT_ACTIVE')
    for name in CANDIDATES:
        if (subprocess.run(['systemctl', 'is-active', '--quiet', name], check=False).returncode == 0
            or subprocess.run(['systemctl', 'is-enabled', '--quiet', name], check=False).returncode == 0):
            raise ValueError('S8_CANDIDATE_ACTIVATED')
    t = now or datetime.now(timezone.utc)
    s8 = tuple(_read_source(s8_root, *spec) for spec in SOURCES)
    web = tuple(_read_source(web_root, *spec) for spec in SOURCES)
    result = audit_cross_root(s8_packets=s8, web_packets=web, now=t)
    result['as_of_utc'] = t.isoformat()
    result['release_sha'] = SOURCE_SHA
    result['web_release_sha'] = WEB_RELEASE_SHA
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--preflight-only', action='store_true', required=True)
    args = parser.parse_args()
    try:
        result = preflight()
        print(json.dumps(result, sort_keys=True))
        return 0 if result['status'].startswith('PASS_') else 3
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
        print(json.dumps({'status': 'BLOCKED_PREFLIGHT_FAIL_CLOSED',
                          'reason': type(exc).__name__, 'execution_effect': 'NONE',
                          'ready_mutation': False, 'paper_mutation': False,
                          'be_mutation': False, 'live_order_change': False}))
        return 4


if __name__ == '__main__':
    raise SystemExit(main())
