from __future__ import annotations

from datetime import UTC, datetime
from screener_v33.spot_v4.macro_event_dispatcher_v1 import poll_official_actual

DOL = {
    "event_id": "DOL-INITIAL-CLAIMS-2026-10-08",
    "event_name": "Initial Jobless Claims",
    "source_schedule": "https://www.dol.gov/newsroom/releases",
    "scheduled_at_utc": "2026-10-08T12:30:00+00:00",
}
UMICH = {
    "event_id": "UMICH-CONSUMER-SENTIMENT-PREL-2026-10-09",
    "event_name": "University of Michigan Consumer Sentiment - October preliminary",
    "source_schedule": "https://www.sca.isr.umich.edu/",
    "scheduled_at_utc": "2026-10-09T14:00:00+00:00",
}
NOW = datetime(2026, 10, 9, 14, 5, tzinfo=UTC)


def _reply(body, *, url=None, status=200):
    def handler(target, timeout):
        return {"status_code": status, "body": body, "final_url": url or target}
    return handler


def _claims_body(value="202,000", ending="October 3"):
    return f"""<html><h1>Unemployment Insurance Weekly Claims Report</h1>
    <p>In the week ending {ending}, the advance figure for seasonally adjusted
    initial claims was {value}, an increase of 5,000 from the previous week's revised level.
    The previous week's level was revised from 196,000 to 197,000.</p></html>"""


def _umich_body(value="48.5", month="October", kind="Preliminary"):
    return f"""<html><h1>{kind} Results for {month} 2026</h1>
    <table><thead><tr><th>Oct</th><th>Sep</th><th>Oct</th><th>M-M</th><th>Y-Y</th></tr>
    <tr><th>2026</th><th>2026</th><th>2025</th></tr></thead>
    <tbody><tr><td>Index of Consumer Sentiment</td><td>{value}</td><td>48.1</td><td>53.6</td></tr>
    </tbody></table></html>"""


def test_dol_exact_release_actual_and_week_anchor():
    result = poll_official_actual(DOL, now=NOW, http_get=_reply(_claims_body()))
    assert result["status"] == "OFFICIAL_ACTUAL"
    assert result["network_call_count"] == 1
    assert result["official_actual"]["actual"] == 202000
    assert result["official_actual"]["measurement_week_ending"] == "2026-10-03"
    assert result["official_actual"]["actual_verified"] is True


def test_dol_previous_week_stale_is_wait_not_actual():
    result = poll_official_actual(DOL, now=NOW, http_get=_reply(_claims_body("197,000", "September 26")))
    assert result["status"] == "WAIT_OFFICIAL"
    assert "official_actual" not in result


def test_dol_redirect_to_official_index_is_not_accepted():
    result = poll_official_actual(DOL, now=NOW,
                                  http_get=_reply(_claims_body(), url="https://www.dol.gov/newsroom/releases"))
    assert result["status"] == "INVALID_SOURCE_PAYLOAD"


def test_dol_no_release_and_unrealistic_number():
    missing = poll_official_actual(DOL, now=NOW, http_get=_reply("", status=404))
    assert missing["status"] == "WAIT_OFFICIAL"
    bad = poll_official_actual(DOL, now=NOW, http_get=_reply(_claims_body("2,020")))
    assert bad["status"] != "OFFICIAL_ACTUAL"


def test_umich_exact_october_preliminary_actual():
    result = poll_official_actual(UMICH, now=NOW, http_get=_reply(_umich_body()))
    assert result["status"] == "OFFICIAL_ACTUAL"
    assert result["official_actual"]["actual"] == 48.5
    assert result["official_actual"]["reference_month"] == "2026-10"


def test_umich_september_or_final_does_not_pass():
    for body in (_umich_body(month="September"), _umich_body(kind="Final"),
                 "<h1>Final Results for September 2026</h1> Index of Consumer Sentiment 48.1"):
        result = poll_official_actual(UMICH, now=NOW, http_get=_reply(body))
        assert result["status"] == "WAIT_OFFICIAL"
        assert "official_actual" not in result


def test_umich_untrusted_host_and_stale_month_table_fail_closed():
    redirect = poll_official_actual(UMICH, now=NOW,
                                    http_get=_reply(_umich_body(), url="https://bad.site/"))
    assert redirect["status"] == "INVALID_SOURCE_PAYLOAD"
    body = _umich_body().replace("<th>Oct</th><th>Sep</th><th>Oct</th>",
                                 "<th>Sep</th><th>Aug</th><th>Sep</th>")
    value = poll_official_actual(UMICH, now=NOW, http_get=_reply(body))
    assert value["status"] == "WAIT_OFFICIAL"


def test_unapproved_event_identity_cannot_fetch_url():
    calls = []
    def counted(target, timeout):
        calls.append(target)
        return _reply(_claims_body())(target,timeout)
    for sample in ({**DOL,"event_id":"DOL-OTHER-2026-10-08"},
                   {**UMICH,"event_id":"UMICH-OTHER-2026-10-09"}):
        result = poll_official_actual(sample, now=NOW, http_get=counted)
        assert result["status"] == "UNSUPPORTED_OFFICIAL_SOURCE"
    assert calls == []


def test_official_m2_actual_builder_reuses_immutable_approved_overlay():
    """Official adapter output becomes immutable M2 only with matching overlay."""
    import importlib.util
    from pathlib import Path
    from screener_v33.spot_v4.macro_event_state_v1 import build_event_state
    fixture = Path(__file__).parent / "test_spot_v4_macro_calendar_overlay_v1.py"
    spec = importlib.util.spec_from_file_location("calendar_adapter_e2e", fixture)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    baseline, revision, review, _ = mod._build()
    from screener_v33.spot_v4.macro_calendar_overlay_v1 import prepare_overlay_from_review
    review["scheduled_events"][0]["event_id"] = UMICH["event_id"]
    overlay = prepare_overlay_from_review(
        review, baseline=baseline, revision=revision,
        published_at=datetime(2026, 10, 9, 13, 10, tzinfo=UTC),
    )
    result = poll_official_actual(UMICH, now=NOW, http_get=_reply(_umich_body()))
    event = build_event_state(
        baseline, event_id=UMICH["event_id"], observed_at=NOW,
        official_actual=result["official_actual"],
        calendar_overlay=overlay, active_revision=revision,
    )
    assert event["lifecycle"] == "OFFICIAL_ACTUAL"
    assert event["actual_verified"] is True
    assert event["actual"] == 48.5
    assert event["baseline_content_hash"] == baseline["content_hash"]
    assert any(x["source_type"] == "OPERATOR_APPROVED_CALENDAR" for x in event["source_manifest"])
    assert event["decision_authority"] == "NONE"

# W44 rollover of the same existing DoL initial-claims source family.
# NY Fed is calendar evidence only; the actual must be a date-pinned DoL release.
DOL_W44 = {
    "event_id": "DOL-CLAIMS-2026-10-29",
    "event_name": "US Initial Jobless Claims",
    "source_schedule": "https://www.newyorkfed.org/research/calendars/i-oct26.html",
    "scheduled_at_utc": "2026-10-29T12:30:00Z",
}
W44_T0 = datetime(2026, 10, 29, 12, 30, tzinfo=UTC)


def test_w44_dol_pre_t0_never_fetches_official_source():
    from datetime import timedelta
    from screener_v33.spot_v4.macro_event_dispatcher_v1 import _approved_m2_adapter
    assert _approved_m2_adapter(DOL_W44) is True
    calls=[]
    def forbid(url, timeout):
        calls.append(url)
        raise AssertionError("No public HTTP before T0")
    result=poll_official_actual(DOL_W44,now=W44_T0-timedelta(seconds=1),http_get=forbid)
    assert result["status"]=="WAIT_OFFICIAL" and result["reason"]=="PRE_RELEASE"
    assert result["network_call_count"]==0 and calls==[]


def test_w44_dol_date_specific_official_report_and_stale_rejected():
    from screener_v33.spot_v4.macro_event_dispatcher_v1 import _approved_m2_adapter
    approved="https://www.dol.gov/newsroom/releases/eta/eta20261029"
    calls=[]
    def fresh(url, timeout):
        calls.append(url)
        return {
          "status_code":200,"final_url":url,
          "body":_claims_body("205,000","October 24"),
        }
    assert _approved_m2_adapter(DOL_W44)
    got=poll_official_actual(DOL_W44,now=W44_T0,http_get=fresh)
    assert got["status"]=="OFFICIAL_ACTUAL"
    assert calls==[approved]
    actual=got["official_actual"]
    assert actual["measurement_week_ending"]=="2026-10-24"
    assert actual["actual"]==205000
    assert actual["reference"]==approved
    assert actual["source_type"]=="DEPARTMENT_OF_LABOR"
    assert actual["actual_verified"] is True
    stale=poll_official_actual(DOL_W44,now=W44_T0,http_get=_reply(_claims_body("194,000","October 17")))
    assert stale["status"]=="WAIT_OFFICIAL" and "official_actual" not in stale
    absent=poll_official_actual(DOL_W44,now=W44_T0,http_get=_reply("",status=404))
    assert absent["status"]=="WAIT_OFFICIAL" and "official_actual" not in absent


def test_w44_dol_frozen_identity_host_schedule_negative_guards():
    from screener_v33.spot_v4.macro_event_dispatcher_v1 import _approved_m2_adapter
    bad_events=[
        {**DOL_W44,"event_id":"DOL-CLAIMS-2026-10-28"},
        {**DOL_W44,"event_name":"US Initial Jobless Claims 2025"},
        {**DOL_W44,"scheduled_at_utc":"2026-10-22T12:30:00Z"},
        {**DOL_W44,"source_schedule":"https://fake.example/research/calendars/i-oct26.html"},
    ]
    for bad in bad_events:
        assert not _approved_m2_adapter(bad)
        calls=[]
        outcome=poll_official_actual(bad,now=W44_T0,http_get=lambda u,t:(calls.append(u) or {}))
        assert outcome["status"] in {"INVALID_SOURCE_PAYLOAD","UNSUPPORTED_OFFICIAL_SOURCE"}
        assert calls==[]
    redirect=poll_official_actual(
        DOL_W44,now=W44_T0,
        http_get=_reply(_claims_body("205,000","October 24"),
                        url="https://www.dol.gov/newsroom/releases/eta/eta20261022"))
    assert redirect["status"]=="INVALID_SOURCE_PAYLOAD"
    assert "official_actual" not in redirect
