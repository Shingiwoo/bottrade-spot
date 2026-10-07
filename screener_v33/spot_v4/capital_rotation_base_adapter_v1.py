from __future__ import annotations

"""Research-only base/re-accumulation adapter for Capital Rotation V2.

Reuses existing Fast Qualification + Unified Sonar evidence. It does not
detect a new base from candles and has no READY or execution authority.
"""

from typing import Any, Mapping

MODEL = "SPOT_V4_CAPITAL_ROTATION_BASE_ADAPTER_V1"
SCHEMA_VERSION = "1.0.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _rows(payload: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    raw = payload.get("rows") or []
    if isinstance(raw, Mapping):
        return [row for row in raw.values() if isinstance(row, Mapping)]
    if isinstance(raw, list):
        return [row for row in raw if isinstance(row, Mapping)]
    return []


def _index(payload: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    return {
        str(row.get("symbol") or "").upper().strip(): row
        for row in _rows(payload)
        if str(row.get("symbol") or "").strip()
    }


def adapt_base_row(
    fast_row: Mapping[str, Any],
    *,
    sonar_row: Mapping[str, Any] | None = None,
    fast_source_model: Any = None,
    fast_source_schema_version: Any = None,
    sonar_source_model: Any = None,
    sonar_source_schema_version: Any = None,
) -> dict[str, Any]:
    symbol = str(fast_row.get("symbol") or "").upper().strip()
    snapshot = _map(fast_row.get("decision_snapshot"))
    sr = _map(fast_row.get("support_resistance"))
    support = _map(sr.get("nearest_support"))
    sonar = _map(sonar_row)
    features = _map(sonar.get("features"))
    leader_memory = _map(features.get("leader_memory"))

    accepted_retest = support.get("accepted_retest")
    support_active = (
        str(support.get("state") or "").upper() == "ACTIVE"
        and not support.get("mitigated_at")
    )
    accepted_15m = snapshot.get("ema13_15m_acceptance")
    micro_hl_5m = snapshot.get("micro_higher_low_5m")

    # A base is only declared when the existing source has an accepted support
    # retest and current structural acceptance. No candle/base detector is run.
    if accepted_retest is True:
        if (
            support_active
            and accepted_15m is True
            and micro_hl_5m is True
        ):
            base_valid: bool | None = True
        elif all(
            isinstance(value, bool)
            for value in (accepted_15m, micro_hl_5m)
        ):
            base_valid = False
        else:
            base_valid = None
    else:
        base_valid = None

    method = str(support.get("method") or "").upper()
    if accepted_retest is True:
        base_type = (
            "ROLE_REVERSAL_RETEST"
            if method == "ROLE_REVERSAL"
            else "SUPPORT_RETEST"
        )
        # last_touch_at is the causal confirmation time of the accepted retest.
        # Do not substitute origin_at when confirmation time is absent.
        base_timestamp = support.get("last_touch_at")
    else:
        base_type = None
        base_timestamp = None

    motion_lane = str(sonar.get("motion_lane") or "").upper()
    activity_state = str(sonar.get("activity_state") or "").upper()
    recovery_lane = snapshot.get("recovery_lane")
    reacceleration_context = bool(
        recovery_lane is True
        or motion_lane in {"REACCEL", "SECOND_LEG"}
        or activity_state in {"REACCELERATION", "SECOND_LEG"}
        or leader_memory.get("reacceleration_context") is True
    )

    if base_valid is True and reacceleration_context:
        reaccumulation_state = "REACCUMULATION_CONFIRMED"
    elif base_valid is True:
        reaccumulation_state = "STRUCTURAL_BASE_CONFIRMED"
    elif base_valid is False and reacceleration_context:
        reaccumulation_state = "RESET_INVALIDATED"
    elif reacceleration_context:
        reaccumulation_state = "REACCUMULATION_WATCH_NO_CONFIRMED_BASE"
    else:
        reaccumulation_state = None

    evidence_available = bool(
        accepted_retest is not None
        or recovery_lane is not None
        or motion_lane
        or activity_state
        or leader_memory
    )

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "symbol": symbol,
        "source_status": (
            "AVAILABLE"
            if symbol and evidence_available
            else "MISSING"
        ),
        "source_evaluated_at": fast_row.get("evaluated_at"),
        "base_type": base_type,
        "base_timestamp": base_timestamp,
        "base_valid": base_valid,
        "reaccumulation_state": reaccumulation_state,
        "base_evidence": {
            "accepted_support_retest": (
                bool(accepted_retest)
                if isinstance(accepted_retest, bool)
                else None
            ),
            "support_active_unmitigated": (
                bool(support_active) if support else None
            ),
            "support_timeframe": support.get("timeframe"),
            "support_method": support.get("method"),
            "support_zone_id": support.get("zone_id"),
            "support_origin_at": support.get("origin_at"),
            "support_available_at": support.get("available_at"),
            "support_last_touch_at": support.get("last_touch_at"),
            "accepted_15m": (
                bool(accepted_15m)
                if isinstance(accepted_15m, bool)
                else None
            ),
            "micro_higher_low_5m": (
                bool(micro_hl_5m)
                if isinstance(micro_hl_5m, bool)
                else None
            ),
            "recovery_lane": (
                bool(recovery_lane)
                if isinstance(recovery_lane, bool)
                else None
            ),
            "sonar_motion_lane": sonar.get("motion_lane"),
            "sonar_activity_state": sonar.get("activity_state"),
            "leader_reacceleration_context": (
                bool(leader_memory.get("reacceleration_context"))
                if "reacceleration_context" in leader_memory
                else None
            ),
        },
        "source_provenance": {
            "fast_qualification_model": (
                fast_source_model or fast_row.get("model")
            ),
            "fast_qualification_schema_version": (
                fast_source_schema_version
                or fast_row.get("schema_version")
            ),
            "fast_qualification_evaluated_at": fast_row.get("evaluated_at"),
            "unified_sonar_model": sonar_source_model,
            "unified_sonar_schema_version": sonar_source_schema_version,
            "unified_sonar_evaluated_at": sonar.get("evaluated_at"),
            "base_detection_semantics": (
                "ADAPTER_ONLY_ACCEPTED_SUPPORT_RETEST_PLUS_EXISTING_STRUCTURE"
            ),
            "base_timestamp_semantics": "ACCEPTED_RETEST_LAST_TOUCH_AT_ONLY",
            "breakout_origin_as_base": False,
            "major_mover_base_used": False,
        },
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }


def build_base_adapter_snapshot(
    *,
    fast_qualification: Mapping[str, Any],
    unified_sonar: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    sonar_payload = unified_sonar or {}
    sonar_idx = _index(sonar_payload)

    rows: dict[str, dict[str, Any]] = {}
    for row in _rows(fast_qualification):
        symbol = str(row.get("symbol") or "").upper().strip()
        if not symbol:
            continue
        rows[symbol] = adapt_base_row(
            row,
            sonar_row=sonar_idx.get(symbol),
            fast_source_model=fast_qualification.get("model"),
            fast_source_schema_version=fast_qualification.get("schema_version"),
            sonar_source_model=sonar_payload.get("model"),
            sonar_source_schema_version=sonar_payload.get("schema_version"),
        )

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "source_models": {
            "fast_qualification": fast_qualification.get("model"),
            "unified_sonar": sonar_payload.get("model"),
        },
        "source_evaluated_at": fast_qualification.get("evaluated_at"),
        "symbol_count": len(rows),
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "rows": rows,
    }
