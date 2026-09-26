from __future__ import annotations

from collections import Counter, defaultdict
from copy import deepcopy
from datetime import datetime, timezone
from statistics import median
from typing import Any, Iterable, Mapping

MODEL = "SPOT_V4_UNIFIED_ATTENTION_SONAR_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"
DECISION_AUTHORITY = "NONE"

TRIGGER_WEIGHTS: dict[str, int] = {
    "SOURCE_OVERLAP": 4,
    "OPPORTUNITY_REAPPEARED": 4,
    "PURE_BS_RANK_STRENGTHENING": 3,
    "FRESH_ROTATION_RANK_STRENGTHENING": 4,
    "GAINER_RANK_ACCEL_1H": 12,
    "GAINER_RANK_ACCEL_4H": 6,
    "EARLY_RANK_ACCELERATION": 18,
    "VOLUME_ACCELERATION": 10,
    "TAKER_BUY_DOMINANT": 8,
    "RS_1H_STRONG": 10,
    "BREAKOUT_VOLUME_GTE_3X": 8,
    "BREAKOUT_HOLD": 8,
    "EARLY_HYPER_WATCH": 12,
    "HYPER_ARMED": 20,
    "WINDOW_ALIGNED_UP": 5,
}

LEGACY_MONITORING_STATES = {
    "V4_WATCH",
    "V4_ARMED",
}
LEGACY_PROGRESS_STATES = {
    "V4_SHADOW_READY",
    "V4_POSITION_ACTIVE_SHADOW",
}


def _as_mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _as_float(value: Any) -> float | None:
    try:
        if value in (None, ""):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _as_int(value: Any) -> int | None:
    try:
        if value in (None, ""):
            return None
        return int(value)
    except (TypeError, ValueError):
        return None


def _now_iso(now: datetime | None = None) -> str:
    stamp = now or datetime.now(timezone.utc)
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    return stamp.astimezone(timezone.utc).isoformat()


def _fresh_source(row: Mapping[str, Any]) -> Mapping[str, Any]:
    for source in row.get("source_provenance") or []:
        source_map = _as_mapping(source)
        if source_map.get("source") == "FRESH_ROTATION":
            return source_map
    return {}


def _fresh_payload(row: Mapping[str, Any]) -> Mapping[str, Any]:
    return _as_mapping(_fresh_source(row).get("payload"))


def _early_evidence(payload: Mapping[str, Any]) -> Mapping[str, Any]:
    return _as_mapping(payload.get("early_spot_expansion_evidence"))


def extract_evidence(row: Mapping[str, Any]) -> dict[str, Any]:
    payload = _fresh_payload(row)
    early = _early_evidence(payload)
    reasons = {str(x) for x in (payload.get("reasons") or [])}

    rank_1h = _as_int(payload.get("gainer_rank_1h"))
    delta_1h = _as_int(payload.get("gainer_rank_delta_1h"))
    delta_4h = _as_int(payload.get("gainer_rank_delta_4h"))
    change_1h = _as_float(payload.get("change_1h_pct"))
    change_4h = _as_float(payload.get("change_4h_pct"))
    change_24h = _as_float(payload.get("change_24h_pct"))
    state_1h = str(payload.get("gainer_state_1h") or "")
    window_alignment = str(payload.get("window_alignment") or "")
    early_state = str(
        row.get("early_spot_expansion_state")
        or payload.get("early_spot_expansion_state")
        or ""
    )

    rs_1h = _as_float(early.get("rs_1h_vs_btc_pct"))
    breakout_volume_ratio = _as_float(early.get("breakout_volume_ratio"))
    post_breakout_volume_ratio = _as_float(early.get("post_breakout_volume_ratio"))
    hold_candles = _as_int(early.get("hold_candles_15m"))

    flags: list[str] = []

    def add(condition: bool, name: str) -> None:
        if condition:
            flags.append(name)

    add(int(row.get("source_count") or 0) >= 2 or row.get("source_class") == "BOTH", "SOURCE_OVERLAP")
    add(row.get("identity_event") == "OPPORTUNITY_REAPPEARED", "OPPORTUNITY_REAPPEARED")
    add((_as_int(row.get("pure_bs_rank_delta")) or 0) > 0, "PURE_BS_RANK_STRENGTHENING")
    add((_as_int(row.get("fresh_rotation_rank_delta")) or 0) > 0, "FRESH_ROTATION_RANK_STRENGTHENING")
    add(
        rank_1h is not None
        and rank_1h <= 20
        and state_1h in {"NEW_GAINER", "GAINER_ACCELERATING"}
        and (change_1h or 0.0) > 0.0,
        "EARLY_RANK_ACCELERATION",
    )
    add(
        delta_1h is not None
        and delta_1h >= 10
        and (change_1h or 0.0) > 0.0,
        "GAINER_RANK_ACCEL_1H",
    )
    add(
        delta_4h is not None
        and delta_4h >= 10
        and (change_4h or 0.0) > 0.0,
        "GAINER_RANK_ACCEL_4H",
    )
    add("VOLUME_ACCELERATION" in reasons, "VOLUME_ACCELERATION")
    add("TAKER_BUY_DOMINANT" in reasons, "TAKER_BUY_DOMINANT")
    add(
        "RS_1H_VS_BTC_STRONG" in reasons
        or (rs_1h is not None and rs_1h >= 1.5),
        "RS_1H_STRONG",
    )
    add(
        breakout_volume_ratio is not None and breakout_volume_ratio >= 3.0,
        "BREAKOUT_VOLUME_GTE_3X",
    )
    add(
        hold_candles is not None
        and hold_candles >= 2
        and (post_breakout_volume_ratio is None or post_breakout_volume_ratio >= 2.0),
        "BREAKOUT_HOLD",
    )
    add(early_state == "EARLY_HYPER_WATCH", "EARLY_HYPER_WATCH")
    add(early_state == "HYPER_ARMED", "HYPER_ARMED")
    add(window_alignment.startswith("UP_"), "WINDOW_ALIGNED_UP")

    flags = sorted(set(flags))
    score = min(100, sum(TRIGGER_WEIGHTS.get(flag, 0) for flag in flags))
    if score >= 70:
        state = "IGNITION"
    elif score >= 50:
        state = "ARMED"
    elif score >= 30:
        state = "BUILDING"
    elif score >= 15:
        state = "WATCH"
    else:
        state = "NORMAL"

    extension_flag = None
    if change_24h is not None and change_24h >= 20.0:
        extension_flag = "HIGH_24H_EXTENSION"
    elif change_24h is not None and change_24h >= 10.0:
        extension_flag = "EXTENDED_24H"

    return {
        "evidence_flags": flags,
        "attention_score": score,
        "sonar_state": state,
        "extension_flag": extension_flag,
        "features": {
            "change_1h_pct": change_1h,
            "change_4h_pct": change_4h,
            "change_24h_pct": change_24h,
            "gainer_rank_1h": rank_1h,
            "gainer_rank_delta_1h": delta_1h,
            "gainer_rank_delta_4h": delta_4h,
            "gainer_state_1h": state_1h or None,
            "window_alignment": window_alignment or None,
            "breakout_volume_ratio": breakout_volume_ratio,
            "post_breakout_volume_ratio": post_breakout_volume_ratio,
            "hold_candles_15m": hold_candles,
            "rs_1h_vs_btc_pct": rs_1h,
        },
    }


def new_state(*, activated_at: str) -> dict[str, Any]:
    return {
        "model": f"{MODEL}_STATE",
        "schema_version": SCHEMA_VERSION,
        "activated_at": activated_at,
        "retroactive_trigger_counting": False,
        "episodes": {},
    }


def build_snapshot(
    unified_payload: Mapping[str, Any],
    *,
    prior_state: Mapping[str, Any] | None = None,
    now: datetime | None = None,
) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    observed_at = _now_iso(now)
    first_activation = not prior_state
    state = deepcopy(dict(prior_state or new_state(activated_at=observed_at)))
    episodes = state.setdefault("episodes", {})
    rows: list[dict[str, Any]] = []
    trigger_events: list[dict[str, Any]] = []
    current_ids: set[str] = set()

    for row_raw in unified_payload.get("opportunities") or []:
        row = _as_mapping(row_raw)
        opportunity_id = str(row.get("opportunity_id") or "")
        symbol = str(row.get("symbol") or "")
        if not opportunity_id or not symbol:
            continue
        current_ids.add(opportunity_id)

        evidence = extract_evidence(row)
        current_flags = set(evidence["evidence_flags"])
        memory = episodes.get(opportunity_id)
        is_new_memory = not isinstance(memory, Mapping)
        if is_new_memory:
            memory = {
                "opportunity_id": opportunity_id,
                "symbol": symbol,
                "first_observed_at": observed_at,
                "last_observed_at": observed_at,
                "appearance_cycles": 0,
                "reappearance_count": 0,
                "attention_trigger_count": 0,
                "active_evidence": [],
                "baseline_evidence": sorted(current_flags),
                "active_last_cycle": False,
            }
            episodes[opportunity_id] = memory

        prior_flags = set(memory.get("active_evidence") or [])
        was_active = bool(memory.get("active_last_cycle"))
        memory["appearance_cycles"] = int(memory.get("appearance_cycles") or 0) + 1
        memory["last_observed_at"] = observed_at

        if was_active is False and int(memory["appearance_cycles"]) > 1:
            memory["reappearance_count"] = int(memory.get("reappearance_count") or 0) + 1

        # The activation cycle freezes already-present evidence as baseline.
        # Later cycles count only false->true evidence transitions.
        should_count = not first_activation and not is_new_memory
        new_flags = sorted(current_flags - prior_flags) if should_count else []
        for flag in new_flags:
            memory["attention_trigger_count"] = int(memory.get("attention_trigger_count") or 0) + 1
            event = {
                "model": f"{MODEL}_TRIGGER_EVENT",
                "schema_version": SCHEMA_VERSION,
                "observed_at": observed_at,
                "opportunity_id": opportunity_id,
                "symbol": symbol,
                "trigger_key": flag,
                "trigger_sequence": memory["attention_trigger_count"],
                "attention_score": evidence["attention_score"],
                "sonar_state": evidence["sonar_state"],
                "decision_authority": DECISION_AUTHORITY,
                "execution_effect": EXECUTION_EFFECT,
            }
            trigger_events.append(event)

        memory["active_evidence"] = sorted(current_flags)
        memory["active_last_cycle"] = True
        memory["last_attention_score"] = evidence["attention_score"]
        memory["last_sonar_state"] = evidence["sonar_state"]

        rows.append({
            "opportunity_id": opportunity_id,
            "symbol": symbol,
            "episode_index": row.get("episode_index"),
            "source_class": row.get("source_class"),
            "sources": list(row.get("sources") or []),
            "identity_event": row.get("identity_event"),
            "first_seen_at": row.get("first_seen_at"),
            "last_seen_at": row.get("last_seen_at"),
            "appearance_cycles": memory["appearance_cycles"],
            "reappearance_count": memory["reappearance_count"],
            "attention_trigger_count": memory["attention_trigger_count"],
            "attention_trigger_label": f"x{1 + int(memory['attention_trigger_count'])}",
            "new_trigger_keys": new_flags,
            **evidence,
            "decision_authority": DECISION_AUTHORITY,
            "execution_effect": EXECUTION_EFFECT,
            "changes_admission": False,
            "changes_score": False,
            "ready_mutation": False,
            "paper_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        })

    for opportunity_id, memory in list(episodes.items()):
        if opportunity_id not in current_ids:
            memory["active_last_cycle"] = False
            memory["active_evidence"] = []

    rows.sort(key=lambda item: (-int(item["attention_score"]), item["symbol"]))
    state["last_evaluated_at"] = observed_at
    state["episodes"] = episodes

    counts = Counter(row["sonar_state"] for row in rows)
    snapshot = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": observed_at,
        "activation_watermark": state.get("activated_at"),
        "retroactive_trigger_counting": False,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "source_model": unified_payload.get("model"),
        "source_evaluated_at": unified_payload.get("evaluated_at"),
        "rows": rows,
        "counts": {
            "total": len(rows),
            "normal": counts.get("NORMAL", 0),
            "watch": counts.get("WATCH", 0),
            "building": counts.get("BUILDING", 0),
            "armed": counts.get("ARMED", 0),
            "ignition": counts.get("IGNITION", 0),
            "new_trigger_events": len(trigger_events),
        },
        "policy": {
            "score_profile": "RESEARCH_V0",
            "score_cap": 100,
            "weights": TRIGGER_WEIGHTS,
            "trigger_semantics": "FALSE_TO_TRUE_EVIDENCE_TRANSITION_ONLY",
            "refresh_increments_trigger": False,
            "initial_evidence_is_baseline": True,
            "automatic_promotion": False,
        },
    }
    return snapshot, state, trigger_events


def summarize_legacy_monitoring(events: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    by_symbol: dict[str, Counter[str]] = defaultdict(Counter)
    total = Counter()
    for event_raw in events:
        event = _as_mapping(event_raw)
        if event.get("event") != "V4_STAGE_CHANGE":
            continue
        state = str(event.get("state") or "")
        symbol = str(event.get("symbol") or "")
        if not symbol or state not in LEGACY_MONITORING_STATES | LEGACY_PROGRESS_STATES:
            continue
        total[state] += 1
        by_symbol[symbol][state] += 1

    rows = []
    for symbol, counts in by_symbol.items():
        monitoring = counts["V4_WATCH"] + counts["V4_ARMED"]
        if monitoring <= 0:
            continue
        rows.append({
            "symbol": symbol,
            "monitoring_events": monitoring,
            "watch_events": counts["V4_WATCH"],
            "armed_events": counts["V4_ARMED"],
            "ready_events": counts["V4_SHADOW_READY"],
            "position_events": counts["V4_POSITION_ACTIVE_SHADOW"],
        })
    rows.sort(key=lambda row: (-row["monitoring_events"], row["symbol"]))
    return {
        "source_class": "LEGACY_EVIDENCE_ONLY",
        "current_architecture_authority": "NONE",
        "event_counts": dict(total),
        "symbol_count": len(rows),
        "top_recurrence": rows[:100],
        "limitation": "LEGACY_STAGE_EVENTS_DO_NOT_CONTAIN_FORWARD_10PCT_20PCT_MAGNITUDE_FIELDS",
    }


def summarize_mover_registrations(payload: Mapping[str, Any]) -> dict[str, Any]:
    registrations = _as_mapping(payload.get("registrations"))
    by_tag: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for registration_raw in registrations.values():
        registration = _as_mapping(registration_raw)
        for tag in registration.get("category_tags") or []:
            by_tag[str(tag)].append(registration)

    summary: dict[str, Any] = {}
    for tag, rows in sorted(by_tag.items()):
        decisive = []
        tp1 = 0
        invalid = 0
        mfe: list[float] = []
        mae: list[float] = []
        tt: list[float] = []
        for row in rows:
            outcome = _as_mapping(row.get("outcome"))
            if outcome.get("decisive"):
                decisive.append(row)
            outcome_name = str(outcome.get("outcome") or "")
            if outcome_name == "TP1_FIRST":
                tp1 += 1
            if outcome_name == "INVALID_FIRST":
                invalid += 1
            for source, target in (
                (outcome.get("mfe_pct"), mfe),
                (outcome.get("mae_pct"), mae),
                (outcome.get("time_to_tp1_min"), tt),
            ):
                value = _as_float(source)
                if value is not None:
                    target.append(value)
        summary[tag] = {
            "sample_count": len(rows),
            "decisive_count": len(decisive),
            "tp1_first": tp1,
            "invalid_first": invalid,
            "tp1_rate_decisive_pct": (
                round(100.0 * tp1 / len(decisive), 4) if decisive else None
            ),
            "median_mfe_pct": median(mfe) if mfe else None,
            "median_mae_pct": median(mae) if mae else None,
            "median_time_to_tp1_min": median(tt) if tt else None,
        }
    return {
        "source_model": payload.get("model"),
        "category_summary": summary,
        "selection_uses_outcome": False,
        "automatic_promotion": False,
    }
