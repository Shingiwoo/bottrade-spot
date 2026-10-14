"""T15 synthetic private-file broker simulation; no privileged socket service."""
from __future__ import annotations
from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
import fcntl
import json
import os
from pathlib import Path
import pytest

from screener_v33.spot_v4.stage_episode_continuity_v2 import _digest
from screener_v33.spot_v4.stage_episode_owner_ledger_v2 import (
    V2_LEDGER, _read_ledger, _locked_dir, seed_from_verified_v1_owner,
)
from test_spot_v4_stage_episode_owner_ledger_v2_20261013 import _root

REPO=Path(__file__).resolve().parents[1]
SCRIPT=REPO/"scripts/ops/spot_v4_s8_p1_v2_t15_broker_transaction_core_20261014.py"
def load():
    spec=spec_from_file_location("t15_core",SCRIPT)
    m=module_from_spec(spec)
    spec.loader.exec_module(m)
    return m
M=load()

RUN_ID="stage_v2_t15_trial_20261014"
RESERVATION="7"*64
BEGIN="2026-10-13T01:59:00+00:00"
END="2026-10-13T02:10:00+00:00"
CHECKED="2026-10-13T02:02:00+00:00"

@pytest.fixture(autouse=True)
def approval_is_synthetic_only(monkeypatch):
    import screener_v33.spot_v4.stage_episode_transition_writer_v2 as writer
    monkeypatch.setattr(writer,"_operator_approved",lambda *args:True)

def fixture(tmp_path):
    root,kw=_root(tmp_path)
    assert seed_from_verified_v1_owner(**kw)["appended"]==1
    p=root/".root_writer.lock"
    p.write_text("")
    p.chmod(0o600)
    prior=json.loads((root/V2_LEDGER).read_text().splitlines()[0])
    fresh=deepcopy(prior)
    fresh.update(
        stage="EARLY_GAINER",previous_stage="PRE_GAINER",
        previous_episode_receipt_id=prior["receipt_id"],
        previous_v2_receipt_id=prior["receipt_id"],
        source_close_time="2026-10-13T02:00:00+00:00",
        evaluated_at="2026-10-13T02:00:20+00:00",
        event_kind="NATIVE_CLOSED_1H_STAGE",
    )
    fresh["stage_state"]["stage"]="EARLY_GAINER"
    fresh["stage_state"]["previous_stage"]="PRE_GAINER"
    fresh["receipt_id"]=_digest({k:v for k,v in fresh.items() if k!="receipt_id"})
    source=kw["source_release_sha"]
    peer={
        "attested_peer_uid":979,
        "attested_peer_pid":24680,
        "attested_peer_start_ticks":1234567,
        "systemd_unit":"spot-p1-stage-v2-"+RUN_ID+".service",
        "attested_peer_cgroup":"/system.slice/spot-p1-stage-v2-"+RUN_ID+".service",
    }
    request={
        "model":M.MODEL,"run_id":RUN_ID,"source_sha":source,
        "reservation_sha256":RESERVATION,
        "expected_count":1,"expected_tail_receipt_id":prior["receipt_id"],
        "native_receipt":fresh,"authority":"WATCH_ONLY",
        "execution_effect":"NONE",
    }
    seal(request)
    return root,source,peer,request

def seal(req):
    req["transaction_id"]=M.transaction_id_for({
        k:v for k,v in req.items() if k!="transaction_id"
    })
    return req

def args(root,source,peer,request):
    return dict(
        request=request, expected_run_id=RUN_ID,
        expected_source_sha=source,
        expected_reservation_sha256=RESERVATION,
        reserved_at=BEGIN,expires_at=END,checked_at=CHECKED,
        observed_peer=peer,
    )

def commit(root,source,peer,request):
    fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        return M._simulate_locked_broker_append(
            fd,test_owner_uid=os.geteuid(),**args(root,source,peer,request)
        )
    finally:
        os.close(fd)

def inspect(root,source,peer,request):
    with _locked_dir(root) as dfd:
        rows=_read_ledger(dfd,V2_LEDGER,required=True)
    return M.validate_trial_broker_transaction(
        **args(root,source,peer,request),previous_rows=rows)

def reject(root,source,peer,request,*,
           reason=None, mutate_args=None):
    params=args(root,source,peer,request)
    if mutate_args:
        params.update(mutate_args)
    with pytest.raises(M.BrokerTransactionRejected,match=reason):
        with _locked_dir(root) as dfd:
            rows=_read_ledger(dfd,V2_LEDGER,required=True)
        M.validate_trial_broker_transaction(**params,previous_rows=rows)

def test_private_root_style_trial_append_binds_native_bytes_and_fsync(tmp_path):
    root,source,peer,request=fixture(tmp_path)
    before=(root/V2_LEDGER).read_bytes()
    r=commit(root,source,peer,request)
    after=(root/V2_LEDGER).read_bytes()
    assert r["status"]=="TEST_ONLY_COMMITTED_NATIVE_V2"
    assert r["transaction_id"]==request["transaction_id"]
    assert r["receipt_id"]==request["native_receipt"]["receipt_id"]
    assert r["append_witness"]["start_offset"]==len(before)
    assert r["append_witness"]["end_offset"]==len(after)
    assert r["append_witness"]["receipt_id"]==r["receipt_id"]
    assert r["root_signature"] is None
    assert r["exclusive_writer_proven"] is False
    assert r["run_provenance_verified"] is False
    assert r["decision_authority"]=="NONE" and r["execution_effect"]=="NONE"
    assert len(after.splitlines())==2

def test_same_transaction_retry_cannot_add_second_receipt(tmp_path):
    root,source,peer,request=fixture(tmp_path)
    commit(root,source,peer,request)
    before=(root/V2_LEDGER).read_bytes()
    reject(root,source,peer,request,reason="STALE_BROKER_COUNT")
    with pytest.raises(M.BrokerTransactionRejected,match="STALE_BROKER_COUNT"):
        commit(root,source,peer,request)
    assert (root/V2_LEDGER).read_bytes()==before


@pytest.mark.parametrize("field,value,reason",[
    ("run_id","other_run_20261014","ROOT_CONTEXT_MISMATCH"),
    ("source_sha","e"*40,"ROOT_CONTEXT_MISMATCH"),
    ("reservation_sha256","d"*64,"ROOT_CONTEXT_MISMATCH"),
    ("authority","READY","ROOT_CONTEXT_MISMATCH"),
    ("execution_effect","TRADE","ROOT_CONTEXT_MISMATCH"),
    ("expected_count",2,"STALE_BROKER_COUNT"),
    ("expected_count",True,"STALE_BROKER_COUNT"),
    ("expected_tail_receipt_id","e"*64,"STALE_BROKER_TAIL"),
])
def test_request_fields_cannot_override_trusted_reservation(tmp_path,field,value,reason):
    root,source,peer,request=fixture(tmp_path)
    request[field]=value
    seal(request)
    reject(root,source,peer,request,reason=reason)


@pytest.mark.parametrize("field,value",[
    ("attested_peer_uid",978),
    ("attested_peer_uid",True),
    ("attested_peer_pid",1),
    ("attested_peer_start_ticks",0),
    ("systemd_unit","wrong.service"),
    ("attested_peer_cgroup","/system.slice/wrong.service"),
])
def test_injected_peer_identity_must_match_root_context(tmp_path,field,value):
    root,source,peer,request=fixture(tmp_path)
    peer[field]=value
    reject(root,source,peer,request,reason="PEER_IDENTITY_SCOPE_MISMATCH")


def test_unsealed_mutation_is_rejected(tmp_path):
    root,source,peer,request=fixture(tmp_path)
    request["native_receipt"]["symbol"]="SPOOFEDUSDT"
    reject(root,source,peer,request,reason="TRANSACTION_DIGEST_MISMATCH")

def test_resealed_native_receipt_content_cannot_break_causal_hash(tmp_path):
    root,source,peer,request=fixture(tmp_path)
    request["native_receipt"]["symbol"]="SPOOFEDUSDT"
    seal(request)
    # A client can recompute its envelope but not change the native
    # receipt body without also supplying a newly valid native digest.
    before=(root/V2_LEDGER).read_bytes()
    with pytest.raises(M.BrokerTransactionRejected,match="NATIVE_RECEIPT_DIGEST_MISMATCH"):
        commit(root,source,peer,request)
    assert (root/V2_LEDGER).read_bytes()==before

def test_invalid_reservation_window_cannot_append(tmp_path):
    root,source,peer,request=fixture(tmp_path)
    reject(root,source,peer,request,reason="RESERVATION_EXPIRED",
           mutate_args={"checked_at":"2026-10-13T02:11:00+00:00"})

def test_malformed_or_extra_request_fields_fail_closed(tmp_path):
    root,source,peer,request=fixture(tmp_path)
    request["send_telegram"]=True
    reject(root,source,peer,request,reason="REQUEST_SCHEMA_DRIFT")


def test_broker_root_style_store_cannot_be_group_writable(tmp_path):
    root,source,peer,request=fixture(tmp_path)
    root.chmod(0o770)
    with pytest.raises(ValueError,match="NOT_TRUSTED_ROOT_DIRECTORY"):
        commit(root,source,peer,request)


def test_contested_private_broker_lock_denies_append_without_wait(tmp_path):
    root,source,peer,request=fixture(tmp_path)
    fd=os.open(root/".root_writer.lock",os.O_RDWR|os.O_NOFOLLOW)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        before=(root/V2_LEDGER).read_bytes()
        with pytest.raises(M.BrokerTransactionRejected,match="SOLE_BROKER_WRITER_BUSY"):
            commit(root,source,peer,request)
        assert (root/V2_LEDGER).read_bytes()==before
    finally:
        fcntl.flock(fd,fcntl.LOCK_UN)
        os.close(fd)

def test_no_root_entrypoint_or_signer_in_t15_and_t9_still_blocked():
    code=SCRIPT.read_text()
    natural=(REPO/"scripts/ops/spot_v4_s8_p1_stage_v2_natural_once_20261013.py").read_text()
    assert "_simulate_locked_broker_append" in code
    assert "def root_broker_append" not in code
    assert "subprocess" not in code
    assert "socket.bind" not in code
    assert "hmac.new" not in code
    assert "UNATTRIBUTED_V2_TRANSITION_WATCH_ONLY" in natural
    assert "return 0" not in natural
