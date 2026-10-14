"""Linux real-kernel AF_UNIX connect-time vs wire sender identity, TEST ONLY."""
from __future__ import annotations

import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import threading
import pytest

from scripts.ops.spot_v4_s8_p1_v2_t17_wire_sender_peer_attestation_20261014 import (
    MAX_FRAME_BYTES, WireSenderRejected, inspect_trial_socket_frame,
    require_stage_wire_sender,
)

ROOT=Path(__file__).resolve().parents[1]
FRAME=b'{"model":"SIMULATED_WATCH_ONLY","authority":"NONE"}\n'
UNIT="spot-p1-stage-v2-t17-synthetic-source-only.service"


def native_cgroup():
    parts=Path("/proc/self/cgroup").read_text().strip().splitlines()
    assert len(parts)==1 and parts[0].startswith("0::/")
    return parts[0][3:]


def run_connected(data=FRAME, *, expected_uid=None, expected_cgroup=None):
    a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_STREAM)
    with a,b:
        a.settimeout(3)
        a.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
        if data: b.sendall(data)
        else: b.shutdown(socket.SHUT_WR)
        return inspect_trial_socket_frame(
            a,test_expected_uid=os.geteuid() if expected_uid is None else expected_uid,
            test_expected_gid=os.getegid(),
            test_expected_cgroup=native_cgroup() if expected_cgroup is None else expected_cgroup,
            test_expected_unit=UNIT,
        )


def test_real_kernel_socketpair_wire_sender_matches_connection():
    row=run_connected()
    assert row["request"]["model"]=="SIMULATED_WATCH_ONLY"
    assert row["wire_sender_matches_connection"] is True
    assert row["observed_peer"]["attested_peer_uid"]==os.geteuid()
    assert row["observed_peer"]["attested_peer_pid"]==os.getpid()
    assert row["observed_peer"]["attested_peer_start_ticks"]>0
    assert row["observed_peer"]["attested_peer_cgroup"]==native_cgroup()
    assert row["observed_peer"]["systemd_unit"]==UNIT
    assert row["pidfd_held_through_commit"] is False
    assert row["root_signature"] is None
    assert row["root_commit_authorized"] is False


def test_inherited_stream_socket_sent_by_other_pid_is_denied():
    a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_STREAM)
    with a,b:
        a.settimeout(3)
        a.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
        child=subprocess.Popen(
            [sys.executable,"-c","import os,sys;os.write(int(sys.argv[1]),b'{\"x\":1}\\n')",str(b.fileno())],
            pass_fds=(b.fileno(),),stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,
        )
        assert child.wait(timeout=3)==0,child.stderr.read()
        with pytest.raises(WireSenderRejected,match="WIRE_SENDER_NOT_CONNECTED_PEER"):
            inspect_trial_socket_frame(
                a,test_expected_uid=os.geteuid(),
                    test_expected_gid=os.getegid(),
                test_expected_cgroup=native_cgroup(),test_expected_unit=UNIT,
            )


def test_real_accepted_unix_socket_identifies_separate_client_pid(tmp_path):
    path=tmp_path/"trial.sock"
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as listener:
        listener.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
        listener.bind(str(path))
        listener.listen(1)
        listener.settimeout(3)
        child=subprocess.Popen(
            [sys.executable,"-c",
             "import socket,sys; s=socket.socket(socket.AF_UNIX); s.connect(sys.argv[1]); "
             "s.sendall(b'{\"trial\":true}\\n'); s.recv(1); s.close()",
             str(path)],
            stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,
        )
        try:
            peer,_=listener.accept()
            with peer:
                peer.settimeout(3)
                row=inspect_trial_socket_frame(
                    peer,test_expected_uid=os.geteuid(),
                    test_expected_gid=os.getegid(),
                    test_expected_cgroup=native_cgroup(),test_expected_unit=UNIT)
                assert row["request"]=={"trial":True}
                assert row["observed_peer"]["attested_peer_pid"]==child.pid
                assert row["observed_peer"]["attested_peer_pid"]!=os.getpid()
                peer.sendall(b"Y")
            assert child.wait(timeout=3)==0,child.stderr.read()
        finally:
            if child.poll() is None:
                child.kill()
                child.wait(timeout=3)


def test_production_fixed_uid_rejects_unprivileged_fixture():
    a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
    with a,b:
        a.settimeout(3)
        a.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
        b.sendall(FRAME)
        with pytest.raises(WireSenderRejected,match="PEER_CONNECT_IDENTITY_MISMATCH"):
            require_stage_wire_sender(a,run_id="stage_v2_t17_test_20261014")


@pytest.mark.parametrize("payload,error",[
    (b'',"INVALID_SINGLE_FRAME"),
    (b"bad-json\n","MALFORMED_WIRE_JSON"),
    (b'[]\n',"WIRE_PACKET_NOT_OBJECT"),
    (b'{}\n{}\n',"INVALID_SINGLE_FRAME"),
    (b'{"x":1}',"INVALID_SINGLE_FRAME"),
    (b'{"x":1}\x00\n',"INVALID_SINGLE_FRAME"),
    (b'X'*(MAX_FRAME_BYTES+1)+b'\n',"INVALID_SINGLE_FRAME"),
])
def test_invalid_or_overlong_wire_frame_is_rejected(payload,error):
    with pytest.raises(WireSenderRejected,match=error):
        run_connected(payload)


def test_silent_socket_has_bounded_read_timeout():
    a,b=socket.socketpair()
    with a,b:
        a.settimeout(0.015)
        a.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
        with pytest.raises(WireSenderRejected,match="WIRE_KERNEL_PROVENANCE_UNAVAILABLE"):
            inspect_trial_socket_frame(
                a,test_expected_uid=os.geteuid(),
                    test_expected_gid=os.getegid(),
                test_expected_cgroup=native_cgroup(),test_expected_unit=UNIT,
            )
        assert a.gettimeout()==0.015


def test_duplicate_wire_json_key_is_denied():
    with pytest.raises(WireSenderRejected,match="DUPLICATE_WIRE_JSON_KEY"):
        run_connected(b'{"authority":"NONE","authority":"READY"}\n')


def test_nan_wire_json_is_denied():
    with pytest.raises(WireSenderRejected,match="NON_STANDARD_WIRE_JSON_NUMBER"):
        run_connected(b'{"x":NaN}\n')


def test_wrong_cgroup_rejected_even_with_valid_kernel_wire_credentials():
    with pytest.raises(WireSenderRejected,match="WRONG_CGROUP"):
        run_connected(expected_cgroup="/system.slice/forged.service")


def test_wrong_uid_rejected_even_with_valid_kernel_wire_credentials():
    with pytest.raises(WireSenderRejected,match="PEER_CONNECT_IDENTITY_MISMATCH"):
        run_connected(expected_uid=os.geteuid()+1)


def test_no_signer_or_runtime_wiring_in_new_source():
    src=(ROOT/"scripts/ops/spot_v4_s8_p1_v2_t17_wire_sender_peer_attestation_20261014.py").read_text()
    natural=(ROOT/"scripts/ops/spot_v4_s8_p1_stage_v2_natural_once_20261013.py").read_text()
    assert "socket.SO_PASSCRED" in src
    assert "socket.SCM_CREDENTIALS" in src
    assert "_socket_peer_pidfd" in src
    assert "WIRE_SENDER_NOT_CONNECTED_PEER" in src
    assert "root_commit_authorized" in src
    assert "hmac.new" not in src
    assert "os.fsync(" not in src
    assert "UNATTRIBUTED_V2_TRANSITION_WATCH_ONLY" in natural
    assert "return 0" not in natural
    assert "spot_v4_s8_p1_v2_t17_wire_sender_peer_attestation" not in natural
