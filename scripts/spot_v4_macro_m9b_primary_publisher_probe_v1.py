#!/usr/bin/env python3
"""R0 source-only BS macro weekly calendar discovery, reusing original WA primary
DoL/UM parser plus original BS BEA/Census/Fed subset audits.

This is NOT the canonical complete M9B calendar. No consensus/actual, writes,
M1/M2 publish, scheduling, READY/PAPER/BE/LIVE or paid data providers.
"""
from __future__ import annotations

import argparse
from datetime import UTC, datetime
import json
from zoneinfo import ZoneInfo

WIB = ZoneInfo("Asia/Jakarta")

from screener_v33.spot_v4.macro_m9b_primary_publisher_schedule_v1 import audit_primary_week, audit_bls_week
from screener_v33.spot_v4.macro_m9b_bea_week_discovery_v1 import audit_bea_week
from screener_v33.spot_v4.macro_m9b_census_fed_week_audit_v1 import audit_census_fed_week
from screener_v33.spot_v4.macro_m9b_official_calendar_reconciliation_v1 import (
    reconcile_official_week_discovery,
)

SCHEMA = "SPOT_V4_M9B_PRIMARY_AND_OFFICIAL_SOURCE_DISCOVERY_R0"
AUTH = {"decision_authority": "NONE", "ready_effect": "NONE", "execution_effect": "NONE"}


def discover(*, week_id: str, at: datetime, live: bool = False) -> dict:
    if at.utcoffset() is None:
        raise ValueError("UTC_SOURCE_CUTOFF_REQUIRED")
    result = {
        "schema": SCHEMA,
        "week_id": week_id,
        "observed_at_utc": at.astimezone(UTC).isoformat().replace("+00:00", "Z"),
        "status": "NETWORK_DISABLED",
        "primary_status": "NETWORK_DISABLED",
        "bls_status": "NETWORK_DISABLED",
        "original_official_status": "NETWORK_DISABLED",
        "events": [],
        "source_hashes": {},
        "full_us_calendar_verified": False,
        "m9b_weekly_calendar_promotion": False,
        "m9e_official_actual_published": False,
        "m1_baseline_published": False,
        "consensus_verified": False,
        "source_promotion": "NOT_APPROVED",
        "network_call_count": 0,
        **AUTH,
    }
    if not live:
        return result
    primary = audit_primary_week(week_id=week_id)
    bls = audit_bls_week(week_id=week_id)
    bea = audit_bea_week(week_id=week_id, as_of=at, overlay_events=[])
    cf = audit_census_fed_week(week_id=week_id, as_of=at, overlay_events=[])
    matched = reconcile_official_week_discovery(
        week_id=week_id, bea_audit=bea, census_fed_audit=cf,
    )
    events = []
    for event in primary.get("candidate_events", []):
        if event.get("approval_status") != "PRIMARY_DISCOVERED_NOT_M9E_APPROVED":
            continue
        events.append({k: event.get(k) for k in (
            "event_name", "scheduled_at_utc", "release_time_wib",
            "release_date_us_eastern", "source_url", "source_kind",
            "time_precision", "approval_status", "source_sha256",
        )})
    for event in bls.get("events", []):
        if event.get("approval_status") != "PRIMARY_DISCOVERED_NOT_M9E_APPROVED":
            continue
        events.append({k: event.get(k) for k in (
            "event_name", "scheduled_at_utc", "release_time_wib",
            "release_date_us_eastern", "source_url", "source_kind",
            "time_precision", "approval_status", "source_sha256",
        )})
    for event in matched.get("candidate_events", []):
        if event.get("approval_status") != "DISCOVERED_NOT_M9E_APPROVED":
            continue
        sources = event.get("sources") or []
        release_time_wib = None
        # A verified exact UTC instant can be converted to WIB. DATE_ONLY
        # metadata must not be assigned a fabricated clock time.
        if event.get("time_precision") == "EXACT_RELEASE_TIME":
            original_stamp = event.get("scheduled_at_utc")
            try:
                stamp = datetime.fromisoformat(str(original_stamp).replace("Z", "+00:00"))
            except (TypeError, ValueError):
                stamp = None
            if stamp is not None and stamp.utcoffset() is not None:
                release_time_wib = stamp.astimezone(WIB).isoformat()
        events.append({
            "event_name": sources[0].get("event_name") if sources else None,
            "scheduled_at_utc": event.get("scheduled_at_utc"),
            "release_time_wib": release_time_wib,
            "release_date_us_eastern": event.get("release_date_us_eastern"),
            "source_url": sources[0].get("source_schedule") if sources else None,
            "source_kind": "ORIGINAL_BS_OFFICIAL_DISCOVERY_SUBSET",
            "time_precision": event.get("time_precision"),
            "approval_status": "DISCOVERED_NOT_M9E_APPROVED",
            "source_sha256": None,
        })
    sources = {
        "bls": bls.get("source_sha256"),
        "bea": bea.get("source_sha256"),
        "census": (cf.get("providers") or {}).get("census", {}).get("source_sha256"),
        "fed": (cf.get("providers") or {}).get("fed", {}).get("source_sha256"),
        "dol": (primary.get("publishers") or {}).get("dol", {}).get("source_sha256"),
        "michigan": (primary.get("publishers") or {}).get("michigan", {}).get("source_sha256"),
    }
    return {
        **result,
        "status": "SOURCE_DISCOVERY_SUBSET_ONLY"
        if primary.get("status") == "PRIMARY_PUBLISHER_DISCOVERY_SUBSET"
        and matched.get("status") == "OFFICIAL_SUBSET_RECONCILED"
        and bls.get("status") == "BLS_OFFICIAL_ICS_SUBSET"
        else "WAIT_OFFICIAL_SOURCE_SUBSET",
        "primary_status": primary.get("status"),
        "bls_status": bls.get("status"),
        "original_official_status": matched.get("status"),
        "events": sorted(events, key=lambda item: str(item.get("scheduled_at_utc") or "")),
        "source_hashes": sources,
        "network_call_count": (bea.get("network_call_count") or 0)
        + (cf.get("network_call_count") or 0)
        + (bls.get("network_call_count") if isinstance(bls.get("network_call_count"), int) else 1) + 2,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only official macro event subset cross-check.")
    parser.add_argument("--week-id", required=True)
    parser.add_argument("--live", action="store_true", help="Opt in to official public HTTPS GET requests")
    args = parser.parse_args()
    evidence = discover(week_id=args.week_id, at=datetime.now(UTC), live=args.live)
    print(json.dumps(evidence, sort_keys=True, ensure_ascii=False))
    return 0 if evidence["status"] in {"NETWORK_DISABLED", "SOURCE_DISCOVERY_SUBSET_ONLY"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
