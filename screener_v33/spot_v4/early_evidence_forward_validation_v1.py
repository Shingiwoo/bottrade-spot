from __future__ import annotations

"""Forward-only validation for the Spot V4 Early Evidence bridge.

This observer is intentionally research-only. It freezes a cohort after an
immutable activation watermark and tracks only information observed on or after
that watermark. Historical Early Evidence episodes are never backfilled as
forward evidence.

No threshold in this module is trading authority. The validator cannot mutate
BS, READY, PAPER, Telegram, BE, or LIVE execution.
"""

from copy import deepcopy
from datetime import UTC, datetime
from statistics import mean
from typing import Any, Mapping

MODEL = "SPOT_V4_EARLY_EVIDENCE_FORWARD_VALIDATION_V1"
SCHEMA_VERSION = "1.0.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"

PLUS4_2H_MINUTES = 120.0
PLUS4_6H_MINUTES = 360.0
PLUS8_6H_MINUTES = 360.0
MIN_REVIEW_RESOLVED_6H = 30

NEAR_ENTRY_STATES = {
    "WAIT_RETEST",
    "WAIT_PULLBACK",
    "WAIT_RECLAIM",
    "WAIT_ACCEPTANCE",
    "WAIT_CONFIRMATION",
    "WAIT_TRIGGER",
    "WAIT_FINAL_TRIGGER",
}

ANTI_CHASE_CODES = {
    "WAIT_ANTI_CHASE",
    "ANTI_CHASE",
    "ANTI_CHASE_BLOCK",
    "ENTRY_CHASE_BLOCKED",
}


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _float(value: Any) -> float | None:
    try:
        if value in (None, ""):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _parse(value: Any) -> datetime | None:
    if not value:
        return None
    if isinstance(value, datetime):
        stamp = value
    else:
        try:
            stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except (TypeError, ValueError):
            return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC)


def _iso(value: datetime | None = None) -> str:
    stamp = value or datetime.now(UTC)
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _pct(num: int, den: int) -> float | None:
    return round(100.0 * num / den, 6) if den else None


def _avg(values: list[float]) -> float | None:
    return round(mean(values), 3) if values else None


def _external_event_index(external_state: Mapping[str, Any] | None) -> dict[str, Mapping[str, Any]]:
    result: dict[str, Mapping[str, Any]] = {}
    for row in _map(external_state).get("events") or []:
        if not isinstance(row, Mapping):
            continue
        event_id = str(row.get("event_id") or "")
        if event_id:
            result[event_id] = row
    return result


def _micro_price_index(micro_snapshot: Mapping[str, Any] | None) -> dict[str, float]:
    result: dict[str, float] = {}
    for row in _map(micro_snapshot).get("rows") or []:
        if not isinstance(row, Mapping):
            continue
        symbol = str(row.get("symbol") or "").upper()
        price = _float(row.get("price"))
        if symbol and price is not None and price > 0:
            result[symbol] = price
    return result


def _bridge_episode_index(bridge_snapshot: Mapping[str, Any] | None) -> dict[str, Mapping[str, Any]]:
    result: dict[str, Mapping[str, Any]] = {}
    for row in _map(bridge_snapshot).get("episodes") or []:
        if not isinstance(row, Mapping):
            continue
        episode_id = str(row.get("episode_id") or "")
        if episode_id:
            result[episode_id] = row
    return result


def _anchor_event(
    episode: Mapping[str, Any],
    external_index: Mapping[str, Mapping[str, Any]],
) -> Mapping[str, Any]:
    identity = _map(episode.get("episode_identity"))
    anchor_id = str(identity.get("anchor_source_event_id") or "")
    if anchor_id and anchor_id in external_index:
        return external_index[anchor_id]
    for event_id in episode.get("external_event_ids") or []:
        row = external_index.get(str(event_id))
        if row:
            return row
    return {}


def _register_episode(
    episode: Mapping[str, Any],
    *,
    external_index: Mapping[str, Mapping[str, Any]],
    activation: datetime,
    observed_at: datetime,
) -> dict[str, Any] | None:
    episode_id = str(episode.get("episode_id") or "")
    symbol = str(episode.get("symbol") or "").upper()
    external_first = _parse(episode.get("external_first_seen_at"))
    if not episode_id or not symbol or external_first is None:
        return None
    if external_first < activation:
        return None

    anchor = _anchor_event(episode, external_index)
    anchor_price = _float(anchor.get("price"))
    anchor_observed_at = _parse(anchor.get("observed_at"))
    if anchor_observed_at is not None and anchor_observed_at < activation:
        return None

    runtime_first = _parse(episode.get("external_runtime_first_ingested_at"))
    bridge_first = _parse(episode.get("bridge_first_seen_at"))
    internal_first = _parse(episode.get("internal_bridge_first_seen_at"))

    persistence = _map(episode.get("external_persistence"))
    current_status = str(episode.get("current_bs_status") or "")
    current_blockers = [str(x) for x in episode.get("current_blockers") or [] if x]
    if episode.get("current_blocker"):
        current_blockers.append(str(episode.get("current_blocker")))

    row = {
        "episode_id": episode_id,
        "symbol": symbol,
        "activation_watermark": _iso(activation),
        "registered_at": _iso(observed_at),
        "external_first_seen_at": _iso(external_first),
        "external_runtime_first_ingested_at": _iso(runtime_first) if runtime_first else None,
        "bridge_first_seen_at": _iso(bridge_first) if bridge_first else _iso(observed_at),
        "anchor_event_id": anchor.get("event_id"),
        "anchor_price": anchor_price if anchor_price and anchor_price > 0 else None,
        "anchor_price_status": "EXACT_SOURCE_EVENT" if anchor_price and anchor_price > 0 else "UNAVAILABLE",
        "freshness_state_at_registration": episode.get("freshness_state"),
        "stale_attention_at_registration": str(episode.get("freshness_state") or "").upper() != "FRESH",
        "external_event_count_at_registration": int(episode.get("external_event_count") or 0),
        "external_persistent_at_registration": bool(persistence.get("persistent")),
        "external_multi_hit_at_registration": bool(persistence.get("multi_hit")),
        "current_bs_present_at_registration": episode.get("current_bs_present"),
        "current_bs_status_at_registration": current_status or None,
        "current_opportunity_id_at_registration": episode.get("current_opportunity_id"),
        "current_generation_id_at_registration": episode.get("current_generation_id"),
        "internal_first_seen_forward_at": _iso(internal_first) if internal_first else None,
        "bs_first_seen_forward_at": (
            _iso(observed_at) if episode.get("current_bs_present") is True else None
        ),
        "near_first_seen_forward_at": (
            _iso(observed_at) if current_status in NEAR_ENTRY_STATES else None
        ),
        "ready_first_seen_forward_at": (
            _iso(observed_at) if episode.get("current_ready") is True else None
        ),
        "extended_first_seen_forward_at": (
            _iso(observed_at)
            if str(_map(episode.get("internal_current_state")).get("activity_state") or "").upper()
            == "EXTENDED"
            else None
        ),
        "anti_chase_block_first_seen_forward_at": (
            _iso(observed_at)
            if current_status in ANTI_CHASE_CODES
            or bool(ANTI_CHASE_CODES & set(current_blockers))
            else None
        ),
        "external_vs_internal_lead_ms": None,
        "board_surface_latency_ms": (
            round((bridge_first - runtime_first).total_seconds() * 1000.0, 3)
            if bridge_first and runtime_first and bridge_first >= runtime_first
            else None
        ),
        "price_observation_count": 0,
        "last_price": None,
        "last_observed_at": None,
        "current_return_pct": None,
        "max_return_pct": None,
        "min_return_pct": None,
        "first_plus4_at": None,
        "first_plus8_at": None,
        "detected_then_plus4_2h": False,
        "detected_then_plus4_6h": False,
        "detected_then_plus8_6h": False,
        "resolved_2h": False,
        "resolved_6h": False,
        "false_attention_6h": None,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
    }
    _update_lead_lag(row)
    return row


def _update_lead_lag(row: dict[str, Any]) -> None:
    external = _parse(row.get("external_first_seen_at"))
    internal = _parse(row.get("internal_first_seen_forward_at"))
    if external is None or internal is None:
        return
    row["external_vs_internal_lead_ms"] = round(
        (internal - external).total_seconds() * 1000.0,
        3,
    )


def _update_progression(
    row: dict[str, Any],
    episode: Mapping[str, Any] | None,
    observed_at: datetime,
) -> None:
    if not isinstance(episode, Mapping):
        return

    if not row.get("internal_first_seen_forward_at"):
        internal = _parse(episode.get("internal_bridge_first_seen_at"))
        if internal is not None:
            row["internal_first_seen_forward_at"] = _iso(internal)
        elif episode.get("internal_detected_now") is True:
            row["internal_first_seen_forward_at"] = _iso(observed_at)
    _update_lead_lag(row)

    if episode.get("current_bs_present") is True and not row.get("bs_first_seen_forward_at"):
        row["bs_first_seen_forward_at"] = _iso(observed_at)

    status = str(episode.get("current_bs_status") or "")
    if status in NEAR_ENTRY_STATES and not row.get("near_first_seen_forward_at"):
        row["near_first_seen_forward_at"] = _iso(observed_at)

    if episode.get("current_ready") is True and not row.get("ready_first_seen_forward_at"):
        row["ready_first_seen_forward_at"] = _iso(observed_at)

    activity = str(_map(episode.get("internal_current_state")).get("activity_state") or "").upper()
    if activity == "EXTENDED" and not row.get("extended_first_seen_forward_at"):
        row["extended_first_seen_forward_at"] = _iso(observed_at)

    blockers = {str(x) for x in episode.get("current_blockers") or [] if x}
    if episode.get("current_blocker"):
        blockers.add(str(episode.get("current_blocker")))
    if (
        status in ANTI_CHASE_CODES or bool(ANTI_CHASE_CODES & blockers)
    ) and not row.get("anti_chase_block_first_seen_forward_at"):
        row["anti_chase_block_first_seen_forward_at"] = _iso(observed_at)


def _update_price(row: dict[str, Any], price: float | None, observed_at: datetime) -> list[str]:
    events: list[str] = []
    external = _parse(row.get("external_first_seen_at"))
    if external is None:
        return events
    age_min = max(0.0, (observed_at - external).total_seconds() / 60.0)
    row["age_min"] = round(age_min, 4)

    anchor = _float(row.get("anchor_price"))
    if price is not None and price > 0 and anchor is not None and anchor > 0:
        ret = (price / anchor - 1.0) * 100.0
        row["price_observation_count"] = int(row.get("price_observation_count") or 0) + 1
        row["last_price"] = price
        row["last_observed_at"] = _iso(observed_at)
        row["current_return_pct"] = round(ret, 6)
        prev_max = _float(row.get("max_return_pct"))
        prev_min = _float(row.get("min_return_pct"))
        row["max_return_pct"] = round(ret if prev_max is None else max(prev_max, ret), 6)
        row["min_return_pct"] = round(ret if prev_min is None else min(prev_min, ret), 6)

        if ret >= 4.0 and not row.get("first_plus4_at"):
            row["first_plus4_at"] = _iso(observed_at)
            row["time_to_plus4_min"] = round(age_min, 4)
            if age_min <= PLUS4_2H_MINUTES:
                row["detected_then_plus4_2h"] = True
            if age_min <= PLUS4_6H_MINUTES:
                row["detected_then_plus4_6h"] = True
        if ret >= 8.0 and not row.get("first_plus8_at"):
            row["first_plus8_at"] = _iso(observed_at)
            row["time_to_plus8_min"] = round(age_min, 4)
            if age_min <= PLUS8_6H_MINUTES:
                row["detected_then_plus8_6h"] = True

    if (
        age_min >= PLUS4_2H_MINUTES
        and not row.get("resolved_2h")
        and int(row.get("price_observation_count") or 0) > 0
    ):
        row["resolved_2h"] = True
        row["resolved_2h_at"] = _iso(observed_at)
        events.append("FORWARD_EPISODE_RESOLVED_2H")

    if (
        age_min >= PLUS4_6H_MINUTES
        and not row.get("resolved_6h")
        and int(row.get("price_observation_count") or 0) > 0
    ):
        row["resolved_6h"] = True
        row["resolved_6h_at"] = _iso(observed_at)
        row["false_attention_6h"] = not bool(row.get("detected_then_plus4_6h"))
        events.append("FORWARD_EPISODE_RESOLVED_6H")

    return events


def _summary(rows: list[Mapping[str, Any]], activation: datetime) -> dict[str, Any]:
    resolved_2h = [row for row in rows if row.get("resolved_2h") is True]
    resolved_6h = [row for row in rows if row.get("resolved_6h") is True]
    matched = [row for row in rows if row.get("internal_first_seen_forward_at")]
    signed_leads = [
        float(row["external_vs_internal_lead_ms"])
        for row in matched
        if row.get("external_vs_internal_lead_ms") is not None
    ]
    external_leads = [x for x in signed_leads if x > 0]
    internal_leads = [-x for x in signed_leads if x < 0]
    surface_latencies = [
        float(row["board_surface_latency_ms"])
        for row in rows
        if row.get("board_surface_latency_ms") is not None
    ]

    plus4_2h = sum(bool(row.get("detected_then_plus4_2h")) for row in resolved_2h)
    plus4_6h = sum(bool(row.get("detected_then_plus4_6h")) for row in resolved_6h)
    plus8_6h = sum(bool(row.get("detected_then_plus8_6h")) for row in resolved_6h)
    false_attention = sum(row.get("false_attention_6h") is True for row in resolved_6h)
    stale_attention = sum(bool(row.get("stale_attention_at_registration")) for row in rows)

    review_ready = len(resolved_6h) >= MIN_REVIEW_RESOLVED_6H
    return {
        "activation_watermark": _iso(activation),
        "external_detection_count": len(rows),
        "internal_detection_count": len(matched),
        "matched_detection_count": len(matched),
        "external_first_lead_ms": _avg(external_leads),
        "internal_first_lead_ms": _avg(internal_leads),
        "external_vs_internal_lead_ms": _avg(signed_leads),
        "board_surface_latency_ms": _avg(surface_latencies),
        "resolved_2h_count": len(resolved_2h),
        "resolved_6h_count": len(resolved_6h),
        "detected_then_plus4_2h": plus4_2h,
        "detected_then_plus4_2h_rate": _pct(plus4_2h, len(resolved_2h)),
        "detected_then_plus4_6h": plus4_6h,
        "detected_then_plus4_6h_rate": _pct(plus4_6h, len(resolved_6h)),
        "detected_then_plus8_6h": plus8_6h,
        "detected_then_plus8_6h_rate": _pct(plus8_6h, len(resolved_6h)),
        "false_attention_count": false_attention,
        "false_attention_rate": _pct(false_attention, len(resolved_6h)),
        "stale_attention_count": stale_attention,
        "stale_attention_rate": _pct(stale_attention, len(rows)),
        "external_detected_no_bs_count": sum(
            not bool(row.get("bs_first_seen_forward_at")) for row in rows
        ),
        "external_detected_then_bs_count": sum(
            bool(row.get("bs_first_seen_forward_at")) for row in rows
        ),
        "external_detected_then_near_count": sum(
            bool(row.get("near_first_seen_forward_at")) for row in rows
        ),
        "external_detected_then_ready_count": sum(
            bool(row.get("ready_first_seen_forward_at")) for row in rows
        ),
        "extended_at_surface_count": sum(
            bool(row.get("extended_first_seen_forward_at")) for row in rows
        ),
        "anti_chase_block_count": sum(
            bool(row.get("anti_chase_block_first_seen_forward_at")) for row in rows
        ),
        "missing_anchor_price_count": sum(
            not bool(_float(row.get("anchor_price"))) for row in rows
        ),
        "review_min_resolved_6h": MIN_REVIEW_RESOLVED_6H,
        "review_sample_sufficient": review_ready,
        "verdict": "KEEP_SHADOW",
        "verdict_reason": (
            "FORWARD_REVIEW_READY_MANUAL_NO_AUTO_PROMOTION"
            if review_ready
            else "WAIT_FORWARD_SAMPLE"
        ),
        "automatic_promotion": False,
    }


def build_forward_snapshot(
    bridge_snapshot: Mapping[str, Any],
    external_state: Mapping[str, Any],
    micro_snapshot: Mapping[str, Any],
    *,
    prior_state: Mapping[str, Any] | None = None,
    evaluated_at: datetime | None = None,
) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    now = evaluated_at or datetime.now(UTC)
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)
    now = now.astimezone(UTC)

    prior = deepcopy(dict(prior_state or {}))
    inherited_activation = _parse(prior.get("activation_watermark"))
    activation = inherited_activation or now

    registrations = {
        str(key): dict(value)
        for key, value in _map(prior.get("registrations")).items()
        if isinstance(value, Mapping)
    }

    external_index = _external_event_index(external_state)
    bridge_index = _bridge_episode_index(bridge_snapshot)
    events: list[dict[str, Any]] = []

    for episode_id, episode in bridge_index.items():
        symbol = str(episode.get("symbol") or "").upper()
        registration_identity = f"{episode_id}|{symbol}"
        if registration_identity in registrations:
            continue
        row = _register_episode(
            episode,
            external_index=external_index,
            activation=activation,
            observed_at=now,
        )
        if row is None:
            continue
        row["registration_identity"] = registration_identity
        registrations[registration_identity] = row
        events.append(
            {
                "model": f"{MODEL}_EVENT",
                "schema_version": SCHEMA_VERSION,
                "event": "FORWARD_EPISODE_REGISTERED",
                "observed_at": _iso(now),
                "episode_id": episode_id,
                "symbol": row["symbol"],
                "decision_authority": DECISION_AUTHORITY,
                "execution_effect": EXECUTION_EFFECT,
            }
        )

    prices = _micro_price_index(micro_snapshot)
    for registration_identity, row in registrations.items():
        episode_id = str(row.get("episode_id") or "")
        episode = bridge_index.get(episode_id)
        _update_progression(row, episode, now)
        event_names = _update_price(row, prices.get(str(row.get("symbol") or "").upper()), now)
        for event_name in event_names:
            events.append(
                {
                    "model": f"{MODEL}_EVENT",
                    "schema_version": SCHEMA_VERSION,
                    "event": event_name,
                    "observed_at": _iso(now),
                    "episode_id": episode_id,
                    "symbol": row.get("symbol"),
                    "decision_authority": DECISION_AUTHORITY,
                    "execution_effect": EXECUTION_EFFECT,
                }
            )

    rows = sorted(
        registrations.values(),
        key=lambda row: (
            str(row.get("external_first_seen_at") or ""),
            str(row.get("episode_id") or ""),
        ),
    )
    summary = _summary(rows, activation)

    snapshot = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(now),
        "activation_watermark": _iso(activation),
        "policy": {
            "forward_only": True,
            "historical_backfill_as_forward": False,
            "registration_rule": "external_first_seen_at >= activation_watermark",
            "identity": "episode_id + symbol",
            "anchor_price": "exact external anchor_source_event price only",
            "outcome_source": "forward micro-sonar observed price",
            "plus4_2h_minutes": PLUS4_2H_MINUTES,
            "plus4_6h_minutes": PLUS4_6H_MINUTES,
            "plus8_6h_minutes": PLUS8_6H_MINUTES,
            "false_attention_definition": "resolved_6h and no +4% within 6h",
            "stale_attention_definition": "freshness_state_at_registration != FRESH",
            "near_entry_states": sorted(NEAR_ENTRY_STATES),
            "no_threshold_tuning_same_cohort": True,
            "review_min_resolved_6h": MIN_REVIEW_RESOLVED_6H,
            "automatic_promotion": False,
        },
        "summary": summary,
        "rows": rows,
        "authority": {
            "decision_authority": DECISION_AUTHORITY,
            "execution_effect": EXECUTION_EFFECT,
            "changes_admission": False,
            "changes_score": False,
            "ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        },
    }
    state = {
        "model": f"{MODEL}_STATE",
        "schema_version": SCHEMA_VERSION,
        "activation_watermark": _iso(activation),
        "updated_at": _iso(now),
        "registrations": registrations,
    }
    return snapshot, state, events


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "MIN_REVIEW_RESOLVED_6H",
    "build_forward_snapshot",
]
