"""T19 kernel identity group cannot drift from approved Stage service group."""
from __future__ import annotations

import grp
import os
from pathlib import Path
import socket

import pytest

from scripts.ops.spot_v4_s8_p1_v2_t17_wire_sender_peer_attestation_20261014 import (
    WireSenderRejected,_parse_proc_gid_status,inspect_trial_socket_frame,
    inspect_trial_sender_with_held_commit,require_stage_wire_sender,
)
from test_spot_v4_stage_v2_t17_wire_sender_peer_attestation_20261014 import (
    UNIT,native_cgroup,
)

ROOT=Path(__file__).resolve().parents[1]


def test_production_stage_group_mapped_to_vps_owner():
    # This check is read-only NSS and not privileged Stage runtime evidence.
    record=grp.getgrnam("spotv4bs")
    assert record.gr_gid==973
    assert os.geteuid()!=979


def test_four_kernel_gid_status_fields_all_match_expected():
    raw=Path("/proc/self/status").read_bytes()
    _parse_proc_gid_status(raw,os.getegid())


@pytest.mark.parametrize("bad",[
    b"Uid:\t994\t994\t994\t994\n",
    b"Gid:\t1\t1\t1\t2\n",
    b"Gid:\t1\t1\t1\n",
    b"Gid:\t1\t1\t1\tx\n",
    b"Gid:\t1\t1\t1\t1\nGid:\t1\t1\t1\t1\n",
])
def test_missing_partial_changed_or_repeated_gid_status_denied(bad):
    with pytest.raises(WireSenderRejected,match="CURRENT_GID_MISMATCH"):
        _parse_proc_gid_status(bad,1)


def test_non_ascii_process_gid_status_rejected():
    with pytest.raises(WireSenderRejected,match="NONASCII_PROC_GID_STATUS"):
        _parse_proc_gid_status(b"Gid:\xff",1)


def test_unprivileged_sender_different_gid_denied_before_read():
    a,b=socket.socketpair()
    with a,b:
        a.settimeout(3)
        a.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
        b.sendall(b'{"k":"v"}\n')
        with pytest.raises(WireSenderRejected,match="PEER_CONNECT_IDENTITY_MISMATCH"):
            inspect_trial_socket_frame(
                a,test_expected_uid=os.geteuid(),
                test_expected_gid=os.getegid()+1,
                test_expected_cgroup=native_cgroup(),test_expected_unit=UNIT,
            )


def test_unprivileged_kernel_sender_gid_matches_proc():
    a,b=socket.socketpair()
    with a,b:
        a.settimeout(3)
        a.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
        b.sendall(b'{"k":"v"}\n')
        proof=inspect_trial_socket_frame(
            a,test_expected_uid=os.geteuid(),test_expected_gid=os.getegid(),
            test_expected_cgroup=native_cgroup(),test_expected_unit=UNIT,
        )
        assert proof["wire_sender_matches_connection"] is True
        assert proof["observed_peer"]["attested_peer_uid"]==os.geteuid()


def test_after_callback_group_status_rechecked(monkeypatch):
    import scripts.ops.spot_v4_s8_p1_v2_t17_wire_sender_peer_attestation_20261014 as m
    original=m._read_proc_at
    counter=[0]
    def changed_gid(dirfd,name):
        data=original(dirfd,name)
        if name=="status":
            counter[0]+=1
            if counter[0]>=3:
                expected=os.getegid()
                return data.replace(
                    ("Gid:\t"+str(expected)).encode(),
                    ("Gid:\t"+str(expected+1)).encode(),1
                )
        return data
    monkeypatch.setattr(m,"_read_proc_at",changed_gid)
    a,b=socket.socketpair()
    with a,b:
        a.settimeout(3);a.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
        b.sendall(b'{"watch":true}\n')
        with pytest.raises(WireSenderRejected,match="PEER_IDENTITY_INVALID_DURING_TRIAL_COMMIT"):
            inspect_trial_sender_with_held_commit(
                a,test_expected_uid=os.geteuid(),test_expected_gid=os.getegid(),
                test_expected_cgroup=native_cgroup(),test_expected_unit=UNIT,
                test_commit_callback=lambda _:None,
            )


def test_fixed_production_credential_context_has_no_gid_override():
    from inspect import signature
    assert set(signature(require_stage_wire_sender).parameters)=={"connected_socket","run_id"}
    text=(ROOT/"scripts/ops/spot_v4_s8_p1_v2_t17_wire_sender_peer_attestation_20261014.py").read_text()
    assert 'grp.getgrnam("spotv4bs").gr_gid' in text
    assert "_parse_proc_gid_status" in text
    assert "socket.SCM_CREDENTIALS" in text
    assert "root_commit_authorized" in text
