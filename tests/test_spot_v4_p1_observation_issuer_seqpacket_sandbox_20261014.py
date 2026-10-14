"""Actual kernel SOCK_SEQPACKET 3-response-body transport; no root/Stage."""
from __future__ import annotations
from copy import deepcopy
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import threading

import pytest
from test_spot_v4_p1_observation_market_issuer_body_frames_20261014 import (
    capture, CHALLENGE,
)
from test_spot_v4_stage_v2_g211_closed_binance_kline_integrity_20261014 import (ASOF, raw_pages)
from scripts.ops.spot_v4_p1_observation_issuer_seqpacket_sandbox_v1_20261014 import (
    _sandbox_listener_nonroot, _read_three_frames_test_only,
    IssuerWireRejected, SOCKET_BASENAME,
)

SENDER = r"""
import json,socket,sys
frames=json.load(open(sys.argv[2]))
sock=socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET)
sock.settimeout(3)
sock.connect(sys.argv[1])
ready=sock.recv(128)
assert ready==b"READY:"+frames["1h"]["run_challenge_sha256"].encode()+b"\n",repr(ready)
for tf in ("1h","4h","1d"):
    sock.sendall((json.dumps(frames[tf],sort_keys=True,separators=(",",":"))+"\n").encode())
try:
    reply=sock.recv(100)
    if reply==b"OK\n":
        print("RECEIVED_OK")
except OSError:
    pass
sock.close()
"""


def current_cgroup():
    raw=Path("/proc/self/cgroup").read_text()
    assert raw.startswith("0::")
    return raw.strip()[3:]


def interact(tmp_path, frames, *, mutate=None, scope=None):
    copies=deepcopy(frames)
    if mutate:
        mutate(copies)
    stored=tmp_path/"frames.json"
    stored.write_text(json.dumps(copies))
    parent=tmp_path/"private"
    parent.mkdir(mode=0o700)
    parent.chmod(0o700)
    options={
        "expected_uid": os.geteuid(), "expected_gid": os.getegid(),
        "expected_cgroup": current_cgroup(),
        "expected_executable": os.readlink("/proc/self/exe"),
        "challenge_sha256": CHALLENGE,
        "symbol": "TESTUSDT", "market_data_as_of": ASOF,
    }
    if scope:
        options.update(scope)
    collected=[]
    with _sandbox_listener_nonroot(parent) as server:
        def worker():
            try:
                with server.accept()[0] as conn:
                    collected.append(_read_three_frames_test_only(conn, **options))
            except BaseException as exc:
                collected.append(exc)
        thread=threading.Thread(target=worker,daemon=True)
        thread.start()
        child=subprocess.run(
            [sys.executable,"-c",SENDER,str(parent/SOCKET_BASENAME),str(stored)],
            capture_output=True,text=True,timeout=10)
        thread.join(timeout=7)
        assert not thread.is_alive()
    assert not (parent/SOCKET_BASENAME).exists()
    assert len(collected)==1
    return collected[0], child


def test_real_kernel_socket_three_original_binance_response_frames(capture,tmp_path):
    frames,_=capture
    assert all(len(json.dumps(frames[tf]).encode())>16384
               for tf in ("1h","4h","1d"))
    r,child=interact(tmp_path,frames)
    assert isinstance(r,dict),(type(r).__name__,str(r),child.stderr)
    assert child.returncode==0,child.stderr
    assert child.stdout.strip()=="RECEIVED_OK"
    assert r["frame_count"]==3
    assert r["status"]=="SANDBOX_KERNEL_ISSUER_FRAMES_CONTENT_MATCH_ONLY"
    assert r["kernel_connection_peer_uid"]==os.geteuid()
    assert r["kernel_connection_peer_gid"]==os.getegid()
    assert r["kernel_connection_peer_pid"]!=os.getpid()
    assert r["socket_origin_pidfd_held_through_read"] is True
    for key in ("immutable_release_sha_authenticated",
                "trusted_root_issuer_authenticated",
                "root_native_htf_rebuilt",
                "root_stage_fact_rebuilt", "root_prior_ledger_verified",
                "root_committed_receipt_signed",
                "runtime_acceptance_authorized"):
        assert r[key] is False
    assert r["decision_authority"]=="NONE"


@pytest.mark.parametrize("scope", [
    {"expected_cgroup":"/system.slice/attacker.service"},
    {"expected_executable":"/usr/bin/false"},
])
def test_real_sender_wrong_cgroup_or_executable_fails_closed(capture,tmp_path,scope):
    r,_=interact(tmp_path,capture[0],scope=scope)
    assert isinstance(r,IssuerWireRejected)
    assert "ISSUER_" in str(r)


def test_invalid_response_digest_over_socket_is_denied(capture,tmp_path):
    def mutate(f):
        f["4h"]["decoded_http_body_sha256"]="f"*64
    r,_=interact(tmp_path,capture[0],mutate=mutate)
    assert isinstance(r,IssuerWireRejected)


def test_future_or_wrong_root_challenge_denied_on_socket(capture,tmp_path):
    r,_=interact(tmp_path,capture[0],scope={"challenge_sha256":"f"*64})
    assert isinstance(r,IssuerWireRejected)


def test_frame_reordering_detected(capture,tmp_path):
    def swap(f):
        f["1h"],f["4h"]=f["4h"],f["1h"]
    r,_=interact(tmp_path,capture[0],mutate=swap)
    assert isinstance(r,IssuerWireRejected)


def test_no_root_socket_listener(monkeypatch,tmp_path):
    from scripts.ops import spot_v4_p1_observation_issuer_seqpacket_sandbox_v1_20261014 as mod
    parent=tmp_path/"private"
    parent.mkdir(mode=0o700)
    monkeypatch.setattr(mod.os,"geteuid",lambda:0)
    with pytest.raises(IssuerWireRejected,match="REFUSES_ROOT"):
        with mod._sandbox_listener_nonroot(parent): pass
    assert not (parent/SOCKET_BASENAME).exists()


def test_symlink_socket_name_cannot_replace_existing_file(tmp_path):
    private=tmp_path/"private"
    private.mkdir(mode=0o700)
    target=tmp_path/"untouched"
    target.write_text("KEEP")
    (private/SOCKET_BASENAME).symlink_to(target)
    with pytest.raises(IssuerWireRejected,match="ALREADY_EXISTS"):
        with _sandbox_listener_nonroot(private): pass
    assert target.read_text()=="KEEP"


def test_nonprivate_socket_parent_rejected(tmp_path):
    private=tmp_path/"private"
    private.mkdir(mode=0o755)
    with pytest.raises(IssuerWireRejected,match="PARENT_NOT_PRIVATE"):
        with _sandbox_listener_nonroot(private): pass


def test_no_root_side_effects_in_source():
    root=Path(__file__).resolve().parents[1]
    source=(root/"scripts/ops/spot_v4_p1_observation_issuer_seqpacket_sandbox_v1_20261014.py").read_text()
    assert "SO_PASSCRED" in source and "SCM_CREDENTIALS" in source
    assert "_socket_peer_pidfd" in source and "recvmsg" in source
    assert "root_committed_receipt_signed" in source
    assert "os.fsync(" not in source
    assert "systemctl " not in source
    assert "os.O_WRONLY" not in source


def test_inherited_connected_fd_child_writer_is_not_authenticated_sender(capture,tmp_path):
    frames,_=capture
    parent=tmp_path/"private"
    parent.mkdir(mode=0o700)
    out=[]
    with _sandbox_listener_nonroot(parent) as listener:
        client=socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET)
        client.settimeout(3)
        try:
            client.connect(str(parent/SOCKET_BASENAME))
            def worker():
                try:
                    with listener.accept()[0] as conn:
                        out.append(_read_three_frames_test_only(
                            conn, expected_uid=os.geteuid(),
                            expected_gid=os.getegid(),
                            expected_cgroup=current_cgroup(),
                            expected_executable=os.readlink("/proc/self/exe"),
                            challenge_sha256=CHALLENGE,
                            symbol="TESTUSDT", market_data_as_of=ASOF))
                except BaseException as exc:
                    out.append(exc)
            thread=threading.Thread(target=worker,daemon=True)
            thread.start()
            # SO_PEERCRED binds the parent connector, but the child writes
            # over the inherited FD. SCM_CREDENTIALS must identify the child.
            assert client.recv(128)==b"READY:"+CHALLENGE.encode()+b"\n"
            payload=(json.dumps(frames["1h"],separators=(",",":"))+"\n").encode()
            frame=tmp_path/"first.bin"
            frame.write_bytes(payload)
            result=subprocess.run([
                sys.executable,"-c",
                "import os,sys;os.write(int(sys.argv[1]),open(sys.argv[2],'rb').read())",
                str(client.fileno()), str(frame),
            ],pass_fds=(client.fileno(),),capture_output=True,text=True,timeout=5)
            assert result.returncode==0,result.stderr
            thread.join(timeout=5)
            assert not thread.is_alive()
            assert len(out)==1
            assert isinstance(out[0],IssuerWireRejected)
            assert "ISSUER_ACTUAL_SENDER_NOT_PEER" in str(out[0])
        finally:
            client.close()


def test_oversize_seqpacket_frame_is_denied(capture,tmp_path):
    def mutate(f):
        # A single packet just over the bound must never be partly parsed.
        f["1h"]["decoded_http_body_b64"]="a"*201000
    r,_=interact(tmp_path,capture[0],mutate=mutate)
    assert isinstance(r,IssuerWireRejected)
