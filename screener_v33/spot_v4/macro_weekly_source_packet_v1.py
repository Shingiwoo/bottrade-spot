from __future__ import annotations

"""Weekly Macro M9B source-packet and verification contract.

M9B assembles source evidence only. It does not reason, forecast, publish an
M1 baseline, mutate M1-M8 production pointers, or gain trading authority.
BTC evidence reuses the existing SOP_ANALYSIS_DATA_PACKET_V2 collector/output.
External macro/cross-market adapters must provide explicit provenance.
"""

from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
import hashlib
import json
import os
from pathlib import Path
import re
from typing import Any, Mapping, Sequence
from zoneinfo import ZoneInfo

from .macro_reaction_snapshot_v1 import extract_btc_evidence_from_sop_packet

MODEL = "SPOT_V4_MACRO_WEEKLY_SOURCE_PACKET_V1"
SCHEMA_VERSION = "1.0.0"
PACKET_VERSION = "WEEKLY_MACRO_BTC_SOURCE_PACKET_V1"
PACKET_CLASS = "BTC_WEEKLY_MACRO_SOURCE_EVIDENCE_PACKET"
SOP_VERSION = "SOP_WEEKLY_MACRO_BTC_V1_1"
WIB = ZoneInfo("Asia/Jakarta")

DECISION_AUTHORITY = "NONE"
READY_EFFECT = "NONE"
EXECUTION_EFFECT = "NONE"

SOURCE_STATUSES = {
    "COMPLETE",
    "PARTIAL",
    "UNAVAILABLE",
    "WAIT_OFFICIAL",
    "REQUIRES_EXTERNAL_VERIFICATION",
}
FRESHNESS_STATES = {"FRESH", "STALE", "UNAVAILABLE"}
GATE_STATUSES = {
    "READY_FOR_REASONING",
    "PARTIAL_READY_FOR_REASONING",
    "WAIT_SOURCE",
    "FAIL_CLOSED",
}
WEEKEND_DEADLINE_POLICIES = {
    "FAIL_CLOSED_NO_BASELINE",
    "PUBLISH_PARTIAL_WITH_WAIT_OFFICIAL",
}
WEEK_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})/(\d{4}-\d{2}-\d{2})$")

REASONING_CORE_SOURCE_FAMILIES = (
    "historical_macro_series",
    "macro_cluster_inputs",
    "consensus_nowcast_inputs",
)

REQUIRED_FAMILIES = (
    "btc_current_state",
    "weekly_calendar",
    "historical_macro_series",
    "macro_cluster_inputs",
    "consensus_nowcast_inputs",
    "rates_dxy_transmission",
    "liquidity_context",
    "institutional_context",
    "btc_technical_geometry",
    "btc_spot_futures_flow",
    "pre_pricing_state",
    "event_clusters",
)

REASONING_ONLY_OUTPUTS = (
    "macro_cluster_state",
    "forecast_actual_ranges",
    "surprise_scenarios",
    "liquidity_state",
    "institutional_flow",
    "priced_in_state",
    "absorption_state",
    "daily_paths",
    "weekly_path",
    "path_switch_levels",
    "invalidation",
    "reaction_timing",
    "reaction_snapshots",
    "geopolitical_energy_override",
    "catalyst_acceptance_state",
    "transmission_conflict_state",
    "rebase_reason",
)

OFFICIAL_SOURCE_TYPES = {
    "BLS",
    "BEA",
    "CENSUS",
    "FEDERAL_RESERVE",
    "US_TREASURY",
    "DEPARTMENT_OF_LABOR",
    "OFFICIAL_PUBLISHER",
}
CALENDAR_SOURCE_TYPES = {
    "ECONOMIC_CALENDAR",
    "PUBLIC_CALENDAR",
    "CONSENSUS_PROVIDER",
}
FORBIDDEN_CALENDAR_ACTUAL_FIELDS = {
    "actual",
    "actual_value",
    "official_actual",
    "released_actual",
    "actual_revised",
}

class MacroWeeklySourceValidationError(ValueError):
    def __init__(self, errors: Sequence[str]):
        self.errors = tuple(str(x) for x in errors)
        super().__init__("; ".join(self.errors))

class MacroWeeklySourcePublishError(RuntimeError):
    pass

@dataclass(frozen=True)
class FreshnessPolicy:
    btc_spot_futures_seconds: int = 15 * 60
    calendar_metadata_seconds: int = 72 * 3600
    historical_series_seconds: int = 35 * 24 * 3600
    rates_seconds: int = 72 * 3600
    dxy_seconds: int = 72 * 3600
    oil_seconds: int = 72 * 3600
    equity_risk_seconds: int = 72 * 3600
    liquidity_seconds: int = 14 * 24 * 3600
    institutional_seconds: int = 72 * 3600
    pre_pricing_seconds: int = 24 * 3600

    def max_age(self, family: str) -> int:
        mapping = {
            "btc_spot_futures": self.btc_spot_futures_seconds,
            "calendar_metadata": self.calendar_metadata_seconds,
            "historical_series": self.historical_series_seconds,
            "us2y": self.rates_seconds,
            "us10y": self.rates_seconds,
            "dxy": self.dxy_seconds,
            "oil": self.oil_seconds,
            "equity_risk": self.equity_risk_seconds,
            "liquidity": self.liquidity_seconds,
            "institutional": self.institutional_seconds,
            "pre_pricing": self.pre_pricing_seconds,
        }
        if family not in mapping:
            raise MacroWeeklySourceValidationError((f"freshness_family:UNKNOWN:{family}",))
        return int(mapping[family])


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def content_hash(payload: Mapping[str, Any]) -> str:
    body = dict(payload)
    body.pop("content_hash", None)
    return hashlib.sha256(_canonical(body).encode("utf-8")).hexdigest()


def _hash(prefix: str, payload: Mapping[str, Any], size: int = 24) -> str:
    return prefix + hashlib.sha256(_canonical(payload).encode("utf-8")).hexdigest()[:size]


def _parse_ts(value: Any, field: str, errors: list[str]) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{field}:REQUIRED")
        return None
    try:
        stamp = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        errors.append(f"{field}:INVALID_ISO8601")
        return None
    if stamp.tzinfo is None or stamp.utcoffset() is None:
        errors.append(f"{field}:TIMEZONE_REQUIRED")
        return None
    return stamp.astimezone(UTC)


def _parse_week(value: Any, errors: list[str]) -> tuple[date, date] | None:
    if not isinstance(value, str):
        errors.append("week_id:REQUIRED")
        return None
    match = WEEK_RE.fullmatch(value.strip())
    if not match:
        errors.append("week_id:EXPECTED_YYYY-MM-DD/YYYY-MM-DD")
        return None
    try:
        start = date.fromisoformat(match.group(1))
        end = date.fromisoformat(match.group(2))
    except ValueError:
        errors.append("week_id:INVALID_DATE")
        return None
    if end - start != timedelta(days=6):
        errors.append("week_id:EXPECTED_7_CALENDAR_DAYS")
    return start, end


def _iso(value: datetime) -> str:
    if value.tzinfo is None or value.utcoffset() is None:
        raise MacroWeeklySourceValidationError(("TIMEZONE_REQUIRED",))
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _status(value: Any, *, default: str = "UNAVAILABLE") -> str:
    text = str(value or default).upper()
    return text if text in SOURCE_STATUSES else default


def _freshness(as_of: datetime | None, cutoff: datetime, max_age_seconds: int) -> tuple[str, float | None]:
    if as_of is None:
        return "UNAVAILABLE", None
    age = (cutoff - as_of).total_seconds()
    if age < -1:
        return "UNAVAILABLE", age
    return ("FRESH" if age <= max_age_seconds else "STALE"), max(0.0, age)


def _source_reference(row: Mapping[str, Any]) -> str | None:
    for key in ("reference", "uri", "url", "publisher"):
        value = row.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def _validate_source_record(
    raw: Mapping[str, Any] | None,
    *,
    family: str,
    cutoff: datetime,
    max_age_seconds: int,
    errors: list[str],
    required: bool = False,
) -> dict[str, Any]:
    if not isinstance(raw, Mapping) or not raw:
        if required:
            return {
                "status": "UNAVAILABLE",
                "family": family,
                "freshness": "UNAVAILABLE",
                "max_age_seconds": max_age_seconds,
                "error": "SOURCE_MISSING",
            }
        return {
            "status": "UNAVAILABLE",
            "family": family,
            "freshness": "UNAVAILABLE",
            "max_age_seconds": max_age_seconds,
            "error": None,
        }

    row = dict(raw)
    status = _status(row.get("status"), default="COMPLETE")
    prefix = f"source.{family}"
    source_id = str(row.get("source_id") or "").strip()
    source_type = str(row.get("source_type") or "").strip().upper()
    reference = _source_reference(row)

    if status not in {"UNAVAILABLE", "REQUIRES_EXTERNAL_VERIFICATION", "WAIT_OFFICIAL"}:
        if not source_id:
            errors.append(f"{prefix}.source_id:REQUIRED")
        if not source_type:
            errors.append(f"{prefix}.source_type:REQUIRED")
        if not reference:
            errors.append(f"{prefix}.reference:REQUIRED")

    as_of = _parse_ts(row.get("as_of"), f"{prefix}.as_of", errors) if row.get("as_of") else None
    fetched = _parse_ts(row.get("fetched_at"), f"{prefix}.fetched_at", errors) if row.get("fetched_at") else None
    if status not in {"UNAVAILABLE", "REQUIRES_EXTERNAL_VERIFICATION", "WAIT_OFFICIAL"}:
        if as_of is None:
            errors.append(f"{prefix}.as_of:REQUIRED_FOR_AVAILABLE_SOURCE")
        if fetched is None:
            errors.append(f"{prefix}.fetched_at:REQUIRED_FOR_AVAILABLE_SOURCE")
    if as_of and as_of > cutoff:
        errors.append(f"{prefix}.as_of:FUTURE_SOURCE_FORBIDDEN")
    if fetched and fetched > cutoff + timedelta(seconds=1):
        errors.append(f"{prefix}.fetched_at:FUTURE_FETCH_FORBIDDEN")
    freshness, age = _freshness(as_of, cutoff, max_age_seconds)
    if status in {"UNAVAILABLE", "REQUIRES_EXTERNAL_VERIFICATION", "WAIT_OFFICIAL"}:
        freshness = "UNAVAILABLE"
    elif freshness == "STALE":
        status = "PARTIAL"

    data = row.get("data")
    if family in {"us2y", "us10y", "dxy", "oil", "equity_risk"} and status not in {
        "UNAVAILABLE", "REQUIRES_EXTERNAL_VERIFICATION", "WAIT_OFFICIAL"
    }:
        if not isinstance(data, Mapping) or data.get("value") is None:
            errors.append(f"{prefix}.data.value:REQUIRED")

    return {
        "status": status,
        "family": family,
        "source_id": source_id or None,
        "source_type": source_type or None,
        "publisher": row.get("publisher"),
        "reference": reference,
        "as_of": _iso(as_of) if as_of else None,
        "fetched_at": _iso(fetched) if fetched else None,
        "freshness": freshness,
        "age_seconds": age,
        "max_age_seconds": max_age_seconds,
        "delayed": bool(row.get("delayed", False)),
        "error": row.get("error"),
        "data": data,
    }


def _manifest_row(record: Mapping[str, Any]) -> dict[str, Any] | None:
    if record.get("source_id") in (None, ""):
        return None
    return {
        "source_id": record.get("source_id"),
        "source_type": record.get("source_type"),
        "publisher": record.get("publisher"),
        "reference": record.get("reference"),
        "as_of": record.get("as_of"),
        "retrieved_at": record.get("fetched_at"),
        "freshness": record.get("freshness"),
        "delayed": bool(record.get("delayed", False)),
        "error": record.get("error"),
    }


def _normalize_calendar(
    rows: Sequence[Mapping[str, Any]] | None,
    *,
    week: tuple[date, date],
    cutoff: datetime,
    max_age_seconds: int,
    errors: list[str],
) -> tuple[list[dict[str, Any]], str]:
    out: list[dict[str, Any]] = []
    identities: set[str] = set()
    calendar_status = "COMPLETE"
    start, end = week
    for index, raw in enumerate(rows or []):
        if not isinstance(raw, Mapping):
            errors.append(f"weekly_calendar[{index}]:MAPPING_REQUIRED")
            continue
        row = dict(raw)
        prefix = f"weekly_calendar[{index}]"
        for field in (
            "event_id",
            "event_name",
            "event_category",
            "importance",
            "source_schedule",
            "scheduled_at_utc",
            "release_time_wib",
            "verification_status",
        ):
            if row.get(field) in (None, "", []):
                errors.append(f"{prefix}.{field}:REQUIRED")
        for field in FORBIDDEN_CALENDAR_ACTUAL_FIELDS:
            if row.get(field) not in (None, ""):
                errors.append(f"{prefix}.{field}:FUTURE_ACTUAL_FORBIDDEN_IN_WEEKLY_SOURCE_PACKET")
        utc = _parse_ts(row.get("scheduled_at_utc"), f"{prefix}.scheduled_at_utc", errors)
        wib = _parse_ts(row.get("release_time_wib"), f"{prefix}.release_time_wib", errors)
        if utc and utc.utcoffset() != timedelta(0):
            errors.append(f"{prefix}.scheduled_at_utc:UTC_REQUIRED")
        if utc and wib and abs((utc - wib).total_seconds()) > 1:
            errors.append(f"{prefix}:UTC_WIB_INSTANT_MISMATCH")
        if wib and wib.astimezone(WIB).date() < start:
            errors.append(f"{prefix}:EVENT_BEFORE_TARGET_WEEK")
        if wib and wib.astimezone(WIB).date() > end:
            errors.append(f"{prefix}:EVENT_AFTER_TARGET_WEEK")
        if row.get("consensus") is not None:
            if not row.get("source_consensus"):
                errors.append(f"{prefix}.source_consensus:REQUIRED")
            consensus_as_of = _parse_ts(row.get("consensus_as_of"), f"{prefix}.consensus_as_of", errors)
            if consensus_as_of and consensus_as_of > cutoff:
                errors.append(f"{prefix}.consensus_as_of:FUTURE_SOURCE_FORBIDDEN")
        stable = _hash(
            "MEVT-",
            {
                "event_name": str(row.get("event_name") or "").strip().upper(),
                "event_category": str(row.get("event_category") or "").strip().upper(),
                "scheduled_at_utc": row.get("scheduled_at_utc"),
                "source_schedule": row.get("source_schedule"),
            },
        )
        if stable in identities:
            errors.append(f"{prefix}:DUPLICATE_STABLE_EVENT_IDENTITY")
        identities.add(stable)
        verification = str(row.get("verification_status") or "").upper()
        if verification not in {"VERIFIED", "PARTIAL", "UNVERIFIED"}:
            errors.append(f"{prefix}.verification_status:INVALID")
        schedule_as_of = _parse_ts(row.get("schedule_as_of"), f"{prefix}.schedule_as_of", errors)
        retrieved_at = _parse_ts(row.get("retrieved_at"), f"{prefix}.retrieved_at", errors)
        if schedule_as_of and schedule_as_of > cutoff:
            errors.append(f"{prefix}.schedule_as_of:FUTURE_SOURCE_FORBIDDEN")
        if retrieved_at and retrieved_at > cutoff + timedelta(seconds=1):
            errors.append(f"{prefix}.retrieved_at:FUTURE_FETCH_FORBIDDEN")
        freshness, age = _freshness(schedule_as_of, cutoff, max_age_seconds)
        if verification != "VERIFIED" or freshness != "FRESH":
            calendar_status = "PARTIAL"
        out.append({
            **row,
            "stable_event_identity": stable,
            "scheduled_at_utc": _iso(utc) if utc else row.get("scheduled_at_utc"),
            "release_time_wib": wib.astimezone(WIB).isoformat() if wib else row.get("release_time_wib"),
            "schedule_as_of": _iso(schedule_as_of) if schedule_as_of else row.get("schedule_as_of"),
            "retrieved_at": _iso(retrieved_at) if retrieved_at else row.get("retrieved_at"),
            "freshness": freshness,
            "age_seconds": age,
            "max_age_seconds": max_age_seconds,
        })
    if not out:
        calendar_status = "UNAVAILABLE"
    return out, calendar_status


def _normalize_event_clusters(
    rows: Sequence[Mapping[str, Any]] | None,
    *,
    calendar_events: Sequence[Mapping[str, Any]],
    errors: list[str],
) -> list[dict[str, Any]]:
    known = {str(x.get("event_id")) for x in calendar_events if x.get("event_id")}
    owners: dict[str, str] = {}
    out: list[dict[str, Any]] = []
    for index, raw in enumerate(rows or []):
        prefix = f"event_clusters[{index}]"
        if not isinstance(raw, Mapping):
            errors.append(f"{prefix}:MAPPING_REQUIRED")
            continue
        row = dict(raw)
        for field in (
            "event_cluster_id",
            "cluster_start_wib",
            "cluster_end_wib",
            "cluster_components",
            "cluster_primary_driver",
            "cluster_conflict_risk",
            "cluster_importance",
        ):
            if row.get(field) in (None, "", []):
                errors.append(f"{prefix}.{field}:REQUIRED")
        start_errors: list[str] = []
        end_errors: list[str] = []
        start = _parse_ts(row.get("cluster_start_wib"), f"{prefix}.cluster_start_wib", start_errors)
        end = _parse_ts(row.get("cluster_end_wib"), f"{prefix}.cluster_end_wib", end_errors)
        errors.extend(start_errors)
        errors.extend(end_errors)
        if start and end and end <= start:
            errors.append(f"{prefix}:END_MUST_FOLLOW_START")
        components = row.get("cluster_components")
        if isinstance(components, list):
            for event_id in [str(x) for x in components]:
                if event_id not in known:
                    errors.append(f"{prefix}.cluster_components:UNKNOWN_EVENT:{event_id}")
                owner = owners.get(event_id)
                if owner and owner != str(row.get("event_cluster_id") or ""):
                    errors.append(f"{prefix}.cluster_components:DUPLICATE_MEMBERSHIP:{event_id}")
                owners[event_id] = str(row.get("event_cluster_id") or "")
        if row.get("cluster_primary_driver") not in (None, "") and str(row.get("cluster_primary_driver")) not in known:
            errors.append(f"{prefix}.cluster_primary_driver:UNKNOWN_EVENT")
        out.append(row)
    return out


def weekend_blocking_gate(
    rows: Sequence[Mapping[str, Any]] | None,
    *,
    deadline_reached: bool = False,
    deadline_policy: str = "FAIL_CLOSED_NO_BASELINE",
) -> dict[str, Any]:
    policy = str(deadline_policy or "").upper()
    if policy not in WEEKEND_DEADLINE_POLICIES:
        raise MacroWeeklySourceValidationError((f"weekend_deadline_policy:INVALID:{policy}",))

    # An omitted inventory is not equivalent to a verified empty inventory.
    # Weekly reasoning must explicitly prove either:
    #   - no blocking weekend catalysts were found (rows=[]), or
    #   - every discovered blocking catalyst has a verified official result.
    inventory_verified = rows is not None
    unresolved: list[str] = []
    blocking: list[str] = []
    for raw in rows or []:
        if not isinstance(raw, Mapping):
            continue
        if raw.get("blocking_weekend_event") is not True:
            continue
        event_id = str(raw.get("event_id") or raw.get("event_name") or "UNKNOWN")
        blocking.append(event_id)
        official = str(raw.get("official_result_status") or "UNAVAILABLE").upper()
        if official not in {"VERIFIED", "AVAILABLE"}:
            unresolved.append(event_id)

    if not inventory_verified:
        if not deadline_reached:
            status = "WAIT_SOURCE"
        elif policy == "FAIL_CLOSED_NO_BASELINE":
            status = "FAIL_CLOSED"
        else:
            status = "PARTIAL_READY_FOR_REASONING"
    elif not unresolved:
        status = "READY_FOR_REASONING"
    elif not deadline_reached:
        status = "WAIT_SOURCE"
    elif policy == "FAIL_CLOSED_NO_BASELINE":
        status = "FAIL_CLOSED"
    else:
        status = "PARTIAL_READY_FOR_REASONING"

    return {
        "status": status,
        "inventory_verified": inventory_verified,
        "inventory_status": "VERIFIED" if inventory_verified else "UNVERIFIED",
        "blocking_event_count": len(blocking),
        "unresolved_event_ids": unresolved,
        "deadline_reached": bool(deadline_reached),
        "deadline_policy": policy,
        "invented_result": False,
    }


def _extract_btc(
    packet: Mapping[str, Any] | None,
    *,
    cutoff: datetime,
    policy: FreshnessPolicy,
    errors: list[str],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    if not isinstance(packet, Mapping) or not packet:
        missing = {
            "status": "UNAVAILABLE",
            "freshness": "UNAVAILABLE",
            "source": "SOP_ANALYSIS_DATA_PACKET_V2",
            "error": "BTC_PACKET_MISSING",
        }
        return missing, []
    try:
        evidence = extract_btc_evidence_from_sop_packet(packet)
    except Exception as exc:
        errors.append(f"btc_packet:INVALID:{type(exc).__name__}:{exc}")
        return {
            "status": "UNAVAILABLE",
            "freshness": "UNAVAILABLE",
            "source": "SOP_ANALYSIS_DATA_PACKET_V2",
            "error": "BTC_PACKET_INVALID",
        }, []
    observed_errors: list[str] = []
    observed = _parse_ts(evidence.get("observed_at"), "btc_packet.observed_at", observed_errors)
    errors.extend(observed_errors)
    if observed and observed > cutoff:
        errors.append("btc_packet.observed_at:FUTURE_SOURCE_FORBIDDEN")
    freshness, age = _freshness(observed, cutoff, policy.btc_spot_futures_seconds)
    status = "COMPLETE" if freshness == "FRESH" else "PARTIAL"
    source_manifest = list(evidence.get("source_manifest") or [])
    return {
        "status": status,
        "freshness": freshness,
        "age_seconds": age,
        "max_age_seconds": policy.btc_spot_futures_seconds,
        **evidence,
    }, source_manifest


def _normalize_cross_market(
    raw: Mapping[str, Mapping[str, Any]] | None,
    *,
    cutoff: datetime,
    policy: FreshnessPolicy,
    errors: list[str],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    source = dict(raw or {})
    out: dict[str, Any] = {}
    manifest: list[dict[str, Any]] = []
    for family in ("us2y", "us10y", "dxy", "oil", "equity_risk"):
        record = _validate_source_record(
            source.get(family),
            family=family,
            cutoff=cutoff,
            max_age_seconds=policy.max_age(family),
            errors=errors,
            required=family in {"us2y", "us10y", "dxy"},
        )
        # Known historical dollar indexes/futures ETFs are not ICE DXY.
        # A provider record with a value and a retrieval time alone
        # cannot upgrade a WRONG instrument to official DXY evidence.
        if family=="dxy" and record.get("status") not in (
                "UNAVAILABLE","REQUIRES_EXTERNAL_VERIFICATION","WAIT_OFFICIAL"):
            identity=" ".join(str(x or "") for x in (
                record.get("source_id"),record.get("reference"),
                (record.get("data") or {}).get("instrument") if isinstance(record.get("data"),Mapping) else None,
                (record.get("data") or {}).get("series_id") if isinstance(record.get("data"),Mapping) else None,
            )).upper()
            invalid_proxies=("DTWEXBGS","DTWEXAFEGS","TWEXB","BROAD_TRADE_WEIGHTED",
                             "TRADE_WEIGHTED_US_DOLLAR","DOLLAR_ETF_UUP","FRED:DXY_PROXY")
            if any(proxy in identity for proxy in invalid_proxies):
                record["status"]="UNAVAILABLE"
                record["freshness"]="UNAVAILABLE"
                record["data"]=None
                record["error"]="KNOWN_NON_ICE_DXY_INSTRUMENT"
        if family in {"us2y","us10y"} and record.get("status")=="COMPLETE":
            data=record.get("data")
            if isinstance(data,Mapping) and (
                    data.get("frequency")=="DAILY" or data.get("intraday_eligible") is False):
                # DAILY yields stay context, never original intraday ticks.
                record["status"]="PARTIAL"
                record["delayed"]=True
                record["data"]={**data,"intraday_eligible":False}
        out[family] = record
        row = _manifest_row(record)
        if row:
            manifest.append(row)
    return out, manifest


def _normalize_historical(
    rows: Mapping[str, Mapping[str, Any]] | None,
    *,
    cutoff: datetime,
    policy: FreshnessPolicy,
    errors: list[str],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    out: dict[str, Any] = {}
    manifest: list[dict[str, Any]] = []
    for series_id, raw in sorted(dict(rows or {}).items()):
        record = _validate_source_record(
            raw,
            family="historical_series",
            cutoff=cutoff,
            max_age_seconds=policy.historical_series_seconds,
            errors=errors,
            required=False,
        )
        data = record.get("data")
        if data is not None and not isinstance(data, (list, Mapping)):
            errors.append(f"historical_macro_series.{series_id}.data:LIST_OR_MAPPING_REQUIRED")
        record["series_id"] = str(series_id)
        out[str(series_id)] = record
        row = _manifest_row(record)
        if row:
            manifest.append(row)
    return out, manifest


def _dedupe_manifest(rows: Sequence[Mapping[str, Any]], errors: list[str]) -> list[dict[str, Any]]:
    seen: dict[str, str] = {}
    out: list[dict[str, Any]] = []
    for raw in rows:
        if not isinstance(raw, Mapping):
            continue
        row = dict(raw)
        sid = str(row.get("source_id") or "").strip()
        if not sid:
            continue
        fingerprint = _canonical({
            "source_type": row.get("source_type"),
            "publisher": row.get("publisher"),
            "reference": row.get("reference"),
            "as_of": row.get("as_of"),
            "retrieved_at": row.get("retrieved_at"),
        })
        if sid in seen:
            if seen[sid] != fingerprint:
                errors.append(f"source_manifest:DUPLICATE_SOURCE_ID_CONFLICT:{sid}")
            continue
        seen[sid] = fingerprint
        out.append(row)
    return out


def _family_status(value: Any) -> str:
    if isinstance(value, Mapping):
        status = value.get("status")
        if isinstance(status, str) and status in SOURCE_STATUSES:
            return status
    return "UNAVAILABLE"


def build_weekly_source_packet(
    *,
    week_id: str,
    generated_at: str | datetime,
    btc_sop_packet: Mapping[str, Any] | None = None,
    btc_source_quality: Mapping[str, Any] | None = None,
    calendar_events: Sequence[Mapping[str, Any]] | None = None,
    historical_macro_series: Mapping[str, Mapping[str, Any]] | None = None,
    cross_market: Mapping[str, Mapping[str, Any]] | None = None,
    treasury_fred_daily_crosscheck: Mapping[str,Any] | None = None,
    liquidity_context: Mapping[str, Any] | None = None,
    institutional_context: Mapping[str, Any] | None = None,
    pre_pricing_state: Mapping[str, Any] | None = None,
    consensus_nowcast_inputs: Mapping[str, Any] | None = None,
    macro_cluster_inputs: Mapping[str, Any] | None = None,
    event_clusters: Sequence[Mapping[str, Any]] | None = None,
    weekend_events: Sequence[Mapping[str, Any]] | None = None,
    weekend_deadline_reached: bool = False,
    weekend_deadline_policy: str = "FAIL_CLOSED_NO_BASELINE",
    freshness_policy: FreshnessPolicy | None = None,
) -> dict[str, Any]:
    errors: list[str] = []
    week = _parse_week(week_id, errors)
    if isinstance(generated_at, datetime):
        cutoff = generated_at.astimezone(UTC) if generated_at.tzinfo else None
        if cutoff is None:
            errors.append("generated_at:TIMEZONE_REQUIRED")
    else:
        cutoff = _parse_ts(generated_at, "generated_at", errors)
    if week is None or cutoff is None:
        raise MacroWeeklySourceValidationError(errors)
    policy = freshness_policy or FreshnessPolicy()

    calendar, calendar_status = _normalize_calendar(
        calendar_events,
        week=week,
        cutoff=cutoff,
        max_age_seconds=policy.calendar_metadata_seconds,
        errors=errors,
    )
    btc, btc_manifest = _extract_btc(
        btc_sop_packet, cutoff=cutoff, policy=policy, errors=errors
    )
    if btc_source_quality is not None:
        from .macro_m9b_btc_quality_v1 import (
            SCHEMA as BTC_QUALITY_SCHEMA, assess_m9b_btc_sop_quality,
        )
        expected_quality=assess_m9b_btc_sop_quality(btc_sop_packet,as_of=cutoff)
        if (dict(btc_source_quality)!=expected_quality
                or btc_source_quality.get("schema")!=BTC_QUALITY_SCHEMA
                or btc_source_quality.get("source_packet_sha256")!=(
                    (btc.get("source_packet_sha256") if btc_sop_packet else None)
                )
                or btc_source_quality.get("authority",{}).get("decision_authority")!="NONE"):
            raise MacroWeeklySourceValidationError(("btc_source_quality:SCHEMA_OR_SOURCE_HASH_INVALID",))
        quality_sections=btc_source_quality.get("section_status") or {}
        if set(quality_sections)!={"btc_current_state","btc_technical_geometry","btc_spot_futures_flow"}:
            raise MacroWeeklySourceValidationError(("btc_source_quality:SECTION_SET_INVALID",))
        if any(value not in {"COMPLETE","PARTIAL","UNAVAILABLE"} for value in quality_sections.values()):
            raise MacroWeeklySourceValidationError(("btc_source_quality:SECTION_STATUS_INVALID",))
        if btc.get("status")!="COMPLETE" and "COMPLETE" in quality_sections.values():
            raise MacroWeeklySourceValidationError(("btc_source_quality:CANNOT_UPGRADE_STALE_SOURCE",))
        btc["quality_admission"]={
            "schema":btc_source_quality["schema"],
            "section_status":dict(quality_sections),
            "source_packet_sha256":btc_source_quality.get("source_packet_sha256"),
            "blockers":list(btc_source_quality.get("blockers") or []),
            "forming_candle_timeframes":list(btc_source_quality.get("forming_candle_timeframes") or []),
            "price_kind":btc_source_quality.get("btc_price_kind"),
            "exchange_source_times":dict(btc_source_quality.get("exchange_source_times") or {}),
            "closed_bar_evidence":dict(btc_source_quality.get("closed_bar_evidence") or {}),
            "causal_swing_evidence":dict(btc_source_quality.get("causal_swing_evidence") or {}),
            "closed_15m_flow_evidence":dict(btc_source_quality.get("closed_15m_flow_evidence") or {}),
            "visible_spot_orderbook_evidence":dict(btc_source_quality.get("visible_spot_orderbook_evidence") or {}),
            "participant_positioning_proxy_evidence":dict(btc_source_quality.get("participant_positioning_proxy_evidence") or {}),
        }
        btc["status"]=quality_sections["btc_current_state"]
        if btc["status"]=="UNAVAILABLE":
            # A rejected/tampered source cannot leak untrusted numeric
            # measurements into the published packet body, even as PARTIAL.
            btc["btc"]={"price":None,"return_1h_pct":None,
                        "return_4h_pct":None,"return_24h_pct":None}
            btc["spot"]={}
            btc["futures"]={}
            btc["technical"]={}
            btc["freshness"]="UNAVAILABLE"
    cross, cross_manifest = _normalize_cross_market(
        cross_market, cutoff=cutoff, policy=policy, errors=errors
    )
    if treasury_fred_daily_crosscheck is not None:
        audit=dict(treasury_fred_daily_crosscheck)
        if (audit.get("schema")!="SPOT_V4_M9B_TREASURY_FRED_DAILY_RATES_CROSSCHECK_V1"
                or audit.get("source_origin_verified") is not False
                or audit.get("intraday_eligible") is not False
                or audit.get("m9b_core_cross_market_promotion") is not False
                or audit.get("dxy_status")!="UNAVAILABLE"
                or audit.get("decision_authority")!="NONE"):
            raise MacroWeeklySourceValidationError(("treasury_fred_daily_crosscheck:NO_CROSS_MARKET_PROMOTION_ALLOWED",))
        # Purely descriptive, offline source comparison. This never fills
        # genuine DXY or intraday US2Y/US10Y quote fields or readiness.
        cross["treasury_fred_daily_crosscheck"]=audit
    historical, historical_manifest = _normalize_historical(
        historical_macro_series, cutoff=cutoff, policy=policy, errors=errors
    )

    extra_manifest: list[dict[str, Any]] = []
    normalized_context: dict[str, dict[str, Any]] = {}
    for name, raw, family, required in (
        ("liquidity_context", liquidity_context, "liquidity", False),
        ("institutional_context", institutional_context, "institutional", False),
        ("pre_pricing_state", pre_pricing_state, "pre_pricing", False),
    ):
        record = _validate_source_record(
            raw,
            family=family,
            cutoff=cutoff,
            max_age_seconds=policy.max_age(family),
            errors=errors,
            required=required,
        )
        normalized_context[name] = record
        row = _manifest_row(record)
        if row:
            extra_manifest.append(row)

    normalized_event_clusters = _normalize_event_clusters(
        event_clusters, calendar_events=calendar, errors=errors
    )

    calendar_manifest: list[dict[str, Any]] = []
    for event in calendar:
        if event.get("source_schedule"):
            calendar_manifest.append({
                "source_id": f"CAL:{event['stable_event_identity']}",
                "source_type": "ECONOMIC_CALENDAR",
                "publisher": event.get("schedule_publisher"),
                "reference": event.get("source_schedule"),
                "as_of": event.get("schedule_as_of"),
                "retrieved_at": event.get("retrieved_at"),
                "freshness": event.get("freshness"),
                "delayed": False,
                "error": None,
            })

    manifest = _dedupe_manifest(
        btc_manifest + cross_manifest + historical_manifest + extra_manifest + calendar_manifest,
        errors,
    )

    weekend_gate = weekend_blocking_gate(
        weekend_events,
        deadline_reached=weekend_deadline_reached,
        deadline_policy=weekend_deadline_policy,
    )

    required_gap_reasons: list[str] = []
    if btc.get("status") == "UNAVAILABLE":
        required_gap_reasons.append("BTC_CURRENT_STATE_UNAVAILABLE")
    if calendar_status == "UNAVAILABLE":
        required_gap_reasons.append("WEEKLY_CALENDAR_UNAVAILABLE")
    if any(cross[key].get("status") == "UNAVAILABLE" for key in ("us2y", "us10y", "dxy")):
        required_gap_reasons.append("CORE_CROSS_MARKET_UNAVAILABLE")
    if weekend_gate.get("inventory_verified") is not True:
        required_gap_reasons.append("WEEKEND_EVENT_INVENTORY_UNVERIFIED")

    stale_families: list[str] = []
    for key, record in cross.items():
        if record.get("freshness") == "STALE":
            stale_families.append(key)
    if btc.get("freshness") == "STALE":
        stale_families.append("btc_spot_futures")
    for key, record in normalized_context.items():
        if record.get("freshness") == "STALE":
            stale_families.append(key)
    for key, record in historical.items():
        if record.get("freshness") == "STALE":
            stale_families.append(f"historical:{key}")

    if weekend_gate["status"] in {"WAIT_SOURCE", "FAIL_CLOSED"}:
        gate_status = weekend_gate["status"]
    elif required_gap_reasons:
        gate_status = "PARTIAL_READY_FOR_REASONING"
    elif (calendar_status != "COMPLETE" or stale_families
            or any(cross[key].get("status")!="COMPLETE"
                   or cross[key].get("freshness")!="FRESH"
                   for key in ("us2y","us10y","dxy"))):
        # Presence of a value is not enough: DAILY historical rate data,
        # known USD proxy indexes and stale quotes cannot grant the
        # comprehensive weekly source packet its READY_FOR_REASONING gate.
        gate_status = "PARTIAL_READY_FOR_REASONING"
    else:
        gate_status = "READY_FOR_REASONING"

    section_status = {
        "btc_current_state": btc.get("status", "UNAVAILABLE"),
        "weekly_calendar": calendar_status,
        "historical_macro_series": "COMPLETE" if historical and all(
            x.get("status") == "COMPLETE" and x.get("freshness") == "FRESH"
            for x in historical.values()
        ) else ("PARTIAL" if historical else "UNAVAILABLE"),
        "macro_cluster_inputs": _status((macro_cluster_inputs or {}).get("status"), default="REQUIRES_EXTERNAL_VERIFICATION"),
        "consensus_nowcast_inputs": _status((consensus_nowcast_inputs or {}).get("status"), default="REQUIRES_EXTERNAL_VERIFICATION"),
        "rates_dxy_transmission": "COMPLETE" if all(
            cross[k].get("status") == "COMPLETE" and cross[k].get("freshness") == "FRESH"
            for k in ("us2y", "us10y", "dxy")
        ) else "PARTIAL",
        "liquidity_context": normalized_context["liquidity_context"]["status"],
        "institutional_context": normalized_context["institutional_context"]["status"],
        "btc_technical_geometry": (
            btc["quality_admission"]["section_status"]["btc_technical_geometry"]
            if btc_source_quality is not None else btc.get("status", "UNAVAILABLE")
        ),
        "btc_spot_futures_flow": (
            btc["quality_admission"]["section_status"]["btc_spot_futures_flow"]
            if btc_source_quality is not None else btc.get("status", "UNAVAILABLE")
        ),
        "pre_pricing_state": normalized_context["pre_pricing_state"]["status"],
        "event_clusters": "COMPLETE" if normalized_event_clusters else "UNAVAILABLE",
    }

    # Full READY requires the inputs from which actual ranges, surprises,
    # and macro-cluster narratives can be reasoned. Previously a packet could
    # be READY with no verified consensus or historical data (e.g. W41).
    # Keep partial reasoning explicitly opt-in via the original M9C gate.
    incomplete_core = [
        name for name in REASONING_CORE_SOURCE_FAMILIES
        if section_status[name] != "COMPLETE"
    ]
    if incomplete_core:
        required_gap_reasons.extend(
            f"REASONING_CORE_{name.upper()}_INCOMPLETE" for name in incomplete_core
        )
        if gate_status == "READY_FOR_REASONING":
            gate_status = "PARTIAL_READY_FOR_REASONING"

    reasoning_placeholders = {
        name: {
            "status": "REQUIRES_REASONING",
            "value": None,
            "source_packet_cannot_set": True,
        }
        for name in REASONING_ONLY_OUTPUTS
    }

    source_errors: list[dict[str, Any]] = []
    for family, record in cross.items():
        if record.get("error") or record.get("status") in {"UNAVAILABLE", "WAIT_OFFICIAL", "REQUIRES_EXTERNAL_VERIFICATION"}:
            source_errors.append({
                "family": family,
                "status": record.get("status"),
                "error": record.get("error"),
            })
    for name, record in normalized_context.items():
        if record.get("error") or record.get("status") in {"UNAVAILABLE", "WAIT_OFFICIAL", "REQUIRES_EXTERNAL_VERIFICATION"}:
            source_errors.append({
                "family": name,
                "status": record.get("status"),
                "error": record.get("error"),
            })
    if btc.get("error") or btc.get("status") == "UNAVAILABLE":
        source_errors.append({
            "family": "btc_current_state",
            "status": btc.get("status"),
            "error": btc.get("error"),
        })

    identity = {
        "week_id": week_id,
        "generated_at": _iso(cutoff),
        "source_ids": sorted(str(x.get("source_id")) for x in manifest if x.get("source_id")),
    }
    packet = {
        "schema": MODEL,
        "schema_version": SCHEMA_VERSION,
        "packet_version": PACKET_VERSION,
        "packet_class": PACKET_CLASS,
        "packet_id": _hash("MWSP-", identity),
        "week_id": week_id,
        "generated_at": _iso(cutoff),
        "generated_at_wib": cutoff.astimezone(WIB).isoformat(),
        "source_cutoff": _iso(cutoff),
        "sop_version": SOP_VERSION,
        "current_btc_state": btc,
        "weekly_calendar": {
            "status": calendar_status,
            "events": calendar,
            "target_week_start_wib": week[0].isoformat(),
            "target_week_end_wib": week[1].isoformat(),
        },
        "historical_macro_series": historical,
        "macro_cluster_inputs": dict(macro_cluster_inputs or {
            "status": "REQUIRES_EXTERNAL_VERIFICATION",
            "clusters": {},
        }),
        "consensus_nowcast_inputs": dict(consensus_nowcast_inputs or {
            "status": "REQUIRES_EXTERNAL_VERIFICATION",
            "items": [],
        }),
        "rates_dxy_transmission": cross,
        "liquidity_context": {
            **normalized_context["liquidity_context"],
            # This is visibility of a *single* BTC spot L2 snapshot, not a
            # complete BTC liquidity, liquidation or institutional map.
            "btc_visible_spot_orderbook_evidence":(
                btc.get("quality_admission",{}).get("visible_spot_orderbook_evidence")
                if btc_source_quality is not None else None
            ),
        },
        "institutional_context": {
            **normalized_context["institutional_context"],
            "btc_derivatives_participant_proxy_evidence":(
                btc.get("quality_admission",{}).get("participant_positioning_proxy_evidence")
                if btc_source_quality is not None else None
            ),
        },
        "btc_technical_geometry": {
            "status": section_status["btc_technical_geometry"],
            "source": "SOP_ANALYSIS_DATA_PACKET_V2",
            # Previous SOP technical fields may include *forming* candles.
            # Closed-bar geometry is independently sourced/validated and
            # MUST NOT be silently promoted to an entry/BOS/CHoCH signal.
            "technical": btc.get("technical"),
            "closed_bar_evidence": (
                btc.get("quality_admission",{}).get("closed_bar_evidence")
                if btc_source_quality is not None else None
            ),
            "causal_swing_evidence":(
                btc.get("quality_admission",{}).get("causal_swing_evidence")
                if btc_source_quality is not None else None
            ),
        },
        "btc_spot_futures_flow": {
            "status": section_status["btc_spot_futures_flow"],
            "closed_15m_flow_evidence":(
                btc.get("quality_admission",{}).get("closed_15m_flow_evidence")
                if btc_source_quality is not None else None
            ),
            "source": "SOP_ANALYSIS_DATA_PACKET_V2",
            "spot": btc.get("spot"),
            "futures": btc.get("futures"),
        },
        "pre_pricing_state": normalized_context["pre_pricing_state"],
        "event_clusters": normalized_event_clusters,
        "weekend_blocking_gate": weekend_gate,
        "reasoning_outputs": reasoning_placeholders,
        "source_manifest": manifest,
        "source_errors": source_errors,
        "completeness": {
            "section_status": section_status,
            "required_family_count": len(REQUIRED_FAMILIES),
            "complete_count": sum(1 for x in section_status.values() if x == "COMPLETE"),
            "partial_count": sum(1 for x in section_status.values() if x == "PARTIAL"),
            "unavailable_count": sum(1 for x in section_status.values() if x == "UNAVAILABLE"),
            "required_gap_reasons": required_gap_reasons,
            "stale_families": stale_families,
            "gate_status": gate_status,
            "missing_evidence_hidden": False,
        },
        "source_policy": {
            "official_actual_authority": sorted(OFFICIAL_SOURCE_TYPES),
            "calendar_consensus_sources": sorted(CALENDAR_SOURCE_TYPES),
            "btc_collection": "REUSE_SOP_ANALYSIS_DATA_PACKET_V2",
            "duplicate_binance_full_market_collector": False,
            "cross_market_provenance_required": True,
            "source_specific_freshness": True,
            "missing_data_rule": "EXPLICIT_NEVER_INFER",
        },
        "authority": {
            "read_only": True,
            "data_only": True,
            "reasoning_authority": "NONE",
            "decision_authority": DECISION_AUTHORITY,
            "ready_effect": READY_EFFECT,
            "execution_effect": EXECUTION_EFFECT,
            "changes_bs_decision": False,
            "changes_canonical_ready": False,
            "changes_signal_lifecycle": False,
            "changes_paper_execution": False,
            "changes_be": False,
            "changes_live_order": False,
        },
    }
    if errors:
        raise MacroWeeklySourceValidationError(errors)
    packet["content_hash"] = content_hash(packet)
    validate_weekly_source_packet(packet, require_content_hash=True)
    return packet


def validate_weekly_source_packet(
    payload: Mapping[str, Any],
    *,
    require_content_hash: bool = False,
) -> dict[str, Any]:
    if not isinstance(payload, Mapping):
        raise MacroWeeklySourceValidationError(("packet:MAPPING_REQUIRED",))
    data = dict(payload)
    errors: list[str] = []
    if data.get("schema") != MODEL:
        errors.append(f"schema:MUST_EQUAL_{MODEL}")
    if data.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version:MUST_EQUAL_{SCHEMA_VERSION}")
    if data.get("packet_version") != PACKET_VERSION:
        errors.append(f"packet_version:MUST_EQUAL_{PACKET_VERSION}")
    if data.get("packet_class") != PACKET_CLASS:
        errors.append(f"packet_class:MUST_EQUAL_{PACKET_CLASS}")
    if data.get("sop_version") != SOP_VERSION:
        errors.append(f"sop_version:MUST_EQUAL_{SOP_VERSION}")
    _parse_week(data.get("week_id"), errors)
    cutoff = _parse_ts(data.get("source_cutoff"), "source_cutoff", errors)
    generated = _parse_ts(data.get("generated_at"), "generated_at", errors)
    if cutoff and generated and abs((cutoff-generated).total_seconds()) > 1:
        errors.append("source_cutoff:GENERATED_AT_MISMATCH")
    if not isinstance(data.get("source_manifest"), list):
        errors.append("source_manifest:LIST_REQUIRED")
    complete = data.get("completeness")
    if not isinstance(complete, Mapping):
        errors.append("completeness:MAPPING_REQUIRED")
    else:
        if complete.get("gate_status") not in GATE_STATUSES:
            errors.append("completeness.gate_status:INVALID")
        if complete.get("missing_evidence_hidden") is not False:
            errors.append("completeness.missing_evidence_hidden:MUST_BE_FALSE")
        if complete.get("gate_status") == "READY_FOR_REASONING":
            sections = complete.get("section_status")
            if not isinstance(sections, Mapping):
                errors.append("completeness.section_status:MAPPING_REQUIRED_FOR_READY")
            else:
                for name in REASONING_CORE_SOURCE_FAMILIES:
                    if sections.get(name) != "COMPLETE":
                        errors.append(
                            f"completeness.gate_status:READY_WITH_INCOMPLETE_{name.upper()}"
                        )

    weekend_gate = data.get("weekend_blocking_gate")
    if not isinstance(weekend_gate, Mapping):
        errors.append("weekend_blocking_gate:MAPPING_REQUIRED")
    else:
        inventory_verified = weekend_gate.get("inventory_verified")
        inventory_status = weekend_gate.get("inventory_status")
        if inventory_verified not in {True, False}:
            errors.append("weekend_blocking_gate.inventory_verified:BOOLEAN_REQUIRED")
        if inventory_status not in {"VERIFIED", "UNVERIFIED"}:
            errors.append("weekend_blocking_gate.inventory_status:INVALID")
        if inventory_verified is True and inventory_status != "VERIFIED":
            errors.append("weekend_blocking_gate.inventory_status:VERIFIED_REQUIRED")
        if inventory_verified is False and inventory_status != "UNVERIFIED":
            errors.append("weekend_blocking_gate.inventory_status:UNVERIFIED_REQUIRED")
        if (
            inventory_verified is not True
            and isinstance(complete, Mapping)
            and complete.get("gate_status") == "READY_FOR_REASONING"
        ):
            errors.append("weekend_blocking_gate:UNVERIFIED_CANNOT_BE_READY")
    authority = data.get("authority")
    if not isinstance(authority, Mapping):
        errors.append("authority:MAPPING_REQUIRED")
    else:
        if authority.get("reasoning_authority") != "NONE":
            errors.append("authority.reasoning_authority:MUST_BE_NONE")
        for key, expected in (
            ("decision_authority", DECISION_AUTHORITY),
            ("ready_effect", READY_EFFECT),
            ("execution_effect", EXECUTION_EFFECT),
        ):
            if str(authority.get(key) or "").upper() != expected:
                errors.append(f"authority.{key}:MUST_BE_{expected}")
        for key in (
            "changes_bs_decision",
            "changes_canonical_ready",
            "changes_signal_lifecycle",
            "changes_paper_execution",
            "changes_be",
            "changes_live_order",
        ):
            if authority.get(key) is not False:
                errors.append(f"authority.{key}:MUST_BE_FALSE")
    reasoning = data.get("reasoning_outputs")
    if not isinstance(reasoning, Mapping):
        errors.append("reasoning_outputs:MAPPING_REQUIRED")
    else:
        for key in REASONING_ONLY_OUTPUTS:
            row = reasoning.get(key)
            if not isinstance(row, Mapping) or row.get("status") != "REQUIRES_REASONING":
                errors.append(f"reasoning_outputs.{key}:MUST_REMAIN_REQUIRES_REASONING")
            elif row.get("value") is not None:
                errors.append(f"reasoning_outputs.{key}.value:MUST_BE_NULL")
    expected_hash = content_hash(data)
    supplied = data.get("content_hash")
    if require_content_hash and not supplied:
        errors.append("content_hash:REQUIRED")
    if supplied not in (None, "") and supplied != expected_hash:
        errors.append("content_hash:MISMATCH")
    if errors:
        raise MacroWeeklySourceValidationError(errors)
    return data


def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(dict(payload), indent=2, sort_keys=True, ensure_ascii=False, default=str)+"\n", encoding="utf-8")
    os.replace(tmp, path)


def _immutable_json(path: Path, payload: Mapping[str, Any]) -> bool:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = _canonical(payload) + "\n"
    try:
        fd = os.open(path, os.O_WRONLY|os.O_CREAT|os.O_EXCL, 0o644)
    except FileExistsError:
        try:
            current = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            raise MacroWeeklySourcePublishError(f"IMMUTABLE_EXISTING_INVALID:{path}") from exc
        if _canonical(current) != _canonical(dict(payload)):
            raise MacroWeeklySourcePublishError(f"IMMUTABLE_COLLISION:{path}")
        return False
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(raw)
        handle.flush()
        os.fsync(handle.fileno())
    return True


def publish_weekly_source_packet(
    packet: Mapping[str, Any],
    *,
    state_root: Path | str,
) -> dict[str, Any]:
    data = validate_weekly_source_packet(packet, require_content_hash=True)
    root = Path(state_root)
    if root.name == "spot_v4_macro_context_v1":
        raise MacroWeeklySourcePublishError("LEGACY_MACRO_NAMESPACE_FORBIDDEN")
    packet_id = str(data["packet_id"])
    target = root / "automation" / "source_packets" / f"{packet_id}.json"
    created = _immutable_json(target, data)
    latest = root / "automation" / "latest_weekly_source_packet.json"
    _atomic_json(latest, {
        "schema": "SPOT_V4_MACRO_WEEKLY_SOURCE_PACKET_POINTER_V1",
        "schema_version": "1.0.0",
        "packet_id": packet_id,
        "week_id": data["week_id"],
        "content_hash": data["content_hash"],
        "packet_path": str(target),
        "gate_status": data["completeness"]["gate_status"],
        "updated_at": data["generated_at"],
        "decision_authority": DECISION_AUTHORITY,
        "ready_effect": READY_EFFECT,
        "execution_effect": EXECUTION_EFFECT,
    })
    return {
        "status": "WEEKLY_SOURCE_PACKET_PUBLISHED",
        "packet_id": packet_id,
        "week_id": data["week_id"],
        "content_hash": data["content_hash"],
        "packet_path": str(target),
        "latest_pointer_path": str(latest),
        "idempotent": not created,
        "gate_status": data["completeness"]["gate_status"],
        "decision_authority": DECISION_AUTHORITY,
        "ready_effect": READY_EFFECT,
        "execution_effect": EXECUTION_EFFECT,
    }


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "PACKET_VERSION",
    "PACKET_CLASS",
    "SOP_VERSION",
    "SOURCE_STATUSES",
    "FRESHNESS_STATES",
    "GATE_STATUSES",
    "FreshnessPolicy",
    "MacroWeeklySourceValidationError",
    "MacroWeeklySourcePublishError",
    "build_weekly_source_packet",
    "validate_weekly_source_packet",
    "publish_weekly_source_packet",
    "weekend_blocking_gate",
    "content_hash",
]

# Source-only no-key provider forecast evidence. This is deliberately NOT a
# survey-consensus source, nor a weekly-calendar schedule approval gate.
def _free_forecast_metric(title: str) -> tuple[str, str] | None:
    name = re.sub(r"\s+", " ", title.lower().strip())
    # Non-seasonally adjusted CPI levels/variants must not be fused into the
    # seasonally-adjusted m/m headline metric.
    if "n.s.a" in name or "non-seasonally" in name or re.search(r"\bnsa\b", name):
        return None
    core = bool("core" in name or "ex food & energy" in name)
    mom = bool(re.search(r"\b(?:m/m|mom)\b", name))
    yoy = bool(re.search(r"\b(?:y/y|yoy)\b", name))
    if "initial jobless claims" in name:
        return "INITIAL_JOBLESS_CLAIMS", "THOUSANDS"
    if "consumer price index" in name or re.search(r"\bcpi\b", name):
        if mom: return ("CORE_CPI_MOM" if core else "CPI_MOM"), "PERCENT"
        if yoy: return ("CORE_CPI_YOY" if core else "CPI_YOY"), "PERCENT"
    if "producer price index" in name or re.search(r"\bppi\b", name):
        if mom: return ("CORE_PPI_MOM" if core else "PPI_MOM"), "PERCENT"
        if yoy: return ("CORE_PPI_YOY" if core else "PPI_YOY"), "PERCENT"
    return None


def _free_forecast_value(raw: Any, unit: str) -> str | None:
    # Normalize only explicitly known units. "195K" -> 195 THOUSANDS,
    # "0.3%" -> 0.3 PERCENT. No heterogeneous unit blending.
    from decimal import Decimal, InvalidOperation
    if isinstance(raw, bool) or raw in (None, ""):
        return None
    val = str(raw).strip().replace(",", "")
    if unit == "PERCENT":
        if val.endswith("%"): val = val[:-1].strip()
        elif any(c.isalpha() for c in val): return None
    elif unit == "THOUSANDS":
        if val.upper().endswith("K"): val = val[:-1].strip()
        elif val.endswith("%") or any(c.isalpha() for c in val): return None
    try:
        d = Decimal(val)
    except InvalidOperation:
        return None
    if not d.is_finite() or abs(d) > 1000000:
        return None
    return format(d.normalize(), "f")


def _free_calendar_source_match(
    metric: str, release: datetime, calendar_events: Sequence[Mapping[str, Any]],
) -> str:
    family = metric.split("_")[0]
    if metric == "INITIAL_JOBLESS_CLAIMS": family = "CLAIMS"
    trusted = {
        "CPI": ("bls.gov",),
        "PPI": ("bls.gov",),
        "CORE": ("bls.gov",),
        "CLAIMS": ("dol.gov", "doleta.gov"),
    }
    expected = ("CPI" if "CPI" in metric else
                "PPI" if "PPI" in metric else "CLAIMS")
    found = False
    for row in calendar_events:
        label = str(row.get("event_name") or "").lower()
        matched = (
            ("consumer price" in label or re.search(r"\bcpi\b", label)) if expected == "CPI" else
            ("producer price" in label or re.search(r"\bppi\b", label)) if expected == "PPI" else
            "jobless claims" in label
        )
        if not matched or row.get("verification_status") != "VERIFIED":
            continue
        from urllib.parse import urlparse
        link = urlparse(str(row.get("source_schedule") or ""))
        hostname = (link.hostname or "").lower()
        if link.scheme != "https" or not any(
            hostname == domain or hostname.endswith("." + domain)
            for domain in trusted[expected]
        ):
            continue
        found = True
        err: list[str] = []
        when = _parse_ts(row.get("scheduled_at_utc"), "official_calendar", err)
        if when == release:
            return "OFFICIAL_SCHEDULE_MATCHED"
    return "OFFICIAL_SCHEDULE_MISMATCH" if found else "OFFICIAL_SCHEDULE_UNVERIFIED"


def build_free_forecast_evidence(
    *,
    week_id: str,
    cutoff_at: datetime,
    provider_snapshots: Mapping[str, Mapping[str, Any]],
    official_calendar_events: Sequence[Mapping[str, Any]] | None = None,
) -> dict[str, Any]:
    """Admit two public calendar snapshots as M9B PARTIAL forecast proxies.

    Caller is responsible for reading sources and providing locally captured,
    immutable bytes hashes. Fail closed for future snapshots / timestamps.
    Never use an aggregator event as official event approval or survey consensus.
    """
    errors: list[str] = []
    week = _parse_week(week_id, errors)
    if cutoff_at.utcoffset() is None:
        errors.append("free_forecast.cutoff:TIMEZONE_REQUIRED")
    if week is None or errors:
        raise MacroWeeklySourceValidationError(errors)
    cutoff = cutoff_at.astimezone(UTC)
    from base64 import b64decode
    from binascii import Error as Base64DecodeError
    from hashlib import sha256
    from decimal import Decimal
    expected = {
        "BIQUOTE": "https://biquote.io/api/calendar",
        "SHOWMYTRADES": "https://showmytrades.com/api/public/calendar/v1",
    }
    rows_by_identity: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    sources: list[dict[str, Any]] = []
    for provider, source_url in expected.items():
        raw = provider_snapshots.get(provider)
        if not isinstance(raw, Mapping) or raw.get("status") == "WAIT_SOURCE":
            sources.append({"provider": provider, "status": "WAIT_SOURCE",
                            "error_type": raw.get("error_type") if isinstance(raw, Mapping) else None})
            continue
        url = str(raw.get("source_url") or "")
        if url != source_url:
            raise MacroWeeklySourceValidationError((f"free_forecast.{provider}:ORIGIN_INVALID",))
        digest = str(raw.get("sha256") or "")
        if not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise MacroWeeklySourceValidationError((f"free_forecast.{provider}:HASH_INVALID",))
        # P0-4: verify original HTTP bytes on EVERY preview, even when the
        # immutable source archive CLI option was not supplied.
        try:
            original = b64decode(str(raw.get("raw_bytes_b64") or ""), validate=True)
        except (ValueError, TypeError, Base64DecodeError) as exc:
            raise MacroWeeklySourceValidationError(
                (f"free_forecast.{provider}:ORIGINAL_BYTES_INVALID",)
            ) from exc
        if (not 10 <= len(original) <= 700_000
                or sha256(original).hexdigest() != digest):
            raise MacroWeeklySourceValidationError(
                (f"free_forecast.{provider}:ORIGINAL_SHA_MISMATCH",)
            )
        try:
            parsed_payload = json.loads(original)
        except (UnicodeError, ValueError, TypeError) as exc:
            raise MacroWeeklySourceValidationError(
                (f"free_forecast.{provider}:ORIGINAL_JSON_INVALID",)
            ) from exc
        if parsed_payload != raw.get("payload"):
            raise MacroWeeklySourceValidationError(
                (f"free_forecast.{provider}:ORIGINAL_PAYLOAD_MISMATCH",)
            )
        stamp = _parse_ts(raw.get("captured_at"), f"free_forecast.{provider}.captured_at", errors)
        if stamp is None or stamp > cutoff + timedelta(seconds=1):
            raise MacroWeeklySourceValidationError((f"free_forecast.{provider}:FUTURE_OR_MISSING_CAPTURE",))
        payload = raw.get("payload")
        if provider == "BIQUOTE":
            entries = payload if isinstance(payload, list) else None
            generated = None
        else:
            entries = payload.get("events") if isinstance(payload, Mapping) else None
            generated = payload.get("generated_at") if isinstance(payload, Mapping) else None
        if not isinstance(entries, list) or len(entries) > 1000:
            sources.append({"provider": provider, "status": "WAIT_SCHEMA", "sha256": digest,
                            "captured_at": _iso(stamp), "source_url": url})
            continue
        if generated:
            generated_dt = _parse_ts(generated, "free_forecast.generated_at", errors)
            if (generated_dt is None or generated_dt > cutoff
                    or generated_dt > stamp):
                raise MacroWeeklySourceValidationError((f"free_forecast.{provider}:FUTURE_PROVIDER_TIMESTAMP",))
        sources.append({"provider":provider, "status":"SOURCE_SNAPSHOT_CAPTURED",
                        "sha256":digest, "captured_at":_iso(stamp),
                        "source_generated_at":generated, "source_url":url,
                        "source_class":"AGGREGATED_FORECAST_PROXY_NO_SURVEY_ATTESTATION",
                        "original_bytes_sha256_verified":True,
                        "independent_survey_group_verified":False,
                        "survey_as_of":None,
                        "event_rows":len(entries)})
        seen_in_provider: set[tuple[str, str, str]] = set()
        duplicate_ids: set[tuple[str, str, str]] = set()
        for ev in entries:
            if not isinstance(ev, Mapping):
                continue
            if provider == "BIQUOTE":
                if str(ev.get("countryCode") or "").upper() != "US":continue
                title = ev.get("name")
            else:
                if str(ev.get("currency") or "").upper() != "USD":continue
                title = ev.get("title")
            identity = _free_forecast_metric(str(title or ""))
            if identity is None:
                continue
            metric, unit = identity
            stamp_errors: list[str] = []
            release = _parse_ts(ev.get("time"), "free_forecast.event.time", stamp_errors)
            if release is None or release <= cutoff:
                continue
            if not week[0] <= release.astimezone(WIB).date() <= week[1]:
                continue
            raw_period = str(ev.get("period") or "")
            # Period reconciliation is mandatory for monthly inflation; do
            # not silently compare distinct periods or missing period fields.
            period = raw_period[:7] if re.fullmatch(r"20\d{2}-\d{2}(?:-\d{2}.*)?", raw_period) else ""
            key = metric, _iso(release), period
            if key in seen_in_provider:
                duplicate_ids.add(key)
            seen_in_provider.add(key)
            observation = {
                "provider": provider, "metric": metric, "unit": unit,
                "period": period, "scheduled_at_utc": _iso(release),
                "raw_forecast": ev.get("forecast"),
                "normalized_forecast": _free_forecast_value(ev.get("forecast"), unit),
                "source_sha256": digest, "captured_at": _iso(stamp),
                "source_url": url, "survey_consensus_verified": False,
            }
            rows_by_identity.setdefault(key, []).append(observation)
        for key in duplicate_ids:
            for item in rows_by_identity[key]:
                if item["provider"] == provider:
                    item["normalized_forecast"] = None
                    item["duplicate_provider_event"] = True
    if errors:
        raise MacroWeeklySourceValidationError(errors)
    items=[]; conflicts=[]
    for (metric, release_iso, period), observations in sorted(rows_by_identity.items()):
        schedule = _free_calendar_source_match(
            metric, datetime.fromisoformat(release_iso.replace("Z", "+00:00")),
            official_calendar_events or [],
        )
        values = sorted({v["normalized_forecast"] for v in observations
                         if v["normalized_forecast"] is not None},
                        key=lambda x: Decimal(x))
        conflict = len(values) > 1
        if conflict:
            conflicts.append({"metric":metric,"scheduled_at_utc":release_iso,
                              "period":period,"values":values})
        status = ("SOURCE_PERIOD_UNVERIFIED" if not period else
                  "DUPLICATE_PROVIDER_EVENT" if any(v.get("duplicate_provider_event") for v in observations) else
                  "FORECAST_CONFLICT" if conflict else
                  "FORECAST_PROXY_SINGLE_OR_SHARED_UPSTREAM" if values else "FORECAST_UNAVAILABLE")
        items.append({
            "metric":metric,"scheduled_at_utc":release_iso,"period":period,
            "unit":observations[0]["unit"],
            "status":status,"official_schedule_status":schedule,
            "observations":observations,
            "survey_consensus":None,"survey_consensus_verified":False,
            "forecast_for_canonical_baseline":None,
        })
    return {
        "schema":"SPOT_V4_M9B_FREE_CALENDAR_FORECAST_PREVIEW_V1",
        "status":"PARTIAL" if any(
            src.get("status") == "SOURCE_SNAPSHOT_CAPTURED" for src in sources
        ) else "REQUIRES_EXTERNAL_VERIFICATION",
        "week_id":week_id,"source_cutoff":_iso(cutoff),
        "source_class":"EXTERNAL_FORECAST_PROXY_NOT_VERIFIED_SURVEY_CONSENSUS",
        "providers":sources,"items":items,"conflicts":conflicts,
        "consensus_verified":False,
        "m9b_calendar_promotion":False,"m1_baseline_mutation":False,
        "decision_authority":"NONE","ready_effect":"NONE","execution_effect":"NONE",
    }
