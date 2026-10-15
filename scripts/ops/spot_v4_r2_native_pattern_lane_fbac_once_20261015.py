"""New, once-only Stage WATCH natural source probe. No trading owner cutover.

The original active BS owner is NEVER restarted. One explicitly opted-in Stage+Pattern/Lane WATCH
subcommand runs against a root-isolated snapshot of the same four original
owner projections. All public kline traffic goes through a distinct nonroot
GET-only UDS broker. None of the original ledgers is a writable mount.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import time

SOURCE_SHA = "fbac70d539d055a5b3332012c6ae065a4940fdc1"
ORIGINAL_RELEASE = "5c00ee928b8f192b8d4e5c483c0c8b45c965eb6f"
RELEASE = Path('/opt/bottrade-spot/releases') / SOURCE_SHA
APP = RELEASE / 'app'
PYTHON = RELEASE / 'venv/bin/python'
SOURCE_ROOT = Path('/home/coin_screener_v4_0_0_rc1_1/research')
STATE_ROOT = Path('/opt/bottrade-spot/state')
SOCKET_ROOT = Path('/run/bottrade-spot-public-market')
UNITS = (
    'spot-s8-unified-bs-paper.service', 'spot-s8-signal-dev-paper.service',
    'spot-s8-public-market-bs.service', 'spot-s8-public-market-paper.service',
    'spot-s8-telegram-notifier.service',
)
TIMERS = (
    'spot-v4-unified-bs-v1.timer',
    'spot-v4-canonical-signal-dev-paper-v1.timer',
    'spot-v4-storage-housekeeping.timer',
)
SOURCES = {
    'spot_v4_unified_opportunity_v1': ('opportunities', 'SPOT_V4_UNIFIED_OPPORTUNITY_V1'),
    'spot_v4_unified_market_context_v1': ('contexts', 'SPOT_V4_UNIFIED_MARKET_CONTEXT_V1'),
    'spot_v4_unified_invalidation_research_v1': ('contexts', 'SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1'),
    'spot_v4_unified_generation_requalification_v1': ('contexts', 'SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1'),
}


def require(ok: bool, code: str) -> None:
    if not ok:
        raise RuntimeError(code)


def command(argv: list[str], timeout: int = 15, *, check: bool = True):
    return subprocess.run(argv, check=check, timeout=timeout,
                          capture_output=True, text=True)


def systemd_props(unit: str) -> dict:
    output = command(['systemctl','show',unit,'-p','ActiveState,UnitFileState,ExecStart,MainPID'],
                     timeout=8).stdout
    return dict(line.split('=',1) for line in output.splitlines() if '=' in line)


def trusted_root(path: Path, *, owner: int = 0) -> None:
    s = path.lstat()
    require(not path.is_symlink() and s.st_uid == owner and s.st_mode & 0o022 == 0,
            'UNTRUSTED_PATH_' + path.name)


def original_unit_state() -> dict:
    assert os.geteuid() == 0
    require(RELEASE.is_dir() and (RELEASE/'venv').is_dir(), 'IMMUTABLE_RELEASE_MISSING')
    for p in (Path('/opt'), Path('/opt/bottrade-spot'), RELEASE, APP,
              RELEASE/'venv', PYTHON, STATE_ROOT, SOCKET_ROOT):
        trusted_root(p)
    require(Path('/opt/bottrade-spot/releases',ORIGINAL_RELEASE).is_dir(),
            'ORIGINAL_S8_SOURCE_LOST')
    require(not Path('/etc/bottrade-spot-s8/APPROVED_FOR_PAPER_CUTOVER').exists(),
            'PAPER_CUTOVER_MARKER_PRESENT')
    result = {}
    for u in UNITS:
        v = systemd_props(u)
        require(v.get('ActiveState') == 'inactive' and v.get('UnitFileState') == 'disabled',
                'CANDIDATE_UNIT_CHANGED_'+u)
        result[u] = (v['ActiveState'],v['UnitFileState'],v.get('ExecStart'))
    for t in TIMERS:
        v=systemd_props(t)
        require(v.get('ActiveState') == 'active' and v.get('UnitFileState') == 'enabled',
                'LEGACY_TIMER_DRIFT_'+t)
        result[t] = (v['ActiveState'],v['UnitFileState'],v.get('ExecStart'))
    return result


def snapshot_sources(now: datetime):
    data, raw = {}, {}
    for directory,(field,model) in SOURCES.items():
        p=SOURCE_ROOT/directory/'latest.json'
        parent=p.parent.lstat()
        # Existing BS producer projections reside in shared daemon roots
        # (root or sentinelx). They are not a new source of trade authority.
        # The actual JSON files MUST still be immutable-to-nonroot root files;
        # root mirrors them once, then runs all logic in an isolated sandbox.
        require(stat.S_ISDIR(parent.st_mode) and not p.parent.is_symlink()
                and not parent.st_mode & 0o002, 'SOURCE_PARENT_INVALID_'+directory)
        metadata=p.lstat()
        require(not p.is_symlink(), 'SOURCE_FILE_SYMLINK_'+directory)
        require(stat.S_ISREG(metadata.st_mode) and metadata.st_uid == 0 and
                metadata.st_mode & 0o022 == 0 and 0 < metadata.st_size < 12_000_000,
                'SOURCE_PATH_UNTRUSTED_'+directory)
        fd=os.open(p,os.O_RDONLY | os.O_NOFOLLOW)
        try:
            opened=os.fstat(fd)
            require(opened.st_ino==metadata.st_ino and opened.st_dev==metadata.st_dev,
                    'SOURCE_INODE_RACE_'+directory)
            with os.fdopen(fd,'rb') as stream:
                before=stream.read(12_000_001)
        except BaseException:
            try: os.close(fd)
            except OSError:pass
            raise
        require(len(before)==metadata.st_size, 'SOURCE_READ_RACE_'+directory)
        packet=json.loads(before)
        require(packet.get('model') == model, 'SOURCE_MODEL_MISMATCH_'+directory)
        rows=packet.get(field)
        require(isinstance(rows,list) and len(rows)>0, 'NO_SOURCE_ROWS_'+directory)
        indexed={}
        for item in rows:
            require(isinstance(item,dict), 'BAD_SOURCE_ROW_'+directory)
            oid=item.get('opportunity_id')
            require(isinstance(oid,str) and oid and oid not in indexed,
                    'DUPLICATE_SOURCE_ID_'+directory)
            indexed[oid]=item
        data[directory] = indexed
        raw[directory] = (p, before)
    # Abort if the active owner updated any file during snapshot collection.
    for _, (p, original) in raw.items():
        require(p.read_bytes()==original,'SOURCE_SNAPSHOT_CHANGED_DURING_COPY')
    sets=[set(x) for x in data.values()]
    require(len(set.intersection(*sets)) > 0 and all(x==sets[0] for x in sets),
            'SOURCE_COHORT_NOT_IDENTICAL')
    names=tuple(data)
    for oid in sets[0]:
        entries=[data[n][oid] for n in names]
        require(len({v.get('symbol') for v in entries}) == 1,
                'SOURCE_OPPORTUNITY_SYMBOL_DRIFT')
        require(type(entries[0].get('episode_index')) is int and entries[0]['episode_index']>=1,
                'SOURCE_EPISODE_INVALID')
        require(bool(entries[1].get('market_data_as_of')),
                'SOURCE_MARKET_ASOF_MISSING')
    gen=json.loads(raw['spot_v4_unified_generation_requalification_v1'][1])
    evaluated=datetime.fromisoformat(str(gen['evaluated_at']).replace('Z','+00:00'))
    require(evaluated.tzinfo and 0 <= (now-evaluated).total_seconds()<=900,
            'GENERATION_STALE_OR_FUTURE')
    return raw, len(sets[0]), gen['evaluated_at']


def clone_into_once_only_scope(raw: dict, token: str) -> tuple[Path, dict]:
    require(token.startswith('r2native2-20261015-') and token.replace('-','').isalnum(),
            'BAD_SCOPED_TOKEN')
    parent = STATE_ROOT / token
    parent.mkdir(mode=0o750,parents=False,exist_ok=False)
    os.chown(parent,0,973)
    # Root launch uses umask 0077: mkdir(mode=0750) produces 0700.
    # Explicitly restore 0750 so nonroot spotv4bs (gid 973) may traverse
    # only this unique source scope; files and other directories stay 0440.
    parent.chmod(0o750)
    require(stat.S_IMODE(parent.stat().st_mode)==0o750 and
            parent.stat().st_uid==0 and parent.stat().st_gid==973,
            'STAGE_SCOPE_PARENT_MODE_INVALID')
    digests = {}
    for directory, (source,contents) in raw.items():
        location=parent/directory
        location.mkdir(mode=0o750)
        if directory=='spot_v4_unified_opportunity_v1':
            os.chown(location,979,973)
            location.chmod(0o700)
        else:
            os.chown(location,0,973)
            location.chmod(0o550)
        target=location/'latest.json'
        fd=os.open(target,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o440)
        try:
            with os.fdopen(fd,'wb') as stream:
                stream.write(contents)
                stream.flush()
                os.fsync(stream.fileno())
        except BaseException:
            raise
        os.chown(target,0,973)
        target.chmod(0o440)
        require(target.read_bytes()==contents,'COPY_PARITY_FAILED_'+directory)
        digests[directory]=hashlib.sha256(contents).hexdigest()
    return parent, digests


def properties(kv: dict) -> list[str]:
    return ['--property='+key+'='+value for key,value in kv.items()]


def verify_socket(socket_path: Path) -> None:
    for _ in range(50):
        if socket_path.exists():break
        time.sleep(.2)
    if not socket_path.exists():
        raise RuntimeError('MARKET_UDS_SOCKET_MISSING')
    parent=socket_path.parent.lstat()
    s=socket_path.lstat()
    require(stat.S_ISDIR(parent.st_mode) and parent.st_uid==977 and
            parent.st_gid==973 and not parent.st_mode&0o007 and
            stat.S_ISSOCK(s.st_mode) and s.st_uid==977 and s.st_gid==973 and
            not s.st_mode&0o007 and bool(s.st_mode & stat.S_IWGRP),
            'MARKET_SOCKET_UNTRUSTED')


def unit_flags() -> dict:
    return {
        'Type':'exec', 'WorkingDirectory':str(APP),
        'PrivateTmp':'yes','ProtectHome':'yes','ProtectSystem':'strict',
        'NoNewPrivileges':'yes','CapabilityBoundingSet':'',
        'AmbientCapabilities':'','RestrictSUIDSGID':'yes',
        'PrivateDevices':'yes','LockPersonality':'yes',
        'ProtectKernelTunables':'yes','ProtectKernelModules':'yes',
        'ProtectControlGroups':'yes','KillMode':'control-group',
        'SendSIGKILL':'yes','TimeoutStopSec':'12s',
    }


def broker_command(token: str, socket_path: Path) -> tuple[str,list[str]]:
    name='spot-r2-native2-market-'+token.removeprefix('r2native2-')
    config=unit_flags()
    config.update({'User':'spotv4market','Group':'spotv4bs',
        'PrivateNetwork':'no','RestrictAddressFamilies':'AF_INET AF_INET6 AF_UNIX',
        'RuntimeDirectory':'bottrade-spot-public-market/'+token,
        'RuntimeDirectoryMode':'0770','UMask':'0007',
        'RuntimeMaxSec':'140s','TimeoutStartSec':'15s',
    })
    argv=['systemd-run','--unit='+name,'--collect','--quiet']+properties(config)
    argv+=['--setenv=PYTHONPATH='+str(APP),'--setenv=HOME=/nonexistent',
            str(PYTHON),'-B','-m','scripts.ops.spot_v4_s8_public_market_unix_broker_v1',
            '--socket',str(socket_path),'--allowed-peer-uid','979']
    return name,argv


def stage_command(token: str, scope: Path, socket_path: Path) -> tuple[str,list[str]]:
    name='spot-r2-native2-owner-'+token.removeprefix('r2native2-')
    config=unit_flags()
    config.update({'User':'spotv4bs','Group':'spotv4bs',
        'PrivateNetwork':'yes','RestrictAddressFamilies':'AF_UNIX',
        'IPAddressDeny':'any','ReadWritePaths':str(scope),
        'UMask':'0077','RuntimeMaxSec':'115s','TimeoutStartSec':'115s',
    })
    env={
        'PYTHONPATH':str(APP),
        'SPOT_V4_S8_TRUSTED_CODE_ROOT':str(APP),
        'SPOT_V4_S8_EXACT_MERGED_SHA':SOURCE_SHA,
        'SPOT_V4_S8_TRUSTED_PYTHON':str(PYTHON),
        'SPOT_V4_S8_PUBLIC_MARKET_SOCKET':str(socket_path),
        'SPOT_V4_S8_MARKET_BROKER_UID':'977',
        'BLOCK_LIVE_ORDER':'true','LIVE_TRADING':'false',
        'HOME':'/nonexistent','PYTHONDONTWRITEBYTECODE':'1',
    }
    argv=['systemd-run','--unit='+name,'--wait','--collect','--quiet']
    argv+=properties(config)
    argv+=['--setenv='+key+'='+value for key,value in env.items()]
    argv+=[str(PYTHON),'-B',str(APP/'scripts/spot_v4_unified_opportunity_v1.py'),
           '--stage-receipts-only','--emit-native-lane-watch','--state-root',
           str(scope/'spot_v4_unified_opportunity_v1')]
    return name,argv


def verified_native_timeframe_source(frames, source_hashes) -> bool:
    # 15m is the independent FAST lane source, not a fabricated 1h alias.
    # Require the extra 15m packet hash when exported. Current 1h/4h/1d
    # geometry remains independently verified by the existing owner.
    if not isinstance(frames, dict) or not frames:
        return False
    allowed={'15m','1h','4h','1d'}
    if not set(frames).issubset(allowed):
        return False
    if not all(isinstance(info,dict) and
               isinstance(info.get('patterns'),dict) and
               len(info['patterns'])==14 for info in frames.values()):
        return False
    required={'opportunity','market_context','phase3','generation','native_htf'}
    if '15m' in frames:
        required.add('fast_15m')
    if (not isinstance(source_hashes,dict) or
        not required.issubset(source_hashes) or
        not set(source_hashes).issubset(required)):
        return False
    return all(isinstance(value,str) and len(value)==64 and
               all(c in '0123456789abcdef' for c in value)
               for value in source_hashes.values())


def verify_research_result(scope: Path) -> dict:
    state=scope/'spot_v4_unified_opportunity_v1'
    diagpath=state/'stage_provenance_cycle_diagnostics.json'
    require(diagpath.is_file() and not diagpath.is_symlink(), 'NO_NATURAL_CYCLE_DIAGNOSTICS')
    diag=json.loads(diagpath.read_text())
    require(diag.get('status')=='PASS_RESEARCH_STAGE_RECEIPT_CYCLE'
            and diag.get('decision_authority')=='NONE'
            and diag.get('execution_effect')=='NONE'
            and all(diag.get(f) is False for f in (
                'ready_mutation','paper_mutation','be_mutation','live_order_change')),
            'NATURAL_STAGE_DIAGNOSTICS_UNTRUSTED')
    checked=diag.get('checked')
    appended=diag.get('receipts_appended')
    require(type(checked) is int and 0<checked<=5 and
            type(appended) is int and 0<=appended<=checked,
            'NATURAL_STAGE_COUNTS_INVALID')
    native_checked=diag.get('native_watch_checked')
    native_count=diag.get('native_watch_appended')
    require(diag.get('native_watch_enabled') is True
            and type(native_checked) is int and native_checked==checked
            and type(native_count) is int and 0<=native_count<=checked,
            'NATIVE_WATCH_DIAGNOSTICS_INVALID')
    native_path=state/'native_pattern_lane_watch_receipts.jsonl'
    native_records=[]
    if native_path.exists():
        meta=native_path.lstat()
        require(stat.S_ISREG(meta.st_mode) and meta.st_uid==979
                and meta.st_nlink==1 and meta.st_mode & 0o077==0
                and meta.st_size<=8_000_000 and not native_path.is_symlink(),
                'NATIVE_WATCH_FILE_UNTRUSTED')
        for line in native_path.read_text(encoding='utf-8').splitlines():
            row=json.loads(line)
            require(isinstance(row,dict),'NATIVE_WATCH_ROW_INVALID')
            body=dict(row)
            signed=body.pop('receipt_id',None)
            digest=hashlib.sha256(json.dumps(body,sort_keys=True,
                     separators=(',',':'),allow_nan=False).encode()).hexdigest()
            require(signed==digest and row.get('model')==
                'SPOT_V4_NATIVE_PATTERN_LANE_WATCH_SOURCE_V1' and
                row.get('status')=='PASS_NATIVE_PATTERN_LANE_WATCH_ONLY' and
                row.get('decision_authority')=='NONE' and
                row.get('execution_effect')=='NONE' and
                row.get('canonical_ready_authorized') is False and
                row.get('historical_stage_promoted') is False and
                all(row.get(k) is False for k in (
                    'ready_mutation','paper_mutation','be_mutation',
                    'telegram_mutation','live_order_change')) and
                set(row.get('lanes') or {})=={'FAST','MEDIUM','SWING'},
                'NATIVE_WATCH_RECEIPT_INVALID')
            frames=row.get('pattern_timeframes')
            require(verified_native_timeframe_source(frames,
                    row.get('source_packet_sha256')),
                    'NATIVE_PATTERN_TIMEFRAME_SCOPE_INVALID')
            native_records.append(row)
    require(len(native_records)==native_count,'NATIVE_LEDGER_COUNT_MISMATCH')
    ledger=state/'stage_provenance_receipts.jsonl'
    records=[]
    if ledger.exists():
        require(ledger.is_file() and not ledger.is_symlink() and
                ledger.stat().st_size<=8_000_000,
                'RESEARCH_LEDGER_UNTRUSTED')
        for line in ledger.read_text().splitlines():
            rec=json.loads(line)
            body=dict(rec);signed=body.pop('receipt_id',None)
            digest=hashlib.sha256(json.dumps(body,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
            require(signed==digest and rec.get('status')=='PASS_CAUSAL_STAGE_RECEIPT_WATCH_ONLY'
                    and rec.get('decision_authority')=='NONE'
                    and all(rec.get(k) is False for k in (
                        'ready_mutation','paper_mutation','be_mutation','live_order_change')),
                    'STAGE_RECEIPT_INVALID')
            records.append(rec)
    require(len(records)==appended,'STAGE_LEDGER_COUNT_MISMATCH')
    return {'status':'PASS_ISOLATED_NATIVE_PATTERN_LANE_OWNER_CYCLE',
            'native_watch_checked':native_checked,
            'native_watch_appended':native_count,
            'native_watch_blockers':diag.get('native_watch_blocker_counts',{}),
            'native_lane_statuses':{
                lane:sorted({r['lanes'][lane]['status'] for r in native_records})
                for lane in ('FAST','MEDIUM','SWING')},
            'native_verified_timeframes':{
                tf:sum(tf in r['pattern_timeframes'] for r in native_records)
                for tf in ('15m','1h','4h','1d')},
            'native_ready_mutation':False,
            'eligible_checked':checked,'receipts_appended':appended,
            'stage_events':{stage:sum(r.get('stage')==stage for r in records)
                            for stage in sorted({r.get('stage') for r in records})},
            'verified_cross_snapshot_rollovers':diag.get('context_snapshot_rollovers_verified',0),
            'blocker_counts':diag.get('blocker_counts',{}),
            'natural_transition_confirmed':any(r.get('stage')!='PRE_GAINER' for r in records),
            'current_canonical_stage_published':False,
            'ready_mutation':False,'paper_mutation':False,
            'be_mutation':False,'live_order_change':False}


def main() -> int:
    parser=argparse.ArgumentParser()
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--preflight-only',action='store_true')
    mode.add_argument('--execute-once',action='store_true')
    args=parser.parse_args()
    now=datetime.now(timezone.utc)
    try:
        first=original_unit_state()
        snap,count,asof=snapshot_sources(now)
        source_bytes=(APP/'scripts/spot_v4_unified_opportunity_v1.py').read_bytes()
        require(b'--stage-receipts-only' in source_bytes and
                b'--emit-native-lane-watch' in source_bytes,
                'SOURCE_OWNER_STAGE_ENTRYPOINT_MISSING')
        require(b'client.get_klines' in (APP/'screener_v33/spot_v4/native_htf_structure_v1.py').read_bytes(),
                'NATIVE_PUBLIC_KLINE_CONTRACT_MISSING')
        evidence={'source_sha':SOURCE_SHA,'mode':'PREFLIGHT_ONLY',
                  'original_writer_not_touched':True,
                  'snapshot_opportunities':count,'generation_evaluated_at':asof,
                  'status':'PASS_BOUND_R2_OWNER_SOURCE_PREFLIGHT'}
        if args.preflight_only:
            print(json.dumps(evidence,sort_keys=True));return 0
        import secrets
        token='r2native2-20261015-'+secrets.token_hex(5)
        socket_path=SOCKET_ROOT/token/'pub.sock'
        scope,digests=clone_into_once_only_scope(snap,token)
        broker,market_args=broker_command(token,socket_path)
        stage,owner_args=stage_command(token,scope,socket_path)
        result=None
        try:
            command(market_args,timeout=18)
            verify_socket(socket_path)
            worker=command(owner_args,timeout=125,check=False)
            require(worker.returncode==0,'ISOLATED_OWNER_SUBPROCESS_FAILED')
            result=verify_research_result(scope)
        finally:
            # Even a launch that returns nonzero might have allocated a
            # transient unit: always request its cleanup, never leak a broker.
            command(['systemctl','stop',broker],timeout=18,check=False)
            # Recheck the original service and timers AFTER ephemeral work.
            after=original_unit_state()
            require(first==after, 'ORIGINAL_S8_SERVICE_OR_TIMER_DRIFT')
            require(not socket_path.exists(),'BROKER_SOCKET_NOT_CLEANED')
        require(result is not None,'OWNER_RESULT_MISSING')
        receipt={**evidence,**result,'mode':'EXECUTE_ONCE_NO_TRADING',
                 'scope':str(scope),'snapshot_sha256':digests,
                 'broker_stopped':True,'original_unit_state_unchanged':True,
                 'stage_owner_source_only':True,'native_opt_in_only':True,'nonroot_market_broker':True,
                 'nonroot_af_unix_network_isolated_owner':True,
                 'evaluated_at':datetime.now(timezone.utc).isoformat(),
                 'full_three_ui_goals_done':False}
        target=scope/'natural_source_receipt.json'
        fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,'w') as stream:
            json.dump(receipt,stream,sort_keys=True,indent=2)
            stream.flush();os.fsync(stream.fileno())
        # Never re-run this token; preserved original input hash lineage.
        output={k:v for k,v in receipt.items() if k not in ('snapshot_sha256',)}
        print(json.dumps(output,sort_keys=True))
        return 0
    except (RuntimeError,ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as exc:
        print(json.dumps({'result':'BLOCKED_R2_NATURAL_SOURCE_FAIL_CLOSED',
                          'reason_code':str(exc)[:150],
                          'paper_mutation':False,'be_mutation':False,
                          'live_order_change':False},sort_keys=True))
        return 4


if __name__=='__main__':
    raise SystemExit(main())
