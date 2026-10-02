from __future__ import annotations

"""Forward-only Sonar -> BS conversion attribution.

This module is research/evidence only. It consumes already-persisted SEB and
Unified-BS/PAPER artifacts. It makes no market request, does not tune thresholds,
and cannot mutate BS, READY, PAPER, Telegram, BE, or LIVE execution.

Production cohort semantics are intentionally forward-only:
- a new P1.5 activation watermark is frozen on first run;
- only Early-Evidence episodes first surfaced by the bridge at/after that
  watermark can enter the cohort;
- the cohort is bounded;
- historical fixtures may be tested separately but never backfilled as forward
  evidence.
"""

from collections import Counter
from copy import deepcopy
from datetime import UTC, datetime
from typing import Any, Mapping, Sequence

MODEL = "SPOT_V4_SONAR_BS_CONVERSION_ATTRIBUTION_V1"
SCHEMA_VERSION = "1.0.0"

DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"

MAX_COHORT_SIZE = 60
MIN_REVIEW_RESOLVED_6H = 30

BRIDGE_MODEL = "SPOT_V4_EARLY_EVIDENCE_BRIDGE_V1"
BRIDGE_SCHEMA = "1.1.0"
FORWARD_STATE_MODEL = "SPOT_V4_EARLY_EVIDENCE_FORWARD_VALIDATION_V1_STATE"
ENTRY_MODEL = "SPOT_V4_FINAL_ENTRY_POLICY_RESEARCH_V1"
QUALIFICATION_MODEL = "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1"
READY_MODEL = "SPOT_V4_CANONICAL_BS_PLAN_READY_V1"

SONAR_STAGES = ("BUILDING", "ARMED", "IGNITION", "EARLY_ARMED")
SONAR_STAGE_RANK = {
    "NORMAL": 0,
    "BUILDING": 1,
    "ARMED": 2,
    "IGNITION": 3,
    "EARLY_ARMED": 4,
}

ENTRYABLE = "ENTRYABLE_RESEARCH_CANDIDATE"
QUALIFIED = "QUALIFIED_RESEARCH_CANDIDATE"
CANONICAL_READY = "CANONICAL_READY"

ATTRIBUTION_RANK = {
    "SONAR_ONLY": 0,
    "OPPORTUNITY_NO_GENERATION": 1,
    "GENERATION_NOT_ENTRYABLE": 2,
    "ENTRYABLE_NOT_QUALIFIED": 3,
    "QUALIFIED_NOT_READY": 4,
    "CANONICAL_READY_NO_PAPER_OBSERVED": 5,
    "READY_PAPER_SUPPRESSED": 6,
    "PAPER_ADMITTED": 7,
}


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _rows(snapshot: Mapping[str, Any] | None) -> list[Mapping[str, Any]]:
    source = _map(snapshot)
    for key in ("contexts", "rows"):
        value = source.get(key)
        if isinstance(value, list):
            return [row for row in value if isinstance(row, Mapping)]
    return []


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


def _float(value: Any) -> float | None:
    try:
        if value in (None, ""):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _pct(num: int, den: int) -> float | None:
    return round(100.0 * num / den, 6) if den else None


def _minutes(start: Any, end: Any) -> float | None:
    left = _parse(start)
    right = _parse(end)
    if left is None or right is None or right < left:
        return None
    return round((right - left).total_seconds() / 60.0, 6)


def _validate_source(
    source: Mapping[str, Any] | None,
    *,
    expected_model: str,
    error: str,
) -> Mapping[str, Any]:
    value = _map(source)
    if value.get("model") != expected_model:
        raise ValueError(error)
    return value


def _exact_index(snapshot: Mapping[str, Any] | None) -> dict[tuple[str, str, str], Mapping[str, Any]]:
    result: dict[tuple[str, str, str], Mapping[str, Any]] = {}
    duplicate: set[tuple[str, str, str]] = set()
    for row in _rows(snapshot):
        symbol = str(row.get("symbol") or "").upper()
        oid = str(row.get("opportunity_id") or "")
        gid = str(row.get("generation_id") or "")
        if not symbol or not oid or not gid:
            continue
        key = (symbol, oid, gid)
        if key in result:
            duplicate.add(key)
            continue
        result[key] = row
    for key in duplicate:
        result.pop(key, None)
    return result


def _forward_index(state: Mapping[str, Any] | None) -> dict[str, Mapping[str, Any]]:
    source = _validate_source(
        state,
        expected_model=FORWARD_STATE_MODEL,
        error="P1_5_FORWARD_STATE_MODEL_MISMATCH",
    )
    result: dict[str, Mapping[str, Any]] = {}
    for key, row in _map(source.get("registrations")).items():
        if not isinstance(row, Mapping):
            continue
        identity = str(row.get("registration_identity") or key)
        if identity:
            result[identity] = row
    return result


def _paper_indexes(
    paper_status: Mapping[str, Any] | None,
    paper_signal_files: Mapping[str, Mapping[str, Any]] | None,
) -> tuple[dict[str, Mapping[str, Any]], dict[str, Mapping[str, Any]]]:
    status = _map(paper_status)
    admitted: dict[str, Mapping[str, Any]] = {}

    for sid, row in _map(paper_signal_files).items():
        if isinstance(row, Mapping):
            signal_id = str(row.get("canonical_signal_id") or row.get("signal_id") or sid)
            if signal_id:
                admitted[signal_id] = row

    for key in ("active_signals", "terminal_signals"):
        for row in status.get(key) or []:
            if not isinstance(row, Mapping):
                continue
            signal_id = str(row.get("canonical_signal_id") or row.get("signal_id") or "")
            if signal_id and signal_id not in admitted:
                admitted[signal_id] = row

    rejected: dict[str, Mapping[str, Any]] = {}
    for row in status.get("rejected") or []:
        if not isinstance(row, Mapping):
            continue
        signal_id = str(row.get("signal_id") or "")
        if signal_id:
            rejected[signal_id] = row
    return admitted, rejected


def _reason_codes(row: Mapping[str, Any] | None) -> list[str]:
    source = _map(row)
    raw = source.get("reason_codes")
    if not isinstance(raw, list):
        raw = source.get("reasons")
    if not isinstance(raw, list):
        return []
    return [str(value) for value in raw if value not in (None, "")]


def _bridge_episodes(snapshot: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    episodes = snapshot.get("episodes")
    if not isinstance(episodes, list):
        return []
    return [row for row in episodes if isinstance(row, Mapping)]


def _qualifying_sonar_state(episode: Mapping[str, Any]) -> str | None:
    current = str(_map(episode.get("internal_current_state")).get("sonar_state") or "").upper()
    if current in SONAR_STAGES:
        return current
    peak = str(episode.get("internal_peak_state") or "").upper()
    if peak in SONAR_STAGES:
        return peak
    return None


def _new_registration(
    episode: Mapping[str, Any],
    *,
    activation: datetime,
    now: datetime,
) -> dict[str, Any] | None:
    episode_id = str(episode.get("episode_id") or "")
    symbol = str(episode.get("symbol") or "").upper()
    bridge_first = _parse(episode.get("bridge_first_seen_at"))
    sonar_state = _qualifying_sonar_state(episode)
    if not episode_id or not symbol or bridge_first is None or sonar_state is None:
        return None
    if bridge_first < activation:
        return None

    identity = f"{episode_id}|{symbol}"
    return {
        "registration_identity": identity,
        "episode_id": episode_id,
        "symbol": symbol,
        "activation_watermark": _iso(activation),
        "registered_at": _iso(now),
        "bridge_first_seen_at": _iso(bridge_first),
        "external_first_seen_at": episode.get("external_first_seen_at"),
        "external_persistent_at_registration": bool(
            _map(episode.get("external_persistence")).get("persistent")
        ),
        "first_sonar_forward_at": _iso(now),
        "first_sonar_state": sonar_state,
        "sonar_states_seen": [sonar_state],
        "sonar_stage_first_seen_forward_at": {sonar_state: _iso(now)},
        "highest_sonar_state_forward": sonar_state,
        "highest_sonar_rank_forward": SONAR_STAGE_RANK.get(sonar_state, 0),
        "first_opportunity_seen_forward_at": None,
        "first_generation_seen_forward_at": None,
        "opportunity_ids_seen": [],
        "generation_ids_seen": [],
        "chains": {},
        "current_chain_id": None,
        "current_chain_attribution_state": "SONAR_ONLY",
        "furthest_attribution_state": "SONAR_ONLY",
        "resolved_6h_attribution_state": None,
        "resolved_6h_attribution_at": None,
        "outcome": {
            "source_model": "SPOT_V4_EARLY_EVIDENCE_FORWARD_VALIDATION_V1",
            "reference": "SEB_EXTERNAL_EPISODE_ANCHOR",
            "anchor_price": None,
            "resolved_6h": False,
            "mfe_pct": None,
            "mae_pct": None,
            "first_plus4_at": None,
            "first_plus8_at": None,
            "time_to_plus4_min": None,
            "time_to_plus8_min": None,
            "plus4_within_6h": False,
            "plus8_within_6h": False,
        },
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "automatic_promotion": False,
    }


def _update_sonar(row: dict[str, Any], episode: Mapping[str, Any], now: datetime) -> None:
    state = _qualifying_sonar_state(episode)
    if state is None:
        return
    firsts = row.setdefault("sonar_stage_first_seen_forward_at", {})
    seen = row.setdefault("sonar_states_seen", [])
    if state not in seen:
        seen.append(state)
    if state not in firsts:
        firsts[state] = _iso(now)
    rank = SONAR_STAGE_RANK.get(state, 0)
    if rank > int(row.get("highest_sonar_rank_forward") or 0):
        row["highest_sonar_rank_forward"] = rank
        row["highest_sonar_state_forward"] = state


def _sync_outcome(row: dict[str, Any], forward: Mapping[str, Any] | None) -> None:
    if not isinstance(forward, Mapping):
        return
    outcome = row.setdefault("outcome", {})
    outcome.update(
        {
            "anchor_price": _float(forward.get("anchor_price")),
            "resolved_6h": bool(forward.get("resolved_6h")),
            "mfe_pct": _float(forward.get("max_return_pct")),
            "mae_pct": _float(forward.get("min_return_pct")),
            "first_plus4_at": forward.get("first_plus4_at"),
            "first_plus8_at": forward.get("first_plus8_at"),
            "time_to_plus4_min": _float(forward.get("time_to_plus4_min")),
            "time_to_plus8_min": _float(forward.get("time_to_plus8_min")),
            "plus4_within_6h": bool(forward.get("detected_then_plus4_6h")),
            "plus8_within_6h": bool(forward.get("detected_then_plus8_6h")),
        }
    )


def _chain_id(oid: str, gid: str | None) -> str:
    return f"{oid}|{gid or 'NO_GENERATION'}"


def _paper_exact_match(
    paper: Mapping[str, Any],
    *,
    symbol: str,
    oid: str,
    gid: str,
) -> bool:
    paper_symbol = str(paper.get("symbol") or "").upper()
    paper_oid = str(paper.get("opportunity_id") or "")
    paper_gid = str(paper.get("generation_id") or "")
    if paper_symbol and paper_symbol != symbol:
        return False
    if paper_oid and paper_oid != oid:
        return False
    if paper_gid and paper_gid != gid:
        return False
    return True


def _update_chain(
    row: dict[str, Any],
    episode: Mapping[str, Any],
    *,
    entry_index: Mapping[tuple[str, str, str], Mapping[str, Any]],
    qualification_index: Mapping[tuple[str, str, str], Mapping[str, Any]],
    ready_index: Mapping[tuple[str, str, str], Mapping[str, Any]],
    paper_admitted: Mapping[str, Mapping[str, Any]],
    paper_rejected: Mapping[str, Mapping[str, Any]],
    now: datetime,
) -> None:
    oid = str(episode.get("current_opportunity_id") or "")
    if not oid:
        row["current_chain_id"] = None
        row["current_chain_attribution_state"] = "SONAR_ONLY"
        row["furthest_attribution_state"] = _attribution_state(row)
        return

    gid = str(episode.get("current_generation_id") or "")
    chain_id = _chain_id(oid, gid or None)
    chains = row.setdefault("chains", {})
    chain = chains.get(chain_id)
    if not isinstance(chain, dict):
        chain = {
            "chain_id": chain_id,
            "symbol": row.get("symbol"),
            "opportunity_id": oid,
            "generation_id": gid or None,
            "first_seen_forward_at": _iso(now),
            "last_seen_forward_at": _iso(now),
            "generation_first_seen_forward_at": _iso(now) if gid else None,
            "entryable_first_seen_forward_at": None,
            "qualified_first_seen_forward_at": None,
            "canonical_ready_first_seen_forward_at": None,
            "paper_admitted_first_seen_forward_at": None,
            "paper_suppressed_first_seen_forward_at": None,
            "entry_policy_status": None,
            "entry_reason_codes": [],
            "qualification_status": None,
            "qualification_reason_codes": [],
            "owner_conflict": None,
            "plan_status": None,
            "signal_id": None,
            "paper_state": None,
            "paper_admitted_at": None,
            "paper_fill_at": None,
            "paper_suppression_reasons": [],
            "identity_policy": "EXACT_SYMBOL_OPPORTUNITY_GENERATION",
            "symbol_only_join": False,
        }
        chains[chain_id] = chain
    else:
        chain["last_seen_forward_at"] = _iso(now)

    if oid not in row.setdefault("opportunity_ids_seen", []):
        row["opportunity_ids_seen"].append(oid)
    if not row.get("first_opportunity_seen_forward_at"):
        row["first_opportunity_seen_forward_at"] = _iso(now)

    if gid:
        if gid not in row.setdefault("generation_ids_seen", []):
            row["generation_ids_seen"].append(gid)
        if not row.get("first_generation_seen_forward_at"):
            row["first_generation_seen_forward_at"] = _iso(now)

        key = (str(row.get("symbol") or "").upper(), oid, gid)
        entry = entry_index.get(key)
        if entry is not None:
            status = str(entry.get("entry_policy_status") or "") or None
            chain["entry_policy_status"] = status
            chain["entry_reason_codes"] = _reason_codes(entry)
            chain["entry_source_evaluated_at"] = entry.get("evaluated_at")
            if status == ENTRYABLE and not chain.get("entryable_first_seen_forward_at"):
                chain["entryable_first_seen_forward_at"] = _iso(now)

        qualification = qualification_index.get(key)
        if qualification is not None:
            status = str(qualification.get("qualification_status") or "") or None
            chain["qualification_status"] = status
            chain["qualification_reason_codes"] = _reason_codes(qualification)
            chain["owner_conflict"] = qualification.get("owner_conflict")
            chain["qualification_source_evaluated_at"] = qualification.get("evaluated_at")
            if status == QUALIFIED and not chain.get("qualified_first_seen_forward_at"):
                chain["qualified_first_seen_forward_at"] = _iso(now)

        ready = ready_index.get(key)
        if ready is not None:
            plan_status = str(ready.get("plan_status") or "") or None
            chain["plan_status"] = plan_status
            chain["ready_reason_codes"] = _reason_codes(ready)
            chain["ready_source_evaluated_at"] = ready.get("evaluated_at")
            signal_id = str(ready.get("signal_id") or "") or None
            if signal_id:
                chain["signal_id"] = signal_id
            is_ready = bool(ready.get("canonical_ready")) and plan_status == CANONICAL_READY
            if is_ready and not chain.get("canonical_ready_first_seen_forward_at"):
                chain["canonical_ready_first_seen_forward_at"] = _iso(now)
                chain["canonical_ready_source_at"] = ready.get("ready_at") or ready.get("decision_at")

            if is_ready and signal_id:
                paper = paper_admitted.get(signal_id)
                if paper is not None and _paper_exact_match(
                    paper, symbol=key[0], oid=oid, gid=gid
                ):
                    if not chain.get("paper_admitted_first_seen_forward_at"):
                        chain["paper_admitted_first_seen_forward_at"] = _iso(now)
                    chain["paper_state"] = (
                        paper.get("position_state") or paper.get("state") or "ADMITTED"
                    )
                    chain["paper_admitted_at"] = paper.get("admitted_at")
                    chain["paper_fill_at"] = paper.get("fill_at")
                else:
                    rejected = paper_rejected.get(signal_id)
                    if rejected is not None:
                        if not chain.get("paper_suppressed_first_seen_forward_at"):
                            chain["paper_suppressed_first_seen_forward_at"] = _iso(now)
                        chain["paper_state"] = "SUPPRESSED"
                        chain["paper_suppression_reasons"] = _reason_codes(rejected)

    row["current_chain_id"] = chain_id
    row["current_chain_attribution_state"] = _chain_state(chain)
    row["furthest_attribution_state"] = _attribution_state(row)
    _update_latencies(row)


def _chain_state(chain: Mapping[str, Any]) -> str:
    if chain.get("paper_admitted_first_seen_forward_at"):
        return "PAPER_ADMITTED"
    if chain.get("canonical_ready_first_seen_forward_at"):
        if chain.get("paper_suppressed_first_seen_forward_at"):
            return "READY_PAPER_SUPPRESSED"
        return "CANONICAL_READY_NO_PAPER_OBSERVED"
    if chain.get("qualified_first_seen_forward_at"):
        return "QUALIFIED_NOT_READY"
    if chain.get("entryable_first_seen_forward_at"):
        return "ENTRYABLE_NOT_QUALIFIED"
    if chain.get("generation_id"):
        return "GENERATION_NOT_ENTRYABLE"
    return "OPPORTUNITY_NO_GENERATION"


def _attribution_state(row: Mapping[str, Any]) -> str:
    states = [_chain_state(chain) for chain in _map(row.get("chains")).values()]
    if not states:
        return "SONAR_ONLY"
    return max(states, key=lambda value: ATTRIBUTION_RANK.get(value, -1))


def _update_latencies(row: dict[str, Any]) -> None:
    sonar_at = row.get("first_sonar_forward_at")
    firsts = _map(row.get("sonar_stage_first_seen_forward_at"))
    armed_at = firsts.get("ARMED") or firsts.get("EARLY_ARMED")
    for chain in _map(row.get("chains")).values():
        if not isinstance(chain, dict):
            continue
        chain["latency_from_first_sonar_min"] = {
            "opportunity": _minutes(sonar_at, chain.get("first_seen_forward_at")),
            "generation": _minutes(sonar_at, chain.get("generation_first_seen_forward_at")),
            "entryable": _minutes(sonar_at, chain.get("entryable_first_seen_forward_at")),
            "qualified": _minutes(sonar_at, chain.get("qualified_first_seen_forward_at")),
            "canonical_ready": _minutes(
                sonar_at, chain.get("canonical_ready_first_seen_forward_at")
            ),
            "paper_admitted": _minutes(
                sonar_at, chain.get("paper_admitted_first_seen_forward_at")
            ),
        }
        chain["latency_from_armed_min"] = {
            "generation": _minutes(armed_at, chain.get("generation_first_seen_forward_at")),
            "entryable": _minutes(armed_at, chain.get("entryable_first_seen_forward_at")),
            "qualified": _minutes(armed_at, chain.get("qualified_first_seen_forward_at")),
            "canonical_ready": _minutes(
                armed_at, chain.get("canonical_ready_first_seen_forward_at")
            ),
            "paper_admitted": _minutes(
                armed_at, chain.get("paper_admitted_first_seen_forward_at")
            ),
        }


def _freeze_resolution_attribution(row: dict[str, Any], now: datetime) -> None:
    outcome = _map(row.get("outcome"))
    if outcome.get("resolved_6h") is not True:
        return
    if not row.get("resolved_6h_attribution_state"):
        row["resolved_6h_attribution_state"] = row.get("furthest_attribution_state")
        row["resolved_6h_attribution_at"] = _iso(now)


def _snapshot_row(row: Mapping[str, Any]) -> dict[str, Any]:
    result = deepcopy(dict(row))
    chains = _map(result.get("chains"))
    result["chains"] = sorted(
        [dict(value) for value in chains.values() if isinstance(value, Mapping)],
        key=lambda value: (
            str(value.get("first_seen_forward_at") or ""),
            str(value.get("chain_id") or ""),
        ),
    )
    return result


def _summary(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    resolved = [row for row in rows if _map(row.get("outcome")).get("resolved_6h") is True]
    states = Counter(str(row.get("furthest_attribution_state") or "UNKNOWN") for row in rows)
    frozen_states = Counter(
        str(row.get("resolved_6h_attribution_state") or "UNRESOLVED")
        for row in rows
    )

    def any_chain(row: Mapping[str, Any], field: str) -> bool:
        return any(
            bool(_map(chain).get(field))
            for chain in _map(row.get("chains")).values()
        )

    plus4 = sum(bool(_map(row.get("outcome")).get("plus4_within_6h")) for row in resolved)
    plus8 = sum(bool(_map(row.get("outcome")).get("plus8_within_6h")) for row in resolved)
    review_ready = len(resolved) >= MIN_REVIEW_RESOLVED_6H

    return {
        "cohort_count": len(rows),
        "cohort_max": MAX_COHORT_SIZE,
        "cohort_full": len(rows) >= MAX_COHORT_SIZE,
        "resolved_6h_count": len(resolved),
        "review_min_resolved_6h": MIN_REVIEW_RESOLVED_6H,
        "review_sample_sufficient": review_ready,
        "opportunity_seen_count": sum(bool(row.get("opportunity_ids_seen")) for row in rows),
        "generation_seen_count": sum(bool(row.get("generation_ids_seen")) for row in rows),
        "entryable_seen_count": sum(any_chain(row, "entryable_first_seen_forward_at") for row in rows),
        "qualified_seen_count": sum(any_chain(row, "qualified_first_seen_forward_at") for row in rows),
        "canonical_ready_seen_count": sum(
            any_chain(row, "canonical_ready_first_seen_forward_at") for row in rows
        ),
        "paper_admitted_seen_count": sum(
            any_chain(row, "paper_admitted_first_seen_forward_at") for row in rows
        ),
        "paper_suppressed_seen_count": sum(
            any_chain(row, "paper_suppressed_first_seen_forward_at") for row in rows
        ),
        "plus4_within_6h_count": plus4,
        "plus4_within_6h_rate": _pct(plus4, len(resolved)),
        "plus8_within_6h_count": plus8,
        "plus8_within_6h_rate": _pct(plus8, len(resolved)),
        "furthest_attribution_states": dict(sorted(states.items())),
        "resolved_6h_attribution_states": dict(sorted(frozen_states.items())),
        "opportunity_rebind_episode_count": sum(
            len(row.get("opportunity_ids_seen") or []) > 1 for row in rows
        ),
        "generation_rebind_episode_count": sum(
            len(row.get("generation_ids_seen") or []) > 1 for row in rows
        ),
        "verdict": (
            "READY_FOR_MANUAL_CONVERSION_REVIEW"
            if review_ready
            else "WAIT_FORWARD_SAMPLE"
        ),
        "automatic_promotion": False,
    }


def build_conversion_snapshot(
    *,
    bridge_snapshot: Mapping[str, Any],
    forward_state: Mapping[str, Any],
    entry_snapshot: Mapping[str, Any],
    qualification_snapshot: Mapping[str, Any],
    ready_snapshot: Mapping[str, Any],
    paper_status: Mapping[str, Any] | None = None,
    paper_signal_files: Mapping[str, Mapping[str, Any]] | None = None,
    prior_state: Mapping[str, Any] | None = None,
    evaluated_at: datetime | None = None,
) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    now = evaluated_at or datetime.now(UTC)
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)
    now = now.astimezone(UTC)

    bridge = _validate_source(
        bridge_snapshot,
        expected_model=BRIDGE_MODEL,
        error="P1_5_BRIDGE_MODEL_MISMATCH",
    )
    if str(bridge.get("schema_version") or "") != BRIDGE_SCHEMA:
        raise ValueError("P1_5_BRIDGE_SCHEMA_MISMATCH")
    _validate_source(
        entry_snapshot,
        expected_model=ENTRY_MODEL,
        error="P1_5_ENTRY_MODEL_MISMATCH",
    )
    _validate_source(
        qualification_snapshot,
        expected_model=QUALIFICATION_MODEL,
        error="P1_5_QUALIFICATION_MODEL_MISMATCH",
    )
    _validate_source(
        ready_snapshot,
        expected_model=READY_MODEL,
        error="P1_5_READY_MODEL_MISMATCH",
    )

    prior = deepcopy(dict(prior_state or {}))
    if prior and prior.get("model") not in (None, f"{MODEL}_STATE"):
        raise ValueError("P1_5_PRIOR_STATE_MODEL_MISMATCH")
    inherited_activation = _parse(prior.get("activation_watermark"))
    activation = inherited_activation or now

    registrations = {
        str(key): dict(value)
        for key, value in _map(prior.get("registrations")).items()
        if isinstance(value, Mapping)
    }

    forward_index = _forward_index(forward_state)
    entry_index = _exact_index(entry_snapshot)
    qualification_index = _exact_index(qualification_snapshot)
    ready_index = _exact_index(ready_snapshot)
    paper_admitted, paper_rejected = _paper_indexes(paper_status, paper_signal_files)

    events: list[dict[str, Any]] = []
    bridge_episodes = sorted(
        _bridge_episodes(bridge),
        key=lambda episode: (
            str(episode.get("bridge_first_seen_at") or ""),
            str(episode.get("episode_id") or ""),
        ),
    )

    for episode in bridge_episodes:
        if len(registrations) >= MAX_COHORT_SIZE:
            break
        episode_id = str(episode.get("episode_id") or "")
        symbol = str(episode.get("symbol") or "").upper()
        identity = f"{episode_id}|{symbol}"
        if identity in registrations:
            continue
        row = _new_registration(episode, activation=activation, now=now)
        if row is None:
            continue
        registrations[identity] = row
        events.append(
            {
                "model": f"{MODEL}_EVENT",
                "schema_version": SCHEMA_VERSION,
                "event": "CONVERSION_EPISODE_REGISTERED",
                "observed_at": _iso(now),
                "registration_identity": identity,
                "episode_id": episode_id,
                "symbol": symbol,
                "decision_authority": DECISION_AUTHORITY,
                "execution_effect": EXECUTION_EFFECT,
            }
        )

    bridge_index = {
        f"{str(ep.get('episode_id') or '')}|{str(ep.get('symbol') or '').upper()}": ep
        for ep in bridge_episodes
        if ep.get("episode_id") and ep.get("symbol")
    }

    for identity, row in registrations.items():
        before = str(row.get("furthest_attribution_state") or "SONAR_ONLY")
        episode = bridge_index.get(identity)
        if episode is not None:
            _update_sonar(row, episode, now)
            _update_chain(
                row,
                episode,
                entry_index=entry_index,
                qualification_index=qualification_index,
                ready_index=ready_index,
                paper_admitted=paper_admitted,
                paper_rejected=paper_rejected,
                now=now,
            )
        _sync_outcome(row, forward_index.get(identity))
        _freeze_resolution_attribution(row, now)
        after = str(row.get("furthest_attribution_state") or "SONAR_ONLY")
        if after != before:
            events.append(
                {
                    "model": f"{MODEL}_EVENT",
                    "schema_version": SCHEMA_VERSION,
                    "event": "ATTRIBUTION_STAGE_CHANGED",
                    "observed_at": _iso(now),
                    "registration_identity": identity,
                    "episode_id": row.get("episode_id"),
                    "symbol": row.get("symbol"),
                    "from": before,
                    "to": after,
                    "decision_authority": DECISION_AUTHORITY,
                    "execution_effect": EXECUTION_EFFECT,
                }
            )

    state_rows = sorted(
        registrations.values(),
        key=lambda row: (
            str(row.get("registered_at") or ""),
            str(row.get("registration_identity") or ""),
        ),
    )
    snapshot_rows = [_snapshot_row(row) for row in state_rows]
    summary = _summary(state_rows)

    snapshot = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(now),
        "activation_watermark": _iso(activation),
        "policy": {
            "forward_only": True,
            "historical_backfill_as_forward": False,
            "registration_source": BRIDGE_MODEL,
            "registration_rule": (
                "bridge_first_seen_at >= activation_watermark "
                "AND causal internal Sonar stage observed"
            ),
            "cohort_max": MAX_COHORT_SIZE,
            "review_min_resolved_6h": MIN_REVIEW_RESOLVED_6H,
            "identity": "early_evidence_episode + exact opportunity + exact generation",
            "symbol_only_join": False,
            "market_request": False,
            "outcome_source": "existing SEB forward-validation registration",
            "paper_binding": "canonical signal_id; exact opportunity/generation when present",
            "automatic_promotion": False,
        },
        "summary": summary,
        "rows": snapshot_rows,
        "authority": {
            "decision_authority": DECISION_AUTHORITY,
            "execution_effect": EXECUTION_EFFECT,
            "changes_sonar_threshold": False,
            "changes_admission": False,
            "changes_strategy": False,
            "changes_entry": False,
            "changes_qualification": False,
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
    "MAX_COHORT_SIZE",
    "MIN_REVIEW_RESOLVED_6H",
    "build_conversion_snapshot",
]
