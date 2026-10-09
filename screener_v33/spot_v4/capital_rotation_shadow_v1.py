from __future__ import annotations

"""Capital Rotation V1 shadow read-model composition.

The output is purpose-built for observability/UI. Rotation scores are computed
from upstream evidence only. Existing Fast Qualification and Sonar Entry
Decision are attached as downstream status, never fed back into scoring.
"""

from datetime import UTC, datetime
from typing import Any, Mapping

from .capital_rotation_scoring_v1 import build_scored_snapshot

MODEL = "SPOT_V4_CAPITAL_ROTATION_SHADOW_V1"
SCHEMA_VERSION = "1.8.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _index_rows(payload: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    return {
        str(row.get("symbol") or "").upper(): row
        for row in (payload.get("rows") or [])
        if isinstance(row, Mapping) and str(row.get("symbol") or "")
    }


def _live_rows(live_context: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    raw = live_context.get("rows")
    if isinstance(raw, Mapping):
        return {
            str(symbol).upper(): row
            for symbol, row in raw.items()
            if isinstance(row, Mapping)
        }
    return {}


def _memory_index(memory: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    return _index_rows(memory)


def _sector_index(sector_map: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    return {
        str(row.get("sector_id") or ""): row
        for row in (sector_map.get("sectors") or [])
        if isinstance(row, Mapping) and str(row.get("sector_id") or "")
    }


def _candidate_health(
    *,
    memory_row: Mapping[str, Any],
    live_row: Mapping[str, Any],
    score_row: Mapping[str, Any],
) -> str:
    if not memory_row:
        return "NO_HISTORY"
    age = live_row.get("age_seconds")
    try:
        age_s = float(age) if age is not None else None
    except (TypeError, ValueError):
        age_s = None
    if age_s is None:
        return "HISTORICAL_ONLY"
    if age_s > 900:
        return "STALE_LIVE"
    confidence = str(_map(score_row.get("scores")).get("confidence") or "").upper()
    if confidence == "LOW":
        return "LOW_CONFIDENCE"
    return "FRESH"


def build_shadow_snapshot(
    *,
    memory_snapshot: Mapping[str, Any],
    sector_map: Mapping[str, Any],
    live_context: Mapping[str, Any],
    fast_qualification: Mapping[str, Any] | None = None,
    entry_decision: Mapping[str, Any] | None = None,
    evaluated_at: datetime | None = None,
) -> dict[str, Any]:
    live_by_symbol = _live_rows(live_context)
    scored = build_scored_snapshot(
        memory_snapshot,
        sector_map,
        live_by_symbol=live_by_symbol,
    )
    memory_idx = _memory_index(memory_snapshot)
    sector_idx = _sector_index(sector_map)
    qualification_idx = _index_rows(fast_qualification or {})
    entry_idx = _index_rows(entry_decision or {})

    candidates: list[dict[str, Any]] = []
    for score_row in scored.get("candidates") or []:
        if not isinstance(score_row, Mapping):
            continue
        symbol = str(score_row.get("symbol") or "").upper()
        sector_id = str(score_row.get("sector_id") or "")
        memory_row = memory_idx.get(symbol) or {}
        live_row = live_by_symbol.get(symbol) or {}
        qualification_row = qualification_idx.get(symbol) or {}
        entry_row = entry_idx.get(symbol) or {}

        downstream_action = entry_row.get("action")
        downstream_actionable = entry_row.get("actionable_entry_shadow")
        if not entry_row and qualification_row:
            downstream_action = qualification_row.get("qualification_status")
            downstream_actionable = False

        candidate = {
            **dict(score_row),
            "history": _map(memory_row.get("history")),
            "relative_strength_history": _map(memory_row.get("relative_strength")),
            "latest_close": memory_row.get("latest_close"),
            "latest_close_source_at": memory_row.get("latest_close_source_at"),
            "live_context": dict(live_row),
            "sector": {
                "sector_id": sector_id,
                "label": (sector_idx.get(sector_id) or {}).get("label"),
                "sector_state": (sector_idx.get(sector_id) or {}).get("sector_state"),
                "sector_strength_score": (
                    sector_idx.get(sector_id) or {}
                ).get("sector_strength_score"),
                "sector_coverage": (
                    sector_idx.get(sector_id) or {}
                ).get("sector_coverage"),
                "small_n_confidence": (sector_idx.get(sector_id) or {}).get("small_n_confidence"),
                "effective_observed_n": (sector_idx.get(sector_id) or {}).get("effective_observed_n"),
                "sample_coverage": (sector_idx.get(sector_id) or {}).get("sample_coverage"),
                "shrinkage_reference": (sector_idx.get(sector_id) or {}).get("shrinkage_reference"),
                "normalization_mode": (sector_idx.get(sector_id) or {}).get("normalization_mode"),
            },
            "downstream": {
                "fast_qualification_available": bool(qualification_row),
                "qualification_status": qualification_row.get("qualification_status"),
                "entry_decision_available": bool(entry_row),
                "action": downstream_action,
                "actionable_entry_shadow": bool(downstream_actionable),
                "decision_id": entry_row.get("decision_id"),
                "decision_lane": entry_row.get("decision_lane"),
                "entry_mode": entry_row.get("entry_mode"),
                "reason_codes": list(
                    entry_row.get("reason_codes")
                    or qualification_row.get("reason_codes")
                    or []
                ),
                "source_model": (
                    entry_decision.get("model")
                    if entry_row and entry_decision
                    else fast_qualification.get("model")
                    if qualification_row and fast_qualification
                    else None
                ),
            },
            "health": _candidate_health(
                memory_row=memory_row,
                live_row=live_row,
                score_row=score_row,
            ),
            "decision_authority": DECISION_AUTHORITY,
            "execution_effect": EXECUTION_EFFECT,
        }
        candidates.append(candidate)

    # preserve canonical score ordering from build_scored_snapshot.
    state_counts: dict[str, int] = {}
    health_counts: dict[str, int] = {}
    downstream_counts: dict[str, int] = {}
    for row in candidates:
        state = str(row.get("rotation_state") or "UNKNOWN")
        health = str(row.get("health") or "UNKNOWN")
        action = str(_map(row.get("downstream")).get("action") or "NO_DECISION")
        state_counts[state] = state_counts.get(state, 0) + 1
        health_counts[health] = health_counts.get(health, 0) + 1
        downstream_counts[action] = downstream_counts.get(action, 0) + 1

    sectors = list(sector_map.get("sectors") or [])
    sectors_sorted = sorted(
        (row for row in sectors if isinstance(row, Mapping)),
        key=lambda row: (
            -float(row.get("sector_strength_score") or 0.0),
            str(row.get("sector_id") or ""),
        ),
    )
    now = (evaluated_at or datetime.now(UTC)).astimezone(UTC)

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": now.isoformat().replace("+00:00", "Z"),
        "source": {
            "memory_model": memory_snapshot.get("model"),
            "memory_snapshot_at": memory_snapshot.get("snapshot_at"),
            "sector_model": sector_map.get("model"),
            "live_context_model": live_context.get("model"),
            "fast_qualification_model": (
                (fast_qualification or {}).get("model")
            ),
            "entry_decision_model": (entry_decision or {}).get("model"),
            "taxonomy_version": sector_map.get("taxonomy_version"),
            "taxonomy_mode": sector_map.get("taxonomy_mode"),
        },
        "authority": {
            "decision_authority": DECISION_AUTHORITY,
            "execution_effect": EXECUTION_EFFECT,
            "ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
            "rotation_score_is_entry_authority": False,
            "downstream_decision_is_display_only": True,
        },
        "counts": {
            "candidates": len(candidates),
            "sectors": len(sectors_sorted),
            "classified_active_symbols": (
                sector_map.get("counts") or {}
            ).get("classified_active_symbols"),
            "unclassified_active_symbols": (
                sector_map.get("counts") or {}
            ).get("unclassified_active_symbols"),
            "states": dict(sorted(state_counts.items())),
            "health": dict(sorted(health_counts.items())),
            "downstream": dict(sorted(downstream_counts.items())),
        },
        "taxonomy_declared_exhaustive": sector_map.get(
            "taxonomy_declared_exhaustive"
        ),
        "taxonomy_exhaustive": sector_map.get("taxonomy_exhaustive"),
        "taxonomy_exhaustive_invalidated_by_unclassified": sector_map.get(
            "taxonomy_exhaustive_invalidated_by_unclassified"
        ),
        "taxonomy_coverage_state": sector_map.get("taxonomy_coverage_state"),
        "taxonomy_coverage_pct": sector_map.get("taxonomy_coverage_pct"),
        "promotion_eligible": sector_map.get("promotion_eligible"),
        "promotion_blocked_reason": sector_map.get("promotion_blocked_reason"),
        "sectors": sectors_sorted,
        "alt_universe_benchmark": sector_map.get("alt_universe_benchmark"),
        "breadth_velocity_semantics": sector_map.get("breadth_velocity_semantics"),
        "candidates": candidates,
        "unclassified_symbols": list(
            sector_map.get("unclassified_symbols") or []
        ),
    }


def project_ui_files(snapshot: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    candidates = list(snapshot.get("candidates") or [])
    sectors = list(snapshot.get("sectors") or [])

    # Existing evidence only: no new fetch, score, admission or READY authority.
    critical_flags = (
        "LIVE_RS_MISSING",
        "IMMEDIATE_BUY_FLOW_MISSING",
        "OI_IMPULSE_MISSING",
        "STRUCTURE_TRIGGER_MISSING",
        "ROOM_MISSING",
        "BASE_STRUCTURE_MISSING",
    )
    evidence_quality = {
        "scope": "OBSERVATIONAL_DISCOVERY_ONLY",
        "confidence_semantics": "HISTORY_SECTOR_FRESHNESS_NOT_DATA_COMPLETENESS",
        "candidate_count": len(candidates),
        "missing_critical_component_counts": {
            flag: sum(
                flag in (row.get("critical_evidence_flags") or [])
                for row in candidates
                if isinstance(row, Mapping)
            )
            for flag in critical_flags
        },
        "ignition_coverage_below_60pct_count": sum(
            isinstance(row, Mapping)
            and isinstance(row.get("ignition_evidence_coverage"), (int, float))
            and row["ignition_evidence_coverage"] < 0.60
            for row in candidates
        ),
        "ignition_coverage_unavailable_count": sum(
            isinstance(row, Mapping)
            and row.get("ignition_evidence_coverage") is None
            for row in candidates
        ),
        "no_downstream_decision_count": sum(
            isinstance(row, Mapping)
            and not (row.get("downstream") or {}).get("entry_decision_available")
            for row in candidates
        ),
        "does_not_change_ready_or_paper": True,
    }

    summary = {
        "model": "SPOT_V4_CAPITAL_ROTATION_UI_SUMMARY_V1",
        "schema_version": SCHEMA_VERSION,
        "evidence_quality": evidence_quality,
        "evaluated_at": snapshot.get("evaluated_at"),
        "source": snapshot.get("source") or {},
        "authority": snapshot.get("authority") or {},
        "counts": snapshot.get("counts") or {},
        "taxonomy_declared_exhaustive": snapshot.get(
            "taxonomy_declared_exhaustive"
        ),
        "taxonomy_exhaustive": snapshot.get("taxonomy_exhaustive"),
        "taxonomy_exhaustive_invalidated_by_unclassified": snapshot.get(
            "taxonomy_exhaustive_invalidated_by_unclassified"
        ),
        "taxonomy_coverage_state": snapshot.get("taxonomy_coverage_state"),
        "taxonomy_coverage_pct": snapshot.get("taxonomy_coverage_pct"),
        "promotion_eligible": snapshot.get("promotion_eligible"),
        "promotion_blocked_reason": snapshot.get("promotion_blocked_reason"),
        "top_sectors": [
            {
                "sector_id": row.get("sector_id"),
                "label": row.get("label"),
                "sector_state": row.get("sector_state"),
                "sector_strength_score": row.get("sector_strength_score"),
                "sector_coverage": row.get("sector_coverage"),
                "small_n_confidence": row.get("small_n_confidence"),
                "effective_observed_n": row.get("effective_observed_n"),
                "sample_coverage": row.get("sample_coverage"),
                "shrinkage_reference": row.get("shrinkage_reference"),
                "normalization_mode": row.get("normalization_mode"),
                "leaders": row.get("leaders") or [],
                "followers_activating": row.get("followers_activating") or [],
            }
            for row in sectors[:12]
            if isinstance(row, Mapping)
        ],
        "top_candidates": [
            {
                "symbol": row.get("symbol"),
                "sector_id": row.get("sector_id"),
                "rotation_state": row.get("rotation_state"),
                "scores": row.get("scores") or {},
                "rotation_evidence_coverage": row.get(
                    "rotation_evidence_coverage"
                ),
                "ignition_evidence_coverage": row.get(
                    "ignition_evidence_coverage"
                ),
                "critical_evidence_flags": row.get(
                    "critical_evidence_flags"
                ) or [],
                "ignition_ready_gate": row.get("ignition_ready_gate") or {},
                "hyper_armed_evidence_gate": row.get(
                    "hyper_armed_evidence_gate"
                ) or {},
                "state_before_evidence_gate": row.get(
                    "state_before_evidence_gate"
                ),
                "health": row.get("health"),
                "downstream": row.get("downstream") or {},
            }
            for row in candidates[:30]
            if isinstance(row, Mapping)
        ],
    }

    health = {
        "model": "SPOT_V4_CAPITAL_ROTATION_HEALTH_V1",
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": snapshot.get("evaluated_at"),
        "authority": snapshot.get("authority") or {},
        "taxonomy_exhaustive": snapshot.get("taxonomy_exhaustive"),
        "taxonomy_coverage_state": snapshot.get("taxonomy_coverage_state"),
        "taxonomy_coverage_pct": snapshot.get("taxonomy_coverage_pct"),
        "promotion_eligible": snapshot.get("promotion_eligible"),
        "promotion_blocked_reason": snapshot.get("promotion_blocked_reason"),
        "candidate_health": (snapshot.get("counts") or {}).get("health") or {},
        "source": snapshot.get("source") or {},
        "status": (
            "DEGRADED"
            if ((snapshot.get("counts") or {}).get("health") or {}).get("STALE_LIVE")
            else "FRESH"
        ),
    }

    return {
        "latest.json": dict(snapshot),
        "sector_map.json": {
            "model": "SPOT_V4_CAPITAL_ROTATION_UI_SECTOR_MAP_V1",
            "alt_universe_benchmark": snapshot.get("alt_universe_benchmark"),
            "breadth_velocity_semantics": snapshot.get("breadth_velocity_semantics"),
            "schema_version": SCHEMA_VERSION,
            "evaluated_at": snapshot.get("evaluated_at"),
            "taxonomy_declared_exhaustive": snapshot.get(
                "taxonomy_declared_exhaustive"
            ),
            "taxonomy_exhaustive": snapshot.get("taxonomy_exhaustive"),
            "taxonomy_exhaustive_invalidated_by_unclassified": snapshot.get(
                "taxonomy_exhaustive_invalidated_by_unclassified"
            ),
            "taxonomy_coverage_state": snapshot.get("taxonomy_coverage_state"),
            "taxonomy_coverage_pct": snapshot.get("taxonomy_coverage_pct"),
            "promotion_eligible": snapshot.get("promotion_eligible"),
            "promotion_blocked_reason": snapshot.get("promotion_blocked_reason"),
            "sectors": sectors,
            "unclassified_symbols": snapshot.get("unclassified_symbols") or [],
            "authority": snapshot.get("authority") or {},
        },
        "candidates.json": {
            "model": "SPOT_V4_CAPITAL_ROTATION_UI_CANDIDATES_V1",
            "schema_version": SCHEMA_VERSION,
            "evaluated_at": snapshot.get("evaluated_at"),
            "candidates": candidates,
            "authority": snapshot.get("authority") or {},
        },
        "summary.json": summary,
        "health.json": health,
    }
