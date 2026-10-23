"""ETF Flow -> BTC Reaction, observation-only, no trading authority.

Historical ETF trade date and UTC BTC daily close are descriptive ONLY: no
assumption that Farside data were published at that price. Live 6/24/48/72h
measures start from this research tracker's *first observed* source snapshot.
"""
from __future__ import annotations
from datetime import UTC, datetime, timedelta, date
from hashlib import sha256
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlencode, urlparse
import json, math, os, re
from typing import Any, Callable

from .etf_flow_radar import read_flow
from .g1b_spot_rest_sender_telemetry_v1 import observed_public_urlopen
MODEL="SPOT_V4_ETF_BTC_REACTION_V1"
ROOT_NAME="spot_v4_etf_btc_reaction_v1"
PRICE_URL="https://api.binance.com/api/v3"
NONE={"decision_authority":"NONE","ready_effect":"NONE","execution_effect":"NONE","presentation_only":True}
HORIZONS=(6,24,48,72)
HIST_DAYS=(1,2,3)
MAX_STATE=140_000
# Research heuristics, NOT Hoteliercrypto's unverified X Subs methodology.
BURST_THRESHOLD_USDM=250.0
TRADING_DAYS=5

class ReactionError(ValueError): pass

def _hash(x: dict[str,Any]) -> str:
    data=dict(x);data.pop("content_hash",None)
    return sha256(json.dumps(data,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()

def _root(research_root:Path|str)->Path:
    return Path(research_root)/ROOT_NAME

def _read(path:Path,root:Path)->dict[str,Any]|None:
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size>MAX_STATE:
            return None
        if not path.resolve().is_relative_to(root.resolve()):
            return None
        data=json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data,dict) else None
    except (OSError,UnicodeError,ValueError):
        return None

def _atomic(path:Path,payload:dict[str,Any])->None:
    tmp=path.with_name("."+path.name+"."+str(os.getpid())+".tmp")
    try:
        with tmp.open("x",encoding="utf-8") as f:
            json.dump(payload,f,ensure_ascii=False,sort_keys=True)
            f.write("\n");f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:tmp.unlink(missing_ok=True)

def _binance(path:str, params:dict[str,Any])->Any:
    if path not in ("klines","ticker/price"):
        raise ReactionError("BINANCE_ENDPOINT_UNSUPPORTED")
    url=PRICE_URL+"/"+path+"?"+urlencode(params)
    req=Request(url,headers={"User-Agent":"BOTTRADE-Macro-Research-ReadOnly/1.0"})
    with observed_public_urlopen(req,timeout=9,opener=urlopen) as r:
        parsed=urlparse(r.geturl())
        if r.status!=200 or parsed.scheme!="https" or parsed.netloc!="api.binance.com" or parsed.path!="/api/v3/"+path:
            raise ReactionError("BINANCE_UNTRUSTED_SOURCE")
        raw=r.read(250_001)
    if len(raw)>250_000:raise ReactionError("BINANCE_PAYLOAD_TOO_LARGE")
    return json.loads(raw)

def _price(x:Any)->float:
    try:
        if isinstance(x,bool):raise ValueError()
        value=float(x)
    except (TypeError,ValueError):
        raise ReactionError("PRICE_NOT_NUMERIC")
    if not math.isfinite(value) or not 1_000<=value<=1_000_000:
        raise ReactionError("PRICE_OUT_OF_RANGE")
    return value

def _klines(raw:Any,*,now:datetime,interval:str)->list[dict[str,Any]]:
    if not isinstance(raw,list) or len(raw)>1100:
        raise ReactionError("BAD_KLINE_RESPONSE")
    out=[];seen=set()
    for item in raw:
        if not isinstance(item,list) or len(item)<7:
            raise ReactionError("BAD_KLINE_ROW")
        start,end=int(item[0]),int(item[6])
        if start in seen:raise ReactionError("DUPLICATE_KLINE")
        seen.add(start)
        if interval=="1d" and not 86_399_000<=end-start<=86_401_000:
            raise ReactionError("BAD_DAILY_CANDLE_WIDTH")
        if interval=="1h" and not 3_599_000<=end-start<=3_601_000:
            raise ReactionError("BAD_HOURLY_CANDLE_WIDTH")
        if start<0 or end>=int(now.timestamp()*1000):
            continue # no current open/incomplete candle; strictly no look-ahead
        op,hi,lo,cl=(_price(item[i]) for i in (1,2,3,4))
        if hi<max(op,cl) or lo>min(op,cl):
            raise ReactionError("BAD_KLINE_OHLC")
        out.append({"start_ms":start,"close_ms":end,"open":op,"high":hi,"low":lo,"close":cl})
    out.sort(key=lambda x:x["start_ms"])
    return out

def _pct(base:float,end:float)->float:
    return round((end/base-1)*100,3)

def _flow_pattern(recent:list[float])->str:
    if len(recent)<5:return "INSUFFICIENT_WINDOW"
    past5=recent[-5:]
    past2=recent[-2:]
    # Current session dominates opposing previous session; a fresh large
    # outflow must never be called "aggressive accumulation" because yesterday
    # was a large inflow.
    latest=past2[-1]
    if latest<=-BURST_THRESHOLD_USDM:
        return "OUTFLOW_BESAR_1_2D"
    if latest>=BURST_THRESHOLD_USDM:
        return "AGRESIF_1_2D"
    if latest>0 and (past2[0]>=BURST_THRESHOLD_USDM or sum(past2)>=2*BURST_THRESHOLD_USDM):
        return "AGRESIF_1_2D"
    if latest<0 and (past2[0]<=-BURST_THRESHOLD_USDM or sum(past2)<=-2*BURST_THRESHOLD_USDM):
        return "OUTFLOW_BESAR_1_2D"
    if sum(n>0 for n in past5)>=3 and max(past5)<BURST_THRESHOLD_USDM:
        return "BERTAHAP_3_5D"
    if sum(n<0 for n in past5)>=3 and min(past5)>-BURST_THRESHOLD_USDM:
        return "OUTFLOW_BERTAHAP"
    return "MIXED"

def _descriptive(history:list[dict[str,Any]],daily:list[dict[str,Any]],*,now:datetime)->list[dict[str,Any]]:
    close_by_date={datetime.fromtimestamp(k["start_ms"]/1000,UTC).date().isoformat():k for k in daily}
    results=[]
    for i,flow in enumerate(history):
        day=flow["date"]
        current=close_by_date.get(day)
        if current is None:continue
        future={}
        for step in HIST_DAYS:
            target=(date.fromisoformat(day)+timedelta(days=step)).isoformat()
            nxt=close_by_date.get(target)
            future[str(step*24)+"h"]=_pct(current["close"],nxt["close"]) if nxt else None
        prices=[]
        for step in range(1,4):
            nxt=close_by_date.get((date.fromisoformat(day)+timedelta(days=step)).isoformat())
            if nxt:prices.append(nxt)
        prev5=history[max(0,i-4):i+1]
        high_bar=max(prices,key=lambda candle:candle["high"]) if prices else None
        low_bar=min(prices,key=lambda candle:candle["low"]) if prices else None
        high_day=(datetime.fromtimestamp(high_bar["start_ms"]/1000,UTC).date().isoformat()
                  if high_bar else None)
        low_day=(datetime.fromtimestamp(low_bar["start_ms"]/1000,UTC).date().isoformat()
                 if low_bar else None)
        # A high before a later low is provable from separate UTC daily bars.
        # Same-day extremes have unknown intraday ordering; do not invent a drawdown.
        after_peak_pct=(
            _pct(high_bar["high"],low_bar["low"])
            if high_bar and low_bar and high_day<low_day else None
        )
        results.append({
            "trade_date":day,
            "ibit_usdm":flow["ibit_usdm"],"total_usdm":flow["net_usdm"],
            "ibit_pattern":_flow_pattern([x["ibit_usdm"] for x in prev5]),
            "total_pattern":_flow_pattern([x["net_usdm"] for x in prev5]),
            "btc_close_utc":current["close"],
            "btc_change_next":future,
            "next_72h_high_pct":round(max(_pct(current["close"],p["high"]) for p in prices),3) if prices else None,
            "next_72h_low_pct":round(min(_pct(current["close"],p["low"]) for p in prices),3) if prices else None,
            "next_72h_high_usdt":high_bar["high"] if high_bar else None,
            "next_72h_low_usdt":low_bar["low"] if low_bar else None,
            "next_72h_high_day_utc":high_day,
            "next_72h_low_day_utc":low_day,
            "peak_to_later_trough_pct":after_peak_pct,
            "completed_72h":all(future.get(f"{x*24}h") is not None for x in HIST_DAYS),
            "status":"RETROSPECTIVE_DESCRIPTIVE_NOT_PUBLICATION_ANCHORED",
        })
    return results

def _archive_historical_cases(home:Path, snap:dict[str,Any])->int:
    """Immutable case-by-case archive, only after 3 future UTC daily closes.

    Never assigns a historical Farside publication time. Storing immutable
    descriptive rows prevents the rolling 15-trading-day window from erasing
    past comparisons. First validated snapshot per case wins; no hindsight edits.
    """
    folder=home/"cases"
    if folder.is_symlink():raise ReactionError("ARCHIVED_CASE_PATH_SYMLINK")
    folder.mkdir(parents=True,exist_ok=True)
    committed=0
    for row in snap["historical_descriptive"]:
        if not row.get("completed_72h"):
            continue
        trade_day=row["trade_date"]
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}",trade_day):
            raise ReactionError("BAD_ARCHIVED_CASE_DATE")
        record={
            "schema":"SPOT_V4_ETF_BTC_HISTORICAL_CASE_V1",
            "trade_date":trade_day,
            "etf_evidence_hash":snap["etf_source_hash"],
            "etf_source":"FARSIDE_INVESTORS_USD_MILLIONS",
            "btc_source":"BINANCE_SPOT_BTCUSDT_UTC_CLOSED_1D",
            "publication_timestamp_verified":False,
            "case_type":"RETROSPECTIVE_DESCRIPTIVE_NOT_CAUSAL",
            "metrics":row,
            **NONE,
        }
        record["content_hash"]=_hash(record)
        file=folder/(trade_day+".json")
        try:
            with file.open("x",encoding="utf-8") as h:
                json.dump(record,h,sort_keys=True,ensure_ascii=False)
                h.write("\n");h.flush();os.fsync(h.fileno())
            committed+=1
        except FileExistsError:
            previous=_read(file,home)
            if not previous or previous.get("schema")!=record["schema"] or previous.get("trade_date")!=trade_day or _hash(previous)!=previous.get("content_hash"):
                raise ReactionError("ARCHIVED_CASE_INTEGRITY_FAILURE")
    return committed


def _read_case_archive(home:Path,*,max_items:int=120)->list[dict[str,Any]]:
    folder=home/"cases"
    if folder.is_symlink() or not folder.is_dir():return []
    output=[]
    for path in sorted(folder.glob("*.json"),reverse=True)[:max_items]:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.json",path.name) is None:continue
        row=_read(path,home)
        if not row or row.get("schema")!="SPOT_V4_ETF_BTC_HISTORICAL_CASE_V1" or row.get("trade_date")+".json"!=path.name:
            continue
        if _hash(row)!=row.get("content_hash") or row.get("case_type")!="RETROSPECTIVE_DESCRIPTIVE_NOT_CAUSAL" or row.get("publication_timestamp_verified") is not False:
            continue
        if any(row.get(k)!=v for k,v in NONE.items()):continue
        details=row.get("metrics")
        if not isinstance(details,dict) or not details.get("completed_72h"):continue
        output.append(row)
    return output


def _first_record(flow:dict[str,Any],btc:float,now:datetime)->dict[str,Any]:
    snap=flow["snapshot"]
    record={
        "schema":"SPOT_V4_ETF_REACTION_FIRST_SEEN_V1",
        "trade_date":snap["as_of_trade_date"],
        "etf_evidence_hash":snap["content_hash"],
        "etf_ibit_usdm":snap["ibit_net_usdm"],
        "etf_total_usdm":snap["total_net_usdm"],
        "first_observed_at_utc":now.isoformat(),
        "first_observed_btc_usdt":btc,
        "btc_market_source":"BINANCE_SPOT_BTCUSDT_TICKER",
        "first_seen_definition":"FIRST_TRACKER_OBSERVATION_NOT_FARSIDE_PUBLICATION",
        **NONE,
    }
    record["content_hash"]=_hash(record)
    return record

def _prospective(first:dict[str,Any],hours:list[dict[str,Any]],now:datetime)->dict[str,Any]:
    t0=datetime.fromisoformat(first["first_observed_at_utc"])
    if t0.utcoffset() is None or t0>now:
        raise ReactionError("FIRST_SEEN_TIME_INVALID")
    base=_price(first["first_observed_btc_usdt"])
    outcomes={}
    for span in HORIZONS:
        target=t0+timedelta(hours=span)
        if target>now:
            outcomes[str(span)+"h"]={"status":"PENDING","return_pct":None}
            continue
        rows=[x for x in hours if target.timestamp()*1000<=x["close_ms"]<
              (target+timedelta(hours=1,minutes=1)).timestamp()*1000]
        if not rows:
            outcomes[str(span)+"h"]={"status":"SOURCE_GAP","return_pct":None}
            continue
        candle=rows[0]
        outcomes[str(span)+"h"]={"status":"OBSERVED_CLOSED_1H","return_pct":_pct(base,candle["close"]),
            "close_price_usdt":candle["close"],
            "close_at_utc":datetime.fromtimestamp(candle["close_ms"]/1000,UTC).isoformat()}
    return {"observation_started_utc":t0.isoformat(),
            "reference_price_usdt":base,"reference_source":"BINANCE_SPOT_TICKER_AT_FIRST_TRACKER_OBSERVATION",
            "horizons":outcomes,
            "method":"POST_TRACKER_FIRST_SEEN_ONLY_NO_BACKFILL",
            "publication_timestamp_verified":False}

def assemble(flow:dict[str,Any],first:dict[str,Any],
             daily:list[dict[str,Any]],hourly:list[dict[str,Any]],now:datetime)->dict[str,Any]:
    if flow.get("status")!="AVAILABLE" or not isinstance(flow.get("snapshot"),dict):
        raise ReactionError("ETF_SOURCE_NOT_RECENT")
    snap=flow["snapshot"]
    if first.get("trade_date")!=snap.get("as_of_trade_date"):
        raise ReactionError("FIRST_SEEN_DATE_MISMATCH")
    if first.get("etf_evidence_hash")!=snap.get("content_hash"):
        # Farside can revise prior values, NEVER silently replace original first observed.
        raise ReactionError("ETF_SNAPSHOT_REVISED_AFTER_FIRST_SEEN")
    if _hash(first)!=first.get("content_hash"):
        raise ReactionError("FIRST_SEEN_HASH_INVALID")
    history=snap.get("history_15d") or []
    if len(history)!=15:
        raise ReactionError("ETF_HISTORY_NOT_FIFTEEN")
    descriptive=_descriptive(history,daily,now=now)
    row=descriptive[-1] if descriptive else None
    out={"schema":MODEL,"schema_version":"1.0.0","source_trade_date":snap["as_of_trade_date"],
         "etf_source_hash":snap["content_hash"],
         "computed_at_utc":now.isoformat(),
         "source_dates_are_not_release_timestamps":True,
         "source_etf":"FARSIDE_INVESTORS_USD_MILLIONS",
         "source_price":"BINANCE_SPOT_BTCUSDT_UTC_1D_AND_1H_CLOSED",
         "heuristic":{"burst_threshold_usdm":BURST_THRESHOLD_USDM,
                      "gradual_positive_min_days_of_5":3,
                      "bursts_not_proof_of_btc_purchases":True,
                      "claim_of_hoteliers_subscriber_method":False},
         "classification_latest": {
             "ibit":_flow_pattern([x["ibit_usdm"] for x in history]),
             "total":_flow_pattern([x["net_usdm"] for x in history])},
         "latest_price_day_descriptive":row,
         "historical_descriptive":descriptive,
         "prospective":_prospective(first,hourly,now),
         "limitations":[
             "Historical daily close date alignment is retrospective and NOT a causal event study",
             "ETF publication timestamps are not available for historical rows",
             "Prospective windows start only at this tracker's first observation time",
             "Correlation/causality not established. No READY or trading authority",
             "Intraday BTC daily boundaries are UTC, NOT US ETF local sessions"],
         **NONE}
    out["content_hash"]=_hash(out)
    return out

def publish(research_root:Path|str,*,now:datetime|None=None,
            market_fetch:Callable[[str,dict[str,Any]],Any]=_binance)->dict[str,Any]:
    t=now or datetime.now(UTC)
    if t.tzinfo is None or t.utcoffset() is None:
        raise ReactionError("TZ_REQUIRED")
    flow=read_flow(research_root,now=t)
    if flow.get("status")!="AVAILABLE":
        raise ReactionError("FARSIDE_NOT_RECENT")
    source=flow["snapshot"]
    home=_root(research_root)
    first_dir=home/"first_seen"
    first_dir.mkdir(parents=True,exist_ok=True)
    (home/"evidence").mkdir(parents=True,exist_ok=True)
    day=source["as_of_trade_date"]
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}",day):
        raise ReactionError("BAD_TRADE_DATE")
    first_path=first_dir/(day+".json")
    first=_read(first_path,home)
    if first is None:
        value=market_fetch("ticker/price",{"symbol":"BTCUSDT"})
        if not isinstance(value,dict) or value.get("symbol")!="BTCUSDT":
            raise ReactionError("BAD_TICKER")
        first=_first_record(flow,_price(value.get("price")),t)
        try:
            with first_path.open("x",encoding="utf-8") as f:
                json.dump(first,f,sort_keys=True,ensure_ascii=False);f.write("\n")
                f.flush();os.fsync(f.fileno())
        except FileExistsError:
            first=_read(first_path,home)
    if not first or _hash(first)!=first.get("content_hash"):
        raise ReactionError("FIRST_RECORD_NOT_VERIFIED")
    # The 15-day ETF history spans <= 30 calendar days normally; 50-day BTC buffer.
    from_ms=int((t-timedelta(days=50)).timestamp()*1000)
    d_raw=market_fetch("klines",{"symbol":"BTCUSDT","interval":"1d","startTime":from_ms,"limit":70})
    daily=_klines(d_raw,now=t,interval="1d")
    anchor=datetime.fromisoformat(first["first_observed_at_utc"])
    hourly=[]
    if (t-anchor).total_seconds()>3600:
        h_raw=market_fetch("klines",{"symbol":"BTCUSDT","interval":"1h",
                "startTime":int(anchor.timestamp()*1000),
                "endTime":int(t.timestamp()*1000),"limit":160})
        hourly=_klines(h_raw,now=t,interval="1h")
    output=assemble(flow,first,daily,hourly,t)
    # Persist completed historical comparisons separately from the rolling
    # latest ETF data. Does not mutate any earlier evidence snapshots.
    _archive_historical_cases(home,output)
    evid=home/"evidence"/(output["content_hash"]+".json")
    if not evid.exists():
        try:
            with evid.open("x",encoding="utf-8") as f:
                json.dump(output,f,sort_keys=True,ensure_ascii=False)
                f.write("\n");f.flush();os.fsync(f.fileno())
        except FileExistsError:pass
    check=_read(evid,home)
    if check!=output:raise ReactionError("EVIDENCE_INCONSISTENT")
    ptr={"schema":"SPOT_V4_ETF_BTC_REACTION_ACTIVE_V1","evidence_hash":output["content_hash"],
         "source_trade_date":day,"updated_at_utc":t.isoformat(),**NONE}
    _atomic(home/"latest.json",ptr)
    return {"status":"PUBLISHED","trade_date":day,"classification":output["classification_latest"],
            "content_hash":output["content_hash"],
            "mature_horizons":sum(x["status"]=="OBSERVED_CLOSED_1H"
                for x in output["prospective"]["horizons"].values())}

def read_reaction(research_root:Path|str,*,now:datetime|None=None)->dict[str,Any]:
    t=now or datetime.now(UTC)
    default={"status":"UNAVAILABLE","reason":"NO_VALID_REACTION_EVIDENCE","snapshot":None,**NONE}
    root=_root(research_root)
    if root.is_symlink() or not root.is_dir() or t.utcoffset() is None:
        return default
    p=_read(root/"latest.json",root)
    if not p or p.get("schema")!="SPOT_V4_ETF_BTC_REACTION_ACTIVE_V1":
        return default
    digest=p.get("evidence_hash")
    if not isinstance(digest,str) or not re.fullmatch(r"[0-9a-f]{64}",digest):
        return default
    record=_read(root/"evidence"/(digest+".json"),root)
    if not record or _hash(record)!=digest or record.get("content_hash")!=digest:
        return default
    if record.get("schema")!=MODEL or record.get("source_trade_date")!=p.get("source_trade_date"):
        return default
    if any(record.get(k)!=v for k,v in NONE.items()):
        return default
    # Derived presentation only; underlying hash-verified snapshot is immutable.
    archive=_read_case_archive(root)
    view=dict(record)
    view["historical_archive"]=archive
    candidates=[x for x in archive if
                isinstance(x.get("metrics"),dict)
                and x["metrics"].get("ibit_usdm",0)>=BURST_THRESHOLD_USDM
                and x["metrics"].get("total_usdm",0)>0]
    view["featured_historical_case"]=candidates[0] if candidates else (archive[0] if archive else None)
    try:
        generated=datetime.fromisoformat(record["computed_at_utc"])
        if generated>t or (t-generated).total_seconds()>7200:
            return {**default,"status":"STALE","reason":"REACTION_REFRESH_OVERDUE",
                         "snapshot":view}
        flow=read_flow(research_root,now=t)
        if flow.get("status")!="AVAILABLE" or (flow.get("snapshot") or {}).get("content_hash")!=record.get("etf_source_hash"):
            return {**default,"status":"STALE","reason":"ETF_EVIDENCE_CHANGED_OR_STALE","snapshot":view}
    except (ValueError,TypeError):
        return default
    return {"status":"AVAILABLE","reason":None,"snapshot":view,**NONE}
