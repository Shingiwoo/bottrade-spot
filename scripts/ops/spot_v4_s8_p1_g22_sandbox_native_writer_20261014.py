"""G2.2 isolated AF_UNIX -> T16 native fsync integration. NOT root broker.

Uses an actual connected Linux AF_UNIX sender and pins SO_PEERPIDFD through
the existing consume-before-append + CAS + fsync transaction.

CANNOT claim cross-UID exclusivity: on this unprivileged host the client and
broker run as the SAME UID. Production must use independent root-owned
process/store/issuer, separate UID979/GID973 client and code review first.
No production socket, root service, signer, key, READY/BE/LIVE effects.
"""
from __future__ import annotations

import json
import os
import socket
from typing import Any

from scripts.ops.spot_v4_s8_p1_g21_afunix_broker_20261014 import (
    _validate_native_transport_envelope,
    TransportBrokerRejected,
)
from scripts.ops.spot_v4_s8_p1_v2_t14_sole_writer_storage_gate_20261014 import (
    _audit_private_store_fd,
)
from scripts.ops.spot_v4_s8_p1_v2_t16_durable_reservation_trial_20261014 import (
    _simulate_consume_before_append,
)
from scripts.ops.spot_v4_s8_p1_v2_t17_wire_sender_peer_attestation_20261014 import (
    inspect_trial_sender_with_held_commit,
    WireSenderRejected,
)
from scripts.ops.spot_v4_s8_p1_v2_t15_broker_transaction_core_20261014 import (
    BrokerTransactionRejected,
)

MODEL="SPOT_V4_P1_G22_SANDBOX_NATIVE_WRITER_INTEGRATION_V1"


def _handle_one_native_sandbox_connection(
    listener: socket.socket,
    *,
    test_store_dirfd: int,
    test_store_owner_uid: int,
    test_expected_peer_uid: int,
    test_expected_peer_gid: int,
    test_expected_cgroup: str,
    test_expected_unit: str,
    trusted_run_id: str,
    trusted_source_sha: str,
    trusted_reservation_sha256: str,
    trusted_reserved_at: str,
    trusted_expires_at: str,
    trusted_checked_at: str,
    test_crash_after_consumption: bool=False,
) -> dict[str, Any]:
    """Real local socket with real native fsync. Hardcoded TEST and HOLD output.

    All trusted_* inputs are test-server-side synthetic fixture values.
    No root-owned approval or production issuer is provided by this API.
    """
    if os.geteuid()==0 or os.geteuid()!=test_store_owner_uid:
        raise BrokerTransactionRejected("G22_SANDBOX_NONROOT_OWNER_ONLY")
    if test_expected_peer_uid!=test_store_owner_uid:
        raise BrokerTransactionRejected("G22_CROSS_UID_REQUIRES_ROOT_REVIEW")
    _audit_private_store_fd(test_store_dirfd,expected_uid=test_store_owner_uid)
    conn,_=listener.accept()
    with conn:
        conn.settimeout(2)
        durable_receipt=None

        def owned_commit(observed: dict[str, Any]) -> None:
            nonlocal durable_receipt
            request=observed["request"]
            _validate_native_transport_envelope(
                request,
                expected_run_id=trusted_run_id,
                expected_source_sha=trusted_source_sha,
                expected_reservation_sha256=trusted_reservation_sha256,
            )
            # The peer fields come ONLY from kernel T17/T19 observations.
            # T16 test UID override exists to exercise real test user 994,
            # while its default checked production identity remains UID979.
            durable_receipt=_simulate_consume_before_append(
                test_store_dirfd,
                request=request,
                expected_run_id=trusted_run_id,
                expected_source_sha=trusted_source_sha,
                expected_reservation_sha256=trusted_reservation_sha256,
                reserved_at=trusted_reserved_at,
                expires_at=trusted_expires_at,
                checked_at=trusted_checked_at,
                observed_peer=observed["observed_peer"],
                test_owner_uid=test_store_owner_uid,
                test_expected_peer_uid=test_expected_peer_uid,
                test_expected_peer_cgroup=test_expected_cgroup,
                fail_after_consumption=test_crash_after_consumption,
            )

        try:
            result=inspect_trial_sender_with_held_commit(
                conn,
                test_expected_uid=test_expected_peer_uid,
                test_expected_gid=test_expected_peer_gid,
                test_expected_cgroup=test_expected_cgroup,
                test_expected_unit=test_expected_unit,
                test_commit_callback=owned_commit,
            )
            if durable_receipt is None or not result.get("pidfd_held_through_trial_callback"):
                raise BrokerTransactionRejected("G22_FSYNC_NOT_OBSERVED")
            response={
                "model":MODEL,"status":"TEST_ONLY_NATIVE_FSYNC_COMMITTED_HOLD",
                "native_receipt_id":durable_receipt["receipt_id"],
                "consumed_journal_digest":durable_receipt["journal_digest"],
                "native_fsynced":durable_receipt["append_witness"]["file_fsynced"],
                "kernel_peer_pid":result["observed_peer"]["attested_peer_pid"],
                "same_uid_isolation_unproven":True,
                "root_writer_verified":False,"root_signer_enabled":False,
                "runtime_acceptance_authorized":False,
                "automatic_retry_authorized":False,
                "decision_authority":"NONE","execution_effect":"NONE",
            }
        except (BrokerTransactionRejected,TransportBrokerRejected,
                WireSenderRejected,OSError,ValueError) as exc:
            # Crash after journal consumption but before append remains
            # irrevocably burned: never automatically replay.
            response={
                "model":MODEL,"status":"G22_FAIL_CLOSED_HOLD",
                "reason":str(exc)[:110],
                "same_uid_isolation_unproven":True,
                "root_writer_verified":False,"root_signer_enabled":False,
                "runtime_acceptance_authorized":False,
                "automatic_retry_authorized":False,
                "decision_authority":"NONE","execution_effect":"NONE",
            }
        try:
            conn.sendall((json.dumps(response,sort_keys=True,separators=(",",":"))+"\n").encode())
        except (BrokenPipeError,ConnectionResetError,OSError):
            pass
        return response
