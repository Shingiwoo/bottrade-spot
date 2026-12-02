"""Real existing Opportunity runner writer, temporary state only."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import SimpleNamespace
from copy import deepcopy
from datetime import timedelta
import json
import os

import pytest

from test_spot_v4_l3_stage_provenance_owner_receipt_v1 import fixture,NOW,_next_hour_confirmed_snapshot
ROOT=Path(__file__).resolve().parents[1]


def runner():
    target=ROOT/"scripts/spot_v4_unified_opportunity_v1.py"
    spec=spec_from_file_location("stage_existing_runner_test",target)
    module=module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def prepare(tmp_path,monkeypatch):
    op,ctx,p3,g,native=fixture()
    research=tmp_path/"research"
    places={
        "spot_v4_unified_opportunity_v1":{
            "model":"SPOT_V4_UNIFIED_OPPORTUNITY_V1",
            "opportunities":[op],
        },
        "spot_v4_unified_market_context_v1":{
            "model":"SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
            "contexts":[ctx],
        },
        "spot_v4_unified_invalidation_research_v1":{
            "model":"SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1",
            "contexts":[p3],
        },
        "spot_v4_unified_generation_requalification_v1":{
            "model":"SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1",
            "evaluated_at":g["evaluated_at"],
            "contexts":[g],
        },
    }
    for name,data in places.items():
        target=research/name
        target.mkdir(parents=True)
        (target/"latest.json").write_text(json.dumps(data)+"\n")
    import screener_v33.client as clientmod
    import screener_v33.spot_v4.native_htf_structure_v1 as native_mod
    monkeypatch.setattr(clientmod,"BinancePublicClient",lambda:object())
    monkeypatch.setattr(native_mod,"build_native_htf_structure",
                        lambda *,client,symbol,as_of:deepcopy(native))
    return SimpleNamespace(state_root=research/"spot_v4_unified_opportunity_v1")


def test_first_write_then_retry_is_durable_idempotent(tmp_path,monkeypatch,capsys):
    m=runner();args=prepare(tmp_path,monkeypatch)
    p=args.state_root/"stage_provenance_receipts.jsonl"
    assert m._record_stage_receipts(args,_test_evaluated_at=NOW+timedelta(seconds=10))==0
    out=json.loads(capsys.readouterr().out)
    assert out["receipts_appended"]==1,out
    first=p.read_bytes()
    receipt=json.loads(first)
    assert receipt["stage"]=="PRE_GAINER"
    assert receipt["previous_stage"]=="UNAVAILABLE"
    assert receipt["stage_carryover_authorized"] is False
    assert m._record_stage_receipts(args,_test_evaluated_at=NOW+timedelta(seconds=10))==0
    out=json.loads(capsys.readouterr().out)
    assert out["receipts_appended"]==0
    assert p.read_bytes()==first


def test_existing_writer_advances_signed_same_episode_across_new_context(tmp_path,monkeypatch,capsys):
    import screener_v33.spot_v4.native_htf_structure_v1 as native_mod

    m=runner();args=prepare(tmp_path,monkeypatch)
    ledger=args.state_root/"stage_provenance_receipts.jsonl"
    assert m._record_stage_receipts(args,_test_evaluated_at=NOW+timedelta(seconds=10))==0
    assert json.loads(capsys.readouterr().out)["receipts_appended"]==1
    first=json.loads(ledger.read_text().splitlines()[0])
    state,asof=_next_hour_confirmed_snapshot()
    new_snapshot={
        "spot_v4_unified_opportunity_v1":("opportunities",state[0]),
        "spot_v4_unified_market_context_v1":("contexts",state[1]),
        "spot_v4_unified_invalidation_research_v1":("contexts",state[2]),
        "spot_v4_unified_generation_requalification_v1":("contexts",state[3]),
    }
    for name,(key,data) in new_snapshot.items():
        path=args.state_root.parent/name/"latest.json"
        old=json.loads(path.read_text())
        old[key]=[data]
        if name=="spot_v4_unified_generation_requalification_v1":
            old["evaluated_at"]=state[3]["evaluated_at"]
        path.write_text(json.dumps(old))
    monkeypatch.setattr(native_mod,"build_native_htf_structure",
                        lambda *,client,symbol,as_of:deepcopy(state[4]))
    assert m._record_stage_receipts(args,_test_evaluated_at=asof+timedelta(seconds=10))==0
    second_cycle=json.loads(capsys.readouterr().out)
    assert second_cycle["receipts_appended"]==1,second_cycle
    assert second_cycle["context_snapshot_rollovers_verified"]==1
    rows=[json.loads(s) for s in ledger.read_text().splitlines()]
    assert len(rows)==2
    assert rows[0]["receipt_id"]==first["receipt_id"]
    assert rows[1]["previous_receipt_id"]==first["receipt_id"]
    assert rows[1]["previous_market_context_id"]==first["market_context_id"]
    assert rows[1]["stage"]=="EARLY_IGNITION"
    assert rows[1]["stage_carryover_authorized"] is True
    assert rows[1]["ready_mutation"] is False
    assert rows[1]["paper_mutation"] is False
    assert rows[1]["live_order_change"] is False
    # Existing owner idempotence and chronology reject replay of same 1h bar.
    assert m._record_stage_receipts(args,_test_evaluated_at=asof+timedelta(seconds=11))==0
    assert json.loads(capsys.readouterr().out)["receipts_appended"]==0
    assert len(ledger.read_text().splitlines())==2


def test_broken_support_mints_no_receipt(tmp_path,monkeypatch,capsys):
    m=runner();args=prepare(tmp_path,monkeypatch)
    p=args.state_root/"stage_provenance_receipts.jsonl"
    phase=args.state_root.parent/"spot_v4_unified_invalidation_research_v1"/"latest.json"
    data=json.loads(phase.read_text())
    data["contexts"][0]["thesis_invalidation"]["anchor"]["price"]=117
    phase.write_text(json.dumps(data))
    assert m._record_stage_receipts(args,_test_evaluated_at=NOW+timedelta(seconds=10))==0
    out=json.loads(capsys.readouterr().out)
    assert out["receipts_appended"]==0
    assert not p.exists()


def test_untrusted_previous_file_refused_without_overwrite(tmp_path,monkeypatch,capsys):
    m=runner();args=prepare(tmp_path,monkeypatch)
    p=args.state_root/"stage_provenance_receipts.jsonl"
    p.write_text('{"status":"INVALID"}\n')
    old=p.read_bytes()
    assert m._record_stage_receipts(args,_test_evaluated_at=NOW+timedelta(seconds=10))==2
    out=json.loads(capsys.readouterr().out)
    assert out["status"]=="WAIT_SOURCE_PROVENANCE"
    assert p.read_bytes()==old


def test_io_failure_rolls_back_without_forged_provenance(tmp_path,monkeypatch,capsys):
    m=runner();args=prepare(tmp_path,monkeypatch)
    real_open=os.open
    def fail_ledger_write(path,flags,*a,**kw):
        if str(path).endswith("stage_provenance_receipts.jsonl") and flags & os.O_WRONLY:
            raise OSError("INJECTED_DISK_WRITE_FAILURE")
        return real_open(path,flags,*a,**kw)
    monkeypatch.setattr(m.os,"open",fail_ledger_write)
    assert m._record_stage_receipts(args,_test_evaluated_at=NOW+timedelta(seconds=10))==2
    assert not (args.state_root/"stage_provenance_receipts.jsonl").exists()


def test_no_owner_context_snapshots_means_no_stage_file(tmp_path,monkeypatch,capsys):
    m=runner();args=prepare(tmp_path,monkeypatch)
    ctx=args.state_root.parent/"spot_v4_unified_market_context_v1"/"latest.json"
    ctx.unlink()
    assert m._record_stage_receipts(args,_test_evaluated_at=NOW+timedelta(seconds=10))==0
    assert not (args.state_root/"stage_provenance_receipts.jsonl").exists()


def test_source_only_hook_does_not_gate_canonical_ready():
    text=(ROOT/"scripts/spot_v4_strategy_matrix_shadow_v1.py").read_text()
    hook=text.index("stage_receipt_sidecar = _run_unified_opportunity_stage_receipt_sidecar(")
    ready=text.index("entry_policy_sidecar = _run_final_entry_policy_sidecar(",hook)
    assert hook<ready
    assert "upstream_status=str(generation_sidecar.get" in text[hook:ready]
    assert "upstream_status=str(stage_receipt_sidecar.get" not in text[hook:ready]

def test_symlink_lock_fail_closed_without_touching_target(tmp_path,monkeypatch,capsys):
    m=runner();args=prepare(tmp_path,monkeypatch)
    untouched=tmp_path/"unrelated.txt"
    untouched.write_text("SENTINEL_DO_NOT_TOUCH")
    lock=args.state_root/".stage_provenance.lock"
    lock.symlink_to(untouched)
    assert m._record_stage_receipts(
        args,_test_evaluated_at=NOW+timedelta(seconds=10)
    )==2
    assert untouched.read_text()=="SENTINEL_DO_NOT_TOUCH"
    assert not (args.state_root/"stage_provenance_receipts.jsonl").exists()


def test_symlink_state_owner_root_fail_closed(tmp_path,monkeypatch,capsys):
    m=runner();args=prepare(tmp_path,monkeypatch)
    real=args.state_root
    alternate=tmp_path/"owned_real"
    real.rename(alternate)
    real.symlink_to(alternate,target_is_directory=True)
    assert m._record_stage_receipts(
        args,_test_evaluated_at=NOW+timedelta(seconds=10)
    )==2
    assert not (alternate/"stage_provenance_receipts.jsonl").exists()


def test_native_pattern_lane_watch_same_owner_opt_in_idempotent(tmp_path,monkeypatch,capsys):
    """Optional native WATCH is captured on same Stage owner market fetch/lock."""
    import hashlib
    import screener_v33.spot_v4.native_pattern_lane_watch_source_v1 as watch_mod
    import screener_v33.spot_v4.native_htf_structure_v1 as native_mod

    m=runner();args=prepare(tmp_path,monkeypatch)
    args.emit_native_lane_watch=True
    calls=[]
    native_calls=[]
    def fake_fast(**kw):
        native_calls.append(kw['symbol'])
        return {'status':'WAIT_FAST_15M_CAUSAL_SOURCE'}
    monkeypatch.setattr(native_mod,'build_fast_15m_pattern_evidence_v1',fake_fast)
    def fake_watch(**kw):
        calls.append(kw['opportunity']['opportunity_id'])
        payload={'model':'SPOT_V4_NATIVE_PATTERN_LANE_WATCH_SOURCE_V1',
                 'status':'PASS_NATIVE_PATTERN_LANE_WATCH_ONLY',
                 'opportunity_id':kw['opportunity']['opportunity_id'],
                 'market_context_id':kw['market_context']['market_context_id'],
                 'episode_index':kw['opportunity']['episode_index'],
                 'lanes':{'FAST':{},'MEDIUM':{},'SWING':{}},
                 'decision_authority':'NONE','ready_mutation':False,
                 'paper_mutation':False,'be_mutation':False,'live_order_change':False}
        payload['receipt_id']=hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
        return payload
    monkeypatch.setattr(watch_mod,'build_native_pattern_lane_watch_source_v1',fake_watch)
    assert m._record_stage_receipts(args,_test_evaluated_at=NOW+timedelta(seconds=10))==0
    first=json.loads(capsys.readouterr().out)
    assert first['native_watch_enabled'] is True
    assert first['native_watch_appended']==1
    persisted=json.loads((args.state_root/'stage_provenance_cycle_diagnostics.json').read_text())
    assert persisted['native_watch_enabled'] is True
    assert persisted['native_watch_checked']==1
    assert persisted['native_watch_appended']==1
    assert persisted['native_watch_blocker_counts']=={}
    assert calls==[fixture()[0]['opportunity_id']]
    assert native_calls==[] # inactive generation cannot trigger 15m request
    ledger=args.state_root/'native_pattern_lane_watch_receipts.jsonl'
    bytes_before=ledger.read_bytes()
    assert m._record_stage_receipts(args,_test_evaluated_at=NOW+timedelta(seconds=10))==0
    second=json.loads(capsys.readouterr().out)
    assert second['native_watch_appended']==0
    assert ledger.read_bytes()==bytes_before
    assert second['ready_mutation'] is False


def test_no_native_output_without_explicit_opt_in(tmp_path,monkeypatch,capsys):
    m=runner();args=prepare(tmp_path,monkeypatch)
    assert not hasattr(args,'emit_native_lane_watch')
    assert m._record_stage_receipts(args,_test_evaluated_at=NOW+timedelta(seconds=10))==0
    cycle=json.loads(capsys.readouterr().out)
    assert cycle['native_watch_enabled'] is False
    assert cycle['native_watch_appended']==0
    persisted=json.loads((args.state_root/'stage_provenance_cycle_diagnostics.json').read_text())
    assert 'native_watch_enabled' not in persisted
    assert 'native_watch_checked' not in persisted
    assert 'native_watch_appended' not in persisted
    assert not (args.state_root/'native_pattern_lane_watch_receipts.jsonl').exists()


def test_original_owner_writes_real_native_14_pattern_three_lane_packet_only_on_opt_in(tmp_path,monkeypatch,capsys):
    """Real native geometry detectors with synthetic closed bars, no HTTP."""
    import hashlib
    import screener_v33.client as clientmod
    import screener_v33.spot_v4.native_htf_structure_v1 as native_mod
    from test_spot_v4_native_htf_structure_v1 import HTFClient
    actual_native=native_mod.build_native_htf_structure
    m=runner();args=prepare(tmp_path,monkeypatch)
    args.emit_native_lane_watch=True
    genfile=args.state_root.parent/'spot_v4_unified_generation_requalification_v1/latest.json'
    doc=json.loads(genfile.read_text())
    doc['contexts'][0]['generation_alive']=True
    doc['contexts'][0]['generation']={'status':'ACTIVE_RESEARCH','generation_id':'UG-current-confirmed'}
    genfile.write_text(json.dumps(doc))
    monkeypatch.setattr(clientmod,'BinancePublicClient',HTFClient)
    monkeypatch.setattr(native_mod,'build_native_htf_structure',actual_native)
    monkeypatch.setattr(native_mod,'build_fast_15m_pattern_evidence_v1',
                        lambda **kw: {'status':'WAIT_FAST_15M_SOURCE'})
    assert m._record_stage_receipts(args,_test_evaluated_at=NOW+timedelta(seconds=10))==0
    first=json.loads(capsys.readouterr().out)
    assert first['native_watch_appended']==1,first
    receipts=(args.state_root/'native_pattern_lane_watch_receipts.jsonl').read_text().splitlines()
    assert len(receipts)==1
    source=json.loads(receipts[0])
    assert source['status']=='PASS_NATIVE_PATTERN_LANE_WATCH_ONLY'
    assert set(source['pattern_timeframes'])=={'1h','4h','1d'}
    assert all(len(v['patterns'])==14 for v in source['pattern_timeframes'].values())
    assert set(source['lanes'])=={'FAST','MEDIUM','SWING'}
    assert source['lanes']['FAST']['status']=='PARTIAL'
    assert source['canonical_ready_authorized'] is False
    assert source['paper_mutation'] is False
    assert source['live_order_change'] is False
    signed=source.pop('receipt_id')
    assert hashlib.sha256(json.dumps(source,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()==signed
    assert m._record_stage_receipts(args,_test_evaluated_at=NOW+timedelta(seconds=10))==0
    assert json.loads(capsys.readouterr().out)['native_watch_appended']==0
    assert len((args.state_root/'native_pattern_lane_watch_receipts.jsonl').read_text().splitlines())==1

def test_native_diagnostics_gate_keeps_real_zero_and_rejects_fake_counts(tmp_path):
    m=runner()
    root=tmp_path/'stage_owner'
    root.mkdir()
    observed={
        'status':'PASS_RESEARCH_STAGE_RECEIPT_CYCLE',
        'evaluated_at':NOW.isoformat(),
        'checked':5,'receipts_appended':0,
        'native_watch_enabled':True,'native_watch_checked':5,
        'native_watch_appended':0,
        'native_watch_blocker_counts':{'CURRENT_GENERATION_MISSING':5},
    }
    result=m._publish_stage_cycle_diagnostics(root,observed)
    assert result['native_watch_enabled'] is True
    assert result['native_watch_checked']==5
    assert result['native_watch_appended']==0
    stored=json.loads((root/'stage_provenance_cycle_diagnostics.json').read_text())
    assert stored['native_watch_blocker_counts']=={'CURRENT_GENERATION_MISSING':5}
    for bad in (dict(native_watch_checked=6),dict(native_watch_appended=6),
                dict(native_watch_checked=True),
                dict(native_watch_blocker_counts={'BAD':-1}),
                dict(native_watch_blocker_counts={'BAD':1.4}),
                dict(native_watch_segment_count=-1),
                dict(native_watch_segment_count=True)):
        variant=dict(observed,**bad)
        with pytest.raises(ValueError,match='NATIVE_WATCH_DIAGNOSTIC'):
            m._publish_stage_cycle_diagnostics(root,variant)
    assert json.loads((root/'stage_provenance_cycle_diagnostics.json').read_text())==stored


def test_full_native_archive_reports_capacity_not_corruption(tmp_path,monkeypatch,capsys):
    """A 64/64 archive is a capacity fact; it must never read as corruption."""
    import hashlib
    import screener_v33.spot_v4.native_pattern_lane_watch_source_v1 as watch_mod
    import screener_v33.spot_v4.native_watch_ledger_rotation_v1 as ledger_mod

    m=runner();args=prepare(tmp_path,monkeypatch)
    args.emit_native_lane_watch=True
    def fake_watch(**kw):
        payload={'model':'SPOT_V4_NATIVE_PATTERN_LANE_WATCH_SOURCE_V1',
                 'status':'PASS_NATIVE_PATTERN_LANE_WATCH_ONLY',
                 'opportunity_id':kw['opportunity']['opportunity_id'],
                 'market_context_id':kw['market_context']['market_context_id'],
                 'episode_index':kw['opportunity']['episode_index'],
                 'lanes':{'FAST':{},'MEDIUM':{},'SWING':{}},
                 'decision_authority':'NONE','ready_mutation':False,
                 'paper_mutation':False,'be_mutation':False,'live_order_change':False}
        payload['receipt_id']=hashlib.sha256(json.dumps(
            payload,sort_keys=True,separators=(',',':'),allow_nan=False
        ).encode()).hexdigest()
        return payload
    monkeypatch.setattr(watch_mod,'build_native_pattern_lane_watch_source_v1',fake_watch)

    def full_archive(root,row):
        raise ValueError('NATIVE_LEDGER_ARCHIVE_SEGMENT_LIMIT')
    monkeypatch.setattr(ledger_mod,'append_native_receipt',full_archive)

    # Distinct exit code: Stage owner succeeded, but capacity held the lane.
    assert m._record_stage_receipts(args,_test_evaluated_at=NOW+timedelta(seconds=10))==3
    cycle=json.loads(capsys.readouterr().out)
    assert cycle['status']=='HOLD_NATIVE_LEDGER_CAPACITY'
    assert cycle['reason']=='NATIVE_LEDGER_SEGMENT_LIMIT_REACHED'
    assert cycle['native_watch_appended']==0
    assert cycle['native_watch_blocker_counts']=={'NATIVE_LEDGER_ARCHIVE_SEGMENT_LIMIT':1}
    assert cycle['decision_authority']=='NONE'
    assert cycle['ready_mutation'] is False
    persisted=json.loads((args.state_root/'stage_provenance_cycle_diagnostics.json').read_text())
    assert persisted['status']=='HOLD_NATIVE_LEDGER_CAPACITY'
    assert persisted['reason']=='NATIVE_LEDGER_SEGMENT_LIMIT_REACHED'
    assert persisted['native_watch_blocker_counts']=={'NATIVE_LEDGER_ARCHIVE_SEGMENT_LIMIT':1}
    assert persisted['schema_version']=='1.0.0'
    # §12.3: real counters, not hardcoded zeros.
    assert cycle['checked']==1
    assert cycle['native_watch_segment_count']==0
    assert persisted['checked']==1
    assert persisted['native_watch_segment_count']==0
    # Nothing was fabricated on disk.
    assert not (args.state_root/'native_pattern_lane_watch_receipts.jsonl').exists()


def test_native_cycle_does_not_reload_history_or_read_sealed_segments(
        tmp_path,monkeypatch,capsys):
    """R1: a 64-segment replica must never be re-verified by the cycle."""
    import hashlib
    import screener_v33.spot_v4.native_pattern_lane_watch_source_v1 as watch_mod
    import screener_v33.spot_v4.native_watch_ledger_rotation_v1 as ledger_mod

    m=runner();args=prepare(tmp_path,monkeypatch)
    args.emit_native_lane_watch=True
    root=args.state_root
    root.mkdir(parents=True,exist_ok=True)
    monkeypatch.setattr(ledger_mod,'MAX_BYTES',2000)
    def fake_watch(**kw):
        payload={'model':'SPOT_V4_NATIVE_PATTERN_LANE_WATCH_SOURCE_V1',
                 'status':'PASS_NATIVE_PATTERN_LANE_WATCH_ONLY',
                 'opportunity_id':kw['opportunity']['opportunity_id'],
                 'market_context_id':kw['market_context']['market_context_id'],
                 'episode_index':kw['opportunity']['episode_index'],
                 'lanes':{'FAST':{},'MEDIUM':{},'SWING':{}},
                 'decision_authority':'NONE','ready_mutation':False,
                 'paper_mutation':False,'be_mutation':False,'live_order_change':False}
        payload['receipt_id']=hashlib.sha256(json.dumps(
            payload,sort_keys=True,separators=(',',':'),allow_nan=False
        ).encode()).hexdigest()
        return payload
    monkeypatch.setattr(watch_mod,
                        'build_native_pattern_lane_watch_source_v1',fake_watch)

    def signed(i):
        payload={'model':'SPOT_V4_NATIVE_PATTERN_LANE_WATCH_SOURCE_V1',
                 'symbol':f'S{i:03d}USDT',
                 'market_data_as_of':f'2026-01-01T00:{i//60:02d}:{i%60:02d}+00:00',
                 'padding':'x'*600,'lanes':{}}
        payload['receipt_id']=hashlib.sha256(json.dumps(
            payload,sort_keys=True,separators=(',',':'),allow_nan=False
        ).encode()).hexdigest()
        return payload

    i=0
    while len(ledger_mod._segments(root))<64:
        assert ledger_mod.append_native_receipt(root,signed(i)) is True
        i+=1
    assert len(ledger_mod._segments(root))==64
    # Headroom in the bounded active segment: capacity is A1/A1b territory,
    # this test proves the cycle does not re-read the sealed history.
    monkeypatch.setattr(ledger_mod,'MAX_BYTES',4000)
    assert (root/ledger_mod.ACTIVE).stat().st_size<ledger_mod.MAX_BYTES
    sealed={path.name for path in ledger_mod._segments(root)}
    reads=[]
    real_rows=ledger_mod._iter_record_rows
    def spy_rows(path):
        reads.append(path.name)
        return real_rows(path)
    monkeypatch.setattr(ledger_mod,'_iter_record_rows',spy_rows)
    real_read=ledger_mod._read_records
    def spy_read(path,seen):
        reads.append(path.name)
        return real_read(path,seen)
    monkeypatch.setattr(ledger_mod,'_read_records',spy_read)
    real_verify=ledger_mod._verify_segment
    def spy_verify(path):
        reads.append(path.name)
        return real_verify(path)
    monkeypatch.setattr(ledger_mod,'_verify_segment',spy_verify)
    def forbidden_reload(*_a,**_k):
        raise AssertionError('load_receipt_ids must not run per cycle')
    monkeypatch.setattr(ledger_mod,'load_receipt_ids',forbidden_reload)

    assert m._record_stage_receipts(
        args,_test_evaluated_at=NOW+timedelta(seconds=10))==0
    cycle=json.loads(capsys.readouterr().out)
    assert cycle['native_watch_appended']==1,json.dumps(cycle,sort_keys=True)
    # The appended row is the cycle's own receipt, not a fabricated duplicate.
    assert cycle['checked']==1
    assert not (sealed & set(reads)),sorted(sealed & set(reads))
    assert cycle['native_watch_segment_count']==64
    assert cycle['ready_mutation'] is False


def test_capacity_hold_reports_checked_and_segment_count(tmp_path,monkeypatch,capsys):
    """§12.3: both the loop path and the generic fallback fill real counters."""
    import hashlib
    import screener_v33.spot_v4.native_pattern_lane_watch_source_v1 as watch_mod
    import screener_v33.spot_v4.native_watch_ledger_rotation_v1 as ledger_mod

    def fake_watch(**kw):
        payload={'model':'SPOT_V4_NATIVE_PATTERN_LANE_WATCH_SOURCE_V1',
                 'status':'PASS_NATIVE_PATTERN_LANE_WATCH_ONLY',
                 'opportunity_id':kw['opportunity']['opportunity_id'],
                 'market_context_id':kw['market_context']['market_context_id'],
                 'episode_index':kw['opportunity']['episode_index'],
                 'lanes':{'FAST':{},'MEDIUM':{},'SWING':{}},
                 'decision_authority':'NONE','ready_mutation':False,
                 'paper_mutation':False,'be_mutation':False,'live_order_change':False}
        payload['receipt_id']=hashlib.sha256(json.dumps(
            payload,sort_keys=True,separators=(',',':'),allow_nan=False
        ).encode()).hexdigest()
        return payload

    def prepare_root(base):
        m=runner();args=prepare(base,monkeypatch)
        args.emit_native_lane_watch=True
        root=args.state_root
        root.mkdir(parents=True,exist_ok=True)
        for n in range(1,65):
            (root/f'{ledger_mod.PREFIX}{n:06d}{ledger_mod.SUFFIX}').write_bytes(b'')
        monkeypatch.setattr(watch_mod,
                            'build_native_pattern_lane_watch_source_v1',fake_watch)
        return m,args

    def limit(error):
        def raise_limit(root,row):
            raise error('NATIVE_LEDGER_ARCHIVE_SEGMENT_LIMIT')
        return raise_limit

    # Loop path: the limit is caught where the append happens.
    m,args=prepare_root(tmp_path/'loop')
    monkeypatch.setattr(ledger_mod,'append_native_receipt',limit(ValueError))
    assert m._record_stage_receipts(
        args,_test_evaluated_at=NOW+timedelta(seconds=10))==3
    cycle=json.loads(capsys.readouterr().out)
    assert cycle['status']=='HOLD_NATIVE_LEDGER_CAPACITY'
    assert cycle['checked']==1
    assert cycle['native_watch_checked']==1
    assert cycle['native_watch_segment_count']==64
    persisted=json.loads((args.state_root/'stage_provenance_cycle_diagnostics.json').read_text())
    assert persisted['checked']==1
    assert persisted['native_watch_segment_count']==64
    assert persisted['native_watch_blocker_counts']=={'NATIVE_LEDGER_ARCHIVE_SEGMENT_LIMIT':1}

    # Fallback path: the same capacity fact escapes as an OSError.
    m,args=prepare_root(tmp_path/'fallback')
    monkeypatch.setattr(ledger_mod,'append_native_receipt',limit(OSError))
    assert m._record_stage_receipts(
        args,_test_evaluated_at=NOW+timedelta(seconds=10))==3
    fallback=json.loads(capsys.readouterr().out)
    assert fallback['status']=='HOLD_NATIVE_LEDGER_CAPACITY'
    assert fallback['reason']=='NATIVE_LEDGER_SEGMENT_LIMIT_REACHED'
    assert fallback['checked']==1
    assert fallback['native_watch_checked']==1
    assert fallback['native_watch_appended']==0
    assert fallback['native_watch_segment_count']==64
    assert fallback['native_watch_blocker_counts']=={'NATIVE_LEDGER_ARCHIVE_SEGMENT_LIMIT':1}
    stored=json.loads((args.state_root/'stage_provenance_cycle_diagnostics.json').read_text())
    assert stored['status']==fallback['status']
    assert stored['checked']==1
    assert stored['native_watch_segment_count']==64
    assert stored['decision_authority']=='NONE'
