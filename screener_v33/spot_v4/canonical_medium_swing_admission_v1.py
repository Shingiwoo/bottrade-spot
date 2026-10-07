from __future__ import annotations

"""Exact MEDIUM/SWING Parent Thesis + Lane Timing admission contract.

This module does not own READY, Target/Exit policy, Lane, Strategy/Profile, or
execution.  It provides a deterministic fail-closed dependency check shared by
Phase 7 and Phase 8.
"""

from datetime import UTC, datetime
from typing import Any, Mapping

MODEL = "SPOT_V4_MEDIUM_SWING_CANONICAL_ADMISSION_V1"
SCHEMA_VERSION = "1.1.0"

PARENT_MODEL = "SPOT_V4_LANE_PARENT_THESIS_LIFECYCLE_V1"
PARENT_AUTHORITY = "CANONICAL_MEDIUM_SWING_PARENT_THESIS"
PARENT_DEPENDENCY = "MEDIUM_SWING_PARENT_THESIS"

TIMING_MODEL = "SPOT_V4_LANE_ENTRY_TIMING_V1"
TIMING_AUTHORITY = "CANONICAL_MEDIUM_SWING_LANE_ENTRY_TIMING"
TIMING_DEPENDENCY = "MEDIUM_SWING_LANE_ENTRY_TIMING"
CONSUMER_GATE = "PHASE7_PHASE8_CANONICAL_ADMISSION"

MEDIUM_SWING = frozenset({"MEDIUM", "SWING"})


def _parse_dt(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        dt = value
    else:
        try:
            dt = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
        except (TypeError, ValueError):
            return None
    if dt.tzinfo is None or dt.utcoffset() is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _norm_side(value: Any) -> str:
    side = str(value or "").upper()
    if side == "BUY":
        return "LONG"
    if side == "SELL":
        return "SHORT"
    return side


def _producer_status(
    state: Mapping[str, Any] | None,
    *,
    model: str,
    authority: str,
    dependency: str,
    consumer_gate: str,
    now: datetime,
    max_age_minutes: float,
    label: str,
) -> str:
    if not isinstance(state, Mapping):
        return f"{label}_STATE_MISSING"
    if str(state.get("model") or "") != model:
        return f"{label}_MODEL_MISMATCH"
    if str(state.get("decision_authority") or "") != authority:
        return f"{label}_AUTHORITY_NOT_CANONICAL"
    if str(state.get("canonical_dependency") or "") != dependency:
        return f"{label}_DEPENDENCY_MISMATCH"
    if state.get("shadow_only") is not False:
        return f"{label}_STILL_SHADOW"
    if str(state.get("canonical_consumer_gate") or "") != consumer_gate:
        return f"{label}_CONSUMER_GATE_NOT_CONNECTED"

    stamp = _parse_dt(state.get("evaluated_at"))
    if stamp is None:
        return f"{label}_TIME_MISSING"
    age = (now - stamp).total_seconds()
    if age < -1.0:
        return f"{label}_FROM_FUTURE"
    if age > float(max_age_minutes) * 60.0:
        return f"{label}_STALE"
    return "PASS"


def _index_exact(
    state: Mapping[str, Any] | None,
    *,
    error_prefix: str,
) -> dict[tuple[str, str], dict[str, Any]]:
    result: dict[tuple[str, str], dict[str, Any]] = {}
    for raw in ((state or {}).get("contexts") or []):
        if not isinstance(raw, Mapping):
            continue
        oid = str(raw.get("opportunity_id") or "")
        gid = str(raw.get("generation_id") or "")
        if not oid or not gid:
            continue
        key = (oid, gid)
        if key in result:
            raise ValueError(f"{error_prefix}_EXACT_IDENTITY_DUPLICATE")
        result[key] = dict(raw)
    return result


def prepare_admission_dependencies(
    *,
    parent_thesis_state: Mapping[str, Any] | None,
    lane_entry_timing_state: Mapping[str, Any] | None,
    evaluated_at: Any,
    max_age_minutes: float = 15.0,
) -> dict[str, Any]:
    now = _parse_dt(evaluated_at)
    if now is None:
        raise ValueError("MEDIUM_SWING_ADMISSION_EVALUATED_AT_INVALID")

    parent_status = _producer_status(
        parent_thesis_state,
        model=PARENT_MODEL,
        authority=PARENT_AUTHORITY,
        dependency=PARENT_DEPENDENCY,
        consumer_gate=CONSUMER_GATE,
        now=now,
        max_age_minutes=max_age_minutes,
        label="PARENT",
    )
    timing_status = _producer_status(
        lane_entry_timing_state,
        model=TIMING_MODEL,
        authority=TIMING_AUTHORITY,
        dependency=TIMING_DEPENDENCY,
        consumer_gate=CONSUMER_GATE,
        now=now,
        max_age_minutes=max_age_minutes,
        label="TIMING",
    )

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "parent_status": parent_status,
        "timing_status": timing_status,
        "parent_index": (
            _index_exact(parent_thesis_state, error_prefix="MEDIUM_SWING_PARENT")
            if parent_status == "PASS"
            else {}
        ),
        "timing_index": (
            _index_exact(lane_entry_timing_state, error_prefix="MEDIUM_SWING_TIMING")
            if timing_status == "PASS"
            else {}
        ),
    }


def evaluate_admission(
    qualification_row: Mapping[str, Any],
    prepared: Mapping[str, Any],
) -> dict[str, Any]:
    lane = str(qualification_row.get("lane") or "").upper()
    if lane == "FAST":
        return {
            "required": False,
            "eligible": True,
            "status": "FAST_PARENT_TIMING_BYPASS",
            "reason_code": "FAST_PARENT_TIMING_BYPASS",
            "identity": None,
        }
    if lane not in MEDIUM_SWING:
        return {
            "required": False,
            "eligible": False,
            "status": "WAIT_CANONICAL_LANE",
            "reason_code": "CANONICAL_LANE_MISSING_OR_INVALID",
            "identity": None,
        }

    parent_status = str(prepared.get("parent_status") or "PARENT_STATE_MISSING")
    if parent_status != "PASS":
        return {
            "required": True,
            "eligible": False,
            "status": "WAIT_PARENT_THESIS_DEPENDENCY",
            "reason_code": parent_status,
            "identity": None,
        }
    timing_status = str(prepared.get("timing_status") or "TIMING_STATE_MISSING")
    if timing_status != "PASS":
        return {
            "required": True,
            "eligible": False,
            "status": "WAIT_LANE_ENTRY_TIMING_DEPENDENCY",
            "reason_code": timing_status,
            "identity": None,
        }

    oid = str(qualification_row.get("opportunity_id") or "")
    gid = str(qualification_row.get("generation_id") or "")
    mcid = str(qualification_row.get("market_context_id") or "")
    symbol = str(qualification_row.get("symbol") or "")
    side = _norm_side(qualification_row.get("side"))
    if not all((oid, gid, mcid, symbol, side)):
        return {
            "required": True,
            "eligible": False,
            "status": "WAIT_CANONICAL_ADMISSION_IDENTITY",
            "reason_code": "QUALIFICATION_CANONICAL_IDENTITY_INCOMPLETE",
            "identity": None,
        }

    parent = (prepared.get("parent_index") or {}).get((oid, gid))
    if not isinstance(parent, Mapping):
        return {
            "required": True,
            "eligible": False,
            "status": "WAIT_PARENT_THESIS_DEPENDENCY",
            "reason_code": "EXACT_PARENT_THESIS_MISSING",
            "identity": None,
        }
    if (
        str(parent.get("market_context_id") or "") != mcid
        or str(parent.get("symbol") or "") != symbol
        or _norm_side(parent.get("side")) != side
        or str(parent.get("lane") or "").upper() != lane
    ):
        return {
            "required": True,
            "eligible": False,
            "status": "WAIT_PARENT_THESIS_DEPENDENCY",
            "reason_code": "PARENT_THESIS_IDENTITY_MISMATCH",
            "identity": None,
        }
    parent_thesis_state = str(parent.get("thesis_state") or "")
    if parent_thesis_state == "INVALID" or parent.get("new_thesis_required") is True:
        return {
            "required": True,
            "eligible": False,
            "status": "WAIT_PARENT_THESIS_DEPENDENCY",
            "reason_code": "PARENT_THESIS_TERMINAL_NEW_THESIS_REQUIRED",
            "dependency_state": parent_thesis_state or None,
            "identity": None,
        }
    if parent_thesis_state != "ACTIVE":
        return {
            "required": True,
            "eligible": False,
            "status": "WAIT_PARENT_THESIS_DEPENDENCY",
            "reason_code": "PARENT_THESIS_NOT_ACTIVE",
            "dependency_state": parent_thesis_state or None,
            "identity": None,
        }

    failed_gid = str(parent.get("execution_failed_generation_id") or "")
    if parent.get("stale_generation_reuse_blocked") is True or (
        failed_gid and failed_gid == gid
    ):
        return {
            "required": True,
            "eligible": False,
            "status": "WAIT_PARENT_THESIS_DEPENDENCY",
            "reason_code": "STALE_EXECUTION_GENERATION_REUSE_FORBIDDEN",
            "failed_generation_id": failed_gid or None,
            "identity": None,
        }
    if parent.get("fresh_generation_required") is True:
        return {
            "required": True,
            "eligible": False,
            "status": "WAIT_PARENT_THESIS_DEPENDENCY",
            "reason_code": "FRESH_GENERATION_REQUIRED_FOR_REENTRY",
            "failed_generation_id": failed_gid or None,
            "identity": None,
        }
    if parent.get("canonical_parent_eligible") is not True:
        return {
            "required": True,
            "eligible": False,
            "status": "WAIT_PARENT_THESIS_DEPENDENCY",
            "reason_code": "PARENT_THESIS_NOT_CANONICAL_ELIGIBLE",
            "identity": None,
        }

    thesis_id = str(parent.get("thesis_id") or "")
    parent_identity = (
        parent.get("canonical_identity")
        if isinstance(parent.get("canonical_identity"), Mapping)
        else {}
    )
    if (
        str(parent_identity.get("opportunity_id") or "") != oid
        or str(parent_identity.get("generation_id") or "") != gid
        or str(parent_identity.get("market_context_id") or "") != mcid
        or str(parent_identity.get("lane") or "").upper() != lane
        or str(parent_identity.get("thesis_id") or "") != thesis_id
        or not thesis_id
    ):
        return {
            "required": True,
            "eligible": False,
            "status": "WAIT_PARENT_THESIS_DEPENDENCY",
            "reason_code": "PARENT_CANONICAL_IDENTITY_MISMATCH",
            "identity": None,
        }

    timing = (prepared.get("timing_index") or {}).get((oid, gid))
    if not isinstance(timing, Mapping):
        return {
            "required": True,
            "eligible": False,
            "status": "WAIT_LANE_ENTRY_TIMING_DEPENDENCY",
            "reason_code": "EXACT_LANE_ENTRY_TIMING_MISSING",
            "identity": None,
        }
    if (
        str(timing.get("market_context_id") or "") != mcid
        or str(timing.get("symbol") or "") != symbol
        or _norm_side(timing.get("side")) != side
        or str(timing.get("lane") or "").upper() != lane
    ):
        return {
            "required": True,
            "eligible": False,
            "status": "WAIT_LANE_ENTRY_TIMING_DEPENDENCY",
            "reason_code": "LANE_ENTRY_TIMING_IDENTITY_MISMATCH",
            "identity": None,
        }
    current_timing_status = str(timing.get("timing_status") or "")
    timing_reason_codes = [
        str(value)
        for value in (timing.get("reason_codes") or [])
        if value
    ]
    if (
        current_timing_status != "ENTRY_TIMING_READY"
        or timing.get("entry_window_open") is not True
        or timing.get("canonical_timing_eligible") is not True
    ):
        return {
            "required": True,
            "eligible": False,
            "status": "WAIT_LANE_ENTRY_TIMING_DEPENDENCY",
            "reason_code": "LANE_ENTRY_TIMING_NOT_OPEN",
            "dependency_state": current_timing_status or None,
            "dependency_reason_codes": timing_reason_codes,
            "identity": None,
        }

    timing_id = str(timing.get("timing_id") or "")
    if str(timing.get("parent_thesis_id") or "") != thesis_id:
        return {
            "required": True,
            "eligible": False,
            "status": "WAIT_LANE_ENTRY_TIMING_DEPENDENCY",
            "reason_code": "TIMING_PARENT_THESIS_ID_MISMATCH",
            "identity": None,
        }

    timing_identity = (
        timing.get("canonical_identity")
        if isinstance(timing.get("canonical_identity"), Mapping)
        else {}
    )
    if (
        str(timing_identity.get("opportunity_id") or "") != oid
        or str(timing_identity.get("generation_id") or "") != gid
        or str(timing_identity.get("market_context_id") or "") != mcid
        or str(timing_identity.get("lane") or "").upper() != lane
        or str(timing_identity.get("timing_id") or "") != timing_id
        or str(timing_identity.get("parent_thesis_id") or "") != thesis_id
        or not timing_id
    ):
        return {
            "required": True,
            "eligible": False,
            "status": "WAIT_LANE_ENTRY_TIMING_DEPENDENCY",
            "reason_code": "TIMING_CANONICAL_IDENTITY_MISMATCH",
            "identity": None,
        }

    return {
        "required": True,
        "eligible": True,
        "status": "CANONICAL_MEDIUM_SWING_ADMISSION_PASS",
        "reason_code": "CANONICAL_MEDIUM_SWING_ADMISSION_PASS",
        "identity": {
            "opportunity_id": oid,
            "generation_id": gid,
            "market_context_id": mcid,
            "lane": lane,
            "parent_thesis_id": thesis_id,
            "lane_entry_timing_id": timing_id,
        },
    }


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "prepare_admission_dependencies",
    "evaluate_admission",
]
