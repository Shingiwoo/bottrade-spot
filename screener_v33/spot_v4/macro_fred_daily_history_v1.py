from __future__ import annotations

"""FRED official DAILY macro history: read-only, credential-safe, no M9F authority.

FRED observations and vintage dates are DATE-level; they are not intraday
ticks nor proof of the publication timestamp on an event day.
The broad trade-weighted dollar index DTWEXBGS is NOT ICE DXY.
"""
from datetime import UTC, date, datetime, timedelta
from typing import Any, Callable, Mapping
from urllib.parse import urlencode, urlparse
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError
from zoneinfo import ZoneInfo
import json
import math
import re

SCHEMA = "SPOT_V4_MACRO_FRED_DAILY_HISTORY_V1"
ENDPOINT = "https://api.stlouisfed.org/fred/series/observations"
# FRED is headquartered in St. Louis (America/Chicago). Around the winter
# 05:15 UTC timer fire, New York is already on the next calendar day while
# St. Louis is not; an NY-dated ALFRED vintage is then rejected (HTTP 400).
# Use the conservative source-local date consistently for request and parsing.
FRED_VINTAGE_TZ = ZoneInfo("America/Chicago")
SERIES = {
    "DGS2": {"label":"US_2Y_TREASURY_CONSTANT_MATURITY", "unit":"PERCENT_APY",
             "max_calendar_age_days":7,"lower":-5,"upper":30},
    "DGS10": {"label":"US_10Y_TREASURY_CONSTANT_MATURITY", "unit":"PERCENT_APY",
              "max_calendar_age_days":7,"lower":-5,"upper":30},
    "DTWEXBGS": {"label":"BROAD_TRADE_WEIGHTED_US_DOLLAR_INDEX_NOT_DXY",
                "unit":"INDEX_POINTS","max_calendar_age_days":14,"lower":20,"upper":500},
    "DCOILWTICO": {"label":"WTI_CUSHING_SPOT_DAILY_NOT_FUTURES",
                  "unit":"USD_PER_BARREL","max_calendar_age_days":14,"lower":-100,"upper":500},
}
AUTHORITY = {"decision_authority":"NONE","ready_effect":"NONE","execution_effect":"NONE"}


class FredDailySourceError(ValueError):
    pass


def _as_of_datetime(value: datetime) -> datetime:
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise FredDailySourceError("AS_OF_TIMEZONE_REQUIRED")
    return value.astimezone(UTC)


def _number(value: Any, spec: Mapping[str,Any]) -> float:
    if isinstance(value,bool):
        raise FredDailySourceError("FRED_INVALID_BOOLEAN")
    try:
        v=float(value)
    except (TypeError,ValueError) as exc:
        raise FredDailySourceError("FRED_NONNUMERIC_VALUE") from exc
    if not math.isfinite(v) or not spec["lower"]<=v<=spec["upper"]:
        raise FredDailySourceError("FRED_VALUE_OUT_OF_RANGE")
    return v


def fred_request_parameters(series_id: str, *, vintage_day: date) -> dict[str,str]:
    if series_id not in SERIES:
        raise FredDailySourceError("SERIES_NOT_ALLOWLISTED")
    return {
        "series_id":series_id, "file_type":"json",
        "realtime_start":vintage_day.isoformat(),
        "realtime_end":vintage_day.isoformat(),
        "observation_start":(vintage_day-timedelta(days=50)).isoformat(),
        "observation_end":vintage_day.isoformat(),
        "sort_order":"desc","limit":"40",
    }


def normalize_fred_observations(
    series_id: str,
    response: Mapping[str,Any],
    *,
    as_of: datetime,
    retrieved_at: datetime,
) -> dict[str,Any]:
    """A daily vintage/observation row, never an inferred release timestamp."""
    point=_as_of_datetime(as_of)
    fetched=_as_of_datetime(retrieved_at)
    if fetched>point or (point-fetched).total_seconds()>3600:
        raise FredDailySourceError("FRED_RETRIEVAL_NOT_CAUSAL")
    if series_id not in SERIES:
        raise FredDailySourceError("SERIES_NOT_ALLOWLISTED")
    spec=SERIES[series_id]
    vintage=point.astimezone(FRED_VINTAGE_TZ).date()
    if not isinstance(response,Mapping) or not isinstance(response.get("observations"),list):
        raise FredDailySourceError("FRED_OBSERVATIONS_SCHEMA_INVALID")
    if (response.get("realtime_start") not in (None,vintage.isoformat())
            or response.get("realtime_end") not in (None,vintage.isoformat())):
        raise FredDailySourceError("FRED_RESPONSE_VINTAGE_MISMATCH")
    by_date:dict[date,float]={}
    missing=0
    for record in response["observations"]:
        if not isinstance(record,Mapping):
            raise FredDailySourceError("FRED_OBSERVATION_NOT_OBJECT")
        try:
            day=date.fromisoformat(str(record.get("date") or ""))
        except ValueError as exc:
            raise FredDailySourceError("FRED_OBSERVATION_DATE_INVALID") from exc
        if day>vintage:
            raise FredDailySourceError("FRED_FUTURE_OBSERVATION_FORBIDDEN")
        if record.get("realtime_start") not in (None,vintage.isoformat()) or record.get("realtime_end") not in (None,vintage.isoformat()):
            raise FredDailySourceError("FRED_ROW_VINTAGE_MISMATCH")
        value=record.get("value")
        if value in (".",None,""):
            missing+=1
            continue
        parsed=_number(value,spec)
        if day in by_date and by_date[day]!=parsed:
            raise FredDailySourceError("FRED_DUPLICATED_DATE_CONFLICT")
        by_date[day]=parsed
    ordered=sorted(by_date.items(),reverse=True)
    if not ordered:
        status="WAIT_SOURCE"
        latest=None
        age=None
    else:
        latest=ordered[0]
        age=(vintage-latest[0]).days
        status="DAILY_AVAILABLE" if age<=spec["max_calendar_age_days"] else "STALE"
    return {
        "schema":SCHEMA,
        "status":status, "series_id":series_id,
        "instrument":spec["label"],"unit":spec["unit"],
        "frequency":"DAILY",
        "vintage_as_of_date":vintage.isoformat(),
        "publication_time":"UNKNOWN_DATE_ONLY",
        "intraday_eligible":False,
        "m9f_reaction_eligible":False,
        "observation_date":latest[0].isoformat() if latest else None,
        "value":latest[1] if latest else None,
        "calendar_age_days":age,
        "missing_value_rows":missing,
        "observations":[{"date":day.isoformat(),"value":val} for day,val in ordered[:25]],
        "as_of_utc":point.isoformat(),
        "retrieved_at_utc":fetched.isoformat(),
        "source_id":"FRED:"+series_id,
        "source_type":"FEDERAL_RESERVE",
        "publisher":"Federal Reserve Bank of St. Louis (FRED)",
        "reference":"https://fred.stlouisfed.org/series/"+series_id,
        "data_delay_possible":True,
        **AUTHORITY,
    }


def assemble_fred_daily_macro_history(
    responses: Mapping[str,Mapping[str,Any]],
    *,
    as_of: datetime,
    retrieved_at: Mapping[str,datetime],
) -> dict[str,Any]:
    """Pure deterministic assembly: explicit missing sources stay WAIT_SOURCE."""
    point=_as_of_datetime(as_of)
    rows={}
    reasons=[]
    for series in SERIES:
        data=responses.get(series)
        timestamp=retrieved_at.get(series)
        if data is None or timestamp is None:
            reasons.append(series+":MISSING_RESPONSE")
            continue
        try:
            rows[series]=normalize_fred_observations(series,data,as_of=point,retrieved_at=timestamp)
            if rows[series]["status"]!="DAILY_AVAILABLE":
                reasons.append(series+":"+rows[series]["status"])
        except FredDailySourceError as exc:
            reasons.append(series+":"+str(exc))
    return {
        "schema":SCHEMA,
        "status":"DAILY_HISTORY_READY" if not reasons else "WAIT_SOURCE",
        "as_of_utc":point.isoformat(),
        "series":rows,
        "missing_or_invalid":reasons,
        "m9f_reaction_eligible":False,
        "dxy_inferred_from_trade_weighted_index":False,
        "source_count":len(rows),
        "network_call_count":0,
        "pointer_mutation":False,
        **AUTHORITY,
    }


def to_weekly_historical_source_records(packet: Mapping[str,Any]) -> dict[str,dict[str,Any]]:
    """Feed M9B *historical_macro_series* only; NEVER its DXY/M9F fields."""
    if packet.get("schema")!=SCHEMA:
        raise FredDailySourceError("FRED_PACKET_SCHEMA_INVALID")
    rows={}
    for sid,data in (packet.get("series") or {}).items():
        if sid not in SERIES or data.get("status") not in ("DAILY_AVAILABLE","STALE"):
            continue
        rows[sid]={
            "status":"COMPLETE" if data["status"]=="DAILY_AVAILABLE" else "PARTIAL",
            "source_id":data["source_id"],
            "source_type":"FEDERAL_RESERVE",
            "publisher":data["publisher"],
            "reference":data["reference"],
            # M9B as_of denotes the time the source was inspected,
            # NOT the market observation timestamp.
            "as_of":data["retrieved_at_utc"],
            "fetched_at":data["retrieved_at_utc"],
            "delayed":True,
            "data":{
                "frequency":"DAILY","unit":data["unit"],
                "observations":data["observations"],
                "latest_observation_date":data["observation_date"],
                "vintage_as_of_date":data["vintage_as_of_date"],
                "publication_time":"UNKNOWN_DATE_ONLY",
                "intraday_eligible":False,
                "dxy_proxy":False,
            },
        }
    return rows


def _is_key_valid(api_key: str | None) -> bool:
    return isinstance(api_key,str) and bool(re.fullmatch(r"[A-Za-z0-9]{32}",api_key))


def fetch_fred_public_daily(
    *,
    api_key:str | None,
    as_of:datetime,
    timeout_seconds:float=7.0,
    request_fn:Callable[[str,Mapping[str,str],float],Mapping[str,Any]] | None=None,
) -> dict[str,Any]:
    """Credential-aware read-only four-source probe; never prints API key."""
    point=_as_of_datetime(as_of)
    if not _is_key_valid(api_key):
        return {
            "schema":SCHEMA,"status":"WAIT_CREDENTIAL",
            "missing_or_invalid":["FRED_API_KEY_UNAVAILABLE_OR_INVALID_FORMAT"],
            "network_call_count":0,"series":{},
            "m9f_reaction_eligible":False,"pointer_mutation":False,
            **AUTHORITY,
        }
    requester=request_fn or _https_fred_json
    vintage=point.astimezone(FRED_VINTAGE_TZ).date()
    responses={}
    retrieved={}
    missing=[]
    for sid in SERIES:
        try:
            params=fred_request_parameters(sid,vintage_day=vintage)
            params["api_key"]=api_key
            responses[sid]=requester(ENDPOINT,params,timeout_seconds)
            retrieved[sid]=datetime.now(UTC) if request_fn is None else point
        except FredDailySourceError as exc:
            missing.append(sid+":"+str(exc))
        except Exception:
            # No exception message/URL, since urllib errors may contain api_key.
            missing.append(sid+":FETCH_FAILED_REDACTED")
    # HTTP completes after as_of was captured; evaluate at real completion,
    # never falsely mark a retrieved timestamp as occurring in the past.
    completion=datetime.now(UTC) if request_fn is None else point
    result=assemble_fred_daily_macro_history(responses,as_of=completion,retrieved_at=retrieved)
    result["network_call_count"]=4
    failed_series={item.split(":",1)[0] for item in missing}
    result["missing_or_invalid"]=sorted(
        [item for item in result["missing_or_invalid"]
         if not (item.endswith(":MISSING_RESPONSE") and item.split(":",1)[0] in failed_series)]
        + missing
    )
    result["status"]="DAILY_HISTORY_READY" if not result["missing_or_invalid"] else "WAIT_SOURCE"
    return result


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        raise FredDailySourceError("FRED_HTTP_REDIRECT_REJECTED")


def _https_fred_json(endpoint:str, params:Mapping[str,str], timeout:float) -> Mapping[str,Any]:
    url=endpoint+"?"+urlencode(params)
    if endpoint!=ENDPOINT:
        raise FredDailySourceError("FRED_ENDPOINT_NOT_ALLOWED")
    req=Request(url,headers={"Accept":"application/json","User-Agent":"SpotV4-Macro-FRED-Daily/1.0"})
    opener=build_opener(_NoRedirect())
    try:
        with opener.open(req,timeout=timeout) as handle:
            final=urlparse(handle.geturl())
            if final.scheme!="https" or final.hostname!="api.stlouisfed.org" or final.path!="/fred/series/observations":
                raise FredDailySourceError("FRED_RESPONSE_HOST_INVALID")
            if handle.status!=200:
                raise FredDailySourceError("FRED_HTTP_STATUS_NOT_200")
            content=handle.read(350_001)
            if len(content)>350_000:
                raise FredDailySourceError("FRED_BODY_TOO_LARGE")
        body=json.loads(content)
    except HTTPError as exc:
        raise FredDailySourceError("FRED_HTTP_"+str(exc.code)) from None
    except (URLError,TimeoutError,OSError):
        raise FredDailySourceError("FRED_NETWORK_UNAVAILABLE") from None
    except (ValueError,UnicodeError):
        raise FredDailySourceError("FRED_JSON_INVALID") from None
    if not isinstance(body,Mapping):
        raise FredDailySourceError("FRED_RESPONSE_NOT_OBJECT")
    return body