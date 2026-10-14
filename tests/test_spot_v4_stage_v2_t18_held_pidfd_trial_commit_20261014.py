"""Test-only Linux peer pidfd retained while a real fd is fsynced."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import socket
import subprocess
import sys

import pytest

from scripts.ops.spot_v4_s8_p1_v2_t17_wire_sender_peer_attestation_20261014 import (
    WireSenderRejected, inspect_trial_sender_with_held_commit,
    require_stage_wire_sender,
)
from test_spot_v4_stage_v2_t17_wire_sender_peer_attestation_20261014 import (
    UNIT,native_cgroup,
)

ROOT=Path(__file__).resolve().parents[1]


def test_real_local_socket_frame_held_through_native_fd_fsync_trial(tmp_path):
    a,b=socket.socketpair()
    try:
        a.settimeout(2)
        a.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
        payload=b'{"trial":"fsync","authority":"NONE"}\n'
        b.sendall(payload)
        file=tmp_path/"root-style-private-receipt.txt"
        file.write_bytes(b"head\n")
        file.chmod(0o600)
        base=file.read_bytes()
        to_append=b'{"event":"WATCH_ONLY"}\n'
        cb_invocations=[]
        def commit(frame):
            cb_invocations.append(frame["observed_peer"]["attested_peer_pid"])
            assert frame["request"]=={"trial":"fsync","authority":"NONE"}
            fd=os.open(file,os.O_WRONLY|os.O_APPEND|os.O_NOFOLLOW)
            try:
                os.write(fd,to_append)
                os.fsync(fd)
            finally:
                os.close(fd)
        out=inspect_trial_sender_with_held_commit(
            a,test_expected_uid=os.geteuid(),
                    test_expected_gid=os.getegid(),
            test_expected_cgroup=native_cgroup(),
            test_expected_unit=UNIT,test_commit_callback=commit,
        )
        assert cb_invocations==[os.getpid()]
        assert file.read_bytes()==base+to_append
        assert hashlib.sha256(file.read_bytes()[len(base):]).hexdigest()==hashlib.sha256(to_append).hexdigest()
        assert out["pidfd_held_through_trial_callback"] is True
        assert out["pidfd_held_through_commit"] is False
        assert out["trial_callback_completed"] is True
        assert out["root_commit_authorized"] is False
        assert out["root_signature"] is None
        assert out["execution_effect"]=="NONE"
    finally:
        a.close();b.close()


def test_peer_exits_while_synthetic_commit_in_progress_causes_fail_closed(tmp_path):
    path=tmp_path/"listener.sock"
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as listener:
        listener.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
        listener.bind(str(path));listener.listen(1);listener.settimeout(3)
        child=subprocess.Popen(
            [sys.executable,"-c",
             "import socket,sys;s=socket.socket(socket.AF_UNIX);s.connect(sys.argv[1]);"
             "s.sendall(bytes.fromhex('7b2274223a317d0a'));s.recv(1);s.close()",
             str(path)],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,
        )
        try:
            accepted,_=listener.accept()
            with accepted:
                accepted.settimeout(3)
                def on_commit(_frame):
                    accepted.sendall(b"Y")
                    assert child.wait(timeout=3)==0,child.stderr.read()
                with pytest.raises(WireSenderRejected,match="PEER_EXITED_DURING_TRIAL_COMMIT"):
                    inspect_trial_sender_with_held_commit(
                        accepted,test_expected_uid=os.geteuid(),
                    test_expected_gid=os.getegid(),
                        test_expected_cgroup=native_cgroup(),
                        test_expected_unit=UNIT,test_commit_callback=on_commit,
                    )
        finally:
            if child.poll() is None:
                child.kill();child.wait(timeout=3)


def test_callback_exception_fails_and_closes_pinned_fd():
    a,b=socket.socketpair()
    with a,b:
        a.settimeout(2)
        a.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
        b.sendall(b'{"watch":true}\n')
        before=len(os.listdir("/proc/self/fd"))
        def abort(_frame):
            raise RuntimeError("SIMULATED_PRE_FSYNC_FAILURE")
        with pytest.raises(RuntimeError,match="SIMULATED_PRE_FSYNC_FAILURE"):
            inspect_trial_sender_with_held_commit(
                a,test_expected_uid=os.geteuid(),
                    test_expected_gid=os.getegid(),
                test_expected_cgroup=native_cgroup(),
                test_expected_unit=UNIT,test_commit_callback=abort,
            )
        assert len(os.listdir("/proc/self/fd"))==before


def test_invalid_callback_cannot_pretend_commit():
    a,b=socket.socketpair()
    with a,b:
        a.settimeout(2)
        a.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
        b.sendall(b'{"watch":true}\n')
        with pytest.raises(WireSenderRejected,match="TRIAL_CALLBACK_NOT_CALLABLE"):
            inspect_trial_sender_with_held_commit(
                a,test_expected_uid=os.geteuid(),
                    test_expected_gid=os.getegid(),
                test_expected_cgroup=native_cgroup(),
                test_expected_unit=UNIT,test_commit_callback=None,
            )


def test_production_wrapper_has_no_user_callback_and_no_root_success():
    from inspect import signature
    prod=signature(require_stage_wire_sender)
    assert set(prod.parameters)=={"connected_socket","run_id"}
    source=(ROOT/"scripts/ops/spot_v4_s8_p1_v2_t17_wire_sender_peer_attestation_20261014.py").read_text()
    once=(ROOT/"scripts/ops/spot_v4_s8_p1_stage_v2_natural_once_20261013.py").read_text()
    assert "trial_commit_callback(result)" in source
    assert "pidfd_held_through_trial_callback" in source
    assert "root_commit_authorized" in source
    assert "UNATTRIBUTED_V2_TRANSITION_WATCH_ONLY" in once
    assert "return 0" not in once
