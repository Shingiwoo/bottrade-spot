"""Exact immutable single BS owner candidate, never a parallel live scanner."""
from __future__ import annotations
import importlib.util
import ast
from pathlib import Path
from unittest.mock import patch
import pytest

SCRIPT=Path(__file__).resolve().parents[2]/'scripts/ops/spot_v4_r2_s8_fresh_bs_owner_oneshot_20261015.py'

def runner():
    spec=importlib.util.spec_from_file_location('fresh_nontrading_s8',SCRIPT)
    obj=importlib.util.module_from_spec(spec);spec.loader.exec_module(obj)
    return obj


def test_exact_immutable_release_and_broker_source_hash():
    m=runner()
    assert m.SOURCE_SHA=='5fa1d5ee355d768b8b19e2865023fd224c0c8c87'
    assert m.PINS['scripts/ops/spot_v4_s8_public_market_unix_broker_v1.py']==\
      'cc12c569671eeda5988329cf8ef3eefa6b226e42b854904368042c6b31b02b54'
    assert m.STATE==Path('/var/lib/bottrade-spot-s8/bs')
    assert len(m.TIMERS)==3 and len(m.CANDIDATES)==5


def test_parent_exact_one_existing_stage_owner_no_inet_no_creds():
    m=runner();socket=Path('/run/bottrade-spot-public-market/r2five-test/market.sock')
    args=m.parent_command('r2fivetest',socket)
    joined=' '.join(args)
    assert 'PrivateNetwork=yes' in joined
    assert 'RestrictAddressFamilies=AF_UNIX' in joined
    assert 'IPAddressDeny=any' in joined
    assert 'User=spotv4bs' in joined
    assert 'NoNewPrivileges=yes' in joined
    assert 'ProtectSystem=strict' in joined
    assert 'SPOT_V4_S8_NATIVE_PATTERN_LANE_WATCH_OPT_IN=WATCH_ONLY' in joined
    assert 'BLOCK_LIVE_ORDER=true' in joined and 'LIVE_TRADING=false' in joined
    assert 'StateDirectory=bottrade-spot-s8/bs' in joined
    assert args.count('--app-root')==1
    assert 'spot_v4_strategy_matrix_shadow_v1.py' in joined
    assert 'API_KEY' not in joined and 'TELEGRAM_TOKEN' not in joined


def test_market_broker_single_uds_credentialless_public_only():
    m=runner();argv,sock=m.market_command('r2fivetest')
    joined=' '.join(argv)
    assert 'User=spotv4market' in joined
    assert '--allowed-peer-uid 979' in joined
    assert 'spot_v4_s8_public_market_unix_broker_v1' in joined
    assert 'RuntimeDirectory=bottrade-spot-public-market/r2fivetest' in joined
    assert str(sock) in argv
    assert 'Binance-API-Key' not in joined


def test_bad_candidate_unit_blocks_parent_before_running(monkeypatch):
    m=runner()
    monkeypatch.setattr(m,'unit',lambda name:{'ActiveState':'active','UnitFileState':'enabled'})
    with pytest.raises(RuntimeError,match='S8_CANDIDATE_UNIT_CHANGED'):
        m.units()


def test_bad_legacy_timer_blocks_parent_before_running(monkeypatch):
    m=runner()
    monkeypatch.setattr(m,'unit',lambda name:{'ActiveState':'inactive','UnitFileState':'disabled'})
    with pytest.raises(RuntimeError,match='ORIGINAL_TIMER_CHANGED'):
        m.units()


def test_only_preflight_or_unique_once_without_web_publishing():
    src=SCRIPT.read_text();tree=ast.parse(src)
    assert 'mutate_web' not in src
    assert 'SPOT_V4_S8_TRUSTED_CODE_ROOT' in src
    assert 'native_published_to_web' in src
    assert 'BLOCK_LIVE_ORDER' in src
    assert 'PAPER_MARKER_FORBIDDEN' in src
    assert 'shutil.copytree' in src
    assert not any('os.remove' in ast.unparse(n.func) for n in ast.walk(tree) if isinstance(n,ast.Call))

def test_current_candidate_four_sources_and_native_diagnostics(tmp_path, monkeypatch):
    import json
    from datetime import datetime, timedelta, timezone
    m=runner()
    t=datetime.now(timezone.utc)
    path=tmp_path/'research/spot_v4_unified_market_context_v1'
    path.mkdir(parents=True)
    (path/'latest.json').write_text(json.dumps({
        'contexts':[{'market_data_as_of':t.isoformat()}]}))
    monkeypatch.setattr(m,'STATE',tmp_path)
    fields=('spot_v4_unified_opportunity_v1','spot_v4_unified_market_context_v1',
            'spot_v4_unified_invalidation_research_v1',
            'spot_v4_unified_generation_requalification_v1')
    snapshots={key:{'evaluated_at':t.isoformat()} for key in fields}
    snapshots['stage_cycle']={'status':'PASS_RESEARCH_STAGE_RECEIPT_CYCLE',
        'native_watch_enabled':True,'checked':2,'native_watch_checked':2,
        'native_watch_appended':0}
    start=t-timedelta(seconds=20)
    assert m.verify_current_candidate_cycle(snapshots,start).startswith('PASS_')
    snapshots[fields[0]]['evaluated_at']=(t-timedelta(hours=1)).isoformat()
    assert m.verify_current_candidate_cycle(snapshots,start).startswith('BLOCKED_')
    snapshots[fields[0]]['evaluated_at']=t.isoformat()
    snapshots['stage_cycle']['native_watch_checked']=1
    assert m.verify_current_candidate_cycle(snapshots,start).startswith('BLOCKED_')
    snapshots['stage_cycle']['native_watch_checked']=2
    snapshots['stage_cycle']['native_watch_appended']=3
    assert m.verify_current_candidate_cycle(snapshots,start).startswith('BLOCKED_')

def test_broker_missing_socket_is_stopped_and_parent_never_started(monkeypatch):
    m=runner()
    steps=[]
    monkeypatch.setattr(m,'preflight',lambda: {'units':'unchanged'})
    monkeypatch.setattr(m,'summaries',lambda: {})
    monkeypatch.setattr(m,'safe_backup',lambda token: (Path('/tmp/scoped-unpublished'),0))
    monkeypatch.setattr(m,'market_command',lambda token: (['market-create'],Path('/tmp/no-real-native-socket')))
    monkeypatch.setattr(m,'parent_command',lambda token,sock:['parent-should-not-run'])
    monkeypatch.setattr(m,'assert_socket',lambda sock: (_ for _ in ()).throw(RuntimeError('SOCKET_MISSING')))
    def mocked_call(argv,**kwargs):
        steps.append(argv[0])
        status=3 if argv[:2]==['systemctl','is-active'] else 0
        return type('Result',(),{'returncode':status,'stdout':'','stderr':''})()
    monkeypatch.setattr(m,'call',mocked_call)
    with pytest.raises(RuntimeError,match='SOCKET_MISSING'):
        m.once()
    assert steps==['market-create']+['systemctl']*4


def test_parent_failure_preserves_candidate_only_evidence_and_broker_stop(monkeypatch):
    m=runner();events=[]
    monkeypatch.setattr(m,'preflight',lambda: {'units':'unchanged'})
    monkeypatch.setattr(m,'summaries',lambda: {})
    monkeypatch.setattr(m,'safe_backup',lambda token: (Path('/tmp/scoped-unpublished'),0))
    monkeypatch.setattr(m,'market_command',lambda token: (['start-market'],Path('/tmp/no-real-native-socket')))
    monkeypatch.setattr(m,'parent_command',lambda token,sock:['run-parent'])
    monkeypatch.setattr(m,'assert_socket',lambda sock: None)
    def mocked_call(argv,**kwargs):
        events.append(argv[0])
        if argv[0]=='run-parent':
            return type('Result',(),{'returncode':3,'stdout':'','stderr':''})()
        status=3 if argv[:2]==['systemctl','is-active'] else 0
        return type('Result',(),{'returncode':status,'stdout':'','stderr':''})()
    monkeypatch.setattr(m,'call',mocked_call)
    result=m.once()
    assert result['owner_exit']==3
    assert result['native_published_to_web'] is False
    assert result['ready_mutation'] is False
    assert result['paper_mutation'] is False
    assert events==['start-market','run-parent']+['systemctl']*4

def test_private_backup_refuses_symlink_before_copy(tmp_path,monkeypatch):
    m=runner()
    state=tmp_path/'research_source';state.mkdir()
    (state/'old').write_text('old')
    (state/'escape').symlink_to('/etc/passwd')
    backup=tmp_path/'backups';backup.mkdir()
    monkeypatch.setattr(m,'STATE',state)
    monkeypatch.setattr(m,'BACKUPS',backup)
    with pytest.raises(RuntimeError,match='SPECIAL_FILE_FORBIDDEN'):
        m.safe_backup('bad-test')
    assert list(backup.iterdir())==[]

def test_transient_parent_stop_exception_still_stops_broker(monkeypatch):
    m=runner();stops=[]
    monkeypatch.setattr(m,'preflight',lambda:{'units':'unchanged'})
    monkeypatch.setattr(m,'summaries',lambda:{})
    monkeypatch.setattr(m,'safe_backup',lambda token:(Path('/tmp/scoped-unpublished'),0))
    monkeypatch.setattr(m,'market_command',lambda token:(['start-market'],Path('/tmp/no-real-native-socket')))
    monkeypatch.setattr(m,'parent_command',lambda token,sock:['run-parent'])
    monkeypatch.setattr(m,'assert_socket',lambda sock:None)
    def fake(argv,**kwargs):
        if argv[:2]==['systemctl','stop']:
            stops.append(argv[2])
            if argv[2].startswith('spot-r2-5fa-bs-'):
                raise RuntimeError('SIMULATED_PARENT_STOP_FAILURE')
        rc=3 if argv[:2]==['systemctl','is-active'] else 0
        return type('Output',(),{'returncode':rc,'stdout':'','stderr':''})()
    monkeypatch.setattr(m,'call',fake)
    with pytest.raises(RuntimeError,match='TRANSIENT_UNIT_STOP_COMMAND_FAILED'):
        m.once()
    assert len(stops)==2
    assert stops[0].startswith('spot-r2-5fa-bs-')
    assert stops[1].startswith('spot-r2-5fa-market-')
