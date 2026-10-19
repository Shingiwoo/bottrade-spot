"""W43 NAHB publisher source guard: one narrow M9E adapter only."""
from datetime import UTC, datetime

from screener_v33.spot_v4.macro_event_dispatcher_v1 import (
    _approved_m2_adapter, poll_official_actual
)

NAHB_URL=("https://www.nahb.org/news-and-economics/press-releases/"
          "2026/10/builder-sentiment-falls-on-rising-rates")
EVENT={"event_id":"NAHB-HMI-2026-10-19",
       "event_name":"NAHB/Wells Fargo Housing Market Index - October",
       "source_schedule":"https://www.nahb.org/news-and-economics/housing-economics/indices/"
                         "NAHB-Wells-Fargo-Housing-Market-Index-Release-Dates",
       "scheduled_at_utc":"2026-10-19T14:00:00Z"}
GOOD="""<html><meta content="2026-10-19T14:00:00-04:00" name="datePublished" />
<script type="application/ld+json">{"datePublished":"2026-10-19T14:00:00-04:00"}</script>
<time class="page-meta__date" datetime="2026-10-19">Oct 19, 2026</time>
Builder confidence in the market for newly built single-family homes fell three points to 29 in October,
according to the National Association of Home Builders.
</html>"""
NOW=datetime(2026,10,19,21,tzinfo=UTC)


def _http(body=GOOD,url=NAHB_URL):
    return lambda _u,_timeout:{"status_code":200,"final_url":url,"body":body}


def test_naahb_approved_official_actual_october():
    assert _approved_m2_adapter(EVENT)
    result=poll_official_actual(EVENT,now=NOW,http_get=_http())
    assert result["status"]=="OFFICIAL_ACTUAL",result
    assert result["official_actual"]["actual"]==29
    assert result["official_actual"]["previous_original"]==32
    assert result["official_actual"]["source_type"]=="OFFICIAL_PUBLISHER"


def test_nahb_pre_release_does_not_fetch():
    def no_network(*args): raise AssertionError("PRE_RELEASE_NETWORK")
    result=poll_official_actual(
        EVENT,now=datetime(2026,10,19,13,59,tzinfo=UTC),http_get=no_network)
    assert result["status"]=="WAIT_OFFICIAL"
    assert result["network_call_count"]==0


def test_nahb_old_date_cannot_be_actual():
    body=GOOD.replace('datetime="2026-10-19"','datetime="2026-09-16"')
    result=poll_official_actual(EVENT,now=NOW,http_get=_http(body))
    assert result["status"]=="WAIT_OFFICIAL"
    assert result["reason"]=="NAHB_OCT19_RELEASE_NOT_ATTESTED"


def test_nahb_untrusted_redirect_rejected():
    result=poll_official_actual(EVENT,now=NOW,http_get=_http(url="https://example.com/phishing"))
    assert result["status"]=="INVALID_SOURCE_PAYLOAD"


def test_nahb_wrong_schedule_identity_rejected():
    bad={**EVENT,"scheduled_at_utc":"2026-10-18T14:00:00Z"}
    result=poll_official_actual(bad,now=NOW,http_get=_http())
    assert result["status"]=="INVALID_SOURCE_PAYLOAD"


def test_nahb_wrong_source_host_not_approved():
    bad={**EVENT,"source_schedule":"https://fake.example.com/release"}
    assert not _approved_m2_adapter(bad)
    result=poll_official_actual(bad,now=NOW,http_get=_http())
    assert result["status"]=="INVALID_SOURCE_PAYLOAD"
