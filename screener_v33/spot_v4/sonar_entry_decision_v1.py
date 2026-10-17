from __future__ import annotations

from collections import Counter
from copy import deepcopy
from datetime import UTC, datetime
import hashlib
from typing import Any, Mapping

from screener_v33.spot_v4.timing_recheck_advisory_v22 import timing_recheck

MODEL = "SPOT_V4_SONAR_ENTRY_DECISION_V1"
SCHEMA_VERSION = "1.2.0"
FRESH_DECISION_MAX_AGE_SECONDS = 120
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"
CALIBRATION_VERSION = "ACTIONABLE_CALIBRATION_V1_2026-09-27"
BREAKOUT_RS1_SLOPE_MIN_PP = 0.8

ACTIONABLE = {"DIRECT_ENTRY", "BREAKOUT_CONFIRMATION"}
VALID_ACTIONS = {
    "DIRECT_ENTRY",
    "BREAKOUT_CONFIRMATION",
    "WAIT_RETEST",
    "WAIT_PULLBACK",
    "WAIT_RECLAIM",
    "CHASE",
    "INVALID",
}


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _float(value: Any) -> float | None:
    try:
        if value in (None, ""):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _iso(value: datetime | None = None) -> str:
    stamp = value or datetime.now(UTC)
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _parse_ts(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC)


def _decision_lane(row: Mapping[str, Any]) -> str:
    sonar = _map(row.get("sonar_context"))
    activity = str(sonar.get("activity_state") or "")
    motion = str(sonar.get("motion_lane") or "")
    status = str(row.get("qualification_status") or "")
    if activity == "SECOND_LEG" or status == "SECOND_LEG_ARMED":
        return "SECOND_LEG"
    if activity == "REACCELERATION" or motion == "REACCEL" or status == "REACCEL_WATCH":
        return "REACCEL"
    return "FRESH"


def _action_for(row: Mapping[str, Any]) -> tuple[str, str]:
    status = str(row.get("qualification_status") or "")
    mapping = {
        "EARLY_ENTRY_VALID": ("DIRECT_ENTRY", "EARLY"),
        "BREAKOUT_CONFIRMATION": ("BREAKOUT_CONFIRMATION", "CONFIRMATION"),
        "SECOND_LEG_ARMED": ("DIRECT_ENTRY", "SECOND_LEG"),
        "REACCEL_WATCH": ("WAIT_RETEST", "REACCEL"),
        "WAIT_RETEST": ("WAIT_RETEST", "RETEST"),
        "WAIT_PULLBACK": ("WAIT_PULLBACK", "PULLBACK"),
        "WAIT_RECLAIM": ("WAIT_RECLAIM", "RECLAIM"),
        "CHASE": ("CHASE", "CHASE"),
        "INVALID": ("INVALID", "INVALID"),
    }
    action, mode = mapping.get(status, ("INVALID", "UNMAPPED"))

    sr = _map(row.get("support_resistance"))
    rs = _map(row.get("relative_strength"))
    btc = _map(row.get("btc_context"))
    stage = str(row.get("candidate_stage") or "")

    resistance_authority = _map(sr.get("fast_resistance_authority"))
    resistance_breakout_accepted = bool(
        resistance_authority.get("state") == "BREAKOUT_ACCEPTED"
        and sr.get("fast_resistance_gate_pass") is True
    )
    if (
        action in ACTIONABLE
        and bool(sr.get("inside_active_resistance"))
        and not resistance_breakout_accepted
    ):
        return "WAIT_RECLAIM", "ACTIVE_RESISTANCE_RECLAIM"
    if action in ACTIONABLE and str(rs.get("verdict") or "") == "WEAK":
        return "WAIT_RETEST", "RS_REVALIDATION"
    if action in ACTIONABLE and str(btc.get("verdict") or "") == "FAIL":
        return "WAIT_RETEST", "BTC_CONTEXT_REVALIDATION"
    if action in ACTIONABLE and stage in {"POST_EXPANSION_RETEST", "FAILED_RECLAIM", "VERTICAL_CHASE"}:
        return ("CHASE", "POST_EXPANSION_CHASE") if stage == "VERTICAL_CHASE" else ("WAIT_RECLAIM", "POST_EXPANSION_RECLAIM")

    lane = _decision_lane(row)
    if action in ACTIONABLE and lane == "REACCEL":
        return "WAIT_RETEST", "REACCEL_RETEST_REQUIRED_V1"

    rs_slope_1h = _float(rs.get("rs_slope_1h_pp"))
    if (
        action == "BREAKOUT_CONFIRMATION"
        and lane == "FRESH"
        and (
            rs_slope_1h is None
            or rs_slope_1h < BREAKOUT_RS1_SLOPE_MIN_PP
        )
    ):
        return "WAIT_RETEST", "BREAKOUT_RS_SLOPE_REVALIDATION_V1"

    return action, mode


def _major_mover_fast_provenance(
    row: Mapping[str, Any],
    *,
    action: str,
    lane: str,
) -> dict[str, Any]:
    precursor = _map(row.get("major_mover_precursor"))
    precursor_state = str(
        precursor.get("state")
        or _map(row.get("sonar_context")).get("major_mover_state")
        or "NONE"
    )
    eligible_state = precursor_state in {
        "PRE_HYPER_WATCH",
        "HYPER_ARMED",
        "IGNITION_READY",
        "IGNITION_ACTIVE",
    }
    stage = str(row.get("candidate_stage") or "")
    eligible = bool(
        action in ACTIONABLE
        and eligible_state
        and stage not in {"VERTICAL_CHASE", "FAILED_RECLAIM", "POST_EXPANSION_RETEST"}
    )
    subtype = None
    if eligible:
        families = {str(x) for x in (precursor.get("feature_families") or [])}
        catalyst = _map(precursor.get("catalyst"))
        positioning = _map(precursor.get("positioning"))
        if lane == "SECOND_LEG":
            subtype = "SECOND_LEG"
        elif lane == "REACCEL":
            subtype = "REACCELERATION"
        elif bool(catalyst.get("fresh")) or "CATALYST" in families:
            subtype = "CATALYST_BREAKOUT"
        elif (
            "POSITIONING_ASYMMETRY" in families
            or str(positioning.get("state") or "") == "ASYMMETRIC"
        ):
            subtype = "SQUEEZE"
        else:
            subtype = "FRESH_IGNITION"
    return {
        "eligible": eligible,
        "badge": "⚡ MAJOR MOVER FAST" if eligible else None,
        "subtype": subtype,
        "precursor_state": precursor_state,
        "provenance_only": True,
        "changes_decision_authority": False,
        "changes_chase_guard": False,
    }


def _decision_id(symbol: str, seq: int) -> str:
    raw = f"{MODEL}|{symbol}|{seq}".encode()
    return "SD-" + hashlib.sha256(raw).hexdigest()[:20]


def build_decision_snapshot(
    qualification_payload: Mapping[str, Any],
    *,
    prior_state: Mapping[str, Any] | None = None,
    evaluated_at: datetime | None = None,
) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    now = evaluated_at or datetime.now(UTC)
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)
    observed_at = _iso(now)

    prior = deepcopy(dict(prior_state or {}))
    contexts = dict(prior.get("contexts") or {})
    events: list[dict[str, Any]] = []
    rows: list[dict[str, Any]] = []

    for raw in qualification_payload.get("rows") or []:
        if not isinstance(raw, Mapping):
            continue
        symbol = str(raw.get("symbol") or "").upper()
        if not symbol:
            continue
        action, mode = _action_for(raw)
        if action not in VALID_ACTIONS:
            raise ValueError("ENTRY_DECISION_ACTION_INVALID")
        lane = _decision_lane(raw)
        # Add an observational timing decision; never replace the canonical
        # action, decision_key, READY authority, or entry lifecycle.
        timing_advisory = timing_recheck(
            raw,
            trading_lane="FAST",
            evaluated_at=observed_at,
            closed_bar_at=_map(raw.get("decision_snapshot")).get("verified_closed_5m_at"),
        )
        qualification_status = str(raw.get("qualification_status") or "")
        fast_strength_context = deepcopy(_map(raw.get("fast_strength_context")))
        fast_strength_episode_id = str(fast_strength_context.get("episode_id") or "")
        decision_key = (
            f"{action}|{mode}|{lane}|{qualification_status}|{fast_strength_episode_id}"
        )

        old = _map(contexts.get(symbol))
        transition_event = None
        old_key = str(old.get("decision_key") or "")
        if old_key == decision_key and old.get("decision_id"):
            seq = int(old.get("decision_seq") or 1)
            decision_id = str(old.get("decision_id"))
            decision_at = str(old.get("decision_at") or observed_at)
            anchor_price = old.get("anchor_price")
        else:
            seq = int(old.get("decision_seq") or 0) + 1
            decision_id = _decision_id(symbol, seq)
            decision_at = observed_at
            anchor_price = _map(raw.get("decision_snapshot")).get("price_at_decision")
            transition_event = {
                "model": f"{MODEL}_EVENT",
                "schema_version": SCHEMA_VERSION,
                "observed_at": observed_at,
                "symbol": symbol,
                "event": "ENTRY_DECISION_CHANGED",
                "from": old.get("action"),
                "to": action,
                "decision_id": decision_id,
                "decision_authority": DECISION_AUTHORITY,
                "execution_effect": EXECUTION_EFFECT,
            }
            events.append(transition_event)

        actionable = action in ACTIONABLE
        reason_codes = sorted(set(str(x) for x in (raw.get("reason_codes") or [])))
        if mode == "REACCEL_RETEST_REQUIRED_V1":
            reason_codes.append("CALIBRATION_REACCEL_REQUIRES_RETEST")
        if mode == "BREAKOUT_RS_SLOPE_REVALIDATION_V1":
            reason_codes.append("CALIBRATION_BREAKOUT_RS1_SLOPE_LT_0P8_OR_MISSING")
        if not actionable and action.startswith("WAIT"):
            reason_codes.append("WAIT_IS_ACTIONABLE_DECISION_NOT_ENTRY")

        if transition_event is not None:
            # Add only T0 source facts already consumed by this decision.
            # Legacy journals lacked this, so old MBL waits cannot be
            # retrospectively assigned a specific override reason.
            sr = _map(raw.get("support_resistance"))
            rs = _map(raw.get("relative_strength"))
            transition_event.update({
                "qualification_status": qualification_status,
                "entry_mode": mode,
                "decision_lane": lane,
                "reason_codes": sorted(set(reason_codes)),
                "rs_verdict": rs.get("verdict"),
                "rs_slope_1h_pp": _float(rs.get("rs_slope_1h_pp")),
                "btc_verdict": _map(raw.get("btc_context")).get("verdict"),
                "flow_pass": _map(raw.get("flow")).get("pass"),
                "inside_active_resistance": sr.get("inside_active_resistance"),
                "fast_resistance_authority_state": _map(
                    sr.get("fast_resistance_authority")
                ).get("state"),
                "fast_resistance_gate_pass": sr.get("fast_resistance_gate_pass"),
                "qualification_evaluated_at": qualification_payload.get("evaluated_at"),
                "ready_mutation": False,
                "paper_mutation": False,
                "be_mutation": False,
                "live_order_change": False,
            })

        row = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "decision_id": decision_id,
            "decision_seq": seq,
            "decision_at": decision_at,
            "evaluated_at": observed_at,
            "symbol": symbol,
            "fast_strength_context": fast_strength_context,
            "fast_strength_episode_id": fast_strength_episode_id or None,
            "action": action,
            "entry_mode": mode,
            "decision_lane": lane,  # legacy FRESH/REACCEL/SECOND_LEG movement mode
            "trading_lane": "FAST",
            "movement_stage": raw.get("candidate_stage"),
            "timing_advisory_v22": timing_advisory,
            "calibration_version": CALIBRATION_VERSION,
            "calibration": {
                "breakout_rs1_slope_min_pp": BREAKOUT_RS1_SLOPE_MIN_PP,
                "reaccel_actionable_requires_retest": True,
                "source_evidence": "50_RESOLVED_ACTIONABLE_EPISODES_2026-09-27",
            },
            "actionable_entry_shadow": actionable,
            "anchor_price": anchor_price,
            "qualification_status": qualification_status,
            "candidate_stage": raw.get("candidate_stage"),
            "reason_codes": sorted(set(reason_codes)),
            "decision_snapshot": deepcopy(_map(raw.get("decision_snapshot"))),
            "setup_1h": deepcopy(_map(raw.get("setup_1h"))),
            "structure_15m": deepcopy(_map(raw.get("structure_15m"))),
            "execution_5m": deepcopy(_map(raw.get("execution_5m"))),
            "relative_strength": deepcopy(_map(raw.get("relative_strength"))),
            "flow": deepcopy(_map(raw.get("flow"))),
            "extension": deepcopy(_map(raw.get("extension"))),
            "support_resistance": deepcopy(_map(raw.get("support_resistance"))),
            "target_feasibility": deepcopy(_map(raw.get("target_feasibility"))),
            "btc_context": deepcopy(_map(raw.get("btc_context"))),
            "sonar_context": deepcopy(_map(raw.get("sonar_context"))),
            "major_mover_precursor": deepcopy(_map(raw.get("major_mover_precursor"))),
            "major_mover_fast": _major_mover_fast_provenance(
                raw,
                action=action,
                lane=lane,
            ),
            "forward_validation_checkpoints_pct": [3.0, 5.0, 8.0, 10.0],
            "active_target_path": (
                "SHADOW_FORWARD_PATH_ACTIVATED"
                if actionable
                else "NOT_ACTIVATED_WAIT_OR_AVOID"
            ),
            "decision_authority": DECISION_AUTHORITY,
            "execution_effect": EXECUTION_EFFECT,
            "shadow_only": True,
            "ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        }
        rows.append(row)
        contexts[symbol] = {
            "symbol": symbol,
            "decision_id": decision_id,
            "decision_seq": seq,
            "decision_key": decision_key,
            "decision_at": decision_at,
            "anchor_price": anchor_price,
            "action": action,
            "entry_mode": mode,
            "decision_lane": lane,
            "qualification_status": qualification_status,
            "fast_strength_episode_id": fast_strength_episode_id or None,
            "last_evaluated_at": observed_at,
            "actionable_entry_shadow": actionable,
        }

    rows.sort(key=lambda row: (
        0 if row["actionable_entry_shadow"] else 1,
        row["action"],
        row["symbol"],
    ))
    counts = Counter(row["action"] for row in rows)
    snapshot = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": observed_at,
        "upstream_model": qualification_payload.get("model"),
        "upstream_evaluated_at": qualification_payload.get("evaluated_at"),
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "shadow_only": True,
        "automatic_promotion": False,
        "calibration_version": CALIBRATION_VERSION,
        "calibration_policy": {
            "breakout_rs1_slope_min_pp": BREAKOUT_RS1_SLOPE_MIN_PP,
            "reaccel_actionable_requires_retest": True,
            "historical_actionable_n": 50,
            "historical_plus3_winners": 8,
            "historical_breakout_n": 39,
            "historical_breakout_plus3": 5,
            "historical_reaccel_n": 7,
            "historical_reaccel_plus3": 0,
            "shadow_only": True,
        },
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "counts": {
            "decisions_this_cycle": len(rows),
            "actionable_this_cycle": sum(bool(row["actionable_entry_shadow"]) for row in rows),
            "actions": dict(sorted(counts.items())),
        },
        "rows": rows,
    }
    state = {
        "model": f"{MODEL}_STATE",
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": observed_at,
        "contexts": contexts,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
    }
    return snapshot, state, events


def build_fresh_registry(
    decision_snapshot: Mapping[str, Any],
    *,
    prior_registry: Mapping[str, Any] | None = None,
    evaluated_at: datetime | None = None,
    max_age_seconds: int = FRESH_DECISION_MAX_AGE_SECONDS,
) -> dict[str, Any]:
    """Merge current-cycle decisions with still-fresh prior per-symbol decisions.

    Freshness is always measured from each row's own evaluated_at. Retaining a
    row never refreshes its timestamp, so bounded Sonar coverage cannot turn a
    stale decision into a fresh one merely by carrying it forward.
    """
    now = evaluated_at or _parse_ts(decision_snapshot.get("evaluated_at")) or datetime.now(UTC)
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)
    now = now.astimezone(UTC)
    max_age_seconds = max(1, int(max_age_seconds))

    by_symbol: dict[str, dict[str, Any]] = {}
    for raw in _map(prior_registry).get("rows") or []:
        if not isinstance(raw, Mapping):
            continue
        symbol = str(raw.get("symbol") or "").upper()
        stamp = _parse_ts(raw.get("evaluated_at"))
        if not symbol or stamp is None:
            continue
        age = (now - stamp).total_seconds()
        if -5.0 <= age <= float(max_age_seconds):
            by_symbol[symbol] = deepcopy(dict(raw))

    for raw in decision_snapshot.get("rows") or []:
        if not isinstance(raw, Mapping):
            continue
        symbol = str(raw.get("symbol") or "").upper()
        stamp = _parse_ts(raw.get("evaluated_at"))
        if not symbol or stamp is None:
            continue
        age = (now - stamp).total_seconds()
        if -5.0 <= age <= float(max_age_seconds):
            by_symbol[symbol] = deepcopy(dict(raw))
        else:
            by_symbol.pop(symbol, None)

    rows = list(by_symbol.values())
    rows.sort(key=lambda row: (
        0 if row.get("actionable_entry_shadow") is True else 1,
        str(row.get("action") or ""),
        str(row.get("symbol") or ""),
    ))
    return {
        "model": f"{MODEL}_FRESH_REGISTRY",
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(now),
        "max_age_seconds": max_age_seconds,
        "freshness_basis": "ROW_EVALUATED_AT_NOT_REGISTRY_REFRESH_TIME",
        "counts": {
            "fresh_decisions": len(rows),
            "actionable": sum(row.get("actionable_entry_shadow") is True for row in rows),
        },
        "rows": rows,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }
