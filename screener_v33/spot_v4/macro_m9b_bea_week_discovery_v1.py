from __future__ import annotations
"""Read-only official BEA weekly schedule; only a SUBSET of US events."""
from datetime import UTC,datetime,date,timedelta
from html.parser import HTMLParser
from urllib.parse import urlparse
from urllib.request import Request,build_opener,HTTPRedirectHandler
from zoneinfo import ZoneInfo
import hashlib,re
from typing import Any,Callable,Mapping,Sequence

SCHEMA="SPOT_V4_M9B_BEA_WEEK_DISCOVERY_V1"
URL="https://www.bea.gov/news/schedule/full"
WIB=ZoneInfo("Asia/Jakarta")
NY=ZoneInfo("America/New_York")
LIMIT=1500000
MONTHS="January February March April May June July August September October November December".split()
RELEASE=re.compile(r"^("+("|".join(MONTHS))+r") (\d{1,2}) (\d{1,2}):(\d{2}) (AM|PM)$")
YEAR=re.compile(r"^Year (20\d{2})$")
class CalendarSourceError(ValueError):pass
class _Rows(HTMLParser):
 def __init__(self):super().__init__();self.rows=[];self.cells=[];self.part=None;self.row=False;self.tables=0
 def handle_starttag(self,tag,attrs):
  if tag=="table":self.tables+=1
  if tag=="tr":self.row=True;self.cells=[]
  if tag in ("td","th") and self.row:self.part=[]
 def handle_data(self,data):
  if self.part is not None:self.part.append(data)
 def handle_endtag(self,tag):
  if tag in ("td","th") and self.part is not None:
   self.cells.append(" ".join(" ".join(self.part).split()));self.part=None
  if tag=="tr" and self.row:
   if self.cells:self.rows.append(self.cells[:])
   self.row=False
def _week(week_id):
 try:
  a,b=(date.fromisoformat(v) for v in week_id.split("/"))
  if (b-a).days!=6:raise ValueError
  return a,b
 except (ValueError,AttributeError) as exc:raise CalendarSourceError("WEEK_ID_INVALID") from exc
def parse_bea_week(raw:bytes,*,week_id:str,as_of:datetime)->dict:
 if as_of.utcoffset() is None:raise CalendarSourceError("AS_OF_TZ_REQUIRED")
 if not isinstance(raw,bytes) or not 100<len(raw)<=LIMIT:raise CalendarSourceError("BEA_BYTES_INVALID")
 rows=_Rows();rows.feed(raw.decode("utf-8",errors="replace"))
 if rows.tables<1 or len(rows.rows)<5:raise CalendarSourceError("BEA_RELEASE_TABLE_MISSING")
 start,end=_week(week_id);year=None;year_found=False;events=[];seen=set()
 for row in rows.rows:
  if not row:continue
  match=YEAR.fullmatch(row[0])
  if match:
   year=int(match[1]);year_found|=(year==start.year);continue
  match=RELEASE.fullmatch(row[0])
  if not match or year is None or len(row)<3:continue
  mon,day,hr,minute,am=match.groups()
  local=datetime.strptime(f"{mon} {day} {year} {hr}:{minute} {am}","%B %d %Y %I:%M %p").replace(tzinfo=NY)
  utc=local.astimezone(UTC)
  if not start<=utc.astimezone(WIB).date()<=end:continue
  label=" ".join(row[2].split())
  if not label:raise CalendarSourceError("EVENT_NAME_MISSING")
  key=hashlib.sha256((label+"|"+utc.isoformat()).encode()).hexdigest()[:18]
  if key in seen:raise CalendarSourceError("DUPLICATE_RELEASE")
  seen.add(key)
  category=("GDP" if "gross domestic product" in label.lower() else
            "PCE" if "personal income" in label.lower() else
            "TRADE" if "trade" in label.lower() else "OTHER")
  events.append({"discovery_id":"BEA-"+key,"event_name":label,"event_category":category,
                 "release_kind":"NEWS" if "ews" in str(row[1]).lower() else "DATA",
                 "importance":"UNASSESSED",
                 "scheduled_at_utc":utc.isoformat(),"release_time_wib":utc.astimezone(WIB).isoformat(),
                 "source_schedule":URL,"verification_status":"SOURCE_DISCOVERY_UNAPPROVED",
                 "consensus":None,"actual":None})
 if not year_found:raise CalendarSourceError("YEAR_TABLE_MISSING")
 return {"schema":SCHEMA,"status":"BEA_OFFICIAL_SCHEDULE_SUBSET",
         "week_id":week_id,"events":sorted(events,key=lambda x:x["scheduled_at_utc"]),
         "source_sha256":hashlib.sha256(raw).hexdigest(),
         "official_source_url":URL,"calendar_inventory_verified":False}
class _NoCrossHost(HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,url):
  p=urlparse(url)
  if (p.scheme,p.hostname)!=("https","www.bea.gov"):raise CalendarSourceError("UNTRUSTED_REDIRECT")
  return super().redirect_request(req,fp,code,msg,headers,url)
def _fetch()->bytes:
 req=Request(URL,headers={"Accept":"text/html","User-Agent":"Mozilla/5.0"})
 try:
  with build_opener(_NoCrossHost()).open(req,timeout=9) as resp:
   parsed=urlparse(resp.geturl())
   if (parsed.scheme,parsed.hostname)!=("https","www.bea.gov") or resp.status!=200:
    raise CalendarSourceError("BEA_ORIGIN_INVALID")
   result=resp.read(LIMIT+1)
 except (TimeoutError,OSError) as exc:raise CalendarSourceError("BEA_NETWORK_UNAVAILABLE") from exc
 if len(result)>LIMIT:raise CalendarSourceError("BEA_PAYLOAD_TOO_LARGE")
 return result
def audit_bea_week(*,week_id:str,as_of:datetime,overlay_events:Sequence[Mapping]|None,
                   fetcher:Callable[[],bytes]|None=None)->dict:
 _week(week_id)
 if as_of.utcoffset() is None:raise CalendarSourceError("AS_OF_TZ_REQUIRED")
 calls=0 if fetcher else 1
 try:parsed=parse_bea_week((fetcher or _fetch)(),week_id=week_id,as_of=as_of)
 except (CalendarSourceError,ValueError) as exc:
  return {"schema":SCHEMA,"status":"WAIT_BEA_SOURCE","reason":str(exc),
          "calendar_inventory_verified":False,"network_call_count":calls,
          "official_source_url":URL,"unmatched_bea_event_count":None,
          "decision_authority":"NONE","execution_effect":"NONE"}
 existing=list(overlay_events or [])
 unmatched=[row for row in parsed["events"]
            if not any(str(e.get("event_name","")).casefold()==row["event_name"].casefold() and
            str(e.get("scheduled_at_utc","")).replace("Z","+00:00")==row["scheduled_at_utc"] for e in existing)]
 return {"schema":SCHEMA,"status":"BEA_WEEK_GAPS_DETECTED" if unmatched else "BEA_SUBSET_NO_GAPS",
         "calendar_inventory_verified":False,"official_source_url":URL,
         "source_sha256":parsed["source_sha256"],"unmatched_bea_events":unmatched,
         "unmatched_bea_event_count":len(unmatched),"bea_discovered_count":len(parsed["events"]),
         "m9b_weekly_calendar_promotion":False,"network_call_count":calls,
         "decision_authority":"NONE","execution_effect":"NONE"}