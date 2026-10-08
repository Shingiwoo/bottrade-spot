from __future__ import annotations

"""FOMC official meeting calendar; minutes release DATE ONLY, no clock."""
from datetime import UTC,date,datetime
from urllib.parse import urlparse
from urllib.request import Request,build_opener,HTTPRedirectHandler
from html.parser import HTMLParser
from typing import Mapping,Sequence,Callable
import hashlib,re
from .macro_m9b_bea_week_discovery_v1 import _week,CalendarSourceError
from .macro_m9b_census_calendar_v1 import (
 parse_census_schedule,fetch_census_schedule,
)

SCHEMA="SPOT_V4_M9B_CENSUS_FED_OFFICIAL_WEEK_AUDIT_V1"
URL="https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm"
MAX_BYTES=1500000
_RELEASE=re.compile(
 r'fomcminutes(20\d{6})\.htm".{0,200}?\(Released (January|February|March|April|May|June|July|August|September|October|November|December) (\d{1,2}), (20\d{2})\)',
 re.DOTALL|re.IGNORECASE,
)
def parse_fomc_minutes_page(raw:bytes,*,week_id:str,as_of:datetime)->dict:
 start,end=_week(week_id)
 if as_of.utcoffset() is None:raise CalendarSourceError("FED_AS_OF_TZ_REQUIRED")
 if not isinstance(raw,bytes) or not 100<len(raw)<=MAX_BYTES:
  raise CalendarSourceError("FED_PAGE_BYTES_INVALID")
 text=raw.decode("utf-8",errors="replace")
 if "FOMC Meetings" not in text or "fomc-meeting" not in text:
  raise CalendarSourceError("FED_FOMC_CALENDAR_STRUCTURE_INVALID")
 events=[];seen=set()
 for matched in _RELEASE.finditer(text):
  meeting=matched.group(1)
  release=datetime.strptime(
   " ".join(matched.group(i) for i in (2,3,4)),"%B %d %Y"
  ).date()
  if not start<=release<=end:continue
  if int(meeting[:4])>release.year or int(meeting[:4])<release.year-1:
   raise CalendarSourceError("FED_MINUTES_MEETING_YEAR_INVALID")
  if meeting in seen:raise CalendarSourceError("FED_DUPLICATE_MINUTES_RELEASE")
  seen.add(meeting)
  events.append({"discovery_id":"FED-FOMC-MINUTES-"+meeting,
   "event_name":"FOMC Meeting Minutes",
   "meeting_reference_date":meeting[:4]+"-"+meeting[4:6]+"-"+meeting[6:8],
   "release_date_us_eastern":release.isoformat(),
   "release_time_us_eastern":None,
   "scheduled_at_utc":None,"release_time_wib":None,
   "precision":"OFFICIAL_DATE_ONLY_TIME_UNVERIFIED",
   "source_schedule":URL,"source_record_url":
    "https://www.federalreserve.gov/monetarypolicy/fomcminutes"+meeting+".htm",
   "importance":"UNASSESSED","consensus":None,"actual":None,
   "verification_status":"SOURCE_DATE_DISCOVERY_UNAPPROVED"})
 return {"schema":SCHEMA,"status":"FED_FOMC_MINUTES_DATE_ONLY_SUBSET",
  "week_id":week_id,"events":events,
  "source_sha256":hashlib.sha256(raw).hexdigest(),
  "full_federal_reserve_calendar_verified":False,
  "full_us_calendar_verified":False,"decision_authority":"NONE"}

class _Redirect(HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,url):
  parsed=urlparse(url)
  if (parsed.scheme,parsed.hostname)!=("https","www.federalreserve.gov"):
   raise CalendarSourceError("FED_UNTRUSTED_REDIRECT")
  return super().redirect_request(req,fp,code,msg,headers,url)
def fetch_fomc_minutes_page()->bytes:
 req=Request(URL,headers={"Accept":"text/html","User-Agent":"Mozilla/5.0"})
 try:
  with build_opener(_Redirect()).open(req,timeout=9) as response:
   final=urlparse(response.geturl())
   if (final.scheme,final.hostname)!=("https","www.federalreserve.gov") or response.status!=200:
    raise CalendarSourceError("FED_UNTRUSTED_ORIGIN")
   blob=response.read(MAX_BYTES+1)
 except (OSError,TimeoutError) as err:raise CalendarSourceError("FED_HTTPS_UNAVAILABLE") from err
 if len(blob)>MAX_BYTES:raise CalendarSourceError("FED_RESPONSE_OVERSIZE")
 return blob

def audit_census_fed_week(*,week_id:str,as_of:datetime,
 overlay_events:Sequence[Mapping]|None,
 census_fetcher:Callable[[],bytes]|None=None,
 fed_fetcher:Callable[[],bytes]|None=None)->dict:
 _week(week_id)
 if as_of.utcoffset() is None:raise CalendarSourceError("AUDIT_TIMEZONE_REQUIRED")
 current=list(overlay_events or [])
 inputs=(("census",lambda:parse_census_schedule(
  (census_fetcher or (lambda:fetch_census_schedule(week_id)))(),
  week_id=week_id,as_of=as_of)),
  ("fed",lambda:parse_fomc_minutes_page(
  (fed_fetcher or fetch_fomc_minutes_page)(),week_id=week_id,as_of=as_of)))
 out={};count=0
 for provider,fn in inputs:
  count+=0 if (census_fetcher if provider=="census" else fed_fetcher) else 1
  try:
   data=fn()
   unmatched=[]
   for event in data["events"]:
    if provider=="census":
     hit=any(str(e.get("event_name","")).casefold()==event["event_name"].casefold() and
       str(e.get("scheduled_at_utc","")).replace("Z","+00:00")==event["scheduled_at_utc"] for e in current)
    else:
     hit=any(str(e.get("event_name","")).casefold()=="fomc meeting minutes" and
       str(e.get("release_date_us_eastern",""))==event["release_date_us_eastern"] for e in current)
    if not hit:unmatched.append(event)
   out[provider]={"status":data["status"],"source_sha256":data["source_sha256"],
    "discovery_count":len(data["events"]), "unmatched_count":len(unmatched),
    "unmatched_events":unmatched}
  except (ValueError,OSError) as exc:
   out[provider]={"status":"WAIT_OFFICIAL_SOURCE","reason":str(exc),
                  "discovery_count":None,"unmatched_count":None,
                  "unmatched_events":[]}
 return {"schema":SCHEMA,"status":"CENSUS_FED_SUBSET_AUDIT",
   "providers":out,"week_id":week_id,"network_call_count":count,
   "all_official_calendar_sources_verified":False,
   "calendar_inventory_verified":False,
   "m9b_weekly_calendar_promotion":False,
   "canonical_pointer_mutation":False,
   "decision_authority":"NONE","execution_effect":"NONE"}