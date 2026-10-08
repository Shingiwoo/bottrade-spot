from __future__ import annotations

"""M9F planning-only checkpoint and causal source gate.

No timers, services, network calls, writes or trading authority. This component
is intentionally NOT integrated into automation_tick until real timestamped
BTC and US2Y/US10Y/DXY/oil source adapters have been validated.
"""
from datetime import UTC, datetime, timedelta
import math
from typing import Any, Mapping
from .macro_automation_v1 import build_due_job
from .macro_reaction_snapshot_v1 import POST_EVENT_CHECKPOINTS, CHECKPOINT_OFFSETS_SECONDS

MODEL = "SPOT_V4_MACRO_M9F_REACTION_PLAN_V1"
JOB_TYPE = "M3_REACTION_CHECKPOINT"
CROSS_FIELDS = ("us2y", "us10y", "dxy", "oil")
REQUIRED_SOURCES = (
    "BTC_SOP_ANALYSIS_PACKET_V2", "BTC_SPOT_FLOW", "BTC_FUTURES_FLOW",
    "US2Y_TIMESTAMPED", "US10Y_TIMESTAMPED", "DXY_TIMESTAMPED",
    "OIL_TIMESTAMPED",
)
# Prevent treating the current BTC price as the historical T+5m price.
MAX_CHECKPOINT_DELAY_SECONDS = {
    "T0": 300, "T+5M": 120, "T+15M": 180, "T+1H": 300, "T+4H": 600,
}
MAX_SOURCE_AGE_SECONDS = {
    "T0": 120, "T+5M": 120, "T+15M": 180, "T+1H": 300, "T+4H": 600,
}
AUTHORITY = {"decision_authority": "NONE", "ready_effect": "NONE", "execution_effect": "NONE"}


class M9FPlanningError(ValueError):
    pass


def _ts(value: Any) -> datetime:
    try:
        point = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise M9FPlanningError("INVALID_TIMESTAMP") from exc
    if point.utcoffset() is None:
        raise M9FPlanningError("TIMEZONE_REQUIRED")
    return point.astimezone(UTC)


def _verified_event(state: Mapping[str, Any]) -> bool:
    return bool(
        state.get("schema") == "SPOT_V4_MACRO_EVENT_STATE_V1"
        and state.get("lifecycle") == "OFFICIAL_ACTUAL"
        and state.get("actual_status") == "OFFICIAL_VERIFIED"
        and state.get("actual_verified") is True
        and state.get("event_id")
        and state.get("event_state_id")
        and state.get("baseline_id")
        and state.get("scheduled_at_utc")
        and state.get("actual_source")
    )


def build_m9f_checkpoint_plan(
    event_state: Mapping[str, Any],
    *,
    week_id: str,
) -> dict[str, Any]:
    if not _verified_event(event_state):
        raise M9FPlanningError("M2_OFFICIAL_ACTUAL_REQUIRED")
    release = _ts(event_state["scheduled_at_utc"])
    jobs = []
    for checkpoint in POST_EVENT_CHECKPOINTS:
        due = release + timedelta(seconds=CHECKPOINT_OFFSETS_SECONDS[checkpoint])
        expires = due + timedelta(seconds=MAX_CHECKPOINT_DELAY_SECONDS[checkpoint])
        jobs.append(build_due_job(
            job_type=JOB_TYPE,
            week_id=week_id,
            event_id=str(event_state["event_id"]),
            event_cluster_id=event_state.get("event_cluster_id"),
            checkpoint=checkpoint,
            due_at=due,
            not_before=due,
            expires_at=expires,
            max_attempts=3,
            source_requirements=REQUIRED_SOURCES,
        ))
    return {
        "schema": MODEL, "status": "PLAN_ONLY_NOT_ACTIVATED",
        "event_id": event_state["event_id"],
        "event_state_id": event_state["event_state_id"],
        "week_id": week_id,
        "jobs": jobs,
        "service_created": False,
        "timer_created": False,
        "network_call_count": 0,
        "pointer_mutation": False,
        **AUTHORITY,
    }


def evaluate_m9f_source_gate(
    event_state: Mapping[str, Any],
    *,
    checkpoint: str,
    observed_at: datetime,
    btc_packet: Mapping[str, Any] | None,
    cross_market: Mapping[str, Any] | None,
) -> dict[str, Any]:
    """No official event -> block; no source -> WAIT, never fabricate snapshot."""
    if not _verified_event(event_state):
        return {"status": "WAIT_OFFICIAL_ACTUAL", "reasons": ["M2_OFFICIAL_ACTUAL_NOT_VERIFIED"], **AUTHORITY}
    if checkpoint not in POST_EVENT_CHECKPOINTS:
        raise M9FPlanningError("CHECKPOINT_INVALID")
    release = _ts(event_state["scheduled_at_utc"])
    when = _ts(observed_at)
    due = release + timedelta(seconds=CHECKPOINT_OFFSETS_SECONDS[checkpoint])
    try:
        official_observed = _ts(event_state.get("observed_at"))
        if official_observed > when:
            return {"status": "WAIT_OFFICIAL_ACTUAL", "reasons": ["M2_STATE_FROM_FUTURE"], **AUTHORITY}
    except M9FPlanningError:
        return {"status": "WAIT_OFFICIAL_ACTUAL", "reasons": ["M2_STATE_TIMESTAMP_INVALID"], **AUTHORITY}
    if when < due:
        return {"status": "NOT_DUE", "reasons": ["CHECKPOINT_IN_FUTURE"], **AUTHORITY}
    if (when - due).total_seconds() > MAX_CHECKPOINT_DELAY_SECONDS[checkpoint]:
        return {"status": "MISSED_NO_CAUSAL_SNAPSHOT", "reasons": ["CHECKPOINT_TIME_WINDOW_EXPIRED"], **AUTHORITY}

    reasons = []
    btc = dict(btc_packet or {})
    if btc.get("symbol") != "BTCUSDT" or btc.get("packet_version") != "SOP_ANALYSIS_DATA_PACKET_V2":
        reasons.append("BTC_SOP_PACKET_MISSING_OR_WRONG_SYMBOL")
    else:
        generated = btc.get("generated_at")
        try:
            age = (when - _ts(generated)).total_seconds()
            if not 0 <= age <= MAX_SOURCE_AGE_SECONDS[checkpoint]:
                reasons.append("BTC_PACKET_STALE_OR_LOOKAHEAD")
        except M9FPlanningError:
            reasons.append("BTC_PACKET_TIMESTAMP_INVALID")
        flow = btc.get("flow_positioning") or {}
        spot = flow.get("spot") or {}
        futures = flow.get("futures") or {}
        if (spot.get("volume_1h_quote") is None or spot.get("taker_buy_ratio_1h") is None):
            reasons.append("BTC_SPOT_FLOW_INCOMPLETE")
        if (not (futures.get("open_interest") or {}).get("current_open_interest_value")
                or not (futures.get("funding") or {}).get("last_funding_rate_pct") is not None
                or not (futures.get("taker_long_short") or {}).get("buy_sell_ratio") is not None):
            reasons.append("BTC_FUTURES_FLOW_INCOMPLETE")

    markets = cross_market or {}
    for name in CROSS_FIELDS:
        record = markets.get(name) or {}
        if not record.get("source") or record.get("value") is None:
            reasons.append(name.upper() + "_MISSING_SOURCE")
            continue
        if isinstance(record.get("value"), bool):
            reasons.append(name.upper() + "_INVALID_VALUE")
            continue
        try:
            if not math.isfinite(float(record["value"])):
                reasons.append(name.upper() + "_INVALID_VALUE")
        except (TypeError, ValueError):
            reasons.append(name.upper() + "_INVALID_VALUE")
        try:
            age = (when - _ts(record.get("observed_at"))).total_seconds()
            if not 0 <= age <= MAX_SOURCE_AGE_SECONDS[checkpoint]:
                reasons.append(name.upper() + "_STALE_OR_LOOKAHEAD")
        except M9FPlanningError:
            reasons.append(name.upper() + "_INVALID_TIMESTAMP")
    return {
        "status": "READY_FOR_M3_BUILDER" if not reasons else "WAIT_SOURCE",
        "reasons": sorted(set(reasons)),
        "checkpoint": checkpoint,
        "due_at": due.isoformat(),
        "network_call_count": 0,
        "pointer_mutation": False,
        **AUTHORITY,
    }