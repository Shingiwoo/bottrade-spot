"""Optional native WATCH is a single original Stage-owner call, never a daemon."""
from __future__ import annotations
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import pytest

SOURCE=Path(__file__).resolve().parents[1]/'scripts/spot_v4_strategy_matrix_shadow_v1.py'


def runner():
    spec=importlib.util.spec_from_file_location('same_bs_owner_r2_native_gate',SOURCE)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def fixture(tmp_path,monkeypatch, *, s8=True):
    m=runner()
    app_root=tmp_path/'owner'
    code=app_root/'app';script=code/'scripts/spot_v4_unified_opportunity_v1.py'
    script.parent.mkdir(parents=True)
    script.write_text('# mocked stage source, no execution')
    m._S8_UNIFIED_CODE_ROOT=code if s8 else None
    calls=[]
    def fake_run(argv,**kwargs):
        calls.append((argv,kwargs))
        stdout='{}'
        if '--emit-native-lane-watch' in argv:
            output={
                'status':'PASS_RESEARCH_STAGE_RECEIPT_CYCLE',
                'evaluated_at':'2026-10-15T07:25:00+00:00',
                'checked':2,'receipts_appended':0,'blocker_counts':{'NO_NEW_STAGE':2},
                'native_watch_enabled':True,'native_watch_checked':2,
                'native_watch_appended':0,
                'native_watch_blocker_counts':{'CURRENT_GENERATION_MISSING':2},
                'decision_authority':'NONE','execution_effect':'NONE',
                'ready_mutation':False,'paper_mutation':False,
                'be_mutation':False,'live_order_change':False,
                'stage_carryover_authorized':False,
            }
            source=app_root/'research/spot_v4_unified_opportunity_v1'
            source.mkdir(parents=True,exist_ok=True)
            diagnostic=dict(output,model='SPOT_V4_STAGE_RECEIPT_CYCLE_DIAGNOSTICS_V1',
                            schema_version='1.0.0')
            path=source/'stage_provenance_cycle_diagnostics.json'
            path.write_text(json.dumps(diagnostic))
            path.chmod(0o600)
            stdout=json.dumps(output)
        return SimpleNamespace(returncode=0,stdout=stdout,stderr='')
    monkeypatch.setattr(m.subprocess,'run',fake_run)
    return m,app_root,calls


def test_default_same_stage_owner_does_not_emit_native(tmp_path,monkeypatch):
    monkeypatch.delenv('SPOT_V4_S8_NATIVE_PATTERN_LANE_WATCH_OPT_IN',raising=False)
    m,root,calls=fixture(tmp_path,monkeypatch,s8=False)
    assert m._run_unified_opportunity_stage_receipt_sidecar(root,upstream_status='PASS')['status']=='PASS'
    assert len(calls)==1
    args,kwargs=calls[0]
    assert args[-1]=='--stage-receipts-only'
    assert '--emit-native-lane-watch' not in args
    assert kwargs['check'] is False


def test_native_watch_exact_optin_only_under_same_trusted_s8_owner(tmp_path,monkeypatch):
    monkeypatch.setenv('SPOT_V4_S8_NATIVE_PATTERN_LANE_WATCH_OPT_IN','WATCH_ONLY')
    m,root,calls=fixture(tmp_path,monkeypatch,s8=True)
    result=m._run_unified_opportunity_stage_receipt_sidecar(root,upstream_status='PASS')
    assert result['status']=='PASS'
    assert len(calls)==1
    args,kwargs=calls[0]
    assert args[-2:]==['--stage-receipts-only','--emit-native-lane-watch']
    assert kwargs['timeout']<=70
    assert result['execution_effect']=='NONE'
    assert all(result[name] is False for name in ('ready_mutation','paper_mutation','be_mutation','live_order_change'))
    assert 'native-watch' not in ' '.join(args[:-1])


def test_live_legacy_or_unrecognized_enable_fails_closed(tmp_path,monkeypatch):
    m,root,calls=fixture(tmp_path,monkeypatch,s8=False)
    monkeypatch.setenv('SPOT_V4_S8_NATIVE_PATTERN_LANE_WATCH_OPT_IN','WATCH_ONLY')
    result=m._run_unified_opportunity_stage_receipt_sidecar(root,upstream_status='PASS')
    assert result['reason']=='NATIVE_WATCH_REQUIRES_TRUSTED_S8_IMMUTABLE_OWNER'
    assert not calls
    monkeypatch.setenv('SPOT_V4_S8_NATIVE_PATTERN_LANE_WATCH_OPT_IN','YES')
    assert m._run_unified_opportunity_stage_receipt_sidecar(root,upstream_status='PASS')['reason']=='NATIVE_WATCH_OPT_IN_UNRECOGNIZED'
    assert not calls


def test_upstream_unqualified_never_calls_market_child(tmp_path,monkeypatch):
    monkeypatch.setenv('SPOT_V4_S8_NATIVE_PATTERN_LANE_WATCH_OPT_IN','WATCH_ONLY')
    m,root,calls=fixture(tmp_path,monkeypatch,s8=True)
    result=m._run_unified_opportunity_stage_receipt_sidecar(root,upstream_status='WAIT')
    assert result['status']=='SKIP_UPSTREAM_NOT_PASS'
    assert not calls


def test_missing_stage_source_skips_and_cannot_create_another_scanner(tmp_path,monkeypatch):
    monkeypatch.setenv('SPOT_V4_S8_NATIVE_PATTERN_LANE_WATCH_OPT_IN','WATCH_ONLY')
    m,root,calls=fixture(tmp_path,monkeypatch,s8=True)
    (root/'app/scripts/spot_v4_unified_opportunity_v1.py').unlink()
    assert m._run_unified_opportunity_stage_receipt_sidecar(root,upstream_status='PASS')['status']=='SKIP_SOURCE_MISSING'
    assert not calls

def test_native_optin_persisted_source_must_match_stdout_and_no_authority(tmp_path,monkeypatch):
    monkeypatch.setenv('SPOT_V4_S8_NATIVE_PATTERN_LANE_WATCH_OPT_IN','WATCH_ONLY')
    m,root,calls=fixture(tmp_path,monkeypatch,s8=True)
    assert m._run_unified_opportunity_stage_receipt_sidecar(root,upstream_status='PASS')['status']=='PASS'
    state=root/'research/spot_v4_unified_opportunity_v1'
    saved=state/'stage_provenance_cycle_diagnostics.json'
    original=json.loads(saved.read_text())
    stdout=json.dumps({k:v for k,v in original.items() if k not in ('model','schema_version')})
    assert m._native_watch_cycle_telemetry_verified(state,stdout) is True
    for bad in (
        {'native_watch_checked':1},
        {'native_watch_appended':3},
        {'native_watch_enabled':False},
        {'evaluated_at':'2026-10-14T00:00:00+00:00'},
        {'ready_mutation':True},
        {'decision_authority':'READY'},
    ):
        forged=dict(original,**bad)
        saved.write_text(json.dumps(forged))
        assert m._native_watch_cycle_telemetry_verified(state,stdout) is False
    saved.write_text(json.dumps(original));saved.chmod(0o666)
    assert m._native_watch_cycle_telemetry_verified(state,stdout) is False


def capacity_fixture(tmp_path,monkeypatch,*, overrides=None, stored=None, returncode=3):
    monkeypatch.setenv('SPOT_V4_S8_NATIVE_PATTERN_LANE_WATCH_OPT_IN','WATCH_ONLY')
    m=runner()
    app_root=tmp_path/'owner'
    code=app_root/'app';script=code/'scripts/spot_v4_unified_opportunity_v1.py'
    script.parent.mkdir(parents=True)
    script.write_text('# mocked stage source, no execution')
    m._S8_UNIFIED_CODE_ROOT=code
    out={
        'status':'HOLD_NATIVE_LEDGER_CAPACITY',
        'reason':'NATIVE_LEDGER_SEGMENT_LIMIT_REACHED',
        'evaluated_at':'2026-12-01T22:50:00+00:00',
        'checked':5,'receipts_appended':0,'blocker_counts':{},
        'native_watch_enabled':True,'native_watch_checked':5,
        'native_watch_appended':0,
        'native_watch_blocker_counts':{'NATIVE_LEDGER_ARCHIVE_SEGMENT_LIMIT':1},
        'decision_authority':'NONE','execution_effect':'NONE',
        'ready_mutation':False,'paper_mutation':False,
        'be_mutation':False,'live_order_change':False,
        'stage_carryover_authorized':False,
    }
    out.update(overrides or {})
    source=app_root/'research/spot_v4_unified_opportunity_v1'
    source.mkdir(parents=True,exist_ok=True)
    diagnostic=dict(out,model='SPOT_V4_STAGE_RECEIPT_CYCLE_DIAGNOSTICS_V1',
                    schema_version='1.0.0')
    diagnostic.update(stored or {})
    path=source/'stage_provenance_cycle_diagnostics.json'
    path.write_text(json.dumps(diagnostic));path.chmod(0o600)
    monkeypatch.setattr(m.subprocess,'run',lambda argv,**kw:SimpleNamespace(
        returncode=returncode,stdout=json.dumps(out),stderr=''))
    return m,app_root


def test_capacity_limit_is_a_hold_not_pass_and_not_corruption(tmp_path,monkeypatch):
    m,root=capacity_fixture(tmp_path,monkeypatch)
    result=m._run_unified_opportunity_stage_receipt_sidecar(root,upstream_status='PASS')
    assert result['status']=='HOLD_NATIVE_LEDGER_CAPACITY'
    assert result['reason']=='NATIVE_LEDGER_ARCHIVE_SEGMENT_LIMIT'
    assert result['returncode']==3
    assert result['decision_authority']=='NONE'
    assert result['execution_effect']=='NONE'
    assert all(result[k] is False for k in
               ('ready_mutation','paper_mutation','be_mutation','live_order_change'))


def test_capacity_hold_requires_matching_durable_diagnostics(tmp_path,monkeypatch):
    m,root=capacity_fixture(tmp_path,monkeypatch,stored={'status':'PASS_RESEARCH_STAGE_RECEIPT_CYCLE'})
    result=m._run_unified_opportunity_stage_receipt_sidecar(root,upstream_status='PASS')
    assert result['status']=='FAIL_CLOSED_STAGE_RESEARCH_ONLY'
    assert result['reason']=='NATIVE_WATCH_CAPACITY_HOLD_UNVERIFIED'


def test_capacity_hold_rejects_missing_capacity_blocker(tmp_path,monkeypatch):
    m,root=capacity_fixture(tmp_path,monkeypatch,overrides={
        'native_watch_blocker_counts':{'SOMETHING_ELSE':1}})
    result=m._run_unified_opportunity_stage_receipt_sidecar(root,upstream_status='PASS')
    assert result['status']=='FAIL_CLOSED_STAGE_RESEARCH_ONLY'


def test_capacity_hold_rejects_authority_mutation(tmp_path,monkeypatch):
    m,root=capacity_fixture(tmp_path,monkeypatch,overrides={'ready_mutation':True})
    result=m._run_unified_opportunity_stage_receipt_sidecar(root,upstream_status='PASS')
    assert result['status']=='FAIL_CLOSED_STAGE_RESEARCH_ONLY'


def test_generic_nonzero_returncode_stays_fail_closed(tmp_path,monkeypatch):
    m,root=capacity_fixture(tmp_path,monkeypatch,returncode=2)
    result=m._run_unified_opportunity_stage_receipt_sidecar(root,upstream_status='PASS')
    assert result['status']=='FAIL_CLOSED_STAGE_RESEARCH_ONLY'
    assert result['reason']=='NATIVE_WATCH_TELEMETRY_MISSING_OR_UNTRUSTED'


def test_native_optin_rejects_false_success_without_durable_diagnostics(tmp_path,monkeypatch):
    monkeypatch.setenv('SPOT_V4_S8_NATIVE_PATTERN_LANE_WATCH_OPT_IN','WATCH_ONLY')
    m,root,calls=fixture(tmp_path,monkeypatch,s8=True)
    from types import SimpleNamespace
    monkeypatch.setattr(m.subprocess,'run',lambda argv,**kw:SimpleNamespace(
        returncode=0,stdout='{}',stderr=''))
    result=m._run_unified_opportunity_stage_receipt_sidecar(root,upstream_status='PASS')
    assert result['status']=='FAIL_CLOSED_STAGE_RESEARCH_ONLY'
    assert result['reason']=='NATIVE_WATCH_TELEMETRY_MISSING_OR_UNTRUSTED'
    assert all(result[k] is False for k in
               ('ready_mutation','paper_mutation','be_mutation','live_order_change'))
