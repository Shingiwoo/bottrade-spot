"""S8R-4P synthetic-only handoff lineage validator (no deployment authority).

This module never opens live data, does not execute Micro Sonar, and never
writes even fixture state. An in-band UID/SHA/digest/receipt assertion is NOT
independent producer authentication. Passing structural checks stays HOLD.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import re
from typing import Any, Mapping

# Standalone invocation is always blocked before importing any module.
if __name__ == "__main__":
    print("S8R-4P: fixture-only module; no production reader or runtime switch")
    raise SystemExit(4)

from scripts.spot_v4_s8_micro_sonar_packet_validator_v1 import (
    RejectedPacket, validate_bytes,
)

HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
HEX32 = re.compile(r"^[0-9a-f]{32}$")
GENESIS = "0" * 64
ENVELOPE_KEYS = frozenset({
    "model", "schema_version", "stream_id", "boot_id", "generation",
    "invocation_id", "source_commit", "producer_uid", "evaluated_at",
    "packet_sha256", "previous_receipt_sha256", "receipt_sha256",
})
ANCHOR_KEYS = frozenset({
    "expected_stream_id", "expected_boot_id", "expected_source_commit",
    "expected_producer_uid",
})
RECEIPT_KEYS = frozenset({
    "stream_id", "boot_id", "generation", "source_commit",
    "producer_uid", "invocation_id", "evaluated_at", "receipt_sha256",
})


class HandoffViolation(ValueError):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _require(condition: bool, code: str) -> None:
    if not condition:
        raise HandoffViolation(code)


def _utc(text: Any, *, field: str) -> datetime:
    _require(isinstance(text, str) and len(text) < 49, field + "_FORMAT")
    try:
        moment = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as exc:
        raise HandoffViolation(field + "_FORMAT") from exc
    _require(moment.tzinfo is not None and moment.utcoffset() is not None,
             field + "_NAIVE")
    _require(moment.utcoffset().total_seconds() == 0, field + "_NOT_UTC")
    return moment.astimezone(timezone.utc)


def _sha_receipt(envelope: Mapping[str, Any]) -> str:
    body = {key: val for key, val in envelope.items() if key != "receipt_sha256"}
    return hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    ).encode("ascii")).hexdigest()


def _inspect(envelope: Mapping[str, Any] | None, packet: bytes | None,
             anchor: Mapping[str, Any] | None,
             previous: Mapping[str, Any] | None, now: datetime) -> dict[str, Any]:
    _require(envelope is not None, "MISSING_ENVELOPE")
    _require(packet is not None, "MISSING_PACKET")
    _require(anchor is not None, "MISSING_INDEPENDENT_EXPECTATION")
    _require(isinstance(envelope, dict) and set(envelope) == ENVELOPE_KEYS,
             "ENVELOPE_SCHEMA_MISMATCH")
    _require(isinstance(anchor, dict) and set(anchor) == ANCHOR_KEYS,
             "ANCHOR_SCHEMA_MISMATCH")
    _require(envelope["model"] == "SPOT_V4_MICRO_SONAR_HANDOFF_SHADOW_V1"
             and envelope["schema_version"] == "1.0.0",
             "HANDOFF_VERSION_MISMATCH")

    for field in ("stream_id", "boot_id", "invocation_id"):
        _require(isinstance(envelope[field], str)
                 and HEX32.fullmatch(envelope[field]) is not None,
                 field.upper() + "_INVALID")
    _require(isinstance(envelope["source_commit"], str)
             and HEX40.fullmatch(envelope["source_commit"]) is not None,
             "SOURCE_COMMIT_INVALID")
    for field in ("packet_sha256", "previous_receipt_sha256", "receipt_sha256"):
        _require(isinstance(envelope[field], str)
                 and HEX64.fullmatch(envelope[field]) is not None,
                 field.upper() + "_INVALID")
    _require(type(envelope["producer_uid"]) is int and envelope["producer_uid"] > 0,
             "ROOT_OR_INVALID_PRODUCER_UID")
    _require(type(envelope["generation"]) is int
             and 1 <= envelope["generation"] <= 2**63 - 1,
             "GENERATION_INVALID")
    _require(isinstance(anchor["expected_producer_uid"], int)
             and type(anchor["expected_producer_uid"]) is int
             and anchor["expected_producer_uid"] > 0,
             "ANCHOR_UID_INVALID")
    _require(isinstance(anchor["expected_source_commit"], str)
             and HEX40.fullmatch(anchor["expected_source_commit"]) is not None,
             "ANCHOR_SOURCE_INVALID")
    for name in ("expected_stream_id", "expected_boot_id"):
        _require(isinstance(anchor[name], str)
                 and HEX32.fullmatch(anchor[name]) is not None,
                 "ANCHOR_ID_INVALID")
    _require(envelope["stream_id"] == anchor["expected_stream_id"]
             and envelope["boot_id"] == anchor["expected_boot_id"]
             and envelope["source_commit"] == anchor["expected_source_commit"]
             and envelope["producer_uid"] == anchor["expected_producer_uid"],
             "DECLARED_PROVENANCE_ANCHOR_MISMATCH")

    # The payload is independently decoded using the S8R-4O shape validator,
    # not executed. If valid its digest is COMPUTED from bytes, not trusted
    # from the declaration. Nevertheless both bytes and declaration could be
    # supplied by the same mutable writer; there is NO authenticity proof.
    try:
        packet_report = validate_bytes(packet, now=now)
    except RejectedPacket as exc:
        raise HandoffViolation("PACKET_" + exc.code) from exc
    _require(envelope["packet_sha256"] == packet_report["sha256"],
             "PACKET_DIGEST_MISMATCH")
    evaluated = _utc(envelope["evaluated_at"], field="EVALUATED_AT")
    _require(envelope["evaluated_at"] == _utc(
        json.loads(packet)["evaluated_at"], field="PACKET_TIMESTAMP",
    ).isoformat(), "ENVELOPE_PACKET_TIMESTAMP_MISMATCH")
    _require(envelope["receipt_sha256"] == _sha_receipt(envelope),
             "RECEIPT_CHAIN_HASH_MISMATCH")

    if previous is None:
        _require(envelope["generation"] == 1, "MISSING_PREDECESSOR")
        _require(envelope["previous_receipt_sha256"] == GENESIS,
                 "GENESIS_PREVIOUS_HASH_INVALID")
    else:
        _require(isinstance(previous, dict) and set(previous) == RECEIPT_KEYS,
                 "PREVIOUS_RECEIPT_SCHEMA_INVALID")
        _require(previous["stream_id"] == envelope["stream_id"]
                 and previous["boot_id"] == envelope["boot_id"]
                 and previous["source_commit"] == envelope["source_commit"]
                 and previous["producer_uid"] == envelope["producer_uid"],
                 "PREDECESSOR_IDENTITY_CHANGED")
        _require(type(previous["generation"]) is int
                 and previous["generation"] >= 1,
                 "PREVIOUS_GENERATION_INVALID")
        _require(envelope["generation"] == previous["generation"] + 1,
                 "REPLAY_ROLLBACK_OR_GENERATION_GAP")
        _require(isinstance(previous["receipt_sha256"], str)
                 and HEX64.fullmatch(previous["receipt_sha256"]) is not None
                 and envelope["previous_receipt_sha256"] == previous["receipt_sha256"],
                 "CHAIN_LINK_MISMATCH")
        _require(envelope["invocation_id"] != previous["invocation_id"],
                 "INVOCATION_REUSE")
        _require(evaluated > _utc(previous["evaluated_at"],
                                  field="PREVIOUS_EVALUATED_AT"),
                 "NON_MONOTONIC_EVALUATION")
    receipt = {
        "stream_id": envelope["stream_id"], "boot_id": envelope["boot_id"],
        "generation": envelope["generation"], "source_commit": envelope["source_commit"],
        "producer_uid": envelope["producer_uid"],
        "invocation_id": envelope["invocation_id"],
        "evaluated_at": envelope["evaluated_at"],
        "receipt_sha256": envelope["receipt_sha256"],
    }
    return {
        "status": "STRUCTURAL_SEQUENCE_OK_BUT_UNAUTHENTICATED",
        "sequence_check": "PASS_SYNTHETIC_ONLY",
        "generation": envelope["generation"],
        "receipt": receipt,
        "packet_digest": packet_report["sha256"],
        "candidate_producer_identity_attested": False,
        "independent_anchor_authenticated": False,
        "immutable_code_release_attested": False,
        "runtime_execution_isolated": False,
        "no_order_capability_attested": False,
        "canonical_ready_authorized": False,
        "paper_mutation_authorized": False,
        "exchange_order_authorized": False,
        "deployment_authorized": False,
    }


def inspect_handoff(envelope: Mapping[str, Any] | None,
                    packet: bytes | None,
                    independent_expectation: Mapping[str, Any] | None,
                    previous_receipt: Mapping[str, Any] | None,
                    *, now: datetime) -> dict[str, Any]:
    """Pure test fixture gate: all failure classes HOLD, success still HOLD."""
    try:
        return _inspect(envelope, packet, independent_expectation,
                        previous_receipt, now)
    except (HandoffViolation, RejectedPacket, TypeError, ValueError,
            OverflowError, RecursionError) as exc:
        return {
            "status": "HOLD_PROVENANCE_OR_PACKET_INVALID",
            "reason": exc.code if isinstance(exc, HandoffViolation)
                      else "UNEXPECTED_INPUT_SHAPE",
            "candidate_producer_identity_attested": False,
            "independent_anchor_authenticated": False,
            "canonical_ready_authorized": False,
            "exchange_order_authorized": False,
            "deployment_authorized": False,
        }

