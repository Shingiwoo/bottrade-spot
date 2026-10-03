from __future__ import annotations

"""Forward-only persistent SONAR evidence lineage.

Research/evidence sidecar only. The model preserves the causal relationship
between one Early-Evidence SONAR episode and successive exact Unified-BS
Opportunity/Generation bindings. It never creates an opportunity, generation,
entry, qualification, READY plan, PAPER admission, Telegram signal, BE action,
or LIVE order.
"""

from copy import deepcopy
from datetime import UTC, datetime
from hashlib import sha256
from typing import Any, Mapping

MODEL = "SPOT_V4_SONAR_EVIDENCE_LINEAGE_V1"
SCHEMA_VERSION = "1.0.0"
BRIDGE_MODEL = "SPOT_V4_EARLY_EVIDENCE_BRIDGE_V1"

DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"

MAX_LINEAGES = 120
MAX_TRANSITIONS_PER_LINEAGE = 64
MAX_BINDINGS_PER_LINEAGE = 32

QUALIFYING_SONAR_STATES = {"BUILDING", "ARMED", "IGNITION", "EARLY_ARMED"}
TRACKED_SONAR_STATES = QUALIFYING_SONAR_STATES | {"NORMAL"}


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _parse(value: Any) -> datetime | None:
    if value in (None, ""):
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


def _lineage_id(*, episode_id: str, symbol: str) -> str:
    raw = f"{episode_id}|{symbol.upper()}|{SCHEMA_VERSION}"
    return "SEL-" + sha256(raw.encode("utf-8")).hexdigest()[:24]


def _episodes(snapshot: Mapping[str, Any] | None) -> list[Mapping[str, Any]]:
    source = _map(snapshot)
    if source.get("model") != BRIDGE_MODEL:
        raise ValueError("SONAR_EVIDENCE_LINEAGE_BRIDGE_MODEL_MISMATCH")
    rows = source.get("episodes")
    if not isinstance(rows, list):
        return []
    return [row for row in rows if isinstance(row, Mapping)]


def _current_sonar_state(episode: Mapping[str, Any]) -> str | None:
    current = str(_map(episode.get("internal_current_state")).get("sonar_state") or "").upper()
    if current in TRACKED_SONAR_STATES:
        return current
    peak = str(episode.get("internal_peak_state") or "").upper()
    return peak if peak in TRACKED_SONAR_STATES else None


def _qualifying_sonar_state(episode: Mapping[str, Any]) -> str | None:
    current = str(_map(episode.get("internal_current_state")).get("sonar_state") or "").upper()
    if current in QUALIFYING_SONAR_STATES:
        return current
    peak = str(episode.get("internal_peak_state") or "").upper()
    return peak if peak in QUALIFYING_SONAR_STATES else None


def _binding_from_episode(episode: Mapping[str, Any]) -> dict[str, Any]:
    join = _map(episode.get("current_bs_join"))
    oid = str(episode.get("current_opportunity_id") or "")
    gid = str(episode.get("current_generation_id") or "")
    exact_join = bool(
        oid
        and join.get("status") == "JOINED_CURRENT_OPPORTUNITY"
        and join.get("symbol_only_join") is False
        and join.get("future_source_read") is False
        and join.get("outcome_source_read") is False
    )
    if not exact_join:
        oid = ""
        gid = ""
    return {
        "opportunity_id": oid or None,
        "generation_id": gid or None,
        "generation_instance_id": (
            str(episode.get("current_generation_instance_id") or "") or None
        ),
        "generation_started_at": episode.get("current_generation_started_at"),
        "join_status": join.get("status"),
        "join_relation": join.get("relation"),
        "generation_binding_status": join.get("generation_binding_status"),
        "symbol_only_join": bool(join.get("symbol_only_join")),
        "future_source_read": bool(join.get("future_source_read")),
        "outcome_source_read": bool(join.get("outcome_source_read")),
        "source_status": deepcopy(dict(_map(episode.get("current_bs_source_status")))),
    }


def _transition(
    row: dict[str, Any],
    *,
    event: str,
    now: datetime,
    before: Mapping[str, Any] | None = None,
    after: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    item = {
        "event": event,
        "observed_at": _iso(now),
        "before": deepcopy(dict(_map(before))),
        "after": deepcopy(dict(_map(after))),
    }
    transitions = row.setdefault("transitions", [])
    transitions.append(item)
    del transitions[:-MAX_TRANSITIONS_PER_LINEAGE]
    return item


def _new_lineage(
    episode: Mapping[str, Any],
    *,
    activation: datetime,
    now: datetime,
) -> dict[str, Any] | None:
    episode_id = str(episode.get("episode_id") or "")
    symbol = str(episode.get("symbol") or "").upper()
    bridge_first = _parse(episode.get("bridge_first_seen_at"))
    internal_bridge_first = _parse(episode.get("internal_bridge_first_seen_at"))
    qualifying = _qualifying_sonar_state(episode)
    if not episode_id or not symbol or bridge_first is None or qualifying is None:
        return None

    registration_basis: str | None = None
    registration_evidence_at: datetime | None = None
    if bridge_first >= activation:
        registration_basis = "BRIDGE_FIRST_SEEN_POST_ACTIVATION"
        registration_evidence_at = bridge_first
    elif internal_bridge_first is not None and internal_bridge_first >= activation:
        registration_basis = "INTERNAL_BRIDGE_FIRST_SEEN_POST_ACTIVATION"
        registration_evidence_at = internal_bridge_first

    if registration_basis is None or registration_evidence_at is None:
        return None
    if registration_evidence_at > now:
        return None

    current_state = _current_sonar_state(episode) or qualifying
    binding = _binding_from_episode(episode)
    identity = f"{episode_id}|{symbol}"
    row: dict[str, Any] = {
        "registration_identity": identity,
        "persistent_opportunity_lineage_id": _lineage_id(
            episode_id=episode_id,
            symbol=symbol,
        ),
        "episode_id": episode_id,
        "symbol": symbol,
        "activation_watermark": _iso(activation),
        "registered_at": _iso(now),
        "bridge_first_seen_at": _iso(bridge_first),
        "internal_bridge_first_seen_at": (
            _iso(internal_bridge_first) if internal_bridge_first is not None else None
        ),
        "registration_basis": registration_basis,
        "registration_evidence_at": _iso(registration_evidence_at),
        "last_seen_forward_at": _iso(now),
        "registration_qualifying_sonar_state": qualifying,
        "current_sonar_state": current_state,
        "previous_sonar_state": None,
        "sonar_state_changed_at": _iso(now),
        "sonar_states_seen": [current_state],
        "sonar_stage_first_seen_forward_at": {current_state: _iso(now)},
        "current_opportunity_id": binding["opportunity_id"],
        "current_generation_id": binding["generation_id"],
        "current_generation_instance_id": binding["generation_instance_id"],
        "opportunity_ids_seen": [],
        "generation_ids_seen": [],
        "opportunity_bindings": {},
        "forward_bridge_binding_history": [],
        "transitions": [],
        "identity_policy": {
            "lineage_identity": "EXACT_EPISODE_ID_PLUS_SYMBOL",
            "opportunity_membership": "EXACT_CAUSAL_BRIDGE_BINDING",
            "symbol_only_join": False,
            "future_source_read": False,
            "outcome_source_read": False,
        },
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "automatic_promotion": False,
    }
    _transition(
        row,
        event="LINEAGE_REGISTERED",
        now=now,
        after={
            "sonar_state": current_state,
            "registration_basis": registration_basis,
            "registration_evidence_at": _iso(registration_evidence_at),
            "opportunity_id": binding["opportunity_id"],
            "generation_id": binding["generation_id"],
        },
    )
    _apply_binding(row, binding=binding, now=now, first_observation=True)
    _sync_bridge_history(row, episode=episode, activation=activation)
    return row


def _apply_binding(
    row: dict[str, Any],
    *,
    binding: Mapping[str, Any],
    now: datetime,
    first_observation: bool = False,
) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    prior_oid = str(row.get("current_opportunity_id") or "")
    prior_gid = str(row.get("current_generation_id") or "")
    oid = str(binding.get("opportunity_id") or "")
    gid = str(binding.get("generation_id") or "")

    if first_observation:
        prior_oid = ""
        prior_gid = ""

    if oid:
        seen = row.setdefault("opportunity_ids_seen", [])
        if oid not in seen:
            seen.append(oid)
        bindings = row.setdefault("opportunity_bindings", {})
        item = bindings.get(oid)
        if not isinstance(item, dict):
            item = {
                "opportunity_id": oid,
                "first_seen_forward_at": _iso(now),
                "last_seen_forward_at": _iso(now),
                "generations_seen": [],
                "join_relations_seen": [],
                "generation_binding_statuses_seen": [],
            }
            bindings[oid] = item
        item["last_seen_forward_at"] = _iso(now)
        relation = binding.get("join_relation")
        if relation and relation not in item["join_relations_seen"]:
            item["join_relations_seen"].append(relation)
        gen_status = binding.get("generation_binding_status")
        if gen_status and gen_status not in item["generation_binding_statuses_seen"]:
            item["generation_binding_statuses_seen"].append(gen_status)
        if gid and gid not in item["generations_seen"]:
            item["generations_seen"].append(gid)

    if gid:
        seen = row.setdefault("generation_ids_seen", [])
        if gid not in seen:
            seen.append(gid)

    before = {"opportunity_id": prior_oid or None, "generation_id": prior_gid or None}
    after = {"opportunity_id": oid or None, "generation_id": gid or None}

    if not first_observation:
        if prior_oid and oid and prior_oid != oid:
            events.append(_transition(row, event="OPPORTUNITY_REBOUND", now=now, before=before, after=after))
        elif not prior_oid and oid:
            events.append(_transition(row, event="OPPORTUNITY_BOUND", now=now, before=before, after=after))
        elif prior_oid and not oid:
            events.append(_transition(row, event="OPPORTUNITY_UNBOUND", now=now, before=before, after=after))

        if prior_gid and gid and prior_gid != gid:
            events.append(_transition(row, event="GENERATION_REBOUND", now=now, before=before, after=after))
        elif not prior_gid and gid:
            events.append(_transition(row, event="GENERATION_BOUND", now=now, before=before, after=after))
        elif prior_gid and not gid:
            events.append(_transition(row, event="GENERATION_UNBOUND", now=now, before=before, after=after))

    row["current_opportunity_id"] = oid or None
    row["current_generation_id"] = gid or None
    row["current_generation_instance_id"] = binding.get("generation_instance_id")
    row["current_binding"] = deepcopy(dict(binding))
    return events


def _sync_bridge_history(
    row: dict[str, Any],
    *,
    episode: Mapping[str, Any],
    activation: datetime,
) -> None:
    existing = row.setdefault("forward_bridge_binding_history", [])
    seen = {
        (
            str(item.get("opportunity_id") or ""),
            str(item.get("generation_id") or ""),
            str(item.get("ended_at") or ""),
            str(item.get("end_reason") or ""),
        )
        for item in existing
        if isinstance(item, Mapping)
    }
    for raw in episode.get("bs_binding_history") or []:
        if not isinstance(raw, Mapping):
            continue
        ended = _parse(raw.get("ended_at"))
        if ended is None or ended < activation:
            continue
        key = (
            str(raw.get("opportunity_id") or ""),
            str(raw.get("generation_id") or ""),
            str(raw.get("ended_at") or ""),
            str(raw.get("end_reason") or ""),
        )
        if key in seen:
            continue
        existing.append(deepcopy(dict(raw)))
        seen.add(key)
    del existing[:-MAX_BINDINGS_PER_LINEAGE]


def _update_lineage(
    row: dict[str, Any],
    *,
    episode: Mapping[str, Any],
    activation: datetime,
    now: datetime,
) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    row["last_seen_forward_at"] = _iso(now)

    state = _current_sonar_state(episode)
    prior_state = str(row.get("current_sonar_state") or "")
    if state:
        seen = row.setdefault("sonar_states_seen", [])
        firsts = row.setdefault("sonar_stage_first_seen_forward_at", {})
        if state not in seen:
            seen.append(state)
        if state not in firsts:
            firsts[state] = _iso(now)
        if prior_state and state != prior_state:
            row["previous_sonar_state"] = prior_state
            row["current_sonar_state"] = state
            row["sonar_state_changed_at"] = _iso(now)
            events.append(
                _transition(
                    row,
                    event="SONAR_STATE_CHANGED",
                    now=now,
                    before={"sonar_state": prior_state},
                    after={"sonar_state": state},
                )
            )
        elif not prior_state:
            row["current_sonar_state"] = state

    events.extend(
        _apply_binding(
            row,
            binding=_binding_from_episode(episode),
            now=now,
            first_observation=False,
        )
    )
    _sync_bridge_history(row, episode=episode, activation=activation)
    return events


def build_lineage_snapshot(
    *,
    bridge_snapshot: Mapping[str, Any],
    prior_state: Mapping[str, Any] | None = None,
    evaluated_at: datetime | None = None,
) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    now = evaluated_at or datetime.now(UTC)
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)
    now = now.astimezone(UTC)

    episodes = _episodes(bridge_snapshot)
    prior = _map(prior_state)
    if prior and prior.get("model") != f"{MODEL}_STATE":
        raise ValueError("SONAR_EVIDENCE_LINEAGE_STATE_MODEL_MISMATCH")

    activation = _parse(prior.get("activation_watermark")) or now
    lineages = deepcopy(dict(_map(prior.get("lineages"))))
    events: list[dict[str, Any]] = []

    episode_index = {
        f"{str(ep.get('episode_id') or '')}|{str(ep.get('symbol') or '').upper()}": ep
        for ep in episodes
        if ep.get("episode_id") and ep.get("symbol")
    }

    for identity, episode in episode_index.items():
        row = lineages.get(identity)
        if not isinstance(row, dict):
            if len(lineages) >= MAX_LINEAGES:
                continue
            row = _new_lineage(episode, activation=activation, now=now)
            if row is None:
                continue
            lineages[identity] = row
            events.append(
                {
                    "event": "LINEAGE_REGISTERED",
                    "observed_at": _iso(now),
                    "registration_identity": identity,
                    "persistent_opportunity_lineage_id": row["persistent_opportunity_lineage_id"],
                    "symbol": row["symbol"],
                    "episode_id": row["episode_id"],
                }
            )
            continue

        for event in _update_lineage(row, episode=episode, activation=activation, now=now):
            events.append(
                {
                    **event,
                    "registration_identity": identity,
                    "persistent_opportunity_lineage_id": row["persistent_opportunity_lineage_id"],
                    "symbol": row["symbol"],
                    "episode_id": row["episode_id"],
                }
            )

    rows = sorted(
        (deepcopy(row) for row in lineages.values() if isinstance(row, Mapping)),
        key=lambda row: (str(row.get("registered_at") or ""), str(row.get("registration_identity") or "")),
    )
    opportunity_rebinds = sum(
        1
        for row in rows
        for event in row.get("transitions") or []
        if isinstance(event, Mapping) and event.get("event") == "OPPORTUNITY_REBOUND"
    )
    generation_rebinds = sum(
        1
        for row in rows
        for event in row.get("transitions") or []
        if isinstance(event, Mapping) and event.get("event") == "GENERATION_REBOUND"
    )
    summary = {
        "lineage_count": len(rows),
        "lineage_cap": MAX_LINEAGES,
        "lineage_full": len(rows) >= MAX_LINEAGES,
        "current_opportunity_bound_count": sum(1 for row in rows if row.get("current_opportunity_id")),
        "current_generation_bound_count": sum(1 for row in rows if row.get("current_generation_id")),
        "opportunity_rebind_count": opportunity_rebinds,
        "generation_rebind_count": generation_rebinds,
        "lineage_without_current_opportunity_count": sum(
            1 for row in rows if not row.get("current_opportunity_id")
        ),
        "transition_count": sum(len(row.get("transitions") or []) for row in rows),
        "verdict": "COLLECT_FORWARD_LINEAGE_EVIDENCE",
    }

    policy = {
        "forward_only": True,
        "historical_backfill": False,
        "lineage_identity": "EXACT_EPISODE_ID_PLUS_SYMBOL",
        "opportunity_membership": "EXACT_CAUSAL_BRIDGE_BINDING",
        "symbol_only_join": False,
        "market_request": False,
        "changes_sonar_threshold": False,
        "creates_opportunity": False,
        "creates_generation": False,
        "entry_mutation": False,
        "qualification_mutation": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "automatic_promotion": False,
    }

    snapshot = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(now),
        "activation_watermark": _iso(activation),
        "rows": rows,
        "summary": summary,
        "policy": policy,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
    }
    state = {
        "model": f"{MODEL}_STATE",
        "schema_version": SCHEMA_VERSION,
        "activation_watermark": _iso(activation),
        "updated_at": _iso(now),
        "lineages": lineages,
        "policy": policy,
    }
    return snapshot, state, events


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "MAX_LINEAGES",
    "build_lineage_snapshot",
]
