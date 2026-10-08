"""S8R-4U: independent *caller-held* anchor fixture, not production attestation.

The anchor is a frozen in-memory TEST INPUT, never read from the producer
directory. The same UID can forge both files and this input in the sandbox.
No persistence, true separate security principal, signing, or order authority.
All outcomes HOLD; /tmp fixture checkpoint reader is inherited from S8R-4S.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import hmac
from pathlib import Path
from typing import Any

if __name__ == "__main__":
    print("S8R-4U fixture-only independent-anchor model; no production use")
    raise SystemExit(4)

from scripts.spot_v4_s8_consumer_checkpoint_crash_model_v1 import Head, _well_formed
from scripts.spot_v4_s8_sandbox_checkpoint_fsync_v1 import (
    Hold as FixtureHold, read_synthetic, _serialize,
)


@dataclass(frozen=True)
class FixtureAnchor:
    """Synthetic consumer-held head, not backed by protected storage."""
    head: Head
    packet_sha256: str


def make_fixture_anchor(head: Head) -> FixtureAnchor:
    """Only for tests. Never accept a writer-provided value as authenticated."""
    if not isinstance(head, Head) or not _well_formed(head):
        raise ValueError("INVALID_FIXTURE_HEAD")
    return FixtureAnchor(head, hashlib.sha256(_serialize(head)).hexdigest())


def _hold(reason: str, match: bool = False) -> dict[str, Any]:
    return {
        "status": "HOLD_UNAUTHENTICATED",
        "reason": reason,
        "structural_match": match,
        "independent_anchor_authenticated": False,
        "consumer_store_ownership_attested": False,
        "rollback_resistance_attested": False,
        "durable_commit_attested": False,
        "producer_identity_attested": False,
        "canonical_ready_authorized": False,
        "paper_mutation_authorized": False,
        "exchange_order_authorized": False,
        "deployment_authorized": False,
    }


def verify_against_anchor(path: Path, anchor: FixtureAnchor | None) -> dict[str, Any]:
    """Compare a real /tmp fixture file with a separately supplied RAM anchor.

    Treat even perfect matching as HOLD: test construction supplies both.
    """
    if anchor is None:
        return _hold("INDEPENDENT_ANCHOR_MISSING")
    if not isinstance(anchor, FixtureAnchor):
        return _hold("INDEPENDENT_ANCHOR_TYPE_INVALID")
    expected = anchor.head
    if not isinstance(expected, Head) or not _well_formed(expected):
        return _hold("INDEPENDENT_ANCHOR_HEAD_INVALID")
    if (not isinstance(anchor.packet_sha256, str) or
            len(anchor.packet_sha256) != 64 or
            any(c not in "0123456789abcdef" for c in anchor.packet_sha256)):
        return _hold("INDEPENDENT_ANCHOR_DIGEST_INVALID")
    valid_digest = hashlib.sha256(_serialize(expected)).hexdigest()
    if not hmac.compare_digest(anchor.packet_sha256, valid_digest):
        return _hold("ANCHOR_INTERNAL_DIGEST_MISMATCH")
    try:
        current = read_synthetic(path)
    except FixtureHold as exc:
        return _hold("CHECKPOINT_" + str(exc))
    except (OSError, ValueError, TypeError) as exc:
        return _hold("CHECKPOINT_PATH_OR_IO_INVALID")
    if (current.source_sha, current.producer_uid, current.stream_id, current.boot_id) != (
            expected.source_sha, expected.producer_uid,
            expected.stream_id, expected.boot_id):
        return _hold("CHECKPOINT_IDENTITY_OR_EPOCH_CHANGED")
    if current.generation < expected.generation:
        return _hold("ROLLBACK_BELOW_CONSUMER_ANCHOR")
    if current.generation > expected.generation:
        return _hold("UNANCHORED_GENERATION_ADVANCE")
    if (current.receipt_sha256 != expected.receipt_sha256 or
            current.invocation_id != expected.invocation_id or
            current.evaluated_at != expected.evaluated_at):
        return _hold("SAME_GENERATION_RECEIPT_TAMPER")
    observed_digest = hashlib.sha256(_serialize(current)).hexdigest()
    if not hmac.compare_digest(anchor.packet_sha256, observed_digest):
        return _hold("SAME_GENERATION_PACKET_CHANGED")
    return _hold("STRUCTURAL_MATCH_NOT_AUTHENTICATED", True)


def reconcile_ambiguous_commit(
    path: Path, old_anchor: FixtureAnchor | None, proposed_new: Head | None,
) -> dict[str, Any]:
    """Simulate recovery after failed directory fsync without granting success.

    A visible new file after failed fsync is not evidence it survived power
    loss; never automatically advance the held anchor from a producer claim.
    """
    if old_anchor is None:
        return _hold("INDEPENDENT_ANCHOR_MISSING")
    check = verify_against_anchor(path, old_anchor)
    if check["reason"] == "STRUCTURAL_MATCH_NOT_AUTHENTICATED":
        return _hold("OLD_HEAD_VISIBLE_ANCHOR_UNCHANGED", True)
    if (check["reason"] != "UNANCHORED_GENERATION_ADVANCE"
            or not isinstance(proposed_new, Head)
            or not _well_formed(proposed_new)):
        return _hold("RECOVERY_REQUIRES_INDEPENDENT_REVIEW")
    try:
        visible = read_synthetic(path)
    except (FixtureHold, OSError, ValueError, TypeError):
        return _hold("RECOVERY_REQUIRES_INDEPENDENT_REVIEW")
    if visible != proposed_new or visible.generation != old_anchor.head.generation + 1:
        return _hold("RECOVERY_REQUIRES_INDEPENDENT_REVIEW")
    return _hold("NEW_HEAD_VISIBLE_DURABILITY_UNCONFIRMED")
