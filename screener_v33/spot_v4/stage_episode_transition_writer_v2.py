"""Source-only P1 Stage V2 T1/T2 persistence, exclusively via existing owner.

NO production caller. A root-owned exact-release approval marker is mandatory
before this source can mutate V2 research history. Uses the original Stage
owner lock, existing P1 native Stage Fact + Replay (not a new detector), exact
protected sibling source snapshots and append-only V2 receipt hash-chain.
"""
from __future__ import annotations
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import stat
from typing import Any, Mapping

from .stage_episode_continuity_v2 import (
    MODEL, PRIOR_MODEL, _digest, _stamp, verify_stage_episode_continuity_v2,
)
from .stage_episode_owner_ledger_v2 import (
    _append_checked, _check_v2_chain, _locked_dir, _read_ledger,
    _read_owner_snapshot, V2_LEDGER, MAX_FILE_BYTES,
)

APPROVAL_DIR = Path("/etc/bottrade-spot-s8")
APPROVAL_NAME = "APPROVED_STAGE_V2_WRITER.json"
APPROVAL_MODEL = "SPOT_V4_STAGE_V2_OPERATOR_APPROVAL_V1"
SOURCE_OWNERS = {
    "market_context": ("spot_v4_unified_market_context_v1",
                       "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1"),
    "phase3": ("spot_v4_unified_invalidation_research_v1",
               "SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1"),
    "generation": ("spot_v4_unified_generation_requalification_v1",
                  "SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1"),
}
STAGE_FIELDS = (
    "model", "opportunity_id", "symbol", "market_context_id", "stage",
    "previous_stage", "stage_observed_at", "last_source_close_time",
    "evaluated_at", "first_leg_high", "base_support", "base_confirmed_at",
    "first_generation_id", "second_leg_generation_id",
    "fresh_generation_recheck_required", "transition_count", "recheck",
    "decision_authority", "execution_effect", "generation_mutation",
    "strategy_mutation", "ready_mutation", "paper_mutation",
    "telegram_mutation", "be_mutation", "live_order_change",
)


def _operator_approved(root: Path, release_sha: str,
                       evaluated_at: str) -> bool:
    """Fail closed unless trusted root issued an exact-SHA bounded approval.

    This is deliberately not a caller-supplied approval path or marker
    created by the service. Root must approve it through a separate reviewed
    change process; nothing here creates or repairs the marker.
    """
    try:
        dfd = os.open(APPROVAL_DIR, os.O_RDONLY | os.O_DIRECTORY
                      | os.O_NOFOLLOW | os.O_CLOEXEC)
    except (OSError, ValueError):
        return False
    try:
        st = os.fstat(dfd)
        if st.st_uid != 0 or st.st_mode & 0o022:
            return False
        try:
            fd = os.open(APPROVAL_NAME, os.O_RDONLY | os.O_NOFOLLOW
                         | os.O_CLOEXEC, dir_fd=dfd)
        except OSError:
            return False
        try:
            st = os.fstat(fd)
            if (not stat.S_ISREG(st.st_mode) or st.st_uid != 0
                or st.st_mode & 0o022 or st.st_nlink != 1
                or st.st_size < 10 or st.st_size > 2048):
                return False
            obj = json.loads(os.read(fd, 2049))
        finally:
            os.close(fd)
    except (OSError, ValueError, TypeError):
        return False
    finally:
        os.close(dfd)
    if not isinstance(obj, dict):
        return False
    begin = _stamp(obj.get("approved_at"))
    end = _stamp(obj.get("expires_at"))
    stamp = _stamp(evaluated_at)
    now = datetime.now(timezone.utc)
    if any(v is None for v in (begin, end, stamp)):
        return False
    return bool(
        obj.get("model") == APPROVAL_MODEL
        and obj.get("enabled") is True
        and obj.get("scope") == "P1_STAGE_V2_RESEARCH_WRITER_ONLY"
        and obj.get("source_release_sha") == release_sha
        and obj.get("owner_state_root") == str(root)
        and isinstance(obj.get("approval_id"), str)
        and len(obj["approval_id"]) >= 16
        and begin <= stamp <= now <= end
        and (end - begin).total_seconds() <= 86400
        and (now - stamp).total_seconds() <= 900
    )


def _read_sibling_row(root: Path, name: str, model: str,
                      oid: str, expected: Mapping[str, Any]) -> bool:
    """Attest exact source packet against protected sibling latest.json."""
    sibling = root.parent / name
    if not sibling.is_absolute() or sibling.is_symlink():
        return False
    try:
        dfd = os.open(sibling, os.O_RDONLY | os.O_DIRECTORY
                      | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            st = os.fstat(dfd)
            if (not stat.S_ISDIR(st.st_mode) or st.st_uid != os.geteuid()
                    or st.st_mode & 0o022):
                return False
            fd = os.open("latest.json", os.O_RDONLY | os.O_NOFOLLOW
                         | os.O_CLOEXEC, dir_fd=dfd)
            try:
                st = os.fstat(fd)
                if (not stat.S_ISREG(st.st_mode) or st.st_uid != os.geteuid()
                        or st.st_mode & 0o022 or st.st_nlink != 1
                        or st.st_size > MAX_FILE_BYTES):
                    return False
                raw = os.read(fd, MAX_FILE_BYTES+1)
                if len(raw) > MAX_FILE_BYTES:
                    return False
                obj = json.loads(raw)
            finally:
                os.close(fd)
        finally:
            os.close(dfd)
    except (OSError, ValueError, TypeError):
        return False
    if not isinstance(obj, Mapping) or obj.get("model") != model:
        return False
    rows = obj.get("contexts")
    if not isinstance(rows, list):
        return False
    matched = [x for x in rows if isinstance(x, Mapping)
               and x.get("opportunity_id") == oid]
    return len(matched) == 1 and _digest(matched[0]) == _digest(expected)


def persist_native_stage_transition_v2(
    *, owner_state_root: Path, opportunity: Mapping[str, Any],
    market_context: Mapping[str, Any], phase3: Mapping[str, Any],
    generation: Mapping[str, Any], native_htf: Mapping[str, Any],
    source_release_sha: str, current_closed_1h_at: str,
    evaluated_at: str,
) -> dict[str, Any]:
    """Append exactly one causally attested Stage, or return WAIT/NOOP.

    No new scanner or direct Binance client. The separately approved existing
    owner must furnish current protected native 1H via its public UDS source.
    Never create an activation marker or modify V1 / canonical READY.
    """
    out = {
        "model": MODEL, "status": "WAIT_STAGE_V2_TRANSITION",
        "reason": None, "appended": 0, "stage": None,
        "decision_authority": "NONE", "execution_effect": "NONE",
        "ready_mutation": False, "paper_mutation": False,
        "telegram_mutation": False, "be_mutation": False,
        "live_order_change": False,
    }
    def wait(reason: str):
        out["reason"] = reason
        return out

    if not _operator_approved(owner_state_root, source_release_sha,
                              evaluated_at):
        return wait("ROOT_OPERATOR_EXACT_RELEASE_APPROVAL_MISSING")
    if not all(isinstance(x, Mapping) for x in (
            opportunity, market_context, phase3, generation, native_htf)):
        return wait("EXACT_SOURCE_PACKETS_REQUIRED")
    oid = opportunity.get("opportunity_id")
    if not isinstance(oid, str) or not oid:
        return wait("EXACT_OPPORTUNITY_REQUIRED")
    # A single owner lock spans ledger read, owner-source validation, native
    # Stage Fact, per-episode replay, durable append and fsync.
    with _locked_dir(owner_state_root) as dirfd:
        if not _operator_approved(owner_state_root, source_release_sha,
                                  evaluated_at):
            return wait("ROOT_OPERATOR_APPROVAL_REVOKED")
        snap = _read_owner_snapshot(dirfd)
        matches = [row for row in (snap.get("opportunities") or [])
                   if isinstance(row, Mapping)
                   and row.get("opportunity_id") == oid]
        if len(matches) != 1 or _digest(matches[0]) != _digest(opportunity):
            return wait("CURRENT_OPPORTUNITY_OWNER_SNAPSHOT_MISMATCH")
        for key, pkt in (("market_context", market_context),
                         ("phase3", phase3), ("generation", generation)):
            folder, model = SOURCE_OWNERS[key]
            if not _read_sibling_row(owner_state_root, folder, model, oid, pkt):
                return wait("CURRENT_" + key.upper() + "_OWNER_SNAPSHOT_MISMATCH")
        rows = _read_ledger(dirfd, V2_LEDGER, required=True)
        _check_v2_chain(rows)
        cohort = [row for row in rows
                  if row.get("opportunity_id") == oid
                  and row.get("symbol") == opportunity.get("symbol")
                  and row.get("episode_index") == opportunity.get("episode_index")]
        if not cohort:
            return wait("NO_APPROVED_FRESH_V2_EPISODE_SEED")
        prev = cohort[-1]
        if prev.get("source_release_sha") != source_release_sha:
            return wait("PREVIOUS_V2_RELEASE_IDENTITY_CHANGED")
        prior_close = _stamp(prev.get("source_close_time"))
        new_close = _stamp(current_closed_1h_at)
        if prior_close is None or new_close is None:
            return wait("CLOSED_1H_PROVENANCE_MISSING")
        # Exactly-once replay can legitimately see the same bar later.
        if new_close <= prior_close:
            return wait("DUPLICATE_OR_OLD_CLOSED_1H_NOOP")
        verified = verify_stage_episode_continuity_v2(
            prior_receipt=prev, prior_ledger_digest=prev["receipt_id"],
            opportunity=opportunity, market_context=market_context,
            phase3=phase3, generation=generation, native_htf=native_htf,
            source_release_sha=source_release_sha,
            current_closed_1h_at=current_closed_1h_at,
            evaluated_at=evaluated_at,
        )
        if verified.get("status") != "PASS_CAUSAL_EPISODE_CONTINUITY_WATCH_ONLY":
            return wait("CONTINUITY_" + str(verified.get("blocker") or "WAIT"))
        try:
            from .unified_opportunity_v1 import (
                derive_movement_stage_facts_v1, replay_movement_stages_v1,
            )
        except ImportError:
            return wait("P1_NATIVE_STAGE_SOURCE_NOT_MERGED")
        current = dict(opportunity)
        current["market_context_id"] = market_context.get("market_context_id")
        gen_state = {
            "model": "SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1",
            "contexts": [dict(generation)], "evaluated_at": evaluated_at,
            "decision_authority": "NONE", "ready_mutation": False,
            "paper_mutation": False, "be_mutation": False,
            "live_order_change": False,
        }
        facts = derive_movement_stage_facts_v1(
            current, native_htf, evaluated_at=evaluated_at,
            prior_stage=verified["prior_stage_for_current"],
            generation_state=gen_state,
        )
        if (facts.get("status") != "PASS_CAUSAL_STAGE_FACT_WATCH_ONLY"
                or len(facts.get("facts") or []) != 1):
            return wait("NO_EXACT_NEW_NATIVE_STAGE_EVENT")
        staged = replay_movement_stages_v1(
            current, facts["facts"], evaluated_at=evaluated_at,
            prior_stage=verified["prior_stage_for_current"],
        )
        trans = staged.get("transitions")
        if (staged.get("blockers") or len(trans or []) != 1
                or trans[0].get("from") != prev["stage_state"]["stage"]
                or trans[0].get("to") != staged.get("stage")
                or _stamp(trans[0].get("source_close_time")) != new_close
                or staged.get("last_source_close_time") is None
                or _stamp(staged["last_source_close_time"]) != new_close
                or any(staged.get(k) is not False for k in (
                    "ready_mutation", "paper_mutation",
                    "telegram_mutation", "be_mutation", "live_order_change"))
                or staged.get("decision_authority") != "NONE"):
            return wait("NATIVE_STAGE_REPLAY_IDENTITY_NOT_PROVEN")

        def digest_packet(packet: Mapping[str, Any]) -> str:
            return _digest(packet)
        thesis = phase3.get("thesis_invalidation") or {}
        anchor = thesis.get("anchor") if isinstance(thesis, Mapping) else {}
        try:
            anchor_price = float(anchor["price"])
        except (TypeError, KeyError, ValueError):
            return wait("THESIS_ANCHOR_NOT_PRESENT")
        stage_state = {k: staged[k] for k in STAGE_FIELDS if k in staged}
        record = {
            "model": PRIOR_MODEL, "status": "PASS_CAUSAL_STAGE_RECEIPT_WATCH_ONLY",
            "source_release_sha": source_release_sha,
            "opportunity_id": oid, "symbol": opportunity["symbol"],
            "episode_index": opportunity["episode_index"],
            "first_seen_at": opportunity["first_seen_at"],
            "market_context_id": market_context["market_context_id"],
            "market_context_observed_at": market_context["observed_at"],
            "evaluated_at": evaluated_at, "source_close_time": current_closed_1h_at,
            "stage_state": stage_state, "stage": staged["stage"],
            "previous_stage": trans[0]["from"], "event_kind": trans[0]["event_kind"],
            "generation_id": (generation.get("generation") or {}).get("generation_id"),
            "generation_seq": generation.get("generation_seq"),
            "generation_started_at": (generation.get("generation") or {}).get("started_at"),
            "invalidation_research_id": phase3["invalidation_research_id"],
            "prior_thesis_anchor_price": anchor_price,
            "source_packet_sha256": {
                "opportunity": digest_packet(opportunity),
                "market_context": digest_packet(market_context),
                "phase3": digest_packet(phase3),
                "generation": digest_packet(generation),
                "native_htf": digest_packet(native_htf),
                "stage_fact": digest_packet(facts),
            },
            "original_v1_receipt_id": cohort[0].get("original_v1_receipt_id"),
            "previous_episode_receipt_id": prev["receipt_id"],
            "previous_v2_receipt_id": rows[-1]["receipt_id"],
            "stage_carryover_authorized": False,
            "decision_authority": "NONE", "execution_effect": "NONE",
            "ready_mutation": False, "paper_mutation": False,
            "telegram_mutation": False, "be_mutation": False,
            "live_order_change": False,
        }
        record["receipt_id"] = _digest(record)
        _append_checked(dirfd, record, len(rows),
                        expected_tail_receipt_id=rows[-1]["receipt_id"])
        out.update({
            "status": "PASS_CAUSAL_STAGE_V2_APPEND_WATCH_ONLY",
            "reason": None, "appended": 1, "stage": staged["stage"],
            "source_close_time": current_closed_1h_at,
        })
    return out
