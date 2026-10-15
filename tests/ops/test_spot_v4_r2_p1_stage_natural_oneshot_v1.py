"""R2 one-shot source bound and negative safety tests; no market network."""
import importlib.util
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
import pytest

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'scripts/ops/spot_v4_r2_p1_stage_natural_oneshot_v1.py'


def load():
    spec=importlib.util.spec_from_file_location('r2_p1_natural_source', SOURCE)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def fixtures(tmp_path, monkeypatch):
    m=load()
    monkeypatch.setattr(m,'SOURCE_ROOT',tmp_path)
    now=datetime.now(timezone.utc)
    oid='UO-TEST-EXACT'
    rows=[{'opportunity_id':oid,'symbol':'TESTUSDT','episode_index':1,
           'market_data_as_of':(now-timedelta(seconds=55)).isoformat()}]
    for folder,(field,model) in m.SOURCES.items():
        path=tmp_path/folder
        path.mkdir()
        body={'model':model,field:rows}
        if folder=='spot_v4_unified_generation_requalification_v1':
            body['evaluated_at']=(now-timedelta(seconds=20)).isoformat()
        (path/'latest.json').write_text(json.dumps(body))
    return m,now,rows


def test_valid_exact_fourway_source_mirror_is_read_only(tmp_path,monkeypatch):
    m,now,_=fixtures(tmp_path,monkeypatch)
    state,count,asof=m.snapshot_sources(now)
    assert count==1 and len(state)==4 and asof
    assert all(len(raw)>10 for _,raw in state.values())


def test_snapshot_fails_closed_on_duplicate_or_cross_symbol(tmp_path,monkeypatch):
    m,now,rows=fixtures(tmp_path,monkeypatch)
    p=tmp_path/'spot_v4_unified_invalidation_research_v1/latest.json'
    d=json.loads(p.read_text());d['contexts'].append(dict(rows[0]));p.write_text(json.dumps(d))
    with pytest.raises(RuntimeError,match='DUPLICATE_SOURCE_ID'):
        m.snapshot_sources(now)
    d['contexts']=[dict(rows[0],symbol='OTHERUSDT')];p.write_text(json.dumps(d))
    with pytest.raises(RuntimeError,match='SOURCE_OPPORTUNITY_SYMBOL_DRIFT'):
        m.snapshot_sources(now)


def test_snapshot_stale_or_missing_episode_does_not_create_stage(tmp_path,monkeypatch):
    m,now,rows=fixtures(tmp_path,monkeypatch)
    p=tmp_path/'spot_v4_unified_generation_requalification_v1/latest.json'
    d=json.loads(p.read_text());d['evaluated_at']=(now-timedelta(hours=1)).isoformat();p.write_text(json.dumps(d))
    with pytest.raises(RuntimeError,match='GENERATION_STALE_OR_FUTURE'):
        m.snapshot_sources(now)
    d['evaluated_at']=now.isoformat();p.write_text(json.dumps(d))
    p=tmp_path/'spot_v4_unified_opportunity_v1/latest.json'
    o=json.loads(p.read_text());o['opportunities'][0].pop('episode_index');p.write_text(json.dumps(o))
    with pytest.raises(RuntimeError,match='SOURCE_EPISODE_INVALID'):
        m.snapshot_sources(now)


def test_explicit_sandbox_policy_never_has_http_client_or_live_auth(tmp_path):
    m=load()
    name,command=m.stage_command('r2p1-20261015-test00001',tmp_path,
        Path('/run/bottrade-spot-public-market/r2p1-20261015-test00001/pub.sock'))
    assert '--stage-receipts-only' in command
    assert '--setenv=BLOCK_LIVE_ORDER=true' in command
    assert '--setenv=LIVE_TRADING=false' in command
    assert '--setenv=SPOT_V4_S8_TRUSTED_CODE_ROOT='+str(m.APP) in command
    for value in ('PrivateNetwork=yes','RestrictAddressFamilies=AF_UNIX',
                  'IPAddressDeny=any','ProtectSystem=strict',
                  'NoNewPrivileges=yes','CapabilityBoundingSet=',
                  'ReadWritePaths='+str(tmp_path)):
        assert '--property='+value in command
    assert not any('BINANCE_API_KEY' in a or 'TELEGRAM_TOKEN' in a for a in command)
    broker,bc=m.broker_command('r2p1-20261015-test00001',
        Path('/run/bottrade-spot-public-market/r2p1-20261015-test00001/pub.sock'))
    assert '--property=User=spotv4market' in bc
    assert '--property=Group=spotv4bs' in bc
    assert '--allowed-peer-uid' in bc and '979' in bc
    assert broker != name


def test_invalid_research_diagnostics_fail_closed(tmp_path):
    m=load();root=tmp_path/'spot_v4_unified_opportunity_v1';root.mkdir()
    p=root/'stage_provenance_cycle_diagnostics.json'
    d=dict(status='PASS_RESEARCH_STAGE_RECEIPT_CYCLE',decision_authority='NONE',
      execution_effect='NONE',ready_mutation=False,paper_mutation=False,
      be_mutation=False,live_order_change=False,checked=2,receipts_appended=0,
      blocker_counts={'WAIT_SOURCE':2})
    p.write_text(json.dumps(d))
    result=m.verify_research_result(tmp_path)
    assert result['eligible_checked']==2
    assert result['natural_transition_confirmed'] is False
    assert result['ready_mutation'] is False
    d['ready_mutation']=True;p.write_text(json.dumps(d))
    with pytest.raises(RuntimeError,match='NATURAL_STAGE_DIAGNOSTICS_UNTRUSTED'):
        m.verify_research_result(tmp_path)


def test_operator_has_no_default_live_execution(monkeypatch,capsys):
    m=load()
    # An explicit CLI mode is mandatory; accidental import does no work.
    assert '--preflight-only' in SOURCE.read_text()
    assert '--execute-once' in SOURCE.read_text()
    assert 'systemctl\',\'restart' not in SOURCE.read_text()
    assert 'spot_v4_canonical_signal_dev_paper_v1.py' not in SOURCE.read_text()


def test_root_private_umask_still_allows_only_spotv4bs_traverse(tmp_path,monkeypatch):
    import os,stat
    m,now,_=fixtures(tmp_path,monkeypatch)
    raw,count,_=m.snapshot_sources(now)
    monkeypatch.setattr(m,'STATE_ROOT',tmp_path)
    old=os.umask(0o077)
    try:
        parent,hashes=m.clone_into_once_only_scope(raw,'r2p1-20261015-testscope01')
    finally:
        os.umask(old)
    parent_mode=stat.S_IMODE(parent.stat().st_mode)
    assert parent_mode==0o750
    assert parent.stat().st_gid==973
    assert len(hashes)==4
    for name in m.SOURCES:
        p=parent/name/'latest.json'
        assert stat.S_IMODE(p.stat().st_mode)==0o440
    assert stat.S_IMODE((parent/'spot_v4_unified_opportunity_v1').stat().st_mode)==0o700
