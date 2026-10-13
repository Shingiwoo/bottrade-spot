"""Synthetic/ephemeral socket test of T11 kernel peer reader, NEVER a signer."""
from __future__ import annotations

from importlib.util import module_from_spec, spec_from_file_location
from contextlib import contextmanager
import os
from pathlib import Path
import socket
import struct

import pytest

REPO=Path(__file__).resolve().parents[1]
SCRIPT=REPO/"scripts/ops/spot_v4_s8_p1_v2_t11_peer_identity_20261014.py"
RUN="stage_t11_20261014_01"


def load():
    spec=spec_from_file_location("p1_t11_peer",SCRIPT)
    m=module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


M=load()


@contextmanager
def pair():
    a,b=socket.socketpair()
    with a,b:
        yield a,b


def stat_row(pid, start=123456, comm="python ) fake with spaces", state="S"):
    return (f"{pid} ({comm}) {state} " + "1 "*18 +
            str(start) + " 1 "*30+"\n").encode()


def fixture_proc(tmp_path, pid, uid, *, start=123456):
    root=tmp_path/"proc"
    d=root/str(pid)
    d.mkdir(parents=True)
    (d/"stat").write_bytes(stat_row(pid,start=start))
    (d/"status").write_bytes(
        ("Name:\tpython\nUid:\t"+(" ".join([str(uid)]*4))+"\n").encode()
    )
    (d/"cgroup").write_text(
        "0::/system.slice/spot-p1-stage-v2-"+RUN+".service\n"
    )
    return root,d


class ClaimedSocket:
    def __init__(self,real, *, pid=None,uid=None,gid=None, mode=None):
        self.real=real
        self.family=socket.AF_UNIX
        self.type=socket.SOCK_STREAM if mode is None else mode
        self.claims=(os.getpid() if pid is None else pid,
                     os.getuid() if uid is None else uid,
                     os.getgid() if gid is None else gid)

    def getsockopt(self,*args):
        return struct.pack("=iii",*self.claims)


def check(peer, root, **kw):
    return M.inspect_connected_stage_peer(
        peer,run_id=RUN,expected_uid=os.getuid(),proc_root=root,**kw
    )


def test_socketpair_kernel_peer_matches_synthetic_cgroup_and_uid(tmp_path):
    pid,uid=os.getpid(),os.getuid()
    root,_=fixture_proc(tmp_path,pid,uid)
    with pair() as (local,connected):
        out=check(connected,root)
    assert out["attested_peer_uid"]==uid
    assert out["attested_peer_pid"]==pid
    assert out["attested_peer_start_ticks"]==123456
    assert out["attested_peer_cgroup"]=="/system.slice/spot-p1-stage-v2-"+RUN+".service"
    assert "mac_sha256" not in out
    assert "receipt_id" not in out


@pytest.mark.parametrize("raw",[
    b"not stat",
    b"1 (python) S 1 1\n",
    b"456 (fake) Z " + b"1 "*18 + b"700\n",
    b"456 (fake) S " + b"1 "*18 + b"0\n",
    b"456 (fake) S " + b"1 "*18 + b"qwerty\n",
    b"456 (bad) S "+b"1 "*18+b"123\x00\n",
    b"x"*8193,
])
def test_malformed_or_dead_proc_stat_fail_closed(raw):
    with pytest.raises(M.PeerIdentityRejected):
        M.parse_proc_stat(raw,456)


def test_proc_stat_handles_comm_parentheses_and_field22():
    assert M.parse_proc_stat(stat_row(456,144123,comm="(() ) noisy name"),456)==144123
    with pytest.raises(M.PeerIdentityRejected):
        M.parse_proc_stat(stat_row(457),456)


@pytest.mark.parametrize("data",[
    b"0::/system.slice/spot-p1-stage-v2-"+RUN.encode()+b".service/child\n",
    b"0::/system.slice/other.service\n",
    b"3:cpu:/system.slice/spot-p1-stage-v2-"+RUN.encode()+b".service\n",
    b"0::/system.slice/spot-p1-stage-v2-"+RUN.encode()+b".service\n0::/duplicate\n",
    b"0::/system.slice/spot-p1-stage-v2-"+RUN.encode()+b".service\x00\n",
])
def test_cgroup_must_match_exact_v2_single_entry(data):
    with pytest.raises(M.PeerIdentityRejected):
        M.parse_proc_cgroup(data,"/system.slice/spot-p1-stage-v2-"+RUN+".service")


@pytest.mark.parametrize("raw",[
    b"Uid:\t979\t979\t0\t979\n",
    b"Uid:\t979\t979\n",
    b"Name:\tprocess\n",
    b"Uid:\t979\t979\t979\t979\nUid:\t979\t979\t979\t979\n",
])
def test_uid_requires_four_identical_fields(raw):
    with pytest.raises(M.PeerIdentityRejected):
        M.parse_proc_status_uid(raw,979)


def test_connected_wrong_uid_or_pid_is_denied_even_when_fake_proc_ok(tmp_path):
    root,_=fixture_proc(tmp_path,os.getpid(),os.getuid())
    with pair() as (a,b):
        with pytest.raises(M.PeerIdentityRejected,match="PEER_UID_PID_MISMATCH"):
            check(ClaimedSocket(b,uid=os.getuid()+1),root)
        with pytest.raises(M.PeerIdentityRejected,match="PEER_UID_PID_MISMATCH"):
            check(ClaimedSocket(b,pid=1),root)


def test_wrong_actual_cgroup_or_mismatched_uid_is_denied(tmp_path):
    root,d=fixture_proc(tmp_path,os.getpid(),os.getuid())
    with pair() as (a,b):
        (d/"cgroup").write_text("0::/system.slice/another.service\n")
        with pytest.raises(M.PeerIdentityRejected,match="WRONG_CGROUP"):
            check(b,root)
        (d/"cgroup").write_text(
            "0::/system.slice/spot-p1-stage-v2-"+RUN+".service\n")
        (d/"status").write_text("Uid:\t0\t0\t0\t0\n")
        with pytest.raises(M.PeerIdentityRejected,match="CURRENT_UID_MISMATCH"):
            check(b,root)


def test_proc_stat_symlink_and_proc_pid_dir_symlink_denied(tmp_path):
    root,d=fixture_proc(tmp_path,os.getpid(),os.getuid())
    with pair() as (a,b):
        (d/"stat").unlink()
        (d/"stat").symlink_to("/proc/self/stat")
        with pytest.raises(M.PeerIdentityRejected,match="KERNEL_PROC_PROVENANCE_UNAVAILABLE"):
            check(b,root)
        (d/"stat").unlink()
        (d/"stat").write_bytes(stat_row(os.getpid()))
        other=tmp_path/"other"
        d.rename(other)
        d.symlink_to(other)
        with pytest.raises(M.PeerIdentityRejected,match="KERNEL_PROC_PROVENANCE_UNAVAILABLE"):
            check(b,root)


def test_peer_start_time_drift_between_two_reads_is_denied(tmp_path,monkeypatch):
    root,_=fixture_proc(tmp_path,os.getpid(),os.getuid())
    orig=M._read_proc_at
    counter={"stat":0}
    def drift(fd,name):
        if name=="stat":
            counter["stat"]+=1
            if counter["stat"]==2:
                return stat_row(os.getpid(),start=999999)
        return orig(fd,name)
    monkeypatch.setattr(M,"_read_proc_at",drift)
    with pair() as (a,b):
        with pytest.raises(M.PeerIdentityRejected,match="PEER_STARTTIME_CHANGED"):
            check(b,root)


def test_wrong_socket_type_or_run_format_denied(tmp_path):
    root,_=fixture_proc(tmp_path,os.getpid(),os.getuid())
    with pair() as (a,b):
        with pytest.raises(M.PeerIdentityRejected,match="NOT_CONNECTED_UNIX_STREAM"):
            check(ClaimedSocket(b,mode=socket.SOCK_DGRAM),root)
        with pytest.raises(M.PeerIdentityRejected,match="INVALID_RUN_ID"):
            M.inspect_connected_stage_peer(b,run_id="../../etc/passwd",expected_uid=os.getuid(),proc_root=root)
        with pytest.raises(M.PeerIdentityRejected,match="INVALID_EXPECTED_UID"):
            M.inspect_connected_stage_peer(b,run_id=RUN,expected_uid=True,proc_root=root)


def test_no_attestor_signer_or_live_issuer_in_source():
    s=SCRIPT.read_text()
    assert "def inspect_connected_stage_peer" in s
    assert "socket.SO_PEERCRED" in s
    assert "_socket_peer_pidfd" in s
    assert "os.pidfd_open(" not in s
    assert "os.O_NOFOLLOW" in s
    assert "hmac.new" not in s
    assert "subprocess.run" not in s
    one=(REPO/"scripts/ops/spot_v4_s8_p1_stage_v2_natural_once_20261013.py").read_text()
    assert "spot_v4_s8_p1_v2_t11_peer_identity" not in one
    assert "return 0" not in one
