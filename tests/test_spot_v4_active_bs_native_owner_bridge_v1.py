"""Same live original BS Stage slot, signed Native WATCH, no new scanner."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from screener_v33.spot_v4 import native_watch_active_bs_bridge_v1 as bridge


def setup(monkeypatch,tmp_path,mode='WATCH_ONLY'):
    root=tmp_path/'active';owner=root/'research/spot_v4_unified_opportunity_v1'
    owner.mkdir(parents=True)
    monkeypatch.setattr(bridge,'ACTIVE_ROOT',root)
    monkeypatch.setattr(bridge,'exact_source_verified',lambda path:True)
    monkeypatch.setenv(bridge.MODE_ENV,mode)
    return root,owner


def status():
    return dict(status='PASS_RESEARCH_STAGE_RECEIPT_CYCLE',
                evaluated_at='2026-10-15T09:58:00+00:00',
                checked=5,native_watch_enabled=True,native_watch_checked=5,
                native_watch_appended=1,native_watch_blocker_counts={'CURRENT_GENERATION_MISSING':4},
                ready_mutation=False,paper_mutation=False,be_mutation=False,
                live_order_change=False,stage_carryover_authorized=False,
                decision_authority='NONE',execution_effect='NONE')


def test_same_original_bs_parent_native_slot_uses_exact_source(monkeypatch,tmp_path):
    root,owner=setup(monkeypatch,tmp_path)
    calls=[]
    def fake_subprocess(argv,**kwargs):
        calls.append((argv,kwargs))
        (owner/'stage_provenance_cycle_diagnostics.json').write_text(json.dumps(
            dict(status(),model='SPOT_V4_STAGE_RECEIPT_CYCLE_DIAGNOSTICS_V1',
                 schema_version='1.0.0')))
        return SimpleNamespace(returncode=0,stdout=json.dumps(status()),stderr='')
    monkeypatch.setattr(bridge.subprocess,'run',fake_subprocess)
    result=bridge.emit_from_existing_active_bs_owner(root)
    assert result['status']=='PASS'
    assert result['native_watch_appended']==1
    assert len(calls)==1
    argv,options=calls[0]
    assert argv[-2:]==['--stage-receipts-only','--emit-native-lane-watch']
    assert argv[0]==str(bridge.PYTHON)
    assert options['timeout']==55
    assert options['env']['BLOCK_LIVE_ORDER']=='true'
    assert options['env']['LIVE_TRADING']=='false'
    assert 'BINANCE_API_KEY' not in options['env']
    assert all(result[k] is False for k in ('ready_mutation','paper_mutation','be_mutation','live_order_change'))

@pytest.mark.parametrize('invalid',[
    ('unset',''),('bad','FULL'),('wrong_root','WATCH_ONLY'),
    ('bad_owner','WATCH_ONLY'),('unverified_source','WATCH_ONLY'),
])
def test_invalid_mode_root_source_fails_before_spawn(monkeypatch,tmp_path,invalid):
    root,owner=setup(monkeypatch,tmp_path,invalid[1])
    key=invalid[0]
    if key=='wrong_root':root=tmp_path/'other'
    if key=='bad_owner':owner.chmod(0o777)
    if key=='unverified_source':monkeypatch.setattr(bridge,'exact_source_verified',lambda _p:False)
    def explode(*a,**kw):raise AssertionError('child may not run')
    monkeypatch.setattr(bridge.subprocess,'run',explode)
    assert bridge.emit_from_existing_active_bs_owner(root)['status'].startswith('FAIL_CLOSED')

@pytest.mark.parametrize('tamper',[
    ('native_watch_checked',6),('native_watch_appended',6),
    ('native_watch_enabled',False),('ready_mutation',True),
    ('evaluated_at','2026-10-15T00:00:00Z'),
])
def test_false_diagnostics_never_pass(monkeypatch,tmp_path,tamper):
    root,owner=setup(monkeypatch,tmp_path)
    def fake(*args,**kwargs):
        changed=status();changed[tamper[0]]=tamper[1]
        (owner/'stage_provenance_cycle_diagnostics.json').write_text(json.dumps(
            dict(changed,model='SPOT_V4_STAGE_RECEIPT_CYCLE_DIAGNOSTICS_V1',
                 schema_version='1.0.0')))
        return SimpleNamespace(returncode=0,stdout=json.dumps(status()),stderr='')
    monkeypatch.setattr(bridge.subprocess,'run',fake)
    assert bridge.emit_from_existing_active_bs_owner(root)['status'].startswith('FAIL_CLOSED')


def test_child_failure_and_missing_diagnostics_fail_closed(monkeypatch,tmp_path):
    root,owner=setup(monkeypatch,tmp_path)
    monkeypatch.setattr(bridge.subprocess,'run',lambda *a,**k:SimpleNamespace(returncode=3,stdout='',stderr=''))
    assert bridge.emit_from_existing_active_bs_owner(root)['status'].startswith('FAIL_CLOSED')
    monkeypatch.setattr(bridge.subprocess,'run',lambda *a,**k:SimpleNamespace(returncode=0,stdout=json.dumps(status()),stderr=''))
    assert bridge.emit_from_existing_active_bs_owner(root)['status'].startswith('FAIL_CLOSED')


def test_default_parent_declares_no_native_trigger(monkeypatch,tmp_path):
    # Optional mode must never be pulled from S8 candidate flag accidentally.
    root,owner=setup(monkeypatch,tmp_path,'')
    monkeypatch.setenv('SPOT_V4_S8_NATIVE_PATTERN_LANE_WATCH_OPT_IN','WATCH_ONLY')
    assert bridge.emit_from_existing_active_bs_owner(root)['status'].startswith('FAIL_CLOSED')
