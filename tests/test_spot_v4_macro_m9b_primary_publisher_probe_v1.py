"""M9B W43 public-source cross-check remains evidence-only even if all subsets return."""
from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import patch
import unittest

from scripts.spot_v4_macro_m9b_primary_publisher_probe_v1 import discover

W = "2026-10-19/2026-10-25"
NOW = datetime(2026, 10, 19, 0, 0, tzinfo=UTC)


class W43SourceCrosscheckSafetyTests(unittest.TestCase):
    def test_disabled_never_calls_sources(self):
        with patch("scripts.spot_v4_macro_m9b_primary_publisher_probe_v1.audit_primary_week") as call:
            r = discover(week_id=W, at=NOW)
            call.assert_not_called()
        self.assertEqual(r["status"], "NETWORK_DISABLED")
        self.assertEqual(r["events"], [])
        self.assertFalse(r["m1_baseline_published"])
        self.assertFalse(r["m9b_weekly_calendar_promotion"])
        self.assertEqual(r["network_call_count"], 0)
        self.assertEqual(r["decision_authority"], "NONE")

    def test_naive_timestamp_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "UTC_SOURCE_CUTOFF_REQUIRED"):
            discover(week_id=W, at=datetime(2026, 10, 19), live=False)

    def test_live_verified_subsets_still_cannot_publish_calendar(self):
        primary = {
            "status": "PRIMARY_PUBLISHER_DISCOVERY_SUBSET",
            "candidate_events": [{
                "event_name": "U.S. Weekly Initial Jobless Claims",
                "scheduled_at_utc": "2026-10-22T12:30:00+00:00",
                "release_time_wib": "2026-10-22T19:30:00+07:00",
                "source_kind": "OFFICIAL_DOL_RULE_DERIVED",
                "approval_status": "PRIMARY_DISCOVERED_NOT_M9E_APPROVED",
                "source_sha256": "a"*64,
            }],
            "publishers": {"dol": {"source_sha256": "a"*64},
                           "michigan": {"source_sha256": "b"*64}},
        }
        bls = {"status": "BLS_OFFICIAL_ICS_SUBSET",
               "source_sha256":"f"*64, "network_call_count":1,
               "events":[{
                   "event_name":"Consumer Price Index",
                   "scheduled_at_utc":"2026-10-21T12:30:00+00:00",
                   "release_time_wib":"2026-10-21T19:30:00+07:00",
                   "source_url":"https://www.bls.gov/schedule/news_release/bls.ics",
                   "source_kind":"OFFICIAL_BLS_ICS_EXACT_RELEASE",
                   "approval_status":"PRIMARY_DISCOVERED_NOT_M9E_APPROVED",
                   "source_sha256":"f"*64
               }]}
        bea = {"status": "BEA_SUBSET_NO_GAPS", "source_sha256": "c"*64,
               "network_call_count": 1}
        cf = {"status": "CENSUS_FED_SUBSET_AUDIT", "network_call_count": 2,
              "providers": {"census": {"source_sha256": "d"*64},
                            "fed": {"source_sha256": "e"*64}}}
        reconciled = {"status": "OFFICIAL_SUBSET_RECONCILED",
                      "candidate_events": [{
                          "approval_status": "DISCOVERED_NOT_M9E_APPROVED",
                          "time_precision": "EXACT_RELEASE_TIME",
                          "scheduled_at_utc": "2026-10-20T12:30:00+00:00",
                          "sources": [{"event_name": "Housing Starts",
                                       "source_schedule": "https://www.census.gov/"}],
                      }]}
        base = "scripts.spot_v4_macro_m9b_primary_publisher_probe_v1."
        with patch(base + "audit_primary_week", return_value=primary), \
             patch(base + "audit_bls_week", return_value=bls), \
             patch(base + "audit_bea_week", return_value=bea), \
             patch(base + "audit_census_fed_week", return_value=cf), \
             patch(base + "reconcile_official_week_discovery", return_value=reconciled):
            out = discover(week_id=W, at=NOW, live=True)
        self.assertEqual(out["status"], "SOURCE_DISCOVERY_SUBSET_ONLY")
        self.assertEqual(out["network_call_count"], 6)
        self.assertEqual(len(out["events"]), 3)
        self.assertEqual(out["bls_status"],"BLS_OFFICIAL_ICS_SUBSET")
        self.assertEqual(out["source_hashes"]["bls"],"f"*64)
        self.assertEqual(out["events"][0]["release_time_wib"], "2026-10-20T19:30:00+07:00")
        self.assertFalse(out["full_us_calendar_verified"])
        self.assertFalse(out["consensus_verified"])
        self.assertFalse(out["m1_baseline_published"])
        self.assertFalse(out["m9e_official_actual_published"])
        self.assertFalse(out["m9b_weekly_calendar_promotion"])
        self.assertEqual(out["source_promotion"], "NOT_APPROVED")
        for key in ("decision_authority", "ready_effect", "execution_effect"):
            self.assertEqual(out[key], "NONE")

    def test_date_only_discovery_does_not_invent_time(self):
        base = "scripts.spot_v4_macro_m9b_primary_publisher_probe_v1."
        primary = {"status":"PRIMARY_PUBLISHER_DISCOVERY_SUBSET",
                   "candidate_events":[], "publishers":{}}
        with patch(base+"audit_primary_week", return_value=primary), \
             patch(base+"audit_bls_week", return_value={"status":"BLS_OFFICIAL_ICS_SUBSET","events":[],"network_call_count":1}), \
             patch(base+"audit_bea_week", return_value={"status":"BEA_SUBSET_NO_GAPS"}), \
             patch(base+"audit_census_fed_week", return_value={"status":"CENSUS_FED_SUBSET_AUDIT"}), \
             patch(base+"reconcile_official_week_discovery", return_value={
                 "status":"OFFICIAL_SUBSET_RECONCILED",
                 "candidate_events":[{
                     "approval_status":"DISCOVERED_NOT_M9E_APPROVED",
                     "time_precision":"DATE_ONLY",
                     "scheduled_at_utc":None,
                     "sources":[{"event_name":"Date-only release"}],
                 }],
             }):
            out=discover(week_id=W,at=NOW,live=True)
        self.assertIsNone(out["events"][0]["release_time_wib"])
        self.assertFalse(out["full_us_calendar_verified"])

    def test_incomplete_provider_still_waits(self):
        primary = {"status": "WAIT_PRIMARY_SCHEDULE_SOURCE",
                   "candidate_events": [], "publishers": {}}
        base = "scripts.spot_v4_macro_m9b_primary_publisher_probe_v1."
        with patch(base + "audit_primary_week", return_value=primary), \
             patch(base + "audit_bls_week", return_value={"status":"WAIT_BLS_SOURCE","events":[],"network_call_count":1}), \
             patch(base + "audit_bea_week", return_value={"status":"WAIT_BEA_SOURCE"}), \
             patch(base + "audit_census_fed_week", return_value={"status":"CENSUS_FED_SUBSET_AUDIT"}), \
             patch(base + "reconcile_official_week_discovery", return_value={
                 "status":"PARTIAL_SOURCE_RECONCILIATION", "candidate_events": [],
             }):
            out = discover(week_id=W, at=NOW, live=True)
        self.assertEqual(out["status"], "WAIT_OFFICIAL_SOURCE_SUBSET")
        self.assertEqual(out["events"], [])
        self.assertFalse(out["m9b_weekly_calendar_promotion"])


if __name__ == "__main__":
    unittest.main()
