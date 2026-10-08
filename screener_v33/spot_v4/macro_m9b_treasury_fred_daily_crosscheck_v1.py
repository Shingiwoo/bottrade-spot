from __future__ import annotations

"""Off-line U.S. Treasury daily 2Y/10Y XML vs FRED DAILY date/values.

The supplied XML bytes are not proof of HTTP-origin or an exchange quote.
Daily rates NEVER substitute for ICE DXY or intraday M9F US2Y/US10Y.
No network/file write performed by this module.
"""
from datetime import UTC, date, datetime
from typing import Any, Mapping
from xml.etree import ElementTree as ET
import hashlib
import math

SCHEMA="SPOT_V4_M9B_TREASURY_FRED_DAILY_RATES_CROSSCHECK_V1"
ATOM="{http://www.w3.org/2005/Atom}"
META="{http://schemas.microsoft.com/ado/2007/08/dataservices/metadata}"
DATA="{http://schemas.microsoft.com/ado/2007/08/dataservices}"
MAX_XML_BYTES=2_000_000

class TreasuryDailyCrosscheckError(ValueError):
    pass

def _rate(value:Any)->float:
    if isinstance(value,bool):
        raise TreasuryDailyCrosscheckError("RATE_BOOLEAN_FORBIDDEN")
    try:
        number=float(value)
    except (ValueError,TypeError,OverflowError) as e:
        raise TreasuryDailyCrosscheckError("RATE_NONNUMERIC") from e
    if not math.isfinite(number) or not -5<=number<=30:
        raise TreasuryDailyCrosscheckError("RATE_OUT_OF_RANGE")
    return number

def parse_treasury_daily_yield_xml(blob:bytes,*,as_of:datetime)->dict[str,Any]:
    if not isinstance(as_of,datetime) or as_of.utcoffset() is None:
        raise TreasuryDailyCrosscheckError("AS_OF_TIMEZONE_REQUIRED")
    if not isinstance(blob,bytes) or not 0<len(blob)<=MAX_XML_BYTES:
        raise TreasuryDailyCrosscheckError("XML_BYTES_EMPTY_OR_OVER_LIMIT")
    if b"<!DOCTYPE" in blob.upper() or b"<!ENTITY" in blob.upper():
        raise TreasuryDailyCrosscheckError("XML_DTD_OR_ENTITIES_FORBIDDEN")
    try:
        root=ET.fromstring(blob)
    except ET.ParseError as e:
        raise TreasuryDailyCrosscheckError("TREASURY_XML_PARSE_FAILED") from e
    if root.tag!=ATOM+"feed":
        raise TreasuryDailyCrosscheckError("NOT_TREASURY_ATOM_FEED")
    rows={}
    for entry in root.findall(ATOM+"entry"):
        properties=entry.find("./"+ATOM+"content/"+META+"properties")
        if properties is None:
            raise TreasuryDailyCrosscheckError("TREASURY_ENTRY_SCHEMA_INVALID")
        stamp=properties.findtext(DATA+"NEW_DATE")
        v2=properties.findtext(DATA+"BC_2YEAR")
        v10=properties.findtext(DATA+"BC_10YEAR")
        if stamp is None or v2 is None or v10 is None:
            # Treasury sometimes publishes missing tenors; must not
            # pretend the row is complete.
            continue
        try:
            day=date.fromisoformat(stamp[:10])
        except (ValueError,TypeError) as e:
            raise TreasuryDailyCrosscheckError("TREASURY_DATE_INVALID") from e
        if day>as_of.astimezone(UTC).date():
            raise TreasuryDailyCrosscheckError("TREASURY_FUTURE_DAY_FORBIDDEN")
        value={"DGS2":_rate(v2),"DGS10":_rate(v10)}
        if day in rows and rows[day]!=value:
            raise TreasuryDailyCrosscheckError("TREASURY_DUPLICATED_DATE_CONFLICT")
        rows[day]=value
    if not rows:
        raise TreasuryDailyCrosscheckError("NO_COMPLETE_TREASURY_2Y_10Y_ROWS")
    observed=max(rows)
    if (as_of.astimezone(UTC).date()-observed).days>7:
        raise TreasuryDailyCrosscheckError("TREASURY_DAILY_YIELD_STALE")
    return {
        "schema":SCHEMA,
        "latest_observation_date":observed.isoformat(),
        "observation_count":len(rows),
        "latest_values_percent":rows[observed],
        "rows":{key.isoformat():val for key,val in rows.items()},
        "xml_sha256":hashlib.sha256(blob).hexdigest(),
        "observation_frequency":"DAILY",
        "publication_time":"UNKNOWN_DATE_ONLY",
        "fetch_origin_verified":False,
        "source_claim":"OPERATOR_SUPPLIED_TREASURY_ATOM_XML",
        "official_reference":"https://home.treasury.gov/treasury-daily-interest-rate-xml-feed",
        "decision_authority":"NONE",
    }

def compare_treasury_with_fred(
    blob:bytes,fred_historical:Mapping[str,Any],*,as_of:datetime,
    max_discrepancy_basis_points:float=2.0,
)->dict[str,Any]:
    treasury=parse_treasury_daily_yield_xml(blob,as_of=as_of)
    if max_discrepancy_basis_points<=0:
        raise TreasuryDailyCrosscheckError("INVALID_TOLERANCE")
    datasets={}
    if not isinstance(fred_historical,Mapping):
        raise TreasuryDailyCrosscheckError("FRED_HISTORY_REQUIRED")
    for sid in ("DGS2","DGS10"):
        item=fred_historical.get(sid)
        data=item.get("data") if isinstance(item,Mapping) else None
        if not isinstance(data,Mapping) or data.get("frequency")!="DAILY" or data.get("intraday_eligible") is not False or data.get("unit")!="PERCENT_APY":
            raise TreasuryDailyCrosscheckError("FRED_DAILY_RATE_IDENTITY_REQUIRED")
        records=data.get("observations")
        if not isinstance(records,list):
            raise TreasuryDailyCrosscheckError("FRED_HISTORY_ROWS_REQUIRED")
        observations={}
        for row in records:
            if not isinstance(row,Mapping):
                raise TreasuryDailyCrosscheckError("FRED_ROW_INVALID")
            try:
                day=date.fromisoformat(str(row.get("date")))
            except ValueError as e:
                raise TreasuryDailyCrosscheckError("FRED_DATE_INVALID") from e
            value=_rate(row.get("value"))
            if day in observations and observations[day]!=value:
                raise TreasuryDailyCrosscheckError("FRED_DATE_CONFLICT")
            observations[day]=value
        datasets[sid]=observations
    treasury_dates={date.fromisoformat(x) for x in treasury["rows"]}
    common=treasury_dates.intersection(datasets["DGS2"],datasets["DGS10"])
    if not common:
        return {
            "schema":SCHEMA,"status":"WAIT_COMMON_OBSERVATION_DATE",
            "reason":"NO_TREASURY_FRED_MATCHING_DAILY_DATE",
            "latest_treasury_observation_date":treasury["latest_observation_date"],
            "treasury_xml_sha256":treasury["xml_sha256"],
            "dxy_status":"UNAVAILABLE","intraday_eligible":False,
            "m9f_reaction_eligible":False,"m9b_core_cross_market_promotion":False,
            "network_call_count":0,"source_origin_verified":False,
            "decision_authority":"NONE",
        }
    day=max(common)
    output={}
    for sid in ("DGS2","DGS10"):
        t=treasury["rows"][day.isoformat()][sid]
        f=datasets[sid][day]
        delta=round(abs(t-f)*100,6)
        output[sid]={"treasury_value_percent":t,"fred_value_percent":f,
                     "absolute_discrepancy_basis_points":delta,
                     "agreement_within_tolerance":delta<=max_discrepancy_basis_points}
    all_match=all(v["agreement_within_tolerance"] for v in output.values())
    if day.isoformat()!=treasury["latest_observation_date"]:
        status="WAIT_LATEST_TREASURY_DATE_NOT_ALIGNED"
    elif all_match:
        status="DAILY_RATES_VALUES_MATCH_ORIGIN_UNVERIFIED"
    else:
        status="WAIT_TREASURY_FRED_RATE_MISMATCH"
    spread=round((output["DGS10"]["fred_value_percent"]-output["DGS2"]["fred_value_percent"])*100,6)
    return {
        "schema":SCHEMA,"status":status,
        "observation_date":day.isoformat(),
        "observation_frequency":"DAILY",
        "treasury_xml_sha256":treasury["xml_sha256"],
        "treasury_observation_count":treasury["observation_count"],
        "rates":output,"fred_2s10s_spread_basis_points":spread,
        "publication_time":"UNKNOWN_DATE_ONLY",
        "source_origin_verified":False,
        "dxy_status":"UNAVAILABLE",
        "us2y_us10y_intraday_quote_status":"UNAVAILABLE",
        "intraday_eligible":False,"m9f_reaction_eligible":False,
        "m9b_core_cross_market_promotion":False,
        "network_call_count":0,
        "decision_authority":"NONE",
        "execution_effect":"NONE",
    }

def derive_fred_daily_2s10s_context(
    fred_historical:Mapping[str,Any],*,snapshot_sha256:str,
)->dict[str,Any]:
    """Rate-curve context from SAME dated FRED daily observations only."""
    if (not isinstance(snapshot_sha256,str) or len(snapshot_sha256)!=64
            or any(c not in "0123456789abcdef" for c in snapshot_sha256)):
        raise TreasuryDailyCrosscheckError("FRED_CACHE_PROVENANCE_HASH_REQUIRED")
    if not isinstance(fred_historical,Mapping):
        raise TreasuryDailyCrosscheckError("FRED_DAILY_SERIES_REQUIRED")
    data={}
    for sid in ("DGS2","DGS10"):
        item=fred_historical.get(sid)
        if not isinstance(item,Mapping) or item.get("source_id")!="FRED:"+sid or item.get("status")!="COMPLETE":
            raise TreasuryDailyCrosscheckError("FRED_DAILY_RATE_SOURCE_REQUIRED")
        row=item.get("data")
        if (not isinstance(row,Mapping) or row.get("frequency")!="DAILY"
                or row.get("unit")!="PERCENT_APY"
                or row.get("intraday_eligible") is not False
                or row.get("dxy_proxy") is not False):
            raise TreasuryDailyCrosscheckError("FRED_DAILY_RATE_IDENTITY_INVALID")
        observation_day=row.get("latest_observation_date")
        observations=row.get("observations")
        if not isinstance(observations,list) or not observations:
            raise TreasuryDailyCrosscheckError("FRED_DAILY_RATE_OBSERVATIONS_REQUIRED")
        first=observations[0]
        if first.get("date")!=observation_day:
            raise TreasuryDailyCrosscheckError("FRED_DAILY_RATE_LAST_DATE_MISMATCH")
        data[sid]=(observation_day,_rate(first.get("value")))
    if data["DGS2"][0]!=data["DGS10"][0]:
        return {"schema":SCHEMA,"status":"WAIT_FRED_2Y_10Y_DATE_ALIGNMENT",
                "fred_source_snapshot_sha256":snapshot_sha256,
                "dxy_status":"UNAVAILABLE","intraday_eligible":False,
                "m9b_core_cross_market_promotion":False,
                "m9f_reaction_eligible":False}
    return {
        "schema":SCHEMA,"status":"FRED_DAILY_RATE_CURVE_CONTEXT_AVAILABLE",
        "observation_date":data["DGS2"][0],
        "us2y_daily_yield_percent":data["DGS2"][1],
        "us10y_daily_yield_percent":data["DGS10"][1],
        "spread_2s10s_basis_points":round((data["DGS10"][1]-data["DGS2"][1])*100,6),
        "fred_source_snapshot_sha256":snapshot_sha256,
        "rate_source_identity":"FRED:DGS2+FRED:DGS10",
        "frequency":"DAILY","publication_time":"UNKNOWN_DATE_ONLY",
        "dxy_status":"UNAVAILABLE","intraday_eligible":False,
        "m9f_reaction_eligible":False,
        "m9b_core_cross_market_promotion":False,
        "decision_authority":"NONE","execution_effect":"NONE",
    }