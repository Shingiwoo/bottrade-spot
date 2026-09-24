from __future__ import annotations

"""SOP Analysis Packet V2.

Read-only projection of the same canonical snapshot consumed by the Unified BS
Web UI. This module has no market fetch, admission, lifecycle mutation, paper
execution, BE mutation, or live-order authority.
"""

from copy import deepcopy
from datetime import UTC, datetime
import hashlib
import json
from typing import Any, Mapping

MODEL = "SOP_ANALYSIS_PACKET_V2"
SCHEMA_VERSION = "2.0.0"
PACKET_CLASS = "UNIFIED_WEB_PARITY_SNAPSHOT"


def _canonical_hash(value: Mapping[str, Any]) -> str:
    raw = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        default=str,
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _iso_now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def validate_web_snapshot(snapshot: Mapping[str, Any]) -> None:
    ui = _mapping(snapshot.get("ui"))
    if ui.get("decision_authority") != "NONE":
        raise ValueError("SOP_V2_WEB_DECISION_AUTHORITY_INVALID")
    if ui.get("execution_effect") != "NONE":
        raise ValueError("SOP_V2_WEB_EXECUTION_EFFECT_INVALID")
    if ui.get("be_connected") is not False:
        raise ValueError("SOP_V2_WEB_BE_BOUNDARY_INVALID")
    if ui.get("legacy_fallback") is not False:
        raise ValueError("SOP_V2_WEB_LEGACY_FALLBACK_FORBIDDEN")

    required_lists = (
        "rotation_candidates",
        "active_signals",
        "open_positions",
        "ready_pending_positions",
        "observation_monitoring",
        "signal_history",
    )
    for key in required_lists:
        if not isinstance(snapshot.get(key), list):
            raise ValueError(f"SOP_V2_WEB_{key.upper()}_INVALID")

    for row in snapshot["rotation_candidates"]:
        if not isinstance(row, Mapping):
            raise ValueError("SOP_V2_ROTATION_ROW_INVALID")
        if row.get("reserve_discovery") is True:
            if row.get("presentation_scope") != "FRESH_ROTATION_RESERVE":
                raise ValueError("SOP_V2_RESERVE_SCOPE_INVALID")
            if row.get("canonical_identity_available") is not False:
                raise ValueError("SOP_V2_RESERVE_IDENTITY_INVALID")

    market_movers = snapshot.get("market_movers")
    if market_movers not in (None, {}) and not isinstance(market_movers, Mapping):
        raise ValueError("SOP_V2_MARKET_MOVERS_INVALID")
    if isinstance(market_movers, Mapping) and market_movers:
        if market_movers.get("decision_authority") != "NONE":
            raise ValueError("SOP_V2_MOVER_DECISION_AUTHORITY_INVALID")
        if market_movers.get("execution_effect") != "NONE":
            raise ValueError("SOP_V2_MOVER_EXECUTION_EFFECT_INVALID")
        if market_movers.get("changes_admission") is not False:
            raise ValueError("SOP_V2_MOVER_ADMISSION_MUTATION_FORBIDDEN")
        if market_movers.get("changes_score") is not False:
            raise ValueError("SOP_V2_MOVER_SCORE_MUTATION_FORBIDDEN")


def build_packet(
    snapshot: Mapping[str, Any],
    *,
    generated_at: str | None = None,
) -> dict[str, Any]:
    """Build an immutable read-only packet from an already validated Web snapshot."""
    validate_web_snapshot(snapshot)
    source = deepcopy(dict(snapshot))
    source_hash = _canonical_hash(source)
    ui = _mapping(source.get("ui"))
    metadata = _mapping(source.get("metadata"))

    packet: dict[str, Any] = {
        "packet_version": MODEL,
        "schema_version": SCHEMA_VERSION,
        "packet_class": PACKET_CLASS,
        "generated_at": generated_at or _iso_now(),
        "authority": {
            "read_only": True,
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "changes_bs_decision": False,
            "changes_canonical_ready": False,
            "changes_signal_lifecycle": False,
            "changes_paper_execution": False,
            "changes_be": False,
            "changes_live_order": False,
            "new_binance_request": False,
        },
        "summary": {
            "status": ui.get("status"),
            "source_evaluated_at": ui.get("source_evaluated_at"),
            "market_captured_at": metadata.get("captured_at_utc"),
            "rotation_candidate_count": len(source["rotation_candidates"]),
            "canonical_ready_count": source.get("canonical_ready_count"),
            "open_position_count": len(source["open_positions"]),
            "ready_pending_position_count": len(source["ready_pending_positions"]),
            "observation_active_count": len(source["active_signals"]),
            "observation_monitoring_count": len(source["observation_monitoring"]),
            "signal_history_count": len(source["signal_history"]),
        },
        "web_snapshot": source,
        "provenance": {
            "source_contract": "SPOT_V4_WEB_API_LATEST_PARITY",
            "web_model": ui.get("model"),
            "web_status": ui.get("status"),
            "source_evaluated_at": ui.get("source_evaluated_at"),
            "market_captured_at": metadata.get("captured_at_utc"),
            "web_snapshot_sha256": source_hash,
            "consumer_can_mutate_source": False,
            "decision_feedback_allowed": False,
            "runtime_fetch_performed_by_packet": False,
        },
    }
    packet["provenance"]["packet_sha256"] = _canonical_hash(packet)
    return packet


def symbol_view(packet: Mapping[str, Any], symbol: str) -> dict[str, Any]:
    """Return a bounded symbol-centric view without changing the source packet."""
    if packet.get("packet_version") != MODEL:
        raise ValueError("SOP_V2_PACKET_REQUIRED")
    source = _mapping(packet.get("web_snapshot"))
    wanted = str(symbol or "").upper().strip()
    if not wanted:
        raise ValueError("SOP_V2_SYMBOL_REQUIRED")

    def rows(key: str) -> list[dict[str, Any]]:
        value = source.get(key)
        if not isinstance(value, list):
            return []
        return [
            deepcopy(dict(row))
            for row in value
            if isinstance(row, Mapping) and str(row.get("symbol") or "").upper() == wanted
        ]

    movers = _mapping(source.get("market_movers"))
    mover_matches: dict[str, list[dict[str, Any]]] = {"gainers": [], "losers": []}
    for key in ("gainers", "losers"):
        value = movers.get(key)
        if isinstance(value, list):
            mover_matches[key] = [
                deepcopy(dict(row))
                for row in value
                if isinstance(row, Mapping)
                and str(row.get("symbol") or "").upper() == wanted
            ]

    windows = movers.get("windows")
    window_matches: dict[str, dict[str, list[dict[str, Any]]]] = {}
    if isinstance(windows, Mapping):
        for window, payload in windows.items():
            if not isinstance(payload, Mapping):
                continue
            selected = {"gainers": [], "losers": []}
            for key in ("gainers", "losers"):
                value = payload.get(key)
                if isinstance(value, list):
                    selected[key] = [
                        deepcopy(dict(row))
                        for row in value
                        if isinstance(row, Mapping)
                        and str(row.get("symbol") or "").upper() == wanted
                    ]
            if selected["gainers"] or selected["losers"]:
                window_matches[str(window)] = selected

    return {
        "packet_version": MODEL,
        "schema_version": SCHEMA_VERSION,
        "packet_class": "SYMBOL_VIEW",
        "symbol": wanted,
        "generated_at": packet.get("generated_at"),
        "summary": deepcopy(dict(_mapping(packet.get("summary")))),
        "rotation_candidates": rows("rotation_candidates"),
        "open_positions": rows("open_positions"),
        "ready_pending_positions": rows("ready_pending_positions"),
        "observation_monitoring": rows("observation_monitoring"),
        "active_signals": rows("active_signals"),
        "signal_history": rows("signal_history"),
        "market_movers": mover_matches,
        "market_mover_windows": window_matches,
        "provenance": {
            "source_packet_sha256": _mapping(packet.get("provenance")).get("packet_sha256"),
            "read_only": True,
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        },
    }


__all__ = [
    "MODEL",
    "PACKET_CLASS",
    "SCHEMA_VERSION",
    "build_packet",
    "symbol_view",
    "validate_web_snapshot",
]
