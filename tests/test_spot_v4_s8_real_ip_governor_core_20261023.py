"""Offline test of the cross-process core; no authentic Binance live permits."""
from __future__ import annotations
import json
import multiprocessing
from pathlib import Path
import os
import pytest

from screener_v33.spot_v4.s8_real_ip_governor_core_v1 import (
    LockedIPGovernor, GovernorDenied, trusted_policy,
)

T = 1792720005.0
INFO = {"rateLimits":[{"rateLimitType":"REQUEST_WEIGHT","interval":"MINUTE",
                       "intervalNum":1,"limit":6000}]}
HEAD = {"X-MBX-USED-WEIGHT-1M":"40"}
PATH="/api/v3/ticker"


def example_policy():
    return {"model":"SPOT_V4_G1B_COMPLETE_IP_OWNER_ATTESTATION_V1",
            "entire_public_ip_inventory_verified":True,
            "all_senders_admission_enforced":True,
            "unknown_senders":[],
            "owner_uids":{"978":"PAPER","979":"BS","980":"MICRO"},
            "public_ip_inventory_digest":"a"*64,
            "release_sha_by_owner":{"PAPER":"b"*40,"BS":"c"*40,"MICRO":"d"*40,
                                    "WEB_REST":"e"*40},
            "owner_cap_percent":{"PAPER":25,"BS":20,"MICRO":15,"WEB_REST":10},
            "web_rest_egress":{"service":"fresh-rotation-web.service",
                               "process_uid":0,
                               "public_rest_api_covered":True,
                               "shared_ip_admission_enforced":True}}


@pytest.fixture
def setup(tmp_path):
    root=tmp_path/"ledger"
    root.mkdir(mode=0o700)
    root.chmod(0o700)
    policy=tmp_path/"policy.json"
    policy.write_text(json.dumps(example_policy()))
    policy.chmod(0o644)
    return root,policy


def gov(root,policy):
    return LockedIPGovernor(root,policy)


def params():
    return {"symbols":'["BTCUSDT","ETHUSDT"]',"windowSize":"1m","type":"FULL"}


def req(n):
    return f"request-id-{n:05d}"


def test_absent_root_attestation_fail_closed(tmp_path):
    root=tmp_path/"ledger";root.mkdir(mode=0o700)
    with pytest.raises(GovernorDenied):
        gov(root,tmp_path/"missing.json")
    assert not list(root.iterdir())


@pytest.mark.parametrize("field,value",[
    ("entire_public_ip_inventory_verified",False),
    ("all_senders_admission_enforced",False),
    ("unknown_senders",["another-bot"]),
    ("owner_uids",{"978":"PAPER","979":"BS"}),
    ("public_ip_inventory_digest","bogus"),
    ("owner_cap_percent",{"PAPER":30,"BS":30,"MICRO":20}),
])
def test_incomplete_sender_inventory_blocks_activation(setup,field,value):
    root,policy=setup
    p=example_policy();p[field]=value
    policy.write_text(json.dumps(p))
    with pytest.raises(GovernorDenied):
        gov(root,policy)
    assert not list(root.iterdir())


def test_state_not_implicitly_seeded(setup):
    root,policy=setup
    g=gov(root,policy)
    with pytest.raises(OSError):
        g.reserve(PATH,params(),peer_uid=980,request_id=req(1),now=T)
    assert not (root/"quota.json").exists()


def test_correct_reserve_and_real_header_mock_reconcile(setup):
    root,policy=setup
    g=gov(root,policy)
    g.bootstrap(INFO,HEAD,now=T)
    assert g.reserve(PATH,params(),peer_uid=980,request_id=req(1),now=T+1)==8
    g.observe(req(1),200,{"X-MBX-USED-WEIGHT-1M":"48"},now=T+2)
    assert g.reserve(PATH,params(),peer_uid=978,request_id=req(2),now=T+3)==8
    assert json.loads((root/"quota.json").read_text())["reserved_total"]==16
    assert not json.loads((root/"quota.json").read_text())["blocked"]


def test_duplicate_after_reconciliation_never_authorized(setup):
    root,policy=setup
    g=gov(root,policy)
    g.bootstrap(INFO,HEAD,now=T)
    g.reserve(PATH,params(),peer_uid=980,request_id=req(1),now=T+1)
    g.observe(req(1),200,{"X-MBX-USED-WEIGHT-1M":"48"},now=T+2)
    with pytest.raises(GovernorDenied,match="replayed"):
        g.reserve(PATH,params(),peer_uid=980,request_id=req(1),now=T+3)


@pytest.mark.parametrize("uid",[0,977,981,-1,True,"980"])
def test_unknown_so_peercred_owner_denied(setup,uid):
    root,policy=setup;g=gov(root,policy);g.bootstrap(INFO,HEAD,now=T)
    with pytest.raises(GovernorDenied):
        g.reserve(PATH,params(),peer_uid=uid,request_id=req(1),now=T+1)


def test_missing_receipt_poison_and_no_further_permit(setup):
    root,policy=setup;g=gov(root,policy);g.bootstrap(INFO,HEAD,now=T)
    g.reserve(PATH,params(),peer_uid=980,request_id=req(1),now=T+1)
    with pytest.raises(Exception):
        g.observe(req(1),200,{},now=T+2)
    assert json.loads((root/"quota.json").read_text())["blocked"]
    with pytest.raises(GovernorDenied):
        g.reserve(PATH,params(),peer_uid=979,request_id=req(2),now=T+3)


@pytest.mark.parametrize("status",[418,429,500])
def test_error_receipt_poison_global_all_owners(setup,status):
    root,policy=setup;g=gov(root,policy);g.bootstrap(INFO,HEAD,now=T)
    g.reserve(PATH,params(),peer_uid=980,request_id=req(1),now=T+1)
    with pytest.raises(GovernorDenied):
        g.observe(req(1),status,{"X-MBX-USED-WEIGHT-1M":"48"},now=T+2)
    with pytest.raises(GovernorDenied):
        g.reserve(PATH,params(),peer_uid=978,request_id=req(2),now=T+3)


def test_stale_header_unknown_minute_denies_all(setup):
    root,policy=setup;g=gov(root,policy);g.bootstrap(INFO,HEAD,now=T)
    with pytest.raises(GovernorDenied):
        g.reserve(PATH,params(),peer_uid=980,request_id=req(1),now=T+9)
    with pytest.raises(GovernorDenied):
        g.reserve(PATH,params(),peer_uid=980,request_id=req(1),now=T+65)


def test_rebootstrap_same_minute_and_pending_next_minute_rejected(setup):
    root,policy=setup;g=gov(root,policy);g.bootstrap(INFO,HEAD,now=T)
    with pytest.raises(GovernorDenied):
        g.bootstrap(INFO,HEAD,now=T+1)
    g.reserve(PATH,params(),peer_uid=980,request_id=req(1),now=T+1)
    with pytest.raises(GovernorDenied):
        g.bootstrap(INFO,HEAD,now=T+61)


def test_policy_file_group_write_is_denied(setup):
    root,policy=setup
    policy.chmod(0o664)
    with pytest.raises(GovernorDenied):
        gov(root,policy)


def _worker(root,policy,index,out):
    try:
        g=gov(root,policy)
        result=g.reserve(PATH,params(),peer_uid=978 if index%2 else 980,
                         request_id=req(index),now=T+1)
        out.put((index,result))
    except Exception as exc:
        out.put((index,type(exc).__name__))


def test_multiple_forked_processes_share_one_lock(setup):
    root,policy=setup
    g=gov(root,policy);g.bootstrap(INFO,HEAD,now=T)
    ctx=multiprocessing.get_context("fork")
    out=ctx.Queue()
    p=[ctx.Process(target=_worker,args=(root,policy,n,out)) for n in range(1,9)]
    for child in p:child.start()
    got=[out.get(timeout=6) for _ in p]
    for child in p:
        child.join(timeout=7)
        assert child.exitcode==0
    assert sorted(v for _,v in got)==[8]*8
    state=json.loads((root/"quota.json").read_text())
    assert state["reserved_total"]==64
    assert len(state["inflight"])==8
    assert len(state["seen_ids"])==8

def test_policy_symlink_cannot_be_opened(setup,tmp_path):
    root,policy=setup
    symlink=tmp_path/"fake-policy.json"
    symlink.symlink_to(policy)
    with pytest.raises(GovernorDenied):
        gov(root,symlink)


def test_poison_429_persists_retry_after_and_manual_block(setup):
    root,policy=setup
    g=gov(root,policy);g.bootstrap(INFO,HEAD,now=T)
    g.reserve(PATH,params(),peer_uid=980,request_id=req(1),now=T+1)
    with pytest.raises(GovernorDenied):
        g.observe(req(1),429,{"Retry-After":"360"},now=T+2)
    state=json.loads((root/"quota.json").read_text())
    assert state["blocked"] and state["blocked_until"]>0
    with pytest.raises(GovernorDenied):
        g.reserve(PATH,params(),peer_uid=978,request_id=req(2),now=T+3)
    with pytest.raises(GovernorDenied):
        g.bootstrap(INFO,HEAD,now=T+61)


def test_exhaust_soft_cap_holds_paper_bs_micro(setup):
    root,policy=setup
    g=gov(root,policy);g.bootstrap(INFO,HEAD,now=T)
    vals=[f"TEST{i}USDT" for i in range(100)]
    big={"symbols":json.dumps(vals),"windowSize":"1m","type":"FULL"}
    accepted=0
    for i in range(40):
        try:
            assert g.reserve(PATH,big,peer_uid=[978,979,980][i%3],
                             request_id=req(i),now=T+1)==200
            accepted+=1
        except GovernorDenied:
            break
    # Before hitting global 70%, the smaller Micro 15% owner cap
    # deliberately denies earlier instead of starving PAPER/BS.
    assert accepted==14
    state=json.loads((root/"quota.json").read_text())
    assert state["reserved_total"]==2800
    assert state["owner_reserved"]["MICRO"]==800


def test_request_clock_future_and_invalid_denied(setup):
    root,policy=setup
    g=gov(root,policy);g.bootstrap(INFO,HEAD,now=T)
    for value in (True, float("nan"), T-1, T+60):
        with pytest.raises(GovernorDenied):
            g.reserve(PATH,params(),peer_uid=980,request_id=req(1),now=value)


def test_stale_response_poisoned(setup):
    root,policy=setup
    g=gov(root,policy);g.bootstrap(INFO,HEAD,now=T)
    g.reserve(PATH,params(),peer_uid=978,request_id=req(1),now=T+1)
    with pytest.raises(GovernorDenied):
        g.observe(req(1),200,{"X-MBX-USED-WEIGHT-1M":"48"},now=T+18)
    assert json.loads((root/"quota.json").read_text())["blocked"]


def test_absent_quota_is_fail_closed_after_process_restart(setup):
    root,policy=setup
    one=gov(root,policy)
    with pytest.raises(FileNotFoundError):
        one.reserve(PATH,params(),peer_uid=978,request_id=req(1),now=T)
    # No live bootstrap on construction or restart.
    two=gov(root,policy)
    assert not (root/"quota.json").exists()
    with pytest.raises(FileNotFoundError):
        two.reserve(PATH,params(),peer_uid=980,request_id=req(2),now=T)


def test_root_private_state_directory_rejects_loose_acl(setup):
    root,policy=setup
    root.chmod(0o770)
    with pytest.raises(GovernorDenied):
        gov(root,policy)
