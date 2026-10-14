"""T17/G25 AF_UNIX kernel sender and packet provenance precondition.

Kernel SO_PEERCRED pins who connected. On inherited/passed sockets that
process need NOT be the sender. Read per-message SCM_CREDENTIALS via
SO_PASSCRED, require it match original SO_PEERCRED and SO_PEERPIDFD and
verified live /proc process generation.

Fixed Stage preflight now requires SOCK_SEQPACKET; legacy STREAM only for unit tests.
NO socket listener, root service, private key or Stage ledger write here.
Root broker also needs immutable executable + approved run + a sole-writer
durable append commit and issuer; this helper alone is NOT authentication
or a producer-to-receipt root attestation.
"""
from __future__ import annotations

import grp
import json
import os
from pathlib import Path
import select
import socket
import stat
import struct
from typing import Any, Callable

from scripts.ops.spot_v4_s8_p1_v2_t11_peer_identity_20261014 import (
    CRED, EXPECTED_UID, PeerIdentityRejected, RUN_RE, _read_proc_at,
    _socket_peer_pidfd, parse_proc_cgroup, parse_proc_stat,
    parse_proc_status_uid,
)

MAX_FRAME_BYTES = 16384
MAX_ANCILLARY = socket.CMSG_SPACE(CRED.size)


class WireSenderRejected(PeerIdentityRejected):
    """Sender not provably same process generation as connected peer."""


def _parse_proc_gid_status(raw: bytes, expected_gid: int) -> None:
    """Require all four Linux Gid process fields match kernel peer group."""
    try:
        lines=raw.decode("ascii").splitlines()
    except UnicodeDecodeError as exc:
        raise WireSenderRejected("NONASCII_PROC_GID_STATUS") from exc
    vals=[line.split()[1:] for line in lines if line.startswith("Gid:")]
    if (len(raw)>8192 or len(vals)!=1 or len(vals[0])!=4
            or any(not v.isdecimal() or int(v)!=expected_gid for v in vals[0])):
        raise WireSenderRejected("CURRENT_GID_MISMATCH")


def _unique_fields(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result={}
    for key,value in pairs:
        if key in result:
            raise WireSenderRejected("DUPLICATE_WIRE_JSON_KEY")
        result[key]=value
    return result


def _reject_non_json_number(_: str) -> None:
    raise WireSenderRejected("NON_STANDARD_WIRE_JSON_NUMBER")


def _read_verified_frame(
    connected_socket: socket.socket, *,
    expected_uid: int,
    expected_gid: int,
    expected_cgroup: str,
    expected_unit: str,
    proc_root: Path,
    trial_commit_callback: Callable[[dict[str, Any]], None] | None=None,
    required_socket_type: int=socket.SOCK_STREAM,
) -> dict[str, Any]:
    """Test-injectable expected values, never use with caller-supplied identity.

    The caller MUST hold a trusted connected AF_UNIX socket; production must
    pin kernel procfs and pass only reviewed UID979/cgroup/run context.
    """
    if required_socket_type not in (socket.SOCK_STREAM,socket.SOCK_SEQPACKET):
        raise WireSenderRejected("INVALID_REQUIRED_SOCKET_KIND")
    if (connected_socket.family != socket.AF_UNIX
            or (connected_socket.type & 0xF) != required_socket_type):
        raise WireSenderRejected("UNTRUSTED_UNIX_SOCKET_TYPE")
    if type(expected_uid) is not int or not 0 < expected_uid < 65536:
        raise WireSenderRejected("INVALID_EXPECTED_UID")
    if type(expected_gid) is not int or not 0 <= expected_gid < 65536:
        raise WireSenderRejected("INVALID_EXPECTED_GID")
    if not isinstance(expected_cgroup, str) or not expected_cgroup.startswith("/"):
        raise WireSenderRejected("INVALID_EXPECTED_CGROUP")
    if not isinstance(expected_unit, str) or not expected_unit.endswith(".service"):
        raise WireSenderRejected("INVALID_EXPECTED_UNIT")
    try:
        raw=connected_socket.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,CRED.size)
        if len(raw)!=CRED.size:
            raise WireSenderRejected("INVALID_PEERCRED_LENGTH")
        pid,uid,gid=CRED.unpack(raw)
    except (OSError,struct.error) as exc:
        raise WireSenderRejected("PEERCRED_UNAVAILABLE") from exc
    if pid<=1 or uid!=expected_uid or gid!=expected_gid:
        raise WireSenderRejected("PEER_CONNECT_IDENTITY_MISMATCH")
    pidfd=-1
    procfd=-1
    original_timeout=connected_socket.gettimeout()
    try:
        # A connected but silent peer may not pin a privileged worker forever.
        # Reject instead of waiting indefinitely for an untrusted frame.
        if original_timeout is None or original_timeout > 2.0:
            connected_socket.settimeout(2.0)
        pidfd=_socket_peer_pidfd(connected_socket,pid)
        procfd=os.open(str(proc_root / str(pid)),
                       os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
        if not stat.S_ISDIR(os.fstat(procfd).st_mode):
            raise WireSenderRejected("UNTRUSTED_PROC_PEER_DIRECTORY")
        start=parse_proc_stat(_read_proc_at(procfd,"stat"),pid)
        parse_proc_cgroup(_read_proc_at(procfd,"cgroup"),expected_cgroup)
        status_blob=_read_proc_at(procfd,"status")
        parse_proc_status_uid(status_blob,expected_uid)
        _parse_proc_gid_status(status_blob,expected_gid)
        watcher=select.poll()
        watcher.register(pidfd, select.POLLIN|select.POLLHUP|select.POLLERR)
        if watcher.poll(0):
            raise WireSenderRejected("PEER_EXITED_BEFORE_FRAME")
        # Important: getsockopt SO_PEERCRED alone cannot authenticate a sender
        # holding a stream FD inherited or received via SCM_RIGHTS.
        connected_socket.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
        data,ancillary,flags,_=connected_socket.recvmsg(
            MAX_FRAME_BYTES+1,MAX_ANCILLARY,
        )
        if flags & (socket.MSG_TRUNC|socket.MSG_CTRUNC):
            raise WireSenderRejected("FRAME_OR_CREDENTIALS_TRUNCATED")
        if (not data or len(data)>MAX_FRAME_BYTES or not data.endswith(b"\n")
                or data.count(b"\n")!=1 or b"\x00" in data):
            raise WireSenderRejected("INVALID_SINGLE_FRAME")
        if (len(ancillary)!=1 or ancillary[0][0]!=socket.SOL_SOCKET
                or ancillary[0][1]!=socket.SCM_CREDENTIALS
                or len(ancillary[0][2])!=CRED.size):
            raise WireSenderRejected("WIRE_SENDER_CREDENTIALS_MISSING")
        sender=CRED.unpack(ancillary[0][2])
        if sender!=(pid,uid,gid):
            raise WireSenderRejected("WIRE_SENDER_NOT_CONNECTED_PEER")
        again=parse_proc_stat(_read_proc_at(procfd,"stat"),pid)
        parse_proc_cgroup(_read_proc_at(procfd,"cgroup"),expected_cgroup)
        after_frame_status=_read_proc_at(procfd,"status")
        parse_proc_status_uid(after_frame_status,expected_uid)
        _parse_proc_gid_status(after_frame_status,expected_gid)
        if again!=start or watcher.poll(0):
            raise WireSenderRejected("PEER_IDENTITY_CHANGED_DURING_FRAME")
        try:
            value=json.loads(
                data[:-1],object_pairs_hook=_unique_fields,
                parse_constant=_reject_non_json_number,
            )
        except (UnicodeError,ValueError) as exc:
            if isinstance(exc, WireSenderRejected):
                raise
            raise WireSenderRejected("MALFORMED_WIRE_JSON") from exc
        if not isinstance(value,dict):
            raise WireSenderRejected("WIRE_PACKET_NOT_OBJECT")
        result = {
            "request":value,
            "observed_peer":{
                "attested_peer_uid":uid,
                "attested_peer_pid":pid,
                "attested_peer_start_ticks":again,
                "attested_peer_cgroup":expected_cgroup,
                "systemd_unit":expected_unit,
            },
            # Informational ONLY; peer pidfd is held across recv but closed
            # before return. A production broker must hold it through fsync.
            "wire_sender_matches_connection":True,
            "pidfd_held_through_commit":False,
            "root_signature":None,
            "root_commit_authorized":False,
            "execution_effect":"NONE",
        }
        if trial_commit_callback is not None:
            # Internal test ONLY: hold exact connected socket pidfd while
            # executing a caller-controlled synthetic disk commit. The
            # production wrapper has no callback argument and cannot grant
            # root proof based on arbitrary Python callback success.
            if not callable(trial_commit_callback):
                raise WireSenderRejected("TRIAL_CALLBACK_NOT_CALLABLE")
            if watcher.poll(0):
                raise WireSenderRejected("PEER_EXITED_BEFORE_TRIAL_COMMIT")
            trial_commit_callback(result)
            if watcher.poll(0):
                raise WireSenderRejected("PEER_EXITED_DURING_TRIAL_COMMIT")
            try:
                after_commit=parse_proc_stat(_read_proc_at(procfd,"stat"),pid)
                parse_proc_cgroup(_read_proc_at(procfd,"cgroup"),expected_cgroup)
                after_status=_read_proc_at(procfd,"status")
                parse_proc_status_uid(after_status,expected_uid)
                _parse_proc_gid_status(after_status,expected_gid)
            except (OSError, PeerIdentityRejected) as exc:
                raise WireSenderRejected("PEER_IDENTITY_INVALID_DURING_TRIAL_COMMIT") from exc
            if after_commit != start or watcher.poll(0):
                raise WireSenderRejected("PEER_EXITED_DURING_TRIAL_COMMIT")
            result["pidfd_held_through_trial_callback"]=True
            result["trial_callback_completed"]=True
            result["root_commit_authorized"]=False
        return result
    except PeerIdentityRejected as exc:
        if isinstance(exc, WireSenderRejected):
            raise
        raise WireSenderRejected(str(exc)) from exc
    except OSError as exc:
        raise WireSenderRejected("WIRE_KERNEL_PROVENANCE_UNAVAILABLE") from exc
    finally:
        if procfd>=0: os.close(procfd)
        if pidfd>=0: os.close(pidfd)
        try:
            connected_socket.settimeout(original_timeout)
        except OSError:
            pass


def inspect_trial_socket_frame(
    connected_socket: socket.socket, *,
    test_expected_uid: int,
    test_expected_gid: int,
    test_expected_cgroup: str,
    test_expected_unit: str,
) -> dict[str, Any]:
    """Unprivileged **test harness**; never use as production attestation."""
    return _read_verified_frame(
        connected_socket,expected_uid=test_expected_uid,
        expected_gid=test_expected_gid,
        expected_cgroup=test_expected_cgroup,
        expected_unit=test_expected_unit,proc_root=Path("/proc"),
    )


def inspect_trial_seqpacket_frame(
    connected_socket: socket.socket, *,
    test_expected_uid: int,
    test_expected_gid: int,
    test_expected_cgroup: str,
    test_expected_unit: str,
) -> dict[str, Any]:
    """TEST ONLY: one AF_UNIX SOCK_SEQPACKET is one atomic sender frame."""
    return _read_verified_frame(
        connected_socket,expected_uid=test_expected_uid,
        expected_gid=test_expected_gid,
        expected_cgroup=test_expected_cgroup,
        expected_unit=test_expected_unit,proc_root=Path("/proc"),
        required_socket_type=socket.SOCK_SEQPACKET,
    )


def inspect_trial_sender_with_held_commit(
    connected_socket: socket.socket, *,
    test_expected_uid: int,
    test_expected_gid: int,
    test_expected_cgroup: str,
    test_expected_unit: str,
    test_commit_callback: Callable[[dict[str, Any]], None],
    test_require_seqpacket: bool=False,
) -> dict[str, Any]:
    """Test-only pidfd lease through callback; NOT a production append broker.

    Caller-supplied test-only UID/cgroup and callback cannot be used as root
    origin or native Stage authorization. No signing and no service wiring.
    """
    if not callable(test_commit_callback):
        raise WireSenderRejected("TRIAL_CALLBACK_NOT_CALLABLE")
    return _read_verified_frame(
        connected_socket,expected_uid=test_expected_uid,
        expected_gid=test_expected_gid,
        expected_cgroup=test_expected_cgroup,expected_unit=test_expected_unit,
        proc_root=Path("/proc"),trial_commit_callback=test_commit_callback,
        required_socket_type=(
            socket.SOCK_SEQPACKET if test_require_seqpacket
            else socket.SOCK_STREAM
        ),
    )


def require_stage_wire_sender(
    connected_socket: socket.socket, *, run_id: str,
) -> dict[str, Any]:
    """Fixed-UID Stage preflight; NOT a privileged broker or release approval."""
    if not isinstance(run_id,str) or not RUN_RE.fullmatch(run_id):
        raise WireSenderRejected("INVALID_RUN_ID")
    unit="spot-p1-stage-v2-"+run_id.lower()+".service"
    try:
        expected_gid=grp.getgrnam("spotv4bs").gr_gid
    except KeyError as exc:
        raise WireSenderRejected("STAGE_GROUP_UNAVAILABLE") from exc
    return _read_verified_frame(
        connected_socket,expected_uid=EXPECTED_UID,
        expected_gid=expected_gid,
        expected_cgroup="/system.slice/"+unit,
        expected_unit=unit,proc_root=Path("/proc"),
        required_socket_type=socket.SOCK_SEQPACKET,
    )
