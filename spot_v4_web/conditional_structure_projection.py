from __future__ import annotations

"""Exact-generation observational M37 projection from post-M19 sidecars.

Only additive presentation: NEVER changes M19/M21 qualification or M37 Primary-4.
The M10 packet retains its original provenance when no sidecar is exact.
"""

from datetime import datetime, timezone
from typing import Any, Mapping

SOURCES = {
    "1w": ("SWING", "SPOT_V4_SWING_CONDITIONAL_CLOSED_1W_STRUCTURE_V1"),
    "1m": ("FAST", "SPOT_V4_FAST_CONDITIONAL_CLOSED_1M_STRUCTURE_V1"),
}


def _utc(value: Any) -> datetime | None:
    try:
        if isinstance(value, datetime):
            stamp = value
        else:
            stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if stamp.tzinfo is None or stamp.utcoffset() is None:
            return None
        return stamp.astimezone(timezone.utc)
    except (ValueError, TypeError):
        return None


def project_conditional_tf(
    *,
    timeframe: str,
    packet: Mapping[str, Any] | None,
    row: Mapping[str, Any],
    current_qualification: Mapping[str, Any],
    current_structure: Mapping[str, Any],
    evaluated_at: Any,
) -> dict[str, Any] | None:
    if timeframe not in SOURCES:
        return None
    expected_lane, expected_model = SOURCES[timeframe]
    state = packet if isinstance(packet, Mapping) else {}
    qual = current_qualification if isinstance(current_qualification, Mapping) else {}
    struct = current_structure if isinstance(current_structure, Mapping) else {}
    q_at = _utc(qual.get("evaluated_at"))
    at = _utc(evaluated_at)
    observed = _utc(state.get("evaluated_at"))
    source_at = _utc(state.get("source_qualification_evaluated_at"))
    if not (q_at and at and observed and source_at):
        return None
    if (
        state.get("model") != expected_model
        or state.get("status") != "PASS_OBSERVATION_ONLY"
        or state.get("decision_authority") != "NONE"
        or state.get("execution_effect") != "NONE"
        or state.get("ready_mutation") is not False
        or state.get("paper_mutation") is not False
        or state.get("telegram_mutation") is not False
        or state.get("be_mutation") is not False
        or state.get("live_order_change") is not False
        or qual.get("status") != "EXACT_CURRENT_M19_QUALIFICATION"
        or struct.get("status") != "EXACT_CURRENT_M10_STRUCTURE"
        or str(qual.get("lane") or "").upper() != expected_lane
        or q_at != source_at
        or observed != source_at
        or observed > at
        or (at-observed).total_seconds() > 600
    ):
        return None
    oid = str(row.get("opportunity_id") or "")
    gid = str(qual.get("generation_id") or "")
    mcid = str(qual.get("market_context_id") or "")
    symbol = str(row.get("symbol") or "").upper()
    if not all((oid, gid, mcid, symbol)):
        return None
    if row.get("generation_id") and str(row.get("generation_id")) != gid:
        return None
    if (str(struct.get("market_context_id") or "") != mcid
            or str(qual.get("opportunity_id") or "") != oid):
        return None
    contexts = state.get("contexts") if isinstance(state.get("contexts"), list) else []
    matches = [r for r in contexts if isinstance(r, Mapping)
               and str(r.get("opportunity_id") or "") == oid]
    if len(matches) != 1:
        return None
    evidence = matches[0]
    if (
        str(evidence.get("symbol") or "").upper() != symbol
        or str(evidence.get("generation_id") or "") != gid
        or str(evidence.get("market_context_id") or "") != mcid
        or evidence.get("generation_seq") != qual.get("generation_seq")
        or not qual.get("entry_policy_id")
        or evidence.get("entry_policy_id") != qual.get("entry_policy_id")
        or not qual.get("qualification_id")
        or evidence.get("qualification_id") != qual.get("qualification_id")
        or evidence.get("qualification_status") != qual.get("qualification_status")
        or evidence.get("qualification_pass") is not (qual.get("qualification_pass") is True)
        or str(evidence.get("lane") or "").upper() != expected_lane
        or evidence.get("timeframe") != timeframe
        or evidence.get("causal_boundary_verified") is not True
        or evidence.get("decision_authority") != "NONE"
        or evidence.get("execution_effect") != "NONE"
        or evidence.get("ready_mutation") is not False
        or evidence.get("live_order_change") is not False
        or not evidence.get("event_id")
    ):
        return None
    closed = _utc(evidence.get("closed_bar_cutoff"))
    if not closed or closed > observed or closed > at:
        return None
    limit = 120 if timeframe == "1m" else 14*86400
    if (at-closed).total_seconds() > limit:
        return None

    if timeframe == "1m":
        if (evidence.get("status") not in
                {"CLOSED_1M_BREAKOUT_OBSERVED", "WAIT_1M_MICRO_BREAKOUT"}):
            return None
        structure = evidence.get("structure") if isinstance(evidence.get("structure"), Mapping) else {}
        return {
            "status": "EXACT_CURRENT_OBSERVATIONAL",
            "availability": "AVAILABLE",
            "source": expected_model, "timeframe": "1m",
            "closed_bar_cutoff": evidence.get("closed_bar_cutoff"),
            "causal_boundary_verified": True,
            "latest_high_label": structure.get("latest_high_label"),
            "latest_low_label": structure.get("latest_low_label"),
            "bias": structure.get("bias"),
            "last_event_kind": evidence.get("last_1m_event_kind"),
            "last_event_direction": evidence.get("last_1m_event_direction"),
            "micro_breakout_observed": evidence.get("trigger_observed") is True,
            "observation_only": True, "ready_authority": False,
            "decision_authority": "NONE", "execution_effect": "NONE",
        }

    if evidence.get("status") != "EXACT_1W_OBSERVATION" or evidence.get("available") is not True:
        return None
    structure = evidence.get("structure") if isinstance(evidence.get("structure"), Mapping) else {}
    event = structure.get("last_event") if isinstance(structure.get("last_event"), Mapping) else {}
    snr = evidence.get("support_resistance") if isinstance(evidence.get("support_resistance"), Mapping) else {}
    return {
        "status": "EXACT_CURRENT_OBSERVATIONAL",
        "availability": "AVAILABLE", "source": expected_model,
        "timeframe": "1w",
        "closed_bar_cutoff": evidence.get("closed_bar_cutoff"),
        "causal_boundary_verified": True,
        "latest_high_label": structure.get("latest_high_label"),
        "latest_low_label": structure.get("latest_low_label"),
        "bias": structure.get("bias"),
        "last_event_kind": event.get("kind"),
        "last_event_direction": event.get("direction"),
        "last_event_level": event.get("level"),
        "support_resistance": {
            "available": snr.get("available"),
            "nearest_support": snr.get("nearest_support"),
            "nearest_resistance": snr.get("nearest_resistance"),
            "causal_boundary_verified": snr.get("causal_boundary_verified"),
        },
        "observation_only": True, "ready_authority": False,
        "decision_authority": "NONE", "execution_effect": "NONE",
    }


__all__ = ["project_conditional_tf"]
