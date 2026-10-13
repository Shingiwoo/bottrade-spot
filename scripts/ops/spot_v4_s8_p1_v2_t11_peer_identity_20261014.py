"""T11 source-only kernel peer identity reader, NOT a Stage writer attestor.

A future root supervisor may use this as one precondition. SO_PEERCRED binds
the socket connection peer (connect time), NOT fsynced Stage V2 file writes.
Never sign a client's asserted receipt ids based on this evidence alone.
No root operations, state writes, service actions, network or signing.
"""
from __future__ import annotations

import os
from pathlib import Path
import re
import select
import socket
import stat
import struct
from typing import Any

EXPECTED_UID = 979
RUN_RE = re.compile(r"[A-Za-z0-9_-]{16,48}\Z")
CRED = struct.Struct("=iii")
MAX_PROC_FILE = 8192


class PeerIdentityRejected(ValueError):
    """Peer kernel identity is absent, unstable, spoofed, or out of scope."""


def parse_proc_stat(raw: bytes, pid: int) -> int:
    """Linux proc stat field 22 is starttime; comm may contain ')' or spaces."""
    if not isinstance(raw, bytes) or len(raw) > MAX_PROC_FILE or b"\x00" in raw:
        raise PeerIdentityRejected("MALFORMED_PROC_STAT")
    try:
        value=raw.decode("ascii").strip()
        header, mark, tail=value.partition(" (")
        # rpartition is required; process comm can itself contain ') '.
        comm, closer, fields=tail.rpartition(") ")
        if (mark != " (" or closer != ") " or header != str(pid)
                or not comm or not comm.isprintable()):
            raise PeerIdentityRejected("MALFORMED_PROC_STAT")
        parts=fields.split()  # Linux stat field 3 begins here
        if len(parts) < 20 or parts[0] in ("Z", "X", "x"):
            raise PeerIdentityRejected("DEAD_OR_TRUNCATED_PROC_STAT")
        start=parts[19]  # starttime: field 22 minus field 3
        if not start.isascii() or not start.isdecimal():
            raise PeerIdentityRejected("MALFORMED_START_TICKS")
        ticks=int(start)
        if ticks <= 0:
            raise PeerIdentityRejected("INVALID_START_TICKS")
        return ticks
    except (UnicodeDecodeError, ValueError, OverflowError) as exc:
        if isinstance(exc, PeerIdentityRejected):
            raise
        raise PeerIdentityRejected("MALFORMED_PROC_STAT") from exc


def parse_proc_cgroup(raw: bytes, expected_cgroup: str) -> None:
    """Strict cgroup-v2-only identity; no substring/ancestor acceptance."""
    try:
        value=raw.decode("ascii")
    except UnicodeDecodeError as exc:
        raise PeerIdentityRejected("NONASCII_CGROUP") from exc
    if (len(raw) > MAX_PROC_FILE or "\x00" in value
            or value.strip().splitlines() != ["0::"+expected_cgroup]):
        raise PeerIdentityRejected("WRONG_CGROUP")


def parse_proc_status_uid(raw: bytes, expected_uid: int) -> None:
    """No setuid transition between socket creation and attestation."""
    try:
        lines=raw.decode("ascii").splitlines()
    except UnicodeDecodeError as exc:
        raise PeerIdentityRejected("NONASCII_PROC_STATUS") from exc
    vals=[line.split()[1:] for line in lines if line.startswith("Uid:")]
    if (len(raw) > MAX_PROC_FILE or len(vals) != 1
            or len(vals[0]) != 4
            or not all(v.isdecimal() and int(v)==expected_uid for v in vals[0])):
        raise PeerIdentityRejected("CURRENT_UID_MISMATCH")


def _read_proc_at(dirfd: int, name: str) -> bytes:
    fd=os.open(name, os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC, dir_fd=dirfd)
    try:
        data=os.read(fd, MAX_PROC_FILE+1)
    finally:
        os.close(fd)
    if len(data) > MAX_PROC_FILE:
        raise PeerIdentityRejected("PROC_FILE_OVERSIZE")
    return data


def inspect_connected_stage_peer(
    connected_socket: socket.socket, *,
    run_id: str, expected_uid: int=EXPECTED_UID,
    proc_root: Path=Path("/proc"),
) -> dict[str, Any]:
    """Inspect kernel socket peer and a stable proc identity; never authorize.

    Peer PID is pinned via pidfd_open. A pidfd opened after connection does
    not cryptographically prove a writer created an unrelated disk receipt.
    Caller must independently attest exact authorized release and fsynced V2
    writer receipt before signing a T10 proof. No such signer exists here.

    proc_root is injectable ONLY for synthetic tests. Production reviewers
    must hardcode trusted /proc and verify procfs mount provenance.
    """
    if not isinstance(run_id,str) or not RUN_RE.fullmatch(run_id):
        raise PeerIdentityRejected("INVALID_RUN_ID")
    if type(expected_uid) is not int or not 0 < expected_uid < 65536:
        raise PeerIdentityRejected("INVALID_EXPECTED_UID")
    if (connected_socket.family != socket.AF_UNIX
            or connected_socket.type & socket.SOCK_STREAM != socket.SOCK_STREAM):
        raise PeerIdentityRejected("NOT_CONNECTED_UNIX_STREAM")
    try:
        data=connected_socket.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,CRED.size)
        if len(data) != CRED.size:
            raise PeerIdentityRejected("INVALID_PEERCRED_LENGTH")
        pid,uid,gid=CRED.unpack(data)
    except (OSError,struct.error) as exc:
        raise PeerIdentityRejected("PEERCRED_UNAVAILABLE") from exc
    if pid <= 1 or uid != expected_uid or gid < 0:
        raise PeerIdentityRejected("PEER_UID_PID_MISMATCH")
    unit="spot-p1-stage-v2-"+run_id.lower()+".service"
    required_cgroup="/system.slice/"+unit
    # A trustworthy signer must also check that the socket peer really
    # belongs to the reviewed immutable transient. Cgroup alone is not
    # immutable process provenance, and this function does not claim it is.
    pidfd=-1
    dfd=-1
    try:
        if not hasattr(os,"pidfd_open"):
            raise PeerIdentityRejected("PIDFD_UNAVAILABLE")
        pidfd=os.pidfd_open(pid,0)
        dfd=os.open(str(proc_root / str(pid)),
                    os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
        meta=os.fstat(dfd)
        if not stat.S_ISDIR(meta.st_mode):
            raise PeerIdentityRejected("PROC_PEER_DIRECTORY_UNTRUSTED")
        first=parse_proc_stat(_read_proc_at(dfd,"stat"),pid)
        parse_proc_cgroup(_read_proc_at(dfd,"cgroup"),required_cgroup)
        parse_proc_status_uid(_read_proc_at(dfd,"status"),expected_uid)
        second=parse_proc_stat(_read_proc_at(dfd,"stat"),pid)
        if first != second:
            raise PeerIdentityRejected("PEER_STARTTIME_CHANGED")
        watcher=select.poll()
        watcher.register(pidfd, select.POLLIN|select.POLLHUP|select.POLLERR)
        if watcher.poll(0):
            raise PeerIdentityRejected("PEER_EXITED")
    except OSError as exc:
        raise PeerIdentityRejected("KERNEL_PROC_PROVENANCE_UNAVAILABLE") from exc
    finally:
        if dfd >= 0: os.close(dfd)
        if pidfd >= 0: os.close(pidfd)
    return {
        "attested_peer_uid":uid,
        "attested_peer_pid":pid,
        "attested_peer_start_ticks":second,
        "attested_peer_cgroup":required_cgroup,
        "systemd_unit":unit,
    }
