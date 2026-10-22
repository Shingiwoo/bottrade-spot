"""Macro W43 22 Oct DOL source + unit preservation / fail closed.
No production network in tests; all source URL+PDF parsing simulated.
"""
from datetime import UTC, datetime
import base64
from unittest.mock import patch
import unittest

from screener_v33.spot_v4 import macro_event_dispatcher_v1 as disp
from screener_v33.spot_v4.macro_event_state_v1 import build_event_state, MacroEventValidationError

CLAIMS={
    "event_id":"DOL-INITIAL-CLAIMS-2026-10-22",
    "event_name":"U.S. Weekly Initial Jobless Claims",
    "source_schedule":"https://oui.doleta.gov/unemploy/archive.asp",
    "scheduled_at_utc":"2026-10-22T12:30:00Z",
}
NOW=datetime(2026,10,23,0,0,tzinfo=UTC)
PDF="https://oui.doleta.gov/press/2026/102226.pdf"
CONTENT=("TRANSMISSION OF MATERIALS IN THIS RELEASE IS EMBARGOED UNTIL "
         "8:30 A.M. (Eastern) Thursday, October 22, 2026 "
         "UNEMPLOYMENT INSURANCE WEEKLY CLAIMS SEASONALLY ADJUSTED DATA "
         "In the week ending October 17, the advance figure for seasonally adjusted "
         "initial claims was 194,000, a decrease of 6,000 from the previous week's revised level. "
         "The previous week's level was revised up by 1,000 from 199,000 to 200,000.")
FAKE=b"%PDF-1.7\nSIMULATED_DATA"

def getter(url,timeout):
    if "eta20261022" in url:
        return {"status_code":403, "final_url":url,"error":"HTTP_403"}
    if url==PDF:
        return {"status_code":200, "final_url":url,
                "body_base64":base64.b64encode(FAKE).decode()}
    raise AssertionError("UNEXPECTED_OUTBOUND")

def baseline():
    from tests.test_spot_v4_macro_event_state_m2 import baseline as base
    b=base()
    b.pop("content_hash",None)
    b["scheduled_events"][0].update(CLAIMS)
    b["scheduled_events"][0]["release_time_wib"]="2026-10-22T19:30:00+07:00"
    b["event_clusters"][0]["cluster_components"]=[CLAIMS["event_id"]]
    b["forecast_actual_ranges"]=[{
        "event_id":CLAIMS["event_id"],"unit":"THOUSAND_PERSONS",
        "low":193,"high":210,"point_forecast":200,
    }]
    return b

def source(**changes):
    d={"actual":194000,"actual_unit":"CLAIMS_PERSONS",
       "previous_revised":200000,
       "source_type":"DEPARTMENT_OF_LABOR",
       "source_id":"DOL:DOL-INITIAL-CLAIMS-2026-10-22:PDF",
       "publisher":"U.S. Department of Labor",
       "reference":PDF,"retrieved_at":NOW.isoformat(),
       "actual_verified":True}
    return {**d,**changes}

class RepairTests(unittest.TestCase):
    def test_html_403_pdf_valid_exact_date_and_previous(self):
        with patch.object(disp,"_extract_dol_pdf_text",return_value=CONTENT):
            d=disp.poll_official_actual(CLAIMS,now=NOW,http_get=getter)
        self.assertEqual(d["status"],"OFFICIAL_ACTUAL")
        self.assertEqual(d["network_call_count"],2)
        actual=d["official_actual"]
        self.assertEqual(actual["actual"],194000)
        self.assertEqual(actual["previous_revised"],200000)
        self.assertEqual(actual["source_access_mode"],"OFFICIAL_PDF_DIRECT")
        self.assertEqual(actual["reference"],PDF)
        self.assertEqual(len(actual["document_sha256"]),64)

    def test_pdf_403_fails_closed(self):
        def forbidden(u,timeout):
            return {"status_code":403,"error":"HTTP_403","final_url":u}
        d=disp.poll_official_actual(CLAIMS,now=NOW,http_get=forbidden)
        self.assertEqual(d["status"],"WAIT_OFFICIAL")
        self.assertEqual(d["network_call_count"],2)

    def test_untrusted_redirect_is_invalid(self):
        def getter_redirect(u,t):
            if u.endswith("eta20261022"):return {"status_code":403,"error":"HTTP_403"}
            return {"status_code":200,"final_url":"https://example.com/pdf",
                    "body_base64":base64.b64encode(FAKE).decode()}
        d=disp.poll_official_actual(CLAIMS,now=NOW,http_get=getter_redirect)
        self.assertEqual(d["status"],"INVALID_SOURCE_PAYLOAD")
        self.assertEqual(d["reason"],"DOL_PDF_UNTRUSTED_REDIRECT")

    def test_stale_oct8_pdf_content_is_rejected(self):
        with patch.object(disp,"_extract_dol_pdf_text",return_value=CONTENT.replace("October 22, 2026","October 8, 2026")):
            d=disp.poll_official_actual(CLAIMS,now=NOW,http_get=getter)
        self.assertEqual(d["status"],"WAIT_OFFICIAL")
        self.assertEqual(d["reason"],"DOL_PDF_WRONG_RELEASE")

    def test_pdf_fabricated_text_cannot_pass_bytes_guard(self):
        with self.assertRaises(ValueError):
            disp._extract_dol_pdf_text(b"Unemployment Insurance 194,000")

    def test_unit_normalized_with_raw_source_provenance(self):
        b=baseline()
        state=build_event_state(b,event_id=CLAIMS["event_id"],observed_at=NOW,
                                official_actual=source())
        self.assertEqual(state["actual"],194)
        self.assertEqual(state["actual_source"]["actual_unit"],"THOUSAND_PERSONS")
        self.assertEqual(state["actual_source"]["raw_actual"],194000)
        self.assertEqual(state["actual_source"]["raw_previous_revised"],200000)
        self.assertEqual(state["actual_source"]["previous_revised"],200)
        self.assertEqual(state["previous_history"][-1]["value"],200)
        self.assertEqual(state["decision_authority"],"NONE")

    def test_unknown_and_double_scaled_units_rejected(self):
        for actual in [source(actual_unit="THOUSAND_PERSONS",actual=194),
                       source(actual_unit="WRONG"),source(actual=194),source(actual=194000000)]:
            with self.subTest(actual=actual):
                with self.assertRaises(MacroEventValidationError):
                    build_event_state(baseline(),event_id=CLAIMS["event_id"],
                                      observed_at=NOW,official_actual=actual)

    def test_pdf_missing_previous_must_fail_closed(self):
        with patch.object(disp,"_extract_dol_pdf_text",return_value=CONTENT.replace("from 199,000 to 200,000","from ?? to ??")):
            d=disp.poll_official_actual(CLAIMS,now=NOW,http_get=getter)
        self.assertEqual(d["status"],"WAIT_OFFICIAL")
        self.assertEqual(d["reason"],"DOL_PDF_VALUE_NOT_PARSEABLE")

if __name__=="__main__":
    unittest.main()
