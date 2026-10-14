"""T22 strict native Stage V2 committed-receipt proof V2: verifier ONLY.

This source-only module does NOT sign, open root secrets, issue authorizations,
start a broker, prove root ownership, or authenticate kernel peer provenance.
It verifies that a MAC over an explicit fsynced byte/offset journal identity
cannot silently degrade to the legacy T10 mere receipt-ID contract.

A valid MAC proves only that a holder of supplied key signed the payload.
Independent root issuer, sole append writer, actual socket sender, and exact
approved source-release must be established OUTSIDE this verifier.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import hmac
import json
import re
from typing import Any, Mapping

from screener_v33.spot_v4.stage_episode_continuity_v2 import _digest as native_hash
from screener_v33.spot_v4.stage_episode_owner_ledger_v2 import _check_v2_chain

MODEL = "SPOT_V4_STAGE_V2_ROOT_NATIVE_COMMIT_PROOF_V2"
SCHEME = "HMAC_SHA256_ROOT_PRIVATE_NATIVE_V2"
HEX40 = re.compile(r"[a-f0-9]{40}\Z")
HEX64 = re.compile(r"[a-f0-9]{64}\Z")
RUN = re.compile(r"[A-Za-z0-9_-]{16,48}\Z")
KEYS = frozenset({
    "model", "signing_scheme", "run_id", "source_sha", "reservation_sha256",
    "systemd_unit", "source_executable",
    "attested_peer_uid", "attested_peer_gid", "attested_peer_pid",
    "attested_peer_start_ticks", "attested_peer_cgroup",
    "reserved_at", "consumed_at", "signed_at",
    "native_receipt_id", "previous_native_receipt_id",
    "native_receipt_count_before",
    "consumed_journal_digest", "native_payload_sha256",
    "native_ledger_device", "native_ledger_inode",
    "native_start_offset", "native_end_offset",
    "decision_authority", "execution_effect", "mac_sha256",
})


class NativeCommitProofRejected(ValueError):
    """This proof cannot be treated as even a cryptographic consistency check."""


def _stamp(value: object) -> datetime:
    if not isinstance(value, str) or len(value)>40:
        raise NativeCommitProofRejected("INVALID_PROOF_TIME")
    try:
        d=datetime.fromisoformat(value.replace("Z","+00:00"))
    except (ValueError,TypeError) as exc:
        raise NativeCommitProofRejected("INVALID_PROOF_TIME") from exc
    if d.tzinfo is None:
        raise NativeCommitProofRejected("NAIVE_PROOF_TIME")
    return d.astimezone(timezone.utc)


def _canonical(obj: Mapping[str,Any]) -> bytes:
    try:
        result=json.dumps(
            obj,sort_keys=True,separators=(",",":"),allow_nan=False,
            ensure_ascii=True,
        ).encode("ascii")
    except (TypeError,ValueError,UnicodeError) as exc:
        raise NativeCommitProofRejected("NONCANONICAL_PROOF_OBJECT") from exc
    if len(result)>32_768:
        raise NativeCommitProofRejected("PROOF_TOO_LARGE")
    return result


def verify_trial_commit_proof_v2(
    *,
    proof: Mapping[str,Any], test_root_key: bytes,
    expected_run_id: str, expected_release_sha: str,
    expected_reservation_sha256: str,
    expected_checked_at: str,
    observed_peer_from_test: Mapping[str,Any],
    validated_native_rows: list[dict[str,Any]],
    consumed_journal_row: Mapping[str,Any],
    native_fsync_witness: Mapping[str,Any],
    actual_native_payload_bytes: bytes,
    test_expected_peer_uid: int=979,
    test_expected_peer_gid: int=973,
    test_expected_peer_cgroup: str | None=None,
) -> dict[str,Any]:
    """TEST-ONLY check: native fsync witness + consumed reservation in MAC.

    The caller MUST NOT interpret the result as root origin or as a runtime
    acceptance gate, because key, peer and payload all come from fixtures.
    """
    if not isinstance(proof,Mapping) or frozenset(proof)!=KEYS:
        raise NativeCommitProofRejected("V2_PROOF_SCHEMA_DRIFT")
    if not isinstance(test_root_key,bytes) or len(test_root_key)<32:
        raise NativeCommitProofRejected("V2_ROOT_KEY_UNAVAILABLE")
    if (not isinstance(expected_run_id,str) or not RUN.fullmatch(expected_run_id)
            or not isinstance(expected_release_sha,str)
            or not HEX40.fullmatch(expected_release_sha)
            or not isinstance(expected_reservation_sha256,str)
            or not HEX64.fullmatch(expected_reservation_sha256)):
        raise NativeCommitProofRejected("V2_EXPECTED_RUN_INVALID")
    unit="spot-p1-stage-v2-"+expected_run_id.lower()+".service"
    executable="/opt/bottrade-spot/releases/"+expected_release_sha+"/venv/bin/python"
    if (proof["model"]!=MODEL
            or proof["signing_scheme"]!=SCHEME
            or proof["run_id"]!=expected_run_id
            or proof["source_sha"]!=expected_release_sha
            or proof["reservation_sha256"]!=expected_reservation_sha256
            or proof["systemd_unit"]!=unit
            or proof["source_executable"]!=executable
            or proof["decision_authority"]!="NONE"
            or proof["execution_effect"]!="NONE"):
        raise NativeCommitProofRejected("V2_EXPECTED_SCOPE_MISMATCH")
    if not isinstance(observed_peer_from_test,Mapping):
        raise NativeCommitProofRejected("V2_PEER_CONTEXT_UNAVAILABLE")
    for k in ("attested_peer_uid","attested_peer_pid","attested_peer_start_ticks",
              "attested_peer_cgroup","systemd_unit"):
        if proof[k] != observed_peer_from_test.get(k):
            raise NativeCommitProofRejected("V2_PEER_BINDING_MISMATCH")
    expected_cgroup=(
        "/system.slice/"+unit if test_expected_peer_cgroup is None
        else test_expected_peer_cgroup
    )
    if (type(test_expected_peer_uid) is not int
            or type(test_expected_peer_gid) is not int
            or not 0<test_expected_peer_uid<65536
            or not 0<=test_expected_peer_gid<65536
            or not isinstance(expected_cgroup,str)
            or not expected_cgroup.startswith("/")):
        raise NativeCommitProofRejected("INVALID_TEST_PEER_IDENTITY_CONTEXT")
    if (type(proof["attested_peer_uid"]) is not int
            or proof["attested_peer_uid"]!=test_expected_peer_uid
            or type(proof["attested_peer_gid"]) is not int
            or proof["attested_peer_gid"]!=test_expected_peer_gid
            or type(proof["attested_peer_pid"]) is not int
            or proof["attested_peer_pid"]<=1
            or type(proof["attested_peer_start_ticks"]) is not int
            or proof["attested_peer_start_ticks"]<=0
            or proof["attested_peer_cgroup"]!=expected_cgroup):
        raise NativeCommitProofRejected("V2_KERNEL_PEER_SCOPE_INVALID")
    # Bind GID separately for future peer readers which do supply it.
    peer_gid=observed_peer_from_test.get("attested_peer_gid")
    if type(peer_gid) is not int or peer_gid!=proof["attested_peer_gid"]:
        raise NativeCommitProofRejected("V2_PEER_GROUP_MISMATCH")
    reserved,consumed,signed,checked=map(_stamp,(
        proof["reserved_at"],proof["consumed_at"],proof["signed_at"],
        expected_checked_at,
    ))
    if (not reserved<=consumed<=signed<=checked
            or (checked-reserved).total_seconds()>1200):
        raise NativeCommitProofRejected("V2_TIME_WINDOW_INVALID")
    if (not isinstance(validated_native_rows,list) or not validated_native_rows
            or not all(isinstance(row,dict) for row in validated_native_rows)):
        raise NativeCommitProofRejected("V2_NATIVE_ROWS_UNAVAILABLE")
    try:
        _check_v2_chain(validated_native_rows)
    except (ValueError,TypeError,KeyError) as exc:
        raise NativeCommitProofRejected("V2_NATIVE_CHAIN_INVALID") from exc
    if any(row.get("receipt_id")!=native_hash({
            k:v for k,v in row.items() if k!="receipt_id"
        }) for row in validated_native_rows):
        raise NativeCommitProofRejected("V2_NATIVE_DIGEST_INVALID")
    row=validated_native_rows[-1]
    tail=validated_native_rows[-2]["receipt_id"] if len(validated_native_rows)>1 else None
    before=len(validated_native_rows)-1
    if (type(proof["native_receipt_count_before"]) is not int
            or proof["native_receipt_count_before"]!=before
            or proof["previous_native_receipt_id"]!=tail
            or proof["native_receipt_id"]!=row["receipt_id"]
            or row.get("source_release_sha")!=expected_release_sha
            or row.get("previous_v2_receipt_id")!=tail
            or row.get("decision_authority")!="NONE"
            or row.get("event_kind") in ("",None)):
        raise NativeCommitProofRejected("V2_NATIVE_RECEIPT_MISMATCH")
    j=consumed_journal_row
    from scripts.ops.spot_v4_s8_p1_v2_t16_durable_reservation_trial_20261014 import (
        EXPECTED_KEYS as journal_keys, MODEL as journal_model,
        CONSUMED as journal_state,
    )
    if (not isinstance(j,Mapping)
            or frozenset(j)!=journal_keys
            or j.get("model")!=journal_model
            or j.get("status")!=journal_state
            or j.get("native_receipt_id")!=row["receipt_id"]
            or j.get("prior_receipt_id")!=tail
            or j.get("prior_count")!=before
            or j.get("run_id")!=expected_run_id
            or j.get("source_sha")!=expected_release_sha
            or j.get("reservation_sha256")!=expected_reservation_sha256
            or j.get("consumed_at")!=proof["consumed_at"]
            or j.get("digest")!=proof["consumed_journal_digest"]):
        raise NativeCommitProofRejected("V2_CONSUMED_RESERVATION_MISMATCH")
    journal_digest=j.get("digest")
    if (not isinstance(journal_digest,str) or not HEX64.fullmatch(journal_digest)):
        raise NativeCommitProofRejected("V2_JOURNAL_DIGEST_MALFORMED")
    # Preserve digest-chain semantics without assuming the first row.
    from scripts.ops.spot_v4_s8_p1_v2_t16_durable_reservation_trial_20261014 import _digest as journal_hash
    if journal_digest!=journal_hash({k:v for k,v in j.items() if k!="digest"}):
        raise NativeCommitProofRejected("V2_JOURNAL_DIGEST_CHANGED")
    w=native_fsync_witness
    for attr,other in (
        ("receipt_id","native_receipt_id"),
        ("prior_receipt_id","previous_native_receipt_id"),
        ("prior_count","native_receipt_count_before"),
        ("payload_sha256","native_payload_sha256"),
        ("device","native_ledger_device"),
        ("inode","native_ledger_inode"),
        ("start_offset","native_start_offset"),
        ("end_offset","native_end_offset"),
    ):
        if not isinstance(w,Mapping) or w.get(attr)!=proof[other]:
            raise NativeCommitProofRejected("V2_FSYNC_WITNESS_BINDING_MISMATCH")
    if (w.get("file_fsynced") is not True or w.get("authority")!="WATCH_ONLY"
            or w.get("execution_effect")!="NONE"
            or not all(type(proof[k]) is int for k in (
                "native_ledger_device","native_ledger_inode",
                "native_start_offset","native_end_offset",
            )) or proof["native_ledger_device"]<0 or proof["native_ledger_inode"]<=0
            or proof["native_start_offset"]<0
            or proof["native_end_offset"]<=proof["native_start_offset"]):
        raise NativeCommitProofRejected("V2_UNTRUSTED_FSYNC_WITNESS")
    if not isinstance(actual_native_payload_bytes,bytes) or len(actual_native_payload_bytes)>200_000:
        raise NativeCommitProofRejected("V2_NATIVE_BYTES_UNAVAILABLE")
    canonical=(json.dumps(
        row,sort_keys=True,separators=(",",":"),allow_nan=False
    )+"\n").encode("utf-8")
    if (actual_native_payload_bytes!=canonical
            or len(canonical)!=proof["native_end_offset"]-proof["native_start_offset"]
            or hashlib.sha256(canonical).hexdigest()!=proof["native_payload_sha256"]):
        raise NativeCommitProofRejected("V2_NATIVE_COMMITTED_BYTES_MISMATCH")
    mac=proof["mac_sha256"]
    if not isinstance(mac,str) or not HEX64.fullmatch(mac):
        raise NativeCommitProofRejected("V2_PROOF_MAC_MALFORMED")
    expected_mac=hmac.new(
        test_root_key,_canonical({k:v for k,v in proof.items() if k!="mac_sha256"}),
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(mac,expected_mac):
        raise NativeCommitProofRejected("V2_ROOT_MAC_MISMATCH")
    return {
        "status":"TEST_ONLY_CRYPTOGRAPHIC_COMMIT_CONSISTENCY",
        "native_receipt_id":row["receipt_id"],
        "consumed_journal_digest":journal_digest,
        "committed_payload_sha256":proof["native_payload_sha256"],
        "native_ledger_offsets":[proof["native_start_offset"],proof["native_end_offset"]],
        "root_issuer_authenticated":False,
        "native_producer_authenticated":False,
        "exclusive_root_writer_proven":False,
        "runtime_acceptance_authorized":False,
        "automatic_retry_authorized":False,
        "decision_authority":"NONE","execution_effect":"NONE",
    }
