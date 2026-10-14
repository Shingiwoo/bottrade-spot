from copy import deepcopy
import hashlib
import os
import pytest
from scripts.ops.spot_v4_s8_p1_g26_root_trusted_admission_20261014 import (
    MODEL,SOURCE_MODEL,_canonical,_trusted_run_and_candle,
    RootAuthorityRejected,require_root_approved_source_preflight,
)
from test_spot_v4_stage_v2_t15_broker_transaction_core_20261014 import (
    fixture as prior_fixture,seal,
)

@pytest.fixture(autouse=True)
def synthetic_marker(monkeypatch):
    import screener_v33.spot_v4.stage_episode_transition_writer_v2 as w
    monkeypatch.setattr(w,"_operator_approved",lambda *a:True)

@pytest.fixture
def verified_pair(tmp_path):
    root,source,peer,req=prior_fixture(tmp_path)
    row=req["native_receipt"]
    witness={
       "model":SOURCE_MODEL,"run_id":req["run_id"],"source_sha":source,
       "native_receipt_id":row["receipt_id"],"symbol":row["symbol"],
       "source_close_time":row["source_close_time"],
       "evaluated_at":row["evaluated_at"],
       "source_packet_sha256":deepcopy(row["source_packet_sha256"]),
       "source_owner":"ROOT_SOURCE_NOT_ATTESTED","source_interval":"1h",
       "external_verifier":"INDEPENDENT_SOURCE_GATE_REQUIRED",
       "authority":"WATCH_ONLY","execution_effect":"NONE"}
    approval={
       "model":MODEL,"run_id":req["run_id"],"source_sha":source,
       "reservation_sha256":req["reservation_sha256"],
       "approved_transaction_id":req["transaction_id"],
       "native_receipt_id":row["receipt_id"],
       "expected_count":1,"expected_tail_receipt_id":req["expected_tail_receipt_id"],
       "expected_uid":979,"expected_gid":973,
       "reserved_at":"2026-10-13T01:59:00+00:00",
       "expires_at":"2026-10-13T02:10:00+00:00",
       "checked_at":"2026-10-13T02:02:00+00:00",
       "systemd_unit":"spot-p1-stage-v2-"+req["run_id"].lower()+".service",
       "source_witness_sha256":hashlib.sha256(_canonical(witness)).hexdigest(),
       "authority":"WATCH_ONLY","execution_effect":"NONE"}
    return approval,witness,req

def validate(pair):
    a,w,r=pair
    return _trusted_run_and_candle(admission=a,witness=w,request=r)

def test_consistent_fixture_still_not_root_authorized(verified_pair):
    result=validate(verified_pair)
    assert result["trusted_source_authenticated"] is False
    assert result["root_signature_issued"] is False
    assert result["runtime_acceptance_authorized"] is False

@pytest.mark.parametrize("location,field,value",[
 ("approval","expected_uid",994),("approval","expected_gid",994),
 ("approval","source_sha","e"*40),("approval","reservation_sha256","f"*64),
 ("approval","approved_transaction_id","f"*64),
 ("approval","authority","READY"),("approval","source_witness_sha256","f"*64),
 ("witness","symbol","FAKEUSDT"),("witness","source_interval","5m"),
 ("witness","source_close_time","2026-10-13T03:00:00+00:00"),
 ("witness","external_verifier","CLIENT_ASSERTION"),
])
def test_root_and_witness_tamper_denied(verified_pair,location,field,value):
    a,w,r=verified_pair
    (a if location=="approval" else w)[field]=value
    if location=="witness":
        a["source_witness_sha256"]=hashlib.sha256(_canonical(w)).hexdigest()
    with pytest.raises(RootAuthorityRejected):
        validate(verified_pair)

def test_resigned_client_cannot_replace_root_transaction(verified_pair):
    a,w,r=verified_pair
    r["native_receipt"]["symbol"]="OTHERUSDT"
    seal(r)
    with pytest.raises(RootAuthorityRejected):
        validate(verified_pair)

def test_nonroot_must_fail_before_root_store_open():
    assert os.geteuid()!=0
    with pytest.raises(RootAuthorityRejected,match="G26_ROOT_REQUIRED"):
        require_root_approved_source_preflight()


def test_distinct_broker_approval_path_cannot_override_stage_owner():
    from scripts.ops.spot_v4_s8_p1_g26_root_trusted_admission_20261014 import APPROVAL_PATH
    from screener_v33.spot_v4.stage_episode_transition_writer_v2 import APPROVAL_NAME
    assert APPROVAL_PATH.name=="APPROVED_STAGE_V2_ROOT_BROKER_V1.json"
    assert APPROVAL_NAME=="APPROVED_STAGE_V2_WRITER.json"
    assert APPROVAL_PATH.name!=APPROVAL_NAME
