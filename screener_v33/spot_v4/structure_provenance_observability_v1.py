from __future__ import annotations

"""Point-in-time structure provenance for Spot V4 research/paper observability.

This module does not detect market structure.  It serializes the already-owned
SMC evidence produced by :mod:`screener_v33.smc` and binds it to explicit
source timeframes.  Keeping detection and serialization separate prevents the
paper layer from silently inventing/reconstructing CHoCH/BOS evidence.
"""

from datetime import UTC, datetime
import hashlib
import json
from typing import Any, Mapping

MODEL = "SPOT_V4_STRUCTURE_PROVENANCE_OBSERVABILITY_V1"
SCHEMA_VERSION = "1.1.0"
EXECUTION_EFFECT = "NONE"
PRODUCTION_MUTATION = False
STRATEGY_MUTATION = False
READY_MUTATION = False
PAPER_EXECUTION_MUTATION = False
TELEGRAM_MUTATION = False
LIVE_ORDER_CHANGE = False
SELECTION_USES_OUTCOME = False
DECISION_TIME_TRIGGER_TYPE = "DECISION_TIME_CAUSAL_GEOMETRY_READY"


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    try:
        parsed = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _iso(value: Any) -> str | None:
    stamp = _ts(value)
    return stamp.isoformat().replace("+00:00", "Z") if stamp is not None else None


def _canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def _event_id(channel: str, timeframe: str, event: Mapping[str, Any]) -> str:
    identity = {
        "channel": channel,
        "timeframe": timeframe,
        "direction": event.get("direction"),
        "kind": event.get("kind"),
        "event_at": _iso(event.get("event_at")),
        "level": event.get("level"),
        "close": event.get("close"),
    }
    return "SMCEVT-" + hashlib.sha256(_canonical_json(identity).encode("utf-8")).hexdigest()[:20]


def _normalize_event(
    event: Any,
    *,
    channel: str,
    timeframe: str,
    decision_at: datetime,
) -> tuple[dict[str, Any] | None, str | None]:
    if not isinstance(event, Mapping):
        return None, None
    at = _ts(event.get("event_at"))
    if at is None:
        return None, f"{channel.upper()}_EVENT_TIMESTAMP_INVALID"
    if at > decision_at:
        return None, f"{channel.upper()}_EVENT_AFTER_DECISION"
    direction = str(event.get("direction") or "").upper()
    kind = str(event.get("kind") or "").upper()
    return {
        "event_id": _event_id(channel, timeframe, event),
        "channel": channel,
        "timeframe": str(timeframe).lower(),
        "direction": direction,
        "kind": kind,
        # Price is the close that confirmed the structural break.  The broken
        # pivot/structure level is preserved separately as `level`.
        "event_at": _iso(at),
        "price": event.get("close"),
        "level": event.get("level"),
        "break_pct": event.get("break_pct"),
        "pivot_confirmed_at": _iso(event.get("pivot_confirmed_at")),
    }, None


def _channel_sequence(
    payload: Any,
    *,
    channel: str,
    timeframe: str,
    decision_at: datetime,
) -> tuple[dict[str, Any], list[str]]:
    source = payload if isinstance(payload, Mapping) else {}
    errors: list[str] = []
    choch, error = _normalize_event(
        source.get("bullish_choch"), channel=channel, timeframe=timeframe, decision_at=decision_at
    )
    if error:
        errors.append(error)
    bos, error = _normalize_event(
        source.get("bullish_bos_after_choch"), channel=channel, timeframe=timeframe, decision_at=decision_at
    )
    if error:
        errors.append(error)
    if choch and bos:
        choch_at = _ts(choch.get("event_at"))
        bos_at = _ts(bos.get("event_at"))
        if choch_at is None or bos_at is None or bos_at <= choch_at:
            errors.append(f"{channel.upper()}_CHOCH_BOS_ORDER_INVALID")
            bos = None
    return {
        "channel": channel,
        "timeframe": str(timeframe).lower(),
        "fresh_bullish_choch_then_bos": bool(source.get("fresh_bullish_choch_then_bos")),
        "bullish_choch": choch,
        "bullish_bos_after_choch": bos,
        "last_opposite_event_at": _iso((source.get("last_opposite_event") or {}).get("event_at"))
        if isinstance(source.get("last_opposite_event"), Mapping)
        else None,
    }, errors


def _earliest_event(
    channels: list[dict[str, Any]],
    key: str,
    *,
    prefer_channel_on_tie: str | None = None,
) -> dict[str, Any] | None:
    candidates = [row.get(key) for row in channels if isinstance(row.get(key), Mapping)]
    candidates = [dict(row) for row in candidates if isinstance(row, Mapping)]
    if not candidates:
        return None
    if not prefer_channel_on_tie:
        # Preserve V1/V1.1 semantics for every existing caller.
        return min(candidates, key=lambda row: _ts(row.get("event_at")) or datetime.max.replace(tzinfo=UTC))
    preferred = str(prefer_channel_on_tie)
    return min(
        candidates,
        key=lambda row: (
            _ts(row.get("event_at")) or datetime.max.replace(tzinfo=UTC),
            0 if str(row.get("channel") or "") == preferred else 1,
        ),
    )


def build_structure_provenance(
    *,
    smc_confluence: Mapping[str, Any] | None,
    decision_at: Any,
    execution_tf: str,
    setup_tf: str,
    entry_trigger_tf: str | None = None,
    entry_trigger_type: str | None = None,
    entry_trigger_at: Any | None = None,
    secondary_configured_tf: str | None = None,
    secondary_confirmation_confirmed: bool = False,
    secondary_confirmation_type: str | None = None,
    secondary_confirmation_at: Any | None = None,
    secondary_confirmation_price: Any | None = None,
    waited_for_secondary_confirmation: bool = False,
    identity: Mapping[str, Any] | None = None,
    first_event_tie_preferred_channel: str | None = None,
) -> dict[str, Any]:
    """Serialize causal structure provenance from already-computed SMC evidence.

    `secondary_configured_tf` means the system had a secondary/confidence frame.
    `secondary_confirmation_tf` is populated only when actual confirmation is
    explicitly supplied. Configuration alone is never counted as confirmation.

    V1.1 also freezes the entry-trigger timestamp. Current callers already pass
    `decision_at` at the causal trigger/acceptance boundary. When an explicit
    `entry_trigger_at` is not supplied, that caller timestamp is retained as the
    trigger timestamp rather than reconstructed later from candles or outcomes.
    """
    decision = _ts(decision_at)
    if decision is None:
        raise ValueError("DECISION_TIMESTAMP_INVALID")
    smc = smc_confluence if isinstance(smc_confluence, Mapping) else {}
    internal, errors_internal = _channel_sequence(
        smc.get("internal_execution"),
        channel="internal_execution",
        timeframe=execution_tf,
        decision_at=decision,
    )
    setup, errors_setup = _channel_sequence(
        smc.get("setup_structure"),
        channel="setup_structure",
        timeframe=setup_tf,
        decision_at=decision,
    )
    channels = [internal, setup]
    errors = errors_internal + errors_setup

    first_choch = _earliest_event(
        channels,
        "bullish_choch",
        prefer_channel_on_tie=first_event_tie_preferred_channel,
    )
    first_bos = _earliest_event(
        channels,
        "bullish_bos_after_choch",
        prefer_channel_on_tie=first_event_tie_preferred_channel,
    )

    trigger_tf = str(entry_trigger_tf or execution_tf).lower() if (entry_trigger_tf or execution_tf) else None
    trigger_type = str(entry_trigger_type) if entry_trigger_type else (
        DECISION_TIME_TRIGGER_TYPE if trigger_tf else None
    )
    explicit_trigger_at = entry_trigger_at not in (None, "")
    trigger_at = _ts(entry_trigger_at) if explicit_trigger_at else (decision if trigger_tf else None)
    trigger_at_source = (
        "EXPLICIT_ENTRY_TRIGGER_AT"
        if explicit_trigger_at
        else ("DECISION_AT_CALLER_TRIGGER_BOUNDARY" if trigger_tf else None)
    )
    if explicit_trigger_at and trigger_at is None:
        errors.append("ENTRY_TRIGGER_TIMESTAMP_INVALID")
    if trigger_at is not None and trigger_at > decision:
        errors.append("ENTRY_TRIGGER_AFTER_DECISION")
    first_bos_at = _ts(first_bos.get("event_at")) if first_bos else None
    if trigger_at is not None and first_bos_at is not None and trigger_at < first_bos_at:
        errors.append("ENTRY_TRIGGER_BEFORE_BOS")

    secondary_at = _ts(secondary_confirmation_at)
    secondary_tf = None
    if secondary_confirmation_confirmed:
        if not secondary_configured_tf:
            errors.append("SECONDARY_CONFIRMED_WITHOUT_CONFIGURED_TF")
        elif secondary_at is not None and secondary_at > decision:
            errors.append("SECONDARY_CONFIRMATION_AFTER_DECISION")
        else:
            secondary_tf = str(secondary_configured_tf).lower()
    if waited_for_secondary_confirmation and not secondary_confirmation_confirmed:
        errors.append("WAITED_FOR_SECONDARY_WITHOUT_CONFIRMED_EVIDENCE")

    required = {
        "first_choch_tf": first_choch.get("timeframe") if first_choch else None,
        "first_choch_at": first_choch.get("event_at") if first_choch else None,
        "first_choch_price": first_choch.get("price") if first_choch else None,
        "first_bos_tf": first_bos.get("timeframe") if first_bos else None,
        "first_bos_at": first_bos.get("event_at") if first_bos else None,
        "first_bos_price": first_bos.get("price") if first_bos else None,
        "entry_trigger_tf": trigger_tf,
        "entry_trigger_type": trigger_type,
        "entry_trigger_at": _iso(trigger_at),
    }
    missing = sorted(key for key, value in required.items() if value in (None, ""))
    complete = not missing and not errors
    output = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "production_mutation": PRODUCTION_MUTATION,
        "strategy_mutation": STRATEGY_MUTATION,
        "ready_mutation": READY_MUTATION,
        "paper_execution_mutation": PAPER_EXECUTION_MUTATION,
        "telegram_mutation": TELEGRAM_MUTATION,
        "live_order_change": LIVE_ORDER_CHANGE,
        "selection_uses_outcome": SELECTION_USES_OUTCOME,
        "native_forward_observability": True,
        "historical_reconstruction": False,
        "sequence_scope": "CURRENT_RECENCY_VALID_BULLISH_SEQUENCE_AT_DECISION",
        "decision_at": _iso(decision),
        "identity": dict(identity or {}),
        "source_timeframes": {
            "internal_execution_tf": str(execution_tf).lower(),
            "setup_structure_tf": str(setup_tf).lower(),
        },
        "first_event_tie_preferred_channel": str(first_event_tie_preferred_channel) if first_event_tie_preferred_channel else None,
        "channels": channels,
        **required,
        "entry_trigger_at_source": trigger_at_source,
        "first_choch_level": first_choch.get("level") if first_choch else None,
        "first_choch_event_id": first_choch.get("event_id") if first_choch else None,
        "first_bos_level": first_bos.get("level") if first_bos else None,
        "first_bos_event_id": first_bos.get("event_id") if first_bos else None,
        "secondary_configured_tf": str(secondary_configured_tf).lower() if secondary_configured_tf else None,
        "secondary_confirmation_tf": secondary_tf,
        "secondary_confirmation_type": str(secondary_confirmation_type) if secondary_tf and secondary_confirmation_type else None,
        "secondary_confirmation_at": _iso(secondary_at) if secondary_tf else None,
        "secondary_confirmation_price": secondary_confirmation_price if secondary_tf else None,
        "waited_for_secondary_confirmation": bool(waited_for_secondary_confirmation),
        "structure_provenance_complete": complete,
        "missing_provenance_fields": missing,
        "provenance_errors": sorted(set(errors)),
    }
    output["provenance_sha256"] = hashlib.sha256(_canonical_json(output).encode("utf-8")).hexdigest()
    return output


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "DECISION_TIME_TRIGGER_TYPE",
    "build_structure_provenance",
]
