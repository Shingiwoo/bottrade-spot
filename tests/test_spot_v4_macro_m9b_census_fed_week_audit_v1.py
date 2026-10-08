from __future__ import annotations
from datetime import UTC,datetime
from importlib.util import spec_from_file_location,module_from_spec
from pathlib import Path
import json,sys,pytest

from screener_v33.spot_v4.macro_m9b_census_calendar_v1 import parse_census_schedule
from screener_v33.spot_v4.macro_m9b_census_fed_week_audit_v1 import (
 parse_fomc_minutes_page,audit_census_fed_week
)
from screener_v33.spot_v4.macro_m9b_bea_week_discovery_v1 import CalendarSourceError

NOW=datetime(2026,10,8,10,32,tzinfo=UTC)
WEEK="2026-10-05/2026-10-11"
ROOT=Path(__file__).resolve().parents[1]

def census():
 rows=[
  ("Indicator","Release Date","Time","Period Covered"),
  *[(f"Old {i}","January 9, 2026","8:30 AM","July 2025") for i in range(13)],
  ("U.S. International Trade in Goods and Services","October 6, 2026","8:30 AM","August 2026"),
  ("Monthly Wholesale Trade: Sales and Inventories","October 8, 2026","10:00 AM","August 2026"),
 ]
 return ("<html><table>"+
  "".join("<tr>"+"".join(f"<td>{value}</td>" for value in r)+"</tr>" for r in rows)+
  "</table></html>").encode()

def fed():
 return ("""<html><h4>2026 FOMC Meetings</h4><div class="fomc-meeting">
 <a href="/monetarypolicy/fomcminutes20260916.htm">HTML</a>
 <br> (Released October 07, 2026) </div>
 <div class="fomc-meeting"><strong>October</strong>27-28</div></html>""").encode()

def test_census_true_2026_annual_calendar_with_eastern_to_wib():
 out=parse_census_schedule(census(),week_id=WEEK,as_of=NOW)
 assert len(out["events"])==2
 assert [e["release_time_wib"] for e in out["events"]]==[
  "2026-10-06T19:30:00+07:00","2026-10-08T21:00:00+07:00"]
 assert all(e["actual"] is None and e["importance"]=="UNASSESSED" for e in out["events"])
 assert out["full_us_calendar_verified"] is False

def test_fed_release_date_not_intraday_or_wib_clock():
 out=parse_fomc_minutes_page(fed(),week_id=WEEK,as_of=NOW)
 assert len(out["events"])==1
 x=out["events"][0]
 assert x["release_date_us_eastern"]=="2026-10-07"
 assert x["release_time_wib"] is None
 assert x["scheduled_at_utc"] is None
 assert x["precision"]=="OFFICIAL_DATE_ONLY_TIME_UNVERIFIED"
 assert out["full_us_calendar_verified"] is False

def test_audit_detects_subset_gaps_without_overriding_source_identity():
 out=audit_census_fed_week(week_id=WEEK,as_of=NOW,overlay_events=[
  {"event_name":"DOL Initial Claims","scheduled_at_utc":"2026-10-08T12:30:00+00:00"}],
  census_fetcher=census,fed_fetcher=fed)
 assert out["providers"]["census"]["discovery_count"]==2
 assert out["providers"]["census"]["unmatched_count"]==2
 assert out["providers"]["fed"]["unmatched_count"]==1
 assert out["network_call_count"]==0
 assert out["calendar_inventory_verified"] is False
 assert out["m9b_weekly_calendar_promotion"] is False
 assert out["execution_effect"]=="NONE"

def test_provider_failure_does_not_silence_other_valid_provider():
 out=audit_census_fed_week(week_id=WEEK,as_of=NOW,overlay_events=[],
  census_fetcher=lambda:b"blocked",fed_fetcher=fed)
 assert out["providers"]["census"]["status"]=="WAIT_OFFICIAL_SOURCE"
 assert out["providers"]["fed"]["discovery_count"]==1
 assert out["calendar_inventory_verified"] is False

def test_duplicate_census_event_is_rejected():
 src=census().decode()
 extra="<tr><td>Monthly Wholesale Trade: Sales and Inventories</td><td>October 8, 2026</td><td>10:00 AM</td><td>August 2026</td></tr>"
 with pytest.raises(CalendarSourceError,match="DUPLICATE"):
  parse_census_schedule(src.replace("</table>",extra+"</table>").encode(),week_id=WEEK,as_of=NOW)

@pytest.mark.parametrize("bad",[
 b"",b"x"*1500001,b"<html></html>",
 census().replace(b"October 8, 2026",b"October 8, 2027"),
])
def test_bad_census_source_never_implies_full_calendar(bad):
 try:
  result=parse_census_schedule(bad,week_id=WEEK,as_of=NOW)
 except CalendarSourceError:
  return
 assert result["full_us_calendar_verified"] is False

def test_no_fomc_minutes_not_equal_complete_fed_event_inventory():
 out=parse_fomc_minutes_page(fed().replace(b"October 07, 2026",b"November 07, 2026"),
  week_id=WEEK,as_of=NOW)
 assert out["events"]==[]
 assert out["full_us_calendar_verified"] is False

def test_week_validation_fail_closed():
 with pytest.raises(CalendarSourceError):
  parse_census_schedule(census(),week_id="2026-10-05/2026-10-12",as_of=NOW)

def test_cli_readonly_m9e_overlay_preview(tmp_path,monkeypatch,capsys):
 src=ROOT/"tests/test_spot_v4_macro_m9b_calendar_overlay_bridge_v1.py"
 spec=spec_from_file_location("m9b_census_fed_overlay_fixture",src)
 mod=module_from_spec(spec);sys.modules[spec.name]=mod;spec.loader.exec_module(mod)
 root,base,_,_=mod.root_fixture(tmp_path)
 app=mod._cli()
 actual=audit_census_fed_week
 monkeypatch.setattr(app,"audit_census_fed_week",lambda **args:actual(
  **args,census_fetcher=census,fed_fetcher=fed))
 files={str(p):p.stat().st_mtime_ns for p in root.rglob("*.json")}
 monkeypatch.setattr(sys,"argv",["m9b","--week-id",base["week_id"],
  "--generated-at","2026-10-09T13:30:00+00:00",
  "--calendar-overlay-root",str(root),"--census-fed-live-calendar-probe"])
 assert app.main()==0
 out=json.loads(capsys.readouterr().out)
 assert out["census_fed_official_probe_status"]=="CENSUS_FED_SUBSET_AUDIT"
 assert out["census_fed_calendar_provider_statuses"]["census"]["unmatched_count"]==2
 assert out["census_fed_calendar_provider_statuses"]["fed"]["unmatched_events"][0]["release_time_wib"] is None
 assert out["calendar_inventory_verified"] is False
 assert out["m9b_gate_status"]=="WAIT_SOURCE"
 assert out["canonical_macro_pointer_mutation"] is False
 assert out["network_call_count"]==0
 assert files=={str(p):p.stat().st_mtime_ns for p in root.rglob("*.json")}

@pytest.mark.parametrize("flag",["--publish","--output"])
def test_census_fed_probe_disallows_publication(tmp_path,monkeypatch,flag):
 path=ROOT/"scripts/spot_v4_macro_weekly_source_packet_v1.py"
 spec=spec_from_file_location("m9b_census_fed_no_publish",path)
 app=module_from_spec(spec);sys.modules[spec.name]=app;spec.loader.exec_module(app)
 args=["m9b","--week-id",WEEK,"--calendar-overlay-root",str(tmp_path),
       "--census-fed-live-calendar-probe",flag]
 if flag=="--output":args.append(str(tmp_path/"out.json"))
 monkeypatch.setattr(sys,"argv",args)
 with pytest.raises(SystemExit) as err:app.main()
 assert err.value.code==2

def test_census_fed_requires_approved_overlay(tmp_path,monkeypatch):
 path=ROOT/"scripts/spot_v4_macro_weekly_source_packet_v1.py"
 spec=spec_from_file_location("m9b_census_fed_requires_overlay",path)
 app=module_from_spec(spec);sys.modules[spec.name]=app;spec.loader.exec_module(app)
 monkeypatch.setattr(sys,"argv",["m9b","--week-id",WEEK,"--census-fed-live-calendar-probe"])
 with pytest.raises(SystemExit) as err:app.main()
 assert err.value.code==2