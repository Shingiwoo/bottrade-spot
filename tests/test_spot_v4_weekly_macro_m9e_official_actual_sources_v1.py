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


CENSUS_NRS_W44 = {
    "event_id": "CENSUS-NEW-HOME-2026-10-27",
    "event_name": "New Residential Sales September",
    "source_schedule": "https://www.newyorkfed.org/research/calendars/i-oct26.html",
    "scheduled_at_utc": "2026-10-27T14:00:00Z",
}
CENSUS_NRS_URL="https://www.census.gov/construction/nrs/current/index.html"


def _nrs_sep_html(headline="676,000", month="SEPTEMBER", date="October 27", marker="CB26-174"):
    return (f"<h1>FOR IMMEDIATE RELEASE: Tuesday, {date}, 2026</h1>"
      f"<h2>MONTHLY NEW RESIDENTIAL SALES, {month} 2026</h2>"
      f"<p>{date}, 2026</p> {marker}"
      "<h3>New Home Sales</h3><p>Sales of new single-family houses in September 2026"
      f" were at a seasonally-adjusted annual rate of {headline},"
      " according to estimates released jointly today by the U.S. Census Bureau and HUD.</p>"
      "<h3>For Sale Inventory</h3> The seasonally adjusted stock was 476,000."
    )


def test_w44_nrs_source_available_for_exact_frozen_calendar():
    from screener_v33.spot_v4.macro_event_dispatcher_v1 import _approved_m2_adapter
    assert _approved_m2_adapter(CENSUS_NRS_W44) is True
    for k,value in (
       ("event_id","CENSUS-NEW-HOME-2026-10-26"),
       ("event_name","Housing Starts September"),
       ("source_schedule","https://www.census.gov/construction/nrs/current/index.html"),
       ("scheduled_at_utc","2026-10-27T13:00:00Z"),
    ):
        row={**CENSUS_NRS_W44,k:value}
        assert _approved_m2_adapter(row) is False


def test_w44_nrs_never_accesses_source_before_t0():
    from datetime import timedelta
    now=datetime(2026,10,27,14,0,tzinfo=UTC)-timedelta(seconds=1)
    calls=[]
    r=poll_official_actual(CENSUS_NRS_W44,now=now,
      http_get=lambda u,t:(calls.append(u) or {}))
    assert r["status"]=="WAIT_OFFICIAL" and r["network_call_count"]==0
    assert calls==[]


def test_w44_nrs_exact_official_actual_not_inventory_or_previous_month():
    calls=[]
    def handler(u,t):
        calls.append(u)
        return {"status_code":200,"final_url":u,"body":_nrs_sep_html()}
    now=datetime(2026,10,27,14,5,tzinfo=UTC)
    r=poll_official_actual(CENSUS_NRS_W44,now=now,http_get=handler)
    assert calls==[CENSUS_NRS_URL]
    assert r["status"]=="OFFICIAL_ACTUAL"
    a=r["official_actual"]
    assert a["actual"]==676000 and a["actual_unit"]=="HOUSES_SAAR"
    assert a["release_date"]=="2026-10-27" and a["measurement_month"]=="2026-09"
    assert a["reference"]==CENSUS_NRS_URL and a["actual_verified"] is True
    for html in (
      _nrs_sep_html(month="AUGUST"),
      _nrs_sep_html(date="September 24",marker="CB26-155"),
      _nrs_sep_html(marker="CB26-155"),
      _nrs_sep_html(headline="999"),
      _nrs_sep_html(headline="4,760,000"),
      _nrs_sep_html().replace("New Home Sales","For Sale Inventory"),
    ):
        bad=poll_official_actual(CENSUS_NRS_W44,now=now,http_get=_reply(html))
        assert bad["status"] != "OFFICIAL_ACTUAL"
        assert "official_actual" not in bad


def test_w44_nrs_redirect_http_and_bad_calendar_fail_closed():
    now=datetime(2026,10,27,14,1,tzinfo=UTC)
    for url in ("https://www.census.gov/construction/nrc/current/index.html",
                "https://evil.example/construction/nrs/current/index.html",
                "http://www.census.gov/construction/nrs/current/index.html",
                "https://www.census.gov/construction/nrs/current/index.html?cache=old"):
        x=poll_official_actual(CENSUS_NRS_W44,now=now,
            http_get=_reply(_nrs_sep_html(),url=url))
        assert x["status"]=="INVALID_SOURCE_PAYLOAD" and "official_actual" not in x
    bad={**CENSUS_NRS_W44,"source_schedule":"https://notofficial.test"}
    calls=[]
    out=poll_official_actual(bad,now=now,http_get=lambda u,t:(calls.append(u) or {}))
    assert out["status"]=="INVALID_SOURCE_PAYLOAD" and calls==[]
    gone=poll_official_actual(CENSUS_NRS_W44,now=now,
                             http_get=_reply("",status=404))
    assert gone["status"]=="WAIT_OFFICIAL" and "official_actual" not in gone


def test_w44_nrs_late_recovery_expiry_is_bounded_to_exact_event():
    from pathlib import Path
    from tempfile import TemporaryDirectory
    from unittest.mock import patch
    from screener_v33.spot_v4.macro_event_dispatcher_v1 import schedule_m2_event_jobs
    import json
    dol={"event_id":"DOL-CLAIMS-2026-10-29",
         "event_name":"US Initial Jobless Claims",
         "source_schedule":"https://www.newyorkfed.org/research/calendars/i-oct26.html",
         "scheduled_at_utc":"2026-10-29T12:30:00Z"}
    baseline={"baseline_id":"MW-M9E-W44-NRS-TEST-v1",
              "week_id":"2026-10-26/2026-11-01",
              "scheduled_events":[CENSUS_NRS_W44,dol]}
    # The test covers only expiry scheduling; baseline integrity is verified
    # separately via real frozen W44 isolate replay.
    with TemporaryDirectory() as d:
        with patch("screener_v33.spot_v4.macro_event_dispatcher_v1.validate_baseline",
                   return_value=baseline):
            result=schedule_m2_event_jobs(state_root=d,baseline=baseline)
        assert result["jobs_created"]==2
        assert result["unsupported_event_ids"]==[]
        jobs=[json.loads(p.read_text()) for p in (Path(d)/"automation/due_jobs").glob("*.json")]
        sales=next(j for j in jobs if j["event_id"]=="CENSUS-NEW-HOME-2026-10-27")
        claims=next(j for j in jobs if j["event_id"]=="DOL-CLAIMS-2026-10-29")
        assert sales["due_at"]=="2026-10-27T14:00:00Z"
        assert sales["expires_at"]=="2026-10-28T14:00:00Z"
        assert claims["expires_at"]=="2026-10-29T18:30:00Z"


DURABLE_W44 = {
    "event_id":"CENSUS-DURABLE-2026-10-27",
    "event_name":"US Durable Goods Orders September",
    "source_schedule":"https://www.newyorkfed.org/research/calendars/i-oct26.html",
    "scheduled_at_utc":"2026-10-27T12:30:00Z",
}
DURABLE_URL="https://www.census.gov/manufacturing/m3/adv/current/index.html"


def _durable_html(month="September",date="October 27",bulletin="CB 26-169",
                  direction="increased",delta="1.8",amount="345.4"):
    return (f"<h1>FOR IMMEDIATE RELEASE: Tuesday, {date}, 2026</h1>"
      "<h2>Monthly Advance Report on Durable Goods Manufacturers' Shipments Inventories and Orders</h2>"
      f"<div>{date}, 2026 {bulletin}</div><p>New orders for manufactured durable goods in {month}, "
      f"up six of the last seven months, {direction} $6.3 billion or {delta} percent to $"
      f"{amount} billion, the U.S. Census Bureau announced today."
      " Excluding transportation, orders increased 0.5 percent.</p>")


def test_w44_durable_exact_census_identity_and_prerelease_guard():
    from screener_v33.spot_v4.macro_event_dispatcher_v1 import _approved_m2_adapter
    assert _approved_m2_adapter(DURABLE_W44) is True
    for key,value in (
      ("event_id","CENSUS-DURABLE-2026-10-26"),
      ("event_name","US Industrial Production September"),
      ("scheduled_at_utc","2026-10-27T14:00:00Z"),
      ("source_schedule","https://fake.example/research/calendars/i-oct26.html"),
    ):
      assert _approved_m2_adapter({**DURABLE_W44,key:value}) is False
    calls=[]
    result=poll_official_actual(
      DURABLE_W44,now=datetime(2026,10,27,12,29,59,tzinfo=UTC),
      http_get=lambda u,t:(calls.append(u) or {}))
    assert result["status"]=="WAIT_OFFICIAL" and result["network_call_count"]==0
    assert calls==[]


def test_w44_durable_exact_official_headline_and_source():
    now=datetime(2026,10,27,12,45,tzinfo=UTC)
    calls=[]
    def handler(u,t):
        calls.append(u)
        return {"status_code":200,"final_url":u,"body":_durable_html()}
    got=poll_official_actual(DURABLE_W44,now=now,http_get=handler)
    assert calls==[DURABLE_URL]
    assert got["status"]=="OFFICIAL_ACTUAL",got
    a=got["official_actual"]
    assert a["actual"]==1.8 and a["actual_unit"]=="PCT_MOM"
    assert a["headline_new_orders_usd_billion"]==345.4
    assert a["measurement_month"]=="2026-09" and a["release_date"]=="2026-10-27"
    assert a["reference"]==DURABLE_URL and a["source_type"]=="CENSUS"


def test_w44_durable_stale_wrong_data_cannot_publish():
    now=datetime(2026,10,27,12,45,tzinfo=UTC)
    for body in (
        _durable_html(month="August"),
        _durable_html(date="September 25",bulletin="CB 26-149"),
        _durable_html(bulletin="CB 26-149"),
        _durable_html(delta="99.8"),
        _durable_html(amount="9999"),
        _durable_html().replace("New orders for manufactured durable goods",
                                "Shipments of manufactured durable goods"),
        "",
    ):
        got=poll_official_actual(DURABLE_W44,now=now,http_get=_reply(body))
        assert got["status"]!="OFFICIAL_ACTUAL" and "official_actual" not in got


def test_w44_durable_untrusted_redirect_and_wrong_calendar_fail_closed():
    now=datetime(2026,10,27,12,45,tzinfo=UTC)
    for target in ("https://evil.example/manufacturing/m3/adv/current/index.html",
                   "https://www.census.gov/manufacturing/m3/current/index.html",
                   "http://www.census.gov/manufacturing/m3/adv/current/index.html",
                   "https://www.census.gov/manufacturing/m3/adv/current/index.html?stale=1"):
        got=poll_official_actual(DURABLE_W44,now=now,
           http_get=_reply(_durable_html(),url=target))
        assert got["status"]=="INVALID_SOURCE_PAYLOAD"
        assert "official_actual" not in got
    calls=[]
    bad={**DURABLE_W44,"source_schedule":"https://www.census.gov/"}
    result=poll_official_actual(bad,now=now,http_get=lambda u,t:(calls.append(u) or {}))
    assert result["status"]=="INVALID_SOURCE_PAYLOAD" and calls==[]


FOMC_W44 = {
    "event_id": "FED-FOMC-2026-10-28",
    "event_name": "Federal Reserve FOMC Policy Decision",
    "source_schedule": "https://www.federalreserve.gov/newsevents/2026-october.htm",
    "scheduled_at_utc": "2026-10-28T18:00:00Z",
}
FOMC_W44_URL = "https://www.federalreserve.gov/newsevents/pressreleases/monetary20261028a.htm"


def _fomc_w44_html(*, date="October 28, 2026",
                    decision="The Committee decided to maintain the target range for the federal funds rate at 3-3/4 to 4 percent, in support of the Federal Reserve's dual mandate."):
    return (
        "<html><h1>Federal Reserve issues FOMC statement</h1>"
        f"<div>{date}</div><p>For release at 2:00 p.m. EDT</p>"
        "<p>The Federal Open Market Committee approved the following statement for release by a 12 – 0 vote:</p>"
        f"<p>{decision}</p></html>"
    )


def test_w44_fomc_exact_frozen_calendar_and_pre_t0():
    from screener_v33.spot_v4.macro_event_dispatcher_v1 import _approved_m2_adapter
    assert _approved_m2_adapter(FOMC_W44)
    for key,value in (
        ("event_id","FED-FOMC-2026-09-16"),
        ("event_id","FED-FOMC-PRESS-2026-10-28"),
        ("event_name","Federal Reserve FOMC Press Conference"),
        ("scheduled_at_utc","2026-10-28T18:30:00Z"),
        ("source_schedule","https://bad.example/newsevents/2026-october.htm"),
    ):
        assert not _approved_m2_adapter({**FOMC_W44,key:value})
    calls=[]
    result=poll_official_actual(FOMC_W44,now=datetime(2026,10,28,17,59,59,tzinfo=UTC),
         http_get=lambda url,t:(calls.append(url) or {}))
    assert result["status"]=="WAIT_OFFICIAL" and result["reason"]=="PRE_RELEASE"
    assert result["network_call_count"]==0 and calls==[]


def test_w44_fomc_official_statement_hold_and_cut_parse():
    t=datetime(2026,10,28,18,1,tzinfo=UTC)
    urls=[]
    def fetch(u,timeout):
        urls.append(u)
        return {"status_code":200,"final_url":u,"body":_fomc_w44_html()}
    res=poll_official_actual(FOMC_W44,now=t,http_get=fetch)
    assert urls==[FOMC_W44_URL]
    assert res["status"]=="OFFICIAL_ACTUAL",res
    a=res["official_actual"]
    assert a["actual"]==4.0 and a["target_lower_pct"]==3.75
    assert a["target_upper_pct"]==4.0 and a["actual_unit"]=="PCT_TARGET_UPPER_BOUND"
    assert a["release_date"]=="2026-10-28" and a["policy_action"]=="MAINTAIN"
    lowered=_fomc_w44_html(decision=("The Committee decided to reduce the target range for the federal funds rate "
        "by 1/4 percentage point to 3-1/2 to 3-3/4 percent, in support of its dual mandate."))
    changed=poll_official_actual(FOMC_W44,now=t,http_get=_reply(lowered))
    assert changed["status"]=="OFFICIAL_ACTUAL"
    assert changed["official_actual"]["target_lower_pct"]==3.5
    assert changed["official_actual"]["target_upper_pct"]==3.75
    assert changed["official_actual"]["policy_action"]=="REDUCE"


def test_w44_fomc_stale_statement_and_other_content_fail_closed():
    t=datetime(2026,10,28,18,1,tzinfo=UTC)
    for html in (
        _fomc_w44_html(date="September 16, 2026"),
        _fomc_w44_html().replace("FOMC statement","FOMC minutes"),
        _fomc_w44_html().replace("October 28, 2026","October 07, 2026"),
        _fomc_w44_html().replace("For release at 2:00 p.m. EDT","For release at 2:30 p.m. EDT"),
        _fomc_w44_html().replace("decided to maintain","said it may maintain"),
        _fomc_w44_html().replace("3-3/4 to 4 percent","4 to 3-3/4 percent"),
        _fomc_w44_html().replace("3-3/4 to 4 percent","3 to 19 percent"),
    ):
        got=poll_official_actual(FOMC_W44,now=t,http_get=_reply(html))
        assert got["status"]!="OFFICIAL_ACTUAL" and "official_actual" not in got


def test_w44_fomc_untrusted_redirect_http_missing_calendar_guard():
    t=datetime(2026,10,28,18,1,tzinfo=UTC)
    for url in (
        "https://www.federalreserve.gov/newsevents/pressreleases/monetary20260916a.htm",
        "https://federalreserve.gov/newsevents/pressreleases/monetary20261028a.htm",
        "http://www.federalreserve.gov/newsevents/pressreleases/monetary20261028a.htm",
        "https://www.federalreserve.gov/newsevents/pressreleases/monetary20261028a.htm?foo=1",
    ):
        x=poll_official_actual(FOMC_W44,now=t,http_get=_reply(_fomc_w44_html(),url=url))
        assert x["status"]=="INVALID_SOURCE_PAYLOAD" and "official_actual" not in x
    missing=poll_official_actual(FOMC_W44,now=t,http_get=_reply("",status=404))
    assert missing["status"]=="WAIT_OFFICIAL" and "official_actual" not in missing
    calls=[]
    bad={**FOMC_W44,"source_schedule":"https://evil.test/calendar"}
    x=poll_official_actual(bad,now=t,http_get=lambda u,timeout:(calls.append(u) or {}))
    assert x["status"]=="INVALID_SOURCE_PAYLOAD" and calls==[]


BEA_GDP_W44 = {
    "event_id": "BEA-GDP-Q3-2026-10-29",
    "event_name": "US GDP Advance Estimate 2026 Q3",
    "source_schedule": "https://www.bea.gov/news/schedule/",
    "scheduled_at_utc": "2026-10-29T12:30:00Z",
}
BEA_GDP_W44_URL="https://www.bea.gov/news/2026/gdp-advance-estimate-3rd-quarter-2026"


def _gdp_q3_html(*, quarter="3rd",date="October 29, 2026",
                  phase="Advance Estimate",direction="increased",rate="2.4"):
    return (f"<html><h1>GDP ({phase}), {quarter} Quarter 2026</h1>"
        f"<time>{date}</time><p>U.S. Bureau of Economic Analysis</p>"
        f"<p>Real gross domestic product (GDP) {direction} at an annual rate of "
        f"{rate} percent in the third quarter of 2026 (July, August, and September), "
        "according to the advance estimate released today by the "
        "U.S. Bureau of Economic Analysis (BEA).</p>"
        "<p>In the second quarter, real GDP increased 2.2 percent.</p>"
        "<p>The PCE price index rose 4.2 percent.</p></html>"
    )


def test_w44_gdp_frozen_identity_and_before_t0_no_http():
    from screener_v33.spot_v4.macro_event_dispatcher_v1 import _approved_m2_adapter
    assert _approved_m2_adapter(BEA_GDP_W44) is True
    for key,value in (
        ("event_id","BEA-GDP-Q2-2026-10-29"),
        ("event_name","US GDP Second Estimate 2026 Q3"),
        ("source_schedule","https://fake.example/news/schedule/"),
        ("scheduled_at_utc","2026-10-29T13:30:00Z"),
    ):
        assert _approved_m2_adapter({**BEA_GDP_W44,key:value}) is False
    calls=[]
    a=poll_official_actual(BEA_GDP_W44,now=datetime(2026,10,29,12,29,59,tzinfo=UTC),
                          http_get=lambda u,t:(calls.append(u) or {}))
    assert a["status"]=="WAIT_OFFICIAL" and a["reason"]=="PRE_RELEASE"
    assert a["network_call_count"]==0 and calls==[]


def test_w44_gdp_advance_real_q3_saar_positive_negative():
    now=datetime(2026,10,29,12,35,tzinfo=UTC)
    calls=[]
    def response(url,timeout):
        calls.append(url)
        return {"status_code":200,"final_url":url,"body":_gdp_q3_html()}
    result=poll_official_actual(BEA_GDP_W44,now=now,http_get=response)
    assert calls==[BEA_GDP_W44_URL]
    assert result["status"]=="OFFICIAL_ACTUAL",result
    a=result["official_actual"]
    assert a["actual"]==2.4 and a["actual_unit"]=="PCT_REAL_GDP_SAAR"
    assert a["reference_quarter"]=="2026-Q3" and a["estimate_phase"]=="ADVANCE"
    assert a["release_date"]=="2026-10-29" and a["source_type"]=="BEA"
    negative=poll_official_actual(
        BEA_GDP_W44,now=now,http_get=_reply(_gdp_q3_html(direction="decreased",rate="1.3")))
    assert negative["status"]=="OFFICIAL_ACTUAL" and negative["official_actual"]["actual"]==-1.3


def test_w44_gdp_other_quarter_phase_headline_and_range_fail_closed():
    now=datetime(2026,10,29,12,35,tzinfo=UTC)
    for body in (
        _gdp_q3_html(quarter="2nd"),
        _gdp_q3_html(phase="Second Estimate"),
        _gdp_q3_html(date="July 30, 2026"),
        _gdp_q3_html(rate="35.4"),
        _gdp_q3_html().replace(
            "Real gross domestic product (GDP) increased at an annual rate",
            "Current-dollar gross domestic product (GDP) increased at an annual rate"),
        _gdp_q3_html().replace("third quarter of 2026","second quarter of 2026"),
        "",
    ):
        row=poll_official_actual(BEA_GDP_W44,now=now,http_get=_reply(body))
        assert row["status"]!="OFFICIAL_ACTUAL" and "official_actual" not in row,row


def test_w44_gdp_redirect_http_error_and_bad_calendar_fail_closed():
    now=datetime(2026,10,29,12,35,tzinfo=UTC)
    for target in (
        "https://www.bea.gov/news/2026/gdp-advance-estimate-2nd-quarter-2026",
        "https://bad.site/news/2026/gdp-advance-estimate-3rd-quarter-2026",
        "http://www.bea.gov/news/2026/gdp-advance-estimate-3rd-quarter-2026",
        "https://www.bea.gov/news/2026/gdp-advance-estimate-3rd-quarter-2026?old=1",
    ):
        res=poll_official_actual(BEA_GDP_W44,now=now,
             http_get=_reply(_gdp_q3_html(),url=target))
        assert res["status"]=="INVALID_SOURCE_PAYLOAD" and "official_actual" not in res
    missing=poll_official_actual(BEA_GDP_W44,now=now,http_get=_reply("",status=404))
    assert missing["status"]=="WAIT_OFFICIAL" and "official_actual" not in missing
    bad={**BEA_GDP_W44,"source_schedule":"https://fake.example/"}
    calls=[]
    res=poll_official_actual(bad,now=now,http_get=lambda u,t:(calls.append(u) or {}))
    assert res["status"]=="INVALID_SOURCE_PAYLOAD" and calls==[]
