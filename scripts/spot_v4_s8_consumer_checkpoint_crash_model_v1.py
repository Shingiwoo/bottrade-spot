"""S8R-4R in-memory crash/replay model; strictly NOT production checkpoint IO.

Simulates a consumer-held monotonic head and prepare/commit crash boundaries.
The model cannot attest filesystem ownership, fsync durability, producer
identity, source manifest, exchange/order isolation, or real rollback resistance.
No filesystem, network, subprocess, or trading imports.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import re
from typing import Any

HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
HEX32 = re.compile(r"^[0-9a-f]{32}$")


@dataclass(frozen=True)
class Head:
    source_sha: str
    producer_uid: int
    stream_id: str
    boot_id: str
    generation: int
    receipt_sha256: str
    invocation_id: str
    evaluated_at: str


@dataclass(frozen=True)
class Proposal:
    previous: Head
    proposed: Head


def _utc(value: str) -> datetime | None:
    if not isinstance(value, str) or len(value) > 48:
        return None
    try:
        x = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if x.tzinfo is None or x.utcoffset() is None:
            return None
        if x.utcoffset().total_seconds() != 0:
            return None
        return x.astimezone(timezone.utc)
    except (ValueError, TypeError, OverflowError):
        return None


def _well_formed(head: Head) -> bool:
    return (
        isinstance(head.source_sha, str) and HEX40.fullmatch(head.source_sha) is not None
        and type(head.producer_uid) is int and 0 < head.producer_uid < 65536
        and isinstance(head.stream_id, str) and HEX32.fullmatch(head.stream_id) is not None
        and isinstance(head.boot_id, str) and HEX32.fullmatch(head.boot_id) is not None
        and type(head.generation) is int and 1 <= head.generation < 2**63
        and isinstance(head.receipt_sha256, str)
        and HEX64.fullmatch(head.receipt_sha256) is not None
        and isinstance(head.invocation_id, str)
        and HEX32.fullmatch(head.invocation_id) is not None
        and _utc(head.evaluated_at) is not None
    )


def verdict(reason: str, *, structural_match: bool = False) -> dict[str, Any]:
    return {
        "status": "HOLD_UNAUTHENTICATED",
        "reason": reason,
        "synthetic_checkpoint_advanced": structural_match,
        "independent_manifest_attested": False,
        "durability_fsync_attested": False,
        "protected_filesystem_attested": False,
        "process_isolation_attested": False,
        "canonical_ready_authorized": False,
        "paper_mutation_authorized": False,
        "exchange_order_authorized": False,
        "deployment_authorized": False,
    }


class SimulatedCrash(RuntimeError):
    """Only simulated interruption, never process kill."""


class ModelStore:
    """Not a durable store. Represents trusted consumer head in RAM only."""

    def __init__(self, head: Head | None):
        self.head = head
        self.prepared: Proposal | None = None

    def propose(self, next_head: Head | None, *, previous_hash: str,
                pinned_source_sha: str | None) -> tuple[Proposal | None, dict[str, Any]]:
        current = self.head
        if current is None:
            return None, verdict("MISSING_CONSUMER_CHECKPOINT_NO_IMPLICIT_GENESIS")
        if not isinstance(current, Head) or not _well_formed(current):
            return None, verdict("CORRUPT_CONSUMER_CHECKPOINT")
        if not isinstance(next_head, Head) or not _well_formed(next_head):
            return None, verdict("INVALID_NEXT_RECEIPT")
        if not isinstance(pinned_source_sha, str) or not HEX40.fullmatch(pinned_source_sha):
            return None, verdict("NO_VERIFIED_RELEASE_EXPECTATION")
        if pinned_source_sha != current.source_sha:
            return None, verdict("SOURCE_HEAD_NOT_PINNED")
        if next_head.source_sha != pinned_source_sha:
            return None, verdict("SOURCE_CHANGED")
        if (next_head.producer_uid != current.producer_uid
                or next_head.stream_id != current.stream_id
                or next_head.boot_id != current.boot_id):
            return None, verdict("IDENTITY_OR_EPOCH_CHANGED")
        if next_head.generation != current.generation + 1:
            return None, verdict("REPLAY_ROLLBACK_OR_GENERATION_GAP")
        if previous_hash != current.receipt_sha256:
            return None, verdict("PREDECESSOR_CHECKPOINT_LINK_MISMATCH")
        if next_head.invocation_id == current.invocation_id:
            return None, verdict("INVOCATION_REUSE")
        if not _utc(next_head.evaluated_at) > _utc(current.evaluated_at):
            return None, verdict("CLOCK_NOT_MONOTONIC")
        return Proposal(previous=current, proposed=next_head), verdict(
            "SYNTHETIC_PROPOSAL_ONLY_NOT_ATTESTED"
        )

    def commit(self, proposal: Proposal | None, *,
               crash_at: str | None = None) -> dict[str, Any]:
        """Crash stages represent intended fsync/rename boundaries, not real IO."""
        if not isinstance(proposal, Proposal):
            return verdict("MISSING_PROPOSAL")
        if self.prepared is not None:
            return verdict("PREPARED_TRANSACTION_UNRESOLVED")
        if self.head != proposal.previous:
            return verdict("CONSUMER_CHECKPOINT_CAS_CONFLICT")
        if crash_at not in (None, "before_prepare", "after_prepare",
                            "after_commit"):
            return verdict("UNKNOWN_CRASH_POINT")
        if crash_at == "before_prepare":
            raise SimulatedCrash("before_prepare")
        self.prepared = proposal
        if crash_at == "after_prepare":
            raise SimulatedCrash("after_prepare")
        # Simulates an atomic head replacement after a durable write barrier.
        self.head = proposal.proposed
        self.prepared = None
        if crash_at == "after_commit":
            raise SimulatedCrash("after_commit")
        return verdict("SYNTHETIC_HEAD_ADVANCED_BUT_UNAUTHENTICATED",
                       structural_match=True)

    def recover(self) -> dict[str, Any]:
        """Discard uncommitted proposal: never replay producer claim as head."""
        self.prepared = None
        if self.head is None or not _well_formed(self.head):
            return verdict("RECOVERY_NO_TRUSTED_CHECKPOINT")
        return verdict("RECOVERY_HEAD_PRESERVED_NOT_ATTESTED")


if __name__ == "__main__":
    print("S8R-4R synthetic-only in-memory model; no disk or production IO")
    raise SystemExit(4)
