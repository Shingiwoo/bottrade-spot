"""Read-only US spot BTC ETF coin holdings, separate from ETF USD flow.

Issuer-aggregated secondary source data are date-pinned per ETF. The original
issuer is the primary source; no on-chain purchase is inferred. Partial
coverage or mixed trade dates NEVER produce a total-US-ETF BTC figure.
"""
from __future__ import annotations
import json,math,os,re
from datetime import UTC,date,datetime
from hashlib import sha256
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import urlparse
from typing import Any,Callable

MODEL="SPOT_V4_ETF_BTC_HOLDINGS_V1"
ROOT="spot_v4_etf_btc_holdings_v1"
PRIMARY_URL="https://btcetfdata.com/etfs.v1.current.json"
CHECK_URL="https://xoomar.com/api/markets/etf-flows?asset=btc&days=9"
# Only US spot ETFs, no BTCC (Canadian listed) and no synthetic "Other".
USA_TICKERS=("IBIT","FBTC","GBTC","BTC","BITB","ARKB","BTCO","EZBC","BRRR","HODL","BTCW","MSBT")
NO_EFFECT={"decision_authority":"NONE","ready_effect":"NONE","execution_effect":"NONE","presentation_only":True}
MAX_BYTES=200000
MAX_RECORD=120000

class HoldingsError(ValueError):pass

def digest(data:dict[str,Any])->str:
    val=dict(data);val.pop("content_hash",None)
    return sha256(json.dumps(val,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()

def _fetch(url:str)->dict[str,Any]:
    if url not in (PRIMARY_URL,CHECK_URL):raise HoldingsError("UNAPPROVED_SOURCE")
    req=Request(url,headers={"User-Agent":"MacroETFHoldingsResearch/1.0"})
    with urlopen(req,timeout=12) as response:
        target=urlparse(response.geturl())
        expected=urlparse(url)
        if response.status!=200 or target.scheme!="https" or target.netloc!=expected.netloc or target.path!=expected.path:
            raise HoldingsError("SOURCE_REDIRECT_OR_STATUS")
        b=response.read(MAX_BYTES+1)
    if len(b)>MAX_BYTES:raise HoldingsError("SOURCE_TOO_LARGE")
    obj=json.loads(b.decode("utf-8","strict"))
    if not isinstance(obj,dict):raise HoldingsError("SOURCE_NOT_OBJECT")
    return obj

def _number(x:Any,*,nonnegative:bool=True)->float:
    if isinstance(x,bool):raise HoldingsError("BAD_NUMERIC")
    try:v=float(x)
    except (ValueError,TypeError):raise HoldingsError("BAD_NUMERIC")
    if not math.isfinite(v) or abs(v)>2e7 or (nonnegative and v<0):raise HoldingsError("BAD_NUMERIC_RANGE")
    return v

def _day(x:Any,now:datetime)->str:
    if not isinstance(x,str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}",x):
        raise HoldingsError("BAD_DATE")
    d=date.fromisoformat(x)
    if d>now.astimezone(UTC).date() or (now.astimezone(UTC).date()-d).days>21:
        raise HoldingsError("FUTURE_OR_TOO_OLD_DATE")
    return x

def parse(primary:dict[str,Any],check:dict[str,Any]|None,*,now:datetime)->dict[str,Any]:
    if now.tzinfo is None or now.utcoffset() is None:raise HoldingsError("TZ_REQUIRED")
    src=primary.get("data")
    if not isinstance(src,dict) or not 2<=len(src)<=30:raise HoldingsError("BAD_PRIMARY_DATA")
    checks={}
    if isinstance(check,dict):
        records=check.get("data")
        if isinstance(records,list) and len(records)<=500:
            for row in records:
                if not isinstance(row,dict):continue
                ticker=row.get("ticker");day=row.get("date")
                if ticker not in USA_TICKERS or not isinstance(day,str):continue
                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}",day):continue
                if ticker in checks and checks[ticker]["date"]>=day:continue
                try:hold=_number(row.get("holdings"))
                except HoldingsError:continue
                checks[ticker]={"date":day,"holdings_btc":hold}
    rows=[]
    for ticker in USA_TICKERS:
        row=src.get(ticker)
        if not isinstance(row,dict) or row.get("ticker")!=ticker or row.get("error") is not False:
            continue
        try:
            dt=_day(row.get("dt"),now)
            holdings=_number(row.get("holdings"))
            delta=_number(row.get("change"),nonnegative=False) if row.get("change") is not None else None
        except (HoldingsError,ValueError):continue
        if holdings<1 or holdings>2_000_000:continue
        cross=checks.get(ticker)
        consistency="NOT_CROSSCHECKED"
        if cross and cross["date"]==dt:
            consistency=("MATCHED" if abs(cross["holdings_btc"]-holdings)<=1.0
                         else "CONFLICT")
        elif cross and cross["date"]!=dt:consistency="DIFFERENT_SOURCE_DATE"
        rows.append({
            "ticker":ticker,"date":dt,"holdings_btc":round(holdings,8),
            "change_1d_btc":round(delta,8) if delta is not None else None,
            "source_error":False,"crosscheck":consistency,
            "source":"ISSUER_AGGREGATOR","is_us_spot_etf":True,
        })
    if not rows:raise HoldingsError("NO_VERIFIABLE_US_FUNDS")
    # Do not display conflicting source rows as established holdings.
    for row in rows:
        if row["crosscheck"]=="CONFLICT":
            row["holdings_btc"]=None
            row["change_1d_btc"]=None
    valid=[x for x in rows if x["holdings_btc"] is not None]
    if not valid:raise HoldingsError("ALL_ROWS_CONFLICT")
    dates=sorted(set(x["date"] for x in valid))
    complete=len(valid)==len(USA_TICKERS) and len(dates)==1
    total=round(sum(x["holdings_btc"] for x in valid),8) if complete else None
    return {
        "schema":MODEL,"schema_version":"1.0.0",
        "fetched_at_utc":now.astimezone(UTC).isoformat(),
        "source_url":PRIMARY_URL,"source_type":"PUBLIC_ISSUER_DATA_AGGREGATION",
        "crosscheck_url":CHECK_URL if isinstance(check,dict) else None,
        "crosscheck_note":"Xoomar per-issuer holdings from issuer files, when date matches",
        "ticker_universe":list(USA_TICKERS),
        "coverage_count":len(valid),"universe_count":len(USA_TICKERS),
        "date_range":{"earliest":min(dates),"latest":max(dates)},
        "rows":rows,"total_holdings_btc":total,
        "total_status":"COMPLETE_SAME_DATE" if complete else "UNAVAILABLE_PARTIAL_OR_MIXED_DATE",
        "partial_sum_btc":None,
        "limitations":[
            "BTC holdings from issuer-derived secondary provider, not verified blockchain addresses",
            "Dates are per issuer; mixed dates must never be summed as total ETF holdings",
            "1D BTC change is provider-supplied fund holdings delta, not dollar ETF flow or a direct BTC buy",
            "Uncovered US funds and prior issuer source error are explicitly omitted",
        ],**NO_EFFECT}

def _root(base:Path|str)->Path:return Path(base)/ROOT

def _read(path:Path,home:Path)->dict[str,Any]|None:
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size>MAX_RECORD:
            return None
        if not path.resolve().is_relative_to(home.resolve()):return None
        obj=json.loads(path.read_text(encoding="utf8"))
        return obj if isinstance(obj,dict) else None
    except (OSError,ValueError,UnicodeError):return None

def _atomic(path:Path,payload:dict[str,Any])->None:
    tmp=path.with_name("."+path.name+"."+str(os.getpid())+".tmp")
    try:
        with tmp.open("x",encoding="utf8") as f:
            json.dump(payload,f,sort_keys=True,ensure_ascii=False)
            f.write("\n");f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:tmp.unlink(missing_ok=True)

def publish(base:Path|str,*,now:datetime|None=None,
            fetch:Callable[[str],dict[str,Any]]=_fetch)->dict[str,Any]:
    t=now or datetime.now(UTC)
    primary=fetch(PRIMARY_URL)
    check=None
    try:check=fetch(CHECK_URL)
    except (HoldingsError,OSError,TimeoutError,ValueError):pass
    snap=parse(primary,check,now=t)
    snap["content_hash"]=digest(snap)
    home=_root(base)
    if home.is_symlink():raise HoldingsError("UNSAFE_ROOT")
    (home/"evidence").mkdir(parents=True,exist_ok=True)
    record=home/"evidence"/(snap["content_hash"]+".json")
    if not record.exists():
        try:
            with record.open("x",encoding="utf8") as f:
                json.dump(snap,f,sort_keys=True,ensure_ascii=False)
                f.write("\n");f.flush();os.fsync(f.fileno())
        except FileExistsError:pass
    if _read(record,home)!=snap:raise HoldingsError("EVIDENCE_MISMATCH")
    ptr={"schema":"SPOT_V4_ETF_BTC_HOLDINGS_ACTIVE_V1",
         "evidence_hash":snap["content_hash"],
         "fetched_at_utc":snap["fetched_at_utc"],**NO_EFFECT}
    _atomic(home/"latest.json",ptr)
    return {"status":"PUBLISHED","coverage_count":snap["coverage_count"],
            "total_status":snap["total_status"],"evidence_hash":snap["content_hash"]}

def read(base:Path|str,*,now:datetime|None=None)->dict[str,Any]:
    t=now or datetime.now(UTC)
    empty={"status":"UNAVAILABLE","reason":"NO_VERIFIED_BTC_HOLDINGS",
           "snapshot":None,**NO_EFFECT}
    home=_root(base)
    if home.is_symlink() or not home.is_dir() or t.utcoffset() is None:return empty
    p=_read(home/"latest.json",home)
    if not p or p.get("schema")!="SPOT_V4_ETF_BTC_HOLDINGS_ACTIVE_V1":return empty
    sha=p.get("evidence_hash")
    if not isinstance(sha,str) or re.fullmatch(r"[0-9a-f]{64}",sha) is None:return empty
    doc=_read(home/"evidence"/(sha+".json"),home)
    if not doc or doc.get("schema")!=MODEL or doc.get("content_hash")!=sha or digest(doc)!=sha:
        return empty
    if any(doc.get(k)!=v for k,v in NO_EFFECT.items()):return empty
    if not isinstance(doc.get("rows"),list) or not isinstance(doc.get("ticker_universe"),list):return empty
    if doc.get("total_holdings_btc") is not None and doc.get("total_status")!="COMPLETE_SAME_DATE":return empty
    if doc.get("total_status")=="COMPLETE_SAME_DATE" and (doc.get("coverage_count")!=len(USA_TICKERS) or doc.get("date_range",{}).get("earliest")!=doc.get("date_range",{}).get("latest")):return empty
    try:
        fetched=datetime.fromisoformat(doc["fetched_at_utc"])
        age=(t-fetched).total_seconds()
        if fetched>t or age<0:return empty
    except (TypeError,ValueError):return empty
    if age>18*3600:
        return {"status":"STALE","reason":"HOLDINGS_POLL_OVERDUE","snapshot":doc,**NO_EFFECT}
    # PARTIAL explicitly means issuer coverage incomplete, NOT an error.
    return {"status":"PARTIAL" if doc["total_holdings_btc"] is None else "AVAILABLE",
            "reason":"TOTAL_UNAVAILABLE_INCOMPLETE_OR_MIXED_DATES" if doc["total_holdings_btc"] is None else None,
            "snapshot":doc,**NO_EFFECT}
