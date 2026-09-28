from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime
from typing import Any, Mapping

MODEL = "SPOT_V4_SONAR_CLEAN_FORWARD_COHORT_V2"
SCHEMA_VERSION = "2.0.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"
DETECTOR_STATES = {"PRE_HYPER_WATCH", "HYPER_ARMED", "IGNITION_READY", "IGNITION_ACTIVE"}
HITS = (3.0, 5.0, 8.0, 10.0)
MILESTONES = (15, 30, 60, 180, 360, 720, 1440)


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


def new_state(*, activation_at: str, activation_git_sha: str | None = None) -> dict[str, Any]:
    return {
        "model": f"{MODEL}_STATE",
        "schema_version": SCHEMA_VERSION,
        "activation_at": activation_at,
        "activation_git_sha": activation_git_sha,
        "historical_backfill": False,
        "outcome_feedback_to_selection": False,
        "detector_contexts": {},
        "detector_registrations": {},
        "decision_registrations": {},
    }


def _micro_index(payload: Mapping[str, Any]) -> tuple[dict[str, float], datetime | None]:
    out: dict[str, float] = {}
    for raw in payload.get("rows") or []:
        row = _map(raw)
        symbol = str(row.get("symbol") or "").upper()
        price = _float(row.get("price"))
        if symbol and price is not None and price > 0:
            out[symbol] = price
    return out, _parse(payload.get("evaluated_at"))


def _init_metrics(row: dict[str, Any]) -> None:
    row.update({
        "observation_count": 0,
        "current_return_pct": 0.0,
        "max_return_pct": 0.0,
        "min_return_pct": 0.0,
        "milestones": {},
        "status": "WAIT_SOURCE_CURRENT",
    })
    for hit in HITS:
        suffix = int(hit)
        row[f"first_{suffix}pct_at"] = None
        row[f"time_to_{suffix}pct_min"] = None


def _observe(
    row: dict[str, Any],
    *,
    source_at: datetime | None,
    price: float | None,
) -> None:
    if source_at is None or price is None or price <= 0:
        return
    event_at = _parse(row.get("event_at"))
    if event_at is None or source_at < event_at:
        return
    last_at = _parse(row.get("last_source_observed_at"))
    if last_at is not None and source_at <= last_at:
        return

    anchor = _float(row.get("anchor_price"))
    if anchor is None or anchor <= 0:
        row["anchor_price"] = price
        row["anchor_price_observed_at"] = _iso(source_at)
        row["anchor_price_source"] = "MICRO_SONAR_1M_SNAPSHOT"
        anchor = price

    anchor_at = _parse(row.get("anchor_price_observed_at"))
    if anchor_at is None:
        # Decision rows have a frozen point-in-time anchor at event_at.
        row["anchor_price_observed_at"] = row.get("event_at")
        row["anchor_price_source"] = row.get("anchor_price_source") or "DECISION_POINT_IN_TIME"
        anchor_at = event_at
    if source_at < anchor_at:
        return

    ret = (price / anchor - 1.0) * 100.0
    age_min = max(0.0, (source_at - event_at).total_seconds() / 60.0)
    row["last_source_observed_at"] = _iso(source_at)
    row["last_price"] = price
    row["age_min"] = round(age_min, 6)
    row["current_return_pct"] = round(ret, 6)
    row["max_return_pct"] = round(max(float(row.get("max_return_pct") or 0.0), ret), 6)
    row["min_return_pct"] = round(min(float(row.get("min_return_pct") or 0.0), ret), 6)
    row["observation_count"] = int(row.get("observation_count") or 0) + 1

    for hit in HITS:
        suffix = int(hit)
        first = f"first_{suffix}pct_at"
        if row.get(first) is None and ret >= hit:
            row[first] = _iso(source_at)
            row[f"time_to_{suffix}pct_min"] = round(age_min, 6)

    milestones = row.setdefault("milestones", {})
    for minute in MILESTONES:
        key = f"{minute}m"
        if age_min < minute or key in milestones:
            continue
        milestones[key] = {
            "target_min": minute,
            "captured_at": _iso(source_at),
            "captured_age_min": round(age_min, 6),
            "return_pct": round(ret, 6),
            "mfe_pct": row["max_return_pct"],
            "mae_pct": row["min_return_pct"],
        }
    row["status"] = "RESOLVED_24H" if "1440m" in milestones else "TRACKING"


def update_clean_forward_cohort(
    precursor_payload: Mapping[str, Any],
    decision_payload: Mapping[str, Any],
    micro_payload: Mapping[str, Any],
    *,
    prior_state: Mapping[str, Any] | None = None,
    evaluated_at: datetime | None = None,
    activation_git_sha: str | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    now = evaluated_at or datetime.now(UTC)
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)
    observed_at = _iso(now)

    state = deepcopy(dict(prior_state or {}))
    if not state:
        state = new_state(
            activation_at=observed_at,
            activation_git_sha=activation_git_sha,
        )
    state["schema_version"] = SCHEMA_VERSION
    state["historical_backfill"] = False
    state["outcome_feedback_to_selection"] = False
    activation = _parse(state.get("activation_at")) or now

    detector_contexts = state.setdefault("detector_contexts", {})
    detector_regs = state.setdefault("detector_registrations", {})
    decision_regs = state.setdefault("decision_registrations", {})
    new_detector = 0
    new_decision = 0
    retro_detector = 0
    retro_decision = 0

    precursor_at = _parse(precursor_payload.get("evaluated_at"))
    if precursor_at is not None and precursor_at >= activation:
        for raw in precursor_payload.get("rows") or []:
            row = _map(raw)
            symbol = str(row.get("symbol") or "").upper()
            detector_state = str(row.get("state") or "NONE")
            if not symbol:
                continue
            ctx = dict(_map(detector_contexts.get(symbol)))
            active_id = str(ctx.get("active_detector_id") or "")
            if detector_state in DETECTOR_STATES:
                if not active_id:
                    seq = int(ctx.get("episode_seq") or 0) + 1
                    detector_id = f"MM-{symbol}-{seq}"
                    reg = {
                        "cohort": "DETECTOR",
                        "detector_id": detector_id,
                        "symbol": symbol,
                        "event_at": _iso(precursor_at),
                        "detector_state_at_registration": detector_state,
                        "feature_families": list(row.get("feature_families") or []),
                        "major_mover_precursor": deepcopy(dict(row)),
                        "anchor_price": None,
                        "anchor_price_observed_at": None,
                        "anchor_price_source": None,
                    }
                    _init_metrics(reg)
                    detector_regs[detector_id] = reg
                    ctx["episode_seq"] = seq
                    ctx["active_detector_id"] = detector_id
                    new_detector += 1
                ctx["last_state"] = detector_state
                ctx["last_seen_at"] = _iso(precursor_at)
            else:
                ctx["active_detector_id"] = None
                ctx["last_state"] = detector_state
                ctx["last_seen_at"] = _iso(precursor_at)
            detector_contexts[symbol] = ctx
    elif precursor_at is not None:
        retro_detector = sum(
            str(_map(r).get("state") or "") in DETECTOR_STATES
            for r in (precursor_payload.get("rows") or [])
        )

    for raw in decision_payload.get("rows") or []:
        decision = _map(raw)
        decision_id = str(decision.get("decision_id") or "")
        symbol = str(decision.get("symbol") or "").upper()
        decision_at = _parse(decision.get("decision_at"))
        if not decision_id or not symbol or decision_at is None or decision_id in decision_regs:
            continue
        if decision_at < activation:
            retro_decision += 1
            continue
        anchor = _float(decision.get("anchor_price"))
        if anchor is None or anchor <= 0:
            continue
        reg = {
            "cohort": "DECISION",
            "decision_id": decision_id,
            "symbol": symbol,
            "event_at": _iso(decision_at),
            "action": decision.get("action"),
            "decision_lane": decision.get("decision_lane"),
            "qualification_status": decision.get("qualification_status"),
            "candidate_stage": decision.get("candidate_stage"),
            "anchor_price": anchor,
            "anchor_price_observed_at": _iso(decision_at),
            "anchor_price_source": "DECISION_POINT_IN_TIME",
            "decision_snapshot": deepcopy(_map(decision.get("decision_snapshot"))),
            "setup_1h": deepcopy(_map(decision.get("setup_1h"))),
            "structure_15m": deepcopy(_map(decision.get("structure_15m"))),
            "execution_5m": deepcopy(_map(decision.get("execution_5m"))),
            "relative_strength": deepcopy(_map(decision.get("relative_strength"))),
            "flow": deepcopy(_map(decision.get("flow"))),
            "extension": deepcopy(_map(decision.get("extension"))),
            "major_mover_fast": deepcopy(_map(decision.get("major_mover_fast"))),
        }
        _init_metrics(reg)
        decision_regs[decision_id] = reg
        new_decision += 1

    prices, micro_at = _micro_index(micro_payload)
    for reg in detector_regs.values():
        if isinstance(reg, dict):
            _observe(reg, source_at=micro_at, price=prices.get(str(reg.get("symbol") or "")))
    for reg in decision_regs.values():
        if isinstance(reg, dict):
            _observe(reg, source_at=micro_at, price=prices.get(str(reg.get("symbol") or "")))

    detector_rows = sorted(
        [r for r in detector_regs.values() if isinstance(r, Mapping)],
        key=lambda x: str(x.get("event_at") or ""),
        reverse=True,
    )
    decision_rows = sorted(
        [r for r in decision_regs.values() if isinstance(r, Mapping)],
        key=lambda x: str(x.get("event_at") or ""),
        reverse=True,
    )

    def counts(rows: list[Mapping[str, Any]]) -> dict[str, Any]:
        out = {
            "registrations": len(rows),
            "tracked": sum(bool(r.get("observation_count")) for r in rows),
            "resolved_15m": sum("15m" in _map(r.get("milestones")) for r in rows),
            "resolved_30m": sum("30m" in _map(r.get("milestones")) for r in rows),
            "resolved_60m": sum("60m" in _map(r.get("milestones")) for r in rows),
            "resolved_180m": sum("180m" in _map(r.get("milestones")) for r in rows),
            "resolved_6h": sum("360m" in _map(r.get("milestones")) for r in rows),
            "resolved_12h": sum("720m" in _map(r.get("milestones")) for r in rows),
            "resolved_24h": sum("1440m" in _map(r.get("milestones")) for r in rows),
        }
        for hit in HITS:
            suffix = int(hit)
            out[f"hit_{suffix}pct"] = sum(bool(r.get(f"first_{suffix}pct_at")) for r in rows)
        return out

    state["last_evaluated_at"] = observed_at
    snapshot = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": observed_at,
        "activation_at": state.get("activation_at"),
        "activation_git_sha": state.get("activation_git_sha"),
        "historical_backfill": False,
        "outcome_feedback_to_selection": False,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "new_registrations": {
            "detector": new_detector,
            "decision": new_decision,
        },
        "retroactive_rejected": {
            "detector": retro_detector,
            "decision": retro_decision,
        },
        "detector": {
            "counts": counts(detector_rows),
            "rows": detector_rows,
        },
        "decision": {
            "counts": counts(decision_rows),
            "rows": decision_rows,
        },
        "policy": {
            "forward_only": True,
            "historical_backfill": False,
            "outcome_feedback_to_selection": False,
            "detector_and_decision_quality_separate": True,
            "detector_anchor": "FIRST_MICRO_SONAR_PRICE_AT_OR_AFTER_DETECTION",
            "decision_anchor": "FROZEN_DECISION_POINT_IN_TIME_PRICE",
            "forward_price_source": "MICRO_SONAR_1M_SNAPSHOT",
            "thresholds_pct": list(HITS),
            "milestones_min": list(MILESTONES),
            "automatic_promotion": False,
        },
    }
    return snapshot, state
