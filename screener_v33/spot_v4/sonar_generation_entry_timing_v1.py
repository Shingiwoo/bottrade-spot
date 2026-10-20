from __future__ import annotations

"""Research-only Sonar S4 Generation -> Entryable timing observer.

S4 starts only after the S3 genuine-generation gate has passed. It does not
create Opportunities, Generations, Entry candidates, READY plans, PAPER
signals, Telegram messages, BE instructions, or LIVE orders.

The observer freezes an exact Sonar evidence anchor for each S3 generation
comparison row and measures timing/capture consumption through the existing
Phase-4 and Phase-5 research contracts. It performs no market fetch.
"""

from copy import deepcopy
from datetime import UTC, datetime
import math
from typing import Any, Mapping

from screener_v33.spot_v4.early_evidence_bridge_v1 import _generation_instance_id

MODEL = "SPOT_V4_SONAR_GENERATION_ENTRY_TIMING_V1"
SCHEMA_VERSION = "1.2.0"
S3_MODEL = "SPOT_V4_SONAR_PERSISTENT_GENERATION_REQUALIFICATION_V1"
S2_MODEL = "SPOT_V4_SONAR_EVIDENCE_LINEAGE_V1"
PHASE4_MODEL = "SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1"
PHASE5_MODEL = "SPOT_V4_FINAL_ENTRY_POLICY_RESEARCH_V1"
BRIDGE_MODEL = "SPOT_V4_EARLY_EVIDENCE_BRIDGE_V1"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"
PRIMARY_OBJECTIVE_PCT = 4.0
MAX_TRACKED = 240

POLICY = {
    "forward_only": True,
    "historical_backfill": False,
    "market_request": False,
    "creates_opportunity": False,
    "creates_generation": False,
    "creates_entry": False,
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
    "primary_objective_pct": PRIMARY_OBJECTIVE_PCT,
    "plus4_observation_semantics": "PHASE5_SNAPSHOT_BASED_NOT_INTRABAR_EXTREME",
    "plus4_capture_semantics": "NOT_POST_ENTRY_PROFIT_OR_REALIZED_TRADE",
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


def _num(value: Any) -> float | None:
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None


def _pct(anchor: float | None, price: float | None) -> float | None:
    if anchor in (None, 0) or price is None:
        return None
    return (price / anchor - 1.0) * 100.0


def classify_plus4_snapshot_context(row: Mapping[str, Any]) -> str:
    """Explain existing S4 +4 anchor observations without inventing capture.

    The old cumulative +4 count is unchanged. Target +4 is relative to the
    frozen SONAR anchor, NOT +4 gain after a proposed entry or trade fill.
    Historic tracked rows may have identity errors and are not repaired here.
    """
    if not row.get("primary_objective_plus4_first_observed_at"):
        return "NOT_OBSERVED"
    if row.get("identity_failures"):
        return "UNCLASSIFIED_IDENTITY"
    entry = _parse(row.get("entryable_first_observed_at"))
    hit = _parse(row.get("primary_objective_plus4_first_observed_at"))
    room = _num(row.get("remaining_capture_room_to_plus4_pct"))
    if entry is None or hit is None or room is None or hit < entry:
        return "UNCLASSIFIED_EVIDENCE"
    if room <= 0:
        return "TARGET_ALREADY_CONSUMED_AT_ENTRYABLE"
    if hit > entry:
        return "TARGET_LATER_OBSERVED_WITH_POSITIVE_ENTRY_ROOM"
    return "UNCLASSIFIED_SAME_SNAPSHOT_POSITIVE_ROOM"


def _seconds(start: Any, end: Any) -> float | None:
    a = _parse(start)
    b = _parse(end)
    if a is None or b is None:
        return None
    return (b - a).total_seconds()


def _validate_source(snapshot: Mapping[str, Any], model: str, now: datetime, code: str) -> None:
    if str(snapshot.get("model") or "") != model:
        raise ValueError(f"S4_{code}_MODEL_MISMATCH")
    at = _parse(snapshot.get("evaluated_at"))
    if at is None:
        raise ValueError(f"S4_{code}_EVALUATED_AT_REQUIRED")
    if at > now:
        raise ValueError("S4_FUTURE_SOURCE_EVIDENCE_REJECTED")


def _s3_gate(summary: Mapping[str, Any]) -> dict[str, Any]:
    groups = int(summary.get("current_opportunity_group_count") or 0)
    exact = int(summary.get("exact_phase4_join_count") or 0)
    challengers = int(summary.get("new_generation_challenger_count") or 0)
    canonical = int(summary.get("canonical_generation_group_count") or 0)
    collisions = int(summary.get("identity_collision_count") or 0)
    missing_ids = int(summary.get("phase4_active_research_without_generation_id_count") or 0)
    passed = bool(
        challengers > 0
        and canonical > 0
        and collisions == 0
        and missing_ids == 0
        and exact == groups
        and str(summary.get("gate_status") or "") == "PASS_GENUINE_CHALLENGER"
        and str(summary.get("verdict") or "") == "PASS_S3_GENUINE_GENERATION_EVIDENCE"
    )
    return {
        "passed": passed,
        "new_generation_challenger_count": challengers,
        "canonical_generation_group_count": canonical,
        "identity_collision_count": collisions,
        "phase4_active_research_without_generation_id_count": missing_ids,
        "current_opportunity_group_count": groups,
        "exact_phase4_join_count": exact,
        "source_gate_status": summary.get("gate_status"),
        "source_verdict": summary.get("verdict"),
    }


def _candidate_generation_id(row: Mapping[str, Any]) -> tuple[str | None, str | None, list[str]]:
    challenger = bool(row.get("challenger_candidate"))
    research_id = str(row.get("phase4_research_generation_id") or "") or None
    canonical_id = str(row.get("canonical_generation_id") or "") or None
    failures: list[str] = []
    if challenger:
        if canonical_id:
            failures.append("CHALLENGER_HAS_CANONICAL_GENERATION")
        if not research_id:
            failures.append("CHALLENGER_RESEARCH_GENERATION_ID_MISSING")
        return research_id, "S3_CHALLENGER", failures
    if canonical_id:
        if research_id and research_id != canonical_id:
            failures.append("CANONICAL_PHASE4_GENERATION_ID_MISMATCH")
        return canonical_id, "CANONICAL_COMPARISON", failures
    return None, None, failures


def _index_unique(rows: list[Mapping[str, Any]], key: str) -> tuple[dict[str, Mapping[str, Any]], set[str]]:
    out: dict[str, Mapping[str, Any]] = {}
    dupes: set[str] = set()
    for row in rows:
        value = str(row.get(key) or "")
        if not value:
            continue
        if value in out:
            dupes.add(value)
            continue
        out[value] = row
    return out, dupes


def _source_rows(snapshot: Mapping[str, Any], key: str) -> list[Mapping[str, Any]]:
    rows = snapshot.get(key)
    return [x for x in (rows or []) if isinstance(x, Mapping)]


def _prior_frozen_lineage_anchors(
    tracked: Mapping[str, Any],
) -> tuple[dict[tuple[str, str], Mapping[str, Any]], set[tuple[str, str]]]:
    anchors: dict[tuple[str, str], Mapping[str, Any]] = {}
    collisions: set[tuple[str, str]] = set()
    for row in tracked.values():
        if not isinstance(row, Mapping):
            continue
        anchor = row.get("sonar_anchor")
        if not isinstance(anchor, Mapping):
            continue
        lineage_id = str(anchor.get("persistent_opportunity_lineage_id") or "")
        symbol = str(row.get("symbol") or "").upper()
        event_id = str(anchor.get("anchor_source_event_id") or "")
        price = _num(anchor.get("anchor_price"))
        if not lineage_id or not symbol or not event_id or price in (None, 0):
            continue
        key = (lineage_id, symbol)
        prior = anchors.get(key)
        if prior is not None:
            same = (
                str(prior.get("anchor_source_event_id") or "") == event_id
                and _num(prior.get("anchor_price")) == price
                and str(prior.get("episode_id") or "") == str(anchor.get("episode_id") or "")
            )
            if not same:
                collisions.add(key)
                continue
        anchors[key] = dict(anchor)
    return anchors, collisions


def _reuse_prior_lineage_anchor(
    *,
    lineage_ids: list[str],
    symbol: str,
    prior_anchors: Mapping[tuple[str, str], Mapping[str, Any]],
    collisions: set[tuple[str, str]],
) -> tuple[dict[str, Any] | None, list[str]]:
    choices: list[tuple[datetime, Mapping[str, Any]]] = []
    failures: list[str] = []
    symbol_upper = symbol.upper()
    for lineage_id in lineage_ids:
        key = (lineage_id, symbol_upper)
        if key in collisions:
            failures.append(f"PRIOR_LINEAGE_ANCHOR_COLLISION:{lineage_id}")
            continue
        anchor = prior_anchors.get(key)
        if not isinstance(anchor, Mapping):
            continue
        reg = _parse(anchor.get("registration_evidence_at"))
        if reg is None:
            failures.append(f"PRIOR_LINEAGE_ANCHOR_REGISTRATION_INVALID:{lineage_id}")
            continue
        choices.append((reg, anchor))
    if not choices:
        return None, failures
    choices.sort(key=lambda item: item[0])
    anchor = dict(choices[0][1])
    anchor["reuse_source"] = "PRIOR_S4_FROZEN_LINEAGE"
    return anchor, failures


def _earliest_lineage(
    *,
    lineage_ids: list[str],
    s2_by_lineage: Mapping[str, Mapping[str, Any]],
    bridge_by_episode: Mapping[str, Mapping[str, Any]],
    anchor_events: Mapping[str, Mapping[str, Any]],
) -> tuple[dict[str, Any] | None, list[str]]:
    choices: list[tuple[datetime, Mapping[str, Any], Mapping[str, Any], Mapping[str, Any]]] = []
    failures: list[str] = []
    for lineage_id in lineage_ids:
        s2 = s2_by_lineage.get(lineage_id)
        if not isinstance(s2, Mapping):
            failures.append(f"S2_LINEAGE_MISSING:{lineage_id}")
            continue
        reg = _parse(s2.get("registration_evidence_at"))
        episode_id = str(s2.get("episode_id") or "")
        bridge = bridge_by_episode.get(episode_id)
        if reg is None or not isinstance(bridge, Mapping):
            failures.append(f"LINEAGE_EVIDENCE_INCOMPLETE:{lineage_id}")
            continue
        anchor_id = str(_map(bridge.get("episode_identity")).get("anchor_source_event_id") or "")
        event = anchor_events.get(anchor_id)
        if not anchor_id or not isinstance(event, Mapping):
            failures.append(f"SONAR_ANCHOR_EVENT_MISSING:{lineage_id}")
            continue
        event_at = _parse(event.get("observed_at"))
        price = _num(event.get("price"))
        if event_at is None or price is None or price <= 0:
            failures.append(f"SONAR_ANCHOR_EVENT_INVALID:{lineage_id}")
            continue
        if str(event.get("symbol") or "").upper() != str(s2.get("symbol") or "").upper():
            failures.append(f"SONAR_ANCHOR_SYMBOL_MISMATCH:{lineage_id}")
            continue
        choices.append((reg, s2, bridge, event))
    if not choices:
        return None, failures
    choices.sort(key=lambda item: item[0])
    reg, s2, bridge, event = choices[0]
    return {
        "persistent_opportunity_lineage_id": s2.get("persistent_opportunity_lineage_id"),
        "episode_id": s2.get("episode_id"),
        "registration_evidence_at": _iso(reg),
        "registration_qualifying_sonar_state": s2.get("registration_qualifying_sonar_state"),
        "anchor_source_event_id": _map(bridge.get("episode_identity")).get("anchor_source_event_id"),
        "anchor_observed_at": _iso(_parse(event.get("observed_at"))),
        "anchor_price": _num(event.get("price")),
        "anchor_source": event.get("source_key"),
        "anchor_event_type": event.get("event_type"),
    }, failures


def _phase4_generation(row: Mapping[str, Any], generation_id: str) -> tuple[Mapping[str, Any] | None, list[str]]:
    failures: list[str] = []
    generation = _map(row.get("generation"))
    gid = str(generation.get("generation_id") or "")
    if str(row.get("lifecycle_state") or "") != "GENERATION_ACTIVE_RESEARCH":
        failures.append("PHASE4_GENERATION_NOT_ACTIVE")
    if gid != generation_id:
        failures.append("PHASE4_GENERATION_ID_MISMATCH")
    started = _parse(generation.get("started_at"))
    origin = _num(generation.get("origin_reference"))
    if started is None:
        failures.append("PHASE4_GENERATION_STARTED_AT_INVALID")
    if origin is None or origin <= 0:
        failures.append("PHASE4_GENERATION_ORIGIN_INVALID")
    if failures:
        return None, failures
    return generation, []


def _material(row: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "opportunity_id": row.get("opportunity_id"),
        "generation_id": row.get("generation_id"),
        "comparison_class": row.get("comparison_class"),
        "entryable_first_observed_at": row.get("entryable_first_observed_at"),
        "entryable_observed_price": row.get("entryable_observed_price"),
        "primary_objective_plus4_first_observed_at": row.get("primary_objective_plus4_first_observed_at"),
        "tracking_status": row.get("tracking_status"),
        "identity_failures": list(row.get("identity_failures") or []),
    }


def _event(name: str, row: Mapping[str, Any], now: datetime) -> dict[str, Any]:
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "event": name,
        "observed_at": _iso(now),
        "opportunity_id": row.get("opportunity_id"),
        "generation_id": row.get("generation_id"),
        "symbol": row.get("symbol"),
        "comparison_class": row.get("comparison_class"),
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
    }


def build_s4_snapshot(
    *,
    s3_snapshot: Mapping[str, Any],
    s2_snapshot: Mapping[str, Any],
    phase4_snapshot: Mapping[str, Any],
    phase5_snapshot: Mapping[str, Any],
    bridge_snapshot: Mapping[str, Any],
    anchor_events: Mapping[str, Mapping[str, Any]],
    prior_state: Mapping[str, Any] | None = None,
    evaluated_at: datetime | None = None,
) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    now = evaluated_at or datetime.now(UTC)
    if now.tzinfo is None or now.utcoffset() is None:
        now = now.replace(tzinfo=UTC)
    now = now.astimezone(UTC)

    _validate_source(s3_snapshot, S3_MODEL, now, "S3")
    _validate_source(s2_snapshot, S2_MODEL, now, "S2")
    _validate_source(phase4_snapshot, PHASE4_MODEL, now, "PHASE4")
    _validate_source(phase5_snapshot, PHASE5_MODEL, now, "PHASE5")
    _validate_source(bridge_snapshot, BRIDGE_MODEL, now, "BRIDGE")

    prior = deepcopy(dict(_map(prior_state)))
    first_run = not prior
    activation = _parse(prior.get("activation_watermark")) if prior else now
    if activation is None:
        activation = now

    gate = _s3_gate(_map(s3_snapshot.get("summary")))
    if first_run and not gate["passed"]:
        raise ValueError("S4_S3_ACTIVATION_GATE_NOT_PASS")

    s2_rows = _source_rows(s2_snapshot, "rows")
    s2_by_lineage, s2_dupes = _index_unique(s2_rows, "persistent_opportunity_lineage_id")
    bridge_rows = _source_rows(bridge_snapshot, "episodes")
    bridge_by_episode, bridge_dupes = _index_unique(bridge_rows, "episode_id")
    p4_rows = _source_rows(phase4_snapshot, "contexts")
    p4_by_opp, p4_dupes = _index_unique(p4_rows, "opportunity_id")
    p5_rows = _source_rows(phase5_snapshot, "contexts")
    p5_by_opp, p5_dupes = _index_unique(p5_rows, "opportunity_id")

    tracked: dict[str, Any] = deepcopy(dict(_map(prior.get("tracked"))))
    prior_lineage_anchors, prior_lineage_anchor_collisions = (
        _prior_frozen_lineage_anchors(tracked)
    )
    events: list[dict[str, Any]] = []
    current_candidate_keys: set[str] = set()

    def store_failure(
        *,
        key: str,
        existing: Mapping[str, Any],
        opportunity_id: str,
        generation_id: str,
        symbol: str,
        comparison_class: str,
        lineage_ids: list[str],
        failures: list[str],
    ) -> None:
        row = {
            **dict(existing),
            "opportunity_id": opportunity_id,
            "generation_id": generation_id,
            "symbol": symbol,
            "comparison_class": comparison_class,
            "persistent_opportunity_lineage_ids": lineage_ids,
            "identity_failures": sorted(set(failures)),
            "tracking_status": "IDENTITY_REVIEW_REQUIRED",
            "decision_authority": DECISION_AUTHORITY,
            "execution_effect": EXECUTION_EFFECT,
            "last_observed_at": _iso(now),
        }
        if not first_run and key not in tracked:
            events.append(_event("S4_IDENTITY_REVIEW_REQUIRED", row, now))
        tracked[key] = row

    for s3 in _source_rows(s3_snapshot, "rows"):
        generation_id, comparison_class, failures = _candidate_generation_id(s3)
        if not generation_id or not comparison_class:
            continue
        oid = str(s3.get("opportunity_id") or "")
        symbol = str(s3.get("symbol") or "").upper()
        key = f"{oid}|{generation_id}"
        current_candidate_keys.add(key)
        existing = deepcopy(dict(_map(tracked.get(key))))

        if oid in p4_dupes:
            failures.append("PHASE4_DUPLICATE_OPPORTUNITY_ID")
        if oid in p5_dupes:
            failures.append("PHASE5_DUPLICATE_OPPORTUNITY_ID")
        p4 = p4_by_opp.get(oid)
        lineage_ids = [str(x) for x in s3.get("persistent_opportunity_lineage_ids") or [] if x]
        if not isinstance(p4, Mapping):
            failures.append("PHASE4_OPPORTUNITY_MISSING")
            store_failure(
                key=key,
                existing=existing,
                opportunity_id=oid,
                generation_id=generation_id,
                symbol=symbol,
                comparison_class=comparison_class,
                lineage_ids=lineage_ids,
                failures=failures,
            )
            continue
        if str(p4.get("symbol") or "").upper() != symbol:
            failures.append("PHASE4_SYMBOL_MISMATCH")
        generation, gen_failures = _phase4_generation(p4, generation_id)
        failures.extend(gen_failures)
        if generation is None:
            store_failure(
                key=key,
                existing=existing,
                opportunity_id=oid,
                generation_id=generation_id,
                symbol=symbol,
                comparison_class=comparison_class,
                lineage_ids=lineage_ids,
                failures=failures,
            )
            continue

        if any(x in s2_dupes for x in lineage_ids):
            failures.append("S2_DUPLICATE_LINEAGE_ID")
        sonar_anchor = existing.get("sonar_anchor") if isinstance(existing.get("sonar_anchor"), Mapping) else None
        anchor_failures: list[str] = []
        reuse_failures: list[str] = []
        if not sonar_anchor:
            sonar_anchor, reuse_failures = _reuse_prior_lineage_anchor(
                lineage_ids=lineage_ids,
                symbol=symbol,
                prior_anchors=prior_lineage_anchors,
                collisions=prior_lineage_anchor_collisions,
            )
        if not sonar_anchor:
            sonar_anchor, live_anchor_failures = _earliest_lineage(
                lineage_ids=lineage_ids,
                s2_by_lineage=s2_by_lineage,
                bridge_by_episode=bridge_by_episode,
                anchor_events=anchor_events,
            )
            if not sonar_anchor:
                anchor_failures.extend(reuse_failures)
                anchor_failures.extend(live_anchor_failures)
        failures.extend(anchor_failures)
        if not sonar_anchor:
            store_failure(
                key=key,
                existing=existing,
                opportunity_id=oid,
                generation_id=generation_id,
                symbol=symbol,
                comparison_class=comparison_class,
                lineage_ids=lineage_ids,
                failures=failures or ["SONAR_ANCHOR_UNRESOLVED"],
            )
            continue
        episode_id = str(sonar_anchor.get("episode_id") or "")
        if episode_id in bridge_dupes:
            failures.append("BRIDGE_DUPLICATE_EPISODE_ID")

        origin = _num(generation.get("origin_reference"))
        started = _parse(generation.get("started_at"))
        anchor_price = _num(sonar_anchor.get("anchor_price"))
        if origin is None or started is None or anchor_price in (None, 0):
            failures.append("S4_TIMING_GEOMETRY_INCOMPLETE")
            store_failure(
                key=key,
                existing=existing,
                opportunity_id=oid,
                generation_id=generation_id,
                symbol=symbol,
                comparison_class=comparison_class,
                lineage_ids=lineage_ids,
                failures=failures,
            )
            continue

        generation_instance_id = _generation_instance_id(
            oid,
            generation_id,
            started,
        )
        row = {
            **existing,
            "opportunity_id": oid,
            "generation_id": generation_id,
            "generation_instance_id": generation_instance_id,
            "generation_instance_identity": "opportunity_id+generation_id+started_at",
            "symbol": symbol,
            "comparison_class": comparison_class,
            "persistent_opportunity_lineage_ids": lineage_ids,
            "sonar_anchor": dict(sonar_anchor),
            "generation_started_at": _iso(started),
            "generation_origin_reference": origin,
            "sonar_to_generation_latency_seconds": _seconds(
                sonar_anchor.get("registration_evidence_at"), started
            ),
            "move_consumed_pct_at_generation": _pct(anchor_price, origin),
            "primary_objective_plus4_price": anchor_price * (1.0 + PRIMARY_OBJECTIVE_PCT / 100.0),
            "identity_failures": sorted(set(failures)),
            "decision_authority": DECISION_AUTHORITY,
            "execution_effect": EXECUTION_EFFECT,
        }

        p5 = p5_by_opp.get(oid)
        p5_started = _parse(p5.get("generation_started_at")) if isinstance(p5, Mapping) else None
        pair_match = bool(
            isinstance(p5, Mapping)
            and str(p5.get("symbol") or "").upper() == symbol
            and str(p5.get("generation_id") or "") == generation_id
        )
        exact_p5 = bool(
            pair_match
            and p5_started is not None
            and p5_started == started
        )
        if pair_match and not exact_p5:
            failures.append("PHASE5_GENERATION_INSTANCE_MISMATCH")
            row["identity_failures"] = sorted(set(failures))
        row["phase5_exact_generation_join"] = exact_p5
        row["phase5_exact_generation_instance_join"] = exact_p5
        row["phase5_current_status"] = p5.get("entry_policy_status") if isinstance(p5, Mapping) else None
        if exact_p5:
            entry_policy_id = str(p5.get("entry_policy_id") or "") or None
            row["market_context_id"] = p5.get("market_context_id")
            row["entry_policy_id"] = entry_policy_id
            row["entry_plan_id"] = entry_policy_id
            row["entry_plan_identity_alias"] = bool(entry_policy_id)
        else:
            row["market_context_id"] = None
            row["entry_policy_id"] = None
            row["entry_plan_id"] = None
            row["entry_plan_identity_alias"] = False

        before_entryable = row.get("entryable_first_observed_at")
        before_plus4 = row.get("primary_objective_plus4_first_observed_at")
        if exact_p5:
            p5_at = _parse(p5.get("evaluated_at"))
            observed = _num(p5.get("entry_reference_observed"))
            status = str(p5.get("entry_policy_status") or "")
            if (
                not row.get("entryable_first_observed_at")
                and status == "ENTRYABLE_RESEARCH_CANDIDATE"
                and p5_at is not None
                and p5_at >= activation
                and observed is not None
            ):
                row["entryable_first_observed_at"] = _iso(p5_at)
                row["entryable_observed_price"] = observed
                row["generation_to_entryable_latency_seconds"] = _seconds(started, p5_at)
                consumed = _pct(anchor_price, observed)
                row["move_consumed_pct_at_entryable"] = consumed
                row["remaining_capture_room_to_plus4_pct"] = (
                    PRIMARY_OBJECTIVE_PCT - consumed if consumed is not None else None
                )

            entryable_at = _parse(row.get("entryable_first_observed_at"))
            target = _num(row.get("primary_objective_plus4_price"))
            if (
                entryable_at is not None
                and not row.get("primary_objective_plus4_first_observed_at")
                and p5_at is not None
                and p5_at >= entryable_at
                and observed is not None
                and target is not None
                and observed >= target
            ):
                row["primary_objective_plus4_first_observed_at"] = _iso(p5_at)
                row["entryable_to_plus4_latency_seconds"] = max(
                    0.0, (p5_at - entryable_at).total_seconds()
                )
                row["plus4_observed_price"] = observed

        if row["identity_failures"]:
            row["tracking_status"] = "IDENTITY_REVIEW_REQUIRED"
        elif row.get("primary_objective_plus4_first_observed_at"):
            row["tracking_status"] = "PLUS4_OBJECTIVE_OBSERVED"
        elif row.get("entryable_first_observed_at"):
            row["tracking_status"] = "ENTRYABLE_FORWARD_TRACKING"
        else:
            row["tracking_status"] = "WAIT_ENTRYABLE_FORWARD"

        if not first_run:
            if key not in tracked:
                events.append(_event("S4_GENERATION_TRACKING_STARTED", row, now))
            if not before_entryable and row.get("entryable_first_observed_at"):
                events.append(_event("S4_ENTRYABLE_OBSERVED", row, now))
            if not before_plus4 and row.get("primary_objective_plus4_first_observed_at"):
                events.append(_event("S4_PRIMARY_OBJECTIVE_PLUS4_OBSERVED", row, now))
        row["last_observed_at"] = _iso(now)
        tracked[key] = row

    if len(tracked) > MAX_TRACKED:
        ordered = sorted(
            tracked.items(),
            key=lambda item: str(_map(item[1]).get("last_observed_at") or ""),
            reverse=True,
        )
        tracked = dict(ordered[:MAX_TRACKED])

    rows = sorted(
        [deepcopy(dict(v)) for v in tracked.values() if isinstance(v, Mapping)],
        key=lambda x: (str(x.get("symbol") or ""), str(x.get("generation_id") or "")),
    )
    challenger_rows = [x for x in rows if x.get("comparison_class") == "S3_CHALLENGER"]
    canonical_rows = [x for x in rows if x.get("comparison_class") == "CANONICAL_COMPARISON"]
    identity_count = sum(bool(x.get("identity_failures")) for x in rows)
    current_rows = [
        tracked[key]
        for key in current_candidate_keys
        if key in tracked and isinstance(tracked[key], Mapping)
    ]
    current_identity_count = sum(
        bool(x.get("identity_failures")) for x in current_rows
    )
    retained_identity_count = max(0, identity_count - current_identity_count)
    entryable_count = sum(bool(x.get("entryable_first_observed_at")) for x in rows)
    plus4_count = sum(bool(x.get("primary_objective_plus4_first_observed_at")) for x in rows)
    plus4_context = [
        classify_plus4_snapshot_context(x) for x in rows
    ]
    already_consumed_count = plus4_context.count(
        "TARGET_ALREADY_CONSUMED_AT_ENTRYABLE"
    )
    later_with_room_count = plus4_context.count(
        "TARGET_LATER_OBSERVED_WITH_POSITIVE_ENTRY_ROOM"
    )
    unclassified_plus4_count = (
        plus4_count - already_consumed_count - later_with_room_count
    )

    summary = {
        "activation_status": "ACTIVE",
        "s3_activation_gate": gate,
        "tracked_generation_count": len(rows),
        "current_candidate_count": len(current_candidate_keys),
        "challenger_generation_count": len(challenger_rows),
        "canonical_comparison_generation_count": len(canonical_rows),
        "entryable_forward_count": entryable_count,
        "plus4_objective_observed_count": plus4_count,
        "plus4_target_already_consumed_at_entryable_count": already_consumed_count,
        "plus4_target_later_observed_with_positive_room_count": later_with_room_count,
        "plus4_target_observation_unclassified_count": unclassified_plus4_count,
        "plus4_realized_post_entry_capture_proven": False,
        "identity_failure_count": identity_count,
        "current_identity_failure_count": current_identity_count,
        "retained_identity_failure_count": retained_identity_count,
        "event_count_this_cycle": len(events),
        "verdict": (
            "IDENTITY_REVIEW_REQUIRED"
            if current_identity_count
            else "COLLECT_S4_GENERATION_ENTRYABLE_TIMING"
        ),
    }

    snapshot = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(now),
        "activation_watermark": _iso(activation),
        "summary": summary,
        "policy": dict(POLICY),
        "rows": rows,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
    }
    state = {
        "model": f"{MODEL}_STATE_V1",
        "schema_version": SCHEMA_VERSION,
        "activation_watermark": _iso(activation),
        "updated_at": _iso(now),
        "tracked": tracked,
        "policy": dict(POLICY),
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
    }
    return snapshot, state, events


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "PRIMARY_OBJECTIVE_PCT",
    "build_s4_snapshot",
]
