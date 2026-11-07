"""Original WebAnalisa primary-publisher schedule evidence port for BS M9B.\n\nExact original WA blob: 29512d0a8334059eb16e941759a861b0a0ca0609\nOnly the local _week import path changed. No scheduler, M1/M2 publication or orders.\n\nPrimary-publisher schedule evidence for DoL UI claims and U-M sentiment.

DoL: recurring official RULE, not an individually dated confirmation.
UM: an explicitly printed NEXT release date.
Neither is complete weekly calendar, actual, forecast or M9E approval.
"""
from __future__ import annotations
from datetime import UTC,date,datetime,timedelta
from hashlib import sha256
from html.parser import HTMLParser
import re
from urllib.parse import urlparse
from urllib.request import Request,HTTPRedirectHandler,build_opener
from urllib.error import HTTPError,URLError
from zoneinfo import ZoneInfo
from screener_v33.spot_v4.macro_m9b_bea_week_discovery_v1 import _week

DOL_URL="https://oui.doleta.gov/unemploy/archive.asp"
UM_URL="https://www.sca.isr.umich.edu/"
BLS_ICS_URL="https://www.bls.gov/schedule/news_release/bls.ics"
NY=ZoneInfo("America/New_York")
WIB=ZoneInfo("Asia/Jakarta")
MAX_HTML=260_000
AUTH={"decision_authority":"NONE","ready_effect":"NONE","execution_effect":"NONE"}
MONTHS="January February March April May June July August September October November December".split()
WEEKDAYS="Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()
SCHEMA="WEBANALISA_PRIMARY_PUBLISHER_SCHEDULE_SUBSET_V1"


class PrimaryScheduleError(ValueError):
    pass


class _StrictRedirect(HTTPRedirectHandler):
    def __init__(self,hostname:str,path:str):
        super().__init__();self.host=hostname;self.path=path
    def redirect_request(self,req,fp,code,msg,headers,url):
        p=urlparse(url)
        if (p.scheme,p.hostname,p.path)!=("https",self.host,self.path):
            raise PrimaryScheduleError("PRIMARY_SOURCE_REDIRECT_UNTRUSTED")
        return super().redirect_request(req,fp,code,msg,headers,url)


def _fetch(url:str)->bytes:
    p=urlparse(url)
    host,path=p.hostname,p.path
    if url not in (DOL_URL,UM_URL,BLS_ICS_URL):
        raise PrimaryScheduleError("PRIMARY_SOURCE_NOT_ALLOWLISTED")
    try:
        with build_opener(_StrictRedirect(host,path)).open(
            Request(url,headers={
                "User-Agent": ("Mozilla/5.0 (compatible; public-research-bot)"
                               if url==BLS_ICS_URL else "WEB-ANALISA/1.0"),
                "Accept":"text/calendar" if url==BLS_ICS_URL else "text/html",
            }),timeout=9
        ) as resp:
            final=urlparse(resp.geturl())
            if resp.status!=200 or (final.scheme,final.hostname,final.path)!=(
                 "https",host,path):
                raise PrimaryScheduleError("PRIMARY_SOURCE_ORIGIN_INVALID")
            raw=resp.read(MAX_HTML+1)
    except HTTPError as ex:
        try:ex.close()
        except OSError:pass
        raise PrimaryScheduleError("PRIMARY_SOURCE_HTTP_UNAVAILABLE") from None
    except (OSError,URLError,TimeoutError,PrimaryScheduleError):
        raise PrimaryScheduleError("PRIMARY_SOURCE_NETWORK_UNAVAILABLE") from None
    if not 100<=len(raw)<=MAX_HTML:
        raise PrimaryScheduleError("PRIMARY_SOURCE_BODY_SIZE_INVALID")
    return raw


class _Reader(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts=[]
        self.skip=0
    def handle_starttag(self,tag,attrs):
        if tag in ("script","style","noscript"):self.skip+=1
    def handle_endtag(self,tag):
        if tag in ("script","style","noscript"):self.skip=max(0,self.skip-1)
    def handle_data(self,data):
        if not self.skip and data.strip():
            self.parts.append(" ".join(data.split()))


def _text(raw:bytes)->str:
    if not isinstance(raw,bytes) or not 100<=len(raw)<=MAX_HTML:
        raise PrimaryScheduleError("PRIMARY_SOURCE_BODY_SIZE_INVALID")
    p=_Reader()
    try:p.feed(raw.decode("utf-8"))
    except (UnicodeError,ValueError) as ex:
        raise PrimaryScheduleError("PRIMARY_HTML_INVALID") from ex
    # Join with spaces; HTML text split across nodes still matches.
    return " ".join(p.parts)


def _event(event_name:str,date_et:date,hour:int,minute:int,source_url:str,
           source_kind:str,precision:str,raw:bytes)->dict:
    dt=datetime(date_et.year,date_et.month,date_et.day,hour,minute,tzinfo=NY)
    if dt.astimezone(NY).date()!=date_et:
        raise PrimaryScheduleError("PRIMARY_DST_DATE_INVALID")
    return {
        "event_name":event_name,
        "release_date_us_eastern":date_et.isoformat(),
        "scheduled_at_utc":dt.astimezone(UTC).isoformat(),
        "release_time_wib":dt.astimezone(WIB).isoformat(),
        "source_url":source_url,
        "source_kind":source_kind,
        "time_precision":precision,
        "source_sha256":sha256(raw).hexdigest(),
        "approval_status":"PRIMARY_DISCOVERED_NOT_M9E_APPROVED",
        "consensus":None,"actual":None,
    }


def parse_dol_week(raw:bytes,*,week_id:str)->dict:
    start,end=_week(week_id)
    t=_text(raw)
    if not re.search(r"Publication Schedule:\s*The UI Weekly Claims News Release is published each week on Thursday morning at 8:30am EST",t):
        raise PrimaryScheduleError("DOL_PUBLICATION_RULE_MISSING")
    marker="following is a list of dates when the weekly news release will be published on a day other than Thursday:"
    if marker not in t:
        raise PrimaryScheduleError("DOL_EXCEPTION_LIST_MISSING")
    tail=t.split(marker,1)[1][:1500]
    date_re=r"\b(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),\s+(?:"+"|".join(MONTHS)+r")\s+\d{1,2},\s+\d{4}\b"
    exceptions={}
    for matched in re.findall(date_re,tail):
        weekday,actual=matched.split(", ",1)
        try:d=datetime.strptime(actual,"%B %d, %Y").date()
        except ValueError as ex:raise PrimaryScheduleError("DOL_EXCEPTION_DATE_INVALID") from ex
        if d.strftime("%A")!=weekday:
            raise PrimaryScheduleError("DOL_EXCEPTION_WEEKDAY_INVALID")
        # Exception must be an official WEDNESDAY alternative to Thurs.
        if d.weekday()!=2:
            raise PrimaryScheduleError("DOL_EXCEPTION_WEEKDAY_NOT_WEDNESDAY")
        monday=d-timedelta(days=d.weekday())
        if monday in exceptions:
            raise PrimaryScheduleError("DOL_DUPLICATE_EXCEPTION_WEEK")
        exceptions[monday]=d
    # Strict expectations for the official 2026/2027 page as fetched:
    # until a source refresh updates the exceptions, fail closed.
    if date(2026,11,23) not in exceptions:
        raise PrimaryScheduleError("DOL_2026_EXCEPTION_ATTESTATION_MISSING")
    if start.year not in (2026,2027):
        raise PrimaryScheduleError("DOL_RULE_COVERAGE_YEAR_NOT_ATTESTED")
    thu=start+timedelta(days=3)
    scheduled=exceptions.get(start,thu)
    if not start<=scheduled<=end:
        raise PrimaryScheduleError("DOL_TARGET_WEEK_MISMATCH")
    event=_event("U.S. Weekly Initial Jobless Claims",scheduled,8,30,
                 DOL_URL,"OFFICIAL_DOL_RULE_DERIVED",
                 "PRIMARY_PUBLISHER_RECURRING_ET_RULE_NOT_INDIVIDUAL_DATE",raw)
    return {"status":"DOL_OFFICIAL_RECURRING_RULE_SUBSET",
            "events":[event],"source_sha256":sha256(raw).hexdigest(),
            "individually_listed_week_event":False,
            "full_us_calendar_verified":False,**AUTH}


def parse_um_week(raw:bytes,*,week_id:str)->dict:
    start,end=_week(week_id)
    t=_text(raw)
    expr=(r"Next data release:\s*(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),\s+"
         r"("+ "|".join(MONTHS)+r")\s+(\d{1,2}),\s+(\d{4})"
         r"\s+for\s+Final\s+([A-Z][a-z]+)\s+data\s+at\s+(\d{1,2})(?::(\d{2}))?\s*(am|pm)\s*ET")
    m=re.search(expr,t)
    if m is None:
        raise PrimaryScheduleError("UM_EXPLICIT_NEXT_RELEASE_MISSING")
    weekday,month,day,year,period,clock,minute,ampm=m.groups()
    try:official_date=date(int(year),MONTHS.index(month)+1,int(day))
    except ValueError as ex:raise PrimaryScheduleError("UM_DATE_INVALID") from ex
    if official_date.strftime("%A")!=weekday:
        raise PrimaryScheduleError("UM_WEEKDAY_MISMATCH")
    hr=int(clock)%12+(12 if ampm=="pm" else 0)
    minute=int(minute or 0)
    if not 0<=minute<60:
        raise PrimaryScheduleError("UM_CLOCK_INVALID")
    if not start<=official_date<=end:
        return {"status":"UM_NEXT_RELEASE_OUTSIDE_TARGET_WEEK",
                "events":[],"source_sha256":sha256(raw).hexdigest(),
                "full_us_calendar_verified":False,**AUTH}
    event=_event("University of Michigan Consumer Sentiment — Final "+period,
                 official_date,hr,minute,UM_URL,
                 "UNIVERSITY_MICHIGAN_EXPLICIT_NEXT_RELEASE",
                 "PRIMARY_PUBLISHER_EXPLICIT_ET_CLOCK",raw)
    return {"status":"UM_EXPLICIT_NEXT_RELEASE_VERIFIED",
            "events":[event],"source_sha256":sha256(raw).hexdigest(),
            "full_us_calendar_verified":False,**AUTH}


def audit_primary_week(*,week_id:str,fetcher=None)->dict:
    # Partial source failure is visible per publisher, but never reaches
    # original source READY or an invented complete event inventory.
    result={"schema":SCHEMA,"status":"WAIT_PRIMARY_SCHEDULE_SOURCE",
            "week_id":week_id,"publishers":{},"candidate_events":[],
            "full_us_calendar_verified":False,
            "m9b_weekly_calendar_promotion":False,
            "m9e_official_actual_published":False,**AUTH}
    try:_week(week_id)
    except (TypeError,ValueError):return result
    fetch=fetcher or _fetch
    for name,url,parser in (
        ("dol",DOL_URL,parse_dol_week),("michigan",UM_URL,parse_um_week)
    ):
        try:
            raw=fetch(url)
            parsed=parser(raw,week_id=week_id)
            item={"status":parsed["status"],
                  "source_sha256":parsed["source_sha256"],
                  "events":parsed["events"]}
        except (PrimaryScheduleError,OSError,ValueError,TypeError):
            item={"status":"WAIT_PRIMARY_PUBLISHER_SOURCE",
                  "source_sha256":None,"events":[]}
        result["publishers"][name]=item
        result["candidate_events"].extend(item["events"])
    if (result["publishers"]["dol"]["status"]=="DOL_OFFICIAL_RECURRING_RULE_SUBSET"
        and result["publishers"]["michigan"]["status"] in (
            "UM_EXPLICIT_NEXT_RELEASE_VERIFIED",
            "UM_NEXT_RELEASE_OUTSIDE_TARGET_WEEK")):
        result["status"]="PRIMARY_PUBLISHER_DISCOVERY_SUBSET"
    return result


def parse_bls_ics_week(raw:bytes,*,week_id:str)->dict:
    """Official BLS calendar iCalendar subset (never consensus or M9B promotion).

    Accept only agency-owned VEVENT DTSTART;TZID=US-Eastern exact releases.
    Invalid event/timezone fails closed; dates are projected to WIB, not guessed.
    """
    start,end=_week(week_id)
    if not isinstance(raw,bytes) or not 100<=len(raw)<=MAX_HTML:
        raise PrimaryScheduleError("BLS_ICS_BODY_SIZE_INVALID")
    try:
        text=raw.decode("utf-8")
    except UnicodeError as ex:
        raise PrimaryScheduleError("BLS_ICS_UTF8_INVALID") from ex
    if ("BEGIN:VCALENDAR" not in text or "END:VCALENDAR" not in text
            or "Bureau of Labor Statistics" not in text
            or "BEGIN:VEVENT" not in text):
        raise PrimaryScheduleError("BLS_ICS_PUBLISHER_SCHEMA_INVALID")
    # RFC5545 line folding is whitespace-prefixed. Preserve value bytes other
    # than the mandated folding; no calendar semantics inferred from HTML.
    lines=[]
    for line in text.replace("\r\n","\n").split("\n"):
        if line.startswith((" ","\t")) and lines:
            lines[-1]+=line[1:]
        else:
            lines.append(line)
    events=[];seen=set();active=False;row={}
    for line in lines:
        if line=="BEGIN:VEVENT":
            if active:raise PrimaryScheduleError("BLS_ICS_NESTED_EVENT")
            active=True;row={}
        elif line=="END:VEVENT":
            if not active:raise PrimaryScheduleError("BLS_ICS_END_WITHOUT_START")
            active=False
            fields=("UID","SUMMARY","DTSTART;TZID=US-Eastern")
            if any(not row.get(k) for k in fields):
                raise PrimaryScheduleError("BLS_ICS_REQUIRED_EVENT_FIELD_MISSING")
            stamp=row["DTSTART;TZID=US-Eastern"]
            try:
                local=datetime.strptime(stamp,"%Y%m%dT%H%M%S").replace(tzinfo=NY)
            except ValueError as ex:
                raise PrimaryScheduleError("BLS_ICS_DATE_INVALID") from ex
            if local.strftime("%Y%m%dT%H%M%S")!=stamp:
                raise PrimaryScheduleError("BLS_ICS_DATE_AMBIGUOUS")
            utc=local.astimezone(UTC)
            if not start<=utc.astimezone(WIB).date()<=end:
                continue
            name=row["SUMMARY"].strip()
            if not 2<=len(name)<=150 or any(ord(ch)<32 for ch in name):
                raise PrimaryScheduleError("BLS_ICS_EVENT_NAME_INVALID")
            identity=(row["UID"],stamp)
            if identity in seen:raise PrimaryScheduleError("BLS_ICS_DUPLICATE_EVENT")
            seen.add(identity)
            event=_event(name,local.date(),local.hour,local.minute,
                         BLS_ICS_URL,"OFFICIAL_BLS_ICS_EXACT_RELEASE",
                         "PRIMARY_PUBLISHER_EXACT_ET_CLOCK",raw)
            events.append(event)
        elif active and ":" in line:
            k,v=line.split(":",1)
            if k in ("UID","SUMMARY","DTSTART;TZID=US-Eastern"):
                if k in row:raise PrimaryScheduleError("BLS_ICS_DUPLICATE_FIELD")
                row[k]=v
    if active:raise PrimaryScheduleError("BLS_ICS_EVENT_NOT_CLOSED")
    return {"status":"BLS_OFFICIAL_ICS_SUBSET","events":sorted(
                events,key=lambda x:x["scheduled_at_utc"]),
            "source_sha256":sha256(raw).hexdigest(),
            "full_us_calendar_verified":False,**AUTH}


def audit_bls_week(*,week_id:str,fetcher=None)->dict:
    """No write/approval, fail closed if the official BLS feed is unavailable."""
    try:
        _week(week_id)
        parsed=parse_bls_ics_week((fetcher or _fetch)(BLS_ICS_URL),week_id=week_id)
        return {"schema":SCHEMA,"week_id":week_id,**parsed,
                "m9b_weekly_calendar_promotion":False,
                "consensus_verified":False,
                "network_call_count":0 if fetcher else 1}
    except (PrimaryScheduleError,OSError,ValueError,TypeError):
        return {"schema":SCHEMA,"week_id":week_id,"status":"WAIT_BLS_SOURCE",
                "events":[],"source_sha256":None,
                "full_us_calendar_verified":False,
                "m9b_weekly_calendar_promotion":False,"consensus_verified":False,
                "network_call_count":0 if fetcher else 1,**AUTH}
