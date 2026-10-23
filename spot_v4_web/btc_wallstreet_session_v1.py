"""Read-only BTC lead/lag versus US cash-session, no trading authority.

Binance BTC 5m versus vendor-sourced S&P 500/Nasdaq 5m. Clock anchors
are official NY cash hours converted with IANA timezones. We never claim
a causal BTC->equity effect or use a partially completed stock session.
"""
from __future__ import annotations
from datetime import UTC,datetime,date,timedelta,time
from zoneinfo import ZoneInfo
from pathlib import Path
from hashlib import sha256
from urllib.request import Request,urlopen
from urllib.parse import urlencode,urlparse,quote
import json,os,re,math
from typing import Any,Callable

MODEL="SPOT_V4_BTC_WALLSTREET_SESSION_V1"
STATE_DIR="spot_v4_btc_wallstreet_v1"
NY=ZoneInfo("America/New_York")
WIB=ZoneInfo("Asia/Jakarta")
NONE={"decision_authority":"NONE","ready_effect":"NONE","execution_effect":"NONE","presentation_only":True}
LIMIT=250_000
SYMBOLS={"sp500":"^GSPC","nasdaq":"^IXIC","dxy":"DX-Y.NYB","us10y":"^TNX"}
class SessionError(ValueError):pass

def _hash(obj:dict[str,Any])->str:
    item=dict(obj);item.pop("content_hash",None)
    return sha256(json.dumps(item,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()

def session_date(now:datetime)->date:
    if now.tzinfo is None or now.utcoffset() is None:raise SessionError("TZ_REQUIRED")
    local=now.astimezone(NY)
    # 16:15 ET margin excludes late vendor updates; if current market day
    # incomplete, select the previous eligible weekday.
    day=local.date()
    if local.time()<time(16,15):day-=timedelta(days=1)
    while day.weekday()>=5:day-=timedelta(days=1)
    return day

def _price(value:Any)->float:
    if isinstance(value,bool):raise SessionError("BOOL_NOT_PRICE")
    try:v=float(value)
    except (TypeError,ValueError):raise SessionError("BAD_PRICE")
    if not math.isfinite(v) or v<=0 or v>=1000000:raise SessionError("BAD_PRICE_RANGE")
    return v

def _request(source:str,symbol:str|None,params:dict[str,Any])->Any:
    if source=="BINANCE" and symbol is None:
        host="api.binance.com";path="/api/v3/klines"
    elif source=="YAHOO" and symbol in SYMBOLS.values():
        host="query1.finance.yahoo.com"
        path="/v8/finance/chart/"+quote(symbol,safe="")
    else:raise SessionError("UNAPPROVED_PROVIDER_OR_SYMBOL")
    uri="https://"+host+path+"?"+urlencode(params)
    with urlopen(Request(uri,headers={"User-Agent":"Mozilla/5.0 BTCMacroResearch/1.0"}),timeout=10) as resp:
        redirected=urlparse(resp.geturl())
        if resp.status!=200 or redirected.scheme!="https" or redirected.hostname!=host or redirected.path!=path:
            raise SessionError("UNTRUSTED_REDIRECT_OR_STATUS")
        raw=resp.read(LIMIT+1)
    if len(raw)>LIMIT:raise SessionError("RESPONSE_TOO_LARGE")
    return json.loads(raw.decode("utf8","strict"))

def _binance_rows(payload:Any,*,start:datetime,end:datetime,now:datetime)->list[dict[str,Any]]:
    if not isinstance(payload,list) or not 200<=len(payload)<=400:raise SessionError("MISSING_BTC_5M_BARS")
    output=[];seen=set()
    for item in payload:
        if not isinstance(item,list) or len(item)<7:raise SessionError("BAD_BINANCE_BAR")
        a,b=int(item[0]),int(item[6])
        if a in seen or b-a!=299999:raise SessionError("DUPLICATE_OR_BAD_BINANCE_BAR")
        seen.add(a)
        when=datetime.fromtimestamp(a/1000,UTC)
        if when<start or when>end:continue
        if b>=now.timestamp()*1000:continue
        op,hi,lo,close=(_price(item[i]) for i in (1,2,3,4))
        if hi<max(op,close) or lo>min(op,close):raise SessionError("INVALID_BINANCE_OHLC")
        output.append({"at":when,"open":op,"high":hi,"low":lo,"close":close})
    output.sort(key=lambda x:x["at"])
    if len(output)<260:raise SessionError("BTC_5M_COVERAGE_INCOMPLETE")
    if any((y["at"]-x["at"]).total_seconds()!=300 for x,y in zip(output,output[1:])):
        raise SessionError("GAP_IN_BTC_5M")
    return output

def _yahoo_rows(payload:Any,*,symbol:str,day:date)->dict[str,Any]:
    root=payload.get("chart") if isinstance(payload,dict) else None
    data=root.get("result") if isinstance(root,dict) else None
    if not isinstance(data,list) or len(data)!=1 or not isinstance(data[0],dict):
        raise SessionError("MISSING_EQUITY_VENDOR_RESULT")
    doc=data[0]
    meta=doc.get("meta") or {}
    if meta.get("symbol")!=symbol:raise SessionError("MISMATCHED_EQUITY_SYMBOL")
    timestamps=doc.get("timestamp")
    quotes=(doc.get("indicators") or {}).get("quote") or []
    if not isinstance(timestamps,list) or not isinstance(quotes,list) or len(quotes)!=1 or not isinstance(quotes[0],dict):
        raise SessionError("INVALID_EQUITY_TIMESTAMPS")
    raw=quotes[0];series=[]
    for i,t in enumerate(timestamps):
        try:
            at=datetime.fromtimestamp(float(t),UTC)
            ny=at.astimezone(NY)
            if ny.date()!=day or not time(9,30)<=ny.time()<time(16):continue
            op=_price(raw["open"][i]);cl=_price(raw["close"][i])
        except (ValueError,TypeError,KeyError,IndexError,SessionError):continue
        series.append({"at":at,"open":op,"close":cl})
    series.sort(key=lambda x:x["at"])
    prev=None
    try:prev=_price(meta.get("chartPreviousClose"))
    except SessionError:pass
    if symbol in ("^GSPC","^IXIC"):
        if len(series)<70 or prev is None or series[0]["at"].astimezone(NY).time()!=time(9,30):
            raise SessionError("US_INDEX_CASH_SESSION_INCOMPLETE")
        if series[-1]["at"].astimezone(NY).time()<time(15,55):
            raise SessionError("US_INDEX_CASH_CLOSE_UNAVAILABLE")
    return {"symbol":symbol,"prev_close":prev,"series":series}

def _pct(a:float,b:float)->float:return round((b/a-1)*100,3)
def _iso(t:datetime)->str:return t.isoformat()
def _source_session(day:date,now:datetime, fetch:Callable[[str,str|None,dict[str,Any]],Any])->dict[str,Any]:
    us_open=datetime.combine(day,time(9,30),NY).astimezone(UTC)
    us_close=datetime.combine(day,time(16),NY).astimezone(UTC)
    start=datetime.combine(day,time(4),WIB).astimezone(UTC)
    if not start<us_open<us_close<now:raise SessionError("SESSION_NOT_COMPLETED")
    params={"symbol":"BTCUSDT","interval":"5m","startTime":int(start.timestamp()*1000),
            "endTime":int(us_close.timestamp()*1000),"limit":500}
    rows=_binance_rows(fetch("BINANCE",None,params),start=start,end=us_close,now=now)
    btc_ref=next((x for x in rows if x["at"]==start),None)
    btc_open=next((x for x in rows if x["at"]==us_open),None)
    post=[x for x in rows if us_open<=x["at"]<us_close]
    if not btc_ref or not btc_open or len(post)!=78 or post[-1]["at"]!=us_close-timedelta(minutes=5):
        raise SessionError("BTC_OPEN_OR_CASH_POST_BARS_MISSING")
    lo=min(post,key=lambda x:x["low"])
    us_market={}
    midnight=datetime.combine(day,time(0),UTC)
    market_params={"interval":"5m","period1":int(midnight.timestamp()),
                   "period2":int((midnight+timedelta(days=1)).timestamp())}
    for name in ("sp500","nasdaq"):
        symbol=SYMBOLS[name]
        data=_yahoo_rows(fetch("YAHOO",symbol,market_params),symbol=symbol,day=day)
        series=data["series"]
        us_market[name]={
            "symbol":symbol,"previous_close":data["prev_close"],
            "market_open":series[0]["open"],"regular_close":series[-1]["close"],
            "open_gap_pct":_pct(data["prev_close"],series[0]["open"]),
            "regular_session_change_pct":_pct(data["prev_close"],series[-1]["close"]),
            "regular_open_at_utc":_iso(series[0]["at"]),
            "last_bar_at_utc":_iso(series[-1]["at"]),
        }
    context={}
    for name in ("dxy","us10y"):
        symbol=SYMBOLS[name]
        try:
            data=_yahoo_rows(fetch("YAHOO",symbol,market_params),symbol=symbol,day=day)
            bar=min(data["series"],key=lambda x:abs((x["at"]-us_open).total_seconds())) if data["series"] else None
            if bar and abs((bar["at"]-us_open).total_seconds())<=300:
                context[name]={"status":"OPEN_SNAPSHOT_ONLY","symbol":symbol,
                               "value_at_us_open":round(bar["close"],4),
                               "observed_at_utc":_iso(bar["at"])}
            else:context[name]={"status":"UNAVAILABLE"}
        except (SessionError,ValueError,KeyError,TimeoutError,OSError):
            context[name]={"status":"UNAVAILABLE"}
    before_change=_pct(btc_ref["open"],btc_open["open"])
    return {
        "model":MODEL,"schema_version":"1.0.0","us_session_date":day.isoformat(),
        "computed_at_utc":_iso(now),"wallstreet_open_utc":_iso(us_open),
        "wallstreet_close_utc":_iso(us_close),
        "btc_04wib":{"price_usdt":btc_ref["open"],"time_utc":_iso(start)},
        "btc_at_us_open":{"price_usdt":btc_open["open"],"time_utc":_iso(us_open)},
        "btc_preopen_change_pct":before_change,
        "btc_after_open_min":{"price_usdt":lo["low"],"time_window_start_utc":_iso(lo["at"]),
                              "from_us_open_pct":_pct(btc_open["open"],lo["low"])},
        "btc_at_us_close":{"price_usdt":post[-1]["close"],"time_utc":_iso(us_close)},
        "btc_cash_session_change_pct":_pct(btc_open["open"],post[-1]["close"]),
        "btc_weak_before_us_open":before_change<=-0.5,
        "index_session":us_market,"macro_at_open":context,
        "interpretation":"BTC_WEAK_BEFORE_US_OPEN" if before_change<=-0.5 else "NO_VERIFIED_PREOPEN_WEAKNESS",
        "sources":["BINANCE_SPOT_BTCUSDT_5M","YAHOO_FINANCE_SP500_NASDAQ_5M","YAHOO_FINANCE_DXY_US10Y_AT_OPEN_OPTIONAL"],
        "limitations":[
            "The BTC 04:00 WIB reference is the 5m candle open, not a precise second-level trade",
            "BTC low timestamp identifies the start of the 5m candle, not the exact execution second",
            "US equity indices are 5m vendor feed snapshots, not futures or premarket equity flows",
            "Index 5m close is 15:55-16:00 America/New_York; source may be delayed",
            "The BTC pre-open move precedes US cash equities only, not US stock futures or global risk repricing",
            "Time ordering is descriptive and not evidence of causality; no trade authority"
        ],**NONE,
    }

def _home(root:Path|str)->Path:return Path(root)/STATE_DIR
def _load(path:Path,home:Path)->dict[str,Any]|None:
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size>160000:return None
        if not path.resolve().is_relative_to(home.resolve()):return None
        value=json.loads(path.read_text(encoding="utf-8"))
        return value if isinstance(value,dict) else None
    except (OSError,UnicodeError,ValueError):return None
def _atomic(path:Path,obj:dict[str,Any]):
    tmp=path.with_name("."+path.name+"."+str(os.getpid())+".tmp")
    try:
        with tmp.open("x",encoding="utf8") as f:
            json.dump(obj,f,sort_keys=True,ensure_ascii=False)
            f.write("\n");f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:tmp.unlink(missing_ok=True)

def publish(research_root:Path|str,*,now:datetime|None=None,
            fetch:Callable[[str,str|None,dict[str,Any]],Any]=_request)->dict[str,Any]:
    t=now or datetime.now(UTC)
    home=_home(research_root)
    if home.is_symlink():raise SessionError("UNSAFE_RESEARCH_ROOT")
    record=_source_session(session_date(t),t,fetch)
    record["content_hash"]=_hash(record)
    evidence=home/"evidence"
    evidence.mkdir(parents=True,exist_ok=True)
    path=evidence/(record["content_hash"]+".json")
    if not path.exists():
        try:
            with path.open("x",encoding="utf8") as f:
                json.dump(record,f,sort_keys=True,ensure_ascii=False)
                f.write("\n");f.flush();os.fsync(f.fileno())
        except FileExistsError:pass
    if _load(path,home)!=record:raise SessionError("EVIDENCE_HASH_MISMATCH")
    ptr={"schema":"SPOT_V4_BTC_WALLSTREET_ACTIVE_V1",
         "evidence_hash":record["content_hash"],"us_session_date":record["us_session_date"],**NONE}
    _atomic(home/"latest.json",ptr)
    return {"status":"PUBLISHED","session_date":record["us_session_date"],
            "btc_preopen_change_pct":record["btc_preopen_change_pct"],
            "sp500_pct":record["index_session"]["sp500"]["regular_session_change_pct"],
            "nasdaq_pct":record["index_session"]["nasdaq"]["regular_session_change_pct"]}

def read(research_root:Path|str,*,now:datetime|None=None)->dict[str,Any]:
    t=now or datetime.now(UTC)
    empty={"status":"UNAVAILABLE","reason":"NO_VERIFIED_US_CASH_SESSION","snapshot":None,**NONE}
    home=_home(research_root)
    if home.is_symlink() or not home.is_dir() or t.utcoffset() is None:return empty
    ptr=_load(home/"latest.json",home)
    if not ptr or ptr.get("schema")!="SPOT_V4_BTC_WALLSTREET_ACTIVE_V1":return empty
    sha=ptr.get("evidence_hash")
    if not isinstance(sha,str) or re.fullmatch(r"[0-9a-f]{64}",sha) is None:return empty
    obj=_load(home/"evidence"/(sha+".json"),home)
    if not obj or obj.get("model")!=MODEL or obj.get("content_hash")!=sha or _hash(obj)!=sha:
        return empty
    if obj.get("us_session_date")!=ptr.get("us_session_date"):return empty
    if any(obj.get(k)!=v for k,v in NONE.items()):return empty
    try:
        computed=datetime.fromisoformat(obj["computed_at_utc"])
        if computed>t:return empty
        if (t-computed).total_seconds()>18*3600:
            return {"status":"STALE","reason":"RESEARCH_POLL_OVERDUE","snapshot":obj,**NONE}
    except (TypeError,ValueError):return empty
    return {"status":"AVAILABLE","reason":None,"snapshot":obj,**NONE}
