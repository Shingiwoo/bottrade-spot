from __future__ import annotations

"""Official Census annual economic schedule, 2026. Opt-in, read-only."""
from datetime import UTC,date,datetime
from html.parser import HTMLParser
from zoneinfo import ZoneInfo
from urllib.parse import urlparse
from urllib.request import Request,build_opener,HTTPRedirectHandler
from typing import Mapping,Sequence
from .macro_m9b_bea_week_discovery_v1 import _week,CalendarSourceError
import hashlib,re

SCHEMA="SPOT_V4_M9B_CENSUS_OFFICIAL_WEEK_DISCOVERY_V1"
URL="https://www.census.gov/economic-indicators/calendar-listview-{year}.html"
MAX_BYTES=1500000
NY=ZoneInfo("America/New_York");WIB=ZoneInfo("Asia/Jakarta")
class _Rows(HTMLParser):
 def __init__(self):super().__init__();self.rows=[];self.cells=[];self.row=False;self.cell=None
 def handle_starttag(self,tag,attrs):
  if tag=="tr":self.row=True;self.cells=[]
  if tag in ("th","td") and self.row:self.cell=[]
 def handle_data(self,value):
  if self.cell is not None:self.cell.append(value)
 def handle_endtag(self,tag):
  if tag in ("td","th") and self.cell is not None:
   self.cells.append(" ".join(" ".join(self.cell).split()));self.cell=None
  if tag=="tr" and self.row:
   if self.cells:self.rows.append(self.cells[:])
   self.row=False

def parse_census_schedule(raw:bytes,*,week_id:str,as_of:datetime)->dict:
 start,end=_week(week_id)
 if as_of.utcoffset() is None:raise CalendarSourceError("CENSUS_AS_OF_TZ_REQUIRED")
 if not isinstance(raw,bytes) or not 100<len(raw)<=MAX_BYTES:
  raise CalendarSourceError("CENSUS_HTML_BYTES_INVALID")
 text=raw.decode("latin-1",errors="replace")
 parser=_Rows();parser.feed(text)
 header=next((row for row in parser.rows if len(row)>=4 and row[:4]==
  ["Indicator","Release Date","Time","Period Covered"]),None)
 if header is None or len(parser.rows)<15:raise CalendarSourceError("CENSUS_OFFICIAL_ANNUAL_TABLE_INVALID")
 events=[];seen=set()
 for row in parser.rows:
  if len(row)<4:continue
  try:
   day=datetime.strptime(row[1],"%B %d, %Y").date()
  except ValueError:continue
  # A single source calendar may contain next year's rows, but only
  # target-week dates contribute. Do not trust a page with wrong year.
  if not start<=day<=end:continue
  if not re.fullmatch(r"(?:1[0-2]|0?[1-9]):[0-5][0-9] [AP]M",row[2]):
   raise CalendarSourceError("CENSUS_RELEASE_TIME_INVALID")
  naive=datetime.strptime(row[1]+" "+row[2],"%B %d, %Y %I:%M %p")
  eastern=naive.replace(tzinfo=NY)
  if eastern.astimezone(UTC).astimezone(NY).replace(tzinfo=None)!=naive:
   raise CalendarSourceError("CENSUS_DST_AMBIGUOUS_TIMESTAMP")
  utc=eastern.astimezone(UTC);name=row[0].strip()
  if not name:raise CalendarSourceError("CENSUS_EVENT_NAME_REQUIRED")
  key=hashlib.sha256((name.casefold()+"|"+utc.isoformat()).encode()).hexdigest()[:20]
  if key in seen:raise CalendarSourceError("CENSUS_DUPLICATE_DATE_NAME")
  seen.add(key)
  events.append({"discovery_id":"CENSUS-"+key,"event_name":name,
   "period_covered":row[3],"scheduled_at_utc":utc.isoformat(),
   "release_time_wib":utc.astimezone(WIB).isoformat(),
   "source_schedule":URL.format(year=start.year),
   "source_schedule_status":"OFFICIAL_SCHEDULE_UNAPPROVED",
   "importance":"UNASSESSED","consensus":None,"actual":None})
 # In the actual full 2026 annual calendar the month is present even if
 # it has no event this week. Distinguish genuine zero from wrong page.
 if not any(len(row)>=2 and f", {start.year}" in row[1] for row in parser.rows):
  raise CalendarSourceError("CENSUS_EXPECTED_YEAR_MISSING")
 return {"schema":SCHEMA,"status":"CENSUS_OFFICIAL_SCHEDULE_SUBSET",
  "week_id":week_id,"events":sorted(events,key=lambda e:e["scheduled_at_utc"]),
  "source_sha256":hashlib.sha256(raw).hexdigest(),
  "full_us_calendar_verified":False,"decision_authority":"NONE"}

class _Redirect(HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,url):
  parsed=urlparse(url)
  if (parsed.scheme,parsed.hostname)!=("https","www.census.gov"):
   raise CalendarSourceError("CENSUS_UNTRUSTED_REDIRECT")
  return super().redirect_request(req,fp,code,msg,headers,url)

def fetch_census_schedule(week_id:str)->bytes:
 start,_=_week(week_id)
 url=URL.format(year=start.year)
 req=Request(url,headers={"Accept":"text/html","User-Agent":"Mozilla/5.0"})
 try:
  with build_opener(_Redirect()).open(req,timeout=9) as resp:
   final=urlparse(resp.geturl())
   if (final.scheme,final.hostname)!=("https","www.census.gov") or resp.status!=200:
    raise CalendarSourceError("CENSUS_UNVERIFIED_ORIGIN")
   result=resp.read(MAX_BYTES+1)
 except (OSError,TimeoutError) as e:raise CalendarSourceError("CENSUS_HTTPS_UNAVAILABLE") from e
 if len(result)>MAX_BYTES:raise CalendarSourceError("CENSUS_RESPONSE_OVERSIZE")
 return result