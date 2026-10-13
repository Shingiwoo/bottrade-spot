"""V2 append-only owner adapter: real temporary files only, no live BS runner."""
from __future__ import annotations
from copy import deepcopy
import json
import os
from pathlib import Path
import pytest

from screener_v33.spot_v4.stage_episode_continuity_v2 import _digest
from screener_v33.spot_v4.stage_episode_owner_ledger_v2 import (
    V1_LEDGER, V2_LEDGER, OWNER_LOCK, MAX_FILE_BYTES,
    _read_ledger, _check_v2_chain, _open_owner_directory,
    seed_from_verified_v1_owner,
)
from test_spot_v4_stage_episode_continuity_v2_contract_20261013 import seed_case

FIRST="2026-10-13T00:30:00+00:00"

@pytest.fixture(autouse=True)
def _synthetic_root_release_approval(monkeypatch):
    """Existing source fixtures emulate APPROVED; production never does."""
    import screener_v33.spot_v4.stage_episode_transition_writer_v2 as writer
    monkeypatch.setattr(writer, "_operator_approved", lambda *args: True)


def test_v2_seed_rejects_missing_root_marker_before_ledger_open(tmp_path,monkeypatch):
    import screener_v33.spot_v4.stage_episode_transition_writer_v2 as writer
    root,kwargs=_root(tmp_path)
    original=(root/V1_LEDGER).read_bytes()
    monkeypatch.setattr(writer,"_operator_approved",lambda *args:False)
    result=seed_from_verified_v1_owner(**kwargs)
    assert result["reason"]=="ROOT_OPERATOR_EXACT_RELEASE_APPROVAL_MISSING"
    assert result["appended"]==0 and not (root/V2_LEDGER).exists()
    assert (root/V1_LEDGER).read_bytes()==original


def test_v2_seed_rejects_wrong_release_or_unapproved_v1_time(tmp_path,monkeypatch):
    import screener_v33.spot_v4.stage_episode_transition_writer_v2 as writer
    root,kwargs=_root(tmp_path)
    def permitted(root_arg,sha,stamp):
        return sha==kwargs["source_release_sha"] and stamp!=_original_v1_time
    v1=json.loads((root/V1_LEDGER).read_text())
    _original_v1_time=v1["evaluated_at"]
    monkeypatch.setattr(writer,"_operator_approved",permitted)
    result=seed_from_verified_v1_owner(**kwargs)
    assert result["reason"]=="ROOT_OPERATOR_APPROVAL_INVALID_FOR_V1_RECEIPT"
    assert not (root/V2_LEDGER).exists()
    assert (root/V1_LEDGER).read_bytes()


def test_v2_seed_root_approval_revoked_before_fsync(tmp_path,monkeypatch):
    import screener_v33.spot_v4.stage_episode_transition_writer_v2 as writer
    root,kwargs=_root(tmp_path)
    count=[0]
    def may_append(*args):
        count[0]+=1
        return count[0]<3
    monkeypatch.setattr(writer,"_operator_approved",may_append)
    result=seed_from_verified_v1_owner(**kwargs)
    assert result["reason"]=="ROOT_OPERATOR_APPROVAL_REVOKED_BEFORE_SEED_APPEND"
    assert result["appended"]==0
    assert not (root/V2_LEDGER).exists()




def _root(tmp_path):
    root=tmp_path/"research"/"spot_v4_unified_opportunity_v1"
    root.mkdir(parents=True,mode=0o700)
    root.chmod(0o700)
    p,args=seed_case()
    row={
        "opportunity_id":args["source_receipt_v1"]["opportunity_id"],
        "symbol":args["source_receipt_v1"]["symbol"],
        "episode_index":args["source_receipt_v1"]["episode_index"],
        "first_seen_at":FIRST,
    }
    ledger=args["source_receipt_v1"]
    ledger["source_packet_sha256"]["opportunity"]=_digest(row)
    ledger["receipt_id"]=_digest({k:v for k,v in ledger.items() if k!="receipt_id"})
    args["source_ledger_digest"]=ledger["receipt_id"]
    (root/"latest.json").write_text(json.dumps({
        "model":"SPOT_V4_UNIFIED_OPPORTUNITY_V1",
        "opportunities":[row],
    }))
    (root/V1_LEDGER).write_text(json.dumps(ledger,sort_keys=True)+"\n")
    (root/V1_LEDGER).chmod(0o600)
    (root/"latest.json").chmod(0o600)
    kwargs={
        "owner_state_root":root,
        "source_receipt_id":ledger["receipt_id"],
        "source_release_sha":args["source_release_sha"],
        "activation_watermark":args["activation_watermark"],
        "expected_first_seen_at":args["first_seen_at"],
    }
    return root,kwargs


def test_fresh_owned_v1_receipt_seeds_v2_exactly_once(tmp_path):
    root,kwargs=_root(tmp_path)
    r=seed_from_verified_v1_owner(**kwargs)
    assert r["status"]=="PASS_NEW_V2_SEED_APPEND_WATCH_ONLY",r
    assert r["appended"]==1 and r["ready_mutation"] is False
    assert (root/V2_LEDGER).stat().st_mode & 0o077 == 0
    rows=[json.loads(x) for x in (root/V2_LEDGER).read_text().splitlines()]
    assert len(rows)==1
    assert rows[0]["previous_v2_receipt_id"] is None
    assert rows[0]["original_v1_receipt_id"]==kwargs["source_receipt_id"]
    assert seed_from_verified_v1_owner(**kwargs)["status"]=="WAIT_OWNER_V2_SEED"
    assert len((root/V2_LEDGER).read_text().splitlines())==1


def test_root_locked_file_owner_and_fresh_first_seen_verified(tmp_path):
    root,kwargs=_root(tmp_path)
    kwargs["expected_first_seen_at"]="2026-10-13T00:31:00Z"
    r=seed_from_verified_v1_owner(**kwargs)
    assert r["reason"]=="OWNER_OPPORTUNITY_SOURCE_HASH_MISMATCH"
    assert not (root/V2_LEDGER).exists()


def test_owner_snapshot_change_cannot_seed_old_v1(tmp_path):
    root,kwargs=_root(tmp_path)
    src=root/"latest.json"
    obj=json.loads(src.read_text())
    obj["opportunities"][0]["episode_index"]=2
    src.write_text(json.dumps(obj))
    r=seed_from_verified_v1_owner(**kwargs)
    assert r["reason"]=="OWNER_OPPORTUNITY_EPISODE_JOIN_FAILED"


def test_owner_latest_source_replacement_cannot_rewrite_v1_proof(tmp_path):
    root,kwargs=_root(tmp_path)
    src=root/"latest.json";j=json.loads(src.read_text())
    j["opportunities"][0]["private_synthetic_field"]=123
    src.write_text(json.dumps(j))
    r=seed_from_verified_v1_owner(**kwargs)
    assert r["reason"]=="OWNER_OPPORTUNITY_SOURCE_HASH_MISMATCH"


def test_expired_activation_watermark_rejected(tmp_path):
    root,kwargs=_root(tmp_path)
    kwargs["activation_watermark"]="2026-10-13T01:15:00Z"
    r=seed_from_verified_v1_owner(**kwargs)
    assert r["reason"]=="V2_CONTRACT_HISTORICAL_STALE_OR_FUTURE_SEED_DISALLOWED"


@pytest.mark.parametrize("path",["latest.json",V1_LEDGER,V2_LEDGER,OWNER_LOCK])
def test_symlink_substitution_fails_closed(tmp_path,path):
    root,kwargs=_root(tmp_path)
    if path=="latest.json":
        (root/path).unlink()
    elif path==V1_LEDGER:
        (root/path).unlink()
    elif path in (V2_LEDGER,OWNER_LOCK):
        pass
    victim=tmp_path/("victim_"+path)
    victim.write_text("DO_NOT_TOUCH")
    (root/path).symlink_to(victim)
    with pytest.raises((ValueError,OSError)):
        seed_from_verified_v1_owner(**kwargs)
    assert victim.read_text()=="DO_NOT_TOUCH"


@pytest.mark.parametrize("name",["latest.json",V1_LEDGER])
def test_group_writable_source_owner_file_denied(tmp_path,name):
    root,kwargs=_root(tmp_path)
    (root/name).chmod(0o666)
    with pytest.raises(ValueError):
        seed_from_verified_v1_owner(**kwargs)


def test_untrusted_group_writable_owner_directory_denied(tmp_path):
    root,kwargs=_root(tmp_path)
    root.chmod(0o777)
    with pytest.raises(ValueError,match="STAGE_OWNER_DIRECTORY_PERMISSIONS"):
        seed_from_verified_v1_owner(**kwargs)


@pytest.mark.parametrize("corruption",["broken_hash","truncated","unknown_record"])
def test_corrupted_v2_ledger_prevents_new_seed(tmp_path,corruption):
    root,kwargs=_root(tmp_path)
    output=seed_from_verified_v1_owner(**kwargs)
    assert output["appended"]==1
    p=root/V2_LEDGER
    if corruption=="broken_hash":
        records=[json.loads(x) for x in p.read_text().splitlines()]
        records[0]["symbol"]="FORGEDUSDT"
        p.write_text(json.dumps(records[0])+"\n")
    elif corruption=="truncated":
        p.write_text(p.read_text().rstrip("\n"))
    else:
        p.write_text(p.read_text()+json.dumps({"status":"NEW_FAKE_RECORD"})+"\n")
    with pytest.raises(ValueError):
        seed_from_verified_v1_owner(**kwargs)


def test_duplicate_untrusted_v1_receipt_rejected(tmp_path):
    root,kwargs=_root(tmp_path)
    src=root/V1_LEDGER
    src.write_text(src.read_text()*2)
    r=seed_from_verified_v1_owner(**kwargs)
    assert r["reason"]=="OWNER_V1_RECEIPT_NOT_UNIQUE_OR_ABSENT"


def test_v1_receipt_rehash_invalid_source_drift_is_rejected(tmp_path):
    root,kwargs=_root(tmp_path)
    src=root/V1_LEDGER
    j=json.loads(src.read_text())
    j["source_packet_sha256"]["opportunity"]="9"*64
    j["receipt_id"]=_digest({k:v for k,v in j.items() if k!="receipt_id"})
    src.write_text(json.dumps(j)+"\n")
    kwargs["source_receipt_id"]=j["receipt_id"]
    r=seed_from_verified_v1_owner(**kwargs)
    assert r["reason"]=="OWNER_OPPORTUNITY_SOURCE_HASH_MISMATCH"


def test_existing_v2_file_with_open_access_denied(tmp_path):
    root,kwargs=_root(tmp_path)
    p=root/V2_LEDGER
    p.write_text("")
    p.chmod(0o644)
    with pytest.raises(ValueError,match="V2_APPEND_TARGET_UNTRUSTED"):
        seed_from_verified_v1_owner(**kwargs)


def test_owner_ledger_does_not_leak_candidate_symbols_to_stdout(tmp_path,capsys):
    root,kwargs=_root(tmp_path)
    assert seed_from_verified_v1_owner(**kwargs)["appended"]==1
    assert capsys.readouterr().out==""


def test_v2_is_not_invoked_by_existing_runtime_and_no_network_import():
    from pathlib import Path
    import screener_v33.spot_v4.stage_episode_owner_ledger_v2 as mod
    text=Path(mod.__file__).read_text()
    assert "import requests" not in text
    assert "subprocess." not in text
    assert "systemctl" not in text
    assert "live_order_change" in text


def test_existing_owner_seed_then_new_closed_1h_continuity_review(tmp_path):
    from screener_v33.spot_v4.stage_episode_owner_ledger_v2 import (
        review_continuity_from_existing_owner_v2,
    )
    from test_spot_v4_stage_episode_continuity_v2_contract_20261013 import case
    root, kwargs = _root(tmp_path)
    assert seed_from_verified_v1_owner(**kwargs)["appended"]==1
    p=case()
    (root/"latest.json").write_text(json.dumps({
        "model":"SPOT_V4_UNIFIED_OPPORTUNITY_V1",
        "opportunities":[p["opportunity"]],
    }))
    result=review_continuity_from_existing_owner_v2(
        owner_state_root=root, opportunity=p["opportunity"],
        market_context=p["market_context"], generation=p["generation"],
        phase3=p["phase3"], native_htf=p["native_htf"],
        source_release_sha=p["source_release_sha"],
        current_closed_1h_at=p["current_closed_1h_at"],
        evaluated_at=p["evaluated_at"],
    )
    assert result["status"]=="PASS_OWNER_LEDGER_BACKED_STAGE_BRIDGE_REVIEW_ONLY",result
    assert result["prior_stage_for_current"]["stage"]=="PRE_GAINER"
    assert result["prior_v2_receipt_id"]
    for key in ("ready_mutation","paper_mutation","be_mutation",
                "telegram_mutation","live_order_change"):
        assert result[key] is False
    assert len((root/V2_LEDGER).read_text().splitlines())==1


def test_existing_owner_episode_change_denies_stale_history(tmp_path):
    from screener_v33.spot_v4.stage_episode_owner_ledger_v2 import (
        review_continuity_from_existing_owner_v2,
    )
    from test_spot_v4_stage_episode_continuity_v2_contract_20261013 import case
    root,kwargs=_root(tmp_path)
    assert seed_from_verified_v1_owner(**kwargs)["appended"]==1
    p=case()
    p["opportunity"]["episode_index"]=2
    (root/"latest.json").write_text(json.dumps({
        "model":"SPOT_V4_UNIFIED_OPPORTUNITY_V1","opportunities":[p["opportunity"]],
    }))
    res=review_continuity_from_existing_owner_v2(
        owner_state_root=root,opportunity=p["opportunity"],
        market_context=p["market_context"], generation=p["generation"],
        phase3=p["phase3"],native_htf=p["native_htf"],
        source_release_sha=p["source_release_sha"],
        current_closed_1h_at=p["current_closed_1h_at"],
        evaluated_at=p["evaluated_at"],
    )
    assert res["status"]=="WAIT_OWNER_V2_CONTINUITY"
    assert res["reason"]=="NO_TRUSTED_V2_EPISODE_SEED"


def test_v2_owner_rejects_changed_source_sha_and_native_future_bar(tmp_path):
    from screener_v33.spot_v4.stage_episode_owner_ledger_v2 import (
        review_continuity_from_existing_owner_v2,
    )
    from test_spot_v4_stage_episode_continuity_v2_contract_20261013 import case
    root,kwargs=_root(tmp_path)
    assert seed_from_verified_v1_owner(**kwargs)["appended"]==1
    p=case()
    (root/"latest.json").write_text(json.dumps({
        "model":"SPOT_V4_UNIFIED_OPPORTUNITY_V1",
        "opportunities":[p["opportunity"]],
    }))
    base=dict(owner_state_root=root,opportunity=p["opportunity"],
        market_context=p["market_context"],generation=p["generation"],
        phase3=p["phase3"],native_htf=p["native_htf"],
        source_release_sha=p["source_release_sha"],
        current_closed_1h_at=p["current_closed_1h_at"],
        evaluated_at=p["evaluated_at"])
    wrong=dict(base,source_release_sha="f"*40)
    assert review_continuity_from_existing_owner_v2(**wrong)["reason"]=="TRUSTED_V2_SOURCE_RELEASE_MISMATCH"
    future=dict(base,current_closed_1h_at="2026-10-13T02:30:00Z")
    assert review_continuity_from_existing_owner_v2(**future)["status"]=="WAIT_OWNER_V2_CONTINUITY"


def test_no_v2_seed_refuses_new_owner_cycle_without_ever_creating_file(tmp_path):
    from screener_v33.spot_v4.stage_episode_owner_ledger_v2 import (
        review_continuity_from_existing_owner_v2,
    )
    from test_spot_v4_stage_episode_continuity_v2_contract_20261013 import case
    root,kwargs=_root(tmp_path)
    p=case()
    (root/"latest.json").write_text(json.dumps({
        "model":"SPOT_V4_UNIFIED_OPPORTUNITY_V1",
        "opportunities":[p["opportunity"]],
    }))
    r=review_continuity_from_existing_owner_v2(
        owner_state_root=root,opportunity=p["opportunity"],
        market_context=p["market_context"],generation=p["generation"],
        phase3=p["phase3"],native_htf=p["native_htf"],
        source_release_sha=p["source_release_sha"],
        current_closed_1h_at=p["current_closed_1h_at"],
        evaluated_at=p["evaluated_at"],
    )
    assert r["reason"]=="NO_TRUSTED_V2_EPISODE_SEED"
    assert not (root/V2_LEDGER).exists()


def test_p1_overlay_native_closed_1h_progresses_pregainer_to_early_ignition(tmp_path):
    import importlib.util
    from datetime import datetime
    if importlib.util.find_spec("test_spot_v4_unified_opportunity_stage_facts_l3_2") is None:
        pytest.skip("P1 owner source not yet merged; run exact P1+V2 overlay")
    from screener_v33.spot_v4.unified_opportunity_v1 import derive_movement_stage_facts_v1
    from screener_v33.spot_v4.stage_episode_owner_ledger_v2 import (
        propose_native_stage_transition_from_owner_v2,
    )
    from test_spot_v4_stage_episode_continuity_v2_contract_20261013 import case
    import test_spot_v4_unified_opportunity_stage_facts_l3_2 as stage_fixture

    root, kwargs = _root(tmp_path)
    assert seed_from_verified_v1_owner(**kwargs)["appended"] == 1
    p=case()
    new_bar=datetime.fromisoformat(p["current_closed_1h_at"])
    delta=new_bar-stage_fixture.CURRENT_CLOSE

    def shift(value):
        if isinstance(value,dict):
            return {k:shift(x) for k,x in value.items()}
        if isinstance(value,list):
            return [shift(x) for x in value]
        if isinstance(value,str):
            try:
                dt=datetime.fromisoformat(value.replace("Z","+00:00"))
                if dt.tzinfo is not None:
                    return (dt+delta).isoformat()
            except ValueError:
                pass
        return value

    native=shift(stage_fixture.packet())
    native["symbol"]=p["opportunity"]["symbol"]
    native["market_data_as_of"]=p["market_context"]["market_data_as_of"]
    native["timeframes"]["1h"]["pattern_evidence"]["DOUBLE_BOTTOM"]=shift(
        stage_fixture.pattern(
            "CONFIRMED",
            confirmed=stage_fixture.CURRENT_CLOSE,
            pivot=stage_fixture.PAST_CLOSE,
        )
    )
    p["native_htf"]=native
    (root/"latest.json").write_text(json.dumps({
        "model":"SPOT_V4_UNIFIED_OPPORTUNITY_V1",
        "opportunities":[p["opportunity"]],
    }))

    args={
        "owner_state_root":root, "opportunity":p["opportunity"],
        "market_context":p["market_context"], "generation":p["generation"],
        "phase3":p["phase3"],"native_htf":p["native_htf"],
        "source_release_sha":p["source_release_sha"],
        "current_closed_1h_at":p["current_closed_1h_at"],
        "evaluated_at":p["evaluated_at"],
    }
    result=propose_native_stage_transition_from_owner_v2(**args)
    assert result["status"]=="PASS_NATIVE_STAGE_TRANSITION_PROPOSAL_V2",result
    assert result["from_stage"]=="PRE_GAINER"
    assert result["event_kind"]=="FIRST_RECLAIM_ACCEPTED"
    assert result["proposed_stage"]=="EARLY_IGNITION"
    assert result["ready_mutation"] is False
    assert len((root/V2_LEDGER).read_text().splitlines()) == 1
    # Wrong Generation breaks episode continuity even if native Pattern is
    # confirmed; duplicate 1H bar cannot be reused for phantom progress.
    broken=deepcopy(args)
    broken["generation"]["generation"]["generation_id"]="GEN-BAD"
    res=propose_native_stage_transition_from_owner_v2(**broken)
    assert res["status"]=="WAIT_NATIVE_STAGE_V2"
    assert res["proposed_stage"] is None
    dup=dict(args,current_closed_1h_at="2026-10-13T01:00:00Z")
    res=propose_native_stage_transition_from_owner_v2(**dup)
    assert res["status"]=="WAIT_NATIVE_STAGE_V2"
    assert res["proposed_stage"] is None


def _multiprocess_seed_worker(kwargs, queue):
    try:
        queue.put(seed_from_verified_v1_owner(**kwargs)["status"])
    except BaseException as exc:
        queue.put("EXCEPTION:" + type(exc).__name__)


def test_two_separate_owner_processes_append_once_under_same_lock(tmp_path):
    import multiprocessing
    root, kwargs = _root(tmp_path)
    context = multiprocessing.get_context("fork")
    queue = context.Queue()
    first = context.Process(target=_multiprocess_seed_worker, args=(kwargs, queue))
    second = context.Process(target=_multiprocess_seed_worker, args=(kwargs, queue))
    first.start()
    second.start()
    first.join(timeout=10)
    second.join(timeout=10)
    if first.is_alive():
        first.terminate()
        first.join(timeout=2)
        pytest.fail("first lock owner did not finish")
    if second.is_alive():
        second.terminate()
        second.join(timeout=2)
        pytest.fail("second lock owner did not finish")
    assert first.exitcode == 0 and second.exitcode == 0
    status = {queue.get(timeout=2), queue.get(timeout=2)}
    assert status == {
        "PASS_NEW_V2_SEED_APPEND_WATCH_ONLY",
        "WAIT_OWNER_V2_SEED",
    }
    assert len((root/V2_LEDGER).read_text().splitlines()) == 1
