from __future__ import annotations

"""SOP Analysis Packet V1.2 normalization.

Pure source layer. It does not mutate READY, strategy, entry, targets, runtime,
Telegram, paper execution, P2 research, or exchange execution.
"""

from copy import deepcopy
from datetime import UTC, datetime
import hashlib
import json
from typing import Any, Mapping

MODEL = "SOP_ANALYSIS_PACKET_V1_2"
SCHEMA_VERSION = "1.2.0"
DECISION_CLASS = "DECISION_PACKET"
UPDATE_CLASS = "UPDATE_PACKET"

AVAILABLE_CAUSAL = "AVAILABLE_CAUSAL_SOURCE_JOIN"
NOT_AVAILABLE_CAUSAL = "NOT_AVAILABLE_EXACT_CAUSAL_JOIN"


def _nested(value: Mapping[str, Any] | None, *keys: str) -> Any:
    current: Any = value
    for key in keys:
        if not isinstance(current, Mapping):
            return None
        current = current.get(key)
    return current


def _value(item: Any) -> Any:
    if isinstance(item, Mapping) and "value" in item:
        return item.get("value")
    return item


def _canonical_hash(payload: Mapping[str, Any]) -> str:
    clone = deepcopy(dict(payload))
    provenance = clone.get("provenance")
    if isinstance(provenance, dict):
        provenance.pop("packet_sha256", None)
    raw = json.dumps(
        clone, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _parse_ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        stamp = value
    else:
        text = str(value).strip().replace("Z", "+00:00")
        try:
            stamp = datetime.fromisoformat(text)
        except ValueError:
            return None
    if stamp.tzinfo is None or stamp.utcoffset() is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC)


def _iso(value: Any) -> str | None:
    stamp = _parse_ts(value)
    return stamp.isoformat().replace("+00:00", "Z") if stamp else None


def _embedded_market_context(packet: Mapping[str, Any]) -> tuple[dict[str, Any] | None, str | None]:
    context = _nested(packet, "source_decision", "snapshot", "decision_context")
    if not isinstance(context, Mapping):
        return None, None
    if isinstance(context.get("market_context"), Mapping):
        return dict(context["market_context"]), "market_context"
    if isinstance(context.get("macro_context"), Mapping):
        return dict(context["macro_context"]), "macro_context"
    return None, None


def _assert_decision_provenance(packet: Mapping[str, Any]) -> None:
    provenance = packet.get("provenance")
    if not isinstance(provenance, Mapping):
        raise ValueError("SOP_V1_2_PROVENANCE_MISSING")
    if provenance.get("outcome_sources_read") is not False:
        raise ValueError("SOP_V1_2_OUTCOME_SOURCE_READ_FORBIDDEN")
    if provenance.get("lifecycle_source_read") is not False:
        raise ValueError("SOP_V1_2_LIFECYCLE_SOURCE_READ_FORBIDDEN")
    if provenance.get("p2_sources_read") is not False:
        raise ValueError("SOP_V1_2_P2_SOURCE_READ_FORBIDDEN")


def _market_identity(
    packet: Mapping[str, Any],
    embedded: Mapping[str, Any] | None,
) -> tuple[str | None, str | None]:
    market = packet.get("market") if isinstance(packet.get("market"), Mapping) else {}
    identity = packet.get("identity") if isinstance(packet.get("identity"), Mapping) else {}

    identity_type = (
        market.get("source_identity_type")
        or (embedded or {}).get("source_identity_type")
        or identity.get("source_identity_type")
    )
    source_identity = (
        market.get("source_identity")
        or (embedded or {}).get("source_identity")
        or identity.get("source_identity")
    )

    if not identity_type:
        if identity.get("detection_id"):
            identity_type = "detection_id"
            source_identity = source_identity or identity.get("detection_id")
        elif identity.get("generation_id"):
            identity_type = "generation_id"
            source_identity = source_identity or identity.get("generation_id")

    if identity_type not in (None, "detection_id", "generation_id"):
        raise ValueError(f"SOP_V1_2_MARKET_IDENTITY_TYPE_INVALID:{identity_type}")
    if identity_type and not source_identity:
        raise ValueError("SOP_V1_2_MARKET_SOURCE_IDENTITY_MISSING")
    return (
        str(identity_type) if identity_type else None,
        str(source_identity) if source_identity else None,
    )


def normalize_decision_packet(packet: Mapping[str, Any]) -> dict[str, Any]:
    if str(packet.get("packet_class") or "") != DECISION_CLASS:
        raise ValueError("SOP_V1_2_DECISION_PACKET_REQUIRED")
    _assert_decision_provenance(packet)

    result = deepcopy(dict(packet))
    result["packet_version"] = MODEL
    result["schema_version"] = SCHEMA_VERSION

    embedded, embedded_kind = _embedded_market_context(packet)
    identity_type, source_identity = _market_identity(packet, embedded)
    old_market = packet.get("market") if isinstance(packet.get("market"), Mapping) else {}
    old_availability = str(old_market.get("availability") or "")

    if isinstance(embedded, Mapping):
        availability = (
            AVAILABLE_CAUSAL
            if embedded.get("context_complete") is not False
            else NOT_AVAILABLE_CAUSAL
        )
        context_model = embedded.get("model")
        context_schema = embedded.get("schema_version")
        observed_at = (
            embedded.get("captured_at")
            or embedded.get("macro_observer_registered_at")
            or embedded.get("decision_at")
            or _nested(packet, "identity", "decision_at")
        )
        retrospective_join = bool(embedded.get("retrospective_join", False))
        future_source_read = bool(embedded.get("future_source_read", False))
        outcome_source_read = bool(embedded.get("outcome_source_read", False))
    else:
        exact_old = old_availability in {
            "AVAILABLE_CAUSAL_SOURCE_JOIN",
            "AVAILABLE_EXACT_DETECTION_JOIN",
        }
        availability = AVAILABLE_CAUSAL if exact_old else NOT_AVAILABLE_CAUSAL
        context_model = old_market.get("context_model")
        context_schema = old_market.get("context_schema_version")
        observed_at = old_market.get("observed_at") or _nested(packet, "identity", "decision_at")
        # Legacy exact detection joins are accepted as causal V1.1 inputs.
        retrospective_join = False
        future_source_read = False
        outcome_source_read = False

    if retrospective_join:
        raise ValueError("SOP_V1_2_RETROSPECTIVE_JOIN_FORBIDDEN")
    if future_source_read:
        raise ValueError("SOP_V1_2_FUTURE_SOURCE_READ_FORBIDDEN")
    if outcome_source_read:
        raise ValueError("SOP_V1_2_MARKET_OUTCOME_SOURCE_READ_FORBIDDEN")

    market = deepcopy(dict(old_market))
    market.update(
        {
            "source_identity_type": identity_type,
            "source_identity": source_identity,
            "context_model": context_model,
            "context_schema_version": context_schema,
            "observed_at": _iso(observed_at),
            "availability": availability,
            "retrospective_join": False,
            "future_source_read": False,
            "outcome_source_read": False,
            "embedded_context_kind": embedded_kind,
        }
    )
    if availability == NOT_AVAILABLE_CAUSAL:
        market["join_semantics"] = str(
            old_market.get("join_semantics") or "NO_RETROSPECTIVE_FALLBACK"
        )

    result["market"] = market
    provenance = result.setdefault("provenance", {})
    provenance["sop_v1_2_normalized_from"] = packet.get("packet_version")
    provenance["outcome_sources_read"] = False
    provenance["lifecycle_source_read"] = False
    provenance["p2_sources_read"] = False
    provenance["retrospective_join"] = False
    provenance["future_source_read"] = False
    provenance["packet_sha256"] = _canonical_hash(result)
    return result


def _target_map(decision_packet: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    targets = decision_packet.get("targets")
    if not isinstance(targets, list):
        return result
    for index, row in enumerate(targets, start=1):
        if not isinstance(row, Mapping):
            continue
        level = int(row.get("level") or index)
        label = str(row.get("label") or f"TP{level}")
        item = deepcopy(dict(row))
        item["level"] = level
        item["label"] = label
        result[label] = item
    return result


def normalize_update_packet(
    packet: Mapping[str, Any],
    *,
    decision_packet: Mapping[str, Any],
    lifecycle_signal: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    if str(packet.get("packet_class") or "") != UPDATE_CLASS:
        raise ValueError("SOP_V1_2_UPDATE_PACKET_REQUIRED")
    if str(decision_packet.get("packet_class") or "") != DECISION_CLASS:
        raise ValueError("SOP_V1_2_DECISION_PACKET_REQUIRED")
    if _nested(packet, "identity", "signal_id") != _nested(
        decision_packet, "identity", "signal_id"
    ):
        raise ValueError("SOP_V1_2_UPDATE_DECISION_IDENTITY_MISMATCH")

    result = deepcopy(dict(packet))
    result["packet_version"] = MODEL
    result["schema_version"] = SCHEMA_VERSION
    old = packet.get("monitoring") if isinstance(packet.get("monitoring"), Mapping) else {}
    signal = lifecycle_signal if isinstance(lifecycle_signal, Mapping) else {}

    hits = signal.get("first_hit_at") if isinstance(signal.get("first_hit_at"), Mapping) else {}
    reached = set(str(value) for value in (old.get("tp_reached") or []))
    target_rows: list[dict[str, Any]] = []
    target_map = _target_map(decision_packet)
    for label, target in target_map.items():
        hit_at = hits.get(label)
        hit = bool(hit_at) or label in reached
        target_rows.append(
            {
                "level": int(target["level"]),
                "label": label,
                "price": target.get("price"),
                "return_pct": target.get("return_pct"),
                "hit": hit,
                "hit_at": _iso(hit_at) if hit_at else None,
            }
        )

    highest = signal.get("highest_tp_hit")
    try:
        highest_int = int(highest) if highest is not None else 0
    except (TypeError, ValueError):
        highest_int = 0
    if highest_int <= 0:
        highest_int = max(
            (row["level"] for row in target_rows if row["hit"]),
            default=0,
        )

    invalid_at = signal.get("invalid_at")
    invalidated = bool(invalid_at) or old.get("invalidation_hit") is True
    state = signal.get("state") or old.get("lifecycle")

    result["monitoring"] = {
        "observed_at": _iso(signal.get("observed_at") or old.get("observed_at")),
        "current_price": _value(old.get("current_price")),
        "highest_price": _value(old.get("high_since_signal")),
        "lowest_price": _value(old.get("low_since_signal")),
        "mfe_pct": _value(old.get("mfe_pct")),
        "mae_pct": _value(old.get("mae_pct")),
        "highest_tp_hit": highest_int,
        "target_hits": sorted(target_rows, key=lambda row: row["level"]),
        "invalidated": invalidated,
        "invalid_at": _iso(invalid_at) if invalid_at else None,
        "state": state,
    }

    provenance = result.setdefault("provenance", {})
    provenance["can_feed_decision_packet"] = False
    provenance["decision_feedback_allowed"] = False
    provenance["p2_sources_read"] = False
    provenance["sop_v1_2_normalized_from"] = packet.get("packet_version")
    provenance["packet_sha256"] = _canonical_hash(result)
    return result


def assert_update_cannot_feed_decision(packet: Mapping[str, Any]) -> None:
    if str(packet.get("packet_class") or "") != UPDATE_CLASS:
        raise ValueError("SOP_V1_2_UPDATE_PACKET_REQUIRED")
    if _nested(packet, "provenance", "can_feed_decision_packet") is not False:
        raise ValueError("SOP_V1_2_UPDATE_FEEDBACK_FORBIDDEN")
    if _nested(packet, "provenance", "decision_feedback_allowed") is not False:
        raise ValueError("SOP_V1_2_UPDATE_FEEDBACK_FORBIDDEN")


__all__ = [
    "AVAILABLE_CAUSAL",
    "DECISION_CLASS",
    "MODEL",
    "NOT_AVAILABLE_CAUSAL",
    "SCHEMA_VERSION",
    "UPDATE_CLASS",
    "assert_update_cannot_feed_decision",
    "normalize_decision_packet",
    "normalize_update_packet",
]
