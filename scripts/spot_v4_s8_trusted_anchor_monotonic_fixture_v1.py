"""S8R-4Q: pure synthetic fixture, NOT an authenticated trust gate.

Manifest, checkpoint, and envelope arrive as untrusted Python dictionaries.
Their self-consistency is NOT identity or release attestation. All results HOLD.
No file I/O, imports from live bot, network, or trading execution.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Mapping

H40 = re.compile(r"^[a-f0-9]{40}$")
H64 = re.compile(r"^[a-f0-9]{64}$")
H32 = re.compile(r"^[a-f0-9]{32}$")
MANIFEST = frozenset({
    "source_sha", "producer_uid", "stream_id", "boot_id", "release_approved",
})
CHECKPOINT = frozenset({
    "source_sha", "producer_uid", "stream_id", "boot_id",
    "generation", "receipt_sha256", "invocation_id", "evaluated_at",
})
ENVELOPE = frozenset({
    "source_sha", "producer_uid", "stream_id", "boot_id",
    "generation", "previous_receipt_sha256", "receipt_sha256",
    "invocation_id", "evaluated_at",
})


def _hold(reason: str, sequence_consistent: bool = False) -> dict[str, Any]:
    return {
        "status": "HOLD_UNAUTHENTICATED",
        "reason": reason,
        "sequence_consistent": sequence_consistent,
        "independent_manifest_attested": False,
        "protected_store_attested": False,
        "producer_identity_attested": False,
        "order_isolation_attested": False,
        "ready_authorized": False,
        "paper_authorized": False,
        "exchange_order_authorized": False,
        "deployment_authorized": False,
    }


def _timestamp(value: Any) -> datetime | None:
    if not isinstance(value, str) or len(value) > 48:
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (ValueError, OverflowError):
        return None
    if dt.tzinfo is None or dt.utcoffset() is None:
        return None
    if dt.utcoffset().total_seconds() != 0:
        return None
    return dt.astimezone(timezone.utc)


def validate_fixture(
    manifest: Mapping[str, Any] | None,
    checkpoint: Mapping[str, Any] | None,
    envelope: Mapping[str, Any] | None,
    *,
    allow_epoch_reset: bool = False,
) -> dict[str, Any]:
    """Only check *synthetic* sequence claims; cannot grant authority."""
    if not isinstance(manifest, dict) or set(manifest) != MANIFEST:
        return _hold("MANIFEST_MISSING_OR_SCHEMA_INVALID")
    if not isinstance(envelope, dict) or set(envelope) != ENVELOPE:
        return _hold("ENVELOPE_MISSING_OR_SCHEMA_INVALID")
    if not isinstance(checkpoint, dict):
        # In-band allow_epoch_reset is intentionally non-authoritative.
        return _hold("NO_CONSUMER_OWNED_CHECKPOINT_OR_RESET_NOT_ATTESTED")
    if set(checkpoint) != CHECKPOINT:
        return _hold("CHECKPOINT_SCHEMA_INVALID")
    for item in (manifest, checkpoint, envelope):
        if not isinstance(item["source_sha"], str) or not H40.fullmatch(item["source_sha"]):
            return _hold("SOURCE_SHA_INVALID")
        if type(item["producer_uid"]) is not int or item["producer_uid"] <= 0:
            return _hold("PRODUCER_UID_INVALID")
        if any(not isinstance(item[key], str) or not H32.fullmatch(item[key])
               for key in ("stream_id", "boot_id")):
            return _hold("STREAM_BOOT_ID_INVALID")
    if manifest["release_approved"] is not True:
        return _hold("MANIFEST_NOT_APPROVED")
    for item in (checkpoint, envelope):
        if any(item[key] != manifest[key] for key in (
            "source_sha", "producer_uid", "stream_id", "boot_id",
        )):
            return _hold("IDENTITY_DRIFT")
    for item in (checkpoint, envelope):
        if type(item["generation"]) is not int or not 1 <= item["generation"] < 2**63:
            return _hold("GENERATION_INVALID")
        if not isinstance(item["receipt_sha256"], str) or not H64.fullmatch(
            item["receipt_sha256"]
        ):
            return _hold("RECEIPT_HASH_INVALID")
        if not isinstance(item["invocation_id"], str) or not H32.fullmatch(
            item["invocation_id"]
        ):
            return _hold("INVOCATION_INVALID")
    if (not isinstance(envelope["previous_receipt_sha256"], str)
            or not H64.fullmatch(envelope["previous_receipt_sha256"])):
        return _hold("PREDECESSOR_HASH_INVALID")
    if envelope["generation"] != checkpoint["generation"] + 1:
        return _hold("REPLAY_ROLLBACK_OR_GENERATION_GAP")
    if envelope["previous_receipt_sha256"] != checkpoint["receipt_sha256"]:
        return _hold("PREDECESSOR_HASH_MISMATCH")
    if envelope["invocation_id"] == checkpoint["invocation_id"]:
        return _hold("REUSED_INVOCATION")
    before = _timestamp(checkpoint["evaluated_at"])
    after = _timestamp(envelope["evaluated_at"])
    if before is None or after is None or not after > before:
        return _hold("TIMESTAMP_INVALID_OR_NOT_MONOTONIC")
    # All three inputs could have been forged by the same mutable writer.
    return _hold("STRUCTURAL_MATCH_NOT_INDEPENDENT_ATTESTATION", True)


if __name__ == "__main__":
    print("Synthetic-only fixture. No activation or production consumer.")
    raise SystemExit(4)
