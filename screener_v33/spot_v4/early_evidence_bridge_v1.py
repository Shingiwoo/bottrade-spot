from __future__ import annotations

from collections import defaultdict
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from typing import Any, Mapping, Sequence

MODEL = "SPOT_V4_EARLY_EVIDENCE_BRIDGE_V1"
SCHEMA_VERSION = "1.1.0"
MODE = "RESEARCH_PRESENTATION_ONLY"

RETENTION_HOURS = 72
EPISODE_GAP_SECONDS = 30 * 60
FRESH_SECONDS = 15 * 60
MAX_EPISODES = 500
MAX_EVENTS_PER_EPISODE = 64
BS_SOURCE_MAX_AGE_SECONDS = 15 * 60
PRE_OPPORTUNITY_LINK_WINDOW_SECONDS = 6 * 3600
GENERATION_PRECURSOR_LINK_WINDOW_SECONDS = 6 * 3600
MAX_BS_BINDING_HISTORY = 4

OPPORTUNITY_MODEL = "SPOT_V4_UNIFIED_OPPORTUNITY_V1"
GENERATION_MODEL = "SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1"
QUALIFICATION_MODEL = "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1"
READY_MODEL = "SPOT_V4_CANONICAL_BS_PLAN_READY_V1"

DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"

_INTERNAL_SEVERITY = {
    "INACTIVE": 0,
    "NORMAL": 1,
    "MICRO_WATCH": 2,
    "WATCH": 2,
    "BUILDING": 3,
    "ARMED": 4,
    "IGNITION": 5,
    "EARLY_ARMED": 6,
}


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _parse_dt(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    return stamp.astimezone(timezone.utc)


def _iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _float(value: Any) -> float | None:
    try:
        if value in (None, ""):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _int(value: Any) -> int | None:
    try:
        if value in (None, ""):
            return None
        return int(value)
    except (TypeError, ValueError):
        return None


def _rows(snapshot: Mapping[str, Any] | None) -> list[Mapping[str, Any]]:
    source = _mapping(snapshot)
    for key in ("rows", "opportunities", "contexts", "signals", "candidates"):
        value = source.get(key)
        if isinstance(value, list):
            return [row for row in value if isinstance(row, Mapping)]
    return []


def _source_events(external_state: Mapping[str, Any] | None) -> list[dict[str, Any]]:
    source = _mapping(external_state)
    raw_events = source.get("events")
    if not isinstance(raw_events, list):
        return []

    by_id: dict[str, dict[str, Any]] = {}
    for raw in raw_events:
        if not isinstance(raw, Mapping):
            continue
        if str(raw.get("source_key") or "") != "COINSONAR_V2":
            continue
        if str(raw.get("source_family") or "") != "MICRO_ACCELERATION":
            continue
        if str(raw.get("market_type") or "") != "SPOT":
            continue
        symbol = str(raw.get("symbol") or "").upper()
        event_id = str(raw.get("event_id") or "")
        source_at = _parse_dt(raw.get("observed_at"))
        ingest_at = _parse_dt(raw.get("fetched_at"))
        if not symbol.endswith("USDT") or not event_id or source_at is None or ingest_at is None:
            continue
        row = dict(raw)
        row["symbol"] = symbol
        existing = by_id.get(event_id)
        if existing is None:
            by_id[event_id] = row
            continue
        existing_source = _parse_dt(existing.get("observed_at"))
        if existing_source is None or source_at < existing_source:
            by_id[event_id] = row

    return sorted(
        by_id.values(),
        key=lambda row: (
            str(row.get("symbol") or ""),
            _parse_dt(row.get("observed_at")) or datetime.min.replace(tzinfo=timezone.utc),
            str(row.get("event_id") or ""),
        ),
    )


def _cluster_events(events: Sequence[Mapping[str, Any]]) -> list[list[dict[str, Any]]]:
    by_symbol: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for raw in events:
        row = dict(raw)
        by_symbol[str(row.get("symbol") or "").upper()].append(row)

    clusters: list[list[dict[str, Any]]] = []
    for symbol in sorted(by_symbol):
        ordered = sorted(
            by_symbol[symbol],
            key=lambda row: _parse_dt(row.get("observed_at"))
            or datetime.min.replace(tzinfo=timezone.utc),
        )
        current: list[dict[str, Any]] = []
        previous_at: datetime | None = None
        for row in ordered:
            at = _parse_dt(row.get("observed_at"))
            if at is None:
                continue
            if (
                current
                and previous_at is not None
                and (at - previous_at).total_seconds() > EPISODE_GAP_SECONDS
            ):
                clusters.append(current)
                current = []
            current.append(row)
            previous_at = at
        if current:
            clusters.append(current)
    return clusters


def _peak_event(events: Sequence[Mapping[str, Any]]) -> Mapping[str, Any]:
    def key(row: Mapping[str, Any]):
        alerts = _int(row.get("alerts_this_hour"))
        move = _float(row.get("micro_price_change_pct"))
        volume = _float(row.get("micro_volume_usdt"))
        at = _parse_dt(row.get("observed_at")) or datetime.min.replace(tzinfo=timezone.utc)
        return (
            alerts if alerts is not None else -1,
            abs(move) if move is not None else -1.0,
            volume if volume is not None else -1.0,
            at,
        )

    return max(events, key=key)


def _episode_id(symbol: str, event_id: str) -> str:
    digest = sha256(f"{symbol}|{event_id}".encode()).hexdigest()[:20]
    return f"EE-{digest}"


def _index_internal(snapshot: Mapping[str, Any] | None) -> dict[str, Mapping[str, Any]]:
    return {
        str(row.get("symbol") or "").upper(): row
        for row in _rows(snapshot)
        if str(row.get("symbol") or "")
    }


def _current_internal(
    symbol: str,
    micro_index: Mapping[str, Mapping[str, Any]],
    attention_index: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    micro = _mapping(micro_index.get(symbol))
    attention = _mapping(attention_index.get(symbol))
    micro_state = str(micro.get("micro_state") or "").upper() or None
    sonar_state = str(attention.get("sonar_state") or "").upper() or None
    activity_state = str(attention.get("activity_state") or "").upper() or None
    candidates = [state for state in (micro_state, sonar_state) if state]
    peak_now = max(candidates, key=lambda value: _INTERNAL_SEVERITY.get(value, 1), default=None)
    detected_now = any(
        state not in (None, "", "NORMAL", "INACTIVE")
        for state in (micro_state, sonar_state)
    )
    return {
        "internal_detected_now": detected_now,
        "internal_current_state": {
            "micro_state": micro_state,
            "micro_rank_1m": _int(micro.get("rank_1m")),
            "micro_volume_ratio": _float(micro.get("volume_ratio_vs_prior_median")),
            "micro_persistent_up": bool(_mapping(micro.get("persistence_5m")).get("persistent_up")),
            "sonar_state": sonar_state,
            "activity_state": activity_state,
            "attention_score": _int(attention.get("attention_score")),
            "extension_flag": attention.get("extension_flag"),
        },
        "_peak_now": peak_now,
    }


def _freshness(
    *,
    source_last_at: datetime,
    ingest_last_at: datetime,
    now: datetime,
) -> tuple[str, float, float]:
    source_age = max(0.0, (now - source_last_at).total_seconds())
    ingest_age = max(0.0, (now - ingest_last_at).total_seconds())
    fresh = source_age <= FRESH_SECONDS and ingest_age <= FRESH_SECONDS
    return ("FRESH" if fresh else "STALE", source_age, ingest_age)




def _snapshot_gate(
    snapshot: Mapping[str, Any] | None,
    *,
    expected_model: str,
    now: datetime,
) -> dict[str, Any]:
    source = _mapping(snapshot)
    if not source:
        return {
            "usable": False,
            "status": "UNAVAILABLE",
            "evaluated_at": None,
            "age_seconds": None,
        }
    if str(source.get("model") or "") != expected_model:
        return {
            "usable": False,
            "status": "MODEL_MISMATCH",
            "evaluated_at": source.get("evaluated_at"),
            "age_seconds": None,
        }
    evaluated = _parse_dt(source.get("evaluated_at"))
    if evaluated is None:
        return {
            "usable": False,
            "status": "TIME_INVALID",
            "evaluated_at": source.get("evaluated_at"),
            "age_seconds": None,
        }
    age = (now - evaluated).total_seconds()
    if age < -1.0:
        return {
            "usable": False,
            "status": "FROM_FUTURE",
            "evaluated_at": _iso(evaluated),
            "age_seconds": round(age, 3),
        }
    if age > BS_SOURCE_MAX_AGE_SECONDS:
        return {
            "usable": False,
            "status": "STALE",
            "evaluated_at": _iso(evaluated),
            "age_seconds": round(age, 3),
        }
    return {
        "usable": True,
        "status": "FRESH",
        "evaluated_at": _iso(evaluated),
        "age_seconds": round(max(0.0, age), 3),
    }


def _unique_symbol_row(
    snapshot: Mapping[str, Any] | None,
    symbol: str,
) -> tuple[Mapping[str, Any] | None, str]:
    matches = [
        row
        for row in _rows(snapshot)
        if str(row.get("symbol") or "").upper() == symbol
    ]
    if not matches:
        return None, "NOT_FOUND"
    if len(matches) != 1:
        return None, "AMBIGUOUS"
    return matches[0], "EXACT_ONE"


def _unique_opportunity_row(
    snapshot: Mapping[str, Any] | None,
    opportunity_id: str,
) -> tuple[Mapping[str, Any] | None, str]:
    matches = [
        row
        for row in _rows(snapshot)
        if str(row.get("opportunity_id") or "") == opportunity_id
    ]
    if not matches:
        return None, "NOT_FOUND"
    if len(matches) != 1:
        return None, "AMBIGUOUS"
    return matches[0], "EXACT_ONE"


def _exact_pair_row(
    snapshot: Mapping[str, Any] | None,
    *,
    opportunity_id: str,
    generation_id: str | None,
    symbol: str,
) -> tuple[Mapping[str, Any] | None, str]:
    gid = str(generation_id or "")
    matches = [
        row
        for row in _rows(snapshot)
        if str(row.get("opportunity_id") or "") == opportunity_id
        and str(row.get("generation_id") or "") == gid
        and str(row.get("symbol") or "").upper() == symbol
    ]
    if not matches:
        return None, "NOT_FOUND"
    if len(matches) != 1:
        return None, "AMBIGUOUS"
    return matches[0], "EXACT_ONE"


def _opportunity_relation(
    *,
    episode_first: datetime,
    episode_last: datetime,
    opportunity_anchor: datetime,
) -> tuple[str | None, float | None]:
    if episode_last >= opportunity_anchor:
        return "EVIDENCE_WITHIN_CURRENT_OPPORTUNITY_EPISODE", 0.0
    lead = (opportunity_anchor - episode_last).total_seconds()
    if 0.0 <= lead <= PRE_OPPORTUNITY_LINK_WINDOW_SECONDS:
        return "EARLY_EVIDENCE_PRECEDES_CURRENT_OPPORTUNITY", lead
    return None, lead


def _generation_instance_id(
    opportunity_id: str,
    generation_id: str,
    started_at: datetime,
) -> str:
    raw = f"{opportunity_id}|{generation_id}|{_iso(started_at)}"
    return "GI-" + sha256(raw.encode()).hexdigest()[:24]


def _binding_history(prior_episode: Mapping[str, Any]) -> list[dict[str, Any]]:
    raw = prior_episode.get("bs_binding_history")
    rows = [
        dict(row)
        for row in raw
        if isinstance(row, Mapping)
    ] if isinstance(raw, list) else []
    return rows[-MAX_BS_BINDING_HISTORY:]


def _archive_prior_binding(
    history: list[dict[str, Any]],
    prior_episode: Mapping[str, Any],
    *,
    ended_at: datetime,
    reason: str,
) -> list[dict[str, Any]]:
    oid = str(prior_episode.get("current_opportunity_id") or "")
    if not oid:
        return history[-MAX_BS_BINDING_HISTORY:]
    item = {
        "opportunity_id": oid,
        "generation_id": prior_episode.get("current_generation_id"),
        "generation_instance_id": prior_episode.get("current_generation_instance_id"),
        "join_relation": _mapping(prior_episode.get("current_bs_join")).get("relation"),
        "joined_at": _mapping(prior_episode.get("current_bs_join")).get("joined_at"),
        "ended_at": _iso(ended_at),
        "end_reason": reason,
    }
    if not history or history[-1] != item:
        history.append(item)
    return history[-MAX_BS_BINDING_HISTORY:]


def _reason_codes(row: Mapping[str, Any] | None) -> list[str]:
    source = _mapping(row)
    raw = source.get("reason_codes")
    if not isinstance(raw, list):
        return []
    return [str(value) for value in raw if value not in (None, "")]


def _join_current_bs(
    episode: Mapping[str, Any],
    *,
    prior_episode: Mapping[str, Any] | None,
    opportunity_state: Mapping[str, Any] | None,
    generation_state: Mapping[str, Any] | None,
    qualification_state: Mapping[str, Any] | None,
    ready_state: Mapping[str, Any] | None,
    now: datetime,
) -> dict[str, Any]:
    row = deepcopy(dict(episode))
    prior = _mapping(prior_episode)
    symbol = str(row.get("symbol") or "").upper()
    external_first = _parse_dt(row.get("external_first_seen_at"))
    external_last = _parse_dt(row.get("external_last_seen_at"))

    source_status = {
        "opportunity": _snapshot_gate(
            opportunity_state,
            expected_model=OPPORTUNITY_MODEL,
            now=now,
        ),
        "generation": _snapshot_gate(
            generation_state,
            expected_model=GENERATION_MODEL,
            now=now,
        ),
        "qualification": _snapshot_gate(
            qualification_state,
            expected_model=QUALIFICATION_MODEL,
            now=now,
        ),
        "ready": _snapshot_gate(
            ready_state,
            expected_model=READY_MODEL,
            now=now,
        ),
    }
    row["current_bs_source_status"] = source_status
    row["bs_binding_history"] = _binding_history(prior)

    def clear_current(status: str, *, present: bool | None) -> dict[str, Any]:
        row.update({
            "current_opportunity_id": None,
            "current_generation_id": None,
            "current_generation_instance_id": None,
            "current_generation_started_at": None,
            "current_bs_present": present,
            "current_bs_status": status,
            "current_blocker": None,
            "current_blockers": [],
            "current_plan_available": None if present is None else False,
            "current_ready": False,
            "current_bs_join": {
                "status": status,
                "relation": None,
                "joined_at": None,
                "opportunity_episode_anchor_at": None,
                "opportunity_id_created_at": None,
                "generation_binding_status": "NOT_EVALUATED",
                "symbol_only_join": False,
                "future_source_read": False,
                "outcome_source_read": False,
            },
        })
        return row

    if external_first is None or external_last is None:
        return clear_current("EARLY_EVIDENCE_TIME_INVALID", present=None)
    if external_first > now or external_last > now:
        return clear_current("EARLY_EVIDENCE_FROM_FUTURE", present=None)

    opportunity_gate = source_status["opportunity"]
    if not opportunity_gate["usable"]:
        return clear_current(
            f"CURRENT_OPPORTUNITY_SOURCE_{opportunity_gate['status']}",
            present=None,
        )

    opportunity, opportunity_match = _unique_symbol_row(opportunity_state, symbol)
    if opportunity_match == "AMBIGUOUS":
        return clear_current("CURRENT_OPPORTUNITY_AMBIGUOUS", present=None)
    if opportunity is None:
        if prior.get("current_opportunity_id"):
            row["bs_binding_history"] = _archive_prior_binding(
                row["bs_binding_history"],
                prior,
                ended_at=now,
                reason="NO_LONGER_IN_CURRENT_OPPORTUNITY_SET",
            )
        return clear_current("NO_CURRENT_OPPORTUNITY", present=False)

    oid = str(opportunity.get("opportunity_id") or "")
    opportunity_anchor = _parse_dt(
        opportunity.get("episode_anchor_at") or opportunity.get("first_seen_at")
    )
    opportunity_created = _parse_dt(opportunity.get("opportunity_id_created_at"))
    opportunity_last_seen = _parse_dt(opportunity.get("last_seen_at"))
    if (
        not oid
        or opportunity_anchor is None
        or opportunity_created is None
        or opportunity_last_seen is None
    ):
        return clear_current("CURRENT_OPPORTUNITY_IDENTITY_INCOMPLETE", present=None)
    if (
        opportunity_anchor > now
        or opportunity_created > now
        or opportunity_last_seen > now + timedelta(seconds=1)
    ):
        return clear_current("CURRENT_OPPORTUNITY_IDENTITY_FROM_FUTURE", present=None)

    relation, lead_seconds = _opportunity_relation(
        episode_first=external_first,
        episode_last=external_last,
        opportunity_anchor=opportunity_anchor,
    )
    if relation is None:
        prior_oid = str(prior.get("current_opportunity_id") or "")
        if prior_oid and prior_oid != oid:
            row["bs_binding_history"] = _archive_prior_binding(
                row["bs_binding_history"],
                prior,
                ended_at=now,
                reason="CURRENT_OPPORTUNITY_IDENTITY_CHANGED",
            )
        return clear_current(
            "CURRENT_OPPORTUNITY_CAUSAL_RELATION_NOT_PROVEN",
            present=True,
        )

    prior_oid = str(prior.get("current_opportunity_id") or "")
    if prior_oid and prior_oid != oid:
        row["bs_binding_history"] = _archive_prior_binding(
            row["bs_binding_history"],
            prior,
            ended_at=now,
            reason="CURRENT_OPPORTUNITY_IDENTITY_CHANGED_CAUSAL_REBIND",
        )

    joined_at = (
        _mapping(prior.get("current_bs_join")).get("joined_at")
        if prior_oid == oid
        else None
    ) or _iso(now)

    generation_id: str | None = None
    generation_instance: str | None = None
    generation_started_at: str | None = None
    generation_binding_status = "NO_ACTIVE_GENERATION"
    generation_lifecycle_state: str | None = None

    generation_gate = source_status["generation"]
    generation_row: Mapping[str, Any] | None = None
    if generation_gate["usable"]:
        generation_row, generation_match = _unique_opportunity_row(
            generation_state,
            oid,
        )
        if generation_match == "AMBIGUOUS":
            generation_binding_status = "GENERATION_SOURCE_AMBIGUOUS"
        elif generation_row is not None:
            generation_lifecycle_state = (
                str(generation_row.get("lifecycle_state") or "") or None
            )
            generation = _mapping(generation_row.get("generation"))
            active = (
                generation_row.get("generation_alive") is True
                and str(generation.get("status") or "") == "ACTIVE_RESEARCH"
            )
            if active:
                gid = str(generation.get("generation_id") or "")
                started = _parse_dt(generation.get("started_at"))
                if not gid or started is None:
                    generation_binding_status = "ACTIVE_GENERATION_IDENTITY_INCOMPLETE"
                elif started > now:
                    generation_binding_status = "ACTIVE_GENERATION_FROM_FUTURE"
                else:
                    instance = _generation_instance_id(oid, gid, started)
                    prior_instance = str(
                        prior.get("current_generation_instance_id") or ""
                    )
                    if prior_oid == oid and prior_instance == instance:
                        allow_generation = True
                        generation_binding_status = "PRESERVED_EXACT_GENERATION_INSTANCE"
                    elif prior_oid == oid and prior_instance and prior_instance != instance:
                        allow_generation = external_last >= started
                        generation_binding_status = (
                            "NEW_GENERATION_BOUND_POST_START_EVIDENCE"
                            if allow_generation
                            else "NEW_GENERATION_REQUIRES_POST_START_EVIDENCE"
                        )
                    else:
                        lead_to_generation = (started - external_last).total_seconds()
                        allow_generation = (
                            external_last >= started
                            or 0.0 <= lead_to_generation
                            <= GENERATION_PRECURSOR_LINK_WINDOW_SECONDS
                        )
                        generation_binding_status = (
                            "BOUND_EVIDENCE_WITHIN_GENERATION"
                            if external_last >= started and allow_generation
                            else "BOUND_EARLY_EVIDENCE_PRECEDES_GENERATION"
                            if allow_generation
                            else "GENERATION_CAUSAL_RELATION_NOT_PROVEN"
                        )
                    if allow_generation:
                        generation_id = gid
                        generation_instance = instance
                        generation_started_at = _iso(started)
            else:
                generation_binding_status = "NO_ACTIVE_GENERATION"
    else:
        generation_binding_status = (
            f"GENERATION_SOURCE_{generation_gate['status']}"
        )

    exact_gid = generation_id
    qualification_row = None
    qualification_match = "SOURCE_UNUSABLE"
    if source_status["qualification"]["usable"]:
        qualification_row, qualification_match = _exact_pair_row(
            qualification_state,
            opportunity_id=oid,
            generation_id=exact_gid,
            symbol=symbol,
        )

    ready_row = None
    ready_match = "SOURCE_UNUSABLE"
    if source_status["ready"]["usable"]:
        ready_row, ready_match = _exact_pair_row(
            ready_state,
            opportunity_id=oid,
            generation_id=exact_gid,
            symbol=symbol,
        )

    qualification_status = (
        str(_mapping(qualification_row).get("qualification_status") or "") or None
    )
    plan_status = str(_mapping(ready_row).get("plan_status") or "") or None
    plan = _mapping(_mapping(ready_row).get("plan"))
    plan_available = bool(
        ready_row is not None
        and _mapping(ready_row).get("plan_complete") is True
        and bool(plan)
    )
    current_ready = bool(
        ready_row is not None
        and _mapping(ready_row).get("canonical_ready") is True
        and plan_status == "CANONICAL_READY"
    )

    qualification_reasons = _reason_codes(qualification_row)
    ready_reasons = _reason_codes(ready_row)
    blockers: list[str] = []
    if qualification_status and qualification_status != "QUALIFIED_RESEARCH_CANDIDATE":
        blockers.extend(qualification_reasons or [qualification_status])
    if generation_lifecycle_state and generation_lifecycle_state.startswith("WAIT_"):
        blockers.append(generation_lifecycle_state)
    if plan_status and plan_status not in {"CANONICAL_READY", "CANONICAL_PLAN_CANDIDATE"}:
        blockers.extend(ready_reasons or [plan_status])
    blockers = list(dict.fromkeys(blockers))

    status = (
        plan_status
        or qualification_status
        or generation_lifecycle_state
        or "CURRENT_OPPORTUNITY_PRESENT"
    )

    row.update({
        "current_opportunity_id": oid,
        "current_generation_id": generation_id,
        "current_generation_instance_id": generation_instance,
        "current_generation_started_at": generation_started_at,
        "current_bs_present": True,
        "current_bs_status": status,
        "current_blocker": blockers[0] if blockers else None,
        "current_blockers": blockers,
        "current_plan_available": plan_available,
        "current_ready": current_ready,
        "current_bs_join": {
            "status": "JOINED_CURRENT_OPPORTUNITY",
            "relation": relation,
            "joined_at": joined_at,
            "pre_opportunity_lead_seconds": (
                round(lead_seconds, 3)
                if lead_seconds is not None
                else None
            ),
            "opportunity_episode_anchor_at": _iso(opportunity_anchor),
            "opportunity_id_created_at": _iso(opportunity_created),
            "opportunity_last_seen_at": _iso(opportunity_last_seen),
            "opportunity_source_class": opportunity.get("source_class"),
            "opportunity_sources": list(opportunity.get("sources") or []),
            "generation_binding_status": generation_binding_status,
            "generation_lifecycle_state": generation_lifecycle_state,
            "qualification_join_status": qualification_match,
            "ready_join_status": ready_match,
            "symbol_only_join": False,
            "future_source_read": False,
            "outcome_source_read": False,
        },
    })
    return row

def _prior_episodes(prior_state: Mapping[str, Any] | None) -> list[dict[str, Any]]:
    raw = _mapping(prior_state).get("episodes")
    if not isinstance(raw, list):
        return []
    return [dict(row) for row in raw if isinstance(row, Mapping)]


def build_ledger(
    *,
    external_state: Mapping[str, Any] | None,
    micro_snapshot: Mapping[str, Any] | None = None,
    attention_snapshot: Mapping[str, Any] | None = None,
    opportunity_state: Mapping[str, Any] | None = None,
    generation_state: Mapping[str, Any] | None = None,
    qualification_state: Mapping[str, Any] | None = None,
    ready_state: Mapping[str, Any] | None = None,
    prior_state: Mapping[str, Any] | None = None,
    observed_at: datetime | str | None = None,
) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    if isinstance(observed_at, str):
        now = _parse_dt(observed_at)
    else:
        now = observed_at
    now = now or datetime.now(timezone.utc)
    now = now.astimezone(timezone.utc)

    events = [
        row
        for row in _source_events(external_state)
        if (_parse_dt(row.get("observed_at")) or now) <= now
        and (_parse_dt(row.get("fetched_at")) or now) <= now
    ]
    clusters = _cluster_events(events)
    prior = _prior_episodes(prior_state)
    prior_by_id = {str(row.get("episode_id") or ""): row for row in prior if row.get("episode_id")}
    prior_sets = {
        episode_id: set(str(value) for value in row.get("external_event_ids") or [])
        for episode_id, row in prior_by_id.items()
    }

    micro_index = _index_internal(micro_snapshot)
    attention_index = _index_internal(attention_snapshot)

    episodes: list[dict[str, Any]] = []
    matched_prior_ids: set[str] = set()
    changed: list[dict[str, Any]] = []

    for cluster in clusters:
        if not cluster:
            continue
        symbol = str(cluster[0].get("symbol") or "").upper()
        event_ids = [str(row.get("event_id") or "") for row in cluster if row.get("event_id")]
        event_set = set(event_ids)
        matched_prior_id = next(
            (
                episode_id
                for episode_id, existing_ids in prior_sets.items()
                if episode_id not in matched_prior_ids
                and str(prior_by_id[episode_id].get("symbol") or "").upper() == symbol
                and bool(event_set & existing_ids)
            ),
            None,
        )
        prior_episode = prior_by_id.get(matched_prior_id or "", {})
        if matched_prior_id:
            matched_prior_ids.add(matched_prior_id)

        first = cluster[0]
        last = cluster[-1]
        peak = _peak_event(cluster)
        source_first = _parse_dt(first.get("observed_at"))
        source_last = _parse_dt(last.get("observed_at"))
        ingest_times = [
            value
            for value in (_parse_dt(row.get("fetched_at")) for row in cluster)
            if value is not None
        ]
        if source_first is None or source_last is None or not ingest_times:
            continue
        ingest_first = min(ingest_times)
        ingest_last = max(ingest_times)

        episode_id = (
            str(prior_episode.get("episode_id"))
            if prior_episode.get("episode_id")
            else _episode_id(symbol, event_ids[0])
        )
        bridge_first = _parse_dt(prior_episode.get("bridge_first_seen_at")) or now
        freshness, source_age, ingest_age = _freshness(
            source_last_at=source_last,
            ingest_last_at=ingest_last,
            now=now,
        )

        internal = _current_internal(symbol, micro_index, attention_index)
        peak_now = internal.pop("_peak_now")
        prior_peak = str(prior_episode.get("internal_peak_state") or "").upper() or None
        internal_peak = prior_peak
        if peak_now and (
            internal_peak is None
            or _INTERNAL_SEVERITY.get(peak_now, 1)
            > _INTERNAL_SEVERITY.get(internal_peak, 1)
        ):
            internal_peak = peak_now
            internal_peak_at = _iso(now)
        else:
            internal_peak_at = prior_episode.get("internal_peak_at")

        episode = {
            "episode_id": episode_id,
            "symbol": symbol,
            "episode_identity": {
                "symbol": symbol,
                "anchor_source_event_id": (
                    _mapping(prior_episode.get("episode_identity")).get("anchor_source_event_id")
                    or event_ids[0]
                ),
                "identity_policy": "SYMBOL_PLUS_BOUNDED_EPISODE_PLUS_STABLE_SOURCE_EVENT",
                "symbol_only_identity": False,
            },
            "external_first_seen_at": _iso(source_first),
            "external_last_seen_at": _iso(source_last),
            "external_peak_at": peak.get("observed_at"),
            "external_runtime_first_ingested_at": _iso(ingest_first),
            "external_runtime_last_ingested_at": _iso(ingest_last),
            "external_event_count": len(event_ids),
            "external_event_ids": event_ids[-MAX_EVENTS_PER_EPISODE:],
            "external_sources": sorted({str(row.get("source_key") or "") for row in cluster}),
            "external_event_types": sorted({str(row.get("event_type") or "") for row in cluster}),
            "external_persistence": {
                "persistent": len(event_ids) >= 2,
                "multi_hit": len(event_ids) >= 3,
                "event_count": len(event_ids),
            },
            "external_peak_micro_move_pct": _float(peak.get("micro_price_change_pct")),
            "external_peak_alerts_this_hour": _int(peak.get("alerts_this_hour")),
            "external_peak_dominant_side": peak.get("dominant_side"),
            "external_peak_dominant_pct": _float(peak.get("dominant_pct")),
            "external_current_state": {
                "event_id": last.get("event_id"),
                "event_type": last.get("event_type"),
                "direction": last.get("direction"),
                "price": _float(last.get("price")),
                "micro_price_change_pct": _float(last.get("micro_price_change_pct")),
                "alerts_this_hour": _int(last.get("alerts_this_hour")),
                "dominant_side": last.get("dominant_side"),
                "dominant_pct": _float(last.get("dominant_pct")),
            },
            "internal_first_seen_at": None,
            "internal_first_seen_status": "NOT_AVAILABLE_CAUSALLY",
            "internal_bridge_first_seen_at": (
                prior_episode.get("internal_bridge_first_seen_at")
                or (_iso(now) if internal["internal_detected_now"] else None)
            ),
            "internal_peak_at": internal_peak_at,
            "internal_peak_state": internal_peak,
            **internal,
            "market_mover_first_seen_at": None,
            "market_mover_current_rank": None,
            "market_mover_status": "DEFERRED_TO_CAUSAL_SOURCE",
            "bridge_first_seen_at": _iso(bridge_first),
            "bridge_last_seen_at": _iso(now),
            "evidence_age_sec": round(source_age, 3),
            "source_event_age_sec": round(source_age, 3),
            "runtime_ingest_age_sec": round(ingest_age, 3),
            "freshness_state": freshness,
            "current_opportunity_id": None,
            "current_generation_id": None,
            "current_generation_instance_id": None,
            "current_generation_started_at": None,
            "current_bs_present": None,
            "current_bs_status": "PENDING_CURRENT_BS_JOIN",
            "current_blocker": None,
            "current_blockers": [],
            "current_plan_available": None,
            "current_ready": False,
            "lead_lag_external_vs_internal": None,
            "decision_authority": DECISION_AUTHORITY,
            "execution_effect": EXECUTION_EFFECT,
            "automatic_promotion": False,
            "ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        }
        episodes.append(episode)

    cutoff = now - timedelta(hours=RETENTION_HOURS)
    for prior_episode in prior:
        episode_id = str(prior_episode.get("episode_id") or "")
        if not episode_id or episode_id in matched_prior_ids:
            continue
        last_at = _parse_dt(prior_episode.get("external_last_seen_at"))
        if last_at is None or last_at < cutoff:
            continue
        retained = deepcopy(prior_episode)
        source_last = _parse_dt(retained.get("external_last_seen_at"))
        ingest_last = _parse_dt(retained.get("external_runtime_last_ingested_at"))
        if source_last is not None and ingest_last is not None:
            freshness, source_age, ingest_age = _freshness(
                source_last_at=source_last,
                ingest_last_at=ingest_last,
                now=now,
            )
            retained["freshness_state"] = freshness
            retained["source_event_age_sec"] = round(source_age, 3)
            retained["runtime_ingest_age_sec"] = round(ingest_age, 3)
            retained["evidence_age_sec"] = round(source_age, 3)
        episodes.append(retained)

    episodes = [
        _join_current_bs(
            episode,
            prior_episode=prior_by_id.get(str(episode.get("episode_id") or "")),
            opportunity_state=opportunity_state,
            generation_state=generation_state,
            qualification_state=qualification_state,
            ready_state=ready_state,
            now=now,
        )
        for episode in episodes
    ]

    changed = []
    volatile_keys = (
        "bridge_last_seen_at",
        "source_event_age_sec",
        "runtime_ingest_age_sec",
        "evidence_age_sec",
        "current_bs_source_status",
    )
    for episode in episodes:
        prior_episode = prior_by_id.get(str(episode.get("episode_id") or ""), {})
        prior_compare = deepcopy(prior_episode)
        current_compare = deepcopy(episode)
        for key in volatile_keys:
            prior_compare.pop(key, None)
            current_compare.pop(key, None)
        if not prior_episode or prior_compare != current_compare:
            changed.append(episode)

    episodes.sort(
        key=lambda row: (
            _parse_dt(row.get("external_last_seen_at"))
            or datetime.min.replace(tzinfo=timezone.utc),
            str(row.get("episode_id") or ""),
        ),
        reverse=True,
    )
    episodes = episodes[:MAX_EPISODES]

    counts = {
        "episodes_retained": len(episodes),
        "fresh_episodes": sum(1 for row in episodes if row.get("freshness_state") == "FRESH"),
        "stale_episodes": sum(1 for row in episodes if row.get("freshness_state") == "STALE"),
        "persistent_episodes": sum(
            1 for row in episodes if _mapping(row.get("external_persistence")).get("persistent")
        ),
        "multi_hit_episodes": sum(
            1 for row in episodes if _mapping(row.get("external_persistence")).get("multi_hit")
        ),
        "internal_detected_now": sum(1 for row in episodes if row.get("internal_detected_now") is True),
        "current_bs_joined": sum(1 for row in episodes if row.get("current_bs_present") is True),
        "current_bs_absent": sum(1 for row in episodes if row.get("current_bs_present") is False),
        "current_bs_unknown": sum(1 for row in episodes if row.get("current_bs_present") is None),
        "current_generation_joined": sum(1 for row in episodes if row.get("current_generation_id")),
        "current_ready": sum(1 for row in episodes if row.get("current_ready") is True),
        "changed_episodes": len(changed),
    }

    snapshot = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "mode": MODE,
        "evaluated_at": _iso(now),
        "policy": {
            "retention_hours": RETENTION_HOURS,
            "episode_gap_seconds": EPISODE_GAP_SECONDS,
            "fresh_seconds": FRESH_SECONDS,
            "max_episodes": MAX_EPISODES,
            "max_events_per_episode": MAX_EVENTS_PER_EPISODE,
            "external_scope": "COINSONAR_V2_SPOT_MICRO_ACCELERATION",
            "source_clock": "external observed_at",
            "runtime_ingest_clock": "external fetched_at",
            "bridge_clock": "bridge_first_seen_at",
            "internal_first_seen_policy": "NULL_UNLESS_CAUSALLY_RECONSTRUCTABLE",
            "bs_join": "CURRENT_CAUSAL_JOIN_SEB2",
            "bs_source_max_age_seconds": BS_SOURCE_MAX_AGE_SECONDS,
            "pre_opportunity_link_window_seconds": PRE_OPPORTUNITY_LINK_WINDOW_SECONDS,
            "generation_precursor_link_window_seconds": GENERATION_PRECURSOR_LINK_WINDOW_SECONDS,
            "generation_instance_identity": "opportunity_id+generation_id+started_at",
            "new_generation_requires_fresh_post_start_evidence_after_instance_change": True,
            "symbol_only_join": False,
            "future_source_read": False,
            "outcome_source_read": False,
        },
        "counts": counts,
        "episodes": episodes,
        "authority": {
            "decision_authority": DECISION_AUTHORITY,
            "execution_effect": EXECUTION_EFFECT,
            "automatic_promotion": False,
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
        "updated_at": _iso(now),
        "episodes": episodes,
    }
    return snapshot, state, changed


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "RETENTION_HOURS",
    "EPISODE_GAP_SECONDS",
    "FRESH_SECONDS",
    "build_ledger",
]
