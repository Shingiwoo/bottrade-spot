from __future__ import annotations
from datetime import UTC,datetime
from pathlib import Path
import importlib.util,json,sys
import pytest

from screener_v33.spot_v4.macro_m9b_bea_week_discovery_v1 import (
 parse_bea_week,audit_bea_week,CalendarSourceError,SCHEMA,
)

NOW=datetime(2026,10,8,10,10,tzinfo=UTC)
WEEK="2026-10-05/2026-10-11"

def html(*, year="2026", release="October 6 8:30 AM",
         title="U.S. International Trade in Goods and Services, August 2026"):
 rows=[
  ("January 8 8:30 AM","Old"),
  ("March 5 8:30 AM","Old"),
  ("April 8 8:30 AM","Old"),
  (release,title),
  ("December 23 8:30 AM","Later"),
 ]
 return ("<html><table><tr><th>Year "+year+"</th><th>x</th><th>Release</th></tr>"+
 "".join(f"<tr><td>{stamp}</td><td>News</td><td>{name}</td></tr>" for stamp,name in rows)+
 "</table></html>").encode()

def test_bea_official_schedule_uses_us_dst_and_wib_correctly():
 p=parse_bea_week(html(),week_id=WEEK,as_of=NOW)
 assert p["schema"]==SCHEMA
 assert p["calendar_inventory_verified"] is False
 assert len(p["events"])==1
 e=p["events"][0]
 assert e["scheduled_at_utc"]=="2026-10-06T12:30:00+00:00"
 assert e["release_time_wib"]=="2026-10-06T19:30:00+07:00"
 assert e["event_category"]=="TRADE"
 assert e["release_kind"]=="NEWS"
 assert e["importance"]=="UNASSESSED"
 assert e["verification_status"]=="SOURCE_DISCOVERY_UNAPPROVED"
 assert e["actual"] is None and e["consensus"] is None

def test_compare_m9e_subset_finds_missing_official_bea_trade_event():
 result=audit_bea_week(week_id=WEEK,as_of=NOW,overlay_events=[
  {"event_name":"Initial Jobless Claims","scheduled_at_utc":"2026-10-08T12:30:00+00:00"},
  {"event_name":"Michigan Preliminary Sentiment","scheduled_at_utc":"2026-10-09T14:00:00+00:00"},
 ],fetcher=html)
 assert result["status"]=="BEA_WEEK_GAPS_DETECTED"
 assert result["bea_discovered_count"]==1
 assert result["unmatched_bea_event_count"]==1
 assert result["unmatched_bea_events"][0]["event_category"]=="TRADE"
 assert result["calendar_inventory_verified"] is False
 assert result["m9b_weekly_calendar_promotion"] is False
 assert result["network_call_count"]==0

def test_exact_verified_bea_event_is_not_mislabeled_missing():
 source=parse_bea_week(html(),week_id=WEEK,as_of=NOW)["events"][0]
 result=audit_bea_week(week_id=WEEK,as_of=NOW,overlay_events=[
  {"event_name":source["event_name"],"scheduled_at_utc":source["scheduled_at_utc"]}
 ],fetcher=html)
 assert result["status"]=="BEA_SUBSET_NO_GAPS"
 assert result["unmatched_bea_event_count"]==0
 assert result["calendar_inventory_verified"] is False

@pytest.mark.parametrize("raw",[
 b"<html></html>",b"",b"A"*1500001,
 html(year="2027"),
])
def test_no_false_bea_complete_from_invalid_or_wrong_year_html(raw):
 result=audit_bea_week(week_id=WEEK,as_of=NOW,overlay_events=[],fetcher=lambda:raw)
 assert result["status"]=="WAIT_BEA_SOURCE"
 assert result["calendar_inventory_verified"] is False

def test_future_release_not_inserted_into_target_week():
 p=parse_bea_week(html(release="October 16 8:30 AM"),week_id=WEEK,as_of=NOW)
 assert p["events"]==[]

def test_invalid_week_rejected_not_guessed():
 with pytest.raises(CalendarSourceError):
  parse_bea_week(html(),week_id="2026-10-05/2026-10-12",as_of=NOW)

def test_m9b_overlay_calendar_preview_optin_bea_has_no_write(tmp_path,monkeypatch,capsys):
 from pathlib import Path
 src=Path(__file__).parents[1]/"tests/test_spot_v4_macro_m9b_calendar_overlay_bridge_v1.py"
 spec=importlib.util.spec_from_file_location("bea_m9b_overlay_test_fixture",src)
 fixture=importlib.util.module_from_spec(spec);sys.modules[spec.name]=fixture;spec.loader.exec_module(fixture)
 root,base,_,_=fixture.root_fixture(tmp_path)
 app=fixture._cli()
 # The sole live BEA network read is mocked; the approval overlay stays unchanged.
 from screener_v33.spot_v4.macro_m9b_bea_week_discovery_v1 import audit_bea_week as actual
 monkeypatch.setattr(app,"audit_bea_week",lambda **kw:actual(**kw,fetcher=html))
 before={str(p):p.stat().st_mtime_ns for p in root.rglob("*") if p.is_file()}
 monkeypatch.setattr(sys,"argv",["m9b","--week-id",base["week_id"],
  "--generated-at","2026-10-09T13:30:00Z",
  "--calendar-overlay-root",str(root),"--bea-live-calendar-probe"])
 assert app.main()==0
 out=json.loads(capsys.readouterr().out)
 assert out["bea_official_schedule_probe_status"]=="BEA_WEEK_GAPS_DETECTED"
 assert out["bea_missing_event_count"]==1
 assert out["calendar_inventory_verified"] is False
 assert out["m9b_gate_status"]!="READY_FOR_REASONING"
 assert out["weekly_source_packet_published"] is False
 assert out["canonical_macro_pointer_mutation"] is False
 assert out["network_call_count"]==0
 assert before=={str(p):p.stat().st_mtime_ns for p in root.rglob("*") if p.is_file()}

@pytest.mark.parametrize("flag",["--publish","--output"])
def test_bea_probe_forbids_canonical_write(tmp_path,monkeypatch,flag):
 from pathlib import Path
 src=Path(__file__).parents[1]/"scripts/spot_v4_macro_weekly_source_packet_v1.py"
 spec=importlib.util.spec_from_file_location("bea_m9b_forbid_writes",src)
 app=importlib.util.module_from_spec(spec);sys.modules[spec.name]=app;spec.loader.exec_module(app)
 args=["m9b","--week-id",WEEK,"--bea-live-calendar-probe",
       "--calendar-overlay-root",str(tmp_path),flag]
 if flag=="--output":args.append(str(tmp_path/"p.json"))
 monkeypatch.setattr(sys,"argv",args)
 with pytest.raises(SystemExit) as ex:app.main()
 assert ex.value.code==2

def test_bea_probe_alone_requires_overlay(tmp_path,monkeypatch):
 from pathlib import Path
 src=Path(__file__).parents[1]/"scripts/spot_v4_macro_weekly_source_packet_v1.py"
 spec=importlib.util.spec_from_file_location("bea_m9b_requires_overlay",src)
 app=importlib.util.module_from_spec(spec);sys.modules[spec.name]=app;spec.loader.exec_module(app)
 monkeypatch.setattr(sys,"argv",["m9b","--week-id",WEEK,"--bea-live-calendar-probe"])
 with pytest.raises(SystemExit) as ex:app.main()
 assert ex.value.code==2