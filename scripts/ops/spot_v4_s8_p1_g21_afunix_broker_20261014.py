"""G2.1 REAL AF_UNIX one-connection transport broker, SANDBOX ONLY.

Actual bind/listen/accept + Linux kernel SO_PEERCRED/SO_PEERPIDFD and per-frame
SCM_CREDENTIALS. Process provenance is NOT taken from the JSON client.

This is a deliberately transport-only integration of the existing T15 native
transaction envelope. G2.2 sole root writer, journal consumption, actual
commit/fsync and HMAC signing are NOT wired; it NEVER authorizes a receipt.
No root daemon, no systemd unit, no root path, no key, no exchange actions.
"""
from __future__ import annotations

from contextlib import contextmanager
import json
import os
from pathlib import Path
import socket
import stat
from typing import Any, Iterator, Mapping

from scripts.ops.spot_v4_s8_p1_v2_t15_broker_transaction_core_20261014 import (
    FIELDS, MODEL as TRANSACTION_MODEL, RUN, HEX40, HEX64,
    transaction_id_for,
)
from scripts.ops.spot_v4_s8_p1_v2_t17_wire_sender_peer_attestation_20261014 import (
    WireSenderRejected, inspect_trial_seqpacket_frame,
)

STATUS = "KERNEL_PEER_VERIFIED_NATIVE_COMMIT_DISABLED"
MODEL = "SPOT_V4_P1_G21_REAL_AFUNIX_BROKER_TRANSPORT_V1"


class TransportBrokerRejected(ValueError):
    """A real socket transport frame did not pass G2.1 preflight."""


def _validate_native_transport_envelope(
    request: object, *,
    expected_run_id: str,
    expected_source_sha: str,
    expected_reservation_sha256: str,
) -> dict[str, str]:
    """Preflight only; not native ledger/receipt authorization."""
    if (not isinstance(expected_run_id, str)
            or not RUN.fullmatch(expected_run_id)
            or not isinstance(expected_source_sha, str)
            or not HEX40.fullmatch(expected_source_sha)
            or not isinstance(expected_reservation_sha256, str)
            or not HEX64.fullmatch(expected_reservation_sha256)):
        raise TransportBrokerRejected("SANDBOX_TRUST_CONTEXT_INVALID")
    if not isinstance(request, dict) or frozenset(request) != FIELDS:
        raise TransportBrokerRejected("UNTRUSTED_NATIVE_FRAME_SCHEMA")
    if (request.get("model") != TRANSACTION_MODEL
            or request.get("run_id") != expected_run_id
            or request.get("source_sha") != expected_source_sha
            or request.get("reservation_sha256") != expected_reservation_sha256
            or request.get("authority") != "WATCH_ONLY"
            or request.get("execution_effect") != "NONE"):
        raise TransportBrokerRejected("UNTRUSTED_NATIVE_FRAME_SCOPE")
    native=request.get("native_receipt")
    if not isinstance(native, dict):
        raise TransportBrokerRejected("BAD_NATIVE_PAYLOAD")
    if (native.get("decision_authority") != "NONE"
            or native.get("stage_carryover_authorized") is not False
            or any(native.get(key) is not False for key in (
                "ready_mutation","paper_mutation","telegram_mutation",
                "be_mutation","live_order_change",
            ))):
        raise TransportBrokerRejected("NATIVE_FRAME_EFFECTS_NOT_WATCH_ONLY")
    t=request.get("transaction_id")
    if (not isinstance(t, str) or len(t) != 64
            or t != transaction_id_for({
                k:v for k,v in request.items() if k != "transaction_id"
            })):
        raise TransportBrokerRejected("UNTRUSTED_NATIVE_TRANSACTION_DIGEST")
    return {"transaction_id":t,"run_id":expected_run_id}


@contextmanager
def _bound_sandbox_listener(
    *, parent: Path, socket_name: str="g21-broker.sock",
) -> Iterator[socket.socket]:
    """Actual pathname AF_UNIX listener confined to an owner-only test dir.

    Production root broker MUST use separately reviewed /run ownership/group
    controls. This path cannot be used to instantiate a production service.
    """
    if os.geteuid()==0:
        raise TransportBrokerRejected("SANDBOX_LISTENER_REFUSES_ROOT")
    if (not isinstance(socket_name, str) or "/" in socket_name
            or socket_name in (".", "..", "")
            or len(socket_name.encode("utf-8")) > 40):
        raise TransportBrokerRejected("UNSAFE_SANDBOX_SOCKET_NAME")
    fd=os.open(parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    listener=None
    bound=None
    path=parent/socket_name
    if len(os.fsencode(path)) >= 106:
        os.close(fd)
        raise TransportBrokerRejected("UNIX_SOCKET_PATH_TOO_LONG")
    try:
        d=os.fstat(fd)
        if (not stat.S_ISDIR(d.st_mode) or d.st_uid!=os.geteuid()
                or (d.st_mode & 0o777)!=0o700):
            raise TransportBrokerRejected("SANDBOX_PARENT_NOT_PRIVATE")
        try:
            os.lstat(socket_name,dir_fd=fd)
        except FileNotFoundError:
            pass
        else:
            raise TransportBrokerRejected("SANDBOX_SOCKET_NAME_ALREADY_EXISTS")
        listener=socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET)
        listener.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
        listener.settimeout(2.0)
        # Existing pathnames cannot be replaced by bind, even if a same-UID
        # actor races. The directory is owner-only; inode is pinned afterwards.
        listener.bind(str(path))
        os.chmod(path,0o600,follow_symlinks=False)
        bound=os.stat(socket_name,dir_fd=fd,follow_symlinks=False)
        if (not stat.S_ISSOCK(bound.st_mode) or bound.st_uid!=os.geteuid()
                or (bound.st_mode & 0o777)!=0o600):
            raise TransportBrokerRejected("SANDBOX_SOCKET_NOT_PRIVATE")
        listener.listen(1)
        yield listener
    finally:
        if listener is not None: listener.close()
        if bound is not None:
            try:
                now=os.stat(socket_name,dir_fd=fd,follow_symlinks=False)
                if (now.st_dev==bound.st_dev and now.st_ino==bound.st_ino
                        and stat.S_ISSOCK(now.st_mode)):
                    os.unlink(socket_name,dir_fd=fd)
            except FileNotFoundError:
                pass
        os.close(fd)


def _handle_one_sandbox_connection(
    listener: socket.socket, *,
    test_expected_uid: int,
    test_expected_gid: int,
    test_expected_cgroup: str,
    test_expected_unit: str,
    trusted_run_id: str,
    trusted_source_sha: str,
    trusted_reservation_sha256: str,
) -> dict[str, Any]:
    """Genuine accepted kernel socket. No handler can append or sign."""
    if os.geteuid()==0:
        raise TransportBrokerRejected("SANDBOX_HANDLER_REFUSES_ROOT")
    conn,_=listener.accept()
    with conn:
        conn.settimeout(2.0)
        try:
            observed=inspect_trial_seqpacket_frame(
                conn,
                test_expected_uid=test_expected_uid,
                test_expected_gid=test_expected_gid,
                test_expected_cgroup=test_expected_cgroup,
                test_expected_unit=test_expected_unit,
            )
            valid=_validate_native_transport_envelope(
                observed["request"],
                expected_run_id=trusted_run_id,
                expected_source_sha=trusted_source_sha,
                expected_reservation_sha256=trusted_reservation_sha256,
            )
            result={
                "model":MODEL,
                "status":STATUS,
                "transport_kernel_verified":True,
                "observed_peer_pid":observed["observed_peer"]["attested_peer_pid"],
                "observed_peer_uid":observed["observed_peer"]["attested_peer_uid"],
                "observed_peer_gid":test_expected_gid,
                "transaction_id":valid["transaction_id"],
                "native_receipt_append_authorized":False,
                "reservation_consumed":False,
                "root_signer_enabled":False,
                "root_provenance_verified":False,
                "execution_effect":"NONE",
            }
        except (TransportBrokerRejected, WireSenderRejected, ValueError) as exc:
            result={
                "model":MODEL,
                "status":"TRANSPORT_REJECTED_FAIL_CLOSED",
                "reason":str(exc)[:96],
                "transport_kernel_verified":False,
                "native_receipt_append_authorized":False,
                "reservation_consumed":False,
                "root_signer_enabled":False,
                "root_provenance_verified":False,
                "execution_effect":"NONE",
            }
        body=(json.dumps(result,sort_keys=True,separators=(",",":"))+"\n").encode()
        try:
            conn.sendall(body)
        except (BrokenPipeError,ConnectionResetError,OSError):
            pass
        return result
