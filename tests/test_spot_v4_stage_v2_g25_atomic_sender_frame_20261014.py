"""Real kernel AF_UNIX SOCK_SEQPACKET sender atomicity / transport gate."""
from __future__ import annotations

import os
from pathlib import Path
import socket
import subprocess
import sys

import pytest

from scripts.ops.spot_v4_s8_p1_v2_t17_wire_sender_peer_attestation_20261014 import (
    inspect_trial_seqpacket_frame, WireSenderRejected, require_stage_wire_sender,
)

UNIT="spot-p1-stage-v2-g25-sandbox-only.service"


def cgroup():
    lines=Path("/proc/self/cgroup").read_text().strip().splitlines()
    assert len(lines)==1 and lines[0].startswith("0::")
    return lines[0][3:]


def check(s):
    return inspect_trial_seqpacket_frame(
        s,test_expected_uid=os.geteuid(),
        test_expected_gid=os.getegid(),
        test_expected_cgroup=cgroup(),test_expected_unit=UNIT,
    )


def test_real_seqpacket_message_exact_one_sender():
    a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
    with a,b:
        a.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
        b.sendall(b'{"authority":"NONE","event":"CLOSED_1H"}\n')
        p=check(a)
        assert p["request"]["event"]=="CLOSED_1H"
        assert p["wire_sender_matches_connection"] is True
        assert p["root_commit_authorized"] is False


def test_two_sender_fragments_are_two_messages_not_a_single_valid_receipt():
    # Original connected peer sends one partial packet. A child inherits FD
    # and sends the rest. Kernel preserves packet framing and creds per packet.
    a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
    with a,b:
        a.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
        b.sendall(b'{"model":')
        child=subprocess.run([
            sys.executable,"-c",
            "import os,sys; os.write(int(sys.argv[1]),bytes([48,125,10]))",
            str(b.fileno()),
        ],pass_fds=(b.fileno(),),capture_output=True,text=True,timeout=3)
        assert child.returncode==0,child.stderr
        with pytest.raises(WireSenderRejected,match="INVALID_SINGLE_FRAME"):
            check(a)


def test_stream_socket_rejected_by_seqpacket_preflight():
    a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_STREAM)
    with a,b:
        a.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
        b.sendall(b'{"fake":1}\n')
        with pytest.raises(WireSenderRejected,match="UNTRUSTED_UNIX_SOCKET_TYPE"):
            check(a)


def test_production_entrypoint_refuses_stream_before_any_uid_claim():
    a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_STREAM)
    with a,b:
        with pytest.raises(WireSenderRejected,match="UNTRUSTED_UNIX_SOCKET_TYPE"):
            require_stage_wire_sender(a,run_id="stage_v2_g25_test_20261014")


def test_second_packet_does_not_authorize_second_native_commit():
    # One connection/one accepted packet: sender cannot concatenate receipts
    # by sending two packets, unlike unframed SOCK_STREAM byte streams.
    a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
    with a,b:
        a.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
        b.sendall(b'{"request":1}\n')
        b.sendall(b'{"request":2}\n')
        got=check(a)
        assert got["request"]=={"request":1}
        assert a.recv(4096)==b'{"request":2}\n'
        assert got["pidfd_held_through_commit"] is False
