from __future__ import annotations

"""Fail-closed, cross-provider official US calendar discovery reconciliation.

Reconcile ONLY known aliases with matching original release timestamp
and reference period. Separate release date-only from exact time.
Find uncovered events without assigning M9E authority/market impact.
"""
from datetime import datetime
from typing import Any, Mapping
import hashlib
import re

SCHEMA = "SPOT_V4_M9B_OFFICIAL_CALENDAR_RECONCILIATION_V1"
TRADE_PREFIX = "u.s. international trade in goods and services"


def _normal(s: Any) -> str:
    return " ".join(str(s or "").casefold().split())


def _time(value: Any) -> str | None:
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if dt.utcoffset() is None:
            return None
        return dt.astimezone(__import__("datetime").timezone.utc).isoformat()
    except (ValueError, TypeError):
        return None


def _tag(provider: str, e: Mapping[str, Any]) -> tuple[str, str | None, str | None]:
    name = _normal(e.get("event_name"))
    if provider in {"bea", "census"} and name.startswith(TRADE_PREFIX):
        # Only the same trade report *and* identical reference period may
        # merge. Broad "TRADE" categories or same minute alone are unsafe.
        if provider == "bea":
            m = re.fullmatch(
                r"u\.s\. international trade in goods and services,\s*"
                r"([a-z]+ \d{4})", name
            )
            period = m.group(1) if m else None
        else:
            period = _normal(e.get("period_covered"))
        if period and re.fullmatch(r"[a-z]+ \d{4}", period):
            return "US_TRADE_GOODS_SERVICES", period, _time(e.get("scheduled_at_utc"))
    if provider == "fed" and name == "fomc meeting minutes":
        ref = str(e.get("meeting_reference_date") or "")
        day = str(e.get("release_date_us_eastern") or "")
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", ref) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", day):
            return "FOMC_MINUTES", ref, day
    # Deliberately leave all other releases provider-scoped.
    return "PROVIDER_EVENT", str(e.get("discovery_id") or ""), _time(e.get("scheduled_at_utc"))


def reconcile_official_week_discovery(
    *, week_id: str,
    bea_audit: Mapping[str, Any] | None,
    census_fed_audit: Mapping[str, Any] | None,
) -> dict[str, Any]:
    rows = []
    blockers = []
    source_counts = {}
    if bea_audit is not None and bea_audit.get("week_id") not in (None,week_id):
        blockers.append("BEA_WRONG_TARGET_WEEK")
    elif bea_audit is not None:
        status = bea_audit.get("status")
        if status in {"BEA_WEEK_GAPS_DETECTED", "BEA_SUBSET_NO_GAPS"}:
            vals = bea_audit.get("unmatched_bea_events")
            if not isinstance(vals, list):
                blockers.append("BEA_DISCOVERY_ROWS_INVALID")
            else:
                source_counts["bea"] = len(vals)
                rows.extend(("bea", v) for v in vals if isinstance(v, Mapping))
                if len([x for x in vals if isinstance(x, Mapping)]) != len(vals):
                    blockers.append("BEA_DISCOVERY_ROWS_INVALID")
        else:
            blockers.append("BEA_SOURCE_UNAVAILABLE")
    else:
        blockers.append("BEA_NOT_PROBED")

    if census_fed_audit is not None and census_fed_audit.get("week_id") not in (None,week_id):
        blockers.append("CENSUS_FED_WRONG_TARGET_WEEK")
    elif census_fed_audit is not None:
        providers = census_fed_audit.get("providers")
        providers = providers if isinstance(providers, Mapping) else {}
        for provider in ("census", "fed"):
            audit = providers.get(provider)
            if not isinstance(audit, Mapping) or audit.get("status") not in {
                "CENSUS_OFFICIAL_SCHEDULE_SUBSET", "FED_FOMC_MINUTES_DATE_ONLY_SUBSET"
            }:
                blockers.append(provider.upper() + "_SOURCE_UNAVAILABLE")
                continue
            vals = audit.get("unmatched_events")
            if not isinstance(vals, list):
                blockers.append(provider.upper() + "_DISCOVERY_ROWS_INVALID")
                continue
            source_counts[provider] = len(vals)
            rows.extend((provider, v) for v in vals if isinstance(v, Mapping))
            if len([x for x in vals if isinstance(x, Mapping)]) != len(vals):
                blockers.append(provider.upper() + "_DISCOVERY_ROWS_INVALID")
    else:
        blockers.extend(("CENSUS_NOT_PROBED", "FED_NOT_PROBED"))

    groups = {}
    for provider, event in rows:
        when = _time(event.get("scheduled_at_utc"))
        if provider in {"bea", "census"} and when is None:
            blockers.append(provider.upper() + "_EXACT_RELEASE_CLOCK_MISSING")
            continue
        family, ref_period, key_time = _tag(provider, event)
        if not ref_period or not key_time:
            blockers.append(provider.upper() + "_EVENT_PROVENANCE_INCOMPLETE")
            continue
        key = (family, ref_period, key_time)
        group = groups.setdefault(key, [])
        if any(x["provider"] == provider for x in group):
            blockers.append("DUPLICATE_SAME_PROVIDER_EVENT")
            continue
        group.append({
            "provider": provider,
            "event_name": str(event.get("event_name") or ""),
            "discovery_id": str(event.get("discovery_id") or ""),
            "source_schedule": str(event.get("source_schedule") or ""),
            "period_covered": str(event.get("period_covered") or ""),
            "scheduled_at_utc": when,
            "release_time_wib": event.get("release_time_wib"),
            "release_date_us_eastern": event.get("release_date_us_eastern"),
            "precision": event.get("precision", "EXACT_RELEASE_TIME"),
        })

    normalized = []
    for key, items in sorted(groups.items(), key=lambda entry: entry[0]):
        family, period, instant = key
        exact = all(item["scheduled_at_utc"] is not None for item in items)
        normalized.append({
            "candidate_id": "M9B-DISCOVERY-" + hashlib.sha256(
                ("|".join(key)).encode("utf-8")
            ).hexdigest()[:20],
            "family": family,
            "reference_period_or_meeting": period,
            "scheduled_at_utc": instant if exact else None,
            "release_date_us_eastern": instant if not exact else None,
            "time_precision": "EXACT_RELEASE_TIME" if exact else "DATE_ONLY_UNVERIFIED",
            "sources": sorted(items, key=lambda item: item["provider"]),
            "source_count": len(items),
            "multi_source_match": len(items) > 1,
            "approval_status": "DISCOVERED_NOT_M9E_APPROVED",
            "importance": "UNASSESSED",
            "actual": None,
            "consensus": None,
        })
    normalized.sort(key=lambda item: (
        item["scheduled_at_utc"] or item["release_date_us_eastern"] or "",
        item["candidate_id"],
    ))
    return {
        "schema": SCHEMA,
        "week_id": week_id,
        "status": "OFFICIAL_SUBSET_RECONCILED" if not blockers else "PARTIAL_SOURCE_RECONCILIATION",
        "provider_unmatched_counts": source_counts,
        "raw_unmatched_official_rows": sum(source_counts.values()),
        "distinct_unmatched_candidate_count": len(normalized),
        "confirmed_cross_provider_duplicate_count": sum(
            len(group) - 1 for group in groups.values() if len(group) > 1
        ),
        "unresolved_source_reasons": sorted(set(blockers)),
        "unverified_us_calendar_families": [
            "BLS_RELEASE_CALENDAR", "TREASURY_AUCTIONS",
            "FED_SPEAKERS_OTHER_RELEASES", "OTHER_EVENT_SOURCES",
        ],
        "official_calendar_scope": "BEA_CENSUS_FOMC_MINUTES_SUBSET_ONLY",
        "candidate_events": normalized,
        "calendar_inventory_verified": False,
        "weekend_inventory_verified": False,
        "m9b_weekly_calendar_promotion": False,
        "m9f_reaction_eligible": False,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }