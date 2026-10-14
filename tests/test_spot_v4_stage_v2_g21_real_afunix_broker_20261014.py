"""G2.1 actual pathname socket, separate sender OS process, no storage writes."""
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

from scripts.ops.spot_v4_s8_p1_g21_afunix_broker_20261014 import (
    _bound_sandbox_listener,_handle_one_sandbox_connection,
    TransportBrokerRejected,STATUS,
)
from test_spot_v4_stage_v2_t15_broker_transaction_core_20261014 import (
    fixture as t15_fixture, seal, RUN_ID, RESERVATION,
)

ROOT=Path(__file__).resolve().parents[1]

@pytest.fixture(autouse=True)
def synthetic_source_marker(monkeypatch):
    import screener_v33.spot_v4.stage_episode_transition_writer_v2 as writer
    monkeypatch.setattr(writer,"_operator_approved",lambda *args:True)


def cgroup():
    lines=Path("/proc/self/cgroup").read_text().strip().splitlines()
    assert len(lines)==1 and lines[0].startswith("0::")
    return lines[0][3:]


def prepare(tmp_path):
    root,release,peer,request=t15_fixture(tmp_path)
    # Kernel socket interface accepts T15 envelope, but never writes it.
    return root,release,peer,request


def scope(release):
    return dict(
        test_expected_uid=os.geteuid(),
        test_expected_gid=os.getegid(),
        test_expected_cgroup=cgroup(),
        test_expected_unit="spot-g21-sandbox-test.service",
        trusted_run_id=RUN_ID,
        trusted_source_sha=release,
        trusted_reservation_sha256=RESERVATION,
    )


def interact(root,peer,release,request,*,wire=None,scope_override=None):
    parent=root.parents[1]/"s"
    parent.mkdir(mode=0o700)
    os.chmod(parent,0o700)
    options=scope(release)
    if scope_override:
        options.update(scope_override)
    stored=root/"stage_episode_continuity_v2.jsonl"
    before=stored.read_bytes()
    with _bound_sandbox_listener(parent=parent) as server:
        collected=[]
        def work():
            try:collected.append(_handle_one_sandbox_connection(server,**options))
            except BaseException as e:collected.append(e)
        th=threading.Thread(target=work,daemon=True)
        th.start()
        payload=(json.dumps(request,sort_keys=True,separators=(",",":"))+"\n").encode() if wire is None else wire
        payload_path=root/"frame.bin"
        payload_path.write_bytes(payload)
        script=(
            "import socket,sys,json; "
            "s=socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET); "
            "s.settimeout(3);s.connect(sys.argv[1]); "
            "s.sendall(open(sys.argv[2],'rb').read()); "
            "print(s.recv(4096).decode());s.close()"
        )
        try:
            child=subprocess.run(
                [sys.executable,"-c",script,str(parent/"g21-broker.sock"),str(payload_path)],
                capture_output=True,text=True,timeout=5,
            )
            th.join(timeout=4)
            assert not th.is_alive()
            assert len(collected)==1
            if isinstance(collected[0],BaseException):
                raise collected[0]
            if child.returncode==0:
                outbound=json.loads(child.stdout)
                assert outbound==collected[0]
            elif collected[0].get("status")=="TRANSPORT_REJECTED_FAIL_CLOSED":
                # A peer rejected BEFORE recvmsg on SOCK_SEQPACKET may make
                # the client's send/recv see ECONNRESET. The handler still
                # must have rejected it, with no native receipt append.
                assert "ConnectionResetError" in child.stderr or "BrokenPipeError" in child.stderr
            else:
                raise AssertionError(child.stderr)
            assert stored.read_bytes()==before
            return collected[0]
        finally:
            if th.is_alive():
                server.close()
                th.join(timeout=2)
    assert not (parent/"g21-broker.sock").exists()


def test_real_subprocess_connects_to_actual_afunix_listener(tmp_path):
    root,release,peer,request=prepare(tmp_path)
    result=interact(root,peer,release,request)
    assert result["status"]==STATUS
    assert result["transport_kernel_verified"] is True
    assert result["observed_peer_uid"]==os.geteuid()
    assert result["observed_peer_gid"]==os.getegid()
    assert result["observed_peer_pid"]!=os.getpid()
    assert result["transaction_id"]==request["transaction_id"]
    assert result["native_receipt_append_authorized"] is False
    assert result["reservation_consumed"] is False
    assert result["root_signer_enabled"] is False
    assert result["execution_effect"]=="NONE"


@pytest.mark.parametrize("mutation",[
    "spoof_peer","wrong_source","wrong_run","wrong_token",
    "order_effect","nested_ready","nested_be","bad_digest","duplicate_key",
])
def test_untrusted_wire_request_is_denied_without_disk_effect(tmp_path,mutation):
    root,release,peer,request=prepare(tmp_path)
    value=deepcopy(request)
    wire=None
    if mutation=="spoof_peer":
        value["attested_peer_uid"]=979
        value["attested_peer_pid"]=123
        seal(value)
    elif mutation=="wrong_source":
        value["source_sha"]="b"*40
        seal(value)
    elif mutation=="wrong_run":
        value["run_id"]="untrusted_run_name_for_server"
        seal(value)
    elif mutation=="wrong_token":
        value["reservation_sha256"]="f"*64
        seal(value)
    elif mutation=="order_effect":
        value["execution_effect"]="ORDER"
        seal(value)
    elif mutation=="nested_ready":
        value["native_receipt"]["ready_mutation"]=True
        seal(value)
    elif mutation=="nested_be":
        value["native_receipt"]["be_mutation"]=True
        seal(value)
    elif mutation=="bad_digest":
        value["transaction_id"]="a"*64
    elif mutation=="duplicate_key":
        wire=(json.dumps(request)[:-1]+',"authority":"LIVE"}\n').encode()
    result=interact(root,peer,release,value,wire=wire)
    assert result["status"]=="TRANSPORT_REJECTED_FAIL_CLOSED"
    assert result["native_receipt_append_authorized"] is False
    assert result["root_signer_enabled"] is False


def test_kernel_sender_uid_mismatch_denied(tmp_path):
    root,release,peer,request=prepare(tmp_path)
    result=interact(root,peer,release,request,scope_override={"test_expected_uid":os.geteuid()+1})
    assert result["status"]=="TRANSPORT_REJECTED_FAIL_CLOSED"
    assert "PEER_CONNECT_IDENTITY_MISMATCH" in result["reason"]


def test_kernel_sender_gid_mismatch_denied(tmp_path):
    root,release,peer,request=prepare(tmp_path)
    result=interact(root,peer,release,request,scope_override={"test_expected_gid":os.getegid()+1})
    assert result["status"]=="TRANSPORT_REJECTED_FAIL_CLOSED"


def test_kernel_process_cgroup_mismatch_denied(tmp_path):
    root,release,peer,request=prepare(tmp_path)
    result=interact(root,peer,release,request,scope_override={
        "test_expected_cgroup":"/system.slice/untrusted.service"})
    assert result["status"]=="TRANSPORT_REJECTED_FAIL_CLOSED"


def test_inherited_connected_socket_sent_by_other_pid_is_denied(tmp_path):
    root,release,peer,request=prepare(tmp_path)
    parent=tmp_path/"s"
    parent.mkdir(mode=0o700)
    with _bound_sandbox_listener(parent=parent) as listener:
        # Parent connects; child actually writes via inherited descriptor.
        # SO_PEERCRED PID is parent; SCM_CREDENTIALS PID must be the child.
        client=socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET)
        client.settimeout(3)
        try:
            client.connect(str(parent/"g21-broker.sock"))
            output=[]
            options=scope(release)
            def server_work():
                output.append(_handle_one_sandbox_connection(listener,**options))
            th=threading.Thread(target=server_work,daemon=True)
            th.start()
            payload=(json.dumps(request,sort_keys=True,separators=(",",":"))+"\n").encode()
            frame=tmp_path/"childframe.bin"
            frame.write_bytes(payload)
            script=("import os,sys; "
                    "f=open(sys.argv[2],'rb'); "
                    "os.write(int(sys.argv[1]),f.read()); f.close()")
            result=subprocess.run([
                sys.executable,"-c",script,str(client.fileno()),str(frame)
            ],pass_fds=(client.fileno(),),capture_output=True,text=True,timeout=3)
            assert result.returncode==0,result.stderr
            th.join(timeout=4)
            assert not th.is_alive()
            assert len(output)==1
            assert output[0]["status"]=="TRANSPORT_REJECTED_FAIL_CLOSED"
            assert "WIRE_SENDER_NOT_CONNECTED_PEER" in output[0]["reason"]
            assert output[0]["native_receipt_append_authorized"] is False
        finally:
            client.close()


def test_oversize_frame_denied_with_no_native_write(tmp_path):
    root,release,peer,request=prepare(tmp_path)
    result=interact(root,peer,release,request,
                    wire=b"X"*16400+b"\n")
    assert result["status"]=="TRANSPORT_REJECTED_FAIL_CLOSED"
    assert result["native_receipt_append_authorized"] is False


def test_symlink_listener_name_does_not_unlink_target(tmp_path):
    parent=tmp_path/"private"
    parent.mkdir(mode=0o700)
    target=tmp_path/"untouched"
    target.write_text("KEEP")
    (parent/"g21-broker.sock").symlink_to(target)
    with pytest.raises(TransportBrokerRejected,match="SANDBOX_SOCKET_NAME_ALREADY_EXISTS"):
        with _bound_sandbox_listener(parent=parent):pass
    assert target.read_text()=="KEEP"


def test_world_readable_parent_cannot_start_listener(tmp_path):
    parent=tmp_path/"public"
    parent.mkdir(mode=0o755)
    with pytest.raises(TransportBrokerRejected,match="SANDBOX_PARENT_NOT_PRIVATE"):
        with _bound_sandbox_listener(parent=parent):pass
    assert not (parent/"g21-broker.sock").exists()


def test_existing_regular_file_not_replaced_by_bind(tmp_path):
    parent=tmp_path/"private"
    parent.mkdir(mode=0o700)
    f=parent/"g21-broker.sock"
    f.write_text("UNTOUCHED")
    with pytest.raises(TransportBrokerRejected,match="SANDBOX_SOCKET_NAME_ALREADY_EXISTS"):
        with _bound_sandbox_listener(parent=parent):pass
    assert f.read_text()=="UNTOUCHED"


def test_transport_code_cannot_create_root_service_or_append_native_ledger():
    source=(ROOT/"scripts/ops/spot_v4_s8_p1_g21_afunix_broker_20261014.py").read_text()
    assert "socket.AF_UNIX" in source
    assert "listener.bind" in source
    assert "listener.accept()" in source
    assert "inspect_trial_seqpacket_frame" in source
    assert "os.fsync(" not in source
    assert "os.O_WRONLY" not in source
    assert "systemctl " not in source
    assert "root_signer_enabled" in source
    assert "native_receipt_append_authorized" in source
    assert "TRANSPORT_REJECTED_FAIL_CLOSED" in source
