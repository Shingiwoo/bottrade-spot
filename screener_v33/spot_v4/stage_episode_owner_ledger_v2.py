"""Protected Stage V2 append-only owner ledger adapter — NOT runtime-wired.

The future existing Unified Opportunity owner (only) can call seed_from_v1()
under the same lock as the V1 owner. It never opens networks, scans markets,
modifies V1 records or authorizes READY. Current production does NOT call it.

Causal contract: both ledgers are opened relative to an independently trusted
owner state directory with O_NOFOLLOW; real owner UID and non-writable group/
other modes are mandatory. A V2 ledger chain is verified before append.
No user-supplied digest or raw synthetic receipt can authorize enrollment.
"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import stat
from typing import Any, Mapping

from .stage_episode_continuity_v2 import (
    MODEL, PRIOR_MODEL, _digest, _stamp, seal_new_stage_seed_v2,
)

V1_LEDGER = "stage_provenance_receipts.jsonl"
V2_LEDGER = "stage_episode_continuity_v2.jsonl"
OWNER_LOCK = ".stage_provenance.lock"
MAX_FILE_BYTES = 8_000_000
MAX_LINE_BYTES = 200_000


def _open_owner_directory(root: Path) -> int:
    # The caller MUST bind root to the canonical existing Opportunity state
    # dir. An untrusted arbitrary path is not a runtime authority.
    if not root.is_absolute() or root.is_symlink():
        raise ValueError("UNTRUSTED_STAGE_OWNER_ROOT")
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        st = os.fstat(fd)
        if (not stat.S_ISDIR(st.st_mode) or st.st_uid != os.geteuid()
                or st.st_mode & 0o022):
            raise ValueError("STAGE_OWNER_DIRECTORY_PERMISSIONS")
        return fd
    except BaseException:
        os.close(fd)
        raise


def _read_ledger(dirfd: int, name: str, *, required: bool) -> list[dict[str, Any]]:
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC
    try:
        fd = os.open(name, flags, dir_fd=dirfd)
    except FileNotFoundError:
        if required:
            raise ValueError("REQUIRED_V1_LEDGER_MISSING")
        return []
    try:
        st = os.fstat(fd)
        if (not stat.S_ISREG(st.st_mode) or st.st_uid != os.geteuid()
                or st.st_mode & 0o022 or st.st_nlink != 1
                or st.st_size > MAX_FILE_BYTES):
            raise ValueError("UNTRUSTED_OR_OVERSIZE_OWNER_LEDGER")
        data = bytearray()
        while True:
            part = os.read(fd, min(65536, MAX_FILE_BYTES + 1 - len(data)))
            if not part:
                break
            data.extend(part)
            if len(data) > MAX_FILE_BYTES:
                raise ValueError("OWNER_LEDGER_TOO_LARGE")
    finally:
        os.close(fd)
    if data and not data.endswith(b"\n"):
        raise ValueError("TRUNCATED_OWNER_LEDGER")
    rows = []
    for line in data.splitlines():
        if not line or len(line) > MAX_LINE_BYTES:
            raise ValueError("MALFORMED_OWNER_LEDGER_LINE")
        try:
            value = json.loads(line)
        except (UnicodeError, ValueError) as exc:
            raise ValueError("MALFORMED_OWNER_LEDGER_JSON") from exc
        if not isinstance(value, dict):
            raise ValueError("OWNER_LEDGER_NOT_OBJECT")
        receipt_id = value.get("receipt_id")
        if (not isinstance(receipt_id, str)
                or receipt_id != _digest({k: v for k, v in value.items()
                                          if k != "receipt_id"})):
            raise ValueError("OWNER_LEDGER_HASH_MISMATCH")
        rows.append(value)
    return rows


def _read_owner_snapshot(dirfd: int) -> Mapping[str, Any]:
    fd = os.open("latest.json", os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC,
                 dir_fd=dirfd)
    try:
        st = os.fstat(fd)
        if (not stat.S_ISREG(st.st_mode) or st.st_uid != os.geteuid()
                or st.st_mode & 0o022 or st.st_nlink != 1
                or st.st_size > MAX_FILE_BYTES):
            raise ValueError("UNTRUSTED_OPPORTUNITY_SNAPSHOT")
        raw = os.read(fd, MAX_FILE_BYTES + 1)
        if len(raw) > MAX_FILE_BYTES:
            raise ValueError("UNBOUNDED_OPPORTUNITY_SNAPSHOT")
        record = json.loads(raw)
        if not isinstance(record, Mapping) or record.get("model") != "SPOT_V4_UNIFIED_OPPORTUNITY_V1":
            raise ValueError("OPPORTUNITY_SNAPSHOT_MODEL_MISMATCH")
        return record
    finally:
        os.close(fd)


@contextmanager
def _locked_dir(root: Path):
    dirfd = _open_owner_directory(root)
    try:
        lockfd = os.open(
            OWNER_LOCK,
            os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_CLOEXEC,
            0o600, dir_fd=dirfd,
        )
        try:
            st = os.fstat(lockfd)
            if (not stat.S_ISREG(st.st_mode) or st.st_uid != os.geteuid()
                    or st.st_mode & 0o077 or st.st_nlink != 1):
                raise ValueError("UNTRUSTED_OWNER_LOCK")
            fcntl.flock(lockfd, fcntl.LOCK_EX)
            yield dirfd
        finally:
            fcntl.flock(lockfd, fcntl.LOCK_UN)
            os.close(lockfd)
    finally:
        os.close(dirfd)


def _check_v2_chain(rows: list[dict[str, Any]]) -> None:
    prev = None
    seen = set()
    for row in rows:
        if (row.get("model") != PRIOR_MODEL
                or row.get("status") != "PASS_CAUSAL_STAGE_RECEIPT_WATCH_ONLY"
                or row.get("decision_authority") != "NONE"
                or row.get("stage_carryover_authorized") is not False
                or any(row.get(key) is not False for key in (
                    "ready_mutation", "paper_mutation",
                    "telegram_mutation", "be_mutation",
                    "live_order_change",
                ))
                or row.get("previous_v2_receipt_id") != prev):
            raise ValueError("INVALID_V2_OWNER_LEDGER_CHAIN")
        if row["receipt_id"] in seen:
            raise ValueError("DUPLICATE_V2_OWNER_LEDGER_ID")
        stage = row.get("stage_state")
        if not isinstance(stage, Mapping) or stage.get("stage") != (
                row.get("stage") if row.get("stage") else stage.get("stage")):
            raise ValueError("V2_STAGE_STATE_NOT_ATTESTED")
        if (stage.get("ready_mutation") is not False
                or stage.get("paper_mutation") is not False
                or stage.get("be_mutation") is not False
                or stage.get("live_order_change") is not False
                or stage.get("decision_authority") != "NONE"):
            raise ValueError("V2_STAGE_AUTHORITY_CHANGED")
        if row.get("previous_episode_receipt_id") is not None:
            parent = next((r for r in rows if r.get("receipt_id") ==
                           row["previous_episode_receipt_id"]), None)
            if (parent is None or parent["receipt_id"] not in seen
                or parent.get("opportunity_id") != row.get("opportunity_id")
                or parent.get("episode_index") != row.get("episode_index")
                or parent.get("symbol") != row.get("symbol")
                or parent.get("stage_state", {}).get("stage") != row.get("previous_stage")
                or _stamp(parent.get("source_close_time")) is None
                or _stamp(row.get("source_close_time")) is None
                or _stamp(parent["source_close_time"]) >= _stamp(row["source_close_time"])):
                raise ValueError("INVALID_V2_EPISODE_CAUSAL_LINK")
        seen.add(row["receipt_id"])
        prev = row["receipt_id"]


def _append_checked(
    dirfd: int, receipt: Mapping[str, Any], expected_count: int,
    *, expected_tail_receipt_id: str | None,
) -> dict[str, Any]:
    """CAS-guarded append under the caller's owner flock; fsync witness only.

    The native owner must already have verified the V2 chain and be holding
    its original exclusive lock. This rechecks actual durable count and tail
    just before append. A witness says which bytes THIS append fsynced;
    it is not ROOT-signed producer identity or a natural acceptance proof.
    """
    payload = (json.dumps(
        receipt, sort_keys=True, separators=(",", ":"), allow_nan=False,
    ) + "\n").encode("utf-8")
    if len(payload) > MAX_LINE_BYTES:
        raise ValueError("V2_RECEIPT_TOO_LARGE")
    if (type(expected_count) is not int or expected_count < 0
            or (expected_tail_receipt_id is not None and (
                not isinstance(expected_tail_receipt_id, str)
                or len(expected_tail_receipt_id) != 64))
            or (expected_count == 0) != (expected_tail_receipt_id is None)):
        raise ValueError("INVALID_EXPECTED_LEDGER_TAIL")
    if (receipt.get("previous_v2_receipt_id") != expected_tail_receipt_id
            or receipt.get("receipt_id") != _digest({
                k: v for k, v in receipt.items() if k != "receipt_id"
            })):
        raise ValueError("NEW_V2_RECEIPT_PARENT_OR_HASH_MISMATCH")
    # Future owner must use a private dir with strict user-only access; a
    # pre-existing file must be owner-only and cannot be linked elsewhere.
    fd = os.open(
        V2_LEDGER, os.O_WRONLY | os.O_APPEND
        | (os.O_CREAT if expected_count == 0 else 0)
        | os.O_NOFOLLOW | os.O_CLOEXEC,
        0o600, dir_fd=dirfd,
    )
    try:
        st = os.fstat(fd)
        if (not stat.S_ISREG(st.st_mode) or st.st_uid != os.geteuid()
                or st.st_mode & 0o077 or st.st_nlink != 1
                or st.st_size > MAX_FILE_BYTES
                or st.st_size + len(payload) > MAX_FILE_BYTES):
            raise ValueError("V2_APPEND_TARGET_UNTRUSTED")
        # The previous snapshot may have become stale, or a concurrent
        # nonconforming writer may have appended despite the owner flock.
        # Reopen and re-hash the bounded ledger under that SAME owner lock.
        existing = _read_ledger(dirfd, V2_LEDGER, required=True)
        tail = existing[-1]["receipt_id"] if existing else None
        if len(existing) != expected_count or tail != expected_tail_receipt_id:
            raise ValueError("V2_APPEND_STALE_OWNER_LEDGER_CAS")
        # Protect against a path replacement between writer and ledger-read
        # opens, even by a same-UID non-locking actor.
        checkfd = os.open(
            V2_LEDGER, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC,
            dir_fd=dirfd,
        )
        try:
            chk = os.fstat(checkfd)
            if (chk.st_dev != st.st_dev or chk.st_ino != st.st_ino
                    or chk.st_size != st.st_size or chk.st_nlink != 1):
                raise ValueError("V2_APPEND_LEDGER_INODE_CHANGED")
        finally:
            os.close(checkfd)
        before = os.fstat(fd)
        if before.st_size != st.st_size:
            raise ValueError("V2_APPEND_SIZE_CHANGED_BEFORE_WRITE")
        written = 0
        while written < len(payload):
            n = os.write(fd, payload[written:])
            if n <= 0:
                raise OSError("V2_SHORT_WRITE")
            written += n
        os.fsync(fd)
        after = os.fstat(fd)
        if (after.st_dev != st.st_dev or after.st_ino != st.st_ino
                or after.st_size != st.st_size + len(payload)):
            raise ValueError("V2_APPEND_SIZE_CHANGED_AFTER_FSYNC")
        witness = {
            "receipt_id": receipt["receipt_id"],
            "prior_receipt_id": expected_tail_receipt_id,
            "prior_count": expected_count,
            "device": st.st_dev, "inode": st.st_ino,
            "start_offset": st.st_size, "end_offset": after.st_size,
            "payload_sha256": hashlib.sha256(payload).hexdigest(),
            "file_fsynced": True, "authority": "WATCH_ONLY",
            "execution_effect": "NONE",
        }
    finally:
        os.close(fd)
    os.fsync(dirfd)
    return witness


def seed_from_verified_v1_owner(
    *, owner_state_root: Path, source_receipt_id: str,
    source_release_sha: str, activation_watermark: str,
    expected_first_seen_at: str,
    expected_source_packets: Mapping[str, Mapping[str, Any]] | None = None,
) -> dict[str, Any]:
    """One-owner fresh PRE_GAINER V1 receipt → V2 seed, fail closed.

    The owner must pass its canonical root, exact staged release SHA and a
    separately approved activation watermark AND independently verified,
    root-owned exact-SHA operator marker. The adapter itself reads V1
    ledger under the original V1 owner lock. Never trust the caller's record.
    V2 seed append is exactly-once; retries return an idempotent WAIT.
    """
    out = {
        "model": MODEL, "status": "WAIT_OWNER_V2_SEED",
        "reason": None, "appended": 0, "decision_authority": "NONE",
        "ready_mutation": False, "paper_mutation": False,
        "telegram_mutation": False, "be_mutation": False,
        "live_order_change": False,
    }
    def wait(reason):
        out["reason"] = reason
        return out
    if (not isinstance(source_receipt_id, str)
            or len(source_receipt_id) != 64
            or _stamp(activation_watermark) is None):
        return wait("EXPLICIT_OWNER_SEED_PARAMS_MISSING")

    # Use the SAME root-owned exact-SHA guard as T1/T2, not merely a
    # watermark supplied by a future caller. Lazy import avoids a circular
    # module initialization: the writer imports this ledger adapter.
    from .stage_episode_transition_writer_v2 import _operator_approved
    if not _operator_approved(owner_state_root, source_release_sha,
                              datetime.now(timezone.utc).isoformat()):
        return wait("ROOT_OPERATOR_EXACT_RELEASE_APPROVAL_MISSING")

    with _locked_dir(owner_state_root) as dirfd:
        rows_v1 = _read_ledger(dirfd, V1_LEDGER, required=True)
        rows_v2 = _read_ledger(dirfd, V2_LEDGER, required=False)
        _check_v2_chain(rows_v2)
        matches = [r for r in rows_v1 if r.get("receipt_id") == source_receipt_id]
        if len(matches) != 1:
            return wait("OWNER_V1_RECEIPT_NOT_UNIQUE_OR_ABSENT")
        old = matches[0]
        # Bind approval to the actual, hash-verified V1 source evaluation
        # rather than to the caller activation_watermark. This prevents
        # onboarding a receipt issued before the root approval window.
        if not _operator_approved(owner_state_root, source_release_sha,
                                  old.get("evaluated_at")):
            return wait("ROOT_OPERATOR_APPROVAL_INVALID_FOR_V1_RECEIPT")
        # Derive the immutable first-seen/episode from the actual
        # source-owner latest snapshot, not an arbitrary caller assertion.
        latest = _read_owner_snapshot(dirfd)
        available = latest.get("opportunities")
        if not isinstance(available, list):
            return wait("OWNER_CURRENT_OPPORTUNITY_ROWS_MISSING")
        current = [
            v for v in available if isinstance(v, Mapping)
            and v.get("opportunity_id") == old.get("opportunity_id")
            and v.get("symbol") == old.get("symbol")
            and v.get("episode_index") == old.get("episode_index")
        ]
        if len(current) != 1:
            return wait("OWNER_OPPORTUNITY_EPISODE_JOIN_FAILED")
        if (current[0].get("first_seen_at") != expected_first_seen_at
                or _digest(current[0]) !=
                    (old.get("source_packet_sha256") or {}).get("opportunity")):
            return wait("OWNER_OPPORTUNITY_SOURCE_HASH_MISMATCH")
        # The existing owner passes the SAME native packet used for V1.
        # Check all four protected source snapshots AGAIN under the V2
        # lock, after V1 has released its lock; no silent re-fetch.
        if expected_source_packets is not None:
            from .stage_episode_transition_writer_v2 import (
                _read_sibling_row, SOURCE_OWNERS,
            )
            hashes = old.get("source_packet_sha256") or {}
            for key in ("opportunity", "market_context", "phase3",
                        "generation", "native_htf"):
                pkt = expected_source_packets.get(key)
                if not isinstance(pkt, Mapping) or hashes.get(key) != _digest(pkt):
                    return wait("OWNER_SEED_SOURCE_PACKET_DRIFT_" + key.upper())
                if key == "opportunity":
                    if _digest(current[0]) != _digest(pkt):
                        return wait("OWNER_SEED_LATEST_OPPORTUNITY_DRIFT")
                elif key != "native_htf":
                    folder, model = SOURCE_OWNERS[key]
                    if not _read_sibling_row(owner_state_root, folder, model,
                                             old["opportunity_id"], pkt):
                        return wait("OWNER_SEED_PROTECTED_SOURCE_DRIFT_" + key.upper())
        # This root may contain legacy V1 rows. Only a freshly issued source
        # receipt not already backed by V2 qualifies; never seed old rows.
        if any(r.get("original_v1_receipt_id") == source_receipt_id
               for r in rows_v2):
            return wait("V2_SEED_ALREADY_EXISTS_NOOP")
        # An episode can never get another seed before the prior episode has
        # been independently resolved/closed. This limited v1 bridge only
        # accepts its very first initial PRE_GAINER state.
        if any(r.get("opportunity_id") == old.get("opportunity_id")
               and r.get("episode_index") == old.get("episode_index")
               for r in rows_v2):
            return wait("V2_EPISODE_ALREADY_HAS_ROOT")
        proposed = seal_new_stage_seed_v2(
            source_receipt_v1=old,
            source_ledger_digest=source_receipt_id,
            first_seen_at=expected_first_seen_at,
            source_release_sha=source_release_sha,
            activation_watermark=activation_watermark,
        )
        if proposed["status"] != "PASS_NEW_V2_SEED_WATCH_ONLY":
            return wait("V2_CONTRACT_" + str(proposed.get("blocker") or "UNKNOWN"))
        rec = dict(proposed["receipt"])
        rec["previous_v2_receipt_id"] = rows_v2[-1]["receipt_id"] if rows_v2 else None
        rec["previous_episode_receipt_id"] = None
        rec["receipt_id"] = _digest({k: v for k, v in rec.items()
                                      if k != "receipt_id"})
        # Revocation during validation also aborts the append. No marker
        # may be created, edited or inferred by this research-only module.
        if not _operator_approved(owner_state_root, source_release_sha,
                                  old.get("evaluated_at")):
            return wait("ROOT_OPERATOR_APPROVAL_REVOKED_BEFORE_SEED_APPEND")
        _append_checked(dirfd, rec, len(rows_v2),
                        expected_tail_receipt_id=(rows_v2[-1]["receipt_id"] if rows_v2 else None))
        out["status"] = "PASS_NEW_V2_SEED_APPEND_WATCH_ONLY"
        out["appended"] = 1
        return out


def review_continuity_from_existing_owner_v2(
    *, owner_state_root: Path, opportunity: Mapping[str, Any],
    market_context: Mapping[str, Any], generation: Mapping[str, Any],
    phase3: Mapping[str, Any], native_htf: Mapping[str, Any],
    source_release_sha: str, current_closed_1h_at: str,
    evaluated_at: str,
) -> dict[str, Any]:
    """Owner-ledger-backed READ ONLY V2 proposal for a natural T1.

    This does not append a Stage or call any strategy/admission code.
    The existing owner must supply native HTF from its trusted causal source;
    all external packet IDs and closes are revalidated by the pure V2
    helper. No symbol-only join and no caller-provided previous digest.
    """
    from .stage_episode_continuity_v2 import verify_stage_episode_continuity_v2

    no = {
        "model": MODEL, "status": "WAIT_OWNER_V2_CONTINUITY",
        "reason": None, "prior_stage_for_current": None,
        "decision_authority": "NONE", "ready_mutation": False,
        "paper_mutation": False, "be_mutation": False,
        "telegram_mutation": False, "live_order_change": False,
    }
    def wait(reason):
        no["reason"] = reason
        return no

    if not isinstance(opportunity, Mapping):
        return wait("CURRENT_OPPORTUNITY_REQUIRED")
    with _locked_dir(owner_state_root) as dirfd:
        snapshot = _read_owner_snapshot(dirfd)
        matches = [
            row for row in (snapshot.get("opportunities") or [])
            if isinstance(row, Mapping)
            and row.get("opportunity_id") == opportunity.get("opportunity_id")
            and row.get("symbol") == opportunity.get("symbol")
            and row.get("episode_index") == opportunity.get("episode_index")
        ]
        if len(matches) != 1 or _digest(matches[0]) != _digest(opportunity):
            return wait("CURRENT_OPPORTUNITY_OWNER_SNAPSHOT_MISMATCH")
        ledger = _read_ledger(dirfd, V2_LEDGER, required=False)
        _check_v2_chain(ledger)
        cohort = [
            row for row in ledger
            if row.get("opportunity_id") == opportunity.get("opportunity_id")
            and row.get("symbol") == opportunity.get("symbol")
            and row.get("episode_index") == opportunity.get("episode_index")
        ]
        if not cohort:
            return wait("NO_TRUSTED_V2_EPISODE_SEED")
        prior = cohort[-1]
        if prior.get("source_release_sha") != source_release_sha:
            return wait("TRUSTED_V2_SOURCE_RELEASE_MISMATCH")
        evaluated = verify_stage_episode_continuity_v2(
            prior_receipt=prior, prior_ledger_digest=prior["receipt_id"],
            opportunity=opportunity, market_context=market_context,
            generation=generation, phase3=phase3, native_htf=native_htf,
            source_release_sha=source_release_sha,
            current_closed_1h_at=current_closed_1h_at,
            evaluated_at=evaluated_at,
        )
        if evaluated["status"] != "PASS_CAUSAL_EPISODE_CONTINUITY_WATCH_ONLY":
            return wait(str(evaluated.get("blocker") or "CONTINUITY_NOT_PASS"))
        # The validated prior Stage is review-only and still has zero trading
        # authority. The future existing Stage builder owns the actual new
        # closed-bar transition, under a distinct reviewed integration gate.
        no["status"] = "PASS_OWNER_LEDGER_BACKED_STAGE_BRIDGE_REVIEW_ONLY"
        no["reason"] = None
        no["prior_stage_for_current"] = evaluated["prior_stage_for_current"]
        no["prior_v2_receipt_id"] = prior["receipt_id"]
        return no


def propose_native_stage_transition_from_owner_v2(
    *, owner_state_root: Path, opportunity: Mapping[str, Any],
    market_context: Mapping[str, Any], generation: Mapping[str, Any],
    phase3: Mapping[str, Any], native_htf: Mapping[str, Any],
    source_release_sha: str, current_closed_1h_at: str,
    evaluated_at: str,
) -> dict[str, Any]:
    """READ-ONLY cross-cycle native Stage fact + replay proposal.

    The two Stage functions are imported lazily because they currently
    belong to P1 PR #1153, not to deployed/main BS. This V2 source branch
    cannot self-activate or mint a new Stage. No persistence happens here.
    """
    no = {
        "model": MODEL, "status": "WAIT_NATIVE_STAGE_V2",
        "reason": None, "proposed_stage": None,
        "decision_authority": "NONE", "execution_effect": "NONE",
        "ready_mutation": False, "paper_mutation": False,
        "be_mutation": False, "telegram_mutation": False,
        "live_order_change": False,
    }
    def wait(reason):
        no["reason"] = reason
        return no

    previous = review_continuity_from_existing_owner_v2(
        owner_state_root=owner_state_root, opportunity=opportunity,
        market_context=market_context, generation=generation,
        phase3=phase3, native_htf=native_htf,
        source_release_sha=source_release_sha,
        current_closed_1h_at=current_closed_1h_at,
        evaluated_at=evaluated_at,
    )
    if previous["status"] != "PASS_OWNER_LEDGER_BACKED_STAGE_BRIDGE_REVIEW_ONLY":
        return wait("CONTINUITY_" + str(previous.get("reason") or "UNVERIFIED"))
    try:
        from .unified_opportunity_v1 import (
            derive_movement_stage_facts_v1, replay_movement_stages_v1,
        )
    except ImportError:
        return wait("P1_NATIVE_STAGE_SOURCE_NOT_MERGED")
    prior = previous["prior_stage_for_current"]
    current = dict(opportunity)
    current["market_context_id"] = market_context.get("market_context_id")
    # This is the original Generation owner data, not a synthetic
    # Generation or a permission to set READY.
    gen_state = {
        "model": "SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1",
        "contexts": [dict(generation)],
        "evaluated_at": evaluated_at, "decision_authority": "NONE",
        "ready_mutation": False, "paper_mutation": False,
        "be_mutation": False, "live_order_change": False,
    }
    facts = derive_movement_stage_facts_v1(
        current, native_htf, evaluated_at=evaluated_at,
        prior_stage=prior, generation_state=gen_state,
    )
    if facts.get("status") != "PASS_CAUSAL_STAGE_FACT_WATCH_ONLY":
        return wait("NATIVE_STAGE_FACT_" + str(facts.get("status") or "UNAVAILABLE"))
    if len(facts.get("facts") or []) != 1:
        return wait("NATIVE_STAGE_FACT_CARDINALITY_INVALID")
    staged = replay_movement_stages_v1(
        current, facts["facts"], evaluated_at=evaluated_at,
        prior_stage=prior,
    )
    transitions = staged.get("transitions")
    if (staged.get("blockers")
            or not isinstance(transitions, list) or len(transitions) != 1
            or transitions[0].get("from") != prior.get("stage")
            or transitions[0].get("to") != staged.get("stage")
            or _stamp(transitions[0].get("source_close_time"))
               != _stamp(current_closed_1h_at)
            or staged.get("ready_mutation") is not False
            or staged.get("paper_mutation") is not False
            or staged.get("be_mutation") is not False
            or staged.get("live_order_change") is not False):
        return wait("NATIVE_STAGE_REPLAY_NOT_CAUSALLY_VALID")
    no.update({
        "status": "PASS_NATIVE_STAGE_TRANSITION_PROPOSAL_V2",
        "reason": None, "proposed_stage": staged["stage"],
        "prior_v2_receipt_id": previous["prior_v2_receipt_id"],
        "from_stage": transitions[0]["from"],
        "event_kind": transitions[0]["event_kind"],
        "source_close_time": transitions[0]["source_close_time"],
    })
    return no
