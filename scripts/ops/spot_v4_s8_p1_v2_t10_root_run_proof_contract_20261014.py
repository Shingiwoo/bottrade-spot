#!/usr/bin/env python3
"""T10 standalone root-supervisor Stage V2 run evidence verifier (SOURCE ONLY).

Requires a separate ROOT-owned HMAC key and an independently reviewed
kernel-SO_PEERCRED/cgroup-authenticating producer before it can be used. This
module NEVER signs evidence, reads a secret, runs a service or confers READY.
The T9 natural-once operator deliberately does NOT invoke it or exit zero.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import hmac
import json
import re
from typing import Mapping, Any

MODEL = "SPOT_V4_STAGE_V2_ROOT_SUPERVISOR_ATTESTATION_V1"
ATTESTOR = "ROOT_SUPERVISOR_SO_PEERCRED_CGROUP_V1"
HEX40 = re.compile(r"[a-f0-9]{40}\Z")
HEX64 = re.compile(r"[a-f0-9]{64}\Z")
RUN = re.compile(r"[A-Za-z0-9_-]{16,48}\Z")
FIELDS = frozenset({
    "model", "attestor", "run_id", "source_sha", "systemd_unit",
    "source_executable", "attested_peer_uid", "attested_peer_pid",
    "attested_peer_start_ticks", "attested_peer_cgroup",
    "reservation_sha256", "reserved_at", "signed_at",
    "transition_receipt_ids", "execution_effect",
    "authority", "signing_scheme", "mac_sha256",
})


class RunAttributionRejected(ValueError):
    """Proof is absent, malformed, replayed, unscoped or untrusted."""


def _stamp(value: object) -> datetime:
    if not isinstance(value, str) or len(value) > 40:
        raise RunAttributionRejected("BAD_ATTESTATION_TIME")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (ValueError, TypeError) as exc:
        raise RunAttributionRejected("BAD_ATTESTATION_TIME") from exc
    if parsed.tzinfo is None:
        raise RunAttributionRejected("NAIVE_ATTESTATION_TIME")
    return parsed.astimezone(timezone.utc)


def _bytes(packet: Mapping[str, Any]) -> bytes:
    try:
        return json.dumps(
            packet, sort_keys=True, separators=(",", ":"), allow_nan=False,
            ensure_ascii=True,
        ).encode("ascii")
    except (ValueError, TypeError, UnicodeError) as exc:
        raise RunAttributionRejected("INVALID_PROOF_JSON") from exc


def verify_root_supervisor_proof(
    *,
    packet: Mapping[str, Any],
    root_private_key: bytes,
    run_id: str,
    source_sha: str,
    reservation_sha256: str,
    reserved_at: str,
    checked_at: str,
    validated_rows_before: list[dict],
    validated_rows_after: list[dict],
    expected_owner_uid: int = 979,
) -> tuple[str, ...]:
    """Verify *additional* root-attested origin of new native Stage V2 rows.

    Preconditions NOT granted by this function: privileged caller has checked
    a root-private key, source code is reviewed, and both ledger states were
    already checked with fd-pinned owner/chain validation. A root supervisor
    must independently check Linux SO_PEERCRED, peer starttime and cgroup,
    then sign ONLY its observed producer's exact fsynced receipt IDs. NEVER
    sign client-supplied claims or mere environment run_id.

    A matching HMAC alone does NOT validate an untrusted root signer.
    """
    if not isinstance(packet, Mapping) or frozenset(packet) != FIELDS:
        raise RunAttributionRejected("PROOF_SCHEMA_DRIFT")
    if not isinstance(root_private_key, bytes) or len(root_private_key) < 32:
        raise RunAttributionRejected("ROOT_SECRET_UNAVAILABLE")
    if not (isinstance(run_id, str) and RUN.fullmatch(run_id)
            and isinstance(source_sha, str) and HEX40.fullmatch(source_sha)
            and isinstance(reservation_sha256, str)
            and HEX64.fullmatch(reservation_sha256)):
        raise RunAttributionRejected("REQUEST_IDENTITY_INVALID")
    unit = "spot-p1-stage-v2-" + run_id.lower() + ".service"
    executable = "/opt/bottrade-spot/releases/" + source_sha + (
        "/venv/bin/python"
    )
    if (packet["model"] != MODEL
            or packet["attestor"] != ATTESTOR
            or packet["run_id"] != run_id
            or packet["source_sha"] != source_sha
            or packet["reservation_sha256"] != reservation_sha256
            or packet["systemd_unit"] != unit
            or packet["source_executable"] != executable
            or packet["attested_peer_uid"] != expected_owner_uid
            or type(packet["attested_peer_pid"]) is not int
            or packet["attested_peer_pid"] <= 1
            or type(packet["attested_peer_start_ticks"]) is not int
            or packet["attested_peer_start_ticks"] <= 0
            or packet["attested_peer_cgroup"] != "/system.slice/" + unit
            or packet["execution_effect"] != "NONE"
            or packet["authority"] != "WATCH_ONLY"
            or packet["signing_scheme"] != "HMAC_SHA256_ROOT_PRIVATE"):
        raise RunAttributionRejected("ATTESTED_ORIGIN_MISMATCH")
    if packet["reserved_at"] != reserved_at:
        raise RunAttributionRejected("RESERVATION_IDENTITY_DRIFT")
    reserved = _stamp(reserved_at)
    signed = _stamp(packet["signed_at"])
    checked = _stamp(checked_at)
    if not reserved <= signed <= checked or (checked - reserved).total_seconds() > 1200:
        raise RunAttributionRejected("PROOF_OUTSIDE_RUN_WINDOW")
    ids = packet["transition_receipt_ids"]
    if (not isinstance(ids, list) or not 1 <= len(ids) <= 5
            or any(not isinstance(v, str) or not HEX64.fullmatch(v) for v in ids)
            or len(set(ids)) != len(ids)):
        raise RunAttributionRejected("PROOF_TRANSITION_IDS_INVALID")
    if validated_rows_after[:len(validated_rows_before)] != validated_rows_before:
        raise RunAttributionRejected("LEDGER_PREFIX_CHANGED")
    newly_appended = validated_rows_after[len(validated_rows_before):]
    matches = {r.get("receipt_id"): r for r in newly_appended if isinstance(r, dict)}
    if len(matches) != len(newly_appended):
        raise RunAttributionRejected("DUPLICATE_NEW_RECEIPTS")
    for rid in ids:
        row = matches.get(rid)
        if (not isinstance(row, dict)
                or row.get("source_release_sha") != source_sha
                or row.get("previous_episode_receipt_id") is None
                or row.get("previous_stage") in (None, "UNAVAILABLE")
                or row.get("stage") in (None, "PRE_GAINER")
                or not row.get("event_kind")
                or not reserved <= _stamp(row.get("evaluated_at")) <= signed):
            raise RunAttributionRejected("CLAIMED_PRODUCER_ROW_NOT_NATIVE")
    supplied = packet["mac_sha256"]
    if not isinstance(supplied, str) or not HEX64.fullmatch(supplied):
        raise RunAttributionRejected("MALFORMED_ROOT_MAC")
    unsigned = {k: v for k, v in packet.items() if k != "mac_sha256"}
    expected = hmac.new(root_private_key, _bytes(unsigned), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(supplied, expected):
        raise RunAttributionRejected("ROOT_MAC_MISMATCH")
    # Safe to report validated receipt IDs *to a future reviewed caller*;
    # T9 operator's production exit remains blocked by design.
    return tuple(ids)
