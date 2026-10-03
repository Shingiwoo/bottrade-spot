from __future__ import annotations

"""Research-only S3 bridge from persistent SONAR lineages to generation requalification.

This module never creates an Opportunity, Generation, Entry, READY, PAPER signal,
Telegram message, BE instruction, or live order. It joins the S2 persistent
SONAR evidence lineage to the already-deployed Unified Generation/Requalification
research plane by exact current opportunity identity and symbol.

The purpose is to measure whether fresh causal requalification would produce a
research generation before the canonical generation path does.
"""

from collections import Counter
from copy import deepcopy
from datetime import UTC, datetime
from typing import Any, Mapping

MODEL = "SPOT_V4_SONAR_PERSISTENT_GENERATION_REQUALIFICATION_V1"
SCHEMA_VERSION = "1.1.0"
S2_MODEL = "SPOT_V4_SONAR_EVIDENCE_LINEAGE_V1"
PHASE4_MODEL = "SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"
MAX_GROUPS = 240

POLICY = {
    "forward_only": True,
    "historical_backfill": False,
    "market_request": False,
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
    "symbol_only_join": False,
    "future_source_read": False,
    "outcome_source_read": False,
    "candidate_unit": "EXACT_CURRENT_OPPORTUNITY",
    "lineage_source": "S2_EXACT_EPISODE_PLUS_SYMBOL",
    "phase4_generation_id_path": "generation.generation_id",
}

_WAIT_STATE_MAP = {
    "WAIT_RETEST_CANDIDATE": "WAIT_RETEST",
    "WAIT_REQUALIFICATION": "WAIT_REQUALIFICATION",
    "WAIT_REBASE_CANDIDATE": "WAIT_REBASE",
    "WAIT_GEOMETRY": "WAIT_GEOMETRY",
    "THESIS_INVALIDATED_RESEARCH": "THESIS_INVALIDATED",
    "WAIT_INTEGRITY": "WAIT_INTEGRITY",
}


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _parse(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        dt = value
    else:
        try:
            dt = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
        except (TypeError, ValueError):
            return None
    if dt.tzinfo is None or dt.utcoffset() is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _iso(value: datetime | None = None) -> str:
    dt = value or datetime.now(UTC)
    if dt.tzinfo is None or dt.utcoffset() is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _source_rows(snapshot: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    for key in ("rows", "contexts", "opportunities"):
        rows = snapshot.get(key)
        if isinstance(rows, list):
            return [row for row in rows if isinstance(row, Mapping)]
    return []


def _validate_sources(
    *,
    s2_snapshot: Mapping[str, Any],
    phase4_snapshot: Mapping[str, Any],
    evaluated_at: datetime,
) -> tuple[datetime, datetime]:
    if str(s2_snapshot.get("model") or "") != S2_MODEL:
        raise ValueError("S3_S2_MODEL_MISMATCH")
    if str(phase4_snapshot.get("model") or "") != PHASE4_MODEL:
        raise ValueError("S3_PHASE4_MODEL_MISMATCH")

    s2_at = _parse(s2_snapshot.get("evaluated_at"))
    p4_at = _parse(phase4_snapshot.get("evaluated_at"))
    if s2_at is None:
        raise ValueError("S3_S2_EVALUATED_AT_REQUIRED")
    if p4_at is None:
        raise ValueError("S3_PHASE4_EVALUATED_AT_REQUIRED")
    if s2_at > evaluated_at or p4_at > evaluated_at:
        raise ValueError("S3_FUTURE_SOURCE_EVIDENCE_REJECTED")
    return s2_at, p4_at


def _phase4_index(snapshot: Mapping[str, Any]) -> tuple[dict[str, Mapping[str, Any]], set[str]]:
    index: dict[str, Mapping[str, Any]] = {}
    dupes: set[str] = set()
    for row in _source_rows(snapshot):
        oid = str(row.get("opportunity_id") or "")
        if not oid:
            continue
        if oid in index:
            dupes.add(oid)
            continue
        index[oid] = row
    return index, dupes


def _s2_groups(snapshot: Mapping[str, Any]) -> dict[str, list[Mapping[str, Any]]]:
    groups: dict[str, list[Mapping[str, Any]]] = {}
    for row in _source_rows(snapshot):
        oid = str(row.get("current_opportunity_id") or "")
        if not oid:
            continue
        groups.setdefault(oid, []).append(row)
    return groups




def _phase4_generation_identity(
    row: Mapping[str, Any] | None,
) -> tuple[str | None, str | None, list[str]]:
    source = _map(row)
    generation = _map(source.get("generation"))
    nested_id = str(generation.get("generation_id") or "") or None
    legacy_id = str(source.get("generation_id") or "") or None
    collisions: list[str] = []
    if nested_id and legacy_id and nested_id != legacy_id:
        collisions.append("PHASE4_GENERATION_ID_CONTRACT_MISMATCH")
    if nested_id:
        return nested_id, "NESTED_GENERATION_OBJECT", collisions
    if legacy_id:
        return legacy_id, "LEGACY_TOP_LEVEL", collisions
    return None, None, collisions


def _group_row(
    *,
    opportunity_id: str,
    lineages: list[Mapping[str, Any]],
    phase4_row: Mapping[str, Any] | None,
    phase4_duplicate: bool,
    s2_at: datetime,
    p4_at: datetime,
) -> dict[str, Any]:
    symbols = sorted({str(row.get("symbol") or "").upper() for row in lineages if row.get("symbol")})
    lineage_ids = sorted(
        {
            str(row.get("persistent_opportunity_lineage_id") or "")
            for row in lineages
            if row.get("persistent_opportunity_lineage_id")
        }
    )
    episode_ids = sorted(
        {str(row.get("episode_id") or "") for row in lineages if row.get("episode_id")}
    )
    canonical_generation_ids = sorted(
        {
            str(row.get("current_generation_id") or "")
            for row in lineages
            if row.get("current_generation_id")
        }
    )

    collisions: list[str] = []
    if len(symbols) != 1:
        collisions.append("S2_OPPORTUNITY_MULTI_SYMBOL_COLLISION")
    if len(canonical_generation_ids) > 1:
        collisions.append("S2_OPPORTUNITY_MULTI_CANONICAL_GENERATION_COLLISION")
    if phase4_duplicate:
        collisions.append("PHASE4_DUPLICATE_OPPORTUNITY_ID")

    symbol = symbols[0] if len(symbols) == 1 else None
    p4_symbol = str((phase4_row or {}).get("symbol") or "").upper() or None
    exact_join = phase4_row is not None and symbol is not None and p4_symbol == symbol
    if phase4_row is not None and symbol is not None and p4_symbol != symbol:
        collisions.append("PHASE4_SYMBOL_MISMATCH")

    canonical_generation_id = (
        canonical_generation_ids[0] if len(canonical_generation_ids) == 1 else None
    )
    p4_state = str((phase4_row or {}).get("lifecycle_state") or "") or None
    (
        research_generation_id,
        research_generation_source,
        generation_contract_collisions,
    ) = _phase4_generation_identity(phase4_row)
    collisions.extend(generation_contract_collisions)
    research_generation_active = bool((phase4_row or {}).get("generation_alive"))
    if p4_state == "GENERATION_ACTIVE_RESEARCH":
        research_generation_active = True

    if collisions:
        observed_state = "IDENTITY_COLLISION"
        challenger_candidate = False
    elif not exact_join:
        observed_state = "WAIT_EXACT_PHASE4_JOIN"
        challenger_candidate = False
    elif canonical_generation_id:
        observed_state = "CANONICAL_GENERATION_PRESENT"
        challenger_candidate = False
    elif p4_state == "GENERATION_ACTIVE_RESEARCH" and research_generation_id:
        observed_state = "NEW_GENERATION_FROM_PERSISTENT_OPPORTUNITY"
        challenger_candidate = True
    elif p4_state == "GENERATION_ACTIVE_RESEARCH":
        observed_state = "WAIT_PHASE4_GENERATION_ID"
        challenger_candidate = False
    else:
        observed_state = _WAIT_STATE_MAP.get(p4_state or "", "OBSERVE_PHASE4_STATE")
        challenger_candidate = False

    sonar_states = sorted(
        {str(row.get("current_sonar_state") or "") for row in lineages if row.get("current_sonar_state")}
    )
    registration_bases = sorted(
        {str(row.get("registration_basis") or "") for row in lineages if row.get("registration_basis")}
    )

    return {
        "opportunity_id": opportunity_id,
        "symbol": symbol,
        "persistent_opportunity_lineage_ids": lineage_ids,
        "episode_ids": episode_ids,
        "lineage_count": len(lineages),
        "current_sonar_states": sonar_states,
        "registration_bases": registration_bases,
        "canonical_generation_id": canonical_generation_id,
        "canonical_generation_ids_seen_now": canonical_generation_ids,
        "phase4_exact_join": exact_join,
        "phase4_lifecycle_state": p4_state,
        "phase4_research_generation_id": research_generation_id,
        "phase4_research_generation_source": research_generation_source,
        "phase4_research_generation_active": research_generation_active,
        "observed_state": observed_state,
        "challenger_candidate": challenger_candidate,
        "identity_collisions": collisions,
        "source_evaluated_at": {
            "s2": _iso(s2_at),
            "phase4": _iso(p4_at),
        },
        "source_skew_seconds": abs((s2_at - p4_at).total_seconds()),
        "join_policy": {
            "opportunity_id": "EXACT",
            "symbol": "EXACT",
            "symbol_only_fallback": False,
            "generation_id": "generation.generation_id",
            "outcome_source_read": False,
            "future_source_read": False,
        },
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
    }


def _material(row: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "canonical_generation_id": row.get("canonical_generation_id"),
        "phase4_lifecycle_state": row.get("phase4_lifecycle_state"),
        "phase4_research_generation_id": row.get("phase4_research_generation_id"),
        "observed_state": row.get("observed_state"),
        "challenger_candidate": bool(row.get("challenger_candidate")),
        "identity_collisions": list(row.get("identity_collisions") or []),
        "persistent_opportunity_lineage_ids": list(
            row.get("persistent_opportunity_lineage_ids") or []
        ),
    }


def _event_for_transition(
    *,
    before: Mapping[str, Any] | None,
    after: Mapping[str, Any],
    observed_at: datetime,
) -> dict[str, Any] | None:
    if before is None:
        if after.get("observed_state") == "NEW_GENERATION_FROM_PERSISTENT_OPPORTUNITY":
            event = "NEW_GENERATION_FROM_PERSISTENT_OPPORTUNITY"
        else:
            event = "S3_OPPORTUNITY_OBSERVED"
    else:
        b = _material(before)
        a = _material(after)
        if b == a:
            return None
        prior_canonical = str(before.get("canonical_generation_id") or "")
        current_canonical = str(after.get("canonical_generation_id") or "")
        prior_p4 = str(before.get("phase4_lifecycle_state") or "")
        current_p4 = str(after.get("phase4_lifecycle_state") or "")

        if (
            not prior_canonical
            and not current_canonical
            and current_p4 == "GENERATION_ACTIVE_RESEARCH"
            and prior_p4 != "GENERATION_ACTIVE_RESEARCH"
            and after.get("challenger_candidate")
        ):
            event = "NEW_GENERATION_FROM_PERSISTENT_OPPORTUNITY"
        elif (
            prior_canonical
            and current_canonical == prior_canonical
            and current_p4 == "GENERATION_ACTIVE_RESEARCH"
            and prior_p4 != "GENERATION_ACTIVE_RESEARCH"
        ):
            event = "SAME_GENERATION_REQUALIFIED"
        elif current_canonical and current_canonical != prior_canonical:
            event = "CANONICAL_GENERATION_BOUND"
        else:
            event = "S3_REQUALIFICATION_STATE_CHANGED"

    return {
        "model": MODEL,
        "event": event,
        "observed_at": _iso(observed_at),
        "opportunity_id": after.get("opportunity_id"),
        "symbol": after.get("symbol"),
        "persistent_opportunity_lineage_ids": list(
            after.get("persistent_opportunity_lineage_ids") or []
        ),
        "before": _material(before or {}),
        "after": _material(after),
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
    }


def build_requalification_snapshot(
    *,
    s2_snapshot: Mapping[str, Any],
    phase4_snapshot: Mapping[str, Any],
    prior_state: Mapping[str, Any] | None = None,
    evaluated_at: datetime | None = None,
) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    now = evaluated_at or datetime.now(UTC)
    if now.tzinfo is None or now.utcoffset() is None:
        now = now.replace(tzinfo=UTC)
    now = now.astimezone(UTC)

    s2_at, p4_at = _validate_sources(
        s2_snapshot=s2_snapshot,
        phase4_snapshot=phase4_snapshot,
        evaluated_at=now,
    )

    prior = deepcopy(dict(_map(prior_state)))
    first_run = not prior
    activation = _parse(prior.get("activation_watermark")) if prior else now
    if activation is None:
        activation = now

    phase4_by_opp, phase4_dupes = _phase4_index(phase4_snapshot)
    grouped = _s2_groups(s2_snapshot)
    rows: list[dict[str, Any]] = []
    for opportunity_id in sorted(grouped):
        rows.append(
            _group_row(
                opportunity_id=opportunity_id,
                lineages=grouped[opportunity_id],
                phase4_row=phase4_by_opp.get(opportunity_id),
                phase4_duplicate=opportunity_id in phase4_dupes,
                s2_at=s2_at,
                p4_at=p4_at,
            )
        )

    if len(rows) > MAX_GROUPS:
        rows = rows[:MAX_GROUPS]

    prior_groups = _map(prior.get("groups"))
    new_groups: dict[str, Any] = {}
    events: list[dict[str, Any]] = []
    for row in rows:
        oid = str(row["opportunity_id"])
        old = _map(prior_groups.get(oid))
        if not first_run:
            event = _event_for_transition(
                before=old or None,
                after=row,
                observed_at=now,
            )
            if event is not None:
                events.append(event)
        new_groups[oid] = {
            **_material(row),
            "opportunity_id": oid,
            "symbol": row.get("symbol"),
            "last_observed_at": _iso(now),
        }

    counts = Counter(str(row.get("observed_state") or "") for row in rows)
    collision_count = sum(1 for row in rows if row.get("identity_collisions"))
    exact_join_count = sum(1 for row in rows if row.get("phase4_exact_join"))
    canonical_generation_count = sum(
        1 for row in rows if row.get("canonical_generation_id")
    )
    no_canonical_generation_count = len(rows) - canonical_generation_count
    challenger_count = sum(1 for row in rows if row.get("challenger_candidate"))
    active_without_generation_id_count = sum(
        1
        for row in rows
        if row.get("phase4_research_generation_active")
        and not row.get("phase4_research_generation_id")
    )
    gate_status = (
        "PASS_GENUINE_CHALLENGER"
        if challenger_count > 0
        else "SEMANTIC_DEFECT_PHASE4_GENERATION_ID_MISSING"
        if active_without_generation_id_count > 0
        else "WAIT_GENUINE_CHALLENGER"
    )

    summary = {
        "s2_lineage_count": len(_source_rows(s2_snapshot)),
        "current_opportunity_group_count": len(rows),
        "exact_phase4_join_count": exact_join_count,
        "canonical_generation_group_count": canonical_generation_count,
        "opportunity_without_canonical_generation_group_count": no_canonical_generation_count,
        "new_generation_challenger_count": challenger_count,
        "phase4_active_research_without_generation_id_count": active_without_generation_id_count,
        "gate_status": gate_status,
        "wait_retest_count": counts.get("WAIT_RETEST", 0),
        "wait_requalification_count": counts.get("WAIT_REQUALIFICATION", 0),
        "wait_rebase_count": counts.get("WAIT_REBASE", 0),
        "wait_geometry_count": counts.get("WAIT_GEOMETRY", 0),
        "identity_collision_count": collision_count,
        "source_group_cap": MAX_GROUPS,
        "source_group_cap_reached": len(grouped) > MAX_GROUPS,
        "event_count_this_cycle": len(events),
        "state_counts": dict(sorted(counts.items())),
        "verdict": (
            "IDENTITY_COLLISION_REVIEW_REQUIRED"
            if collision_count
            else "SEMANTIC_DEFECT_PHASE4_GENERATION_ID_MISSING"
            if active_without_generation_id_count
            else "PASS_S3_GENUINE_GENERATION_EVIDENCE"
            if challenger_count
            else "COLLECT_S3_FORWARD_REQUALIFICATION"
        ),
    }

    snapshot = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(now),
        "activation_watermark": _iso(activation),
        "source_models": {
            "s2": S2_MODEL,
            "phase4": PHASE4_MODEL,
        },
        "source_evaluated_at": {
            "s2": _iso(s2_at),
            "phase4": _iso(p4_at),
        },
        "policy": dict(POLICY),
        "rows": rows,
        "summary": summary,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
    }
    state = {
        "model": f"{MODEL}_STATE_V1",
        "schema_version": SCHEMA_VERSION,
        "activation_watermark": _iso(activation),
        "updated_at": _iso(now),
        "groups": new_groups,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
    }
    return snapshot, state, events


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "build_requalification_snapshot",
]
