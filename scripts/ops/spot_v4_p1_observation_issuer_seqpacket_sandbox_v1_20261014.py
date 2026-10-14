"""Nonroot AF_UNIX SEQPACKET integration of original Binance body frames.

Source-only SANDBOX TRIAL, NOT a deployable issuer, root verifier, signer
or P1 acceptance gate. Holds real kernel socket-origin PIDFD while reading
exactly three >16KiB body frames from ONE independently spawned OS process.
Does not claim that executable code/HTTPS origin is immutable or approved.
No root usage; never writes owner state, Stage, keys, markers or orders.
"""
from __future__ import annotations

from contextlib import contextmanager
import json
import os
from pathlib import Path
import select
import socket
import stat
import struct
from typing import Any, Mapping, Iterator

from scripts.ops.spot_v4_s8_p1_v2_t11_peer_identity_20261014 import (
    CRED, _socket_peer_pidfd, _read_proc_at,
    parse_proc_cgroup, parse_proc_stat, parse_proc_status_uid,
)
from scripts.ops.spot_v4_s8_p1_v2_t17_wire_sender_peer_attestation_20261014 import (
    _parse_proc_gid_status,
)
from scripts.ops.spot_v4_p1_observation_market_issuer_body_frames_v1_20261014 import (
    MAX_CANONICAL_FRAME_BYTES, IssuerBodyRejected,
    decode_issuer_body_frames_untrusted,
)

SOCKET_BASENAME = "issuer-body-trial.sock"
WIRE_MAX = MAX_CANONICAL_FRAME_BYTES + 1
ANC_SIZE = socket.CMSG_SPACE(CRED.size)
TIMEFRAMES = ("1h", "4h", "1d")


class IssuerWireRejected(ValueError):
    """Real socket peer/message identity or original market bodies invalid."""


@contextmanager
def _sandbox_listener_nonroot(parent: Path) -> Iterator[socket.socket]:
    """Use existing private nonroot directory; no production paths."""
    if os.geteuid() == 0:
        raise IssuerWireRejected("ISSUER_SOCKET_SANDBOX_REFUSES_ROOT")
    if not parent.is_absolute() or ".." in parent.parts or parent.is_symlink():
        raise IssuerWireRejected("ISSUER_SOCKET_UNTRUSTED_PARENT")
    st = parent.lstat()
    if (not stat.S_ISDIR(st.st_mode)
            or st.st_uid != os.geteuid()
            or stat.S_IMODE(st.st_mode) != 0o700):
        raise IssuerWireRejected("ISSUER_SOCKET_PARENT_NOT_PRIVATE")
    target = parent / SOCKET_BASENAME
    if target.exists() or target.is_symlink():
        raise IssuerWireRejected("ISSUER_SOCKET_ALREADY_EXISTS")
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    original = None
    try:
        sock.bind(str(target))
        original = target.lstat()
        if not stat.S_ISSOCK(original.st_mode):
            raise IssuerWireRejected("ISSUER_SOCKET_BIND_NOT_SOCKET")
        os.chmod(target, 0o600)
        sock.listen(1)
        sock.settimeout(4.0)
        yield sock
    finally:
        sock.close()
        if original is not None:
            try:
                current = target.lstat()
                if (stat.S_ISSOCK(current.st_mode)
                        and current.st_dev == original.st_dev
                        and current.st_ino == original.st_ino):
                    target.unlink()
            except FileNotFoundError:
                pass


def _read_three_frames_test_only(
    connection: socket.socket, *,
    expected_uid: int, expected_gid: int, expected_cgroup: str,
    expected_executable: str, challenge_sha256: str,
    symbol: str, market_data_as_of: str,
) -> dict[str, Any]:
    """Real kernel transport experiment. ALL caller identities are TEST ONLY.

    Root production must obtain expected user, immutable executable, cgroup,
    issued nonce and time from ROOT-OWNED reviewed one-shot approval, never
    from the untrusted peer or externally supplied parameters as here.
    """
    if os.geteuid() == 0:
        raise IssuerWireRejected("ISSUER_WIRE_SANDBOX_REFUSES_ROOT")
    if (connection.family != socket.AF_UNIX
            or (connection.type & 0xF) != socket.SOCK_SEQPACKET
            or type(expected_uid) is not int or type(expected_gid) is not int
            or expected_uid != os.geteuid() or expected_gid != os.getegid()
            or not isinstance(expected_cgroup, str)
            or not expected_cgroup.startswith("/")
            or not isinstance(expected_executable, str)
            or not expected_executable.startswith("/")):
        raise IssuerWireRejected("ISSUER_WIRE_TEST_CONTEXT_INVALID")
    kernel = connection.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, CRED.size)
    if len(kernel) != CRED.size:
        raise IssuerWireRejected("ISSUER_PEERCRED_SIZE_INVALID")
    pid, uid, gid = CRED.unpack(kernel)
    if pid <= 1 or (uid, gid) != (expected_uid, expected_gid):
        raise IssuerWireRejected("ISSUER_CONNECT_PEER_MISMATCH")
    pidfd = -1
    procfd = -1
    original_timeout = connection.gettimeout()
    try:
        pidfd = _socket_peer_pidfd(connection, pid)
        procfd = os.open(
            f"/proc/{pid}", os.O_RDONLY | os.O_DIRECTORY
            | os.O_NOFOLLOW | os.O_CLOEXEC)
        if not stat.S_ISDIR(os.fstat(procfd).st_mode):
            raise IssuerWireRejected("ISSUER_PROC_NOT_DIRECTORY")
        start = parse_proc_stat(_read_proc_at(procfd, "stat"), pid)
        parse_proc_cgroup(_read_proc_at(procfd, "cgroup"), expected_cgroup)
        status = _read_proc_at(procfd, "status")
        parse_proc_status_uid(status, expected_uid)
        _parse_proc_gid_status(status, expected_gid)
        # These /proc values alone do NOT validate imported source modules or
        # release tree immutability. Check only actual kernel exe link here.
        exe = os.path.realpath(os.readlink(f"/proc/{pid}/exe"))
        if exe != os.path.realpath(expected_executable):
            raise IssuerWireRejected("ISSUER_KERNEL_EXE_MISMATCH")
        watcher = select.poll()
        watcher.register(pidfd, select.POLLIN | select.POLLERR | select.POLLHUP)
        if watcher.poll(0):
            raise IssuerWireRejected("ISSUER_PEER_EXITED_BEFORE_READ")
        connection.settimeout(2.0)
        connection.setsockopt(socket.SOL_SOCKET, socket.SO_PASSCRED, 1)
        # Linux SCM_CREDENTIALS must be enabled BEFORE peer queues any data.
        # This handshake is a data-plane barrier, NOT a root-issued approval.
        connection.sendall(b"READY:" + challenge_sha256.encode("ascii") + b"\n")
        received = {}
        for tf in TIMEFRAMES:
            packet, ancillary, flags, _ = connection.recvmsg(
                WIRE_MAX, ANC_SIZE)
            if (flags & (socket.MSG_TRUNC | socket.MSG_CTRUNC)
                    or not 1 < len(packet) <= WIRE_MAX
                    or not packet.endswith(b"\n")
                    or packet.count(b"\n") != 1
                    or b"\x00" in packet):
                raise IssuerWireRejected("ISSUER_WIRE_TRUNCATED_OR_MALFORMED")
            if (len(ancillary) != 1
                    or ancillary[0][0] != socket.SOL_SOCKET
                    or ancillary[0][1] != socket.SCM_CREDENTIALS
                    or len(ancillary[0][2]) != CRED.size
                    or CRED.unpack(ancillary[0][2]) != (pid, uid, gid)):
                raise IssuerWireRejected("ISSUER_ACTUAL_SENDER_NOT_PEER")
            if watcher.poll(0):
                raise IssuerWireRejected("ISSUER_PEER_DIED_DURING_READ")
            try:
                def no_dupes(pairs):
                    value = {}
                    for k, v in pairs:
                        if k in value:
                            raise IssuerWireRejected("ISSUER_WIRE_DUPLICATE_KEY")
                        value[k] = v
                    return value
                def nonfinite(_):
                    raise IssuerWireRejected("ISSUER_WIRE_NONFINITE_NUMBER")
                frame = json.loads(
                    packet[:-1], object_pairs_hook=no_dupes,
                    parse_constant=nonfinite)
            except (ValueError, UnicodeError) as exc:
                if isinstance(exc, IssuerWireRejected):
                    raise
                raise IssuerWireRejected("ISSUER_WIRE_BAD_JSON") from exc
            if not isinstance(frame, dict) or frame.get("interval") != tf:
                raise IssuerWireRejected("ISSUER_WIRE_FRAME_ORDER_OR_MODEL_DRIFT")
            received[tf] = frame
        report = decode_issuer_body_frames_untrusted(
            frames=received, challenge_sha256=challenge_sha256,
            symbol=symbol, market_data_as_of=market_data_as_of)
        parse_proc_cgroup(_read_proc_at(procfd, "cgroup"), expected_cgroup)
        after = parse_proc_stat(_read_proc_at(procfd, "stat"), pid)
        after_status = _read_proc_at(procfd, "status")
        parse_proc_status_uid(after_status, expected_uid)
        _parse_proc_gid_status(after_status, expected_gid)
        if after != start or watcher.poll(0):
            raise IssuerWireRejected("ISSUER_PROCESS_GENERATION_CHANGED")
        if os.path.realpath(os.readlink(f"/proc/{pid}/exe")) != exe:
            raise IssuerWireRejected("ISSUER_EXECUTABLE_CHANGED")
        # ACK only after complete validation. Sender still alive while pinned.
        connection.sendall(b"OK\n")
        return {
            "status": "SANDBOX_KERNEL_ISSUER_FRAMES_CONTENT_MATCH_ONLY",
            "frame_count": 3,
            "kernel_connection_peer_uid": uid,
            "kernel_connection_peer_gid": gid,
            "kernel_connection_peer_pid": pid,
            "kernel_peer_start_ticks": start,
            "kernel_peer_cgroup": expected_cgroup,
            "socket_origin_pidfd_held_through_read": True,
            "original_body_content_checked": report["closed_integrity_status"],
            "immutable_release_sha_authenticated": False,
            "trusted_root_issuer_authenticated": False,
            "root_native_htf_rebuilt": False,
            "root_stage_fact_rebuilt": False,
            "root_prior_ledger_verified": False,
            "root_committed_receipt_signed": False,
            "runtime_acceptance_authorized": False,
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }
    except (OSError, ValueError, IssuerBodyRejected) as exc:
        if isinstance(exc, IssuerWireRejected):
            raise
        raise IssuerWireRejected(
            "ISSUER_KERNEL_OR_BODY_VALIDATION_FAILED") from exc
    finally:
        if procfd >= 0:
            os.close(procfd)
        if pidfd >= 0:
            os.close(pidfd)
        try:
            connection.settimeout(original_timeout)
        except OSError:
            pass
