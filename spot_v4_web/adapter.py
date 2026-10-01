"""Read persisted producer outputs only. No market fetch, admission or lifecycle."""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

OWNER = "SPOT_V4_CANONICAL_BS_PLAN_READY_V1"
PAPER = "SPOT_V4_CANONICAL_SIGNAL_DEV_PAPER_V1"
TERMINAL = {"INVALID", "TARGETS_REACHED", "CLOSED", "WINDOW_COMPLETE"}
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


def digest(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":"), default=str).encode()
    return hashlib.sha256(raw).hexdigest()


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
        "position_state", "position_closed_at",
        "pre_tp1_failure_exit_reason", "pre_tp1_failure_exit_mode",
        "duplicate_owner_reconciliation_reason",
    )}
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


def snapshot(research_root: Path, discovery_path: Path, *, now=None):
    now = now or datetime.now(timezone.utc)
    ready_root = research_root / "spot_v4_canonical_bs_plan_ready_v1"
    paper_root = research_root / "spot_v4_signal_dev_paper_v1"
    opportunity = read(research_root / "spot_v4_unified_opportunity_v1/latest.json")
    canonical = read(ready_root / "latest.json")
    feed = read(ready_root / "ready_feed.json")
    status = read(paper_root / "latest_status.json")
    refresh = read(research_root / "spot_v4_bs_fresh_rotation_refresh_v1/latest_summary.json")
    discovery = read(discovery_path)

    resilience_index, resilience_reference, resilience_error = _optional_resilience_context(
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
    signals.sort(key=lambda row: row["decision_at"], reverse=True)
    active = [s for s in signals if not s["terminal"]]
    require(len(active) == status.get("active_signal_count"), "CONSUMER_SNAPSHOT_IN_PROGRESS")

    # Keep observation lifecycle distinct from economic PAPER exposure.
    # "active_signals" remains the backward-compatible observation-active cohort.
    # Web presentation should use open_positions for capital/position ownership.
    open_positions = [
        row for row in active
        if str(row.get("position_state") or "").upper() == "OPEN"
    ]
    ready_pending_positions = [
        row for row in active
        if str(row.get("position_state") or "").upper() == "READY"
    ]
    observation_monitoring = [
        row for row in active
        if str(row.get("position_state") or "").upper() != "OPEN"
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
        "market_pressure": {
            "model": "SPOT_V4_MARKET_PRESSURE_RESILIENCE_V2",
            "source_error": resilience_error,
            "major_reference_error": major_reference_error,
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
        "observation_monitoring": observation_monitoring,
        "signal_history": signals,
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
            "rotation_target_count": presentation_target,
            "rotation_reserve_pool_count": reserve_pool_count,
            "rotation_reserve_backfill_count": reserve_backfill_count,
            "open_position_count": len(open_positions),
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
