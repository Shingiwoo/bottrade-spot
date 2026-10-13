"""P1 source-only V2 Stage episode continuity *validator*, never a READY writer.

This is an inert contract for future integration with the existing Opportunity
owner. V1 receipt/replay semantics remain unchanged. Only a V2 receipt
independently attested by the protected append-only owner ledger may cross a
timestamp-derived Market Context ID; all other inputs return WAIT.
"""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import re
from typing import Any, Mapping

from .unified_market_context_v1 import _snapshot_id
from .unified_invalidation_research_v1 import _snapshot_id as _invalidation_snapshot_id

MODEL = "SPOT_V4_STAGE_EPISODE_CONTINUITY_V2"
PRIOR_MODEL = "SPOT_V4_STAGE_PROVENANCE_RECEIPT_V2"
MARKET_MODEL = "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1"
GEN_MODEL = "SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1"
STAGE_MODEL = "SPOT_V4_UNIFIED_OPPORTUNITY_MOVEMENT_OBSERVATION_V1"
VALID_STAGES = frozenset({
    "PRE_GAINER", "EARLY_IGNITION", "ACTIVE_MOVER", "HEALTHY_PULLBACK",
    "SECOND_LEG_REACCELERATION", "POST_EXPANSION",
    "POST_EXPANSION_REJECTION", "FAILED_IGNITION",
})
HEX_SHA = re.compile(r"^[0-9a-f]{64}$")
HEX_COMMIT = re.compile(r"^[0-9a-f]{40}$")
MAX_OBSERVATION_GAP_SECONDS = 86400
MAX_CLOSED_BAR_AGE_SECONDS = 7200


def _stamp(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if dt.tzinfo is None:
        return None
    return dt.astimezone(timezone.utc)


def _digest(data: Mapping[str, Any]) -> str:
    return hashlib.sha256(json.dumps(
        data, sort_keys=True, separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")).hexdigest()


def seal_new_stage_seed_v2(
    *, source_receipt_v1: Mapping[str, Any],
    source_ledger_digest: str, first_seen_at: str,
    source_release_sha: str, activation_watermark: str,
) -> dict[str, Any]:
    """Propose a fresh V2 seed from an independently verified NEW V1 event.

    This pure helper does not access a ledger or determine that the external
    digest is trustworthy. The future existing protected owner must verify
    it from the append-only source file, under the owner lock/ACL, and only
    issue V2 after a separately approved activation watermark. Old ledger
    records must NEVER be replayed to seed a live timeline.
    """
    denied = {
        "model": MODEL, "status": "WAIT_V2_SEED",
        "blocker": None, "receipt": None,
        "decision_authority": "NONE", "execution_effect": "NONE",
        "ready_mutation": False, "paper_mutation": False,
        "telegram_mutation": False, "be_mutation": False,
        "live_order_change": False,
    }
    def wait(reason: str) -> dict[str, Any]:
        denied["blocker"] = reason
        return denied

    if (not isinstance(source_receipt_v1, Mapping)
            or not isinstance(source_ledger_digest, str)
            or not HEX_SHA.fullmatch(source_ledger_digest)
            or not isinstance(source_release_sha, str)
            or not HEX_COMMIT.fullmatch(source_release_sha)):
        return wait("OWNER_SOURCE_LEDGER_AND_RELEASE_REQUIRED")
    r = source_receipt_v1
    if (r.get("model") != "SPOT_V4_STAGE_PROVENANCE_RECEIPT_V1"
            or r.get("status") != "PASS_CAUSAL_STAGE_RECEIPT_WATCH_ONLY"
            or r.get("stage_carryover_authorized") is not False
            or r.get("decision_authority") != "NONE"
            or any(r.get(k) is not False for k in (
                "ready_mutation", "paper_mutation", "telegram_mutation",
                "be_mutation", "live_order_change",
            ))):
        return wait("NOT_NEW_V1_CAUSAL_STAGE_OWNER_RECEIPT")
    try:
        computed = _digest({k: v for k, v in r.items() if k != "receipt_id"})
    except (TypeError, ValueError, OverflowError):
        return wait("MALFORMED_V1_RECEIPT_HASH")
    if (r.get("receipt_id") != computed
            or source_ledger_digest != computed):
        return wait("UNATTESTED_V1_LEDGER_HASH")
    start = _stamp(activation_watermark)
    seen = _stamp(first_seen_at)
    observed = _stamp(r.get("market_context_observed_at"))
    evaluated = _stamp(r.get("evaluated_at"))
    closed = _stamp(r.get("source_close_time"))
    if None in (start, seen, observed, evaluated, closed):
        return wait("SEED_SOURCE_AND_ACTIVATION_TIME_MISSING")
    if not (start <= evaluated and seen <= observed <= evaluated
            and closed <= observed
            and (evaluated - observed).total_seconds() <= 900
            and (observed - closed).total_seconds() <= MAX_CLOSED_BAR_AGE_SECONDS):
        return wait("HISTORICAL_STALE_OR_FUTURE_SEED_DISALLOWED")
    oid = str(r.get("opportunity_id") or "")
    symbol = str(r.get("symbol") or "")
    episode = r.get("episode_index")
    context = r.get("market_context_id")
    state = r.get("stage_state")
    if (not oid or not symbol or not isinstance(episode, int)
            or isinstance(episode, bool) or episode < 1
            or context != _snapshot_id(oid, observed)
            or not isinstance(state, Mapping)
            or state.get("model") != STAGE_MODEL
            or state.get("opportunity_id") != oid
            or state.get("symbol") != symbol
            or state.get("market_context_id") != context
            or state.get("stage") != "PRE_GAINER"
            or state.get("previous_stage") != "UNAVAILABLE"
            or state.get("transition_count") != 1
            or r.get("previous_receipt_id") is not None
            or state.get("last_source_close_time") != r.get("source_close_time")
            or state.get("ready_mutation") is not False
            or state.get("paper_mutation") is not False
            or state.get("decision_authority") != "NONE"):
        return wait("SEED_STAGE_IDENTITY_OR_CONTEXT_INVALID")
    packet_hashes = r.get("source_packet_sha256")
    if (not isinstance(packet_hashes, Mapping)
            or not {"opportunity", "market_context", "phase3",
                    "generation", "native_htf"}.issubset(packet_hashes)
            or any(not isinstance(v, str) or not HEX_SHA.fullmatch(v)
                   for v in packet_hashes.values())):
        return wait("SEED_SOURCE_PACKET_HASHES_MISSING")
    old_invalidation = _invalidation_snapshot_id(oid, context)
    if r.get("invalidation_research_id") != old_invalidation:
        return wait("SEED_FROZEN_INVALIDATION_REQUIRED")
    try:
        frozen_anchor = float(r.get("invalidation_level"))
    except (ValueError, TypeError, OverflowError):
        return wait("SEED_FROZEN_THESIS_ANCHOR_REQUIRED")
    if not (0 < frozen_anchor < float("inf")):
        return wait("SEED_FROZEN_THESIS_ANCHOR_REQUIRED")

    # The seed copies a narrow owner-sourced observation as an immutable
    # fresh V2 root. It does NOT inherit/continue any V1 previous receipt.
    record = {
        "model": PRIOR_MODEL, "status": "PASS_CAUSAL_STAGE_RECEIPT_WATCH_ONLY",
        "opportunity_id": oid, "symbol": symbol, "episode_index": episode,
        "first_seen_at": seen.isoformat(), "source_release_sha": source_release_sha,
        "market_context_id": context,
        "market_context_observed_at": observed.isoformat(),
        "evaluated_at": evaluated.isoformat(),
        "source_close_time": closed.isoformat(),
        # Retain only the well-defined WATCH Stage fields; a V2 seed can
        # never copy extra private fields from a future source extension.
        "stage_state": {
            key: deepcopy(state[key]) for key in (
                "model", "opportunity_id", "symbol", "market_context_id",
                "stage", "previous_stage", "stage_observed_at",
                "last_source_close_time", "evaluated_at", "first_leg_high",
                "base_support", "base_confirmed_at", "first_generation_id",
                "second_leg_generation_id", "fresh_generation_recheck_required",
                "transition_count", "recheck", "decision_authority",
                "execution_effect", "generation_mutation", "strategy_mutation",
                "ready_mutation", "paper_mutation", "telegram_mutation",
                "be_mutation", "live_order_change",
            ) if key in state
        },
        "generation_id": r.get("generation_id"),
        "generation_started_at": r.get("generation_started_at"),
        "generation_seq": r.get("generation_seq"),
        "invalidation_research_id": r["invalidation_research_id"],
        "prior_thesis_anchor_price": frozen_anchor,
        "source_packet_sha256": deepcopy(dict(packet_hashes)),
        "original_v1_receipt_id": source_ledger_digest,
        "stage_carryover_authorized": False,
        "decision_authority": "NONE", "execution_effect": "NONE",
        "ready_mutation": False, "paper_mutation": False,
        "telegram_mutation": False, "be_mutation": False,
        "live_order_change": False,
    }
    record["receipt_id"] = _digest(record)
    denied["status"] = "PASS_NEW_V2_SEED_WATCH_ONLY"
    denied["blocker"] = None
    denied["receipt"] = record
    return denied


def verify_stage_episode_continuity_v2(
    *, prior_receipt: Mapping[str, Any], prior_ledger_digest: str,
    opportunity: Mapping[str, Any], market_context: Mapping[str, Any],
    generation: Mapping[str, Any], phase3: Mapping[str, Any],
    native_htf: Mapping[str, Any], source_release_sha: str,
    current_closed_1h_at: str, evaluated_at: str,
) -> dict[str, Any]:
    """Return an inert proposed *prior Stage bridge* iff all proof joins hold.

    `prior_ledger_digest` MUST originate from independently verified,
    owner-protected append-only ledger bytes. Passing the digest calculated
    from untrusted input itself is NOT an attestation. No caller in runtime
    uses this function until a separate reviewed integration authorizes it.
    """
    out: dict[str, Any] = {
        "model": MODEL, "status": "WAIT_EPISODE_CONTINUITY",
        "blocker": None, "prior_stage_for_current": None,
        "decision_authority": "NONE", "execution_effect": "NONE",
        "stage_carryover_authorized": False,
        "ready_mutation": False, "paper_mutation": False,
        "telegram_mutation": False, "be_mutation": False,
        "live_order_change": False,
    }

    def wait(reason: str) -> dict[str, Any]:
        out["blocker"] = reason
        return out

    if not all(isinstance(v, Mapping) for v in (
        prior_receipt, opportunity, market_context, generation, phase3, native_htf,
    )):
        return wait("REQUIRED_CAUSAL_PACKETS_MISSING")
    if (not isinstance(prior_ledger_digest, str)
            or not HEX_SHA.fullmatch(prior_ledger_digest)
            or not isinstance(source_release_sha, str)
            or not HEX_COMMIT.fullmatch(source_release_sha)):
        return wait("TRUSTED_LEDGER_OR_SOURCE_PIN_REQUIRED")
    if (prior_receipt.get("model") != PRIOR_MODEL
            or prior_receipt.get("status") != "PASS_CAUSAL_STAGE_RECEIPT_WATCH_ONLY"
            or prior_receipt.get("stage_carryover_authorized") is not False
            or any(prior_receipt.get(k) is not False for k in (
                "ready_mutation", "paper_mutation", "be_mutation",
                "telegram_mutation", "live_order_change",
            ))
            or prior_receipt.get("decision_authority") != "NONE"
            or prior_receipt.get("source_release_sha") != source_release_sha):
        return wait("V2_RECEIPT_MODEL_AUTHORITY_OR_SOURCE_INVALID")
    payload = dict(prior_receipt)
    saved = payload.pop("receipt_id", None)
    try:
        recalculated = _digest(payload)
    except (ValueError, TypeError, OverflowError):
        return wait("INVALID_RECEIPT_CANONICAL_HASH")
    if (saved != recalculated or saved != prior_ledger_digest):
        return wait("PRIOR_RECEIPT_LEDGER_HASH_MISMATCH")
    stage = prior_receipt.get("stage_state")
    if (not isinstance(stage, Mapping)
            or stage.get("model") != STAGE_MODEL
            or stage.get("stage") not in VALID_STAGES
            or stage.get("decision_authority") != "NONE"
            or stage.get("ready_mutation") is not False
            or stage.get("paper_mutation") is not False
            or stage.get("be_mutation") is not False
            or stage.get("live_order_change") is not False
            or stage.get("blockers")):
        return wait("PRIOR_STAGE_NOT_TRUSTED_WATCH")
    oid = str(opportunity.get("opportunity_id") or "")
    symbol = str(opportunity.get("symbol") or "").upper()
    ep = opportunity.get("episode_index")
    first_seen = _stamp(opportunity.get("first_seen_at"))
    if (not oid or not symbol or not isinstance(ep, int) or isinstance(ep, bool)
            or ep < 1 or first_seen is None
            or prior_receipt.get("opportunity_id") != oid
            or prior_receipt.get("symbol") != symbol
            or prior_receipt.get("episode_index") != ep
            or _stamp(prior_receipt.get("first_seen_at")) != first_seen
            or stage.get("opportunity_id") != oid
            or stage.get("symbol") != symbol
            or stage.get("market_context_id") != prior_receipt.get("market_context_id")):
        return wait("OPPORTUNITY_EPISODE_OR_FIRST_SEEN_MISMATCH")

    old_obs = _stamp(prior_receipt.get("market_context_observed_at"))
    new_obs = _stamp(market_context.get("observed_at"))
    new_asof = _stamp(market_context.get("market_data_as_of"))
    evaluated = _stamp(evaluated_at)
    prior_bar = _stamp(stage.get("last_source_close_time"))
    prior_eval = _stamp(prior_receipt.get("evaluated_at"))
    now_bar = _stamp(current_closed_1h_at)
    if (None in (old_obs, prior_eval, new_obs, new_asof, evaluated, prior_bar, now_bar)):
        return wait("CLOSED_BAR_OR_SNAPSHOT_ASOF_MISSING")
    if not (first_seen <= old_obs <= prior_eval < new_obs <= evaluated
            and new_asof == new_obs
            and prior_bar <= old_obs
            and prior_bar < now_bar <= new_obs
            and (new_obs - old_obs).total_seconds() <= MAX_OBSERVATION_GAP_SECONDS
            and (new_obs - now_bar).total_seconds() <= MAX_CLOSED_BAR_AGE_SECONDS):
        return wait("FUTURE_STALE_OR_NONMONOTONIC_CAUSAL_TIME")
    prior_ctx = _snapshot_id(oid, old_obs)
    new_ctx = _snapshot_id(oid, new_obs)
    if (prior_ctx == new_ctx
            or prior_receipt.get("market_context_id") != prior_ctx
            or market_context.get("market_context_id") != new_ctx
            or stage.get("market_context_id") != prior_ctx
            or market_context.get("model") != MARKET_MODEL
            or market_context.get("opportunity_id") != oid
            or market_context.get("symbol") != symbol
            or market_context.get("causal_boundary_verified") is not True
            or market_context.get("context_complete") is not True):
        return wait("SINGLE_SNAPSHOT_CONTEXT_PROVENANCE_INVALID")

    # The prior V2 ledger attests provenance hashes for every critical
    # upstream snapshot; absence must not silently become a valid timeline.
    provenance = prior_receipt.get("source_packet_sha256")
    if (not isinstance(provenance, Mapping)
            or not {"opportunity", "market_context", "phase3",
                    "generation", "native_htf"}.issubset(provenance)
            or any(not isinstance(v, str) or not HEX_SHA.fullmatch(v)
                   for v in provenance.values())):
        return wait("PRIOR_SOURCE_PACKET_PROVENANCE_MISSING")
    prev_gen = prior_receipt.get("generation_id")
    current_gen = generation.get("generation")
    current_gen_id = (current_gen.get("generation_id")
                      if isinstance(current_gen, Mapping) else None)
    old_invalidation = _invalidation_snapshot_id(oid, prior_ctx)
    new_invalidation = _invalidation_snapshot_id(oid, new_ctx)
    if (prior_receipt.get("invalidation_research_id") != old_invalidation
            or not new_invalidation or new_invalidation == old_invalidation):
        return wait("PRIOR_PHASE3_SNAPSHOT_IDENTITY_INVALID")
    if (generation.get("model") != GEN_MODEL
            or generation.get("opportunity_id") != oid
            or generation.get("symbol") != symbol
            or generation.get("market_context_id") != new_ctx
            or generation.get("invalidation_research_id") != new_invalidation
            or prev_gen != current_gen_id
            or (prev_gen is not None
                and (generation.get("generation_alive") is not True
                     or not isinstance(current_gen, Mapping)
                     or current_gen.get("status") != "ACTIVE_RESEARCH"
                     or _stamp(current_gen.get("started_at")) is None
                     or _stamp(current_gen["started_at"]) > old_obs
                     or _stamp(current_gen.get("started_at"))
                        != _stamp(prior_receipt.get("generation_started_at"))
                     or generation.get("generation_seq")
                        != prior_receipt.get("generation_seq")))):
        return wait("GENERATION_OR_INVALIDATION_THESIS_CHANGED")
    if (prior_receipt.get("source_close_time") != stage.get("last_source_close_time")
            or _stamp(stage.get("evaluated_at")) != prior_eval):
        return wait("PRIOR_STAGE_RECEIPT_SOURCE_BOUNDARY_INVALID")
    # The bridge may only consume current closed native 1H evidence and the
    # same frozen Phase3 thesis. A caller-provided timestamp alone is invalid.
    frame = (native_htf.get("timeframes") or {}).get("1h")
    phase_asof = _stamp(phase3.get("market_data_as_of"))
    cutoffs = phase3.get("source_cutoffs")
    anchor = (phase3.get("thesis_invalidation") or {}).get("anchor")
    if (phase3.get("model") != "SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1"
            or phase3.get("opportunity_id") != oid
            or phase3.get("market_context_id") != new_ctx
            or phase3.get("invalidation_research_id") != new_invalidation
            or phase3.get("causal_boundary_verified") is not True
            or phase3.get("geometry_complete") is not True
            or phase_asof is None or phase_asof > evaluated
            or not isinstance(cutoffs, Mapping)
            or any(_stamp(cutoffs.get(k)) is None
                   or _stamp(cutoffs[k]) > phase_asof
                   for k in ("5m_closed_bar_cutoff_at", "15m_closed_bar_cutoff_at"))
            or not isinstance(anchor, Mapping)
            or anchor.get("timeframe") != "15m"
            or _stamp(anchor.get("confirmed_at")) is None
            or _stamp(anchor["confirmed_at"]) > now_bar):
        return wait("PHASE3_FROZEN_INVALIDATION_OR_CLOSED_BAR_INVALID")
    # A verified 1H close must still be above the existing 15M thesis
    # invalidation; crossing a confirmed bearish BOS/CHoCH blocks carryover.
    thesis = phase3.get("thesis_invalidation")
    anchor = thesis.get("anchor") if isinstance(thesis, Mapping) else None
    frame = (native_htf.get("timeframes") or {}).get("1h")
    try:
        anchor_price = float(anchor.get("price")) if isinstance(anchor, Mapping) else None
    except (TypeError, ValueError, OverflowError):
        anchor_price = None
    try:
        latest_close = float(frame.get("latest_close")) if isinstance(frame, Mapping) else None
    except (TypeError, ValueError, OverflowError):
        latest_close = None
    if (not isinstance(thesis, Mapping)
            or thesis.get("scope") != "THESIS"
            or thesis.get("canonical_sl") is not False):
        return wait("BROKEN_THESIS_SUPPORT_OR_MISSING_CLOSE")
    # Phase3 source ID rotates with the MarketContext snapshot. The same
    # episode's frozen structural support must remain at least as protective
    # and the active existing Generation must be unchanged.
    try:
        prior_anchor_price = float(prior_receipt.get("prior_thesis_anchor_price"))
    except (ValueError, TypeError, OverflowError):
        prior_anchor_price = None
    if (prior_anchor_price is None or not 0 < prior_anchor_price < float("inf")
            or anchor_price is None or anchor_price < prior_anchor_price):
        return wait("PRIOR_THESIS_ANCHOR_MISSING_OR_WEAKENED")
    if (anchor_price is None or latest_close is None
            or not (0 < anchor_price < latest_close)
            or not (anchor_price < float("inf") and latest_close < float("inf"))):
        return wait("BROKEN_THESIS_SUPPORT_OR_MISSING_CLOSE")
    structure = frame.get("structure") if isinstance(frame, Mapping) else None
    event = structure.get("last_event") if isinstance(structure, Mapping) else None
    if isinstance(event, Mapping) and event:
        event_at = _stamp(event.get("event_at"))
        if event_at is None or event_at > now_bar:
            return wait("FUTURE_OR_UNTIMED_NATIVE_STRUCTURE_EVENT")
        if (event.get("direction") == "BEARISH"
                and str(event.get("kind") or "").upper() in ("BOS", "CHOCH")
                and prior_bar < event_at <= now_bar):
            return wait("BEARISH_STRUCTURE_INVALIDATED_PRIOR_STAGE")
    if (native_htf.get("model") != "SPOT_V4_NATIVE_HTF_STRUCTURE_V1"
            or native_htf.get("symbol") != symbol
            or _stamp(native_htf.get("market_data_as_of")) != new_asof
            or native_htf.get("causal_boundary_verified") is not True
            or not isinstance(frame, Mapping)
            or frame.get("status") != "PASS"
            or frame.get("available") is not True
            or frame.get("causal_boundary_verified") is not True
            or _stamp(frame.get("closed_bar_cutoff")) != now_bar
            or not isinstance(native_htf.get("closed_bar_cutoffs"), Mapping)
            or _stamp(native_htf["closed_bar_cutoffs"].get("1h")) != now_bar):
        return wait("NATIVE_1H_CLOSED_BAR_NOT_ATTESTED")

    # Rebind ONLY a validated copy for the existing pure WATCH Stage
    # evaluator. The original receipt is never mutated or rehashed.
    # Whitelist the existing Stage replay contract; never copy incidental
    # fields (for example a future private plan accidentally added to state).
    stage_fields = (
        "model", "opportunity_id", "symbol", "stage", "previous_stage",
        "stage_observed_at", "last_source_close_time", "evaluated_at",
        "first_leg_high", "base_support", "base_confirmed_at",
        "first_generation_id", "second_leg_generation_id",
        "fresh_generation_recheck_required", "transition_count",
        "recheck", "decision_authority", "execution_effect",
        "generation_mutation", "strategy_mutation", "ready_mutation",
        "paper_mutation", "telegram_mutation", "be_mutation",
        "live_order_change",
    )
    rebased = {key: deepcopy(stage[key]) for key in stage_fields if key in stage}
    rebased["market_context_id"] = new_ctx
    out.update({
        "status": "PASS_CAUSAL_EPISODE_CONTINUITY_WATCH_ONLY",
        "blocker": None,
        "prior_stage_for_current": rebased,
        "previous_receipt_id": prior_ledger_digest,
        "prior_market_context_id": prior_ctx,
        "current_market_context_id": new_ctx,
        "source_close_time": now_bar.isoformat(),
    })
    return out
