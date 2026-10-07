from __future__ import annotations

"""Research-only structure adapter for Capital Rotation V2.

This module projects existing Spot Fast Qualification / Unified Sonar evidence
into one stable Capital Rotation structure contract. It does not recalculate
1H/15M/5M market structure and has no READY or execution authority.
"""

from math import isfinite
from typing import Any, Mapping

MODEL = "SPOT_V4_CAPITAL_ROTATION_STRUCTURE_ADAPTER_V1"
SCHEMA_VERSION = "1.0.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _num(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if isfinite(number) else None


def _rows(payload: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    raw = payload.get("rows") or []
    if isinstance(raw, Mapping):
        return [row for row in raw.values() if isinstance(row, Mapping)]
    if isinstance(raw, list):
        return [row for row in raw if isinstance(row, Mapping)]
    return []


def _index(payload: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    result: dict[str, Mapping[str, Any]] = {}
    for row in _rows(payload):
        symbol = str(row.get("symbol") or "").upper().strip()
        if symbol:
            result[symbol] = row
    return result


def _explicit_trigger_level(row: Mapping[str, Any]) -> tuple[float | None, float | None]:
    """Return only an already-emitted trigger level/distance.

    price_at_decision is intentionally not treated as trigger_price.
    """
    precursor = _map(row.get("major_mover_precursor"))
    trigger = _map(precursor.get("trigger"))
    price = None
    for key in ("trigger_price", "price", "level"):
        price = _num(trigger.get(key))
        if price is not None:
            break
    return price, _num(trigger.get("distance_pct"))


def _zone_retest(sr: Mapping[str, Any]) -> tuple[bool | None, bool | None, str | None]:
    zones = []
    for role in ("nearest_support", "nearest_resistance"):
        zone = _map(sr.get(role))
        if zone:
            zones.append((role, zone))
    if not zones:
        return None, None, None

    accepted = [
        (role, zone)
        for role, zone in zones
        if zone.get("accepted_retest") is True
    ]
    if not accepted:
        return False, False, None

    held = [
        (role, zone)
        for role, zone in accepted
        if str(zone.get("state") or "").upper() == "ACTIVE"
        and not zone.get("mitigated_at")
    ]
    source = ",".join(role for role, _ in accepted)
    return True, bool(held), source


def adapt_structure_row(
    fast_row: Mapping[str, Any],
    *,
    sonar_row: Mapping[str, Any] | None = None,
    fast_source_model: Any = None,
    fast_source_schema_version: Any = None,
    sonar_source_model: Any = None,
    sonar_source_schema_version: Any = None,
    sonar_source_evaluated_at: Any = None,
) -> dict[str, Any]:
    symbol = str(fast_row.get("symbol") or "").upper().strip()
    snapshot = _map(fast_row.get("decision_snapshot"))
    setup_1h = _map(fast_row.get("setup_1h"))
    structure_15m = _map(fast_row.get("structure_15m"))
    execution_5m = _map(fast_row.get("execution_5m"))
    sr = _map(fast_row.get("support_resistance"))
    authority = _map(sr.get("fast_resistance_authority"))

    breakout_1h = snapshot.get("breakout_1h")
    breakout_15m = snapshot.get("breakout_15m")
    breakout_5m = snapshot.get("breakout_5m")
    if breakout_5m is None:
        breakout_5m = execution_5m.get("breakout")
    reclaim_5m = snapshot.get("reclaim_5m")
    if reclaim_5m is None:
        reclaim_5m = execution_5m.get("reclaim")

    breakout_flags = [
        value
        for value in (breakout_1h, breakout_15m, breakout_5m)
        if isinstance(value, bool)
    ]
    breakout_detected = any(breakout_flags) if breakout_flags else None

    accepted_15m = structure_15m.get("accepted")
    execution_pass = execution_5m.get("pass")
    breakout_close_accepted = (
        bool(
            breakout_detected
            and accepted_15m is True
            and execution_pass is True
        )
        if breakout_detected is not None
        else None
    )

    failed_reclaim_raw = snapshot.get("current_reclaim_failure")
    if isinstance(failed_reclaim_raw, bool):
        failed_reclaim = failed_reclaim_raw
    elif isinstance(fast_row.get("reason_codes"), list):
        failed_reclaim = (
            "FAILED_RECLAIM"
            in {
                str(x).upper()
                for x in (fast_row.get("reason_codes") or [])
            }
        )
    else:
        failed_reclaim = None

    sonar = _map(sonar_row)
    sonar_decay = {
        str(x).upper()
        for x in (sonar.get("decay_flags") or [])
    }
    failed_breakout = (
        "FAILED_BREAKOUT" in sonar_decay
        if sonar_row is not None
        else None
    )

    retest_detected, retest_held, retest_source = _zone_retest(sr)
    trigger_price, trigger_distance_pct = _explicit_trigger_level(fast_row)

    if failed_reclaim:
        trigger_type = "FAILED_RECLAIM"
    elif failed_breakout is True:
        trigger_type = "FAILED_BREAKOUT"
    elif reclaim_5m is True:
        trigger_type = "RECLAIM_5M"
    elif breakout_1h is True:
        trigger_type = "BREAKOUT_1H"
    elif breakout_15m is True:
        trigger_type = "BREAKOUT_15M"
    elif breakout_5m is True:
        trigger_type = "BREAKOUT_5M"
    elif accepted_15m is True:
        trigger_type = "ACCEPTED_15M"
    else:
        trigger_type = None

    setup_1h_pass = setup_1h.get("pass")
    structure_inputs_known = all(
        isinstance(value, bool)
        for value in (
            setup_1h_pass,
            accepted_15m,
            execution_pass,
            failed_reclaim,
            failed_breakout,
        )
    )
    structure_event = bool(
        breakout_detected is True
        or reclaim_5m is True
    )
    if failed_reclaim is True or failed_breakout is True:
        trigger_accepted = False
    elif not structure_inputs_known:
        trigger_accepted = None
    else:
        trigger_accepted = bool(
            setup_1h_pass is True
            and accepted_15m is True
            and execution_pass is True
            and structure_event
        )

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "symbol": symbol,
        "source_status": "AVAILABLE" if symbol else "INVALID_SYMBOL",
        "source_evaluated_at": fast_row.get("evaluated_at"),
        "trigger_type": trigger_type,
        "trigger_price": trigger_price,
        "trigger_distance_pct": trigger_distance_pct,
        "breakout_detected": breakout_detected,
        "breakout_close_accepted": breakout_close_accepted,
        "reclaim_detected": (
            bool(reclaim_5m)
            if isinstance(reclaim_5m, bool)
            else None
        ),
        "retest_detected": retest_detected,
        "retest_held": retest_held,
        "failed_breakout": failed_breakout,
        "failed_reclaim": failed_reclaim,
        "trigger_accepted": trigger_accepted,
        "structure_context": {
            "structure_1h_pass": (
                bool(setup_1h.get("pass"))
                if isinstance(setup_1h.get("pass"), bool)
                else None
            ),
            "structure_15m_pass": (
                bool(structure_15m.get("pass"))
                if isinstance(structure_15m.get("pass"), bool)
                else None
            ),
            "execution_5m_pass": (
                bool(execution_pass)
                if isinstance(execution_pass, bool)
                else None
            ),
            "accepted_15m": (
                bool(accepted_15m)
                if isinstance(accepted_15m, bool)
                else None
            ),
            "breakout_1h": (
                bool(breakout_1h)
                if isinstance(breakout_1h, bool)
                else None
            ),
            "breakout_15m": (
                bool(breakout_15m)
                if isinstance(breakout_15m, bool)
                else None
            ),
            "breakout_5m": (
                bool(breakout_5m)
                if isinstance(breakout_5m, bool)
                else None
            ),
            "reclaim_5m": (
                bool(reclaim_5m)
                if isinstance(reclaim_5m, bool)
                else None
            ),
            "resistance_authority_state": authority.get("state"),
            "resistance_gate_pass": sr.get("fast_resistance_gate_pass"),
            "retest_source": retest_source,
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
            "qualification_status": fast_row.get("qualification_status"),
            "candidate_stage": fast_row.get("candidate_stage"),
            "sonar_model": sonar_source_model,
            "sonar_schema_version": sonar_source_schema_version,
            "sonar_evaluated_at": (
                sonar.get("evaluated_at")
                or sonar_source_evaluated_at
            ),
            "failed_breakout_source": (
                "UNIFIED_SONAR_DECAY_FLAGS"
                if sonar_row is not None
                else "UNAVAILABLE"
            ),
            "failed_reclaim_source": "FAST_QUALIFICATION_DECISION_SNAPSHOT",
            "trigger_price_semantics": "EXPLICIT_UPSTREAM_TRIGGER_LEVEL_ONLY",
            "retest_semantics": "SNR_ACCEPTED_RETEST_ACTIVE_UNMITIGATED_ZONE",
        },
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }


def build_structure_adapter_snapshot(
    *,
    fast_qualification: Mapping[str, Any],
    unified_sonar: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    fast_rows = _rows(fast_qualification)
    sonar_payload = unified_sonar or {}
    sonar_idx = _index(sonar_payload)

    rows: dict[str, dict[str, Any]] = {}
    for row in fast_rows:
        symbol = str(row.get("symbol") or "").upper().strip()
        if not symbol:
            continue
        rows[symbol] = adapt_structure_row(
            row,
            sonar_row=sonar_idx.get(symbol),
            fast_source_model=fast_qualification.get("model"),
            fast_source_schema_version=fast_qualification.get("schema_version"),
            sonar_source_model=sonar_payload.get("model"),
            sonar_source_schema_version=sonar_payload.get("schema_version"),
            sonar_source_evaluated_at=sonar_payload.get("evaluated_at"),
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
        "contract_fields": [
            "trigger_type",
            "trigger_price",
            "trigger_distance_pct",
            "breakout_detected",
            "breakout_close_accepted",
            "reclaim_detected",
            "retest_detected",
            "retest_held",
            "failed_breakout",
            "failed_reclaim",
            "trigger_accepted",
        ],
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "rows": rows,
    }
