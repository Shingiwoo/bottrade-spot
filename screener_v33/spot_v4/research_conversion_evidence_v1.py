from __future__ import annotations

from collections import Counter, defaultdict
from datetime import UTC, datetime
import statistics
from typing import Any, Mapping

MODEL = "SPOT_V4_RESEARCH_CONVERSION_EVIDENCE_V1"
SCHEMA_VERSION = "1.0.0"
UPSTREAM_MODEL = "SPOT_V4_RESEARCH_CONTINUATION_LANE_V1"

DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"

STATE_RESEARCH = "RESEARCH_ACTIVE"
STATE_HARD = "HARD_BLOCKED"
STATE_READY = "CANONICAL_READY"
STATE_INACTIVE = "OBSERVATION_INACTIVE"

EVENT_OPENED = "OPENED"
EVENT_BLOCKER_CHANGED = "BLOCKER_CHANGED"
EVENT_CONVERTED_READY = "CONVERTED_CANONICAL_READY"
EVENT_BECAME_HARD = "BECAME_HARD_BLOCKED"
EVENT_LEFT_SET = "LEFT_CURRENT_SET"
EVENT_REAPPEARED = "REAPPEARED"


def _iso(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _parse_iso(value: Any) -> datetime | None:
    text = str(value or "").strip()
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def _minutes_between(start: Any, end: Any) -> float | None:
    left = _parse_iso(start)
    right = _parse_iso(end)
    if left is None or right is None or right < left:
        return None
    return round((right - left).total_seconds() / 60.0, 6)


def _numeric_stats(values: list[float | int | None]) -> dict[str, Any]:
    clean = [float(value) for value in values if value is not None]
    if not clean:
        return {"n": 0, "min": None, "median": None, "max": None}
    return {
        "n": len(clean),
        "min": round(min(clean), 6),
        "median": round(float(statistics.median(clean)), 6),
        "max": round(max(clean), 6),
    }


def _assert_false(mapping: Mapping[str, Any], key: str, error: str) -> None:
    if mapping.get(key) is not False:
        raise ValueError(error)


def _index_upstream(state: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    if state.get("model") != UPSTREAM_MODEL:
        raise ValueError("PHASE10C_UPSTREAM_MODEL_MISMATCH")
    for key, error in (
        ("canonical_gate_bypassed", "PHASE10C_UPSTREAM_GATE_INVARIANT_INVALID"),
        ("market_fetch", "PHASE10C_UPSTREAM_MARKET_FETCH_INVARIANT_INVALID"),
        ("fixed_timeout", "PHASE10C_UPSTREAM_TIMEOUT_INVARIANT_INVALID"),
        ("symbol_only_join", "PHASE10C_UPSTREAM_JOIN_INVARIANT_INVALID"),
        ("ready_mutation", "PHASE10C_UPSTREAM_READY_MUTATION_INVALID"),
        ("paper_mutation", "PHASE10C_UPSTREAM_PAPER_MUTATION_INVALID"),
        ("telegram_mutation", "PHASE10C_UPSTREAM_TELEGRAM_MUTATION_INVALID"),
        ("be_mutation", "PHASE10C_UPSTREAM_BE_MUTATION_INVALID"),
        ("live_order_change", "PHASE10C_UPSTREAM_LIVE_ORDER_INVALID"),
    ):
        _assert_false(state, key, error)

    rows = state.get("records")
    if not isinstance(rows, list):
        raise ValueError("PHASE10C_UPSTREAM_RECORDS_INVALID")

    result: dict[str, Mapping[str, Any]] = {}
    for row in rows:
        if not isinstance(row, Mapping):
            raise ValueError("PHASE10C_UPSTREAM_RECORD_INVALID")
        oid = str(row.get("opportunity_id") or "")
        if not oid:
            raise ValueError("PHASE10C_OPPORTUNITY_ID_MISSING")
        if oid in result:
            raise ValueError("PHASE10C_OPPORTUNITY_ID_DUPLICATE")
        _assert_false(row, "canonical_gate_bypassed", "PHASE10C_ROW_GATE_INVARIANT_INVALID")
        result[oid] = row
    return result


def _index_prior(prior_state: Mapping[str, Any] | None) -> dict[str, dict[str, Any]]:
    if not prior_state:
        return {}
    if prior_state.get("model") != MODEL:
        raise ValueError("PHASE10C_PRIOR_MODEL_MISMATCH")
    rows = prior_state.get("evidence_records")
    if not isinstance(rows, list):
        raise ValueError("PHASE10C_PRIOR_RECORDS_INVALID")

    result: dict[str, dict[str, Any]] = {}
    for row in rows:
        if not isinstance(row, Mapping):
            raise ValueError("PHASE10C_PRIOR_RECORD_INVALID")
        oid = str(row.get("opportunity_id") or "")
        if not oid:
            raise ValueError("PHASE10C_PRIOR_OPPORTUNITY_ID_MISSING")
        if oid in result:
            raise ValueError("PHASE10C_PRIOR_OPPORTUNITY_ID_DUPLICATE")
        result[oid] = dict(row)
    return result


def _events(record: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    rows = record.get("events")
    if not isinstance(rows, list):
        return []
    return [row for row in rows if isinstance(row, Mapping)]


def _event_counter(record: Mapping[str, Any]) -> Counter[str]:
    return Counter(str(row.get("event_type") or "UNKNOWN") for row in _events(record))


def _latest_event(record: Mapping[str, Any], event_type: str) -> Mapping[str, Any] | None:
    for row in reversed(_events(record)):
        if str(row.get("event_type") or "") == event_type:
            return row
    return None


def _transition_view(record: Mapping[str, Any]) -> tuple[list[tuple[str, str]], str | None]:
    prior = str(record.get("initial_root_code") or record.get("initial_state") or "UNKNOWN")
    edges: list[tuple[str, str]] = []
    last_blocker_before_ready: str | None = None

    for event in _events(record):
        event_type = str(event.get("event_type") or "")
        if event_type == EVENT_OPENED:
            prior = str(event.get("root_code") or prior)
            continue
        if event_type == EVENT_BLOCKER_CHANGED:
            current = str(event.get("root_code") or "UNKNOWN")
            edges.append((prior, current))
            prior = current
        elif event_type == EVENT_CONVERTED_READY:
            last_blocker_before_ready = prior
            edges.append((prior, STATE_READY))
            prior = STATE_READY
        elif event_type == EVENT_BECAME_HARD:
            current = "HARD:" + str(event.get("root_code") or "UNKNOWN")
            edges.append((prior, current))
            prior = current
        elif event_type == EVENT_LEFT_SET:
            edges.append((prior, STATE_INACTIVE))
            prior = STATE_INACTIVE
        elif event_type == EVENT_REAPPEARED:
            current = str(event.get("root_code") or event.get("state") or "UNKNOWN")
            edges.append((prior, current))
            prior = current

    return edges, last_blocker_before_ready


def _sync_evidence_record(
    upstream: Mapping[str, Any],
    prior: Mapping[str, Any] | None,
    *,
    evaluated_at: datetime,
) -> dict[str, Any]:
    current = upstream.get("current") if isinstance(upstream.get("current"), Mapping) else {}
    cycle_count = int(upstream.get("cycle_count") or 0)
    counters = _event_counter(upstream)
    converted = bool(upstream.get("ever_converted_ready"))
    hard = bool(upstream.get("ever_hard_blocked"))

    if prior:
        result = dict(prior)
    else:
        result = {
            "opportunity_id": str(upstream.get("opportunity_id") or ""),
            "continuation_id": upstream.get("continuation_id"),
            "symbol": current.get("symbol"),
            "first_seen_at": upstream.get("first_seen_at"),
            "initial_state": upstream.get("initial_state"),
            "initial_root_code": upstream.get("initial_root_code"),
            "initial_root_gate_phase": upstream.get("initial_root_gate_phase"),
            "initial_root_origin_phase": upstream.get("initial_root_origin_phase"),
            "research_conversion_eligible": upstream.get("initial_state") == STATE_RESEARCH,
            "baseline_ready_observation": upstream.get("initial_state") == STATE_READY,
            "phase10c_first_seen_at": _iso(evaluated_at),
            "phase10c_first_upstream_cycle_count": cycle_count,
            "converted_ready": False,
            "conversion_at": None,
            "conversion_cycle_count": None,
            "conversion_cycle_source": None,
            "cycles_to_conversion": None,
            "minutes_to_conversion": None,
            "ever_hard_blocked": False,
            "hard_blocked_at": None,
            "hard_blocked_cycle_count": None,
        }

    if converted and not bool(result.get("converted_ready")):
        conversion_event = _latest_event(upstream, EVENT_CONVERTED_READY)
        conversion_at = conversion_event.get("at") if conversion_event else None
        result["converted_ready"] = True
        result["conversion_at"] = conversion_at
        if prior is not None:
            result["conversion_cycle_count"] = cycle_count
            result["conversion_cycle_source"] = "OBSERVED_POST_PHASE10C"
            result["cycles_to_conversion"] = cycle_count
        else:
            result["conversion_cycle_count"] = None
            result["conversion_cycle_source"] = "PREEXISTING_AT_PHASE10C_ACTIVATION"
            result["cycles_to_conversion"] = None
        result["minutes_to_conversion"] = _minutes_between(
            upstream.get("first_seen_at"),
            conversion_at,
        )

    if hard and not bool(result.get("ever_hard_blocked")):
        hard_event = _latest_event(upstream, EVENT_BECAME_HARD)
        result["ever_hard_blocked"] = True
        result["hard_blocked_at"] = hard_event.get("at") if hard_event else None
        result["hard_blocked_cycle_count"] = cycle_count if prior is not None else None

    result.update(
        {
            "evaluated_at": _iso(evaluated_at),
            "symbol": current.get("symbol") or result.get("symbol"),
            "current_state": upstream.get("state"),
            "current_root_code": current.get("root_code"),
            "current_root_gate_phase": current.get("root_gate_phase"),
            "current_root_origin_phase": current.get("root_origin_phase"),
            "current_plan_status": current.get("plan_status"),
            "current_generation_id": current.get("generation_id"),
            "present_in_current_taxonomy": bool(upstream.get("present_in_current_taxonomy")),
            "upstream_cycle_count": cycle_count,
            "upstream_transition_count": int(upstream.get("transition_count") or 0),
            "blocker_changed_event_count": int(counters.get(EVENT_BLOCKER_CHANGED, 0)),
            "left_current_set_event_count": int(counters.get(EVENT_LEFT_SET, 0)),
            "reappeared_event_count": int(counters.get(EVENT_REAPPEARED, 0)),
            "became_hard_blocked_event_count": int(counters.get(EVENT_BECAME_HARD, 0)),
            "converted_ready_event_count": int(counters.get(EVENT_CONVERTED_READY, 0)),
            "current_age_min": _minutes_between(
                upstream.get("first_seen_at"),
                upstream.get("evaluated_at"),
            ),
            "canonical_gate_bypassed": False,
            "decision_authority": DECISION_AUTHORITY,
            "execution_effect": EXECUTION_EFFECT,
            "ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        }
    )
    return result


def _root_cohorts(records: list[dict[str, Any]]) -> dict[str, Any]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in records:
        if row.get("research_conversion_eligible"):
            grouped[str(row.get("initial_root_code") or "UNKNOWN")].append(row)

    result: dict[str, Any] = {}
    for root, rows in sorted(grouped.items()):
        converted = [row for row in rows if row.get("converted_ready")]
        hard = [row for row in rows if row.get("ever_hard_blocked")]
        changed = [row for row in rows if int(row.get("blocker_changed_event_count") or 0) > 0]
        inactive = [row for row in rows if not row.get("present_in_current_taxonomy")]
        n = len(rows)
        result[root] = {
            "cohort_count": n,
            "current_state_counts": dict(sorted(Counter(str(row.get("current_state") or "UNKNOWN") for row in rows).items())),
            "converted_ready_count": len(converted),
            "converted_ready_rate_pct": round(len(converted) / n * 100.0, 6) if n else None,
            "ever_hard_blocked_count": len(hard),
            "ever_hard_blocked_rate_pct": round(len(hard) / n * 100.0, 6) if n else None,
            "inactive_count": len(inactive),
            "blocker_changed_record_count": len(changed),
            "blocker_changed_event_count": sum(int(row.get("blocker_changed_event_count") or 0) for row in rows),
            "left_current_set_event_count": sum(int(row.get("left_current_set_event_count") or 0) for row in rows),
            "reappeared_event_count": sum(int(row.get("reappeared_event_count") or 0) for row in rows),
            "current_cycle_count_stats": _numeric_stats([row.get("upstream_cycle_count") for row in rows]),
            "conversion_cycle_count_stats": _numeric_stats([row.get("cycles_to_conversion") for row in converted]),
            "conversion_minutes_stats": _numeric_stats([row.get("minutes_to_conversion") for row in converted]),
        }
    return result


def run(
    *,
    continuation_state: Mapping[str, Any],
    prior_state: Mapping[str, Any] | None = None,
    evaluated_at: datetime | None = None,
) -> dict[str, Any]:
    now = evaluated_at or datetime.now(UTC)
    upstream = _index_upstream(continuation_state)
    prior = _index_prior(prior_state)

    evidence_records = [
        _sync_evidence_record(
            upstream[oid],
            prior.get(oid),
            evaluated_at=now,
        )
        for oid in sorted(upstream)
    ]

    current_states = Counter(str(row.get("current_state") or "UNKNOWN") for row in evidence_records)
    eligible = [row for row in evidence_records if row.get("research_conversion_eligible")]
    baseline_ready = [row for row in evidence_records if row.get("baseline_ready_observation")]
    converted = [row for row in eligible if row.get("converted_ready")]
    hard = [row for row in eligible if row.get("ever_hard_blocked")]
    inactive = [row for row in eligible if not row.get("present_in_current_taxonomy")]
    changed = [row for row in eligible if int(row.get("blocker_changed_event_count") or 0) > 0]

    historical_events: Counter[str] = Counter()
    transition_counts: Counter[tuple[str, str]] = Counter()
    last_before_ready: Counter[str] = Counter()
    for upstream_record in upstream.values():
        historical_events.update(_event_counter(upstream_record))
        if upstream_record.get("initial_state") != STATE_RESEARCH:
            continue
        edges, blocker = _transition_view(upstream_record)
        transition_counts.update(edges)
        if blocker:
            last_before_ready[blocker] += 1

    if not eligible:
        evidence_status = "WAIT_RESEARCH_COHORT"
    elif not converted:
        evidence_status = "WAIT_CONVERSION_EVIDENCE"
    else:
        evidence_status = "ACCUMULATING_FORWARD_EVIDENCE"

    denominator = len(eligible)
    transition_rows = [
        {"from": source, "to": target, "count": count}
        for (source, target), count in sorted(
            transition_counts.items(),
            key=lambda item: (-item[1], item[0][0], item[0][1]),
        )
    ]

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(now),
        "upstream_model": continuation_state.get("model"),
        "upstream_evaluated_at": continuation_state.get("evaluated_at"),
        "upstream_record_count": len(upstream),
        "eligible_research_cohort_count": denominator,
        "baseline_observed_ready_count": len(baseline_ready),
        "current_state_counts": dict(sorted(current_states.items())),
        "converted_ready_count": len(converted),
        "converted_ready_rate_pct": round(len(converted) / denominator * 100.0, 6) if denominator else None,
        "ever_hard_blocked_count": len(hard),
        "ever_hard_blocked_rate_pct": round(len(hard) / denominator * 100.0, 6) if denominator else None,
        "inactive_eligible_count": len(inactive),
        "blocker_changed_record_count": len(changed),
        "historical_event_counts": dict(sorted(historical_events.items())),
        "root_cohorts": _root_cohorts(evidence_records),
        "root_transition_counts": transition_rows,
        "last_blocker_before_ready_counts": dict(last_before_ready.most_common()),
        "conversion_cycle_count_stats": _numeric_stats([row.get("cycles_to_conversion") for row in converted]),
        "conversion_minutes_stats": _numeric_stats([row.get("minutes_to_conversion") for row in converted]),
        "evidence_status": evidence_status,
        "promotion_decision": "NOT_PERFORMED",
        "automatic_promotion": False,
        "research_only": True,
        "canonical_gate_bypassed": False,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "market_fetch": False,
        "fixed_timeout": False,
        "symbol_only_join": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "evidence_records": evidence_records,
    }
