"""Read persisted producer outputs only. No market fetch, admission or lifecycle."""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path

from .candidate_reconciliation import build_candidate_reconciliation
from .stage_history import load_stage_history
from .native_watch_read_model import load_current_native_watch

OWNER = "SPOT_V4_CANONICAL_BS_PLAN_READY_V1"
PAPER = "SPOT_V4_CANONICAL_SIGNAL_DEV_PAPER_V1"
TERMINAL = {"INVALID", "TARGETS_REACHED", "RUNNER_CLOSED", "CLOSED", "WINDOW_COMPLETE", "EXECUTION_REJECTED"}
MAX_AGE_SECONDS = 1200  # UI freshness; never a trading policy.


class Unavailable(ValueError):
    pass


def stamp(value):
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            raise ValueError()
        return dt.astimezone(timezone.utc)
    except (ValueError, TypeError):
        raise Unavailable("TIMESTAMP_INVALID") from None


def read(path):
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise Unavailable("SOURCE_UNAVAILABLE") from None
    if not isinstance(value, dict):
        raise Unavailable("SOURCE_INVALID")
    return value


def fresh(value, now, key="evaluated_at"):
    age = (now - stamp(value.get(key))).total_seconds()
    if age < -60 or age > MAX_AGE_SECONDS:
        raise Unavailable("SOURCE_STALE")


def require(condition, reason):
    if not condition:
        raise Unavailable(reason)


ECONOMIC_CAPITAL_ACTIVE_STATES = {
    "OPEN",
    "PARTIAL_TP1_60",
    "RUNNER_ACTIVE_20",
}


def _economic_capital_active_state(value):
    return str(value or "").upper() in ECONOMIC_CAPITAL_ACTIVE_STATES


def digest(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":"), default=str).encode()
    return hashlib.sha256(raw).hexdigest()


def _economic_position_projection(signal):
    """Project PAPER economic exposure without mutating producer history.

    Modern rows must agree with their persisted position_state. Legacy rows
    created before position_state existed are reconstructed from the same first
    causal close semantics used by the current Signal Dev producer.
    """
    candidates = []

    def add(value, priority, position, reason):
        if value in (None, ""):
            return
        candidates.append((stamp(value), priority, position, reason))

    add(signal.get("execution_rejected_at"), 0,
        "CLOSED_EXECUTION_REJECTED", "EXECUTION_REJECTED")
    add(signal.get("duplicate_owner_reconciliation_at"), 1,
        "CLOSED_DUPLICATE_OWNER_RECONCILIATION", "DUPLICATE_OWNER_RECONCILIATION")
    add(signal.get("pre_tp1_failure_exit_at"), 2,
        "CLOSED_PRE_TP1_FAILURE", "PRE_TP1_FAILURE_EXIT")
    add(signal.get("invalid_at"), 3,
        "CLOSED_INVALID", "STRUCTURAL_INVALIDATION")
    add(
        signal.get("runner_closed_at"),
        4,
        "CLOSED_RUNNER",
        str(signal.get("runner_exit_reason") or "RUNNER_EXIT"),
    )

    state = str(signal.get("state") or "")
    if state == "EXECUTION_REJECTED" and not signal.get("execution_rejected_at"):
        add(signal.get("observed_at"), 0,
            "CLOSED_EXECUTION_REJECTED", "EXECUTION_REJECTED_STATE_FALLBACK")
    if state == "INVALID" and not signal.get("invalid_at"):
        add(signal.get("observed_at"), 3,
            "CLOSED_INVALID", "INVALID_STATE_FALLBACK")

    exit_plan = signal.get("exit_plan")
    exit_plan = exit_plan if isinstance(exit_plan, dict) else {}
    first_hit = signal.get("first_hit_at")
    first_hit = first_hit if isinstance(first_hit, dict) else {}
    if str(exit_plan.get("exit_policy_id") or "") == "FULL_TP1_V1":
        add(first_hit.get("TP1"), 4, "CLOSED_TP1", "FULL_TP1_V1")

    if not candidates and state in {"CLOSED", "WINDOW_COMPLETE"}:
        add(signal.get("position_closed_at") or signal.get("observed_at"), 5,
            "CLOSED", state)

    if candidates:
        closed_at, _priority, projected_state, reason = min(
            candidates, key=lambda item: (item[0], item[1])
        )
        projected_closed_at = closed_at.isoformat().replace("+00:00", "Z")
    elif signal.get("fill_at"):
        policy = str(exit_plan.get("exit_policy_id") or "")
        if policy == "STANDARD_60_20_20_REFERENCE_V1" and first_hit.get("TP2"):
            projected_state = "RUNNER_ACTIVE_20"
            reason = "STANDARD_60_20_RUNNER_ACTIVE_AFTER_TP2"
        elif policy == "STANDARD_60_20_20_REFERENCE_V1" and first_hit.get("TP1"):
            projected_state = "PARTIAL_TP1_60"
            reason = "STANDARD_60_TP1_REALIZED_REMAINING_40"
        else:
            projected_state = "OPEN"
            reason = "NO_CAUSAL_CLOSE_EVENT"
        projected_closed_at = None
    else:
        projected_state = "READY"
        projected_closed_at = None
        reason = "NOT_FILLED"

    persisted_state = str(signal.get("position_state") or "").upper()
    persisted_closed_at = signal.get("position_closed_at")
    projection_source = "PERSISTED"
    if persisted_state:
        require(
            persisted_state == projected_state,
            "PAPER_ECONOMIC_STATE_MISMATCH",
        )
        if persisted_state.startswith("CLOSED_") and persisted_closed_at:
            require(
                stamp(persisted_closed_at) == stamp(projected_closed_at),
                "PAPER_ECONOMIC_CLOSE_TIME_MISMATCH",
            )
    else:
        projection_source = "LEGACY_DERIVED"

    return {
        "position_state": projected_state,
        "position_closed_at": projected_closed_at,
        "close_reason": reason,
        "projection_source": projection_source,
        "persisted_position_state": persisted_state or None,
        "persisted_position_closed_at": persisted_closed_at,
        "economic_terminal": (
            projected_state == "CLOSED" or projected_state.startswith("CLOSED_")
        ),
    }


def identity(row):
    return tuple(row.get(k) for k in
                 ("signal_id", "opportunity_id", "generation_id", "plan_hash"))


PHASE_LABELS = {
    "P3": "Invalidation / geometry evidence",
    "P4": "Generation / requalification",
    "P5": "Final entry policy",
    "P6": "Final qualification",
    "P7": "Target / exit plan",
    "P8": "Canonical READY",
}


def phase_evidence(path, now):
    """Optional presentation evidence; never changes canonical decisions."""
    try:
        value = read(path)
        fresh(value, now)
        rows = value.get("contexts")
        if not isinstance(rows, list):
            raise Unavailable("PHASE_ROWS_INVALID")
        return {row.get("opportunity_id"): row for row in rows if row.get("opportunity_id")}, None
    except Unavailable as exc:
        return {}, str(exc)


def _resilience_badge(resilience, memory=None):
    resilience = resilience if isinstance(resilience, dict) else {}
    memory = memory if isinstance(memory, dict) else {}
    labels = {
        "COUNTER_MARKET_LEADER": ("BTC↓ LEADER", "leader"),
        "DEFENSIVE_OUTPERFORMER": ("BTC↓ STRONG", "strong"),
        "RELATIVE_OUTPERFORMER": ("BTC↓ RS+", "relative"),
    }

    current_frames = list(resilience.get("risk_off_frames") or [])
    current_class = str(resilience.get("resilience_class") or "")
    current_score = resilience.get("resilience_score")
    current_valid = bool(
        current_frames
        and current_score is not None
        and current_class in labels
    )

    if current_valid:
        source = resilience
        evidence_state = "ACTIVE"
        age_minutes = 0.0
        ttl_minutes = memory.get("ttl_minutes")
        last_proven_at = memory.get("last_proven_at")
    elif str(memory.get("state") or "") == "RECENT_PROVEN":
        source = memory
        evidence_state = "RECENT_PROVEN"
        age_minutes = memory.get("age_minutes")
        ttl_minutes = memory.get("ttl_minutes")
        last_proven_at = memory.get("last_proven_at")
    else:
        return None

    klass = str(source.get("resilience_class") or "")
    score = source.get("resilience_score")
    risk_frames = list(source.get("risk_off_frames") or [])
    if klass not in labels or score is None or not risk_frames:
        return None

    label, level = labels[klass]
    return {
        "label": label,
        "level": level,
        "evidence_state": evidence_state,
        "resilience_class": klass,
        "resilience_score": score,
        "confirmation_state": source.get("confirmation_state"),
        "risk_off_frames": risk_frames,
        "timeframes": deepcopy(source.get("timeframes") or {}),
        "age_minutes": age_minutes,
        "ttl_minutes": ttl_minutes,
        "last_proven_at": last_proven_at,
        "ranking_hint_only": True,
        "hard_gate": False,
        "decision_authority": "NONE",
    }


def _optional_resilience_context(research_root, now):
    path = research_root / "spot_v4_unified_market_context_v1/latest.json"
    try:
        value = read(path)
        fresh(value, now, "observed_at")
        rows = value.get("contexts")
        if not isinstance(rows, list):
            raise Unavailable("MARKET_CONTEXT_ROWS_INVALID")
    except Unavailable as exc:
        return {}, None, str(exc)

    index = {}
    for raw in rows:
        if not isinstance(raw, dict) or not raw.get("symbol"):
            continue
        symbol = str(raw["symbol"]).upper()
        existing = index.get(symbol)
        if existing is None:
            index[symbol] = raw
            continue
        try:
            if stamp(raw.get("observed_at")) > stamp(existing.get("observed_at")):
                index[symbol] = raw
        except Unavailable:
            pass

    fallback_error = None
    fallback_path = (
        research_root / "spot_v4_market_mover_resilience_context_v1/latest.json"
    )
    try:
        fallback = read(fallback_path)
        fresh(fallback, now, "observed_at")
        fallback_rows = fallback.get("contexts")
        if not isinstance(fallback_rows, list):
            raise Unavailable("MARKET_MOVER_RESILIENCE_ROWS_INVALID")
        for raw in fallback_rows:
            if not isinstance(raw, dict) or not raw.get("symbol"):
                continue
            symbol = str(raw["symbol"]).upper()
            # Unified Opportunity context remains preferred when both exist.
            index.setdefault(symbol, raw)
    except Unavailable as exc:
        fallback_error = str(exc)

    reference = None
    if rows:
        first = rows[0]
        usdt = deepcopy(first.get("usdt_d") or {})
        reference = {
            "observed_at": value.get("observed_at"),
            "updated_at": value.get("observed_at"),
            "btc": deepcopy(first.get("btc") or {}),
            "usdt_d": usdt,
            "usdt_d_pct": usdt.get("usdt_d_pct"),
            "usdt_d_1h_change_pct": (
                ((usdt.get("usdt_d_frames") or {}).get("1h") or {}).get("change_pct")
            ),
            "source": "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
            "market_mover_resilience_fallback_error": fallback_error,
        }
    return index, reference, None


def _optional_current_macro_context(research_root, now):
    """Read M4 Current Macro Context as bounded presentation-only evidence."""
    path = research_root / "spot_v4_unified_market_context_v1/latest.json"
    try:
        value = read(path)
        fresh(value, now, "observed_at")
    except Unavailable as exc:
        return {
            "schema": "SPOT_V4_CURRENT_MACRO_CONTEXT_V1",
            "schema_version": "1.0.0",
            "status": "UNAVAILABLE",
            "macro_context_id": None,
            "as_of_timestamp": None,
            "source_complete": False,
            "degraded_sources": [f"UNIFIED_MARKET_CONTEXT:{exc}"],
            "decision_authority": "NONE",
            "ready_effect": "NONE",
            "execution_effect": "NONE",
        }, str(exc)

    macro = value.get("current_macro_context")
    if not isinstance(macro, dict):
        return {
            "schema": "SPOT_V4_CURRENT_MACRO_CONTEXT_V1",
            "schema_version": "1.0.0",
            "status": "UNAVAILABLE",
            "macro_context_id": None,
            "as_of_timestamp": value.get("observed_at"),
            "source_complete": False,
            "degraded_sources": ["CURRENT_MACRO_CONTEXT_MISSING"],
            "decision_authority": "NONE",
            "ready_effect": "NONE",
            "execution_effect": "NONE",
        }, "CURRENT_MACRO_CONTEXT_MISSING"

    if macro.get("schema") != "SPOT_V4_CURRENT_MACRO_CONTEXT_V1":
        return {}, "CURRENT_MACRO_CONTEXT_SCHEMA_INVALID"
    if macro.get("decision_authority") != "NONE":
        return {}, "CURRENT_MACRO_CONTEXT_AUTHORITY_INVALID"
    if macro.get("ready_effect") != "NONE":
        return {}, "CURRENT_MACRO_CONTEXT_READY_EFFECT_INVALID"
    if macro.get("execution_effect") != "NONE":
        return {}, "CURRENT_MACRO_CONTEXT_EXECUTION_EFFECT_INVALID"
    parent_observed = stamp(value.get("observed_at"))
    macro_as_of = stamp(macro.get("as_of_timestamp"))
    if macro_as_of > parent_observed:
        return {}, "CURRENT_MACRO_CONTEXT_FUTURE_SOURCE"
    return deepcopy(macro), None


def _optional_major_mover_reference(research_root, now):
    path = research_root / "spot_v4_major_mover_context_v1/latest.json"
    try:
        value = read(path)
        fresh(value, now, "observed_at")
    except Unavailable as exc:
        return None, str(exc)
    ref = value.get("market_reference")
    return (deepcopy(ref) if isinstance(ref, dict) else None), None




EARLY_EVIDENCE_MODEL = "SPOT_V4_EARLY_EVIDENCE_BRIDGE_V1"
EARLY_EVIDENCE_SCHEMA = "1.1.0"


def _early_evidence_compact_row(raw):
    persistence = raw.get("external_persistence")
    persistence = persistence if isinstance(persistence, dict) else {}
    join = raw.get("current_bs_join")
    join = join if isinstance(join, dict) else {}
    current_state = raw.get("external_current_state")
    current_state = current_state if isinstance(current_state, dict) else {}
    internal_current = raw.get("internal_current_state")
    internal_current = internal_current if isinstance(internal_current, dict) else {}
    current_opportunity_id = raw.get("current_opportunity_id")
    current_bs_joined = bool(
        raw.get("current_bs_present") is True
        and current_opportunity_id
        and join.get("status") == "JOINED_CURRENT_OPPORTUNITY"
    )
    freshness_state = str(raw.get("freshness_state") or "").upper()
    return {
        "symbol": str(raw.get("symbol") or "").upper(),
        "episode_id": raw.get("episode_id"),
        "external_first_seen_at": raw.get("external_first_seen_at"),
        "external_last_seen_at": raw.get("external_last_seen_at"),
        "external_peak_at": raw.get("external_peak_at"),
        "external_runtime_first_ingested_at": raw.get("external_runtime_first_ingested_at"),
        "external_runtime_last_ingested_at": raw.get("external_runtime_last_ingested_at"),
        "external_event_count": int(raw.get("external_event_count") or 0),
        "external_sources": list(raw.get("external_sources") or [])[:8],
        "external_event_types": list(raw.get("external_event_types") or [])[:8],
        "external_persistence": {
            "persistent": bool(persistence.get("persistent")),
            "multi_hit": bool(persistence.get("multi_hit")),
            "event_count": int(persistence.get("event_count") or 0),
        },
        "external_peak_micro_move_pct": raw.get("external_peak_micro_move_pct"),
        "external_peak_alerts_this_hour": raw.get("external_peak_alerts_this_hour"),
        "external_peak_dominant_side": raw.get("external_peak_dominant_side"),
        "external_peak_dominant_pct": raw.get("external_peak_dominant_pct"),
        "external_current_state": {
            "event_type": current_state.get("event_type"),
            "direction": current_state.get("direction"),
            "price": current_state.get("price"),
            "micro_price_change_pct": current_state.get("micro_price_change_pct"),
            "alerts_this_hour": current_state.get("alerts_this_hour"),
            "dominant_side": current_state.get("dominant_side"),
            "dominant_pct": current_state.get("dominant_pct"),
        },
        "internal_detected_now": raw.get("internal_detected_now"),
        "internal_first_seen_at": raw.get("internal_first_seen_at"),
        "internal_first_seen_status": raw.get("internal_first_seen_status"),
        "internal_bridge_first_seen_at": raw.get("internal_bridge_first_seen_at"),
        "internal_peak_at": raw.get("internal_peak_at"),
        "internal_peak_state": raw.get("internal_peak_state"),
        "internal_current_state": {
            "micro_state": internal_current.get("micro_state"),
            "micro_rank_1m": internal_current.get("micro_rank_1m"),
            "micro_volume_ratio": internal_current.get("micro_volume_ratio"),
            "micro_persistent_up": internal_current.get("micro_persistent_up"),
            "sonar_state": internal_current.get("sonar_state"),
            "activity_state": internal_current.get("activity_state"),
            "attention_score": internal_current.get("attention_score"),
            "extension_flag": internal_current.get("extension_flag"),
        },
        "freshness_state": freshness_state,
        "evidence_age_sec": raw.get("evidence_age_sec"),
        "current_opportunity_id": current_opportunity_id,
        "current_generation_id": raw.get("current_generation_id"),
        "current_generation_instance_id": raw.get("current_generation_instance_id"),
        "current_bs_present": raw.get("current_bs_present"),
        "current_bs_joined": current_bs_joined,
        "current_bs_status": raw.get("current_bs_status"),
        "current_blocker": raw.get("current_blocker"),
        "current_blockers": list(raw.get("current_blockers") or [])[:8],
        "current_plan_available": bool(raw.get("current_plan_available")),
        "current_ready": bool(raw.get("current_ready")),
        "join_relation": join.get("relation"),
        "generation_binding_status": join.get("generation_binding_status"),
        "attention_scope": (
            "CURRENT_BS_CONTEXT" if current_bs_joined else "EXTERNAL_ONLY"
        ),
        "standalone_attention_eligible": (
            freshness_state == "FRESH" or current_bs_joined
        ),
        "attention_only": True,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "automatic_promotion": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }


def _optional_early_evidence_candidates(research_root, now):
    """Presentation-only SEB-3 source. Failure never blocks canonical BS."""
    path = research_root / "spot_v4_early_evidence_bridge_v1/latest.json"
    try:
        value = read(path)
        fresh(value, now)
        if value.get("model") != EARLY_EVIDENCE_MODEL:
            raise Unavailable("EARLY_EVIDENCE_MODEL_MISMATCH")
        if str(value.get("schema_version") or "") != EARLY_EVIDENCE_SCHEMA:
            raise Unavailable("EARLY_EVIDENCE_SCHEMA_MISMATCH")
        authority = value.get("authority")
        if not isinstance(authority, dict):
            raise Unavailable("EARLY_EVIDENCE_AUTHORITY_INVALID")
        if not (
            authority.get("decision_authority") == "NONE"
            and authority.get("execution_effect") == "NONE"
            and authority.get("automatic_promotion") is False
            and authority.get("changes_admission") is False
            and authority.get("changes_score") is False
            and authority.get("ready_mutation") is False
            and authority.get("paper_mutation") is False
            and authority.get("telegram_mutation") is False
            and authority.get("be_mutation") is False
            and authority.get("live_order_change") is False
        ):
            raise Unavailable("EARLY_EVIDENCE_AUTHORITY_INVALID")
        episodes = value.get("episodes")
        if not isinstance(episodes, list):
            raise Unavailable("EARLY_EVIDENCE_ROWS_INVALID")
    except Unavailable as exc:
        return [], str(exc)

    grouped = {}
    for raw in episodes:
        if not isinstance(raw, dict):
            continue
        symbol = str(raw.get("symbol") or "").upper()
        if not symbol:
            continue
        if raw.get("decision_authority") != "NONE":
            continue
        if raw.get("execution_effect") != "NONE":
            continue
        if raw.get("automatic_promotion") is not False:
            continue
        if raw.get("ready_mutation") is not False:
            continue
        if raw.get("paper_mutation") is not False:
            continue
        if raw.get("telegram_mutation") is not False:
            continue
        if raw.get("be_mutation") is not False:
            continue
        if raw.get("live_order_change") is not False:
            continue
        try:
            first = stamp(raw.get("external_first_seen_at"))
            last = stamp(raw.get("external_last_seen_at"))
        except Unavailable:
            continue
        if first > now or last > now:
            continue
        grouped.setdefault(symbol, []).append(raw)

    selected = []
    for symbol, rows in grouped.items():
        joined = [
            row for row in rows
            if row.get("current_bs_present") is True
            and row.get("current_opportunity_id")
            and isinstance(row.get("current_bs_join"), dict)
            and row["current_bs_join"].get("status") == "JOINED_CURRENT_OPPORTUNITY"
        ]
        if joined:
            current_ids = {
                str(row.get("current_opportunity_id"))
                for row in joined
                if row.get("current_opportunity_id")
            }
            if len(current_ids) == 1:
                chosen = min(
                    joined,
                    key=lambda row: (
                        stamp(row.get("external_first_seen_at")),
                        str(row.get("episode_id") or ""),
                    ),
                )
            else:
                # Ambiguous current identity must not be collapsed by symbol.
                fresh_rows = [
                    row for row in rows
                    if str(row.get("freshness_state") or "").upper() == "FRESH"
                ]
                if not fresh_rows:
                    continue
                chosen = max(
                    fresh_rows,
                    key=lambda row: (
                        stamp(row.get("external_last_seen_at")),
                        str(row.get("episode_id") or ""),
                    ),
                )
        else:
            fresh_rows = [
                row for row in rows
                if str(row.get("freshness_state") or "").upper() == "FRESH"
            ]
            if not fresh_rows:
                continue
            chosen = max(
                fresh_rows,
                key=lambda row: (
                    stamp(row.get("external_last_seen_at")),
                    str(row.get("episode_id") or ""),
                ),
            )
        selected.append(_early_evidence_compact_row(chosen))

    selected.sort(
        key=lambda row: (
            0 if row.get("freshness_state") == "FRESH" else 1,
            0 if row.get("current_bs_joined") else 1,
            -int((row.get("external_persistence") or {}).get("event_count") or 0),
            str(row.get("symbol") or ""),
        )
    )
    for index, row in enumerate(selected, start=1):
        row["early_evidence_rank"] = index
    return selected[:40], None

CONSUMER_STATE_MODEL = "SPOT_V4_CONSUMER_STATE_EXPLANATION_V1"
CONSUMER_STATE_SCHEMA = "1.0.0"
FAST_ADMISSION_LIFECYCLE_MODEL = "SPOT_V4_FAST_ADMISSION_LIFECYCLE_V1"
FAST_READY_PENDING_MODEL = "SPOT_V4_FAST_READY_PENDING_DECISION_V1"


def _positive_number(value):
    try:
        return float(value) > 0
    except (TypeError, ValueError):
        return False


def _canonical_geometry_available(context):
    context = context if isinstance(context, dict) else {}
    plan = context.get("plan")
    if not isinstance(plan, dict):
        return False
    entry = (plan.get("entry_plan") or {}).get("entry_reference")
    invalidation = (plan.get("invalidation") or {}).get("structural_price")
    targets = plan.get("targets")
    valid_targets = [
        target for target in (targets or [])
        if isinstance(target, dict) and _positive_number(target.get("price"))
    ]
    return bool(_positive_number(entry) and _positive_number(invalidation) and valid_targets)


def _canonical_ready_plan_projections(canonical_contexts, ready_by_id, paper_by_id):
    """Read-only exact plan projection for current CANONICAL_READY contexts.

    Identity must match on symbol, opportunity, generation, signal id and
    plan hash between the canonical BS context and the M21 ready feed.
    Anything less is omitted (fail closed). This adds no authority.
    """
    rows = []
    for context in canonical_contexts or []:
        if not isinstance(context, dict):
            continue
        if str(context.get("plan_status") or "").upper() != "CANONICAL_READY":
            continue
        if context.get("canonical_ready") is not True:
            continue
        symbol = str(context.get("symbol") or "").upper()
        opportunity_id = str(context.get("opportunity_id") or "")
        generation_id = str(context.get("generation_id") or "")
        signal_id = str(context.get("signal_id") or "")
        plan_hash = str(context.get("plan_hash") or "")
        if not (symbol and opportunity_id and generation_id and signal_id and plan_hash):
            continue
        ready = (ready_by_id or {}).get(signal_id)
        if not isinstance(ready, dict):
            continue
        if not (
            str(ready.get("symbol") or "").upper() == symbol
            and str(ready.get("opportunity_id") or "") == opportunity_id
            and str(ready.get("generation_id") or "") == generation_id
            and str(ready.get("signal_id") or "") == signal_id
            and str(ready.get("plan_hash") or "") == plan_hash
        ):
            continue
        plan = ready.get("plan") if isinstance(ready.get("plan"), dict) else {}
        entry_plan = plan.get("entry_plan") if isinstance(plan.get("entry_plan"), dict) else {}
        invalidation = plan.get("invalidation") if isinstance(plan.get("invalidation"), dict) else {}
        selected = invalidation.get("selected") if isinstance(invalidation.get("selected"), dict) else {}
        anchor = selected.get("anchor") if isinstance(selected.get("anchor"), dict) else {}
        entry = entry_plan.get("entry_reference")
        invalid_below = anchor.get("price")
        if invalid_below is None:
            invalid_below = invalidation.get("structural_price")
        try:
            entry = float(entry)
            invalid_below = float(invalid_below)
        except (TypeError, ValueError):
            continue
        if entry <= 0 or invalid_below <= 0:
            continue
        targets = []
        for target in plan.get("targets") or []:
            if not isinstance(target, dict):
                continue
            try:
                price = float(target.get("price"))
            except (TypeError, ValueError):
                continue
            if price <= 0:
                continue
            targets.append({
                "label": target.get("label") or f"TP{target.get('level')}",
                "level": target.get("level"),
                "price": price,
                "return_pct": target.get("return_pct"),
                "net_return_pct": target.get("net_return_pct"),
                "rr": target.get("rr"),
                "kind": target.get("kind"),
                "timeframe": target.get("timeframe"),
            })
        if not targets:
            continue
        risk_pct = invalidation.get("structural_risk_pct")
        if risk_pct is None:
            risk_pct = entry_plan.get("generation_risk_pct")
        paper = (paper_by_id or {}).get(signal_id)
        paper_position = None
        if isinstance(paper, dict):
            paper_position = {
                "position_state": paper.get("position_state"),
                "observation_state": paper.get("observation_state"),
                "position_closed_at": paper.get("position_closed_at"),
                "fill_at": paper.get("fill_at"),
                "fill_price": paper.get("fill_price"),
                "highest_tp_hit": paper.get("highest_tp_hit"),
                "pre_tp1_failure_exit_reason": paper.get("pre_tp1_failure_exit_reason"),
            }
        rows.append({
            "symbol": symbol,
            "opportunity_id": opportunity_id,
            "generation_id": generation_id,
            "signal_id": signal_id,
            "plan_hash": plan_hash,
            "side": ready.get("side") or plan.get("side"),
            "lane": plan.get("lane") or context.get("lane"),
            "decision_at": ready.get("decision_at") or context.get("decision_at"),
            "ready_at": ready.get("ready_at") or context.get("ready_at"),
            "entry_reference": entry,
            "invalid_below": invalid_below,
            "risk_pct": risk_pct,
            "exit_profile": plan.get("exit_profile"),
            "targets": targets,
            "paper_position": paper_position,
            "source": "SPOT_V4_CANONICAL_BS_PLAN_READY_V1_READY_FEED_EXACT_IDENTITY",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "presentation_only": True,
        })
    return rows


def _exact_consumer_identity(row, *, signal_id, symbol, opportunity_id, generation_id):
    if not isinstance(row, dict):
        return False
    return (
        str(row.get("signal_id") or "") == str(signal_id or "")
        and str(row.get("symbol") or "").upper() == str(symbol or "").upper()
        and str(row.get("opportunity_id") or "") == str(opportunity_id or "")
        and str(row.get("generation_id") or "") == str(generation_id or "")
    )


def _optional_paper_explainability_rows(
    paper_root,
    status_evaluated_at,
    *,
    filename,
    expected_model,
):
    """Optional exact-identity consumer evidence; never changes PAPER state."""
    path = paper_root / filename
    try:
        value = read(path)
        require(value.get("model") == expected_model, "CONSUMER_EXPLAIN_MODEL_MISMATCH")
        require(
            stamp(value.get("evaluated_at")) == stamp(status_evaluated_at),
            "CONSUMER_EXPLAIN_SNAPSHOT_MISMATCH",
        )
        rows = value.get("rows")
        require(isinstance(rows, list), "CONSUMER_EXPLAIN_ROWS_INVALID")
        safe_rows = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            if row.get("decision_authority") != "NONE":
                continue
            if row.get("execution_effect") != "NONE":
                continue
            safe_rows.append(row)
        return safe_rows, None
    except Unavailable as exc:
        return [], str(exc)


def _consumer_state_explanation(
    early_row,
    *,
    canonical_contexts,
    signals_by_id,
    lifecycle_rows,
    pending_rows,
    lifecycle_error=None,
    pending_error=None,
):
    """Explain current consumer state without creating actionability or plan geometry."""
    early_row = early_row if isinstance(early_row, dict) else {}
    symbol = str(early_row.get("symbol") or "").upper()
    opportunity_id = early_row.get("current_opportunity_id")
    expected_generation_id = early_row.get("current_generation_id")
    context = (
        canonical_contexts.get(opportunity_id)
        if opportunity_id and isinstance(canonical_contexts, dict)
        else None
    )
    context = context if isinstance(context, dict) else {}
    context_plan = context.get("plan") if isinstance(context.get("plan"), dict) else {}
    context_generation_id = context.get("generation_id") or context_plan.get("generation_id")
    context_symbol = str(context.get("symbol") or context_plan.get("symbol") or "").upper()
    plan_status = str(context.get("plan_status") or "")
    canonical_ready = bool(
        context
        and plan_status == "CANONICAL_READY"
        and context.get("canonical_ready") is True
    )

    base = {
        "model": CONSUMER_STATE_MODEL,
        "schema_version": CONSUMER_STATE_SCHEMA,
        "available": bool(context),
        "exact_identity_complete": False,
        "exact_identity_match": False,
        "symbol": symbol or None,
        "opportunity_id": opportunity_id,
        "generation_id": context_generation_id or expected_generation_id,
        "signal_id": context.get("signal_id"),
        "plan_hash": context.get("plan_hash"),
        "canonical_plan_status": plan_status or None,
        "canonical_ready": canonical_ready,
        "canonical_plan_geometry_available": (
            _canonical_geometry_available(context) if canonical_ready else False
        ),
        "paper_signal_present": False,
        "paper_admission_state": (
            "NOT_APPLICABLE_CURRENT_BS_NOT_READY"
            if not canonical_ready else "UNKNOWN_EXACT_CONSUMER_STATE"
        ),
        "paper_position_state": None,
        "paper_rejection_reasons": [],
        "fast_admission_lifecycle_state": None,
        "current_fast_strength_episode_id": None,
        "pending_decision_state": "NONE",
        "consumer_actionability_state": (
            "CURRENT_BS_NOT_CANONICAL_READY"
            if not canonical_ready else "CANONICAL_READY_CONSUMER_UNKNOWN"
        ),
        "source_errors": [
            error for error in (lifecycle_error, pending_error) if error
        ],
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "presentation_only": True,
    }

    if not context:
        base["paper_admission_state"] = "NO_EXACT_CURRENT_CANONICAL_IDENTITY"
        base["consumer_actionability_state"] = "NO_EXACT_CURRENT_CANONICAL_IDENTITY"
        return base
    if not symbol or not opportunity_id:
        base["paper_admission_state"] = "CURRENT_IDENTITY_INCOMPLETE"
        base["consumer_actionability_state"] = "CURRENT_IDENTITY_INCOMPLETE"
        return base
    if context_symbol != symbol:
        base["paper_admission_state"] = "CURRENT_IDENTITY_MISMATCH"
        base["consumer_actionability_state"] = "CURRENT_IDENTITY_MISMATCH"
        return base
    if (
        expected_generation_id
        and context_generation_id
        and str(expected_generation_id) != str(context_generation_id)
    ):
        base["paper_admission_state"] = "CURRENT_IDENTITY_MISMATCH"
        base["consumer_actionability_state"] = "CURRENT_IDENTITY_MISMATCH"
        return base
    if not canonical_ready:
        return base

    signal_id = context.get("signal_id")
    generation_id = context_generation_id
    if not all((signal_id, opportunity_id, generation_id, symbol)):
        base["paper_admission_state"] = "CANONICAL_READY_IDENTITY_INCOMPLETE"
        base["consumer_actionability_state"] = "CANONICAL_READY_IDENTITY_INCOMPLETE"
        return base

    base["generation_id"] = generation_id
    base["signal_id"] = signal_id
    base["exact_identity_complete"] = True
    base["exact_identity_match"] = True

    paper_signal = signals_by_id.get(signal_id) if isinstance(signals_by_id, dict) else None
    if paper_signal is not None and not _exact_consumer_identity(
        paper_signal,
        signal_id=signal_id,
        symbol=symbol,
        opportunity_id=opportunity_id,
        generation_id=generation_id,
    ):
        base["exact_identity_match"] = False
        base["paper_admission_state"] = "PAPER_SIGNAL_IDENTITY_MISMATCH"
        base["consumer_actionability_state"] = "PAPER_SIGNAL_IDENTITY_MISMATCH"
        return base

    lifecycle = next(
        (
            row for row in lifecycle_rows
            if _exact_consumer_identity(
                row,
                signal_id=signal_id,
                symbol=symbol,
                opportunity_id=opportunity_id,
                generation_id=generation_id,
            )
        ),
        None,
    )
    pending = next(
        (
            row for row in pending_rows
            if _exact_consumer_identity(
                row,
                signal_id=signal_id,
                symbol=symbol,
                opportunity_id=opportunity_id,
                generation_id=generation_id,
            )
        ),
        None,
    )

    if paper_signal is not None:
        position_state = str(paper_signal.get("position_state") or "").upper() or None
        base["paper_signal_present"] = True
        base["paper_admission_state"] = "ADMITTED"
        base["paper_position_state"] = position_state
        if position_state == "READY":
            base["consumer_actionability_state"] = "PAPER_READY"
        elif position_state == "OPEN":
            base["consumer_actionability_state"] = "PAPER_OPEN"
        elif position_state == "PARTIAL_TP1_60":
            base["consumer_actionability_state"] = "PAPER_PARTIAL_TP1_60"
        elif position_state == "RUNNER_ACTIVE_20":
            base["consumer_actionability_state"] = "PAPER_RUNNER_ACTIVE_20"
        elif (
            bool(paper_signal.get("terminal"))
            or str(position_state or "").startswith("CLOSED_")
        ):
            base["consumer_actionability_state"] = "PAPER_TERMINAL"
        else:
            base["consumer_actionability_state"] = "PAPER_ACTIVE_OBSERVATION"
    elif lifecycle is not None and lifecycle.get("gate_admitted") is False:
        base["paper_admission_state"] = "SUPPRESSED"
        base["paper_rejection_reasons"] = list(lifecycle.get("gate_reason_codes") or [])[:16]
        base["consumer_actionability_state"] = "PAPER_ADMISSION_SUPPRESSED"
    elif pending is not None:
        base["paper_admission_state"] = "PENDING_DECISION"
        base["paper_rejection_reasons"] = list(pending.get("reason_codes") or [])[:16]
        base["consumer_actionability_state"] = "PAPER_PENDING_DECISION"
    elif not base["source_errors"]:
        base["paper_admission_state"] = "NOT_PAPER_ACTIVE"
        base["consumer_actionability_state"] = "CANONICAL_READY_NOT_PAPER_ACTIVE"

    if lifecycle is not None:
        base["fast_admission_lifecycle_state"] = lifecycle.get("lifecycle_state")
        base["current_fast_strength_episode_id"] = lifecycle.get(
            "current_fast_strength_episode_id"
        )
    if pending is not None:
        base["pending_decision_state"] = pending.get("state") or "PENDING_DECISION"
        if base["current_fast_strength_episode_id"] is None:
            base["current_fast_strength_episode_id"] = pending.get(
                "fast_strength_episode_id"
            )

    return base


def _attach_resilience(row, resilience_index):
    symbol = str(row.get("symbol") or "").upper()
    context = resilience_index.get(symbol)
    if not context:
        return
    resilience = context.get("market_pressure_resilience")
    if not isinstance(resilience, dict):
        return
    memory = (
        context.get("market_pressure_resilience_memory")
        if isinstance(context.get("market_pressure_resilience_memory"), dict)
        else {}
    )
    row["market_pressure_resilience"] = deepcopy(resilience)
    row["market_pressure_resilience_memory"] = deepcopy(memory)
    row["btc_resilience_badge"] = _resilience_badge(resilience, memory)


def _annotate_market_movers(market_movers, resilience_index):
    if not isinstance(market_movers, dict):
        return
    for key in ("gainers", "losers"):
        rows = market_movers.get(key)
        if isinstance(rows, list):
            for row in rows:
                if isinstance(row, dict):
                    _attach_resilience(row, resilience_index)
    windows = market_movers.get("windows")
    if isinstance(windows, dict):
        for payload in windows.values():
            if not isinstance(payload, dict):
                continue
            for key in ("gainers", "losers"):
                rows = payload.get(key)
                if isinstance(rows, list):
                    for row in rows:
                        if isinstance(row, dict):
                            _attach_resilience(row, resilience_index)


def _codes(value):
    if isinstance(value, list):
        return [str(item) for item in value if item not in (None, "")]
    if value in (None, ""):
        return []
    return [str(value)]


def blocker_explainability(
    opportunity_id,
    canonical_context,
    phase_maps,
    phase_errors,
    taxonomy_map,
    taxonomy_error,
):
    p5 = phase_maps["P5"].get(opportunity_id, {})
    p6 = phase_maps["P6"].get(opportunity_id, {})
    p7 = phase_maps["P7"].get(opportunity_id, {})
    p8 = canonical_context or {}
    taxonomy = taxonomy_map.get(opportunity_id, {})

    if taxonomy:
        chain = [
            {
                "phase": item.get("phase"),
                "label": PHASE_LABELS.get(item.get("phase"), item.get("phase")),
                "status": item.get("status"),
                "codes": list(item.get("reason_codes") or []),
                "propagation_only": bool(item.get("propagation_only")),
            }
            for item in taxonomy.get("propagation_chain") or []
        ]
        blocker_class = str(taxonomy.get("blocker_class") or "")
        ready = str(taxonomy.get("plan_status") or "") == "CANONICAL_READY"
        root = None if ready else {
            "phase": taxonomy.get("root_gate_phase"),
            "origin_phase": taxonomy.get("root_origin_phase"),
            "code": taxonomy.get("root_code"),
            "status": next(
                (
                    item.get("status")
                    for item in chain
                    if item.get("phase") == taxonomy.get("root_gate_phase")
                ),
                None,
            ),
            "label": taxonomy.get("root_label_id"),
            "blocker_class": blocker_class,
            "research_continuation": taxonomy.get("research_continuation"),
            "taxonomy_known": taxonomy.get("taxonomy_known"),
        }
        return {
            "root_blocker": root,
            "blocker_chain": chain,
            "evidence_complete": True,
            "missing_evidence_phases": [],
            "blocker_class": blocker_class,
            "research_tracking": (
                "CANONICAL_READY"
                if ready
                else (
                    "OBSERVE_ONLY_DOES_NOT_BYPASS_READY"
                    if blocker_class == "RESEARCH"
                    else "FIX_REQUIRED_DOES_NOT_BYPASS_READY"
                )
            ),
            "research_marker": (
                None if ready else ("*R" if blocker_class == "RESEARCH" else "!H")
            ),
            "canonical_gate_bypassed": False,
            "taxonomy_source": taxonomy.get("model"),
        }

    # Fallback explainability is deliberately limited to canonical gate phases
    # P5-P8. P3 observer errors are not assumed to be canonical root blockers.
    propagation = {"PHASE5_NOT_ENTRYABLE", "PHASE6_NOT_QUALIFIED", "PHASE7_NOT_COMPLETE"}
    chain = [
        {"phase": "P5", "label": PHASE_LABELS["P5"],
         "status": p5.get("entry_policy_status"), "codes": _codes(p5.get("reason_codes"))},
        {"phase": "P6", "label": PHASE_LABELS["P6"],
         "status": p6.get("qualification_status"), "codes": _codes(p6.get("reason_codes"))},
        {"phase": "P7", "label": PHASE_LABELS["P7"],
         "status": p7.get("target_exit_status"), "codes": _codes(p7.get("reason_codes"))},
        {"phase": "P8", "label": PHASE_LABELS["P8"],
         "status": p8.get("plan_status"), "codes": _codes(p8.get("reason_codes"))},
    ]
    root = None
    for item in chain:
        codes = [code for code in item["codes"] if code not in propagation]
        if codes:
            root = {
                "phase": item["phase"],
                "origin_phase": item["phase"],
                "code": codes[0],
                "status": item.get("status"),
                "label": item["label"],
                "blocker_class": "UNKNOWN",
                "research_continuation": "UNKNOWN",
                "taxonomy_known": False,
            }
            break

    missing = [phase for phase, error in phase_errors.items() if error]
    if taxonomy_error:
        missing.append("TAXONOMY")
    plan_status = str(p8.get("plan_status") or "")
    return {
        "root_blocker": root,
        "blocker_chain": chain,
        "evidence_complete": False,
        "missing_evidence_phases": sorted(set(missing)),
        "blocker_class": "UNKNOWN" if plan_status != "CANONICAL_READY" else "INFO",
        "research_tracking": (
            "CANONICAL_READY"
            if plan_status == "CANONICAL_READY"
            else "EXPLAINABILITY_FALLBACK_DOES_NOT_BYPASS_READY"
        ),
        "research_marker": None if plan_status == "CANONICAL_READY" else "!?",
        "canonical_gate_bypassed": False,
        "taxonomy_source": None,
    }

def _execution_target_metrics(fill_price, invalid_below, targets):
    try:
        fill = float(fill_price)
        invalid = float(invalid_below)
    except (TypeError, ValueError):
        fill = None
        invalid = None
    result = []
    for raw in targets or []:
        target = deepcopy(raw)
        try:
            price = float(target.get("price"))
        except (TypeError, ValueError):
            price = None
        execution_return_pct = None
        execution_rr = None
        if (
            fill is not None and fill > 0
            and invalid is not None and fill > invalid
            and price is not None and price > 0
        ):
            execution_return_pct = (price / fill - 1.0) * 100.0
            execution_rr = (price - fill) / (fill - invalid)
        target["plan_return_pct"] = target.get("return_pct")
        target["plan_rr"] = target.get("rr")
        target["execution_return_pct"] = execution_return_pct
        target["execution_rr"] = execution_rr
        result.append(target)
    return result


def project_signal(signal, ready, activation, public_ids):
    require(identity(signal) == identity(ready) and all(identity(signal)),
            "SIGNAL_IDENTITY_MISMATCH")
    plan = ready.get("plan")
    require(isinstance(plan, dict) and digest(plan) == ready["plan_hash"],
            "PLAN_HASH_MISMATCH")
    require(signal.get("canonical_plan") == plan, "PAPER_PLAN_MISMATCH")
    require(signal.get("model") == PAPER and signal.get("decision_owner") == OWNER,
            "PAPER_OWNER_MISMATCH")
    require(signal.get("canonical_ready") is True
            and signal.get("immutable_plan") is True
            and signal.get("retroactive_admission") is False
            and signal.get("execution_effect") == "PAPER_ONLY"
            and signal.get("live_order_change") is False, "PAPER_BOUNDARY_INVALID")
    require(ready.get("ready_owner") == OWNER and ready.get("canonical_ready") is True
            and ready.get("immutable") is True, "READY_BOUNDARY_INVALID")
    require(stamp(signal.get("ready_at")) > stamp(activation.get("activated_at")),
            "PRE_ACTIVATION_SIGNAL")
    require(signal["signal_id"] not in activation.get("baseline_signals", {}),
            "BASELINE_SIGNAL")
    require(signal.get("symbol") == ready.get("symbol") == plan.get("symbol"),
            "SYMBOL_MISMATCH")
    require(signal.get("entry_reference") == plan.get("entry_plan", {}).get("entry_reference")
            and signal.get("invalid_below") == plan.get("invalidation", {}).get("structural_price")
            and signal.get("exit_profile") == plan.get("exit_profile")
            and signal.get("exit_plan") == plan.get("exit_plan"), "FROZEN_FIELDS_MISMATCH")
    targets = signal.get("targets")
    require(isinstance(targets, list) and digest(targets) == signal.get("targets_sha256"),
            "TARGET_HASH_MISMATCH")
    expected_targets = [dict(t, label="TP" + str(t["level"])) for t in plan.get("targets", [])]
    require(targets == expected_targets, "TARGET_PLAN_MISMATCH")
    highest = signal.get("highest_tp_hit")
    require(isinstance(highest, int) and not isinstance(highest, bool)
            and 0 <= highest <= len(targets), "TP_INDEX_INVALID")
    state = signal.get("state")
    require(isinstance(state, str) and bool(state), "LIFECYCLE_MISSING")
    row = {k: deepcopy(signal.get(k)) for k in (
        "signal_id", "symbol", "decision_at", "observed_at", "entry_reference",
        "fill_price", "fill_at", "invalid_below", "invalid_at", "window_completed_at",
        "highest_tp_hit", "mfe_pct", "mae_pct", "current_price", "current_move_pct",
        "targets", "first_hit_at",
        "plan_hash", "opportunity_id", "generation_id", "exit_profile",
        "strategy_id", "lane", "profile_id",
        "trigger_count", "trigger_signal_ids", "last_trigger_at",
        "position_state", "position_closed_at", "paper_position_accounting",
        "pre_tp1_failure_exit_reason", "pre_tp1_failure_exit_mode",
        "duplicate_owner_reconciliation_reason",
        "execution_rejected_at", "execution_rejected_price",
        "execution_rejection_reasons", "execution_geometry_at_admission",
        "execution_geometry_at_fill",
    )}
    economic = _economic_position_projection(signal)
    row["economic_position_state"] = economic["position_state"]
    row["economic_position_closed_at"] = economic["position_closed_at"]
    row["economic_close_reason"] = economic["close_reason"]
    row["economic_projection_source"] = economic["projection_source"]
    row["economic_position_state_persisted"] = economic["persisted_position_state"]
    row["economic_position_closed_at_persisted"] = economic["persisted_position_closed_at"]
    row["economic_terminal"] = economic["economic_terminal"]
    row["targets"] = _execution_target_metrics(
        signal.get("fill_price"), signal.get("invalid_below"), targets
    )
    tp1_execution = row["targets"][0] if row["targets"] else {}
    tp1_edge = tp1_execution.get("execution_return_pct")
    tp1_rr = tp1_execution.get("execution_rr")
    execution_geometry = (
        signal.get("execution_geometry_at_fill")
        if isinstance(signal.get("execution_geometry_at_fill"), dict)
        else signal.get("execution_geometry_at_admission")
        if isinstance(signal.get("execution_geometry_at_admission"), dict)
        else {}
    )
    execution_checks = (
        execution_geometry.get("acceptance_checks")
        if isinstance(execution_geometry.get("acceptance_checks"), dict)
        else {}
    )
    execution_tp1_qualified = bool(
        execution_geometry.get("passed") is True
        and execution_checks.get("TP1_NET_OK") is True
        and signal.get("execution_rejected_at") is None
    )
    row["execution_tp1_return_pct"] = tp1_edge
    row["execution_tp1_rr"] = tp1_rr
    row["execution_tp1_qualified"] = execution_tp1_qualified
    row["execution_tp1_hit"] = bool(highest >= 1 and execution_tp1_qualified)
    assignment = public_ids.get(signal["signal_id"], {})
    row["public_signal_id"] = (
        assignment.get("public_signal_id")
        if assignment.get("plan_hash") == signal["plan_hash"] else None
    )
    trigger_count = int(signal.get("trigger_count") or 0)
    require(trigger_count >= 0, "TRIGGER_COUNT_INVALID")
    trigger_signal_ids = signal.get("trigger_signal_ids") or []
    require(isinstance(trigger_signal_ids, list), "TRIGGER_IDS_INVALID")
    require(trigger_count == len(trigger_signal_ids), "TRIGGER_COUNT_MISMATCH")
    row.update(
        lifecycle_state=state,
        terminal=state in TERMINAL,
        ui_status=("SIGNAL_READY" if state in {"READY", "OPEN_PENDING_FILL"}
                   else state if state in TERMINAL else "SIGNAL_ACTIVE"),
        target_count=len(targets),
        next_target=deepcopy(targets[highest]) if highest < len(targets) else None,
        macro_regime=plan.get("market_context", {}).get("macro_regime"),
        trigger_multiplier=1 + trigger_count,
        trigger_label=f"x{1 + trigger_count}",
        trigger_repeats=trigger_count,
        has_repeat_trigger=trigger_count > 0,
    )
    return row


# The active BS writer is now UID979 in an isolated S8 state tree.
# This is a fixed read-only location, selected by explicit deployment opt-in:
# NEVER redirect all other legacy Web/READY/PAPER read models to this root.
_NATIVE_S8_RESEARCH_ROOT = Path('/var/lib/bottrade-spot-s8/bs/research')


def _current_stage_lifecycle_evidence(research_root: Path, now: datetime):
    """Return signed M11 lifecycle only when the current Stage owner is healthy."""
    stage_root = research_root / "spot_v4_unified_opportunity_v1"
    ledger = stage_root / "stage_provenance_receipts.jsonl"
    diagnostics = stage_root / "stage_provenance_cycle_diagnostics.json"
    try:
        diag = read(diagnostics)
        fresh(diag, now)
        require(
            diag.get("model") == "SPOT_V4_STAGE_RECEIPT_CYCLE_DIAGNOSTICS_V1"
            and diag.get("status") == "PASS_RESEARCH_STAGE_RECEIPT_CYCLE"
            and int(diag.get("checked") or 0) > 0
            and diag.get("decision_authority") == "NONE"
            and diag.get("execution_effect") == "NONE"
            and diag.get("ready_mutation") is False
            and diag.get("paper_mutation") is False
            and diag.get("be_mutation") is False
            and diag.get("live_order_change") is False,
            "M11_STAGE_OWNER_NOT_CURRENT_PASS",
        )
        owner_uid = 979 if research_root == _NATIVE_S8_RESEARCH_ROOT else 0
        history = load_stage_history(
            ledger,
            evaluated_at=now.isoformat(),
            limit=1500,
            trusted_owner_uid=owner_uid,
            current_lifecycle=True,
        )
        # Non-empty signed ledger that cannot be validated must fail closed.
        if ledger.exists() and ledger.stat().st_size > 0 and not history:
            raise Unavailable("M11_SIGNED_STAGE_LEDGER_INVALID")
        return history, True, diag.get("evaluated_at")
    except (Unavailable, OSError):
        return [], False, None


def _current_native_watch_evidence(research_root: Path, opportunity: dict,
                                   now: datetime) -> list[dict]:
    enabled = os.environ.get('SPOT_V4_WEB_NATIVE_S8_READ_ONLY', '')
    if enabled not in ('', 'READ_ONLY'):
        return []  # unknown config: fail closed, never a fallback writer
    source = _NATIVE_S8_RESEARCH_ROOT if enabled=='READ_ONLY' else research_root
    path = source / 'spot_v4_unified_opportunity_v1/native_pattern_lane_watch_receipts.jsonl'
    if not path.exists():
        return []
    try:
        return load_current_native_watch(
            path,
            opportunities=(read(source / 'spot_v4_unified_opportunity_v1/latest.json')
                           if enabled=='READ_ONLY' else opportunity),
            market_context=read(source / 'spot_v4_unified_market_context_v1/latest.json'),
            phase3=read(source / 'spot_v4_unified_invalidation_research_v1/latest.json'),
            generation=read(source / 'spot_v4_unified_generation_requalification_v1/latest.json'),
            evaluated_at=now.isoformat(),
        )
    except Unavailable:
        return []


# Only canonical snapshot projection opts into scoped BS/PAPER owner sources.
# The other legacy Web routes and historical research stay on their own roots.
_CANONICAL_S8_PAPER_ROOT = Path('/var/lib/bottrade-spot-s8/paper')
_CANONICAL_S8_DISCOVERY_REL = Path('spot_v4_bs_fresh_rotation_refresh_v1/fresh_rotation_top10_latest.json')


def _canonical_snapshot_paths(research_root: Path, discovery_path: Path):
    mode = os.environ.get('BS_PRESENTATION_S8_CANONICAL_READ_ONLY', '')
    if mode not in ('', 'READ_ONLY'):
        raise Unavailable('S8_CANONICAL_READ_MODE_INVALID')
    if mode == 'READ_ONLY':
        source = _NATIVE_S8_RESEARCH_ROOT
        return source, _CANONICAL_S8_PAPER_ROOT, source / _CANONICAL_S8_DISCOVERY_REL
    return research_root, research_root / 'spot_v4_signal_dev_paper_v1', discovery_path


def snapshot(research_root: Path, discovery_path: Path, *, now=None):
    now = now or datetime.now(timezone.utc)
    research_root, paper_root, discovery_path = _canonical_snapshot_paths(
        research_root, discovery_path)
    ready_root = research_root / "spot_v4_canonical_bs_plan_ready_v1"
    opportunity = read(research_root / "spot_v4_unified_opportunity_v1/latest.json")
    canonical = read(ready_root / "latest.json")
    feed = read(ready_root / "ready_feed.json")
    status = read(paper_root / "latest_status.json")
    refresh = read(research_root / "spot_v4_bs_fresh_rotation_refresh_v1/latest_summary.json")
    discovery = read(discovery_path)

    resilience_index, resilience_reference, resilience_error = _optional_resilience_context(
        research_root, now
    )
    current_macro_context, current_macro_error = _optional_current_macro_context(
        research_root, now
    )
    major_reference, major_reference_error = _optional_major_mover_reference(
        research_root, now
    )
    early_evidence_candidates, early_evidence_error = (
        _optional_early_evidence_candidates(research_root, now)
    )

    phase_paths = {
        "P5": research_root / "spot_v4_final_entry_policy_v1/latest.json",
        "P6": research_root / "spot_v4_unified_final_qualification_v1/latest.json",
        "P7": research_root / "spot_v4_final_target_exit_plan_v1/latest.json",
    }
    phase_maps = {}
    phase_errors = {}
    for phase, path in phase_paths.items():
        phase_maps[phase], phase_errors[phase] = phase_evidence(path, now)
    taxonomy_map, taxonomy_error = phase_evidence(
        research_root / "spot_v4_blocker_taxonomy_research_v1/latest.json",
        now,
    )
    for source in (opportunity, canonical, feed, status, refresh):
        fresh(source, now)
    fresh(discovery.get("metadata", {}), now, "captured_at_utc")
    require(opportunity.get("model") == "SPOT_V4_UNIFIED_OPPORTUNITY_V1", "DISCOVERY_OWNER_INVALID")
    require(canonical.get("active_ready_owner") == OWNER
            and feed.get("ready_owner") == OWNER
            and feed.get("authority_mode") == "CANONICAL_ACTIVE", "READY_OWNER_INVALID")
    require(feed.get("be_consumer_connected") is False
            and feed.get("live_order_change") is False, "BE_BOUNDARY_INVALID")
    require(status.get("model") == PAPER and status.get("decision_owner") == OWNER
            and status.get("execution_effect") == "PAPER_ONLY"
            and status.get("live_order_change") is False, "CONSUMER_OWNER_INVALID")
    require(status.get("status") in {"PASS", "PASS_WITH_BLOCKED_ROWS"}, "CONSUMER_UNAVAILABLE")
    require(refresh.get("source_ownership") == "BOTTRADE_SPOT_INTERNAL"
            and refresh.get("status") == "PASS"
            and refresh.get("external_market_intelligence_runtime_dependency") is False,
            "DISCOVERY_PROVENANCE_INVALID")
    require(str(discovery_path) == refresh.get("snapshot_path"), "DISCOVERY_PATH_MISMATCH")
    require(isinstance(feed.get("signals"), list)
            and isinstance(opportunity.get("opportunities"), list)
            and isinstance(canonical.get("contexts"), list)
            and isinstance(discovery.get("candidates"), list), "SOURCE_ROWS_INVALID")
    candidate_pool = discovery.get("candidate_pool")
    if candidate_pool is not None:
        require(isinstance(candidate_pool, list), "DISCOVERY_CANDIDATE_POOL_INVALID")
    activation = read(paper_root / "activation.json")
    require(status.get("activation_watermark") == activation.get("activated_at"),
            "ACTIVATION_MISMATCH")
    assignments_path = paper_root / "telegram/public_signal_ids_v1.json"
    assignments = read(assignments_path).get("assignments", {}) if assignments_path.exists() else {}
    ready_by_id = {r["signal_id"]: r for r in feed["signals"]}
    require(len(ready_by_id) == len(feed["signals"]), "DUPLICATE_READY_ID")
    signals = []
    # Persisted signals are the producer-owned full history; never legacy/static.
    for path in sorted((paper_root / "signals").glob("BSP-*.json")):
        signal = read(path)
        ready = ready_by_id.get(signal.get("signal_id"))
        require(ready is not None, "SIGNAL_NOT_IN_CANONICAL_FEED")
        signals.append(project_signal(signal, ready, activation, assignments))
    require(len(signals) == status.get("signal_count"), "CONSUMER_SNAPSHOT_IN_PROGRESS")
    require(len({s["signal_id"] for s in signals}) == len(signals), "DUPLICATE_PAPER_ID")
    economic_closed = [row for row in signals if row.get("economic_terminal") is True]
    economic_open = [
        row for row in signals
        if (
            row.get("economic_position_state") == "READY"
            or _economic_capital_active_state(row.get("economic_position_state"))
        )
    ]
    legacy_derived = [
        row for row in signals
        if row.get("economic_projection_source") == "LEGACY_DERIVED"
    ]
    require(
        len(economic_closed) + len(economic_open) == len(signals),
        "ECONOMIC_HISTORY_PROJECTION_INCOMPLETE",
    )
    performance_integrity = {
        "status": "PASS",
        "producer_signal_count": status.get("signal_count"),
        "projected_signal_count": len(signals),
        "economic_history_projected_count": len(economic_closed),
        "economic_open_or_ready_count": len(economic_open),
        "legacy_derived_count": len(legacy_derived),
        "duplicate_signal_id_count": 0,
        "unprojected_count": 0,
        "producer_projection_parity": len(signals) == status.get("signal_count"),
        "economic_partition_parity": (
            len(economic_closed) + len(economic_open) == len(signals)
        ),
    }
    signals.sort(key=lambda row: row["decision_at"], reverse=True)
    active = [s for s in signals if not s["terminal"]]
    require(len(active) == status.get("active_signal_count"), "CONSUMER_SNAPSHOT_IN_PROGRESS")

    # Keep observation lifecycle distinct from economic PAPER exposure.
    # "active_signals" remains the backward-compatible observation-active cohort.
    # Web presentation should use open_positions for capital/position ownership.
    open_positions = [
        row for row in active
        if _economic_capital_active_state(row.get("position_state"))
    ]
    ready_pending_positions = [
        row for row in active
        if str(row.get("position_state") or "").upper() == "READY"
    ]
    observation_monitoring = [
        row for row in active
        if not _economic_capital_active_state(row.get("position_state"))
    ]
    signal_opportunity_ids = {
        s.get("opportunity_id")
        for s in signals
        if s.get("opportunity_id")
    }

    # Rotation Candidates is a pre-signal presentation surface. Exclude an
    # exact opportunity once it has reached Canonical READY or has already
    # produced a Signal Dev record. This is opportunity-scoped, never a
    # permanent symbol blacklist: a genuinely new opportunity may appear later.
    contexts = {r["opportunity_id"]: r for r in canonical["contexts"]}
    lifecycle_rows, lifecycle_explain_error = _optional_paper_explainability_rows(
        paper_root,
        status.get("evaluated_at"),
        filename="fast_admission_lifecycle.json",
        expected_model=FAST_ADMISSION_LIFECYCLE_MODEL,
    )
    pending_rows, pending_explain_error = _optional_paper_explainability_rows(
        paper_root,
        status.get("evaluated_at"),
        filename="fast_ready_pending_decision.json",
        expected_model=FAST_READY_PENDING_MODEL,
    )
    signals_by_id = {
        row.get("signal_id"): row
        for row in signals
        if isinstance(row, dict) and row.get("signal_id")
    }
    canonical_ready_plans = _canonical_ready_plan_projections(
        canonical.get("contexts") or [], ready_by_id, signals_by_id
    )
    for row in early_evidence_candidates:
        row["consumer_state"] = _consumer_state_explanation(
            row,
            canonical_contexts=contexts,
            signals_by_id=signals_by_id,
            lifecycle_rows=lifecycle_rows,
            pending_rows=pending_rows,
            lifecycle_error=lifecycle_explain_error,
            pending_error=pending_explain_error,
        )

    candidates = []
    ready_rotation_excluded = 0
    by_symbol = {r["symbol"]: r for r in discovery["candidates"]}
    opps = sorted((o for o in opportunity["opportunities"] if o.get("fresh_rotation_top10")),
                  key=lambda o: o["fresh_rotation_rank"])
    for opp in opps:
        provenance = next((s for s in opp["source_provenance"] if s.get("source") == "FRESH_ROTATION"), {})
        row = deepcopy(provenance.get("payload", {}))
        # Only enrich from the exact snapshot consumed by Unified Opportunity.
        if stamp(provenance.get("observed_at")) == stamp(discovery["metadata"]["captured_at_utc"]):
            row.update(deepcopy(by_symbol.get(opp["symbol"], {})))
        context = contexts.get(opp["opportunity_id"], {})
        synced = stamp(canonical["evaluated_at"]) >= stamp(opportunity["evaluated_at"])
        already_ready = synced and str(context.get("plan_status") or "") == "CANONICAL_READY"
        already_signaled = opp["opportunity_id"] in signal_opportunity_ids
        if already_ready or already_signaled:
            ready_rotation_excluded += 1
            continue

        row.update(symbol=opp["symbol"], rotation_rank=opp["fresh_rotation_rank"],
                   opportunity_id=opp["opportunity_id"])
        explainability = blocker_explainability(
            opp["opportunity_id"],
            context if synced else {},
            phase_maps,
            phase_errors,
            taxonomy_map,
            taxonomy_error,
        )
        row["bs_dev"] = {
            "bs_dev_state": context.get("plan_status") if synced else "WAIT_SOURCE_SYNC",
            "bs_plan_state": context.get("plan_status") if synced else None,
            "failures": context.get("reason_codes", []) if synced else [],
            "root_blocker": explainability["root_blocker"],
            "blocker_chain": explainability["blocker_chain"],
            "blocker_class": explainability["blocker_class"],
            "taxonomy_source": explainability["taxonomy_source"],
            "explainability_complete": explainability["evidence_complete"],
            "missing_evidence_phases": explainability["missing_evidence_phases"],
            "research_tracking": explainability["research_tracking"],
            "research_marker": explainability["research_marker"],
            "canonical_gate_bypassed": explainability["canonical_gate_bypassed"],
        }
        _attach_resilience(row, resilience_index)
        row.update(
            presentation_scope="UNIFIED_OPPORTUNITY",
            canonical_identity_available=True,
            reserve_discovery=False,
            source_rotation_rank=opp["fresh_rotation_rank"],
        )
        candidates.append(row)

    # Refill presentation-only vacancies from the exact Fresh Rotation snapshot
    # reserve pool. Reserve rows are deliberately NOT promoted into Unified
    # Opportunity: they have no opportunity_id, no canonical identity, and no
    # decision authority. This keeps the visible Rotation Candidates surface
    # populated without fabricating BS state or bypassing canonical gates.
    source_top_count = len(discovery["candidates"])
    requested_top_n = discovery.get("metadata", {}).get("top_n")
    try:
        presentation_target = int(requested_top_n)
    except (TypeError, ValueError):
        presentation_target = source_top_count
    presentation_target = max(0, presentation_target)
    reserve_backfill_count = 0
    reserve_pool_count = 0
    if isinstance(candidate_pool, list):
        reserve_rows = [
            row
            for row in candidate_pool[source_top_count:]
            if isinstance(row, dict) and row.get("symbol")
        ]
        reserve_pool_count = len(reserve_rows)
        visible_symbols = {row.get("symbol") for row in candidates if row.get("symbol")}
        for offset, raw in enumerate(reserve_rows, start=source_top_count + 1):
            if len(candidates) >= presentation_target:
                break
            symbol = raw.get("symbol")
            if not symbol or symbol in visible_symbols:
                continue
            row = deepcopy(raw)
            row.update(
                symbol=symbol,
                rotation_rank=offset,
                source_rotation_rank=offset,
                opportunity_id=None,
                presentation_scope="FRESH_ROTATION_RESERVE",
                canonical_identity_available=False,
                reserve_discovery=True,
            )
            _attach_resilience(row, resilience_index)
            row["bs_dev"] = {
                "bs_dev_state": "RESERVE_DISCOVERY",
                "bs_plan_state": None,
                "failures": [],
                "root_blocker": None,
                "blocker_chain": [],
                "blocker_class": "INFO",
                "taxonomy_source": None,
                "explainability_complete": False,
                "missing_evidence_phases": ["UNIFIED_OPPORTUNITY"],
                "research_tracking": "RESERVE_NOT_YET_UNIFIED",
                "research_marker": None,
                "canonical_gate_bypassed": False,
            }
            candidates.append(row)
            visible_symbols.add(symbol)
            reserve_backfill_count += 1

    for index, row in enumerate(candidates, start=1):
        row["presentation_rank"] = index

    # Market mover telemetry is presentation-only and optional. Invalid
    # authority flags suppress this panel rather than affecting the canonical
    # signal/rotation surfaces.
    raw_market_movers = discovery.get("market_movers")
    market_movers = {}
    if isinstance(raw_market_movers, dict):
        safe_movers = (
            raw_market_movers.get("decision_authority") == "NONE"
            and raw_market_movers.get("execution_effect") == "NONE"
            and raw_market_movers.get("changes_admission") is False
            and raw_market_movers.get("changes_score") is False
        )
        if safe_movers:
            market_movers = deepcopy(raw_market_movers)
            _annotate_market_movers(market_movers, resilience_index)

    # Current Stage is enabled only after the signed M11 owner reports a
    # healthy current cycle. Legacy/root-owned history stays history-only.
    stage_history_rows, stage_current_enabled, stage_source_evaluated_at = (
        _current_stage_lifecycle_evidence(research_root, now)
    )
    # Only current exact-owner native evidence; do not splice S8 WATCH with
    # legacy Market Context/Generation packets or infer missing identities.
    native_watch_evidence = _current_native_watch_evidence(research_root,
                                                            opportunity, now)
    # Optional read-only original market context packet. Exact snapshot, closed
    # bars and Opportunity identity are validated in the comparator; no symbol
    # join or missing Generation inference. Failure simply leaves RS absent.
    try:
        p2a_market_state = read(research_root / "spot_v4_unified_market_context_v1/latest.json")
    except Unavailable:
        p2a_market_state = {}
    # Existing M10/M14/M19 packets are read-only current lifecycle evidence.
    # Each remains fail-closed when stale or unavailable.
    try:
        p2a_structure_state = read(
            research_root / "spot_v4_unified_invalidation_research_v1/latest.json"
        )
        fresh(p2a_structure_state, now)
    except Unavailable:
        p2a_structure_state = {}
    try:
        p2a_generation_state = read(
            research_root / "spot_v4_unified_generation_requalification_v1/latest.json"
        )
        fresh(p2a_generation_state, now)
    except Unavailable:
        p2a_generation_state = {}
    # Existing P6/M19 research packet: optional observation only, never a writer.
    try:
        p2a_final_state = read(
            research_root / "spot_v4_unified_final_qualification_v1/latest.json"
        )
        fresh(p2a_final_state, now)
    except Unavailable:
        p2a_final_state = {}
    # P7 is an existing native research packet; optional read-only source.
    try:
        p2a_target_state = read(phase_paths["P7"])
    except Unavailable:
        p2a_target_state = {}
    candidate_reconciliation = build_candidate_reconciliation(
        unified_opportunities=opportunity.get("opportunities") or [],
        canonical_contexts=canonical.get("contexts") or [],
        ready_pending_positions=ready_pending_positions,
        early_evidence_candidates=early_evidence_candidates,
        signal_history=signals,
        market_movers=market_movers,
        evaluated_at=status.get("evaluated_at") or now.isoformat(),
        enable_primary4=True,
        stage_history=stage_history_rows,
        stage_current_enabled=stage_current_enabled,
        stage_source_evaluated_at=stage_source_evaluated_at,
        native_watch_data=native_watch_evidence,
        market_context_state=p2a_market_state,
        structure_state=p2a_structure_state,
        generation_state=p2a_generation_state,
        opportunity_source_state=opportunity,
        market_context_as_of=now.isoformat(),
        final_qualification_state=p2a_final_state,
        target_exit_state=p2a_target_state,
    )

    market_reference = major_reference or resilience_reference or {}
    if isinstance(market_reference, dict) and resilience_reference:
        # Preserve richer absolute reference from Major-Mover context while
        # carrying BTC/USDT.D return context from Unified Market Context.
        market_reference.setdefault("btc_context", deepcopy(resilience_reference.get("btc") or {}))
        market_reference.setdefault("usdt_d_context", deepcopy(resilience_reference.get("usdt_d") or {}))

    lifecycle_error_count = int(status.get("lifecycle_error_count") or 0)
    blocked_signal_count = int(status.get("rejected_count") or 0)
    # Admission-gate rejects are an expected filtering outcome, not a UI
    # health failure. Only actual lifecycle processing errors make the
    # presentation DEGRADED.
    degraded = lifecycle_error_count > 0
    return {
        "metadata": deepcopy(discovery["metadata"]),
        "market_movers": market_movers,
        "market_reference": market_reference,
        "current_macro_context": current_macro_context,
        "candidate_reconciliation": candidate_reconciliation,
        "market_pressure": {
            "model": "SPOT_V4_MARKET_PRESSURE_RESILIENCE_V2",
            "source_error": resilience_error,
            "major_reference_error": major_reference_error,
            "current_macro_context_error": current_macro_error,
            "indexed_symbols": len(resilience_index),
            "ranking_hint_only": True,
            "hard_gate": False,
            "decision_authority": "NONE",
        },
        "candidates": candidates, "rotation_candidates": candidates,
        "early_evidence_candidates": early_evidence_candidates,
        "active_signals": active,
        "observation_active_signals": active,
        "open_positions": open_positions,
        "ready_pending_positions": ready_pending_positions,
        "canonical_ready_plans": canonical_ready_plans,
        "observation_monitoring": observation_monitoring,
        "signal_history": signals,
        "performance_integrity": performance_integrity,
        "unified_counts": deepcopy(opportunity.get("counts", {})),
        "canonical_ready_count": len(feed["signals"]),
        "activation_watermark": activation["activated_at"],
        "baseline_signal_count": activation.get("baseline_signal_count"),
        "ui": {
            "model": "SPOT_V4_CANONICAL_PRESENTATION_V1",
            "rotation_ready_excluded_count": ready_rotation_excluded,
            "rotation_candidate_count": len(candidates),
            "early_evidence_candidate_count": len(early_evidence_candidates),
            "early_evidence_source_error": early_evidence_error,
            "early_evidence_attention_only": True,
            "early_evidence_consumer_state_model": CONSUMER_STATE_MODEL,
            "early_evidence_consumer_lifecycle_error": lifecycle_explain_error,
            "early_evidence_consumer_pending_error": pending_explain_error,
            "rotation_target_count": presentation_target,
            "rotation_reserve_pool_count": reserve_pool_count,
            "rotation_reserve_backfill_count": reserve_backfill_count,
            "open_position_count": len(open_positions),
            "open_position_scope": "ECONOMIC_CAPITAL_ACTIVE_OPEN_PARTIAL_RUNNER",
            "ready_pending_position_count": len(ready_pending_positions),
            "observation_active_count": len(active),
            "observation_monitoring_count": len(observation_monitoring),
            "blocked_signal_count": blocked_signal_count,
            "lifecycle_error_count": lifecycle_error_count,
            "paper_status": status.get("status"),
            "market_mover_model": market_movers.get("model"),
            "market_mover_multi_window_complete": market_movers.get("multi_window_complete"),
            "status": "DEGRADED" if degraded else "FRESH",
            "served_at_utc": now.isoformat(),
            "source_evaluated_at": status["evaluated_at"],
            "message": (
                f"Lifecycle error terdeteksi ({lifecycle_error_count}); periksa waktu pengamatan setiap sinyal."
                if degraded
                else (
                    (
                        f"Sumber canonical sehat. {blocked_signal_count} kandidat ditahan admission gate "
                        f"(bukan lifecycle error); Rotation {len(candidates)}/{presentation_target}, "
                        f"reserve discovery {reserve_backfill_count}."
                    )
                    if blocked_signal_count
                    else (
                        f"Sumber canonical aktif. Rotation terisi {len(candidates)}/{presentation_target}; "
                        f"reserve discovery {reserve_backfill_count}. Kandidat discovery bukan instruksi entry."
                    )
                )
            ),
            "decision_authority": "NONE", "execution_effect": "NONE",
            "be_connected": False, "legacy_fallback": False,
        },
    }
