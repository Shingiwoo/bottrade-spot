from __future__ import annotations

from datetime import UTC, datetime
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import json
import sys

import pytest

from screener_v33.spot_v4.macro_m9b_official_calendar_reconciliation_v1 import (
    reconcile_official_week_discovery, SCHEMA,
)
from screener_v33.spot_v4.macro_m9b_bea_week_discovery_v1 import audit_bea_week
from screener_v33.spot_v4.macro_m9b_census_fed_week_audit_v1 import audit_census_fed_week

WEEK = "2026-10-05/2026-10-11"
NOW = datetime(2026, 10, 8, 11, 20, tzinfo=UTC)
REPO = Path(__file__).resolve().parents[1]


def _load(module_name: str, path: str):
    spec = spec_from_file_location(module_name, REPO / path)
    module = module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def audits():
    bea = _load("m9b_recon_bea_fixture", "tests/test_spot_v4_macro_m9b_bea_week_discovery_v1.py")
    census = _load("m9b_recon_census_fixture", "tests/test_spot_v4_macro_m9b_census_fed_week_audit_v1.py")
    overlay = [
        {"event_name": "DOL Initial Jobless Claims", "scheduled_at_utc": "2026-10-08T12:30:00+00:00"},
        {"event_name": "UMich sentiment", "scheduled_at_utc": "2026-10-09T14:00:00+00:00"},
    ]
    a = audit_bea_week(week_id=WEEK, as_of=NOW, overlay_events=overlay,
                       fetcher=lambda: bea.html())
    b = audit_census_fed_week(week_id=WEEK, as_of=NOW, overlay_events=overlay,
                              census_fetcher=census.census, fed_fetcher=census.fed)
    return a, b


def test_two_trade_source_rows_collapse_only_same_trade_release():
    a, b = audits()
    d = reconcile_official_week_discovery(week_id=WEEK, bea_audit=a, census_fed_audit=b)
    assert d["schema"] == SCHEMA
    assert d["status"] == "OFFICIAL_SUBSET_RECONCILED"
    assert d["raw_unmatched_official_rows"] == 4
    assert d["distinct_unmatched_candidate_count"] == 3
    assert d["confirmed_cross_provider_duplicate_count"] == 1
    trade = [x for x in d["candidate_events"] if x["family"] == "US_TRADE_GOODS_SERVICES"]
    assert len(trade) == 1
    assert trade[0]["source_count"] == 2
    assert {x["provider"] for x in trade[0]["sources"]} == {"bea", "census"}
    assert trade[0]["reference_period_or_meeting"] == "august 2026"
    assert trade[0]["scheduled_at_utc"] == "2026-10-06T12:30:00+00:00"
    fed = [x for x in d["candidate_events"] if x["family"] == "FOMC_MINUTES"][0]
    assert fed["scheduled_at_utc"] is None
    assert fed["time_precision"] == "DATE_ONLY_UNVERIFIED"
    assert fed["release_date_us_eastern"] == "2026-10-07"
    assert all(e["approval_status"] == "DISCOVERED_NOT_M9E_APPROVED" for e in d["candidate_events"])
    assert d["calendar_inventory_verified"] is False
    assert d["weekend_inventory_verified"] is False
    assert d["m9b_weekly_calendar_promotion"] is False
    assert d["m9f_reaction_eligible"] is False
    assert d["decision_authority"] == "NONE"


def test_matching_release_time_but_different_period_must_not_merge():
    a, b = audits()
    b["providers"]["census"]["unmatched_events"][0]["period_covered"] = "July 2026"
    out = reconcile_official_week_discovery(week_id=WEEK, bea_audit=a, census_fed_audit=b)
    assert out["raw_unmatched_official_rows"] == 4
    assert out["distinct_unmatched_candidate_count"] == 4
    assert out["confirmed_cross_provider_duplicate_count"] == 0


def test_matching_report_but_different_timestamps_must_not_merge():
    a, b = audits()
    b["providers"]["census"]["unmatched_events"][0]["scheduled_at_utc"] = "2026-10-06T13:30:00+00:00"
    out = reconcile_official_week_discovery(week_id=WEEK, bea_audit=a, census_fed_audit=b)
    assert out["distinct_unmatched_candidate_count"] == 4
    assert out["confirmed_cross_provider_duplicate_count"] == 0


def test_different_economic_indicators_same_instant_not_merged():
    a, b = audits()
    b["providers"]["census"]["unmatched_events"][0]["event_name"] = "Retail Trade Report"
    out = reconcile_official_week_discovery(week_id=WEEK, bea_audit=a, census_fed_audit=b)
    assert out["distinct_unmatched_candidate_count"] == 4
    assert out["confirmed_cross_provider_duplicate_count"] == 0


def test_missing_or_blocked_sources_stay_explicitly_partial():
    a, b = audits()
    b["providers"]["census"]["status"] = "WAIT_OFFICIAL_SOURCE"
    missing = reconcile_official_week_discovery(week_id=WEEK, bea_audit=a, census_fed_audit=b)
    assert missing["status"] == "PARTIAL_SOURCE_RECONCILIATION"
    assert "CENSUS_SOURCE_UNAVAILABLE" in missing["unresolved_source_reasons"]
    assert missing["calendar_inventory_verified"] is False
    alone = reconcile_official_week_discovery(week_id=WEEK, bea_audit=a, census_fed_audit=None)
    assert "CENSUS_NOT_PROBED" in alone["unresolved_source_reasons"]
    assert "FED_NOT_PROBED" in alone["unresolved_source_reasons"]


def test_bad_timestamp_never_assumed_valid_source():
    a, b = audits()
    a["unmatched_bea_events"][0]["scheduled_at_utc"] = "not-a-time"
    result = reconcile_official_week_discovery(week_id=WEEK, bea_audit=a, census_fed_audit=b)
    assert "BEA_EXACT_RELEASE_CLOCK_MISSING" in result["unresolved_source_reasons"]
    assert result["status"] == "PARTIAL_SOURCE_RECONCILIATION"


def test_cli_official_subset_reconciliation_cannot_write_or_promote(tmp_path, monkeypatch, capsys):
    fixture = _load("m9b_recon_overlay_fixture", "tests/test_spot_v4_macro_m9b_calendar_overlay_bridge_v1.py")
    root, base, _, _ = fixture.root_fixture(tmp_path)
    app = fixture._cli()
    a, b = audits()
    monkeypatch.setattr(app, "audit_bea_week", lambda **kwargs: a)
    monkeypatch.setattr(app, "audit_census_fed_week", lambda **kwargs: b)
    before = {str(p): p.stat().st_mtime_ns for p in root.rglob("*") if p.is_file()}
    monkeypatch.setattr(sys, "argv", ["m9b", "--week-id", base["week_id"],
                                    "--calendar-overlay-root", str(root),
                                    "--generated-at", "2026-10-09T13:30:00+00:00",
                                    "--bea-live-calendar-probe",
                                    "--census-fed-live-calendar-probe"])
    assert app.main() == 0
    data = json.loads(capsys.readouterr().out)
    assert data["official_calendar_raw_unmatched_rows"] == 4
    assert data["official_calendar_distinct_unmatched_candidates"] == 3
    assert data["official_calendar_confirmed_cross_provider_duplicates"] == 1
    assert data["calendar_inventory_verified"] is False
    assert data["m9b_gate_status"] == "WAIT_SOURCE"
    assert data["weekly_source_packet_published"] is False
    assert data["canonical_macro_pointer_mutation"] is False
    assert before == {str(p): p.stat().st_mtime_ns for p in root.rglob("*") if p.is_file()}
    assert data["official_calendar_weekend_inventory_verified"] is False



def test_wrong_week_source_must_never_be_reconciled():
    a, b = audits()
    a["week_id"] = "2026-10-12/2026-10-18"
    out = reconcile_official_week_discovery(week_id=WEEK, bea_audit=a, census_fed_audit=b)
    assert "BEA_WRONG_TARGET_WEEK" in out["unresolved_source_reasons"]
    assert out["confirmed_cross_provider_duplicate_count"] == 0
    assert out["status"] == "PARTIAL_SOURCE_RECONCILIATION"


def test_naive_timestamp_not_treated_as_utc():
    a, b = audits()
    a["unmatched_bea_events"][0]["scheduled_at_utc"] = "2026-10-06T12:30:00"
    out = reconcile_official_week_discovery(week_id=WEEK, bea_audit=a, census_fed_audit=b)
    assert "BEA_EXACT_RELEASE_CLOCK_MISSING" in out["unresolved_source_reasons"]
    assert out["confirmed_cross_provider_duplicate_count"] == 0


def test_successful_subset_still_exposes_missing_official_families():
    a, b = audits()
    out = reconcile_official_week_discovery(week_id=WEEK, bea_audit=a, census_fed_audit=b)
    assert out["official_calendar_scope"] == "BEA_CENSUS_FOMC_MINUTES_SUBSET_ONLY"
    assert "BLS_RELEASE_CALENDAR" in out["unverified_us_calendar_families"]
    assert "TREASURY_AUCTIONS" in out["unverified_us_calendar_families"]
    assert out["weekend_inventory_verified"] is False