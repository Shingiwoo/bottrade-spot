from __future__ import annotations
from datetime import datetime, UTC
from pathlib import Path
import json
from screener_v33.spot_v4.macro_event_dispatcher_v1 import poll_official_actual, schedule_m2_event_jobs
from screener_v33.spot_v4.macro_event_state_v1 import build_event_state
from screener_v33.spot_v4.macro_baseline_v1 import publish_baseline

W42=Path(__file__).parents[1]/"research/weekly_macro_w42_preflight/MW-2026-W42-CANARY-v1.json"
def baseline(): return json.loads(W42.read_text())
def event(name):return next(e for e in baseline()["scheduled_events"] if e["event_id"]==name)
def date(h=13):return datetime(2026,10,15,h,30,tzinfo=UTC)
def fake_bls(series, rows, status="REQUEST_SUCCEEDED", final=None):
    url="https://api.bls.gov/publicAPI/v2/timeseries/data/"+series
    return lambda _url,_timeout:{"status_code":200,"final_url":final or url,
      "body":json.dumps({"status":status,"Results":{"series":[{"seriesID":series,"data":rows}]}})}
def row(year,period,value):
    return {"year":str(year),"period":period,"value":str(value),"footnotes":[]}
def test_cpi_september_official_index_derived_yoy():
    e=event("US-CPI-2026-10-14")
    out=poll_official_actual(e,now=date(),http_get=fake_bls("CUUR0000SA0",[
       row(2026,"M09",338),row(2026,"M08",337),row(2025,"M09",325)
    ]))
    assert out["status"]=="OFFICIAL_ACTUAL",out
    assert out["official_actual"]["actual"]==4.0,out
    assert out["official_actual"]["actual_unit"]=="PCT_YOY"
    assert out["official_actual"]["derivation"]=="OFFICIAL_INDEX_DERIVED"
    assert out["official_actual"]["source_type"]=="BLS"
    snap=build_event_state(baseline(),event_id=e["event_id"],observed_at=date(),
        official_actual=out["official_actual"])
    assert snap["actual_verified"] is True
    assert snap["actual"]==4.0
    assert snap["event_cluster_id"] is None
    assert snap["cluster_evidence_status"]=="PARTIAL_NO_VERIFIED_CLUSTER_TIMING"
def test_bls_stale_august_rejected_no_false_actual():
    e=event("US-CPI-2026-10-14")
    out=poll_official_actual(e,now=date(),http_get=fake_bls("CUUR0000SA0",[
        row(2026,"M08",337),row(2025,"M09",325)
    ]))
    assert out["status"]=="WAIT_OFFICIAL"
    assert out["reason"]=="BLS_SEPTEMBER_NOT_LATEST"
def test_cpi_pre_release_no_network():
    e=event("US-CPI-2026-10-14")
    def forbidden(*a):raise AssertionError("PREFETCH")
    out=poll_official_actual(e,now=datetime(2026,10,14,12,29,tzinfo=UTC),http_get=forbidden)
    assert out["status"]=="WAIT_OFFICIAL"
    assert out["network_call_count"]==0
def test_ppi_september_index_mom():
    e=event("US-PPI-2026-10-15")
    out=poll_official_actual(e,now=date(),http_get=fake_bls("WPSFD4",[
       row(2026,"M09",160),row(2026,"M08",158),
    ]))
    assert out["status"]=="OFFICIAL_ACTUAL",out
    assert out["official_actual"]["actual"]==1.3
    assert out["official_actual"]["actual_unit"]=="PCT_MOM"
def test_bls_wrong_series_fails_closed():
    e=event("US-PPI-2026-10-15")
    out=poll_official_actual(e,now=date(),http_get=fake_bls("CUUR0000SA0",[
       row(2026,"M09",160),row(2026,"M08",158),
    ]))
    assert out["status"]=="INVALID_SOURCE_PAYLOAD"
    assert out["reason"]=="BLS_API_REDIRECT_UNTRUSTED"
def test_bls_http_forbidden_remains_wait():
    e=event("US-CPI-2026-10-14")
    out=poll_official_actual(e,now=date(),http_get=lambda *a:{"status_code":403,"error":"HTTP_403"})
    assert out["status"]=="WAIT_OFFICIAL"
    assert out["network_call_count"]==1
def test_retail_september_page_parse_and_stale_fail():
    e=event("US-RETAIL-SALES-2026-10-15")
    url="https://www.census.gov/retail/sales.html"
    text=("FOR IMMEDIATE RELEASE: Thursday, October 15, 2026 "
         "Advance Monthly Sales for Retail and Food Services "
         "Advance estimates of U.S. retail and food services sales for September 2026, "
         "adjusted for seasonal variation and holiday and trading-day differences, "
         "were $775 billion, up 0.8 percent (±0.3 percent) from the previous month.")
    response=lambda *a:{"status_code":200,"final_url":url,"body":text}
    out=poll_official_actual(e,now=date(),http_get=response)
    assert out["status"]=="OFFICIAL_ACTUAL",out
    assert out["official_actual"]["actual"]==0.8
    assert out["official_actual"]["source_type"]=="CENSUS"
    stale=response("x",1).copy();stale["body"]=text.replace("October 15","September 16").replace("September 2026","August 2026")
    out=poll_official_actual(e,now=date(),http_get=lambda *a:stale)
    assert out["status"]=="WAIT_OFFICIAL",out
def test_dispatch_m2_adapters_coverage_three_supported(tmp_path:Path):
    b=baseline()
    root=tmp_path/"research"
    publish_baseline(b,state_root=root)
    out=schedule_m2_event_jobs(state_root=root,baseline=b)
    assert out["jobs_created"]==3,out
    assert len(out["unsupported_event_ids"])==3,out
    assert set(out["unsupported_event_ids"])=={
      "US-REAL-EARNINGS-2026-10-14","US-IMPORT-EXPORT-PRICES-2026-10-16",
      "US-INDUSTRIAL-PRODUCTION-2026-10-16"}
