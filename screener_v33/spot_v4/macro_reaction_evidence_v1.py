from __future__ import annotations

"""M9F point-in-time market evidence adapter (research-only, fail-closed).

Never substitute retrieval time for market observed time. Does not fetch data,
write state, schedule jobs or publish M3. Sources are operator-provided external
evidence subject to independent timestamp, unit and instrument verification.
"""
from datetime import UTC, datetime
import math
import json
import hashlib
from typing import Any, Mapping

from .macro_reaction_scheduler_v1 import (
    CROSS_FIELDS, MAX_SOURCE_AGE_SECONDS,
    M9FPlanningError, evaluate_m9f_source_gate,
)
from .macro_reaction_snapshot_v1 import extract_btc_evidence_from_sop_packet

MODEL = "SPOT_V4_MACRO_M9F_POINT_IN_TIME_EVIDENCE_V1"
OBSERVATION_SCHEMA = "SPOT_V4_INTRADAY_MARKET_OBSERVATION_V1"
AUTHORITY = {"decision_authority": "NONE", "ready_effect": "NONE", "execution_effect": "NONE"}
INSTRUMENTS = {
    "us2y": ("US_2Y_TREASURY_YIELD", "PERCENT_APY"),
    "us10y": ("US_10Y_TREASURY_YIELD", "PERCENT_APY"),
    "dxy": ("US_DOLLAR_INDEX", "INDEX_POINTS"),
    "oil": ("WTI_CRUDE_OIL", "USD_PER_BARREL"),
}
ALLOWED_OBSERVATION_METHODS = {"INTRADAY_TICK", "INTRADAY_BAR_CLOSE"}
MAX_BAR_DURATION_SECONDS = 300


def _parse_stamp(value: Any) -> datetime:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise M9FPlanningError("TIMESTAMP_INVALID") from exc
    if parsed.utcoffset() is None:
        raise M9FPlanningError("TIMESTAMP_TIMEZONE_REQUIRED")
    return parsed.astimezone(UTC)


def _number(value: Any) -> float:
    if isinstance(value, bool):
        raise M9FPlanningError("INVALID_BOOLEAN_MARKET_VALUE")
    try:
        result = float(value)
    except (ValueError, TypeError) as exc:
        raise M9FPlanningError("INVALID_MARKET_VALUE") from exc
    if not math.isfinite(result):
        raise M9FPlanningError("NON_FINITE_MARKET_VALUE")
    return result


def normalize_market_observation(
    key: str,
    observation: Mapping[str, Any],
    *,
    as_of: datetime,
    max_age_seconds: int,
) -> dict[str, Any]:
    """Reject nonintraday daily close/FRED daily series and synthetic timestamps."""
    if key not in INSTRUMENTS:
        raise M9FPlanningError("INSTRUMENT_NOT_SUPPORTED")
    if not isinstance(observation, Mapping) or observation.get("schema") != OBSERVATION_SCHEMA:
        raise M9FPlanningError(f"{key.upper()}_OBSERVATION_SCHEMA_INVALID")
    symbol, unit = INSTRUMENTS[key]
    if observation.get("instrument") != symbol or observation.get("unit") != unit:
        raise M9FPlanningError(f"{key.upper()}_INSTRUMENT_OR_UNIT_MISMATCH")
    if observation.get("observation_method") not in ALLOWED_OBSERVATION_METHODS:
        raise M9FPlanningError(f"{key.upper()}_INTRADAY_OBSERVATION_REQUIRED")
    if not observation.get("source") or not observation.get("source_record_id"):
        raise M9FPlanningError(f"{key.upper()}_SOURCE_PROVENANCE_REQUIRED")
    if observation.get("source_observed_at") in (None, ""):
        raise M9FPlanningError(f"{key.upper()}_SOURCE_OBSERVATION_TIME_REQUIRED")
    if observation.get("retrieved_at") in (None, ""):
        raise M9FPlanningError(f"{key.upper()}_RETRIEVAL_TIME_REQUIRED")
    observed = _parse_stamp(observation["source_observed_at"])
    retrieved = _parse_stamp(observation["retrieved_at"])
    point = _parse_stamp(as_of)
    if observed > retrieved or retrieved > point:
        raise M9FPlanningError(f"{key.upper()}_LOOKAHEAD_OR_BACKDATED_RETRIEVAL")
    age = (point - observed).total_seconds()
    if age > max_age_seconds:
        raise M9FPlanningError(f"{key.upper()}_MARKET_OBSERVATION_STALE")
    method = observation["observation_method"]
    interval = observation.get("bar_duration_seconds")
    if method == "INTRADAY_BAR_CLOSE":
        if isinstance(interval, bool) or not isinstance(interval, int) or not 1 <= interval <= MAX_BAR_DURATION_SECONDS:
            raise M9FPlanningError(f"{key.upper()}_BAR_DURATION_INVALID")
        if observed == retrieved and interval == 0:
            raise M9FPlanningError(f"{key.upper()}_BAR_CLOSE_INVALID")
    elif interval not in (None, 0):
        raise M9FPlanningError(f"{key.upper()}_TICK_WITH_BAR_DURATION")
    value = _number(observation.get("value"))
    if key in {"us2y", "us10y"} and not 0 <= value <= 30:
        raise M9FPlanningError(f"{key.upper()}_YIELD_OUT_OF_RANGE")
    if key == "dxy" and not 20 <= value <= 250:
        raise M9FPlanningError("DXY_INDEX_OUT_OF_RANGE")
    if key == "oil" and not -100 <= value <= 500:
        raise M9FPlanningError("WTI_PRICE_OUT_OF_RANGE")
    return {
        "value": value,
        "observed_at": observed.isoformat(),
        "source": str(observation["source"]),
        "reference": str(observation["source_record_id"]),
        "instrument": symbol,
        "unit": unit,
        "observation_method": method,
        "retrieved_at": retrieved.isoformat(),
        "provenance_source_observed_at": observed.isoformat(),
    }


def assemble_m9f_evidence(
    event_state: Mapping[str, Any],
    *,
    checkpoint: str,
    as_of: datetime,
    btc_packet: Mapping[str, Any] | None,
    cross_observations: Mapping[str, Any] | None,
    btc_capture_manifest: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Create a no-write evidence/gap assessment; only approved inputs can pass.

    Full source verification requires source-record IDs and ORIGINAL observation
    timestamps, not a snapshot JSON with a freshly assigned 'observed_at'.
    """
    point = _parse_stamp(as_of)
    sources = dict(cross_observations or {})
    validated: dict[str, Any] = {}
    issues: list[str] = []
    maximum_age = MAX_SOURCE_AGE_SECONDS.get(checkpoint)
    if maximum_age is None:
        raise M9FPlanningError("CHECKPOINT_INVALID")
    for key in CROSS_FIELDS:
        raw = sources.get(key)
        if not isinstance(raw, Mapping):
            issues.append(key.upper() + "_MISSING_INTRADAY_PROVIDER")
            continue
        try:
            validated[key] = normalize_market_observation(
                key, raw, as_of=point, max_age_seconds=maximum_age,
            )
        except M9FPlanningError as exc:
            issues.append(str(exc))
    btc_issues: list[str] = []
    projected_btc: dict[str, Any] | None = None
    if not isinstance(btc_packet, Mapping):
        btc_issues.append("BTC_CANONICAL_SOP_PACKET_UNAVAILABLE")
    else:
        try:
            projected_btc = extract_btc_evidence_from_sop_packet(btc_packet)
            if not (btc_packet.get("provenance") or {}).get("packet_sha256"):
                btc_issues.append("BTC_PACKET_SHA256_MISSING")
            expected = str((btc_packet.get("provenance") or {}).get("packet_sha256") or "")
            packet_body = dict(btc_packet)
            packet_provenance = dict(packet_body.get("provenance") or {})
            packet_provenance.pop("packet_sha256", None)
            packet_body["provenance"] = packet_provenance
            actual = hashlib.sha256(
                json.dumps(packet_body, sort_keys=True, separators=(",", ":"),
                           ensure_ascii=False, default=str).encode("utf-8")
            ).hexdigest()
            if not expected or actual != expected:
                btc_issues.append("BTC_PACKET_HASH_UNVERIFIED")
            capture = dict(btc_capture_manifest or {})
            if capture.get("packet_sha256") != expected or not expected:
                btc_issues.append("BTC_CAPTURE_MANIFEST_PACKET_HASH_MISMATCH")
            source_legs = capture.get("sources") or {}
            if not isinstance(source_legs, Mapping):
                source_legs = {}
            for name in ("spot", "futures_oi", "futures_funding", "futures_taker"):
                leg = source_legs.get(name)
                if not isinstance(leg, Mapping):
                    btc_issues.append("BTC_" + name.upper() + "_SOURCE_MANIFEST_MISSING")
                    continue
                if not leg.get("source") or not leg.get("source_record_id"):
                    btc_issues.append("BTC_" + name.upper() + "_PROVENANCE_MISSING")
                try:
                    stamp_at = _parse_stamp(leg.get("source_observed_at"))
                    retrieved_at = _parse_stamp(leg.get("retrieved_at"))
                    age = (point - stamp_at).total_seconds()
                    if stamp_at > retrieved_at or retrieved_at > point or not 0 <= age <= maximum_age:
                        btc_issues.append("BTC_" + name.upper() + "_STALE_OR_LOOKAHEAD")
                except M9FPlanningError:
                    btc_issues.append("BTC_" + name.upper() + "_OBSERVATION_TIME_INVALID")
        except Exception:
            btc_issues.append("BTC_PACKET_INVALID_OR_PROVENANCE_BAD")
    gate = evaluate_m9f_source_gate(
        event_state, checkpoint=checkpoint, observed_at=point,
        btc_packet=btc_packet, cross_market=validated,
    )
    reasons = sorted(set(issues + btc_issues + list(gate.get("reasons") or [])))
    ready = gate.get("status") == "READY_FOR_M3_BUILDER" and not reasons
    if gate["status"] in {"WAIT_OFFICIAL_ACTUAL", "NOT_DUE", "MISSED_NO_CAUSAL_SNAPSHOT"}:
        status = gate["status"]
    else:
        status = "READY_FOR_M3_BUILDER" if ready else "WAIT_SOURCE"
    return {
        "schema": MODEL,
        "status": status,
        "checkpoint": checkpoint,
        "event_id": event_state.get("event_id"),
        "as_of_utc": point.isoformat(),
        "btc_evidence": projected_btc if ready else None,
        "cross_market_evidence": validated if ready else None,
        "blockers": reasons,
        "network_call_count": 0,
        "file_mutation": False,
        "m3_snapshot_published": False,
        **AUTHORITY,
    }