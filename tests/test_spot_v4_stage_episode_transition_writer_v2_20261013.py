"""V2 T1/T2 append-only Stage writer; synthetic fixtures, P1 overlay only."""
from copy import deepcopy
from datetime import datetime,timedelta
import json
import pytest

import screener_v33.spot_v4.stage_episode_transition_writer_v2 as writer
from screener_v33.spot_v4.stage_episode_owner_ledger_v2 import (
    seed_from_verified_v1_owner, V2_LEDGER, _check_v2_chain)
from screener_v33.spot_v4.unified_market_context_v1 import _snapshot_id
from screener_v33.spot_v4.unified_invalidation_research_v1 import _snapshot_id as inv_id
from test_spot_v4_stage_episode_owner_ledger_v2_20261013 import _root
from test_spot_v4_stage_episode_continuity_v2_contract_20261013 import case


@pytest.fixture(autouse=True)
def _mock_approved_release_for_synthetic_seed_and_transition(monkeypatch):
    """Source-only fixture; no operator approval file is created or trusted."""
    monkeypatch.setattr(writer,"_operator_approved",lambda *args:True)



def sf():
    try:
        import test_spot_v4_unified_opportunity_stage_facts_l3_2 as module
        return module
    except ImportError:
        pytest.skip("Must overlay V2 sources onto P1 #1153 source checkout")


def shift(v, delta):
    if isinstance(v,dict):return {k:shift(x,delta) for k,x in v.items()}
    if isinstance(v,list):return [shift(x,delta) for x in v]
    if isinstance(v,str):
        try:
            t=datetime.fromisoformat(v.replace("Z","+00:00"))
            if t.tzinfo is not None:return (t+delta).isoformat()
        except ValueError:pass
    return v


def native(p,first):
    m=sf()
    diff=datetime.fromisoformat(p["current_closed_1h_at"])-m.CURRENT_CLOSE
    n=shift(m.packet(),diff)
    n["symbol"]=p["opportunity"]["symbol"]
    n["market_data_as_of"]=p["market_context"]["market_data_as_of"]
    if first:
        n["timeframes"]["1h"]["pattern_evidence"]["DOUBLE_BOTTOM"]=shift(
            m.pattern("CONFIRMED",confirmed=m.CURRENT_CLOSE,pivot=m.PAST_CLOSE),diff)
    else:
        n["timeframes"]["1h"]["structure"]["last_event"]=shift({
            "event_at":m.CURRENT_CLOSE.isoformat(),
            "pivot_confirmed_at":m.PAST_CLOSE.isoformat(),
            "kind":"BOS","direction":"BULLISH","level":108.0},diff)
    return n


def setup_source(root,p):
    (root/"latest.json").write_text(json.dumps({
        "model":"SPOT_V4_UNIFIED_OPPORTUNITY_V1",
        "opportunities":[p["opportunity"]]}))
    for key,(folder,model) in writer.SOURCE_OWNERS.items():
        d=root.parent/folder;d.mkdir(mode=0o700,exist_ok=True);d.chmod(0o700)
        (d/"latest.json").write_text(json.dumps({"model":model,"contexts":[p[key]]}))
        (d/"latest.json").chmod(0o600)


def args(root,p):
    return dict(owner_state_root=root,opportunity=p["opportunity"],
        market_context=p["market_context"],phase3=p["phase3"],
        generation=p["generation"],native_htf=p["native_htf"],
        source_release_sha=p["source_release_sha"],
        current_closed_1h_at=p["current_closed_1h_at"],
        evaluated_at=p["evaluated_at"])


def third():
    p=case();delta=timedelta(hours=1)
    obs=datetime.fromisoformat(p["market_context"]["observed_at"])+delta
    close=datetime.fromisoformat(p["current_closed_1h_at"])+delta
    oid=p["opportunity"]["opportunity_id"]
    mc=_snapshot_id(oid,obs);inv=inv_id(oid,mc)
    p["market_context"].update(market_context_id=mc,observed_at=obs.isoformat(),
                              market_data_as_of=obs.isoformat())
    p["phase3"].update(market_context_id=mc,invalidation_research_id=inv,
                       market_data_as_of=(obs+timedelta(seconds=1)).isoformat())
    p["phase3"]["source_cutoffs"]={
        "5m_closed_bar_cutoff_at":close.isoformat(),
        "15m_closed_bar_cutoff_at":close.isoformat()}
    p["generation"].update(market_context_id=mc,invalidation_research_id=inv)
    p["current_closed_1h_at"]=close.isoformat()
    p["evaluated_at"]=(datetime.fromisoformat(p["evaluated_at"])+delta).isoformat()
    p["native_htf"]=native(p,False)
    return p


def rows(root):
    return [json.loads(s) for s in (root/V2_LEDGER).read_text().splitlines()]


def setup(tmp_path,monkeypatch):
    root,seed=_root(tmp_path)
    assert seed_from_verified_v1_owner(**seed)["appended"]==1
    monkeypatch.setattr(writer,"_operator_approved",lambda *x:True)
    p=case();p["native_htf"]=native(p,True);setup_source(root,p)
    return root,p


def test_no_root_operator_marker_blocks_even_with_valid_stage_seed(tmp_path,monkeypatch):
    root,seed=_root(tmp_path)
    assert seed_from_verified_v1_owner(**seed)["appended"]==1
    p=case()
    monkeypatch.setattr(writer,"_operator_approved",lambda *args:False)
    result=writer.persist_native_stage_transition_v2(**args(root,p))
    assert result["reason"]=="ROOT_OPERATOR_EXACT_RELEASE_APPROVAL_MISSING"
    assert len(rows(root))==1


def test_persist_two_transitions_and_read_again_no_duplicate(tmp_path,monkeypatch):
    root,p=setup(tmp_path,monkeypatch)
    first=writer.persist_native_stage_transition_v2(**args(root,p))
    assert first["status"]=="PASS_CAUSAL_STAGE_V2_APPEND_WATCH_ONLY",first
    assert first["stage"]=="EARLY_IGNITION"
    assert writer.persist_native_stage_transition_v2(**args(root,p))["appended"]==0
    q=third();setup_source(root,q)
    second=writer.persist_native_stage_transition_v2(**args(root,q))
    assert second["status"]=="PASS_CAUSAL_STAGE_V2_APPEND_WATCH_ONLY",second
    assert second["stage"]=="ACTIVE_MOVER"
    records=rows(root);_check_v2_chain(records)
    assert len(records)==3
    assert [x["stage_state"]["stage"] for x in records]==[
        "PRE_GAINER","EARLY_IGNITION","ACTIVE_MOVER"]
    assert [x["source_close_time"] for x in records]==[
        "2026-10-13T01:00:00+00:00","2026-10-13T02:00:00+00:00",
        "2026-10-13T03:00:00+00:00"]
    assert records[2]["previous_episode_receipt_id"]==records[1]["receipt_id"]
    assert records[2]["previous_v2_receipt_id"]==records[1]["receipt_id"]
    assert writer.persist_native_stage_transition_v2(**args(root,q))["appended"]==0
    assert len(rows(root))==3
    assert all(x["ready_mutation"] is False and x["paper_mutation"] is False
               for x in records)


@pytest.mark.parametrize("mutate,reason",[
    (lambda p:p["generation"]["generation"].update(generation_id="G-OTHER"),
     "CONTINUITY_GENERATION_OR_INVALIDATION_THESIS_CHANGED"),
    (lambda p:p["phase3"]["thesis_invalidation"]["anchor"].update(price=60.0),
     "CONTINUITY_PRIOR_THESIS_ANCHOR_MISSING_OR_WEAKENED"),
    (lambda p:p.update(current_closed_1h_at="2026-10-13T01:00:00+00:00"),
     "DUPLICATE_OR_OLD_CLOSED_1H_NOOP"),
])
def test_wrong_generation_weakened_support_or_old_bar_denied(
        tmp_path,monkeypatch,mutate,reason):
    root,p=setup(tmp_path,monkeypatch)
    mutate(p);setup_source(root,p)
    result=writer.persist_native_stage_transition_v2(**args(root,p))
    assert result["reason"]==reason,result
    assert len(rows(root))==1


def test_changed_sibling_packet_denied_without_rewriting_v1(tmp_path,monkeypatch):
    root,p=setup(tmp_path,monkeypatch)
    v1=(root/"stage_provenance_receipts.jsonl").read_bytes()
    d=root.parent/writer.SOURCE_OWNERS["phase3"][0]/"latest.json"
    r=json.loads(d.read_text());r["contexts"][0]["market_context_id"]="FORGED"
    d.write_text(json.dumps(r))
    result=writer.persist_native_stage_transition_v2(**args(root,p))
    assert result["reason"]=="CURRENT_PHASE3_OWNER_SNAPSHOT_MISMATCH"
    assert len(rows(root))==1
    assert (root/"stage_provenance_receipts.jsonl").read_bytes()==v1


def test_corrupted_v2_ledger_fails_closed(tmp_path,monkeypatch):
    root,p=setup(tmp_path,monkeypatch)
    v=root/V2_LEDGER;r=rows(root)[0];r["stage_state"]["stage"]="FORGED"
    v.write_text(json.dumps(r)+"\n")
    with pytest.raises(ValueError):
        writer.persist_native_stage_transition_v2(**args(root,p))



def _retry_worker(params, queue):
    try:
        queue.put(writer.persist_native_stage_transition_v2(**params)["status"])
    except BaseException as exc:
        queue.put("ERR_"+type(exc).__name__)


def _reader_worker(root,queue):
    try:
        from screener_v33.spot_v4.stage_episode_owner_ledger_v2 import (
            _locked_dir,_read_ledger,_check_v2_chain,V2_LEDGER)
        with _locked_dir(root) as fd:
            entries=_read_ledger(fd,V2_LEDGER,required=True)
            _check_v2_chain(entries)
            queue.put((len(entries),[r["stage_state"]["stage"] for r in entries]))
    except BaseException as exc:
        queue.put(("ERR",type(exc).__name__))


def _spawn_and_collect(ctx,target,args):
    q=ctx.Queue()
    proc=ctx.Process(target=target,args=(*args,q))
    proc.start();proc.join(timeout=10)
    if proc.is_alive():
        proc.terminate();proc.join(timeout=2)
        pytest.fail("owner child stuck")
    assert proc.exitcode==0
    return q.get(timeout=2)


def test_restarted_new_process_reads_all_three_stage_receipts(tmp_path,monkeypatch):
    import multiprocessing
    root,p=setup(tmp_path,monkeypatch)
    v1=(root/"stage_provenance_receipts.jsonl").read_bytes()
    assert writer.persist_native_stage_transition_v2(**args(root,p))["appended"]==1
    q=third();setup_source(root,q)
    assert writer.persist_native_stage_transition_v2(**args(root,q))["appended"]==1
    ctx=multiprocessing.get_context("fork")
    seen=_spawn_and_collect(ctx,_reader_worker,(root,))
    assert seen==(3,["PRE_GAINER","EARLY_IGNITION","ACTIVE_MOVER"])
    assert (root/"stage_provenance_receipts.jsonl").read_bytes()==v1
    assert not (root/"ready_registry.json").exists()


def test_crash_after_append_before_ack_retried_by_new_process_is_noop(
        tmp_path,monkeypatch):
    import multiprocessing
    root,p=setup(tmp_path,monkeypatch)
    params=args(root,p)
    assert writer.persist_native_stage_transition_v2(**params)["appended"]==1
    # Simulate losing the original successful response, then process restarts.
    ctx=multiprocessing.get_context("fork")
    status=_spawn_and_collect(ctx,_retry_worker,(params,))
    assert status=="WAIT_STAGE_V2_TRANSITION"
    assert len(rows(root))==2
    _check_v2_chain(rows(root))


def test_two_processes_racing_on_same_closed_bar_append_once(tmp_path,monkeypatch):
    import multiprocessing
    root,p=setup(tmp_path,monkeypatch)
    params=args(root,p)
    ctx=multiprocessing.get_context("fork")
    q=ctx.Queue()
    a=ctx.Process(target=_retry_worker,args=(params,q))
    b=ctx.Process(target=_retry_worker,args=(params,q))
    a.start();b.start()
    for proc in (a,b):
        proc.join(timeout=10)
        if proc.is_alive():
            proc.terminate();proc.join(timeout=2)
            pytest.fail("concurrent Stage append deadlock")
        assert proc.exitcode==0
    assert {q.get(timeout=2),q.get(timeout=2)}=={
        "PASS_CAUSAL_STAGE_V2_APPEND_WATCH_ONLY",
        "WAIT_STAGE_V2_TRANSITION"}
    assert len(rows(root))==2
    _check_v2_chain(rows(root))


def test_rehashed_but_invalid_episode_parent_not_accepted(tmp_path,monkeypatch):
    from screener_v33.spot_v4.stage_episode_continuity_v2 import _digest
    root,p=setup(tmp_path,monkeypatch)
    assert writer.persist_native_stage_transition_v2(**args(root,p))["appended"]==1
    records=rows(root)
    records[1]["previous_episode_receipt_id"]="0"*64
    records[1]["receipt_id"]=_digest({
        k:v for k,v in records[1].items() if k!="receipt_id"})
    (root/V2_LEDGER).write_text(
        "".join(json.dumps(row)+"\n" for row in records))
    with pytest.raises(ValueError,match="INVALID_V2_EPISODE_CAUSAL_LINK"):
        writer.persist_native_stage_transition_v2(**args(root,p))



def test_truncated_crash_tail_blocks_append_without_silent_repair(
        tmp_path,monkeypatch):
    root,p=setup(tmp_path,monkeypatch)
    assert writer.persist_native_stage_transition_v2(**args(root,p))["appended"]==1
    v1=(root/"stage_provenance_receipts.jsonl").read_bytes()
    with (root/V2_LEDGER).open("ab") as out:
        out.write(b'{"partial":"torn')
    broken=(root/V2_LEDGER).read_bytes()
    with pytest.raises(ValueError,match="TRUNCATED_OWNER_LEDGER"):
        writer.persist_native_stage_transition_v2(**args(root,p))
    assert (root/V2_LEDGER).read_bytes()==broken
    assert (root/"stage_provenance_receipts.jsonl").read_bytes()==v1
