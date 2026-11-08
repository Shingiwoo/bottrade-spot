"""M9B W43 public-source cross-check remains evidence-only even if all subsets return."""
from __future__ import annotations

from datetime import UTC, date, datetime
from unittest.mock import patch
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import base64
import os
from io import StringIO

from screener_v33.spot_v4.macro_weekly_source_packet_v1 import (
    build_free_forecast_evidence, build_weekly_source_packet,
    validate_weekly_source_packet, MacroWeeklySourceValidationError,
)
from scripts.spot_v4_macro_weekly_source_packet_v1 import (
    main as m9b_cli_main, _archive_free_forecast_snapshots,
    _fetch_official_bls_snapshot, _project_bls_official_subset_to_m9b,
    _fetch_census_official_week_snapshot, _project_census_official_subset_to_m9b,
    _parse_nyfed_own_week, _fetch_nyfed_own_snapshot,
    _project_nyfed_own_subset_to_m9b,
    _parse_adp_official_pulse_week, _fetch_adp_official_pulse_snapshot,
    _fetch_dol_official_week_snapshot, _project_additional_official_calendar_subset,
    _fed_board_month_url, _parse_fed_board_month_speeches,
    _fetch_fed_board_month_speeches, _fed_board_month_sources_for_week,
    _assemble_fed_board_month_snapshots,
    _parse_p05_treasury_w46, _parse_p05_nbs_w46,
    _parse_p05_nbs_2026_inflation_week,
    _fetch_p05_official_week_source,
    _parse_p05_treasurydirect_upcoming,
    _fetch_p05_treasurydirect_upcoming,
    _P05_TREASURYDIRECT_UPCOMING_URL,
    _parse_p05_global_context, _fetch_p05_global_context_source,
    _P05_GLOBAL_SOURCE_URLS,
)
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




class M9BDoLAndADPPrebaselineSafetyTests(unittest.TestCase):
    WEEK="2026-11-09/2026-11-15"
    ADP_URL=("https://mediacenter.adp.com/"
             "2026-10-27-ADP-National-Employment-Report-Preliminary-Estimate-for-October-10,-2026")

    @staticmethod
    def _adp_html(next_date="November 10, 2026"):
        return (
            "<html><body><h1>ADP National Employment Report Preliminary Estimate</h1>"
            "<p>The NER Pulse, including 12 weeks of historical data, "
            "publishes every Tuesday at 8:15 a.m. ET, except weeks with monthly NER.</p>"
            "<p>The next NER Pulse will be released "+next_date+".</p>"
            "<p>Official publication announcement from ADP. " + "evidence "*45
            + "</p></body></html>"
        ).encode()

    @staticmethod
    def _dol_html():
        return (
            "<html><body><h2>Publication Schedule:</h2>"
            "<p>The UI Weekly Claims News Release is published each week on "
            "Thursday morning at 8:30am EST. Exceptions to this schedule occur "
            "when a Thursday falls on a Federal Holiday. The following is a list of "
            "dates when the weekly news release will be published on a day other than Thursday:</p>"
            "<table><tr><td>Wednesday, November 25, 2026</td><td>8:30 AM EST</td></tr>"
            "<tr><td>Wednesday, November 10, 2027</td><td>8:30 AM EST</td></tr>"
            "<tr><td>Wednesday, November 24, 2027</td><td>8:30 AM EST</td></tr></table>"
            "</body></html>"
        ).encode()

    def test_prior_official_adp_ner_pulse_exact_nov10_et_utc_wib(self):
        row=_parse_adp_official_pulse_week(
            raw=self._adp_html(),week_id=self.WEEK,source_url=self.ADP_URL,
        )
        self.assertEqual(row["status"],"ADP_OFFICIAL_NEXT_PULSE_SUBSET")
        self.assertEqual(len(row["events"]),1)
        ev=row["events"][0]
        self.assertEqual(ev["scheduled_at_utc"],"2026-11-10T13:15:00+00:00")
        self.assertEqual(ev["release_time_wib"],"2026-11-10T20:15:00+07:00")
        self.assertIsNone(ev["consensus"])
        self.assertIsNone(ev["actual"])
        self.assertEqual(ev["approval_status"],"PRIMARY_DISCOVERED_NOT_M9E_APPROVED")
        outside=_parse_adp_official_pulse_week(
            raw=self._adp_html(),week_id="2026-11-16/2026-11-22",source_url=self.ADP_URL,
        )
        self.assertEqual(outside["status"],"ADP_NEXT_PULSE_OUTSIDE_TARGET_WEEK")
        self.assertEqual(outside["events"],[])

    def test_adp_pulse_publisher_attestation_and_date_fails_closed(self):
        with self.assertRaisesRegex(ValueError,"PUBLISHER_ATTESTATION_INVALID"):
            _parse_adp_official_pulse_week(
                raw=self._adp_html().replace(b"8:15 a.m. ET",b"9:00 a.m. ET"),
                week_id=self.WEEK,source_url=self.ADP_URL,
            )
        with self.assertRaisesRegex(ValueError,"ADP_NOT_TUESDAY"):
            _parse_adp_official_pulse_week(
                raw=self._adp_html("November 11, 2026"),
                week_id=self.WEEK,source_url=self.ADP_URL,
            )
        with self.assertRaisesRegex(ValueError,"SOURCE_NOT_PRERELEASE"):
            _parse_adp_official_pulse_week(
                raw=self._adp_html(),week_id=self.WEEK,
                source_url=self.ADP_URL.replace("2026-10-27","2026-11-10"),
            )

    def test_adp_untrusted_host_or_missing_url_cannot_promote(self):
        self.assertEqual(_fetch_adp_official_pulse_snapshot(self.WEEK,None)["status"],
                         "WAIT_ADP_PRIOR_OFFICIAL_RELEASE_LINK")
        for uri in (
            self.ADP_URL.replace("mediacenter.adp.com","mediacenter.adp.com.evil.test"),
            self.ADP_URL.replace("https://","http://"),
            self.ADP_URL+"?access=1",
            "https://mediacenter.adp.com:invalid/synthetic",
        ):
            try:
                result=_fetch_adp_official_pulse_snapshot(self.WEEK,uri)
                self.assertEqual(result["status"],"WAIT_ADP_UNTRUSTED_SOURCE_URL")
            except ValueError:
                # Invalid port can raise during URL parsing in some runtimes;
                # owner must normalize this to explicit source WAIT in CLI.
                self.fail("invalid ADP source URL must fail closed without exception")

    def test_dol_recurring_rule_and_adp_calendar_m9b_subset_stays_partial(self):
        with patch(
            "scripts.spot_v4_macro_weekly_source_packet_v1._fetch_primary_official",
            return_value=self._dol_html(),
        ):
            dol=_fetch_dol_official_week_snapshot(self.WEEK)
        self.assertEqual(dol["status"],"DOL_OFFICIAL_RECURRING_RULE_SUBSET")
        self.assertFalse(dol["individually_listed_week_event"])
        self.assertEqual(dol["events"][0]["scheduled_at_utc"],"2026-11-12T13:30:00+00:00")
        self.assertEqual(dol["events"][0]["release_time_wib"],"2026-11-12T20:30:00+07:00")
        dol["captured_at"]="2026-11-07T15:00:00Z"
        adp_parsed=_parse_adp_official_pulse_week(
            raw=self._adp_html(),week_id=self.WEEK,source_url=self.ADP_URL,
        )
        adp={"status":adp_parsed["status"],
             "source_url":self.ADP_URL,
             "sha256":adp_parsed["source_sha256"],
             "captured_at":"2026-11-07T15:00:00Z",
             "events":adp_parsed["events"]}
        rows=(_project_additional_official_calendar_subset(snapshot=dol,provider="DOL")
              +_project_additional_official_calendar_subset(snapshot=adp,provider="ADP"))
        self.assertEqual(len(rows),2)
        self.assertEqual([row["verification_status"] for row in rows],["PARTIAL","PARTIAL"])
        self.assertTrue(all(row["weekly_inventory_verified"] is False for row in rows))
        self.assertTrue(all(row["consensus"] is None and row["actual"] is None for row in rows))
        packet=build_weekly_source_packet(
            week_id=self.WEEK,generated_at="2026-11-07T15:01:00Z",
            calendar_events=rows,weekend_events=[],
        )
        self.assertEqual(packet["weekly_calendar"]["status"],"PARTIAL")
        self.assertNotEqual(packet["completeness"]["gate_status"],"READY_FOR_REASONING")
        self.assertTrue(validate_weekly_source_packet(packet,require_content_hash=True))

    def test_official_source_raw_archives_are_byte_exact_and_future_protected(self):
        raw_dol=self._dol_html()
        raw_adp=self._adp_html()
        provider={}
        for name,raw,url,status in (
            ("DOL",raw_dol,"https://oui.doleta.gov/unemploy/archive.asp",
             "DOL_OFFICIAL_RECURRING_RULE_SUBSET"),
            ("ADP",raw_adp,self.ADP_URL,"ADP_OFFICIAL_NEXT_PULSE_SUBSET"),
        ):
            provider[name]={
                "status":status,"source_url":url,
                "sha256":hashlib.sha256(raw).hexdigest(),
                "captured_at":"2026-11-07T15:01:00Z",
                "raw_bytes_b64":base64.b64encode(raw).decode(),
            }
        with TemporaryDirectory() as temp:
            root=Path(temp)
            (root/"automation").mkdir(mode=0o700)
            args=dict(
                state_root=root,week_id=self.WEEK,
                source_cutoff="2026-11-07T15:02:00Z",
                snapshots={},bls_snapshot={"status":"WAIT_BLS_SOURCE"},
                additional_official=provider,
            )
            result=_archive_free_forecast_snapshots(**args)
            self.assertEqual(result["status"],"ARCHIVED_IMMUTABLE")
            p=Path(result["path"])
            document=json.loads(p.read_bytes())
            self.assertEqual(set(document["providers"]),{"DOL","ADP","BLS"})
            self.assertEqual(document["providers"]["BLS"]["status"],"WAIT_BLS_SOURCE")
            self.assertTrue(all(
                hashlib.sha256(base64.b64decode(x["raw_bytes_b64"])).hexdigest()==x["sha256"]
                for x in document["providers"].values() if x.get("raw_bytes_b64")
            ))
            self.assertFalse(document["calendar_complete"])
            self.assertFalse(document["survey_consensus_verified"])
        with TemporaryDirectory() as temp:
            root=Path(temp)
            (root/"automation").mkdir(mode=0o700)
            bad=deepcopy(provider)
            bad["ADP"]["captured_at"]="2026-11-08T00:00:00Z"
            with self.assertRaisesRegex(ValueError,"FUTURE_CAPTURE"):
                _archive_free_forecast_snapshots(**{**args,"state_root":root,
                                                     "additional_official":bad})

class P05FedBoardSpeechHolidayCoverageTests(unittest.TestCase):
    WEEK = "2026-11-09/2026-11-15"

    @staticmethod
    def html_fixture():
        # Real Fed Board's calendar structure, bounded and fully synthetic.
        def row(time, name, day):
            return (
                '<div class="row"><div class="panel panel-unstyled">'
                '<div class="panel-body"><div class="row">'
                f'<div class="col-xs-2"><p>{time}</p></div>'
                f'<div class="col-xs-7"><p>{name}</p></div>'
                f'<div class="col-xs-3"><p>{day}</p></div>'
                '</div></div></div></div>'
            )
        return (
            '<html><title>Federal Reserve Board - Calendar: November 2026</title>'
            '<body><div class="cal-nojs">'
            + "<p>Read-only official board calendar content.</p>"*115
            + '<h4 class="col-md-12">Speeches </h4>'
            + row('12:15 p.m.', 'Discussion - Governor Prior Week', '6')
            + row('4:00 a.m.', 'Speech - Governor Christopher J. Waller', '10')
            + row('7:00 p.m.', 'Speech - Vice Chair Philip N. Jefferson', '13')
            + '<h4 class="col-md-12">FOMC Meetings </h4>'
            + '<h4 class="col-md-12">Other </h4>'
            + ('<div class="col-xs-7"><p>Holiday - Veterans Day</p></div>'
               '<div class="col-xs-3"><p>11</p></div>')
            + '</div></body></html>'
        ).encode()

    def test_p05_url_restricted_to_one_verified_month(self):
        self.assertEqual(
            _fed_board_month_url(self.WEEK),
            "https://www.federalreserve.gov/newsevents/2026-november.htm",
        )
        with self.assertRaisesRegex(ValueError, "CROSS_MONTH"):
            _fed_board_month_url("2026-11-30/2026-12-06")
        with self.assertRaisesRegex(ValueError, "WEEK_INVALID"):
            _fed_board_month_url("2026-11-10/2026-11-16")

    def test_p05_fed_speeches_wib_weekend_and_holiday_are_source_only(self):
        parsed = _parse_fed_board_month_speeches(
            self.html_fixture(), week_id=self.WEEK,
        )
        self.assertEqual(parsed["status"], "FED_BOARD_MONTH_SPEECH_AND_HOLIDAY_SUBSET")
        self.assertEqual(len(parsed["events"]), 2)  # Nov 6 is not W46
        self.assertEqual(parsed["publisher_speech_labels_in_month"], 3)
        self.assertEqual(len(parsed["holidays"]), 1)
        self.assertEqual(parsed["holidays"][0]["event_name"], "Holiday - Veterans Day")
        self.assertIsNone(parsed["holidays"][0]["scheduled_at_utc"])
        self.assertEqual(parsed["events"][0]["scheduled_at_utc"],
                         "2026-11-10T09:00:00+00:00")
        weekend = [x for x in parsed["events"] if x["is_weekend_wib"]]
        self.assertEqual(len(weekend), 1)
        self.assertEqual(weekend[0]["event_name"],
                         "Speech - Vice Chair Philip N. Jefferson")
        self.assertEqual(weekend[0]["release_time_wib"],
                         "2026-11-14T07:00:00+07:00")
        self.assertFalse(weekend[0]["is_weekend_us_eastern"])
        self.assertTrue(all(x["approval_status"]=="DISCOVERED_NOT_M9E_APPROVED"
                            for x in parsed["events"]))
        self.assertFalse(parsed["full_weekly_calendar_verified"])
        self.assertFalse(parsed["weekend_global_inventory_verified"])
        self.assertFalse(parsed["m9b_calendar_promotion"])

    def test_p05_invalid_clock_or_unrecognized_speeches_fail_closed(self):
        html = self.html_fixture()
        for replaced in (
            html.replace(b"4:00 a.m.", b"26:00 a.m."),
            html.replace(b'<p>13</p>', b'<p>99</p>'),
            html.replace(
                b'<div class="col-xs-3"><p>13</p></div>',
                b'<div class="col-xs-3"><p>unknown</p></div>',
            ),
        ):
            with self.assertRaisesRegex(ValueError, "SPEECH"):
                _parse_fed_board_month_speeches(replaced, week_id=self.WEEK)

    def test_p05_untrusted_comment_and_script_cannot_inject_speech(self):
        html = self.html_fixture()
        fabricated = (
            b'<!-- <p>Speech - Forged Official</p> -->'
            b'<script><p>Speech - Forged Script</p></script>'
        )
        poisoned = html.replace(
            b'<h4 class="col-md-12">FOMC Meetings',
            fabricated+b'<h4 class="col-md-12">FOMC Meetings',
        )
        result = _parse_fed_board_month_speeches(
            poisoned, week_id=self.WEEK,
        )
        self.assertEqual(result["publisher_speech_labels_in_month"], 3)
        self.assertEqual(len(result["events"]), 2)

    def test_p05_fed_original_bytes_immutable_archive_and_parity(self):
        html = self.html_fixture()
        parsed = _parse_fed_board_month_speeches(html, week_id=self.WEEK)
        snap = {
            **parsed,
            "captured_at": "2026-11-08T06:01:00Z",
            "sha256": hashlib.sha256(html).hexdigest(),
            "raw_bytes_b64": base64.b64encode(html).decode(),
        }
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"automation").mkdir()
            opts = dict(
                state_root=root, week_id=self.WEEK,
                source_cutoff="2026-11-08T06:02:00Z",
                snapshots={}, bls_snapshot={"status":"WAIT_BLS_SOURCE"},
                fed_board_snapshot=snap,
            )
            report = _archive_free_forecast_snapshots(**opts)
            self.assertEqual(report["status"], "ARCHIVED_IMMUTABLE")
            record = json.loads(Path(report["path"]).read_bytes())
            fed = record["providers"]["FED_BOARD_MONTH"]
            self.assertEqual(fed["sha256"], hashlib.sha256(html).hexdigest())
            self.assertFalse(fed["full_weekly_calendar_verified"])
            self.assertFalse(fed["weekend_global_inventory_verified"])
            self.assertEqual(base64.b64decode(fed["raw_bytes_b64"]), html)
            self.assertEqual(
                _archive_free_forecast_snapshots(**opts)["status"],
                "ALREADY_ARCHIVED_BYTE_IDENTICAL",
            )
            bad = deepcopy(snap)
            bad["sha256"]="a"*64
            with self.assertRaisesRegex(ValueError,"ARCHIVE_SHA_INVALID"):
                _archive_free_forecast_snapshots(**{**opts,"fed_board_snapshot":bad})
            bad = deepcopy(snap)
            bad["captured_at"]="2026-11-08T06:03:00Z"
            with self.assertRaisesRegex(ValueError,"FUTURE_CAPTURE"):
                _archive_free_forecast_snapshots(**{**opts,"fed_board_snapshot":bad})
            bad = deepcopy(snap)
            bad["events"][0]["scheduled_at_utc"]="2026-11-10T10:00:00+00:00"
            with self.assertRaisesRegex(ValueError,"ARCHIVE_ROWS_INVALID"):
                _archive_free_forecast_snapshots(**{**opts,"fed_board_snapshot":bad})

    def test_p05_fed_invalid_source_structure_stays_wait(self):
        with self.assertRaisesRegex(ValueError, "TITLE_OR_CALENDAR_INVALID"):
            _parse_fed_board_month_speeches(
                self.html_fixture().replace(b"Calendar: November 2026",
                                             b"Calendar: October 2026"),
                week_id=self.WEEK,
            )


class P05FedBoardCrossMonthEvidenceTests(unittest.TestCase):
    WEEK = "2026-11-30/2026-12-06"

    @staticmethod
    def month_html(month):
        def row(name, time, day):
            return (
                '<div class="col-xs-2"><p>'+time+'</p></div>'
                '<div class="col-xs-7"><p>'+name+'</p></div>'
                '<div class="col-xs-3"><p>'+str(day)+'</p></div>'
            )
        if month == "November":
            speech=row("Speech - Governor Alice Example", "7:00 p.m.",30)
        elif month == "December":
            speech=row("Speech - Governor Bob Example", "9:00 a.m.",1)
        else:
            raise ValueError("UNKNOWN_TEST_MONTH")
        return (
            f'<html><title>Federal Reserve Board - Calendar: {month} 2026</title>'
            '<body><div class="cal-nojs">'
            + '<p>Official Federal Reserve Board calendar</p>'*105
            + '<h4 class="col-md-12">Speeches </h4>'
            + speech
            + '<h4 class="col-md-12">FOMC Meetings </h4>'
            + '<h4 class="col-md-12">Other </h4>'
            + '</div></body></html>'
        ).encode()

    @classmethod
    def two_original_snapshots(cls):
        result=[]
        for month,anchor in (
            ("November",date(2026,11,1)),("December",date(2026,12,1)),
        ):
            raw=cls.month_html(month)
            parsed=_parse_fed_board_month_speeches(
                raw,week_id=cls.WEEK,month_anchor=anchor,
            )
            result.append({
                **parsed,
                "captured_at":"2026-11-08T08:00:00Z",
                "sha256":hashlib.sha256(raw).hexdigest(),
                "raw_bytes_b64":base64.b64encode(raw).decode(),
            })
        return result

    def test_crossmonth_requires_both_original_issuer_month_urls(self):
        month_urls=_fed_board_month_sources_for_week(self.WEEK)
        self.assertEqual(month_urls, [
            (date(2026,11,1),
             "https://www.federalreserve.gov/newsevents/2026-november.htm"),
            (date(2026,12,1),
             "https://www.federalreserve.gov/newsevents/2026-december.htm"),
        ])
        self.assertEqual(len(_fed_board_month_sources_for_week(
            "2026-11-16/2026-11-22")),1)
        with self.assertRaisesRegex(ValueError,"CROSS_MONTH"):
            _fed_board_month_url(self.WEEK)
        with self.assertRaisesRegex(ValueError,"WEEK_INVALID"):
            _fed_board_month_sources_for_week("2026-11-30/2026-12-07")

    def test_causal_month_specific_parsing_and_weekend_utc_wib(self):
        shots=self.two_original_snapshots()
        folded=_assemble_fed_board_month_snapshots(self.WEEK,shots)
        self.assertEqual(folded["status"],
                         "FED_BOARD_CROSS_MONTH_SPEECH_AND_HOLIDAY_SUBSET")
        self.assertEqual(len(folded["source_urls"]),2)
        self.assertEqual(len(folded["events"]),2)
        self.assertEqual(folded["events"][0]["scheduled_at_utc"],
                         "2026-12-01T00:00:00+00:00")
        self.assertEqual(folded["events"][0]["release_time_wib"],
                         "2026-12-01T07:00:00+07:00")
        self.assertEqual(folded["events"][1]["scheduled_at_utc"],
                         "2026-12-01T14:00:00+00:00")
        self.assertEqual(
            sorted(folded["monthly_original_sha256"]),
            ["2026-11","2026-12"],
        )
        self.assertFalse(folded["full_weekly_calendar_verified"])
        self.assertFalse(folded["weekend_global_inventory_verified"])
        self.assertFalse(folded["m9b_calendar_promotion"])

    def test_reject_missing_month_tampered_sha_and_inconsistent_rows(self):
        snaps=self.two_original_snapshots()
        with self.assertRaisesRegex(ValueError,"SOURCES_INCOMPLETE"):
            _assemble_fed_board_month_snapshots(self.WEEK,snaps[:1])
        bad=deepcopy(snaps)
        bad[1]["sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"ORIGINAL_SHA_INVALID"):
            _assemble_fed_board_month_snapshots(self.WEEK,bad)
        bad=deepcopy(snaps)
        bad[0]["events"][0]["event_name"]="FORGED"
        with self.assertRaisesRegex(ValueError,"SOURCE_ROWS_INVALID"):
            _assemble_fed_board_month_snapshots(self.WEEK,bad)
        bad=deepcopy(snaps)
        bad.reverse()
        with self.assertRaisesRegex(ValueError,"STATUS_OR_ORIGIN_INVALID"):
            _assemble_fed_board_month_snapshots(self.WEEK,bad)
        with self.assertRaisesRegex(ValueError,"MONTH_NOT_IN_REQUESTED_WEEK"):
            _parse_fed_board_month_speeches(
                self.month_html("December"), week_id=self.WEEK,
                month_anchor=date(2027,1,1),
            )

    def test_two_original_months_archive_immutable_sha_parity(self):
        originals=self.two_original_snapshots()
        joined=_assemble_fed_board_month_snapshots(self.WEEK,originals)
        with TemporaryDirectory() as tmp:
            root=Path(tmp);(root/"automation").mkdir()
            opts=dict(
                state_root=root,week_id=self.WEEK,
                source_cutoff="2026-11-08T08:01:00Z",
                snapshots={},bls_snapshot={"status":"WAIT_BLS_SOURCE"},
                fed_board_snapshot=joined,
            )
            a=_archive_free_forecast_snapshots(**opts)
            self.assertEqual(a["status"],"ARCHIVED_IMMUTABLE")
            envelope=json.loads(Path(a["path"]).read_bytes())
            fed=envelope["providers"]["FED_BOARD_MONTH"]
            self.assertEqual(len(fed["original_month_sources"]),2)
            self.assertFalse(fed["weekend_global_inventory_verified"])
            self.assertEqual(
                [hashlib.sha256(base64.b64decode(x["raw_bytes_b64"])).hexdigest()
                 for x in fed["original_month_sources"]],
                [x["sha256"] for x in originals],
            )
            self.assertEqual(_archive_free_forecast_snapshots(**opts)["status"],
                             "ALREADY_ARCHIVED_BYTE_IDENTICAL")
            bad=deepcopy(joined)
            bad["events"][0]["event_name"]="INVENTED"
            with self.assertRaisesRegex(ValueError,"ARCHIVE_PARITY_INVALID"):
                _archive_free_forecast_snapshots(
                    **{**opts,"fed_board_snapshot":bad},
                )
            bad=deepcopy(joined)
            bad["monthly_snapshots"][1]["captured_at"] = (
                "2026-11-08T08:03:00Z"
            )
            with self.assertRaisesRegex(ValueError,"FUTURE_CAPTURE"):
                _archive_free_forecast_snapshots(
                    **{**opts,"fed_board_snapshot":bad},
                )
            bad=deepcopy(joined)
            bad["monthly_snapshots"][0]["sha256"]="0"*64
            with self.assertRaisesRegex(ValueError,"ORIGINAL_SHA_INVALID"):
                _archive_free_forecast_snapshots(
                    **{**opts,"fed_board_snapshot":bad},
                )

    def test_month_without_speech_section_is_unknown_not_empty(self):
        raw=self.month_html("December").replace(
            b'<h4 class="col-md-12">Speeches </h4>', b'',
        )
        with self.assertRaisesRegex(ValueError,"REQUIRED_SECTIONS_MISSING"):
            _parse_fed_board_month_speeches(
                raw,week_id=self.WEEK,month_anchor=date(2026,12,1),
            )
        wait={"status":"WAIT_FED_BOARD_MONTH_SOURCE",
              "month_coverage_verified":False,
              "zero_events_verified":False,
              "month_source_audits":[{"status":"SOURCE_ORIGINAL_MONTH_VERIFIED",
                 "source_month":"2026-11"}]}
        with TemporaryDirectory() as tmp:
            root=Path(tmp);(root/"automation").mkdir()
            a=_archive_free_forecast_snapshots(
                state_root=root,week_id=self.WEEK,
                source_cutoff="2026-11-08T08:01:00Z",
                snapshots={},bls_snapshot={"status":"WAIT_BLS_SOURCE"},
                fed_board_snapshot=wait,
            )
            envelope=json.loads(Path(a["path"]).read_bytes())
            fed=envelope["providers"]["FED_BOARD_MONTH"]
            self.assertEqual(fed["status"],"WAIT_FED_BOARD_MONTH_SOURCE")
            self.assertFalse(fed["month_coverage_verified"])
            self.assertFalse(fed["zero_events_verified"])


class P05TreasuryDirectRollingOriginalFeedTests(unittest.TestCase):
    W46="2026-11-09/2026-11-15"
    W47="2026-11-16/2026-11-22"
    CAPTURE="2026-11-08T10:00:00Z"

    @classmethod
    def original_bytes(cls):
        def row(cusip,term,kind,auction,announce,issue,
                amount="",clock="",press=""):
            return {
                "cusip":cusip,"securityTerm":term,"securityType":kind,
                "competitiveAuctionCloseDate":auction+"T00:00:00",
                "announcementDate":announce+"T00:00:00",
                "issueDate":issue+"T00:00:00",
                "competitiveAuctionCloseTime":clock,
                "offeringAmount":str(amount) if amount else "",
                "treasuryOfferingAnnouncementPressReleaseFileName":press,
                "updatedTimestamp":"2026-11-06T10:31:45",
                "extra_official_source_record":"published field subset; original unchanged"
            }
        records=[
            row("91282CRW3","3-Year","Note","2026-11-09","2026-11-04",
                "2026-11-16","58000000000","01:00 PM","A_20261104_1.pdf"),
            row("91282CRX1","10-Year","Note","2026-11-10","2026-11-04",
                "2026-11-16","42000000000","01:00 PM","A_20261104_2.pdf"),
            row("912810UY2","30-Year","Bond","2026-11-12","2026-11-04",
                "2026-11-16","25000000000","01:00 PM","A_20261104_3.pdf"),
            row("912797WB9","13-Week","Bill","2026-11-09","2026-11-05",
                "2026-11-12","95000000000","11:30 AM","A_20261105_2.pdf"),
            row("912797UX3","26-Week","Bill","2026-11-09","2026-11-05",
                "2026-11-12","82000000000","11:30 AM","A_20261105_3.pdf"),
            row("912797TC1","6-Week","Bill","2026-11-09","2026-11-05",
                "2026-11-12","100000000000","01:00 PM","A_20261105_1.pdf"),
            row("912797XH5","17-Week","Bill","2026-11-12","2026-11-10",
                "2026-11-17"),
            row("912797WF0","4-Week","Bill","2026-11-12","2026-11-10",
                "2026-11-17"),
            row("912797WP8","8-Week","Bill","2026-11-12","2026-11-10",
                "2026-11-17"),
            row("912797TV9","13-Week","Bill","2026-11-16","2026-11-12",
                "2026-11-19"),
            row("912810UZ9","20-Year","Bond","2026-11-18","2026-11-12",
                "2026-11-30"),
        ]
        return json.dumps(records,sort_keys=True,separators=(",",":")).encode()

    def parsed(self,week=None,raw=None,at=None):
        return _parse_p05_treasurydirect_upcoming(
            raw if raw is not None else self.original_bytes(),
            week_id=week or self.W46,
            captured_at=at or self.CAPTURE,
        )

    def test_original_feed_announced_vs_tentative_bid_close_wib(self):
        r=self.parsed()
        self.assertEqual(r["status"],"TREASURYDIRECT_UPCOMING_ROLLING_SUBSET")
        self.assertEqual((r["announced_in_week"],r["tentative_in_week"]),(6,3))
        self.assertEqual(len(r["events"]),9)
        note=next(x for x in r["events"] if x["cusip"]=="91282CRW3")
        self.assertEqual(note["release_time_wib"],"2026-11-10T01:00:00+07:00")
        self.assertEqual(note["offering_amount_usd"],58000000000)
        self.assertEqual(note["announcement_status"],
                         "ANNOUNCED_IN_ORIGINAL_ISSUER_FEED")
        self.assertEqual(note["time_precision"],"EXACT_ISSUER_COMPETITIVE_BID_CLOSE")
        bill=next(x for x in r["events"] if x["cusip"]=="912797WB9")
        self.assertEqual(bill["release_time_wib"],"2026-11-09T23:30:00+07:00")
        pending=next(x for x in r["events"] if x["cusip"]=="912797XH5")
        self.assertEqual(pending["announcement_status"],"TENTATIVE_NOT_ANNOUNCED")
        self.assertEqual(pending["time_precision"],"DATE_ONLY_TENTATIVE")
        self.assertIsNone(pending["scheduled_at_utc"])
        self.assertIsNone(pending["release_time_wib"])
        self.assertIsNone(pending["offering_amount_usd"])
        self.assertIsNone(pending["is_weekend_wib"])
        self.assertTrue(all(x["approval_status"]=="DISCOVERED_NOT_M9E_APPROVED"
                            and x["actual"] is None for x in r["events"]))
        self.assertFalse(r["full_weekly_calendar_verified"])
        self.assertFalse(r["whole_week_auction_calendar_verified"])
        self.assertFalse(r["absence_of_other_auctions_verified"])

    def test_different_weeks_and_unlisted_week_not_verified_empty(self):
        a=self.parsed(week=self.W47)
        self.assertEqual((a["announced_in_week"],a["tentative_in_week"]),(0,2))
        self.assertEqual(len(a["events"]),2)
        self.assertTrue(all(x["announcement_status"]=="TENTATIVE_NOT_ANNOUNCED"
                            for x in a["events"]))
        b=self.parsed(week="2026-11-23/2026-11-29")
        self.assertEqual(b["events"],[])
        self.assertTrue(b["no_listed_rows_in_this_snapshot"])
        self.assertFalse(b["absence_of_other_auctions_verified"])
        self.assertFalse(b["whole_week_auction_calendar_verified"])
        self.assertFalse(b["source_complete"])

    def test_reject_tampered_source_dates_amounts_announcement(self):
        original=json.loads(self.original_bytes())
        changes=[]
        tamper=deepcopy(original)
        tamper[0]["offeringAmount"]="59000000000"
        tamper[0]["treasuryOfferingAnnouncementPressReleaseFileName"]=""
        changes.append(tamper)
        tamper=deepcopy(original)
        tamper[0]["cusip"]=tamper[1]["cusip"]
        tamper[0]["competitiveAuctionCloseDate"]=tamper[1]["competitiveAuctionCloseDate"]
        changes.append(tamper)
        tamper=deepcopy(original)
        tamper[0]["announcementDate"]="2026-11-10T00:00:00"
        changes.append(tamper)
        tamper=deepcopy(original)
        tamper[0]["announcementDate"]="2026-11-09T00:00:00"
        changes.append(tamper)
        tamper=deepcopy(original)
        tamper[0]["competitiveAuctionCloseDate"]="2026-11-09"
        changes.append(tamper)
        tamper=deepcopy(original)
        tamper[0]["competitiveAuctionCloseTime"]="25:77 PM"
        changes.append(tamper)
        for payload in changes:
            with self.assertRaisesRegex(ValueError,"P05_TD"):
                self.parsed(raw=json.dumps(payload).encode())

    def test_reject_wrong_week_bad_json_and_no_trusted_feed(self):
        raw=self.original_bytes()
        for bad in (b"[]",b"<html>forged Treasury</html>",
                    json.dumps({"results":[]}).encode(),raw[:110]):
            with self.assertRaisesRegex(ValueError,"P05_TD"):
                self.parsed(raw=bad)
        for week in ("2026-11-10/2026-11-16","2026-11-09/2026-11-16"):
            with self.assertRaisesRegex(ValueError,"P05_TD_WEEK_INVALID"):
                self.parsed(week=week)
        with self.assertRaisesRegex(ValueError,"P05_TD_FEED_SHAPE_OR_CAPTURE_INVALID"):
            self.parsed(at="2026-11-08T10:00:00")

    def test_raw_issuer_json_sha_parity_cutoff_and_immutable_archive(self):
        raw=self.original_bytes()
        parsed=self.parsed()
        snap={
            **parsed,"captured_at":self.CAPTURE,
            "sha256":hashlib.sha256(raw).hexdigest(),
            "raw_bytes_b64":base64.b64encode(raw).decode(),
        }
        with TemporaryDirectory() as tmp:
            root=Path(tmp);(root/"automation").mkdir()
            kw=dict(state_root=root,week_id=self.W46,
                    source_cutoff="2026-11-08T10:01:00Z",
                    snapshots={},bls_snapshot={"status":"WAIT_BLS_SOURCE"},
                    p05_treasurydirect_snapshot=snap)
            r=_archive_free_forecast_snapshots(**kw)
            self.assertEqual(r["status"],"ARCHIVED_IMMUTABLE")
            saved=json.loads(Path(r["path"]).read_bytes())
            item=saved["providers"]["TREASURYDIRECT_UPCOMING"]
            self.assertEqual(hashlib.sha256(
                base64.b64decode(item["raw_bytes_b64"])).hexdigest(),snap["sha256"])
            self.assertFalse(item["week_calendar_verified"])
            self.assertFalse(item["no_auctions_verified"])
            self.assertEqual((item["announced_in_week"],item["tentative_in_week"]),(6,3))
            self.assertEqual(_archive_free_forecast_snapshots(**kw)["status"],
                             "ALREADY_ARCHIVED_BYTE_IDENTICAL")
            corrupt=deepcopy(snap)
            corrupt["sha256"]="0"*64
            with self.assertRaisesRegex(ValueError,"P05_TD_ARCHIVE_ORIGINAL_SHA_INVALID"):
                _archive_free_forecast_snapshots(**{
                    **kw,"p05_treasurydirect_snapshot":corrupt})
            corrupt=deepcopy(snap)
            corrupt["events"][0]["offering_amount_usd"]=42
            with self.assertRaisesRegex(ValueError,"P05_TD_ARCHIVE_EVENT_PARITY_INVALID"):
                _archive_free_forecast_snapshots(**{
                    **kw,"p05_treasurydirect_snapshot":corrupt})
            corrupt=deepcopy(snap)
            corrupt["captured_at"]="2026-11-08T10:03:00Z"
            with self.assertRaisesRegex(ValueError,"P05_TD_ARCHIVE_FUTURE_CAPTURE"):
                _archive_free_forecast_snapshots(**{
                    **kw,"p05_treasurydirect_snapshot":corrupt})
            corrupt=deepcopy(snap)
            corrupt["source_url"]="https://evil.invalid/auction"
            with self.assertRaisesRegex(ValueError,"P05_TD_ARCHIVE_ORIGIN_OR_WEEK_INVALID"):
                _archive_free_forecast_snapshots(**{
                    **kw,"p05_treasurydirect_snapshot":corrupt})

    def test_wait_archived_as_wait_not_verified_no_auctions(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);(root/"automation").mkdir()
            result=_archive_free_forecast_snapshots(
                state_root=root,week_id=self.W47,
                source_cutoff="2026-11-08T10:01:00Z",
                snapshots={},bls_snapshot={"status":"WAIT_BLS_SOURCE"},
                p05_treasurydirect_snapshot={
                    "status":"WAIT_P05_TREASURYDIRECT_UPCOMING_SOURCE",
                },
            )
            saved=json.loads(Path(result["path"]).read_bytes())
            item=saved["providers"]["TREASURYDIRECT_UPCOMING"]
            self.assertEqual(item["status"],"WAIT_P05_TREASURYDIRECT_UPCOMING_SOURCE")
            self.assertFalse(item["no_auctions_verified"])
            self.assertFalse(item["week_calendar_verified"])


class P05TreasuryNbsOriginalScheduleTests(unittest.TestCase):
    WEEK = "2026-11-09/2026-11-15"

    @staticmethod
    def treasury_fixture():
        body = """
        <html><body><h1>Quarterly Refunding Statement</h1>
        <p>November 4, 2026</p><p>WASHINGTON - The securities are:</p>
        <ul><li>A 3-year note in the amount of $58 billion, maturing November 15, 2029;</li>
        <li>A 10-year note in the amount of $42 billion, maturing November 15, 2036;</li>
        <li>A 30-year bond in the amount of $25 billion, maturing November 15, 2056.</li></ul>
        <p>The 3-year note will be auctioned at 1:00 p.m. ET on Monday, November 9, 2026.</p>
        <p>The 10-year note will be auctioned at 1:00 p.m. ET on Tuesday, November 10, 2026.</p>
        <p>The 30-year bond will be auctioned at 1:00 p.m. ET on Thursday, November 12, 2026.</p>
        """
        return (body+"<p>Original Treasury refunding announcement.</p>"*110
                +"</body></html>").encode()

    @staticmethod
    def nbs_fixture():
        head=["No.", "Content"]+[
            "Jan.", "Feb.", "Mar.", "Apr.", "May", "Jun.",
            "Jul.", "Aug.", "Sep.", "Oct.", "Nov.", "Dec.",
        ]
        def tr(xs):
            return "<tr>"+"".join(f"<td>{x}</td>" for x in xs)+"</tr>"
        def row(num, title):
            annual_2026_cpi_ppi_dates=[
                "9/Fri","11/Wed","9/Mon","10/Fri",
                "11/Mon","10/Wed","9/Thu","9/Sun",
                "9/Wed","14/Wed","9/Mon","9/Wed",
            ]
            return tr([num,title]+annual_2026_cpi_ppi_dates)+tr(["9:30"]*12)
        return (("<html><body><h1>Regular Press Release Calendar of NBS in 2026</h1>"
                 "<p>2025-12-26</p>"+"<p>NBS calendar</p>"*370+"<table>"
                 +tr(head)
                 +row("5","Monthly Report on Consumer Price Index (CPI)")
                 +row("6","Monthly Report on Industrial Producer Price Index")
                 +"</table><p>Notes: 1. The release dates are preliminary and subject to adjustment.</p></body></html>").encode())

    def test_treasury_original_issuer_W46_three_auctions_wib(self):
        r=_parse_p05_treasury_w46(self.treasury_fixture(),week_id=self.WEEK)
        self.assertEqual(r["status"],"TREASURY_W46_3_REFUNDING_AUCTIONS_SUBSET")
        self.assertEqual([x["size_usd_billions"] for x in r["events"]],[58,42,25])
        self.assertEqual([x["release_time_wib"] for x in r["events"]],[
            "2026-11-10T01:00:00+07:00",
            "2026-11-11T01:00:00+07:00",
            "2026-11-13T01:00:00+07:00",
        ])
        self.assertFalse(r["source_complete"])
        self.assertFalse(r["full_treasury_auction_calendar_verified"])
        self.assertFalse(r["weekend_global_inventory_verified"])
        self.assertTrue(all(x["approval_status"]=="DISCOVERED_NOT_M9E_APPROVED"
                            and x["actual"] is None for x in r["events"]))

    def test_treasury_missing_or_false_schedule_never_valid(self):
        body=self.treasury_fixture()
        for bad in (
            body.replace(b"$58 billion",b"$59 billion"),
            body.replace(b"on Monday, November 9",b"on Friday, November 9"),
            body.replace(b"1:00 p.m. ET on Tuesday",b"2:00 p.m. ET on Tuesday"),
            body.replace(b"November 4, 2026",b"November 5, 2026"),
        ):
            with self.assertRaisesRegex(ValueError,"TREASURY"):
                _parse_p05_treasury_w46(bad,week_id=self.WEEK)

    def test_nbs_pit_annual_schedule_w46_inflation(self):
        r=_parse_p05_nbs_w46(self.nbs_fixture(),week_id=self.WEEK)
        self.assertEqual(r["status"],"NBS_W46_CPI_PPI_PRELIMINARY_SUBSET")
        self.assertEqual([e["metric"] for e in r["events"]],["CN_CPI","CN_PPI"])
        self.assertTrue(all(e["scheduled_at_utc"]=="2026-11-09T01:30:00+00:00"
                            and e["release_time_wib"]=="2026-11-09T08:30:00+07:00"
                            for e in r["events"]))
        self.assertTrue(r["schedule_revision_possible"])
        self.assertFalse(r["full_china_macro_calendar_verified"])
        self.assertFalse(r["weekend_global_inventory_verified"])
        self.assertTrue(all(e["actual"] is None and e["consensus"] is None
                            for e in r["events"]))

    def test_nbs_incorrect_november_day_time_or_publisher_fails(self):
        body=self.nbs_fixture()
        for tampered in (
            body.replace(b"9/Mon",b"10/Tue"),
            body.replace(b"9:30",b"10:30"),
            body.replace(b"Nov.",b"Oct."),
            body.replace(b"2025-12-26",b"2026-11-09"),
            body.replace(b"Monthly Report on Consumer Price Index (CPI)",b"Other report"),
        ):
            with self.assertRaisesRegex(ValueError,"NBS"):
                _parse_p05_nbs_w46(tampered,week_id=self.WEEK)

    def test_treasury_only_w46_and_nbs_other_2026_weeks_supported(self):
        with self.assertRaisesRegex(ValueError,"WEEK_NOT_AUDITED"):
            _parse_p05_treasury_w46(
                self.treasury_fixture(),week_id="2026-11-16/2026-11-22"
            )
        with self.assertRaisesRegex(ValueError,"WEEK_NOT_AUDITED"):
            _parse_p05_nbs_w46(
                self.nbs_fixture(),week_id="2026-11-16/2026-11-22"
            )
        nbs=_fetch_p05_official_week_source(
            "2026-11-16/2026-11-22",provider="CHINA_NBS",
        )
        self.assertEqual(nbs["status"],"NBS_2026_CPI_PPI_PRELIMINARY_SUBSET")
        self.assertEqual(nbs["events"],[])
        self.assertFalse(nbs["full_china_macro_calendar_verified"])
        self.assertEqual(_fetch_p05_official_week_source(
            "2026-11-16/2026-11-22",provider="TREASURY_REFUNDING",
        )["status"],"WAIT_P05_TREASURY_REFUNDING_SOURCE")

    def test_nbs_2026_annual_cpi_ppi_future_weeks_and_wib_weekend(self):
        source=self.nbs_fixture()
        cases={
            "2026-11-16/2026-11-22":(0,None,False),
            "2026-11-23/2026-11-29":(0,None,False),
            "2026-11-30/2026-12-06":(0,None,False),
            "2026-12-07/2026-12-13":(2,"2026-12-09T08:30:00+07:00",False),
            "2026-08-03/2026-08-09":(2,"2026-08-09T08:30:00+07:00",True),
        }
        for week,(count,wib_stamp,weekend) in cases.items():
            p=_parse_p05_nbs_2026_inflation_week(source,week_id=week)
            self.assertEqual(p["status"],"NBS_2026_CPI_PPI_PRELIMINARY_SUBSET")
            self.assertEqual(len(p["events"]),count)
            self.assertFalse(p["source_complete"])
            self.assertFalse(p["full_china_macro_calendar_verified"])
            self.assertFalse(p["weekend_global_inventory_verified"])
            self.assertFalse(p["absence_of_other_nbs_events_verified"])
            self.assertTrue(p["schedule_revision_possible"])
            self.assertEqual(p["inflation_subset_no_scheduled_events_in_week"],
                             count==0)
            for event in p["events"]:
                self.assertEqual(event["release_time_wib"],wib_stamp)
                self.assertIs(event["is_weekend_wib"],weekend)
                self.assertIsNone(event["actual"])
                self.assertIsNone(event["consensus"])
                self.assertEqual(event["approval_status"],
                                 "DISCOVERED_NOT_M9E_APPROVED")
            if week.startswith("2026-12-07"):
                self.assertEqual([e["reference_period"] for e in p["events"]],
                                 ["2026-11","2026-11"])

    def test_nbs_2026_annual_publisher_grids_and_wrong_dates_fail_closed(self):
        raw=self.nbs_fixture()
        for altered in (
            raw.replace(b"9/Wed",b"9/Mon"),
            raw.replace(b"9/Sun",b"9/Mon"),
            raw.replace(b"11/Wed",b"33/Wed"),
            raw.replace(b"9:30",b"25:30"),
            raw.replace(b"Dec.",b"Jan."),
            raw.replace(b"2025-12-26",b"2025-12-27"),
            raw.replace(
                b"The release dates are preliminary and subject to adjustment",
                b"Dates are certified and final",
            ),
        ):
            with self.assertRaisesRegex(ValueError,"P05_NBS"):
                _parse_p05_nbs_2026_inflation_week(
                    altered,week_id="2026-12-07/2026-12-13",
                )

    def test_nbs_2026_year_boundary_not_implied_2027_source(self):
        raw=self.nbs_fixture()
        for week in (
            "2026-12-28/2027-01-03",
            "2027-01-04/2027-01-10",
            "2026-11-10/2026-11-16",
            "2026-11-09/2026-11-16",
        ):
            with self.assertRaisesRegex(
                ValueError,"P05_NBS_(ANNUAL_SOURCE_YEAR_UNSUPPORTED|WEEK_INVALID)"
            ):
                _parse_p05_nbs_2026_inflation_week(raw,week_id=week)
        result=_fetch_p05_official_week_source(
            "2026-12-28/2027-01-03",provider="CHINA_NBS",
        )
        self.assertEqual(result["status"],"WAIT_P05_CHINA_NBS_SOURCE")
        self.assertFalse(result["weekend_global_inventory_verified"])

    def test_nbs_2026_future_week_original_sha_and_cutoff_archive(self):
        raw=self.nbs_fixture()
        week="2026-12-07/2026-12-13"
        parsed=_parse_p05_nbs_2026_inflation_week(raw,week_id=week)
        snap={**parsed,
              "captured_at":"2026-11-08T09:00:00Z",
              "sha256":hashlib.sha256(raw).hexdigest(),
              "raw_bytes_b64":base64.b64encode(raw).decode()}
        with TemporaryDirectory() as tmp:
            root=Path(tmp);(root/"automation").mkdir()
            kw=dict(
                state_root=root,week_id=week,
                source_cutoff="2026-11-08T09:01:00Z",
                snapshots={},bls_snapshot={"status":"WAIT_BLS_SOURCE"},
                p05_official_snapshots={"CHINA_NBS":snap},
            )
            result=_archive_free_forecast_snapshots(**kw)
            self.assertEqual(result["status"],"ARCHIVED_IMMUTABLE")
            packet=json.loads(Path(result["path"]).read_bytes())
            entry=packet["providers"]["CHINA_NBS"]
            self.assertEqual(
                hashlib.sha256(base64.b64decode(entry["raw_bytes_b64"])).hexdigest(),
                entry["sha256"],
            )
            self.assertFalse(entry["week_calendar_verified"])
            self.assertFalse(entry["weekend_global_inventory_verified"])
            self.assertEqual(_archive_free_forecast_snapshots(**kw)["status"],
                             "ALREADY_ARCHIVED_BYTE_IDENTICAL")
            wrong=deepcopy(snap)
            wrong["sha256"]="0"*64
            with self.assertRaisesRegex(ValueError,"P05_ARCHIVE_RAW_SHA_INVALID"):
                _archive_free_forecast_snapshots(**{
                    **kw,"p05_official_snapshots":{"CHINA_NBS":wrong},
                })
            wrong=deepcopy(snap)
            wrong["events"][0]["scheduled_at_utc"]="2026-12-10T01:30:00+00:00"
            with self.assertRaisesRegex(ValueError,"P05_ARCHIVE_EVENT_PARITY_INVALID"):
                _archive_free_forecast_snapshots(**{
                    **kw,"p05_official_snapshots":{"CHINA_NBS":wrong},
                })
            wrong=deepcopy(snap)
            wrong["captured_at"]="2026-11-08T09:03:00Z"
            with self.assertRaisesRegex(ValueError,"P05_ARCHIVE_FUTURE_CAPTURE"):
                _archive_free_forecast_snapshots(**{
                    **kw,"p05_official_snapshots":{"CHINA_NBS":wrong},
                })

    def test_nbs_2026_source_no_cpi_ppi_is_not_verified_empty_macro(self):
        parsed=_parse_p05_nbs_2026_inflation_week(
            self.nbs_fixture(),week_id="2026-11-16/2026-11-22",
        )
        self.assertTrue(parsed["inflation_subset_no_scheduled_events_in_week"])
        self.assertEqual(parsed["events"],[])
        self.assertFalse(parsed["absence_of_other_nbs_events_verified"])
        self.assertFalse(parsed["full_china_macro_calendar_verified"])
        self.assertFalse(parsed["source_complete"])
        self.assertFalse(parsed["weekend_global_inventory_verified"])
        self.assertFalse(parsed["m9e_approved"])

    def test_treasury_nbs_original_bytes_archive_parity_fail_closed(self):
        a=self.treasury_fixture();b=self.nbs_fixture()
        def snap(body,fn):
            return {**fn(body,week_id=self.WEEK),
                    "captured_at":"2026-11-08T07:00:00Z",
                    "sha256":hashlib.sha256(body).hexdigest(),
                    "raw_bytes_b64":base64.b64encode(body).decode()}
        sources={"TREASURY_REFUNDING":snap(a,_parse_p05_treasury_w46),
                 "CHINA_NBS":snap(b,_parse_p05_nbs_w46)}
        with TemporaryDirectory() as tmp:
            root=Path(tmp);(root/"automation").mkdir()
            kw=dict(state_root=root,week_id=self.WEEK,
                    source_cutoff="2026-11-08T07:01:00Z",
                    snapshots={},bls_snapshot={"status":"WAIT_BLS_SOURCE"},
                    p05_official_snapshots=sources)
            report=_archive_free_forecast_snapshots(**kw)
            self.assertEqual(report["status"],"ARCHIVED_IMMUTABLE")
            payload=json.loads(Path(report["path"]).read_bytes())
            for key,body in (("TREASURY_REFUNDING",a),("CHINA_NBS",b)):
                self.assertEqual(base64.b64decode(
                    payload["providers"][key]["raw_bytes_b64"]),body)
                self.assertFalse(payload["providers"][key]["week_calendar_verified"])
            self.assertEqual(
                _archive_free_forecast_snapshots(**kw)["status"],
                "ALREADY_ARCHIVED_BYTE_IDENTICAL",
            )
            bad=deepcopy(sources)
            bad["CHINA_NBS"]["sha256"]="0"*64
            with self.assertRaisesRegex(ValueError,"P05_ARCHIVE_RAW_SHA_INVALID"):
                _archive_free_forecast_snapshots(**{**kw,"p05_official_snapshots":bad})
            bad=deepcopy(sources)
            bad["TREASURY_REFUNDING"]["events"][0]["size_usd_billions"]=100
            with self.assertRaisesRegex(ValueError,"P05_ARCHIVE_EVENT_PARITY_INVALID"):
                _archive_free_forecast_snapshots(**{**kw,"p05_official_snapshots":bad})
            bad=deepcopy(sources)
            bad["CHINA_NBS"]["captured_at"]="2026-11-08T07:02:00Z"
            with self.assertRaisesRegex(ValueError,"P05_ARCHIVE_FUTURE_CAPTURE"):
                _archive_free_forecast_snapshots(**{**kw,"p05_official_snapshots":bad})
            bad=deepcopy(sources)
            bad["TREASURY_REFUNDING"]["source_url"]="https://evil.example"
            with self.assertRaisesRegex(ValueError,"P05_ARCHIVE_ORIGIN_OR_WEEK_INVALID"):
                _archive_free_forecast_snapshots(**{**kw,"p05_official_snapshots":bad})

    def test_source_only_not_entire_treasury_nbs_or_weekend_inventory(self):
        for status,body,fn in (
            ("TREASURY_W46_3_REFUNDING_AUCTIONS_SUBSET",self.treasury_fixture(),
             _parse_p05_treasury_w46),
            ("NBS_W46_CPI_PPI_PRELIMINARY_SUBSET",self.nbs_fixture(),
             _parse_p05_nbs_w46),
        ):
            packet=fn(body,week_id=self.WEEK)
            self.assertEqual(packet["status"],status)
            self.assertFalse(packet["source_complete"])
            self.assertFalse(packet["weekend_global_inventory_verified"])
            self.assertEqual(packet["decision_authority"],"NONE")
            self.assertFalse(packet["m9e_approved"])

class P05OriginalGlobalPreWeekContextTests(unittest.TestCase):
    WEEK = "2026-11-09/2026-11-15"
    CASES = {
        "OPEC_PLUS_POLICY": (
            "Saudi Arabia, Russia, Iraq, Kuwait, Kazakhstan, Algeria, and Oman "
            "reaffirm commitment to market stability. "
            "Saudi Arabia, Russia, Iraq, Kuwait, Kazakhstan, Algeria, and Oman "
            "met virtually on 1 November 2026 to discuss oil. "
            "They decided to maintain September 2026 required production for "
            "December 2026 as detailed in the table. "
            "The next meeting will be held on 29 November 2026.",
        ),
        "TREASURY_FINCEN_CRYPTO": (
            "Operation Economic Outcast Severs MEXC Global's Access "
            "to the U.S. Financial System. November 6, 2026. "
            "The Financial Crimes Enforcement Network (FinCEN) issued an order "
            "effectively cutting off MEXC Global's access to the "
            "U.S. financial system.",
        ),
        "TREASURY_OFAC_SANCTIONS": (
            "Operation Economic Outcast Sanctions Eight Canadian Money Services "
            "Businesses Enabling Iranian Regime. November 6, 2026. "
            "Treasury designated eight money services businesses based in Canada "
            "that help Iran and facilitate digital assets.",
        ),
    }

    @classmethod
    def fixture(cls, provider):
        content=cls.CASES[provider]
        return ("<html><body><h1>Official Publisher Statement</h1>"
                +f"<main><p>{content}</p></main>"
                +"<p>Copyright: Official issuer public press.</p>"*250
                +"</body></html>").encode()

    def test_three_real_official_publisher_text_fixtures_are_source_only(self):
        for provider in self.CASES:
            parsed=_parse_p05_global_context(
                self.fixture(provider),week_id=self.WEEK,provider=provider)
            self.assertEqual(parsed["status"],"OFFICIAL_GLOBAL_PREWEEK_CONTEXT_SUBSET")
            self.assertEqual(parsed["source_url"],_P05_GLOBAL_SOURCE_URLS[provider])
            self.assertEqual(len(parsed["events"]),
                             2 if provider=="OPEC_PLUS_POLICY" else 1)
            self.assertEqual(parsed["weekend_global_inventory_status"],"UNVERIFIED")
            self.assertFalse(parsed["weekend_global_inventory_verified"])
            self.assertFalse(parsed["within_week_unplanned_events_checked"])
            self.assertFalse(parsed["source_complete"])
            self.assertFalse(parsed["full_weekly_calendar_verified"])
            self.assertEqual(parsed["decision_authority"],"NONE")
            for item in parsed["events"]:
                self.assertIsNone(item["scheduled_at"])
                self.assertEqual(item["time_precision"],
                                 "OFFICIAL_DATE_ONLY_NO_TIME_ATTESTATION")
                self.assertEqual(item["importance"],"UNASSESSED")
                self.assertFalse(item["m9e_approved"])
                self.assertIsNone(item["actual"])
                self.assertEqual(item["source"],_P05_GLOBAL_SOURCE_URLS[provider])
                self.assertIn(item["official_result_status"],
                              ("VERIFIED","WAIT_OFFICIAL"))

    def test_preweek_opec_and_treasury_results_not_in_w46_calendar(self):
        grouped={}
        for provider in self.CASES:
            grouped[provider]=_parse_p05_global_context(
                self.fixture(provider),week_id=self.WEEK,provider=provider)
        opec=grouped["OPEC_PLUS_POLICY"]["events"]
        self.assertEqual(opec[0]["relation_to_week"],"PRE_WEEK_CONTEXT")
        self.assertEqual(opec[0]["expected_window"],"2026-11-01")
        self.assertTrue(opec[0]["blocking_weekend_event"])
        self.assertEqual(opec[0]["official_result_status"],"VERIFIED")
        self.assertEqual(opec[1]["relation_to_week"],"FUTURE_OUTSIDE_TARGET_WEEK")
        self.assertEqual(opec[1]["expected_window"],"2026-11-29")
        self.assertFalse(opec[1]["blocking_weekend_event"])
        self.assertEqual(opec[1]["official_result_status"],"WAIT_OFFICIAL")
        self.assertEqual(
            grouped["TREASURY_FINCEN_CRYPTO"]["events"][0]["expected_window"],
            "2026-11-06",
        )
        self.assertEqual(
            grouped["TREASURY_OFAC_SANCTIONS"]["events"][0]["expected_window"],
            "2026-11-06",
        )

    def test_wrong_week_or_unknown_publisher_fails_closed(self):
        for provider in self.CASES:
            with self.assertRaisesRegex(ValueError,"WEEK_NOT_AUDITED"):
                _parse_p05_global_context(
                    self.fixture(provider),week_id="2026-11-16/2026-11-22",
                    provider=provider,
                )
            snap=_fetch_p05_global_context_source(
                "2026-11-16/2026-11-22",provider=provider)
            self.assertEqual(snap["status"],"WAIT_P05_"+provider+"_SOURCE")
            self.assertEqual(snap["weekend_global_inventory_status"],"UNVERIFIED")
        with self.assertRaisesRegex(ValueError,"PROVIDER_NOT_APPROVED"):
            _parse_p05_global_context(
                self.fixture("OPEC_PLUS_POLICY"),week_id=self.WEEK,
                provider="UNKNOWN_PUBLIC_SITE",
            )

    def test_false_official_content_and_hidden_injection_fail_closed(self):
        targets={
            "OPEC_PLUS_POLICY": (
                "next meeting will be held on 29 November 2026",
                "next meeting will be held on 8 November 2026",
            ),
            "TREASURY_FINCEN_CRYPTO": (
                "November 6, 2026", "November 8, 2026",
            ),
            "TREASURY_OFAC_SANCTIONS": (
                "designated eight money services businesses based in Canada",
                "designated nine money services businesses based in Canada",
            ),
        }
        for provider, (old, replacement) in targets.items():
            original=self.fixture(provider)
            altered=original.replace(old.encode(),replacement.encode())
            with self.assertRaisesRegex(ValueError,"STATEMENT_MISMATCH"):
                _parse_p05_global_context(
                    altered,week_id=self.WEEK,provider=provider,
                )
            # Reintroducing the exact phrase only into JS or comments never
            # substitutes for an original visible publisher statement.
            spoofed=altered.replace(b"</body>",
                b"<script>"+old.encode()+b"</script><!--"+old.encode()
                +b"--></body>")
            with self.assertRaisesRegex(ValueError,"STATEMENT_MISMATCH"):
                _parse_p05_global_context(
                    spoofed,week_id=self.WEEK,provider=provider,
                )

    def test_immutable_original_sha_cutoff_event_replay_parity(self):
        sources={}
        for provider in self.CASES:
            raw=self.fixture(provider)
            stamp="2026-11-08T07:00:00Z"
            parsed=_parse_p05_global_context(raw,week_id=self.WEEK,
                                              provider=provider)
            sources[provider]={
                **parsed,"captured_at":stamp,
                "events":[{**e,"retrieved_at":stamp}
                          for e in parsed["events"]],
                "sha256":hashlib.sha256(raw).hexdigest(),
                "raw_bytes_b64":base64.b64encode(raw).decode(),
            }
        with TemporaryDirectory() as tmp:
            root=Path(tmp);(root/"automation").mkdir(mode=0o700)
            base=dict(state_root=root,week_id=self.WEEK,
                      source_cutoff="2026-11-08T07:01:00Z",
                      snapshots={},bls_snapshot={"status":"WAIT_BLS_SOURCE"},
                      p05_global_snapshots=sources)
            archived=_archive_free_forecast_snapshots(**base)
            self.assertEqual(archived["status"],"ARCHIVED_IMMUTABLE")
            doc=json.loads(Path(archived["path"]).read_bytes())
            for key,snap in sources.items():
                self.assertEqual(
                    hashlib.sha256(base64.b64decode(
                        doc["providers"][key]["raw_bytes_b64"])).hexdigest(),
                    snap["sha256"],
                )
                self.assertEqual(
                    doc["providers"][key]["weekend_global_inventory_status"],
                    "UNVERIFIED",
                )
            self.assertEqual(
                _archive_free_forecast_snapshots(**base)["status"],
                "ALREADY_ARCHIVED_BYTE_IDENTICAL",
            )
            bad=deepcopy(sources)
            bad["OPEC_PLUS_POLICY"]["sha256"]="0"*64
            with self.assertRaisesRegex(ValueError,"ORIGINAL_SHA_INVALID"):
                _archive_free_forecast_snapshots(
                    **{**base,"p05_global_snapshots":bad})
            bad=deepcopy(sources)
            bad["TREASURY_FINCEN_CRYPTO"]["events"][0][
                "official_result_status"]="WAIT_OFFICIAL"
            with self.assertRaisesRegex(ValueError,"EVENT_PARITY_INVALID"):
                _archive_free_forecast_snapshots(
                    **{**base,"p05_global_snapshots":bad})
            bad=deepcopy(sources)
            bad["TREASURY_OFAC_SANCTIONS"]["captured_at"] = (
                "2026-11-08T07:02:00Z"
            )
            with self.assertRaisesRegex(ValueError,"FUTURE_CAPTURE"):
                _archive_free_forecast_snapshots(
                    **{**base,"p05_global_snapshots":bad})
            bad=deepcopy(sources)
            bad["OPEC_PLUS_POLICY"]["source_url"]="https://unknown.example"
            with self.assertRaisesRegex(ValueError,"ORIGIN_OR_WEEK_INVALID"):
                _archive_free_forecast_snapshots(
                    **{**base,"p05_global_snapshots":bad})

    def test_wait_sources_never_claim_sweep_verified_or_empty(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);(root/"automation").mkdir(mode=0o700)
            result=_archive_free_forecast_snapshots(
                state_root=root,week_id=self.WEEK,
                source_cutoff="2026-11-08T07:01:00Z",
                snapshots={},bls_snapshot={"status":"WAIT_BLS_SOURCE"},
                p05_global_snapshots={
                    "OPEC_PLUS_POLICY":{"status":"WAIT_P05_OPEC_PLUS_POLICY_SOURCE"},
                },
            )
            archived=json.loads(Path(result["path"]).read_bytes())
            self.assertEqual(archived["providers"]["OPEC_PLUS_POLICY"][
                "weekend_global_inventory_status"],"UNVERIFIED")
            self.assertFalse(archived["calendar_complete"])
            self.assertFalse(archived["m9b_published"])


class FreeCalendarConsensusSourcePreviewTests(unittest.TestCase):
    """M9B source-only external proxy evidence, never consensus/READY owner."""

    @staticmethod
    def _snapshots():
        bq = [
            {"name":"CPI m/m","time":"2026-11-10T13:30:00Z",
             "period":"2026-10-01T00:00:00Z","forecast":0.5,
             "countryCode":"US","unit":"percent","source":"mql5"},
            {"name":"Core CPI m/m","time":"2026-11-10T13:30:00Z",
             "period":"2026-10-01T00:00:00Z","forecast":0.2,
             "countryCode":"US"},
            {"name":"Core CPI n.s.a. m/m","time":"2026-11-10T13:30:00Z",
             "period":"2026-10-01T00:00:00Z","forecast":0.8,
             "countryCode":"US"},
            {"name":"PPI m/m","time":"2026-11-13T13:30:00Z",
             "period":"2026-10-01T00:00:00Z","forecast":0.4,
             "countryCode":"US"},
            {"name":"Initial Jobless Claims","time":"2026-11-12T13:30:00Z",
             "period":"2026-11-07T00:00:00Z","forecast":None,
             "countryCode":"US"},
        ]
        smt = {"generated_at":"2026-11-07T14:59:00Z", "events":[
            {"title":"Consumer Price Index MoM","time":"2026-11-10T13:30:00Z",
             "period":"2026-10","forecast":"0.3%","currency":"USD"},
            {"title":"Consumer Price Index ex Food & Energy MoM","time":"2026-11-10T13:30:00Z",
             "period":"2026-10","forecast":"0.2%","currency":"USD"},
            {"title":"Producer Price Index MoM","time":"2026-11-13T13:30:00Z",
             "period":"2026-10","forecast":"0.4%","currency":"USD"},
            {"title":"Initial Jobless Claims","time":"2026-11-12T13:30:00Z",
             "period":"2026-11","forecast":"195K","currency":"USD"},
            {"title":"CPI m/m","time":"2026-11-10T13:30:00Z",
             "period":"2026-10","forecast":"12%","currency":"EUR"},
        ]}
        source = {
            "BIQUOTE":{"source_url":"https://biquote.io/api/calendar",
                       "captured_at":"2026-11-07T15:00:01Z",
                       "payload":bq},
            "SHOWMYTRADES":{"source_url":"https://showmytrades.com/api/public/calendar/v1",
                            "captured_at":"2026-11-07T15:00:02Z",
                            "payload":smt},
        }
        for entry in source.values():
            FreeCalendarConsensusSourcePreviewTests._reseal(entry)
        return source

    @staticmethod
    def _reseal(entry):
        raw=json.dumps(entry["payload"],sort_keys=True,separators=(",",":")).encode()
        entry["sha256"]=hashlib.sha256(raw).hexdigest()
        entry["raw_bytes_b64"]=base64.b64encode(raw).decode()

    def _preview(self, snapshots=None, calendar=None):
        return build_free_forecast_evidence(
            week_id="2026-11-09/2026-11-15",
            cutoff_at=datetime(2026,11,7,15,1,tzinfo=UTC),
            provider_snapshots=snapshots if snapshots is not None else self._snapshots(),
            official_calendar_events=calendar or [],
        )

    def test_cpi_conflict_and_claims_fallback_without_consensus_upgrade(self):
        preview=self._preview()
        self.assertEqual(preview["status"],"PARTIAL")
        self.assertFalse(preview["consensus_verified"])
        self.assertFalse(preview["m9b_calendar_promotion"])
        self.assertEqual(len(preview["conflicts"]),1)
        self.assertEqual(preview["conflicts"][0]["metric"],"CPI_MOM")
        self.assertEqual(preview["conflicts"][0]["values"],["0.3","0.5"])
        items={x["metric"]:x for x in preview["items"]}
        self.assertEqual(items["CPI_MOM"]["status"],"FORECAST_CONFLICT")
        self.assertEqual(items["CPI_MOM"]["survey_consensus"],None)
        self.assertEqual(items["CORE_CPI_MOM"]["status"],"FORECAST_PROXY_SINGLE_OR_SHARED_UPSTREAM")
        self.assertEqual(items["INITIAL_JOBLESS_CLAIMS"]["observations"][-1]["normalized_forecast"],"195")
        self.assertEqual(items["PPI_MOM"]["observations"][-1]["normalized_forecast"],"0.4")
        self.assertTrue(all(x["official_schedule_status"]=="OFFICIAL_SCHEDULE_UNVERIFIED" for x in preview["items"]))
        self.assertEqual(preview["decision_authority"],"NONE")

    def test_official_bls_exact_schedule_match_does_not_verify_forecast(self):
        cal=[{"event_name":"Consumer Price Index","verification_status":"VERIFIED",
              "source_schedule":"https://www.bls.gov/schedule/news_release/bls.ics",
              "scheduled_at_utc":"2026-11-10T13:30:00Z"}]
        p=self._preview(calendar=cal)
        row=next(x for x in p["items"] if x["metric"]=="CPI_MOM")
        self.assertEqual(row["official_schedule_status"],"OFFICIAL_SCHEDULE_MATCHED")
        self.assertEqual(row["status"],"FORECAST_CONFLICT")
        self.assertIsNone(row["forecast_for_canonical_baseline"])

    def test_official_spoofed_host_or_mismatched_clock_never_matches(self):
        fake=[{"event_name":"Consumer Price Index","verification_status":"VERIFIED",
               "source_schedule":"https://bls.gov.evil.example/calendar",
               "scheduled_at_utc":"2026-11-10T13:30:00Z"}]
        wrong=[{**fake[0],"source_schedule":"https://www.bls.gov/schedule/news_release/bls.ics",
               "scheduled_at_utc":"2026-11-10T14:30:00Z"}]
        self.assertEqual(self._preview(calendar=fake)["items"][1]["official_schedule_status"],
                         "OFFICIAL_SCHEDULE_UNVERIFIED")
        c=next(x for x in self._preview(calendar=wrong)["items"] if x["metric"]=="CPI_MOM")
        self.assertEqual(c["official_schedule_status"],"OFFICIAL_SCHEDULE_MISMATCH")

    def test_backdated_source_or_provider_timestamp_fails_closed(self):
        a=self._snapshots()
        with self.assertRaisesRegex(MacroWeeklySourceValidationError,"FUTURE_OR_MISSING_CAPTURE"):
            x=deepcopy(a)
            x["BIQUOTE"]["captured_at"]="2026-11-07T16:00:00Z"
            self._preview(x)
        with self.assertRaisesRegex(MacroWeeklySourceValidationError,"FUTURE_PROVIDER_TIMESTAMP"):
            x=deepcopy(a)
            x["SHOWMYTRADES"]["payload"]["generated_at"]="2026-11-08T00:00:00Z"
            self._reseal(x["SHOWMYTRADES"])
            self._preview(x)
        with self.assertRaisesRegex(MacroWeeklySourceValidationError,"ORIGIN_INVALID"):
            x=deepcopy(a)
            x["BIQUOTE"]["source_url"]="https://biquote.io.attacker.test/api/calendar"
            self._preview(x)

    def test_provider_missing_or_duplicates_cannot_fake_complete(self):
        a=self._snapshots()
        a["BIQUOTE"]={"status":"WAIT_SOURCE","error_type":"HTTPError"}
        p=self._preview(a)
        self.assertEqual(p["status"],"PARTIAL")
        self.assertEqual(p["providers"][0]["status"],"WAIT_SOURCE")
        self.assertEqual(p["conflicts"],[])
        p=self._preview({"BIQUOTE":{"status":"WAIT_SOURCE"},
                         "SHOWMYTRADES":{"status":"WAIT_SOURCE"}})
        self.assertEqual(p["status"],"REQUIRES_EXTERNAL_VERIFICATION")
        a=self._snapshots()
        a["BIQUOTE"]["payload"].append(deepcopy(a["BIQUOTE"]["payload"][0]))
        self._reseal(a["BIQUOTE"])
        row=next(x for x in self._preview(a)["items"] if x["metric"]=="CPI_MOM")
        self.assertEqual(row["status"],"DUPLICATE_PROVIDER_EVENT")
        self.assertTrue(any(v.get("duplicate_provider_event") for v in row["observations"]))

    def test_p04_preview_requires_original_bytes_even_without_archive_flag(self):
        source=self._snapshots()
        del source["BIQUOTE"]["raw_bytes_b64"]
        with self.assertRaisesRegex(MacroWeeklySourceValidationError,"ORIGINAL_SHA_MISMATCH"):
            self._preview(source)

    def test_p04_original_calendar_bytes_sha_and_payload_are_bound(self):
        source=self._snapshots()
        source["BIQUOTE"]["sha256"]="0"*64
        with self.assertRaisesRegex(MacroWeeklySourceValidationError,"ORIGINAL_SHA_MISMATCH"):
            self._preview(source)
        source=self._snapshots()
        source["SHOWMYTRADES"]["payload"]["events"][0]["forecast"]="99.9%"
        with self.assertRaisesRegex(MacroWeeklySourceValidationError,"ORIGINAL_PAYLOAD_MISMATCH"):
            self._preview(source)
        source=self._snapshots()
        source["SHOWMYTRADES"]["raw_bytes_b64"]="$INVALID-B64$"
        with self.assertRaisesRegex(MacroWeeklySourceValidationError,"ORIGINAL_BYTES_INVALID"):
            self._preview(source)

    def test_p04_only_exact_calendar_endpoint_admitted(self):
        source=self._snapshots()
        source["BIQUOTE"]["source_url"]="https://biquote.io/api/evil"
        with self.assertRaisesRegex(MacroWeeklySourceValidationError,"ORIGIN_INVALID"):
            self._preview(source)

    def test_p04_source_generated_timestamp_after_capture_is_invalid(self):
        source=self._snapshots()
        source["SHOWMYTRADES"]["payload"]["generated_at"]="2026-11-07T15:00:30Z"
        self._reseal(source["SHOWMYTRADES"])
        with self.assertRaisesRegex(MacroWeeklySourceValidationError,"FUTURE_PROVIDER_TIMESTAMP"):
            self._preview(source)

    def test_p04_verified_original_bytes_still_only_partial_consensus(self):
        result=self._preview()
        for provider in result["providers"]:
            self.assertTrue(provider["original_bytes_sha256_verified"])
            self.assertFalse(provider["independent_survey_group_verified"])
            self.assertIsNone(provider["survey_as_of"])
        self.assertFalse(result["consensus_verified"])
        self.assertEqual(result["status"],"PARTIAL")

    def test_actual_existing_m9b_packet_never_promotes_external_proxy(self):
        preview=self._preview()
        packet=build_weekly_source_packet(
            week_id="2026-11-09/2026-11-15",
            generated_at="2026-11-07T15:01:00Z",
            consensus_nowcast_inputs=preview,
            weekend_events=[],
        )
        self.assertEqual(packet["completeness"]["section_status"]["consensus_nowcast_inputs"],"PARTIAL")
        self.assertNotEqual(packet["completeness"]["gate_status"],"READY_FOR_REASONING")
        self.assertEqual(packet["consensus_nowcast_inputs"]["conflicts"][0]["metric"],"CPI_MOM")
        self.assertTrue(validate_weekly_source_packet(packet,require_content_hash=True))
        self.assertEqual(packet["authority"]["decision_authority"],"NONE")

    @staticmethod
    def _archive_fixture():
        bq=[{"name":"CPI m/m","time":"2026-11-10T13:30:00Z",
             "countryCode":"US","forecast":0.5,"period":"2026-10"}]
        smt={"generated_at":"2026-11-07T15:00:00Z","events":[
            {"title":"Consumer Price Index MoM","time":"2026-11-10T13:30:00Z",
             "currency":"USD","forecast":"0.3%","period":"2026-10"}]}
        def snap(url,body):
            raw=json.dumps(body,separators=(",",":"),sort_keys=True).encode()
            return {"source_url":url,"captured_at":"2026-11-07T15:01:00Z",
                    "sha256":hashlib.sha256(raw).hexdigest(),
                    "raw_bytes_b64":base64.b64encode(raw).decode(),"payload":body}
        raw=("\r\n".join([
            "BEGIN:VCALENDAR","PRODID:-//Department of Labor//Bureau of Labor Statistics//EN",
            "VERSION:2.0","BEGIN:VEVENT","UID:cpi-20261110",
            "DTSTART;TZID=US-Eastern:20261110T083000",
            "SUMMARY:Consumer Price Index","END:VEVENT",
            "END:VCALENDAR","",
        ])).encode()
        return {
            "BIQUOTE":snap("https://biquote.io/api/calendar",bq),
            "SHOWMYTRADES":snap("https://showmytrades.com/api/public/calendar/v1",smt),
        }, {
            "status":"BLS_OFFICIAL_ICS_SUBSET",
            "source_url":"https://www.bls.gov/schedule/news_release/bls.ics",
            "captured_at":"2026-11-07T15:01:01Z",
            "sha256":hashlib.sha256(raw).hexdigest(),
            "raw_bytes_b64":base64.b64encode(raw).decode(),
        }, raw

    def test_raw_provider_snapshot_archive_is_immutable_and_replayable(self):
        snapshots,bls,_=self._archive_fixture()
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"automation").mkdir(mode=0o700)
            params=dict(
                state_root=root,week_id="2026-11-09/2026-11-15",
                source_cutoff="2026-11-07T15:02:00Z",
                snapshots=snapshots,bls_snapshot=bls,
            )
            one=_archive_free_forecast_snapshots(**params)
            self.assertEqual(one["status"],"ARCHIVED_IMMUTABLE")
            path=Path(one["path"])
            body=path.read_bytes()
            self.assertEqual(hashlib.sha256(body).hexdigest(),one["sha256"])
            archived=json.loads(body)
            self.assertEqual(sorted(archived["providers"]),["BIQUOTE","BLS","SHOWMYTRADES"])
            self.assertFalse(archived["m9b_published"])
            for info in archived["providers"].values():
                self.assertEqual(hashlib.sha256(
                    base64.b64decode(info["raw_bytes_b64"])
                ).hexdigest(),info["sha256"])
            self.assertEqual(path.stat().st_mode & 0o777,0o600)
            self.assertEqual(path.parent.stat().st_mode & 0o777,0o700)
            two=_archive_free_forecast_snapshots(**params)
            self.assertEqual(two["status"],"ALREADY_ARCHIVED_BYTE_IDENTICAL")
            self.assertEqual(path.read_bytes(),body)
            self.assertEqual(len(list(path.parent.iterdir())),1)

    def test_raw_provider_archive_rejects_corrupt_hash_future_and_symlink(self):
        snapshots,bls,_=self._archive_fixture()
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"automation").mkdir(mode=0o700)
            params=dict(
                state_root=root,week_id="2026-11-09/2026-11-15",
                source_cutoff="2026-11-07T15:02:00Z",
                snapshots=snapshots,bls_snapshot=bls,
            )
            bad=deepcopy(snapshots)
            bad["BIQUOTE"]["sha256"]="0"*64
            with self.assertRaisesRegex(ValueError,"PROVIDER_SHA_MISMATCH"):
                _archive_free_forecast_snapshots(**{**params,"snapshots":bad})
            bad=deepcopy(snapshots)
            bad["BIQUOTE"]["captured_at"]="2026-11-08T02:00:00Z"
            with self.assertRaisesRegex(ValueError,"FUTURE_PROVIDER"):
                _archive_free_forecast_snapshots(**{**params,"snapshots":bad})
            bad_bls=deepcopy(bls)
            bad_bls["raw_bytes_b64"]=base64.b64encode(b"tampered").decode()
            with self.assertRaisesRegex(ValueError,"BLS_SHA_MISMATCH"):
                _archive_free_forecast_snapshots(**{**params,"bls_snapshot":bad_bls})
            with TemporaryDirectory() as target:
                (root/"automation"/"m9b_free_forecast_snapshots_v1").symlink_to(
                    target,target_is_directory=True)
                with self.assertRaisesRegex(ValueError,"SYMLINK_FORBIDDEN"):
                    _archive_free_forecast_snapshots(**params)


    def test_official_bls_source_subset_admits_only_partial_calendar_into_m9b(self):
        _snapshots,bls,raw=self._archive_fixture()
        with patch(
            "scripts.spot_v4_macro_weekly_source_packet_v1._fetch_primary_official",
            return_value=raw,
        ):
            snapshot=_fetch_official_bls_snapshot("2026-11-09/2026-11-15")
        # Fixed historical fixture timestamp: packet test cutoff predates actual test run.
        snapshot["captured_at"]="2026-11-07T15:01:01Z"
        events=_project_bls_official_subset_to_m9b(snapshot=snapshot)
        self.assertEqual(len(events),1)
        self.assertEqual(events[0]["event_name"],"Consumer Price Index")
        self.assertEqual(events[0]["verification_status"],"PARTIAL")
        self.assertFalse(events[0]["weekly_inventory_verified"])
        self.assertIsNone(events[0]["consensus"])
        self.assertIsNone(events[0]["actual"])
        preview=self._preview(calendar=[
            {**ev,"verification_status":"VERIFIED"} for ev in events
        ])
        self.assertEqual(next(x for x in preview["items"] if x["metric"]=="CPI_MOM")[
            "official_schedule_status"],"OFFICIAL_SCHEDULE_MATCHED")
        packet=build_weekly_source_packet(
            week_id="2026-11-09/2026-11-15",
            generated_at="2026-11-07T15:01:30Z",
            calendar_events=events,consensus_nowcast_inputs=preview,
            weekend_events=[],
        )
        self.assertEqual(packet["weekly_calendar"]["status"],"PARTIAL")
        self.assertEqual(len(packet["weekly_calendar"]["events"]),1)
        self.assertEqual(packet["completeness"]["section_status"]["consensus_nowcast_inputs"],"PARTIAL")
        self.assertNotEqual(packet["completeness"]["gate_status"],"READY_FOR_REASONING")
        self.assertEqual(packet["authority"]["decision_authority"],"NONE")
        self.assertTrue(validate_weekly_source_packet(packet,require_content_hash=True))

    def test_unavailable_or_unapproved_bls_cannot_enter_packet_calendar(self):
        self.assertEqual(_project_bls_official_subset_to_m9b(
            snapshot={"status":"WAIT_BLS_SOURCE"}),[])
        _snaps, bls, raw=self._archive_fixture()
        with patch(
            "scripts.spot_v4_macro_weekly_source_packet_v1._fetch_primary_official",
            return_value=raw,
        ):
            snapshot=_fetch_official_bls_snapshot("2026-11-09/2026-11-15")
        snapshot["events"][0]["approval_status"]="M9E_APPROVED"
        with self.assertRaisesRegex(ValueError,"SOURCE_OR_APPROVAL_INVALID"):
            _project_bls_official_subset_to_m9b(snapshot=snapshot)
        snapshot["events"][0]["approval_status"]="PRIMARY_DISCOVERED_NOT_M9E_APPROVED"
        snapshot["events"][0]["source_url"]="https://bls.gov.attacker.example/"
        with self.assertRaisesRegex(ValueError,"SOURCE_OR_APPROVAL_INVALID"):
            _project_bls_official_subset_to_m9b(snapshot=snapshot)

    def test_official_bls_source_byte_proof_and_fail_closed(self):
        _snaps,_bls,raw=self._archive_fixture()
        with patch(
            "scripts.spot_v4_macro_weekly_source_packet_v1._fetch_primary_official",
            return_value=raw,
        ) as fetch:
            result=_fetch_official_bls_snapshot("2026-11-09/2026-11-15")
        fetch.assert_called_once_with(
            "https://www.bls.gov/schedule/news_release/bls.ics")
        self.assertEqual(result["status"],"BLS_OFFICIAL_ICS_SUBSET")
        self.assertEqual(result["sha256"],hashlib.sha256(raw).hexdigest())
        self.assertEqual(result["events"][0]["event_name"],"Consumer Price Index")
        with patch(
            "scripts.spot_v4_macro_weekly_source_packet_v1._fetch_primary_official",
            return_value=b"<html>403</html>",
        ):
            bad=_fetch_official_bls_snapshot("2026-11-09/2026-11-15")
        self.assertEqual(bad["status"],"WAIT_BLS_SOURCE")
        self.assertNotIn("events",bad)

    def test_preview_publish_and_backdate_blocked_before_http(self):
        for extra in (["--publish"],["--output","/tmp/forbidden.json"],
                      ["--generated-at","2026-11-01T00:00:00Z"]):
            args=["spot_v4_macro_weekly_source_packet_v1.py",
                  "--week-id","2026-11-09/2026-11-15","--free-consensus-preview",*extra]
            with patch("sys.argv",args), patch("sys.stderr",StringIO()), patch(
                 "scripts.spot_v4_macro_weekly_source_packet_v1._fetch_free_calendar_snapshots"
            ) as fetch:
                with self.assertRaises(SystemExit):
                    m9b_cli_main()
                fetch.assert_not_called()


class P05CensusOriginalAnnualCalendarPreviewTests(unittest.TestCase):
    WEEK = "2026-11-09/2026-11-15"
    URL = "https://www.census.gov/economic-indicators/calendar-listview-2026.html"

    @staticmethod
    def _original_html():
        # Existing Census annual parser requires the real table's 4 header
        # columns and sufficient annual rows; fixture is fully synthetic.
        rows = [
            "<tr><th>Indicator</th><th>Release Date</th>"
            "<th>Time</th><th>Period Covered</th></tr>"
        ]
        for day in range(1, 15):
            rows.append(
                "<tr><td>Outside W46</td><td>January %d, 2026</td>"
                "<td>10:00 AM</td><td>December 2025</td></tr>" % day
            )
        rows += [
            "<tr><td>Monthly Wholesale Trade: Sales and Inventories</td>"
            "<td>November 9, 2026</td><td>10:00 AM</td>"
            "<td>September 2026</td></tr>",
            "<tr><td>Business Formation Statistics</td>"
            "<td>November 12, 2026</td><td>10:00 AM</td>"
            "<td>October 2026</td></tr>",
        ]
        return ("<html><body><table>" + "".join(rows) +
                "</table></body></html>").encode("utf-8")

    def _snap(self):
        raw = self._original_html()
        with patch(
            "scripts.spot_v4_macro_weekly_source_packet_v1.fetch_census_schedule",
            return_value=raw,
        ):
            snap = _fetch_census_official_week_snapshot(self.WEEK)
        self.assertEqual(snap["status"], "CENSUS_OFFICIAL_SCHEDULE_SUBSET")
        self.assertEqual(snap["sha256"], hashlib.sha256(raw).hexdigest())
        snap["captured_at"] = "2026-11-08T11:40:00Z"
        return snap

    def test_w46_two_census_events_causal_partial_and_no_trading_authority(self):
        snap = self._snap()
        rows = _project_census_official_subset_to_m9b(
            snapshot=snap, week_id=self.WEEK,
        )
        self.assertEqual(len(rows), 2)
        self.assertEqual(
            [row["scheduled_at_utc"] for row in rows],
            ["2026-11-09T15:00:00+00:00", "2026-11-12T15:00:00+00:00"],
        )
        self.assertEqual(rows[0]["release_time_wib"],
                         "2026-11-09T22:00:00+07:00")
        for row in rows:
            self.assertEqual(row["verification_status"], "PARTIAL")
            self.assertEqual(row["importance"], "UNASSESSED")
            self.assertIsNone(row["consensus"])
            self.assertIsNone(row["actual"])
            self.assertIs(row["weekly_inventory_verified"], False)
        packet = build_weekly_source_packet(
            week_id=self.WEEK, generated_at="2026-11-08T11:45:00Z",
            calendar_events=rows,
        )
        self.assertEqual(packet["weekly_calendar"]["status"], "PARTIAL")
        self.assertNotEqual(packet["completeness"]["gate_status"],
                            "READY_FOR_REASONING")
        self.assertTrue(validate_weekly_source_packet(
            packet, require_content_hash=True,
        ))

    def test_census_broken_source_fails_wait_without_empty_event_claim(self):
        with patch(
            "scripts.spot_v4_macro_weekly_source_packet_v1.fetch_census_schedule",
            return_value=b"<html>HTTP 200 but no calendar</html>",
        ):
            snap = _fetch_census_official_week_snapshot(self.WEEK)
        self.assertEqual(snap["status"], "WAIT_CENSUS_ORIGINAL_SOURCE")
        self.assertNotIn("events", snap)
        self.assertEqual(_project_census_official_subset_to_m9b(
            snapshot=snap, week_id=self.WEEK,
        ), [])

    def test_census_wrong_origin_week_unapproved_event_and_duplicate_rejected(self):
        snap = self._snap()
        for field, value in [
            ("source_url", "https://www.census.gov.evil.example/calendar"),
            ("week_id", "2026-11-16/2026-11-22"),
            ("sha256", "x"*64),
        ]:
            bad = deepcopy(snap)
            bad[field] = value
            with self.assertRaisesRegex(ValueError,
                                        "M9B_CENSUS_SUBSET_PROVENANCE_INVALID"):
                _project_census_official_subset_to_m9b(
                    snapshot=bad, week_id=self.WEEK,
                )
        bad = deepcopy(snap)
        bad["events"][0]["actual"] = 1.1
        with self.assertRaisesRegex(ValueError, "EVENT_UNTRUSTED"):
            _project_census_official_subset_to_m9b(
                snapshot=bad, week_id=self.WEEK,
            )
        bad = deepcopy(snap)
        bad["events"].append(deepcopy(bad["events"][0]))
        with self.assertRaisesRegex(ValueError, "DUPLICATE_EVENT"):
            _project_census_official_subset_to_m9b(
                snapshot=bad, week_id=self.WEEK,
            )

    def test_census_archive_revalidates_raw_bytes_parity_and_cutoff(self):
        snap = self._snap()
        with TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "automation").mkdir(mode=0o700)
            args = dict(state_root=root, week_id=self.WEEK,
                        source_cutoff="2026-11-08T11:41:00Z",
                        snapshots={}, bls_snapshot={"status": "WAIT_BLS_SOURCE"},
                        census_snapshot=snap)
            archived = _archive_free_forecast_snapshots(**args)
            self.assertEqual(archived["status"], "ARCHIVED_IMMUTABLE")
            body = json.loads(Path(archived["path"]).read_bytes())
            row = body["providers"]["CENSUS"]
            self.assertEqual(row["source_url"], self.URL)
            self.assertEqual(hashlib.sha256(base64.b64decode(
                row["raw_bytes_b64"])).hexdigest(), row["sha256"])
            self.assertIs(row["full_us_calendar_verified"], False)
            self.assertIs(row["m9e_approved"], False)
            self.assertFalse(body["calendar_complete"])
            self.assertFalse(body["survey_consensus_verified"])
        with TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "automation").mkdir(mode=0o700)
            cases = [
                ("SHA_INVALID", "sha256", "0"*64),
                ("EVENT_PARITY_INVALID", "events", []),
                ("FUTURE_CAPTURE", "captured_at", "2026-11-08T11:50:00Z"),
                ("ORIGIN_OR_WEEK_INVALID", "source_url",
                 "https://census.gov.attacker.example/"),
            ]
            for code, key, value in cases:
                bad = deepcopy(snap)
                bad[key] = value
                with self.assertRaisesRegex(ValueError, code):
                    _archive_free_forecast_snapshots(**{
                        **args, "state_root": root, "census_snapshot": bad,
                    })
            self.assertEqual(list(
                (root / "automation" / "m9b_free_forecast_snapshots_v1").glob("*.json")
            ), [])


class P05NYFedOwnOriginalCalendarSafetyTests(unittest.TestCase):
    WEEK = "2026-11-09/2026-11-15"
    URL = "https://www.newyorkfed.org/research/calendars/i-nov26.html"

    @staticmethod
    def fixture():
        # Source's native weekday grid; independent, entirely synthetic bytes.
        from datetime import timedelta
        days = []
        for n in range(1, 31):
            d = date(2026, 11, n)
            if d.weekday() >= 5:
                continue
            row = {
                9: [("Survey of Consumer Expectations", "11:00",
                     "https://www.newyorkfed.org/microeconomics/calendar.html")],
                10: [("Consumer Credit Panel", "11:00",
                      "https://www.newyorkfed.org/microeconomics/calendar.html")],
                13: [("New York Fed Staff Nowcast", "12:45",
                      "https://www.newyorkfed.org/research/policy/nowcast#/nowcast")],
            }.get(n, [])
            fragments = "".join(
                f'<a href="{uri}" target="_NEW">{name}</a>'
                f'<br/>({clock})<br/><br/>'
                for name, clock, uri in row
            )
            inner = (f'<br/><br/><span class="ts-accordion-content">'
                     f'{fragments}</span>') if fragments else ""
            days.append(
                f'<td width="104" height="80" class="somatdR dirColL">'
                f'<div>{n:02d}{inner}</div></td>'
            )
        html = (
            "<html><title>Economic Indicators Calendar - November 2026</title>"
            "<body>" + "<p>Official monthly economic calendar details.</p>"*950
            + "<table><tr>" + "</tr><tr>".join(days) + "</tr></table>"
            + "</body></html>"
        )
        return html.encode("utf-8")

    def snapshot(self):
        raw = self.fixture()
        parsed = _parse_nyfed_own_week(raw, week_id=self.WEEK)
        parsed.update({
            "sha256": hashlib.sha256(raw).hexdigest(),
            "captured_at": "2026-11-08T12:18:00Z",
            "raw_bytes_b64": base64.b64encode(raw).decode(),
        })
        return parsed

    def test_original_nyfed_three_own_events_causal_utc_wib(self):
        snap = self.snapshot()
        self.assertEqual(snap["status"], "NYFED_OWN_RELEASE_CALENDAR_SUBSET")
        self.assertEqual(len(snap["events"]), 3)
        self.assertEqual(
            [e["scheduled_at_utc"] for e in snap["events"]],
            ["2026-11-09T16:00:00+00:00",
             "2026-11-10T16:00:00+00:00",
             "2026-11-13T17:45:00+00:00"],
        )
        self.assertEqual(snap["events"][2]["release_time_wib"],
                         "2026-11-14T00:45:00+07:00")
        self.assertEqual([e["is_weekend_wib"] for e in snap["events"]],
                         [False, False, True])
        self.assertTrue(all(e["consensus"] is None and e["actual"] is None
                            for e in snap["events"]))
        self.assertFalse(snap["full_us_calendar_verified"])
        self.assertFalse(snap["weekend_global_inventory_verified"])
        rows = _project_nyfed_own_subset_to_m9b(
            snapshot=snap, week_id=self.WEEK,
        )
        self.assertEqual(len(rows), 3)
        self.assertTrue(all(e["importance"] == "UNASSESSED" and
                            e["verification_status"] == "PARTIAL" and
                            e["weekly_inventory_verified"] is False
                            for e in rows))
        packet = build_weekly_source_packet(
            week_id=self.WEEK,
            generated_at="2026-11-08T12:19:00Z",
            calendar_events=rows,
        )
        self.assertEqual(packet["weekly_calendar"]["status"], "PARTIAL")
        self.assertNotEqual(packet["completeness"]["gate_status"],
                            "READY_FOR_REASONING")
        self.assertTrue(validate_weekly_source_packet(
            packet, require_content_hash=True,
        ))

    def test_nyfed_cross_month_and_corrupted_html_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "CROSS_MONTH_NOT_AUDITED"):
            _parse_nyfed_own_week(
                self.fixture(), week_id="2026-11-30/2026-12-06",
            )
        raw = self.fixture()
        wrong_date = raw.replace(b"November 2026", b"October 2026", 1)
        with self.assertRaisesRegex(ValueError, "MONTH_IDENTITY_INVALID"):
            _parse_nyfed_own_week(wrong_date, week_id=self.WEEK)
        wrong_link = raw.replace(
            b"https://www.newyorkfed.org/microeconomics/calendar.html",
            b"https://nyfed.attacker.example/microeconomics/calendar.html", 1,
        )
        with self.assertRaisesRegex(ValueError, "OWN_SERIES_SOURCE_INVALID"):
            _parse_nyfed_own_week(wrong_link, week_id=self.WEEK)
        wrong_clock = raw.replace(b"(11:00)", b"(23:00)", 1)
        with self.assertRaisesRegex(ValueError, "RELEASE_CLOCK_INVALID"):
            _parse_nyfed_own_week(wrong_clock, week_id=self.WEEK)
        missing_clock = raw.replace(b"(11:00)", b"no release clock", 1)
        with self.assertRaisesRegex(ValueError, "LABEL_TIME_PARITY_INVALID"):
            _parse_nyfed_own_week(missing_clock, week_id=self.WEEK)
        self.assertFalse(_project_nyfed_own_subset_to_m9b(
            snapshot={"status": "WAIT_NYFED_OWN_ORIGINAL_SOURCE"},
            week_id=self.WEEK,
        ))

    def test_nyfed_projection_rejects_forged_approval_and_source(self):
        base = self.snapshot()
        for field, value in (
            ("sha256", "not-a-hash"),
            ("source_url", "https://newyorkfed.evil.test/calendar"),
            ("week_id", "2026-11-16/2026-11-22"),
        ):
            bad = deepcopy(base)
            bad[field] = value
            with self.assertRaisesRegex(ValueError, "SUBSET_PROVENANCE_INVALID"):
                _project_nyfed_own_subset_to_m9b(
                    snapshot=bad, week_id=self.WEEK,
                )
        forged = deepcopy(base)
        forged["events"][0]["approval_status"] = "M9E_APPROVED"
        with self.assertRaisesRegex(ValueError, "EVENT_UNTRUSTED"):
            _project_nyfed_own_subset_to_m9b(
                snapshot=forged, week_id=self.WEEK,
            )

    def test_nyfed_original_archive_immutable_parity_and_future_capture(self):
        snap = self.snapshot()
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root/"automation").mkdir(mode=0o700)
            args = dict(state_root=root, week_id=self.WEEK,
                        source_cutoff="2026-11-08T12:19:00Z",
                        snapshots={}, bls_snapshot={"status": "WAIT_BLS_SOURCE"},
                        nyfed_snapshot=snap)
            result = _archive_free_forecast_snapshots(**args)
            self.assertEqual(result["status"], "ARCHIVED_IMMUTABLE")
            body = Path(result["path"]).read_bytes()
            self.assertEqual(hashlib.sha256(body).hexdigest(), result["sha256"])
            j = json.loads(body)
            entry = j["providers"]["NYFED_OWN_CALENDAR"]
            original = base64.b64decode(entry["raw_bytes_b64"])
            self.assertEqual(hashlib.sha256(original).hexdigest(), entry["sha256"])
            self.assertEqual(
                _parse_nyfed_own_week(original,week_id=self.WEEK)["events"],
                snap["events"],
            )
            self.assertFalse(entry["full_us_calendar_verified"])
            self.assertFalse(entry["weekend_global_inventory_verified"])
            self.assertFalse(j["calendar_complete"])
            self.assertFalse(j["survey_consensus_verified"])
        for key, value, code in (
            ("sha256", "0"*64, "ARCHIVE_SHA_INVALID"),
            ("events", [], "ARCHIVE_EVENT_PARITY_INVALID"),
            ("source_url", "https://nyfed.attacker.test/", "ARCHIVE_ORIGIN_OR_WEEK_INVALID"),
            ("captured_at", "2026-11-08T12:25:00Z", "ARCHIVE_FUTURE_CAPTURE"),
        ):
            with TemporaryDirectory() as folder:
                root = Path(folder)
                (root/"automation").mkdir(mode=0o700)
                bad = deepcopy(snap)
                bad[key] = value
                with self.assertRaisesRegex(ValueError, code):
                    _archive_free_forecast_snapshots(**{
                        **args, "state_root": root, "nyfed_snapshot": bad,
                    })
                evidence = root/"automation"/"m9b_free_forecast_snapshots_v1"
                self.assertFalse(evidence.exists() and list(evidence.glob("*.json")))


if __name__ == "__main__":
    unittest.main()
