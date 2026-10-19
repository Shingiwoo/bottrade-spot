"""W43 M9E source adapters: bounded proof for forecast→official actual."""
from __future__ import annotations
from datetime import UTC, datetime
import unittest

from screener_v33.spot_v4.macro_event_dispatcher_v1 import (
    _approved_m2_adapter,poll_official_actual,
)

CLAIMS={
 "event_id":"DOL-INITIAL-CLAIMS-2026-10-22",
 "event_name":"U.S. Weekly Initial Jobless Claims",
 "source_schedule":"https://oui.doleta.gov/unemploy/archive.asp",
 "scheduled_at_utc":"2026-10-22T12:30:00Z",
}
UMICH={
 "event_id":"UMICH-FINAL-2026-10-23",
 "event_name":"University of Michigan Consumer Sentiment — Final October",
 "source_schedule":"https://www.sca.isr.umich.edu/",
 "scheduled_at_utc":"2026-10-23T14:00:00Z",
}
FINAL="Final Results for October 2026 Oct Sep Oct M-M Y-Y 2026 2026 2025 Index of Consumer Sentiment 46.8 48.1 53.6"


class W43M9EOfficialTests(unittest.TestCase):
    def test_w43_official_schedule_hosts_approved(self):
        self.assertTrue(_approved_m2_adapter(CLAIMS))
        self.assertTrue(_approved_m2_adapter(UMICH))
        self.assertFalse(_approved_m2_adapter({**CLAIMS,"source_schedule":"https://other.example/unemploy/archive.asp"}))

    def test_before_official_release_makes_no_network_calls(self):
        for row in (CLAIMS,UMICH):
            with self.subTest(event=row["event_id"]):
                def forbidden(url,timeout):
                    self.fail("NETWORK_BEFORE_RELEASE")
                result=poll_official_actual(row,now=datetime(2026,10,19,1,tzinfo=UTC),http_get=forbidden)
                self.assertEqual(result["status"],"WAIT_OFFICIAL")
                self.assertEqual(result["network_call_count"],0)

    def test_dol_22_requires_week_ending_oct17(self):
        def getter(url,timeout):
            self.assertTrue(url.endswith("/eta/eta20261022"))
            return {"status_code":200,"final_url":url,"body":(
                "Unemployment Insurance Weekly Claims Report "
                "in the week ending October 17, the advance figure for "
                "seasonally adjusted initial claims was 202,000."
            )}
        result=poll_official_actual(CLAIMS,now=datetime(2026,10,22,13,tzinfo=UTC),http_get=getter)
        self.assertEqual(result["status"],"OFFICIAL_ACTUAL")
        self.assertEqual(result["official_actual"]["actual"],202000)
        self.assertEqual(result["official_actual"]["measurement_week_ending"],"2026-10-17")
        def stale(url,timeout):
            return {"status_code":200,"final_url":url,"body":(
                "Unemployment Insurance Weekly Claims Report "
                "in the week ending October 3, the advance figure for "
                "seasonally adjusted initial claims was 199,000."
            )}
        self.assertEqual(poll_official_actual(CLAIMS,now=datetime(2026,10,22,13,tzinfo=UTC),http_get=stale)["status"],"WAIT_OFFICIAL")

    def test_umich_oct23_must_be_final_not_preliminary(self):
        url="https://www.sca.isr.umich.edu/"
        def previous(u,timeout):
            return {"status_code":200,"final_url":url,"body":FINAL.replace("Final Results","Preliminary Results")}
        old=poll_official_actual(UMICH,now=datetime(2026,10,23,15,tzinfo=UTC),http_get=previous)
        self.assertEqual(old["status"],"WAIT_OFFICIAL")
        def released(u,timeout):
            return {"status_code":200,"final_url":url,"body":FINAL}
        current=poll_official_actual(UMICH,now=datetime(2026,10,23,15,tzinfo=UTC),http_get=released)
        self.assertEqual(current["status"],"OFFICIAL_ACTUAL")
        self.assertEqual(current["official_actual"]["release_phase"],"FINAL")
        self.assertEqual(current["official_actual"]["actual"],46.8)


if __name__=="__main__":
    unittest.main()
