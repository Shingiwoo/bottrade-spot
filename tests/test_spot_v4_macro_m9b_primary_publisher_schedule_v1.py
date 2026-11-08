"""Original WebAnalisa DoL/Michigan schedule tests mirrored in BS R0; no M1/M2 promotion."""
from __future__ import annotations
from datetime import UTC,datetime
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from screener_v33.spot_v4.macro_m9b_primary_publisher_schedule_v1 import (
    parse_dol_week,parse_um_week,audit_primary_week,parse_bls_ics_week,audit_bls_week,
    PrimaryScheduleError,DOL_URL,UM_URL,BLS_ICS_URL,_StrictRedirect,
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



BLS_ICS=("\r\n".join([
    "BEGIN:VCALENDAR",
    "PRODID:-//Department of Labor//Bureau of Labor Statistics//EN",
    "VERSION:2.0",
    "BEGIN:VEVENT","UID:cpi-2026-11-10",
    "DTSTART;TZID=US-Eastern:20261110T083000","SUMMARY:Consumer Price Index",
    "END:VEVENT",
    "BEGIN:VEVENT","UID:ppi-2026-11-13",
    "DTSTART;TZID=US-Eastern:20261113T083000","SUMMARY:Producer Price Index",
    "END:VEVENT",
    "END:VCALENDAR",""
])).encode()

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


    def test_bls_ics_w46_exact_cpi_ppi_utc_and_wib(self):
        result=parse_bls_ics_week(BLS_ICS,week_id="2026-11-09/2026-11-15")
        self.assertEqual(result["status"],"BLS_OFFICIAL_ICS_SUBSET")
        self.assertFalse(result["full_us_calendar_verified"])
        self.assertEqual([e["event_name"] for e in result["events"]],
                         ["Consumer Price Index","Producer Price Index"])
        self.assertEqual(result["events"][0]["scheduled_at_utc"],"2026-11-10T13:30:00+00:00")
        self.assertEqual(result["events"][0]["release_time_wib"],"2026-11-10T20:30:00+07:00")
        self.assertEqual(result["events"][1]["scheduled_at_utc"],"2026-11-13T13:30:00+00:00")
        for row in result["events"]:
            self.assertIsNone(row["consensus"])
            self.assertIsNone(row["actual"])
            self.assertEqual(row["source_kind"],"OFFICIAL_BLS_ICS_EXACT_RELEASE")
            self.assertEqual(row["approval_status"],"PRIMARY_DISCOVERED_NOT_M9E_APPROVED")
            self.assertTrue(row["source_sha256"])

    def test_bls_ics_non_target_week_empty_not_complete(self):
        result=parse_bls_ics_week(BLS_ICS,week_id="2026-11-16/2026-11-22")
        self.assertEqual(result["events"],[])
        self.assertFalse(result["full_us_calendar_verified"])

    def test_bls_ics_invalid_publisher_or_timezone_fails_closed(self):
        with self.assertRaisesRegex(PrimaryScheduleError,"PUBLISHER_SCHEMA_INVALID"):
            parse_bls_ics_week(BLS_ICS.replace(b"Bureau of Labor Statistics",b"Unknown Agency"),
                               week_id="2026-11-09/2026-11-15")
        with self.assertRaisesRegex(PrimaryScheduleError,"REQUIRED_EVENT_FIELD_MISSING"):
            parse_bls_ics_week(BLS_ICS.replace(b"TZID=US-Eastern",b"TZID=UTC"),
                               week_id="2026-11-09/2026-11-15")

    def test_bls_ics_invalid_calendar_date_or_duplicate_fails_closed(self):
        with self.assertRaisesRegex(PrimaryScheduleError,"DATE_INVALID"):
            parse_bls_ics_week(BLS_ICS.replace(b"20261110T083000",b"20261310T083000"),
                               week_id="2026-11-09/2026-11-15")
        duplicated=BLS_ICS.replace(b"END:VCALENDAR",(
              b"BEGIN:VEVENT\r\nUID:cpi-2026-11-10\r\n"
              b"DTSTART;TZID=US-Eastern:20261110T083000\r\n"
              b"SUMMARY:Consumer Price Index\r\nEND:VEVENT\r\nEND:VCALENDAR"))
        with self.assertRaisesRegex(PrimaryScheduleError,"DUPLICATE_EVENT"):
            parse_bls_ics_week(duplicated,week_id="2026-11-09/2026-11-15")

    def test_bls_ics_read_only_audit_and_bad_source_wait(self):
        result=audit_bls_week(week_id="2026-11-09/2026-11-15",
                              fetcher=lambda url: BLS_ICS if url==BLS_ICS_URL else b"")
        self.assertEqual(result["status"],"BLS_OFFICIAL_ICS_SUBSET")
        self.assertEqual(result["network_call_count"],0)
        self.assertFalse(result["consensus_verified"])
        self.assertFalse(result["m9b_weekly_calendar_promotion"])
        fail=audit_bls_week(week_id="2026-11-09/2026-11-15",
                            fetcher=lambda url: b"<html>not calendar</html>")
        self.assertEqual(fail["status"],"WAIT_BLS_SOURCE")
        self.assertEqual(fail["events"],[])
        self.assertFalse(fail["m9b_weekly_calendar_promotion"])


# Existing M9B source-only CLI NY Fed cross-agency fallback: negative fixtures
# must never upgrade schedule provenance or calendar/consensus completeness.
from base64 import b64encode
from hashlib import sha256
from scripts.spot_v4_macro_weekly_source_packet_v1 import (
    _nyfed_calendar_url, _parse_nyfed_secondary_calendar,
    _project_nyfed_secondary_subset_to_m9b,
)

_NYFED_W46 = "2026-11-09/2026-11-15"
_NYFED_URL = "https://www.newyorkfed.org/research/calendars/i-nov26.html"
_NYFED_HTML = ("""
<html><body><div align="center">November 2026</div>
<table>
<td width="104" class="somatdR dirColL"><div>09 <br/><br/>
<span class="ts-accordion-content">
<a href="https://www2.census.gov/wholesale/pdf/MWTS_Release_Schedule.pdf">Wholesale Trade</a><br/>(10:00)<br/><br/>
</span></div></td>
<td width="104" class="somatdR dirColR"><div>10 <br/><br/>
<span class="ts-accordion-content">
<a href="https://www.bls.gov/news.release/cpi.toc.htm">Consumer Price Index</a><br/>(08:30)<br/><br/>
</span></div></td>
<td width="104" class="somatdR dirColR"><div>13 <br/><br/>
<span class="ts-accordion-content">
<a href="https://www.bls.gov/pPI/">Producer Price Index (PPI)</a><br/>(08:30)<br/><br/>
</span></div></td>
</table></body></html>
""").encode("utf-8")


def _nyfed_snapshot_fixture():
    events = _parse_nyfed_secondary_calendar(
        _NYFED_HTML, week_id=_NYFED_W46, source_url=_NYFED_URL,
    )
    return {
        "status": "NYFED_CROSS_AGENCY_SECONDARY_SUBSET",
        "source_url": _NYFED_URL, "week_id": _NYFED_W46,
        "sha256": sha256(_NYFED_HTML).hexdigest(),
        "captured_at": "2026-11-08T02:00:00Z",
        "raw_bytes_b64": b64encode(_NYFED_HTML).decode("ascii"),
        "events": events,
    }


class NYFedSecondaryFallbackTests(unittest.TestCase):
    def test_exact_week_url(self):
        self.assertEqual(_nyfed_calendar_url(_NYFED_W46), _NYFED_URL)
        with self.assertRaisesRegex(ValueError, "CROSSES_MONTH"):
            _nyfed_calendar_url("2026-11-30/2026-12-06")

    def test_official_secondary_events_are_partial_only(self):
        snap = _nyfed_snapshot_fixture()
        rows = _project_nyfed_secondary_subset_to_m9b(snapshot=snap)
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0]["release_time_wib"], "2026-11-09T22:00:00+07:00")
        self.assertEqual(rows[1]["scheduled_at_utc"], "2026-11-10T13:30:00+00:00")
        self.assertEqual(rows[2]["scheduled_at_utc"], "2026-11-13T13:30:00+00:00")
        for row in rows:
            self.assertEqual(row["schedule_publisher"], "NYFED")
            self.assertEqual(row["verification_status"], "PARTIAL")
            self.assertEqual(row["official_schedule_verification"], "CROSS_AGENCY_SECONDARY_ONLY")
            self.assertFalse(row["weekly_inventory_verified"])
            self.assertIsNone(row["actual"])
            self.assertIsNone(row["consensus"])

    def test_bytes_sha_bound_event_cannot_be_modified(self):
        snap = _nyfed_snapshot_fixture()
        snap["events"][0]["importance"] = "HIGH"
        with self.assertRaisesRegex(ValueError, "EVENTS_SHA_SOURCE_MISMATCH"):
            _project_nyfed_secondary_subset_to_m9b(snapshot=snap)

    def test_raw_html_cannot_be_swapped_after_capture(self):
        snap = _nyfed_snapshot_fixture()
        snap["raw_bytes_b64"] = b64encode(b"<html>spoof</html>").decode("ascii")
        with self.assertRaisesRegex(ValueError, "SHA_MISMATCH"):
            _project_nyfed_secondary_subset_to_m9b(snapshot=snap)

    def test_wrong_month_is_rejected(self):
        bad = _NYFED_HTML.replace(b"November 2026", b"October 2026")
        with self.assertRaisesRegex(ValueError, "MONTH_TITLE_MISMATCH"):
            _parse_nyfed_secondary_calendar(bad, week_id=_NYFED_W46, source_url=_NYFED_URL)

    def test_secondary_does_not_accept_spoofed_bls_link(self):
        bad = _NYFED_HTML.replace(
            b"https://www.bls.gov/news.release/cpi.toc.htm",
            b"https://attacker.example.com/fake",
        )
        rows = _parse_nyfed_secondary_calendar(
            bad, week_id=_NYFED_W46, source_url=_NYFED_URL,
        )
        self.assertFalse(any(r["event_name"] == "Consumer Price Index" for r in rows))

    def test_source_origin_must_equal_current_month(self):
        with self.assertRaisesRegex(ValueError, "SOURCE_URL_INVALID"):
            _parse_nyfed_secondary_calendar(
                _NYFED_HTML, week_id=_NYFED_W46,
                source_url="https://evil.example.com/research/calendars/i-nov26.html",
            )

    def test_subset_never_has_m1_or_ready_authority(self):
        rows = _project_nyfed_secondary_subset_to_m9b(
            snapshot=_nyfed_snapshot_fixture(),
        )
        self.assertNotIn("m1_published", str(rows))
        self.assertNotIn("canonical_ready", str(rows))
        self.assertTrue(all(x["consensus"] is None for x in rows))


if __name__=="__main__":unittest.main()
