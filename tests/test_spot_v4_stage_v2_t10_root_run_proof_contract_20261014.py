"""T10 root-supervisor evidence CONTRACT only (no signer or runtime launch)."""
from __future__ import annotations
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from importlib.util import module_from_spec, spec_from_file_location
import hashlib
import hmac
import json
from pathlib import Path

import pytest

REPO=Path(__file__).resolve().parents[1]
SCRIPT=REPO/"scripts/ops/spot_v4_s8_p1_v2_t10_root_run_proof_contract_20261014.py"
RUN_ID="synthetic_t10_20261014"
SOURCE_SHA="b"*40
SECRET=b"test-only synthetic key, never used in the VPS" + b"-x" * 13
RESERVE_SHA="c"*64
ID="d"*64
AT="2026-10-14T00:00:01+00:00"
SIGNED="2026-10-14T00:00:04+00:00"
CHECKED="2026-10-14T00:00:06+00:00"


def load():
    spec=spec_from_file_location("t10_root_run_proof",SCRIPT)
    m=module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


CONTRACT=load()


def row(*, rid=ID, released=SOURCE_SHA):
    return dict(
        receipt_id=rid,source_release_sha=released,
        previous_episode_receipt_id="a"*64,
        previous_stage="PRE_GAINER",stage="EARLY_GAINER",
        event_kind="NATIVE_CLOSED_1H_STAGE",
        evaluated_at="2026-10-14T00:00:03+00:00",
    )


def proof(**replace):
    m=CONTRACT
    unit="spot-p1-stage-v2-"+RUN_ID+".service"
    data=dict(
        model=m.MODEL, attestor=m.ATTESTOR,
        run_id=RUN_ID,source_sha=SOURCE_SHA,systemd_unit=unit,
        source_executable="/opt/bottrade-spot/releases/"+SOURCE_SHA+"/venv/bin/python",
        attested_peer_uid=979,attested_peer_pid=25011,
        attested_peer_start_ticks=100027,
        attested_peer_cgroup="/system.slice/"+unit,
        reservation_sha256=RESERVE_SHA,reserved_at=AT,
        signed_at=SIGNED,transition_receipt_ids=[ID],
        execution_effect="NONE",authority="WATCH_ONLY",
        signing_scheme="HMAC_SHA256_ROOT_PRIVATE",
    )
    data.update(replace)
    data["mac_sha256"]=hmac.new(
        SECRET,
        json.dumps(data,sort_keys=True,separators=(",",":"),
                   allow_nan=False,ensure_ascii=True).encode("ascii"),
        hashlib.sha256,
    ).hexdigest()
    return data


def verify(pkt, *, old=None, new=None, **replace):
    args=dict(packet=pkt,root_private_key=SECRET,run_id=RUN_ID,
              source_sha=SOURCE_SHA,reservation_sha256=RESERVE_SHA,
              reserved_at=AT,checked_at=CHECKED,
              validated_rows_before=[] if old is None else old,
              validated_rows_after=[row()] if new is None else new)
    args.update(replace)
    return CONTRACT.verify_root_supervisor_proof(**args)


def deny(pkt, *, old=None, new=None, **replace):
    with pytest.raises(CONTRACT.RunAttributionRejected):
        verify(pkt,old=old,new=new,**replace)


def test_valid_synthetic_root_signed_native_row_matches_bounded_run():
    assert verify(proof())==(ID,)


@pytest.mark.parametrize("field,value",[
    ("run_id","another_run_20261014"),
    ("source_sha","c"*40),
    ("systemd_unit","spot-p1-stage-v2-spoof.service"),
    ("attested_peer_uid",980),
    ("attested_peer_pid",0),
    ("attested_peer_pid",True),
    ("attested_peer_start_ticks",0),
    ("attested_peer_cgroup","/system.slice/other-owner.service"),
    ("source_executable","/tmp/unreviewed/python"),
    ("reservation_sha256","f"*64),
    ("authority","READY"),
    ("execution_effect","TRADE"),
    ("signing_scheme","ENV_RUN_ID_ONLY"),
    ("model","UNREVIEWED_PROOF"),
    ("attestor","CLIENT_ENVIRONMENT_CLAIM"),
])
def test_signed_but_wrong_origin_or_authority_rejected(field,value):
    deny(proof(**{field:value}))


def test_modified_signed_packet_fails_root_mac():
    pkt=proof()
    pkt["attested_peer_pid"] += 1
    deny(pkt)


@pytest.mark.parametrize("key",[
    b"",b"123", "not bytes"
])
def test_missing_or_weak_root_secret_rejected(key):
    deny(proof(),root_private_key=key)


def test_unknown_additional_field_rejected_even_with_old_mac():
    pkt=proof()
    pkt["would_promote_ready"]=True
    deny(pkt)


def test_seed_and_old_replayed_receipt_never_confer_run_attribution():
    deny(proof(),new=[dict(row(),stage="PRE_GAINER",previous_episode_receipt_id=None)])
    deny(proof(),old=[row()],new=[row()])
    deny(proof(),new=[])


@pytest.mark.parametrize("malformed",[
    dict(previous_stage="UNAVAILABLE"),
    dict(previous_episode_receipt_id=None),
    dict(source_release_sha="f"*40),
    dict(event_kind=None),
    dict(evaluated_at="2026-10-13T23:00:00+00:00"),
])
def test_signed_id_cannot_override_untrusted_native_row(malformed):
    deny(proof(),new=[{**row(),**malformed}])


def test_different_signed_receipt_or_modified_prefix_rejected():
    deny(proof(transition_receipt_ids=["e"*64]))
    deny(proof(),old=[row()],new=[dict(row(),stage="EARLY_GAINER")])
    deny(proof(transition_receipt_ids=[ID,ID]))


@pytest.mark.parametrize("timestamp",[
    "2026-10-13T23:59:59+00:00",
    "2026-10-14T00:00:07+00:00",
    "2026-10-14T00:00:04",
])
def test_root_signature_outside_real_window_or_naive_rejected(timestamp):
    deny(proof(signed_at=timestamp))


def test_receipt_timestamp_after_root_signing_is_not_attested():
    deny(proof(),new=[{**row(),"evaluated_at":"2026-10-14T00:00:05+00:00"}])


def test_future_long_window_is_not_an_infinite_root_approval():
    deny(proof(),checked_at="2026-10-14T00:25:02+00:00")


def test_once_operator_has_no_positive_acceptance_or_root_secret_reader():
    root=REPO
    operator=(root/"scripts/ops/spot_v4_s8_p1_stage_v2_natural_once_20261013.py").read_text()
    assert "UNATTRIBUTED_V2_TRANSITION_WATCH_ONLY" in operator
    assert 'return 0' not in operator
    assert "spot_v4_s8_p1_v2_t10_root_run_proof_contract" not in operator
    contract=SCRIPT.read_text()
    assert "def verify_root_supervisor_proof" in contract
    assert "def sign" not in contract
    assert "systemd-run" not in contract
    assert "os.open" not in contract
