from __future__ import annotations

from collections import Counter, defaultdict
from copy import deepcopy
from datetime import UTC, datetime
from statistics import mean
from typing import Any, Mapping

MODEL = "SPOT_V4_SONAR_FORWARD_VALIDATION_V1"
SCHEMA_VERSION = "1.2.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"

HITS = (3.0, 5.0, 8.0, 10.0)
MILESTONES = (15, 30, 60, 180)

# Operator-recommended sample sufficiency gate. This is NOT an SOP canonical
# threshold and NEVER auto-promotes policy.
MIN_ACTIONABLE_RESOLVED = 100
MIN_FRESH_RESOLVED = 30
MIN_REACCEL_RESOLVED = 30
MIN_SECOND_LEG_RESOLVED = 15
MIN_HARD_CONTROL_RESOLVED = 30

ACTIONABLE = {"DIRECT_ENTRY", "BREAKOUT_CONFIRMATION"}
HARD_CONTROLS = {"CHASE", "INVALID"}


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


def _micro_prices(payload: Mapping[str, Any]) -> dict[str, float]:
    result: dict[str, float] = {}
    for raw in payload.get("rows") or []:
        if not isinstance(raw, Mapping):
            continue
        symbol = str(raw.get("symbol") or "").upper()
        price = _float(raw.get("price"))
        if symbol and price is not None and price > 0:
            result[symbol] = price
    return result


def _hit_field(value: float) -> str:
    label = str(int(value)) if float(value).is_integer() else str(value).replace(".", "p")
    return f"first_{label}pct_at"


def _time_field(value: float) -> str:
    label = str(int(value)) if float(value).is_integer() else str(value).replace(".", "p")
    return f"time_to_{label}pct_min"


def _register(decision: Mapping[str, Any], observed_at: str) -> dict[str, Any] | None:
    decision_id = str(decision.get("decision_id") or "")
    symbol = str(decision.get("symbol") or "").upper()
    anchor = _float(decision.get("anchor_price"))
    decision_at = _parse(decision.get("decision_at"))
    if not decision_id or not symbol or anchor is None or anchor <= 0 or decision_at is None:
        return None
    action = str(decision.get("action") or "")
    lane = str(decision.get("decision_lane") or "FRESH")
    row: dict[str, Any] = {
        "decision_id": decision_id,
        "symbol": symbol,
        "action": action,
        "entry_mode": decision.get("entry_mode"),
        "decision_lane": lane,
        "decision_at": _iso(decision_at),
        "registered_at": observed_at,
        "anchor_price": anchor,
        "actionable": action in ACTIONABLE,
        "hard_control": action in HARD_CONTROLS,
        "qualification_status": decision.get("qualification_status"),
        "candidate_stage": decision.get("candidate_stage"),
        "calibration_version": decision.get("calibration_version"),
        "source_reason_codes": list(decision.get("reason_codes") or []),
        "decision_snapshot": deepcopy(_map(decision.get("decision_snapshot"))),
        "setup_1h": deepcopy(_map(decision.get("setup_1h"))),
        "structure_15m": deepcopy(_map(decision.get("structure_15m"))),
        "execution_5m": deepcopy(_map(decision.get("execution_5m"))),
        "relative_strength": deepcopy(_map(decision.get("relative_strength"))),
        "flow": deepcopy(_map(decision.get("flow"))),
        "extension": deepcopy(_map(decision.get("extension"))),
        "support_resistance": deepcopy(_map(decision.get("support_resistance"))),
        "target_feasibility": deepcopy(_map(decision.get("target_feasibility"))),
        "btc_context": deepcopy(_map(decision.get("btc_context"))),
        "sonar_context": deepcopy(_map(decision.get("sonar_context"))),
        "max_return_pct": 0.0,
        "min_return_pct": 0.0,
        "current_return_pct": 0.0,
        "milestones": {str(x): None for x in MILESTONES},
        "resolved_180m": False,
    }
    for hit in HITS:
        row[_hit_field(hit)] = None
        row[_time_field(hit)] = None
    return row


def _update(row: dict[str, Any], price: float | None, now: datetime) -> None:
    if row.get("resolved_180m"):
        return
    anchor = _float(row.get("anchor_price"))
    start = _parse(row.get("decision_at"))
    if anchor is None or anchor <= 0 or start is None:
        return
    age = max(0.0, (now - start).total_seconds() / 60.0)
    row["age_min"] = round(age, 4)
    row["last_observed_at"] = _iso(now)
    if price is None or price <= 0:
        return
    ret = (price / anchor - 1.0) * 100.0
    row["last_price"] = price
    row["current_return_pct"] = round(ret, 6)
    row["max_return_pct"] = round(max(_float(row.get("max_return_pct")) or 0.0, ret), 6)
    row["min_return_pct"] = round(min(_float(row.get("min_return_pct")) or 0.0, ret), 6)

    for hit in HITS:
        field = _hit_field(hit)
        if row.get(field) is None and ret >= hit:
            row[field] = _iso(now)
            row[_time_field(hit)] = round(age, 4)

    milestones = row.setdefault("milestones", {str(x): None for x in MILESTONES})
    for minute in MILESTONES:
        key = str(minute)
        if milestones.get(key) is None and age >= minute:
            milestones[key] = {
                "observed_at": _iso(now),
                "age_min": round(age, 4),
                "return_pct": round(ret, 6),
                "mfe_pct": row["max_return_pct"],
                "mae_pct": row["min_return_pct"],
            }
    if age >= 180:
        row["resolved_180m"] = True
        row["resolved_at"] = _iso(now)
        row["outcome_plus3"] = row.get(_hit_field(3.0)) is not None
        row["outcome_plus5"] = row.get(_hit_field(5.0)) is not None
        row["outcome_plus8"] = row.get(_hit_field(8.0)) is not None
        row["outcome_plus10"] = row.get(_hit_field(10.0)) is not None


def _pct(num: int, den: int) -> float | None:
    return round(100.0 * num / den, 6) if den else None


def _avg(rows: list[Mapping[str, Any]], key: str) -> float | None:
    vals = [_float(r.get(key)) for r in rows]
    vals = [x for x in vals if x is not None]
    return round(mean(vals), 6) if vals else None


def _group_summary(rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    resolved = [r for r in rows if bool(r.get("resolved_180m"))]
    plus3 = sum(bool(r.get("outcome_plus3")) for r in resolved)
    plus5 = sum(bool(r.get("outcome_plus5")) for r in resolved)
    plus8 = sum(bool(r.get("outcome_plus8")) for r in resolved)
    plus10 = sum(bool(r.get("outcome_plus10")) for r in resolved)
    return {
        "registered": len(rows),
        "resolved_180m": len(resolved),
        "hit_3pct": plus3,
        "hit_5pct": plus5,
        "hit_8pct": plus8,
        "hit_10pct": plus10,
        "hit_3pct_rate": _pct(plus3, len(resolved)),
        "hit_5pct_rate": _pct(plus5, len(resolved)),
        "hit_8pct_rate": _pct(plus8, len(resolved)),
        "hit_10pct_rate": _pct(plus10, len(resolved)),
        "avg_time_to_3pct_min": _avg(resolved, _time_field(3.0)),
        "avg_time_to_5pct_min": _avg(resolved, _time_field(5.0)),
        "avg_mfe_pct": _avg(resolved, "max_return_pct"),
        "avg_mae_pct": _avg(resolved, "min_return_pct"),
    }


def build_forward_snapshot(
    decision_payload: Mapping[str, Any],
    micro_payload: Mapping[str, Any],
    *,
    prior_state: Mapping[str, Any] | None = None,
    evaluated_at: datetime | None = None,
) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    now = evaluated_at or datetime.now(UTC)
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)
    observed_at = _iso(now)
    state = deepcopy(dict(prior_state or {}))
    registrations = dict(state.get("registrations") or {})
    events: list[dict[str, Any]] = []

    for decision in decision_payload.get("rows") or []:
        if not isinstance(decision, Mapping):
            continue
        decision_id = str(decision.get("decision_id") or "")
        if not decision_id or decision_id in registrations:
            continue
        registration = _register(decision, observed_at)
        if registration is None:
            continue
        registrations[decision_id] = registration
        events.append({
            "model": f"{MODEL}_EVENT",
            "schema_version": SCHEMA_VERSION,
            "event": "FORWARD_EPISODE_REGISTERED",
            "observed_at": observed_at,
            "decision_id": decision_id,
            "symbol": registration["symbol"],
            "action": registration["action"],
            "decision_lane": registration["decision_lane"],
            "decision_authority": DECISION_AUTHORITY,
            "execution_effect": EXECUTION_EFFECT,
        })

    prices = _micro_prices(micro_payload)
    for registration in registrations.values():
        if not isinstance(registration, dict):
            continue
        _update(registration, prices.get(str(registration.get("symbol") or "").upper()), now)

    rows = [r for r in registrations.values() if isinstance(r, Mapping)]
    actionable = [r for r in rows if bool(r.get("actionable"))]
    hard_controls = [r for r in rows if bool(r.get("hard_control"))]
    resolved_actionable = [r for r in actionable if bool(r.get("resolved_180m"))]
    resolved_controls = [r for r in hard_controls if bool(r.get("resolved_180m"))]

    lanes: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    actions: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for row in rows:
        lanes[str(row.get("decision_lane") or "UNKNOWN")].append(row)
        actions[str(row.get("action") or "UNKNOWN")].append(row)

    actionable_plus3 = sum(bool(r.get("outcome_plus3")) for r in resolved_actionable)
    non_actionable_resolved = [
        r for r in rows
        if not bool(r.get("actionable")) and bool(r.get("resolved_180m"))
    ]
    non_actionable_plus5 = sum(bool(r.get("outcome_plus5")) for r in non_actionable_resolved)
    control_plus5 = sum(bool(r.get("outcome_plus5")) for r in resolved_controls)

    current_calibration = str(decision_payload.get("calibration_version") or "")
    calibration_rows = [
        r for r in rows
        if current_calibration
        and str(r.get("calibration_version") or "") == current_calibration
    ]
    calibration_actionable = [
        r for r in calibration_rows if bool(r.get("actionable"))
    ]
    calibration_controls = [
        r for r in calibration_rows if bool(r.get("hard_control"))
    ]
    calibration_resolved_actionable = [
        r for r in calibration_actionable if bool(r.get("resolved_180m"))
    ]
    calibration_resolved_controls = [
        r for r in calibration_controls if bool(r.get("resolved_180m"))
    ]
    calibration_lanes: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    calibration_actions: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for row in calibration_rows:
        calibration_lanes[str(row.get("decision_lane") or "UNKNOWN")].append(row)
        calibration_actions[str(row.get("action") or "UNKNOWN")].append(row)

    calibration_fresh_n = _group_summary(
        calibration_lanes.get("FRESH", [])
    )["resolved_180m"]
    calibration_reaccel_n = _group_summary(
        calibration_lanes.get("REACCEL", [])
    )["resolved_180m"]
    calibration_second_n = _group_summary(
        calibration_lanes.get("SECOND_LEG", [])
    )["resolved_180m"]
    calibration_sample_gate = bool(
        current_calibration
        and len(calibration_resolved_actionable) >= MIN_ACTIONABLE_RESOLVED
        and calibration_fresh_n >= MIN_FRESH_RESOLVED
        and calibration_reaccel_n >= MIN_REACCEL_RESOLVED
        and calibration_second_n >= MIN_SECOND_LEG_RESOLVED
        and len(calibration_resolved_controls) >= MIN_HARD_CONTROL_RESOLVED
    )

    calibration_actionable_plus3 = sum(
        bool(r.get("outcome_plus3")) for r in calibration_resolved_actionable
    )
    calibration_non_actionable_resolved = [
        r for r in calibration_rows
        if not bool(r.get("actionable")) and bool(r.get("resolved_180m"))
    ]
    calibration_non_actionable_plus5 = sum(
        bool(r.get("outcome_plus5"))
        for r in calibration_non_actionable_resolved
    )
    calibration_control_plus5 = sum(
        bool(r.get("outcome_plus5")) for r in calibration_resolved_controls
    )

    calibration_summary = {
        "calibration_version": current_calibration or None,
        "registered_episodes": len(calibration_rows),
        "resolved_180m": sum(
            bool(r.get("resolved_180m")) for r in calibration_rows
        ),
        "actionable_registered": len(calibration_actionable),
        "actionable_resolved_180m": len(calibration_resolved_actionable),
        "hard_control_registered": len(calibration_controls),
        "hard_control_resolved_180m": len(calibration_resolved_controls),
        "precision_plus3_180m_pct": _pct(
            calibration_actionable_plus3,
            len(calibration_resolved_actionable),
        ),
        "false_positive_proxy_pct": _pct(
            len(calibration_resolved_actionable) - calibration_actionable_plus3,
            len(calibration_resolved_actionable),
        ),
        "non_actionable_plus5_miss_proxy_pct": _pct(
            calibration_non_actionable_plus5,
            len(calibration_non_actionable_resolved),
        ),
        "hard_control_plus5_miss_proxy_pct": _pct(
            calibration_control_plus5,
            len(calibration_resolved_controls),
        ),
        "by_lane": {
            key: _group_summary(value)
            for key, value in sorted(calibration_lanes.items())
        },
        "by_action": {
            key: _group_summary(value)
            for key, value in sorted(calibration_actions.items())
        },
    }

    summary = {
        "registered_episodes": len(rows),
        "resolved_180m": sum(bool(r.get("resolved_180m")) for r in rows),
        "actionable_registered": len(actionable),
        "actionable_resolved_180m": len(resolved_actionable),
        "hard_control_registered": len(hard_controls),
        "hard_control_resolved_180m": len(resolved_controls),
        "precision_plus3_180m_pct": _pct(actionable_plus3, len(resolved_actionable)),
        "false_positive_proxy_pct": _pct(
            len(resolved_actionable) - actionable_plus3,
            len(resolved_actionable),
        ),
        "non_actionable_plus5_miss_proxy_pct": _pct(
            non_actionable_plus5,
            len(non_actionable_resolved),
        ),
        "hard_control_plus5_miss_proxy_pct": _pct(control_plus5, len(resolved_controls)),
        "by_lane": {key: _group_summary(value) for key, value in sorted(lanes.items())},
        "by_action": {key: _group_summary(value) for key, value in sorted(actions.items())},
        "calibration_cohort": calibration_summary,
        "sample_gate": {
            "source": "OPERATOR_RECOMMENDED_FORWARD_GATE_2026-09-26_NOT_SOP_CANONICAL",
            "scope": "CURRENT_CALIBRATION_ONLY",
            "calibration_version": current_calibration or None,
            "minimum_actionable_resolved": MIN_ACTIONABLE_RESOLVED,
            "minimum_fresh_resolved": MIN_FRESH_RESOLVED,
            "minimum_reaccel_resolved": MIN_REACCEL_RESOLVED,
            "minimum_second_leg_resolved": MIN_SECOND_LEG_RESOLVED,
            "minimum_hard_control_resolved": MIN_HARD_CONTROL_RESOLVED,
            "pass": calibration_sample_gate,
        },
        "promotion_status": (
            "SAMPLE_READY_MANUAL_REVIEW"
            if calibration_sample_gate
            else "FORWARD_COLLECTION_ONLY"
        ),
        "automatic_promotion": False,
        "promotion_decision": "NOT_PERFORMED",
    }

    state = {
        "model": f"{MODEL}_STATE",
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": observed_at,
        "registrations": registrations,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
    }
    snapshot = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": observed_at,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "shadow_only": True,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "forward_measurement": {
            "price_source": "MICRO_SONAR_1M_SNAPSHOT",
            "decision_context_fields_persisted": True,
            "mfe_mae_semantics": "SNAPSHOT_BASED_NOT_INTRABAR_EXTREME",
            "hit_thresholds_pct": list(HITS),
            "milestones_min": list(MILESTONES),
        },
        "summary": summary,
        "registrations": rows,
    }
    return snapshot, state, events
