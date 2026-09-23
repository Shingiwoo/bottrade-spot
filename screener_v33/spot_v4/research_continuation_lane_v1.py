from __future__ import annotations

from collections import Counter
from datetime import UTC, datetime
import hashlib
import json
from typing import Any, Mapping

MODEL = "SPOT_V4_RESEARCH_CONTINUATION_LANE_V1"
SCHEMA_VERSION = "1.0.0"
UPSTREAM_MODEL = "SPOT_V4_BLOCKER_TAXONOMY_RESEARCH_V1"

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


def _continuation_id(opportunity_id: str) -> str:
    value = hashlib.sha256(
        json.dumps(
            {"opportunity_id": opportunity_id},
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()[:24]
    return "RC-" + value


def _target_state(row: Mapping[str, Any]) -> str:
    plan_status = str(row.get("plan_status") or "")
    blocker_class = str(row.get("blocker_class") or "")
    continuation = str(row.get("research_continuation") or "")

    if plan_status == "CANONICAL_READY":
        if blocker_class != "INFO":
            raise ValueError("READY_TAXONOMY_CLASS_INVALID")
        return STATE_READY

    if blocker_class == "RESEARCH":
        if continuation != "CONTINUE":
            raise ValueError("RESEARCH_CONTINUATION_POLICY_INVALID")
        return STATE_RESEARCH

    if blocker_class == "HARD":
        if continuation != "FIX_REQUIRED":
            raise ValueError("HARD_CONTINUATION_POLICY_INVALID")
        return STATE_HARD

    raise ValueError("NON_READY_TAXONOMY_CLASS_INVALID")


def _current_fields(row: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "blocker_class": row.get("blocker_class"),
        "root_gate_phase": row.get("root_gate_phase"),
        "root_origin_phase": row.get("root_origin_phase"),
        "root_code": row.get("root_code"),
        "root_label_id": row.get("root_label_id"),
        "research_continuation": row.get("research_continuation"),
        "plan_status": row.get("plan_status"),
        "generation_id": row.get("generation_id"),
        "symbol": row.get("symbol"),
    }


def _event(
    *,
    event_type: str,
    at: datetime,
    prior_state: str | None,
    state: str,
    fields: Mapping[str, Any],
) -> dict[str, Any]:
    return {
        "event_type": event_type,
        "at": _iso(at),
        "prior_state": prior_state,
        "state": state,
        "blocker_class": fields.get("blocker_class"),
        "root_gate_phase": fields.get("root_gate_phase"),
        "root_origin_phase": fields.get("root_origin_phase"),
        "root_code": fields.get("root_code"),
        "research_continuation": fields.get("research_continuation"),
        "plan_status": fields.get("plan_status"),
        "generation_id": fields.get("generation_id"),
    }


def _index_current(state: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    if state.get("model") != UPSTREAM_MODEL:
        raise ValueError("PHASE10B_UPSTREAM_MODEL_MISMATCH")
    if state.get("canonical_gate_bypassed") is not False:
        raise ValueError("PHASE10B_UPSTREAM_GATE_INVARIANT_INVALID")
    rows = state.get("contexts")
    if not isinstance(rows, list):
        raise ValueError("PHASE10B_UPSTREAM_ROWS_INVALID")

    result: dict[str, Mapping[str, Any]] = {}
    for row in rows:
        if not isinstance(row, Mapping):
            raise ValueError("PHASE10B_UPSTREAM_ROW_INVALID")
        oid = str(row.get("opportunity_id") or "")
        if not oid:
            raise ValueError("PHASE10B_OPPORTUNITY_ID_MISSING")
        if oid in result:
            raise ValueError("PHASE10B_OPPORTUNITY_ID_DUPLICATE")
        if row.get("canonical_gate_bypassed") is not False:
            raise ValueError("PHASE10B_ROW_GATE_INVARIANT_INVALID")
        result[oid] = row
    return result


def _index_prior(prior_state: Mapping[str, Any] | None) -> dict[str, dict[str, Any]]:
    if not prior_state:
        return {}
    if prior_state.get("model") != MODEL:
        raise ValueError("PHASE10B_PRIOR_MODEL_MISMATCH")
    rows = prior_state.get("records")
    if not isinstance(rows, list):
        raise ValueError("PHASE10B_PRIOR_RECORDS_INVALID")

    result: dict[str, dict[str, Any]] = {}
    for row in rows:
        if not isinstance(row, Mapping):
            raise ValueError("PHASE10B_PRIOR_RECORD_INVALID")
        oid = str(row.get("opportunity_id") or "")
        if not oid:
            raise ValueError("PHASE10B_PRIOR_OPPORTUNITY_ID_MISSING")
        if oid in result:
            raise ValueError("PHASE10B_PRIOR_OPPORTUNITY_ID_DUPLICATE")
        result[oid] = dict(row)
    return result


def _append_event(record: dict[str, Any], event: Mapping[str, Any]) -> None:
    events = record.get("events")
    if not isinstance(events, list):
        events = []
    events.append(dict(event))
    record["events"] = events
    record["transition_count"] = len(events)


def _open_record(
    opportunity_id: str,
    row: Mapping[str, Any],
    *,
    evaluated_at: datetime,
) -> dict[str, Any]:
    state = _target_state(row)
    fields = _current_fields(row)
    record = {
        "continuation_id": _continuation_id(opportunity_id),
        "opportunity_id": opportunity_id,
        "first_seen_at": _iso(evaluated_at),
        "last_present_at": _iso(evaluated_at),
        "evaluated_at": _iso(evaluated_at),
        "cycle_count": 1,
        "absence_cycle_count": 0,
        "present_in_current_taxonomy": True,
        "state": state,
        "initial_state": state,
        "initial_blocker_class": fields.get("blocker_class"),
        "initial_root_gate_phase": fields.get("root_gate_phase"),
        "initial_root_origin_phase": fields.get("root_origin_phase"),
        "initial_root_code": fields.get("root_code"),
        "current": fields,
        "ever_converted_ready": False,
        "ever_observed_ready": state == STATE_READY,
        "ever_hard_blocked": state == STATE_HARD,
        "reappearance_count": 0,
        "events": [],
        "transition_count": 0,
        "canonical_gate_bypassed": False,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }
    _append_event(
        record,
        _event(
            event_type=EVENT_OPENED,
            at=evaluated_at,
            prior_state=None,
            state=state,
            fields=fields,
        ),
    )
    return record


def _update_present(
    record: dict[str, Any],
    row: Mapping[str, Any],
    *,
    evaluated_at: datetime,
) -> tuple[dict[str, Any], list[str]]:
    prior_state = str(record.get("state") or "")
    prior_presence = bool(record.get("present_in_current_taxonomy"))
    prior_fields = record.get("current") if isinstance(record.get("current"), Mapping) else {}

    state = _target_state(row)
    fields = _current_fields(row)
    emitted: list[str] = []

    record["cycle_count"] = int(record.get("cycle_count") or 0) + 1
    record["evaluated_at"] = _iso(evaluated_at)
    record["last_present_at"] = _iso(evaluated_at)
    record["present_in_current_taxonomy"] = True
    record["absence_cycle_count"] = 0

    if not prior_presence:
        record["reappearance_count"] = int(record.get("reappearance_count") or 0) + 1
        _append_event(
            record,
            _event(
                event_type=EVENT_REAPPEARED,
                at=evaluated_at,
                prior_state=prior_state,
                state=state,
                fields=fields,
            ),
        )
        emitted.append(EVENT_REAPPEARED)

    meaningful_change = any(
        prior_fields.get(key) != fields.get(key)
        for key in (
            "blocker_class",
            "root_gate_phase",
            "root_origin_phase",
            "root_code",
            "research_continuation",
            "plan_status",
            "generation_id",
        )
    )

    event_type = None
    if state == STATE_READY and prior_state != STATE_READY:
        event_type = EVENT_CONVERTED_READY
        record["ever_converted_ready"] = True
        record["ever_observed_ready"] = True
    elif state == STATE_HARD and prior_state != STATE_HARD:
        event_type = EVENT_BECAME_HARD
        record["ever_hard_blocked"] = True
    elif meaningful_change or (prior_state not in {state, STATE_INACTIVE}):
        event_type = EVENT_BLOCKER_CHANGED

    if event_type:
        _append_event(
            record,
            _event(
                event_type=event_type,
                at=evaluated_at,
                prior_state=prior_state,
                state=state,
                fields=fields,
            ),
        )
        emitted.append(event_type)

    record["state"] = state
    record["current"] = fields
    record["canonical_gate_bypassed"] = False
    return record, emitted


def _mark_absent(
    record: dict[str, Any],
    *,
    evaluated_at: datetime,
) -> tuple[dict[str, Any], list[str]]:
    emitted: list[str] = []
    prior_state = str(record.get("state") or "")
    was_present = bool(record.get("present_in_current_taxonomy"))

    record["evaluated_at"] = _iso(evaluated_at)
    record["present_in_current_taxonomy"] = False
    record["absence_cycle_count"] = int(record.get("absence_cycle_count") or 0) + 1

    if was_present:
        fields = record.get("current") if isinstance(record.get("current"), Mapping) else {}
        _append_event(
            record,
            _event(
                event_type=EVENT_LEFT_SET,
                at=evaluated_at,
                prior_state=prior_state,
                state=STATE_INACTIVE,
                fields=fields,
            ),
        )
        emitted.append(EVENT_LEFT_SET)

    record["state"] = STATE_INACTIVE
    record["canonical_gate_bypassed"] = False
    return record, emitted


def run(
    *,
    taxonomy_state: Mapping[str, Any],
    prior_state: Mapping[str, Any] | None = None,
    evaluated_at: datetime | None = None,
) -> dict[str, Any]:
    now = evaluated_at or datetime.now(UTC)
    current = _index_current(taxonomy_state)
    prior = _index_prior(prior_state)

    all_ids = sorted(set(current) | set(prior))
    records: list[dict[str, Any]] = []
    cycle_events: Counter[str] = Counter()
    new_records = 0

    for oid in all_ids:
        if oid in current:
            if oid in prior:
                record, emitted = _update_present(
                    prior[oid],
                    current[oid],
                    evaluated_at=now,
                )
            else:
                record = _open_record(oid, current[oid], evaluated_at=now)
                emitted = [EVENT_OPENED]
                new_records += 1
        else:
            record, emitted = _mark_absent(prior[oid], evaluated_at=now)

        for name in emitted:
            cycle_events[name] += 1
        records.append(record)

    current_records = [r for r in records if r.get("present_in_current_taxonomy")]
    states = Counter(str(r.get("state") or "UNKNOWN") for r in current_records)
    blockers = Counter(
        str((r.get("current") or {}).get("root_code") or "NONE")
        for r in current_records
        if r.get("state") in {STATE_RESEARCH, STATE_HARD}
    )
    converted_total = sum(bool(r.get("ever_converted_ready")) for r in records)
    observed_ready_total = sum(bool(r.get("ever_observed_ready")) for r in records)
    hard_ever_total = sum(bool(r.get("ever_hard_blocked")) for r in records)
    inactive_total = sum(not bool(r.get("present_in_current_taxonomy")) for r in records)

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(now),
        "upstream_model": taxonomy_state.get("model"),
        "upstream_evaluated_at": taxonomy_state.get("evaluated_at"),
        "current_opportunity_count": len(current_records),
        "record_count": len(records),
        "new_record_count": new_records,
        "current_state_counts": dict(sorted(states.items())),
        "current_root_reason_counts": dict(blockers.most_common()),
        "cycle_event_counts": dict(sorted(cycle_events.items())),
        "historical_converted_ready_count": converted_total,
        "historical_observed_ready_count": observed_ready_total,
        "historical_ever_hard_blocked_count": hard_ever_total,
        "inactive_record_count": inactive_total,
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
        "records": records,
    }
