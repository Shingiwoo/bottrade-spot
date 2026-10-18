"""Original WebAnalisa DoL/Michigan schedule tests mirrored in BS R0; no M1/M2 promotion."""
from __future__ import annotations
from datetime import UTC,datetime
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from screener_v33.spot_v4.macro_m9b_primary_publisher_schedule_v1 import (
    parse_dol_week,parse_um_week,audit_primary_week,
    PrimaryScheduleError,DOL_URL,UM_URL,_StrictRedirect,
)

WEEK="2026-10-19/2026-10-25"
NOW=datetime(2026,10,16,15,0,tzinfo=UTC)

DOL=("""
<html><body><h2>Publication Schedule:</h2>
<p>The UI Weekly Claims News Release is published each week on
 Thursday morning at 8:30am EST. Exceptions to this schedule occur
when a Thursday falls on a Federal Holiday. The following is a list of
dates when the weekly news release will be published on a day other than Thursday:</p>
<table><tr><th>Release Date</th><th>Release Time</th></tr>
<tr><td>Wednesday, November 25, 2026</td><td>8:30 AM EST</td></tr>
<tr><td>Wednesday, November 10, 2027</td><td>8:30 AM EST</td></tr>
<tr><td>Wednesday, November 24, 2027</td><td>8:30 AM EST</td></tr>
</table><p>Additional weekly archive page content.</p></body></html>
""").encode()
UM=("""
<html><body><p>Preliminary Results for October 2026</p>
<p>Next data release: Friday, October 23, 2026 for Final October data at
10am ET</p><p>U-M Surveys of Consumers original publisher.</p></body></html>
""").encode()


def source(url):
    return {DOL_URL:DOL,UM_URL:UM}[url]


def no_secondary(**_):
    return {"status":"WAIT_SECONDARY_CALENDAR_SOURCE",
            "week_id":WEEK,"candidate_events":[]}


def fred(**_):
    return {"status":"WAIT_FRED_DATE_COVERAGE","week_id":WEEK,
            "date_window_covered":False,"events":[]}


def fmp(**_):
    return {"status":"WAIT_FMP_CALENDAR","week_id":WEEK,"events":[]}


def treasury(**_):
    return {"status":"WAIT_TREASURY_DAILY"}


def selected(**_):
    return {"status":"WAIT_FRED_SELECTED_RELEASE_DATES","week_id":WEEK,
            "events":[],"family_status":[]}


class PrimaryPublisherTests(unittest.TestCase):
    def test_dol_week_oct_22_rule_with_dst_utc_and_wib(self):
        d=parse_dol_week(DOL,week_id=WEEK)
        self.assertEqual(d["status"],"DOL_OFFICIAL_RECURRING_RULE_SUBSET")
        self.assertFalse(d["individually_listed_week_event"])
        e=d["events"][0]
        self.assertEqual(e["scheduled_at_utc"],"2026-10-22T12:30:00+00:00")
        self.assertEqual(e["release_time_wib"],"2026-10-22T19:30:00+07:00")
        self.assertEqual(e["source_kind"],"OFFICIAL_DOL_RULE_DERIVED")
        self.assertEqual(e["approval_status"],"PRIMARY_DISCOVERED_NOT_M9E_APPROVED")
        self.assertIsNone(e["actual"])
        self.assertIsNone(e["consensus"])

    def test_dol_exception_november_25_not_thanksgiving_thursday(self):
        d=parse_dol_week(DOL,week_id="2026-11-23/2026-11-29")
        e=d["events"][0]
        self.assertEqual(e["release_date_us_eastern"],"2026-11-25")
        self.assertEqual(e["scheduled_at_utc"],"2026-11-25T13:30:00+00:00")
        self.assertEqual(e["release_time_wib"],"2026-11-25T20:30:00+07:00")

    def test_michigan_explicit_oct23_utc_to_wib(self):
        d=parse_um_week(UM,week_id=WEEK)
        self.assertEqual(d["status"],"UM_EXPLICIT_NEXT_RELEASE_VERIFIED")
        e=d["events"][0]
        self.assertEqual(e["scheduled_at_utc"],"2026-10-23T14:00:00+00:00")
        self.assertEqual(e["release_time_wib"],"2026-10-23T21:00:00+07:00")
        self.assertEqual(e["source_kind"],"UNIVERSITY_MICHIGAN_EXPLICIT_NEXT_RELEASE")
        self.assertEqual(e["time_precision"],"PRIMARY_PUBLISHER_EXPLICIT_ET_CLOCK")

    def test_michigan_next_release_outside_target_week_does_not_invent(self):
        result=parse_um_week(UM,week_id="2026-10-26/2026-11-01")
        self.assertEqual(result["status"],"UM_NEXT_RELEASE_OUTSIDE_TARGET_WEEK")
        self.assertEqual(result["events"],[])
        self.assertFalse(result["full_us_calendar_verified"])

    def test_dol_missing_recurring_rule_fail_closed(self):
        with self.assertRaisesRegex(PrimaryScheduleError,"PUBLICATION_RULE_MISSING"):
            parse_dol_week(DOL.replace(b"Thursday morning at 8:30am EST",b"Monday morning at 8:30am EST"),
                           week_id=WEEK)

    def test_dol_missing_exception_attestation_fail_closed(self):
        with self.assertRaisesRegex(PrimaryScheduleError,"EXCEPTION_ATTESTATION_MISSING"):
            parse_dol_week(DOL.replace(b"Wednesday, November 25, 2026",
                                       b"Wednesday, December 2, 2026"),
                           week_id=WEEK)

    def test_dol_bad_exception_weekday_rejected(self):
        with self.assertRaisesRegex(PrimaryScheduleError,"EXCEPTION_WEEKDAY_INVALID"):
            parse_dol_week(DOL.replace(b"Wednesday, November 25, 2026",
                                       b"Tuesday, November 25, 2026"),
                           week_id=WEEK)

    def test_um_malformed_date_and_weekday_rejected(self):
        with self.assertRaisesRegex(PrimaryScheduleError,"UM_WEEKDAY_MISMATCH"):
            parse_um_week(UM.replace(b"Friday, October 23",b"Thursday, October 23"),
                          week_id=WEEK)

    def test_um_unverified_date_no_synthetic_schedule(self):
        out=audit_primary_week(week_id=WEEK,fetcher=lambda url:
            UM.replace(b"Next data release",b"Last data release")
            if url==UM_URL else DOL)
        self.assertEqual(out["status"],"WAIT_PRIMARY_SCHEDULE_SOURCE")
        self.assertEqual(out["publishers"]["michigan"]["events"],[])
        self.assertEqual(len(out["candidate_events"]),1)
        self.assertFalse(out["m9b_weekly_calendar_promotion"])

    def test_rejected_cross_origin_redirect(self):
        with self.assertRaisesRegex(PrimaryScheduleError,"REDIRECT_UNTRUSTED"):
            _StrictRedirect("oui.doleta.gov","/unemploy/archive.asp").redirect_request(
                None,None,302,"redirect",{},"https://example.net/unemploy/archive.asp")

    def test_actual_primary_source_combined_and_hashes(self):
        out=audit_primary_week(week_id=WEEK,fetcher=source)
        self.assertEqual(out["status"],"PRIMARY_PUBLISHER_DISCOVERY_SUBSET")
        self.assertEqual(len(out["candidate_events"]),2)
        self.assertTrue(all(bool(x["source_sha256"]) for x in out["candidate_events"]))
        self.assertFalse(out["full_us_calendar_verified"])
        self.assertFalse(out["m9b_weekly_calendar_promotion"])
        self.assertFalse(out["m9e_official_actual_published"])
        self.assertEqual(out["decision_authority"],"NONE")

    def test_html_attributes_ignored_and_source_is_not_xss(self):
        hacked=DOL.replace(b"<body>",b"<body><script>alert('bad');</script>")
        r=parse_dol_week(hacked,week_id=WEEK)
        self.assertEqual(len(r["events"]),1)
        self.assertNotIn("alert",str(r["events"]))

if __name__=="__main__":unittest.main()
