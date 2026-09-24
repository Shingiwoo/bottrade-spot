from __future__ import annotations

"""Forward exact-generation Strategy validation for Spot V4.

Research-only observer:
- freezes Strategy identity from immutable Canonical READY research annotations;
- requires canonical Lane parity and immutable plan hash identity;
- joins only the existing Signal Dev PAPER lifecycle for first-touch outcome;
- never feeds outcome back into Strategy selection or canonical READY.
"""

from collections import Counter, defaultdict
from copy import deepcopy
from datetime import UTC, datetime
import hashlib
import json
import os
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_STRATEGY_FORWARD_VALIDATION_V1"
SCHEMA_VERSION = "1.0.0"
EXPECTED_READY_OWNER = "SPOT_V4_CANONICAL_BS_PLAN_READY_V1"
REVIEW_CELLS = {
    "FAST_BREAKOUT",
    "FAST_MOMENTUM",
    "MEDIUM_MOMENTUM",
    "SWING_MOMENTUM",
}
MIN_DECISIVE_PER_REVIEW_CELL = 30
MIN_TP1_FIRST_RATE_PCT = 65.0

SAFETY = {
    "decision_authority": "NONE",
    "execution_effect": "NONE",
    "selection_uses_outcome": False,
    "historical_backfill": False,
    "automatic_promotion": False,
    "strategy_mutation": False,
    "profile_mutation": False,
    "ready_mutation": False,
    "paper_mutation": False,
    "telegram_mutation": False,
    "be_mutation": False,
    "live_order_change": False,
    "new_timer": False,
    "new_shadow": False,
}


def _canonical_json(value: Any) -> str:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str
    )


def _sha256_json(value: Any) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8")).hexdigest()


def _parse_ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC)


def _iso(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _load_json(path: Path, default: Any) -> Any:
    if not path.is_file():
        return deepcopy(default)
    return json.loads(path.read_text(encoding="utf-8"))


def _atomic_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    with tmp.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, sort_keys=True, indent=2, default=str)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, path)


def _strategy_cell(lane: Any, strategy_id: Any) -> str | None:
    lane_s = str(lane or "").upper().strip()
    strategy_s = str(strategy_id or "").upper().strip()
    if lane_s not in {"FAST", "MEDIUM", "SWING"} or not strategy_s:
        return None
    candidate = f"{lane_s}_{strategy_s}"
    valid = {
        "FAST_BREAKOUT",
        "FAST_PULLBACK",
        "FAST_MOMENTUM",
        "FAST_REVERSAL_EXHAUSTION",
        "MEDIUM_BREAKOUT",
        "MEDIUM_PULLBACK",
        "MEDIUM_MOMENTUM",
        "MEDIUM_TREND_FOLLOWING",
        "MEDIUM_REVERSAL_EXHAUSTION",
        "SWING_BREAKOUT",
        "SWING_PULLBACK",
        "SWING_MOMENTUM",
        "SWING_TREND_FOLLOWING",
        "SWING_REVERSAL_RECLAIM",
    }
    return candidate if candidate in valid else None


def _validate_ready_feed(feed: Mapping[str, Any]) -> list[str]:
    failures: list[str] = []
    if str(feed.get("ready_owner") or "") != EXPECTED_READY_OWNER:
        failures.append("READY_OWNER_MISMATCH")
    if str(feed.get("authority_mode") or "") != "CANONICAL_ACTIVE":
        failures.append("READY_AUTHORITY_NOT_CANONICAL_ACTIVE")
    if not isinstance(feed.get("signals"), list):
        failures.append("READY_SIGNALS_MISSING")
    return failures


def _registration_from_ready(
    row: Mapping[str, Any],
    *,
    registered_at: datetime,
    source: str,
) -> tuple[dict[str, Any] | None, list[str]]:
    failures: list[str] = []
    signal_id = str(row.get("signal_id") or "")
    generation_id = str(row.get("generation_id") or "")
    opportunity_id = str(row.get("opportunity_id") or "")
    symbol = str(row.get("symbol") or "").upper()
    plan_hash = str(row.get("plan_hash") or "")
    ready_at = _parse_ts(row.get("ready_at"))
    plan = row.get("plan") if isinstance(row.get("plan"), Mapping) else {}
    canonical_lane = str(plan.get("lane") or "").upper()
    sector = plan.get("sector_authority") if isinstance(plan.get("sector_authority"), Mapping) else {}
    lane_sector = sector.get("lane") if isinstance(sector.get("lane"), Mapping) else {}
    annotations = plan.get("research_annotations") if isinstance(plan.get("research_annotations"), Mapping) else {}
    strategy_profile = (
        annotations.get("strategy_profile")
        if isinstance(annotations.get("strategy_profile"), Mapping)
        else {}
    )
    research_lane = str(strategy_profile.get("lane") or "").upper()
    strategy_id = str(strategy_profile.get("strategy_id") or "").upper()
    strategy_cell = _strategy_cell(canonical_lane, strategy_id)
    research_evidence_at = _parse_ts(strategy_profile.get("evidence_as_of"))

    if not signal_id.startswith("BSP-"):
        failures.append("SIGNAL_ID_INVALID")
    if not generation_id:
        failures.append("GENERATION_ID_MISSING")
    if not opportunity_id:
        failures.append("OPPORTUNITY_ID_MISSING")
    if not symbol:
        failures.append("SYMBOL_MISSING")
    if ready_at is None:
        failures.append("READY_AT_INVALID")
    if not plan_hash or (plan and _sha256_json(plan) != plan_hash):
        failures.append("PLAN_HASH_INVALID")
    if canonical_lane not in {"FAST", "MEDIUM", "SWING"}:
        failures.append("CANONICAL_LANE_INVALID")
    if str(lane_sector.get("authority") or "") != "CANONICAL_ACTIVE":
        failures.append("LANE_AUTHORITY_NOT_CANONICAL_ACTIVE")
    if plan.get("strategy") is not None:
        failures.append("CANONICAL_STRATEGY_ALREADY_NON_NULL")
    if str(strategy_profile.get("authority") or "") != "RESEARCH_ANNOTATION":
        failures.append("RESEARCH_STRATEGY_AUTHORITY_INVALID")
    if str(strategy_profile.get("status") or "") != "AVAILABLE_EXACT_IDENTITY":
        failures.append("RESEARCH_STRATEGY_IDENTITY_NOT_EXACT_AVAILABLE")
    if strategy_profile.get("used_for_decision") is not False:
        failures.append("RESEARCH_STRATEGY_USED_FOR_DECISION")
    if research_evidence_at is not None and ready_at is not None and research_evidence_at > ready_at:
        failures.append("RESEARCH_STRATEGY_EVIDENCE_FROM_FUTURE")
    if research_lane != canonical_lane:
        failures.append("CANONICAL_RESEARCH_LANE_MISMATCH")
    if strategy_cell is None:
        failures.append("STRATEGY_CELL_UNRESOLVED")

    if failures:
        return None, sorted(set(failures))

    return {
        "signal_id": signal_id,
        "generation_id": generation_id,
        "opportunity_id": opportunity_id,
        "symbol": symbol,
        "ready_at": _iso(ready_at),
        "registered_at": _iso(registered_at),
        "registration_source": source,
        "plan_hash": plan_hash,
        "canonical_lane": canonical_lane,
        "strategy_id": strategy_id,
        "strategy_cell": strategy_cell,
        "review_cell": strategy_cell in REVIEW_CELLS,
        "strategy_authority_at_registration": "UNPROMOTED",
        "research_identity_evidence_as_of": strategy_profile.get("evidence_as_of"),
        "outcome_feedback_into_identity": "FORBIDDEN",
    }, []


def _registration_from_preregister(
    raw: list[Any],
    *,
    registered_at: datetime,
) -> dict[str, Any]:
    if len(raw) != 7:
        raise ValueError("PREREGISTER_ROW_SHAPE_INVALID")
    signal_id, symbol, generation_id, lane, cell, strategy_id, plan_hash = raw
    cell_s = str(cell)
    return {
        "signal_id": str(signal_id),
        "generation_id": str(generation_id),
        "opportunity_id": None,
        "symbol": str(symbol).upper(),
        "ready_at": None,
        "registered_at": _iso(registered_at),
        "registration_source": "AUDIT_V3_OUTCOME_FREE_FREEZE",
        "plan_hash": str(plan_hash),
        "canonical_lane": str(lane).upper(),
        "strategy_id": str(strategy_id).upper(),
        "strategy_cell": cell_s,
        "review_cell": cell_s in REVIEW_CELLS,
        "strategy_authority_at_registration": "UNPROMOTED",
        "research_identity_evidence_as_of": None,
        "outcome_feedback_into_identity": "FORBIDDEN",
    }


def _settle_outcome(registration: Mapping[str, Any], paper: Mapping[str, Any] | None) -> dict[str, Any]:
    base = {
        "signal_id": registration.get("signal_id"),
        "generation_id": registration.get("generation_id"),
        "strategy_cell": registration.get("strategy_cell"),
        "review_cell": bool(registration.get("review_cell")),
        "plan_hash": registration.get("plan_hash"),
    }
    if not isinstance(paper, Mapping):
        return {**base, "state": "WAIT_PAPER_SIGNAL", "decisive": False}

    integrity: list[str] = []
    if str(paper.get("signal_id") or "") != str(registration.get("signal_id") or ""):
        integrity.append("SIGNAL_ID_MISMATCH")
    if str(paper.get("generation_id") or "") != str(registration.get("generation_id") or ""):
        integrity.append("GENERATION_ID_MISMATCH")
    if str(paper.get("plan_hash") or "") != str(registration.get("plan_hash") or ""):
        integrity.append("PLAN_HASH_MISMATCH")
    if integrity:
        return {
            **base,
            "state": "INTEGRITY_ERROR",
            "decisive": False,
            "integrity_errors": sorted(set(integrity)),
        }

    fill_at = _parse_ts(paper.get("fill_at"))
    first_hit = paper.get("first_hit_at") if isinstance(paper.get("first_hit_at"), Mapping) else {}
    tp1_at = _parse_ts(first_hit.get("TP1"))
    invalid_at = _parse_ts(paper.get("invalid_at"))
    ambiguity = paper.get("same_bar_ambiguity") if isinstance(paper.get("same_bar_ambiguity"), Mapping) else {}
    uncredited = {str(x) for x in (ambiguity.get("uncredited_targets") or [])}

    common = {
        **base,
        "paper_state": paper.get("state"),
        "fill_at": _iso(fill_at) if fill_at else None,
        "tp1_at": _iso(tp1_at) if tp1_at else None,
        "invalid_at": _iso(invalid_at) if invalid_at else None,
        "mfe_pct": paper.get("mfe_pct"),
        "mae_pct": paper.get("mae_pct"),
    }

    if fill_at is None:
        return {**common, "state": "WAIT_FILL", "decisive": False}
    if "TP1" in uncredited:
        return {
            **common,
            "state": "AMBIGUOUS_TP1_STOP_SAME_BAR",
            "decisive": False,
            "ambiguity_policy": "NON_DECISIVE_REPORTED",
        }
    if tp1_at and invalid_at:
        if tp1_at == invalid_at:
            return {
                **common,
                "state": "AMBIGUOUS_TP1_STOP_SAME_BAR",
                "decisive": False,
                "ambiguity_policy": "NON_DECISIVE_REPORTED",
            }
        if tp1_at < invalid_at:
            return {**common, "state": "TP1_FIRST", "decisive": True}
        return {**common, "state": "STOP_FIRST", "decisive": True}
    if tp1_at:
        return {**common, "state": "TP1_FIRST", "decisive": True}
    if invalid_at:
        return {**common, "state": "STOP_FIRST", "decisive": True}
    if str(paper.get("state") or "") in {"WINDOW_COMPLETE", "CLOSED"}:
        return {**common, "state": "NON_DECISIVE_WINDOW_COMPLETE", "decisive": False}
    return {**common, "state": "WAIT_OUTCOME", "decisive": False}


def _summarize(
    registrations: list[Mapping[str, Any]],
    outcomes: list[Mapping[str, Any]],
) -> dict[str, Any]:
    by_signal = {str(x.get("signal_id")): x for x in outcomes}
    groups: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for reg in registrations:
        outcome = by_signal.get(str(reg.get("signal_id")), {})
        groups[str(reg.get("strategy_cell"))].append(outcome)

    by_cell: dict[str, Any] = {}
    for cell in sorted(groups):
        rows = groups[cell]
        states = Counter(str(x.get("state") or "UNKNOWN") for x in rows)
        decisive = states["TP1_FIRST"] + states["STOP_FIRST"]
        tp1_rate = 100.0 * states["TP1_FIRST"] / decisive if decisive else None
        review = cell in REVIEW_CELLS
        sample_gate = decisive >= MIN_DECISIVE_PER_REVIEW_CELL
        rate_gate = tp1_rate is not None and tp1_rate >= MIN_TP1_FIRST_RATE_PCT
        by_cell[cell] = {
            "registered_count": len(rows),
            "decisive_count": decisive,
            "tp1_first_count": states["TP1_FIRST"],
            "stop_first_count": states["STOP_FIRST"],
            "ambiguous_count": states["AMBIGUOUS_TP1_STOP_SAME_BAR"],
            "wait_count": sum(
                states[k]
                for k in (
                    "WAIT_PAPER_SIGNAL",
                    "WAIT_FILL",
                    "WAIT_OUTCOME",
                    "NON_DECISIVE_WINDOW_COMPLETE",
                )
            ),
            "integrity_error_count": states["INTEGRITY_ERROR"],
            "tp1_first_rate_pct_decisive": round(tp1_rate, 6) if tp1_rate is not None else None,
            "promotion_review_cell": review,
            "sample_gate_pass": sample_gate if review else False,
            "rate_gate_pass": rate_gate if review else False,
            "gate_pass": bool(review and sample_gate and rate_gate),
            "state_counts": dict(sorted(states.items())),
        }

    passed = sorted(cell for cell, row in by_cell.items() if row["gate_pass"])
    return {
        "registered_count": len(registrations),
        "decisive_count": sum(1 for x in outcomes if x.get("decisive") is True),
        "integrity_error_count": sum(1 for x in outcomes if x.get("state") == "INTEGRITY_ERROR"),
        "review_cells": sorted(REVIEW_CELLS),
        "minimum_decisive_per_review_cell": MIN_DECISIVE_PER_REVIEW_CELL,
        "minimum_tp1_first_rate_pct": MIN_TP1_FIRST_RATE_PCT,
        "by_cell": by_cell,
        "cells_passing_frozen_gate": passed,
        "promotion_decision": "NOT_PERFORMED",
        "automatic_promotion": False,
    }


def run(
    *,
    ready_feed_path: Path,
    paper_signals_dir: Path,
    state_root: Path,
    preregister_path: Path,
    observed_at: datetime | None = None,
) -> dict[str, Any]:
    observed = (observed_at or datetime.now(UTC)).astimezone(UTC)
    state_root = Path(state_root)
    state_path = state_root / "state.json"
    latest_path = state_root / "latest.json"
    summary_path = state_root / "latest_summary.json"

    prereg = _load_json(preregister_path, {})
    frozen_gate = prereg.get("forward_validation_preregister")
    if not isinstance(frozen_gate, Mapping):
        raise ValueError("V3_PREREGISTER_GATE_MISSING")
    if int(frozen_gate.get("minimum_decisive_exact_plan_outcomes_per_cell") or 0) != MIN_DECISIVE_PER_REVIEW_CELL:
        raise ValueError("V3_MIN_DECISIVE_GATE_DRIFT")
    if float(frozen_gate.get("minimum_tp1_first_rate_pct") or 0.0) != MIN_TP1_FIRST_RATE_PCT:
        raise ValueError("V3_TP1_RATE_GATE_DRIFT")
    if set(frozen_gate.get("promotion_review_scope") or []) != REVIEW_CELLS:
        raise ValueError("V3_REVIEW_SCOPE_DRIFT")
    if frozen_gate.get("historical_backfill") is not False:
        raise ValueError("V3_HISTORICAL_BACKFILL_POLICY_DRIFT")
    if frozen_gate.get("automatic_promotion") is not False:
        raise ValueError("V3_AUTOMATIC_PROMOTION_POLICY_DRIFT")

    state = _load_json(
        state_path,
        {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "activated_at": _iso(observed),
            "registrations": {},
            "bootstrap_complete": False,
        },
    )
    if not isinstance(state, Mapping):
        raise ValueError("STATE_INVALID")
    state = dict(state)
    registrations = state.get("registrations")
    registrations = dict(registrations) if isinstance(registrations, Mapping) else {}
    activated_at = _parse_ts(state.get("activated_at")) or observed

    integrity_events: list[dict[str, Any]] = []

    if state.get("bootstrap_complete") is not True:
        for raw in prereg.get("post_lane_forward_freeze") or []:
            reg = _registration_from_preregister(raw, registered_at=observed)
            signal_id = str(reg["signal_id"])
            existing = registrations.get(signal_id)
            if existing is not None and _canonical_json(existing) != _canonical_json(reg):
                raise RuntimeError("PREREGISTER_BOOTSTRAP_IDENTITY_DRIFT")
            registrations[signal_id] = reg
        state["bootstrap_complete"] = True
        state["bootstrap_source"] = str(preregister_path)

    ready_feed = _load_json(ready_feed_path, {})
    feed_errors = _validate_ready_feed(ready_feed if isinstance(ready_feed, Mapping) else {})
    if feed_errors:
        raise ValueError("READY_FEED_INVALID:" + ",".join(feed_errors))

    for row in ready_feed.get("signals") or []:
        if not isinstance(row, Mapping):
            continue
        signal_id = str(row.get("signal_id") or "")
        if not signal_id or signal_id in registrations:
            continue
        ready_at = _parse_ts(row.get("ready_at"))
        if ready_at is None or ready_at <= activated_at:
            continue
        if ready_at > observed:
            integrity_events.append({
                "signal_id": signal_id,
                "reasons": ["FUTURE_READY_ROW_DEFERRED"],
            })
            continue
        reg, failures = _registration_from_ready(
            row,
            registered_at=observed,
            source="POST_ACTIVATION_CANONICAL_READY",
        )
        if reg is None:
            # Non-strategy-ready rows are not errors. Preserve only integrity-like
            # failures for observability; missing research identity is expected.
            significant = [
                x
                for x in failures
                if x
                not in {
                    "RESEARCH_STRATEGY_IDENTITY_NOT_EXACT_AVAILABLE",
                    "RESEARCH_STRATEGY_AUTHORITY_INVALID",
                    "STRATEGY_CELL_UNRESOLVED",
                    "CANONICAL_RESEARCH_LANE_MISMATCH",
                }
            ]
            if significant:
                integrity_events.append({"signal_id": signal_id, "reasons": significant})
            continue
        registrations[signal_id] = reg

    outcomes: list[dict[str, Any]] = []
    for signal_id, reg in sorted(registrations.items()):
        paper_path = Path(paper_signals_dir) / f"{signal_id}.json"
        paper = _load_json(paper_path, None)
        outcomes.append(_settle_outcome(reg, paper if isinstance(paper, Mapping) else None))

    registration_rows = [dict(registrations[k]) for k in sorted(registrations)]
    summary = _summarize(registration_rows, outcomes)
    result = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(observed),
        "activated_at": _iso(activated_at),
        "preregister_model": prereg.get("model"),
        "preregister_schema_version": prereg.get("schema_version"),
        "registration_policy": {
            "bootstrap": "AUDIT_V3_OUTCOME_FREE_FREEZE_ONLY",
            "forward": "POST_ACTIVATION_CANONICAL_READY_ONLY",
            "exact_generation_identity_required": True,
            "canonical_lane_match_required": True,
            "immutable_plan_hash_required": True,
            "admit_controls": True,
            "historical_backfill": False,
        },
        "outcome_policy": {
            "source": "SPOT_V4_CANONICAL_SIGNAL_DEV_PAPER_V1",
            "market_fetch": False,
            "tp1_first": "FIRST_HIT_AT_TP1_BEFORE_INVALID_AT",
            "stop_first": "INVALID_AT_BEFORE_TP1",
            "same_bar_ambiguity": "NON_DECISIVE_REPORTED",
            "outcome_feedback_into_strategy_identity": "FORBIDDEN",
        },
        "registrations": registration_rows,
        "outcomes": outcomes,
        "integrity_events": integrity_events,
        "summary": summary,
        **SAFETY,
    }
    result["snapshot_sha256"] = _sha256_json(
        {k: v for k, v in result.items() if k != "snapshot_sha256"}
    )

    state["model"] = MODEL
    state["schema_version"] = SCHEMA_VERSION
    state["activated_at"] = _iso(activated_at)
    state["registrations"] = registrations
    state["last_evaluated_at"] = _iso(observed)
    _atomic_json(state_path, state)
    _atomic_json(latest_path, result)
    _atomic_json(
        summary_path,
        {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "evaluated_at": result["evaluated_at"],
            "activated_at": result["activated_at"],
            "summary": summary,
            "integrity_event_count": len(integrity_events),
            **SAFETY,
        },
    )
    return result
