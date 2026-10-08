#!/usr/bin/env python3
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime
import json
import os
from pathlib import Path
import time
from typing import Any, Mapping
from urllib.parse import urlencode
from urllib.request import Request, urlopen

MODEL = "SPOT_V4_MAJOR_MOVER_CONTEXT_V1"
SCHEMA_VERSION = "1.2.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"
DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
MAX_SYMBOLS = 6
CAPITAL_ROTATION_MAX_SLOTS = 3
CAPITAL_ROTATION_MAX_AGE_SECONDS = 900
CAPITAL_ROTATION_PROMOTED_STATES = {
    "IGNITION_READY",
    "HYPER_ARMED",
    "SECOND_LEG_WATCH",
    "PRE_HYPER_WATCH",
}
CAPITAL_ROTATION_BLOCKED_HEALTH = {
    "STALE_LIVE",
    "HISTORICAL_ONLY",
    "NO_HISTORY",
}
CACHE_SECONDS = 285
HTTP_TIMEOUT = 6
USER_AGENT = "bottrade-spot-major-mover-context-v1/1.0"
BINANCE_SPOT = "https://api.binance.com"
BINANCE_FUTURES = "https://fapi.binance.com"


def _map(v: Any) -> Mapping[str, Any]:
    return v if isinstance(v, Mapping) else {}


def _float(v: Any) -> float | None:
    try:
        if v in (None, ""):
            return None
        return float(v)
    except (TypeError, ValueError):
        return None


def _iso() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _parse(v: Any) -> datetime | None:
    if not v:
        return None
    try:
        d=datetime.fromisoformat(str(v).replace("Z","+00:00"))
    except (TypeError, ValueError):
        return None
    if d.tzinfo is None:
        d=d.replace(tzinfo=UTC)
    return d.astimezone(UTC)


def _read(path: Path) -> Mapping[str, Any]:
    if not path.is_file():
        return {}
    try:
        v=json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return v if isinstance(v, Mapping) else {}


def _atomic(path: Path, value: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp=path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(value,indent=2,sort_keys=True,ensure_ascii=False)+"\n",encoding="utf-8")
    os.replace(tmp,path)


def _http(base: str, path: str, **params: Any) -> Any:
    q=urlencode({k:v for k,v in params.items() if v is not None})
    req=Request(base+path+("?" + q if q else ""),headers={"User-Agent":USER_AGENT,"Accept":"application/json"})
    with urlopen(req,timeout=HTTP_TIMEOUT) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _pct(start: float | None, end: float | None) -> float | None:
    if start in (None,0) or end is None:
        return None
    return (end/start-1.0)*100.0


def _oi_summary(rows: Any) -> dict[str, Any]:
    parsed=[]
    if isinstance(rows,list):
        for raw in rows:
            if not isinstance(raw,Mapping):
                continue
            value=_float(raw.get("sumOpenInterestValue"))
            oi=_float(raw.get("sumOpenInterest"))
            ts=raw.get("timestamp")
            if value is None or oi is None or ts is None:
                continue
            parsed.append({"timestamp":int(ts),"open_interest":oi,"open_interest_value":value})
    if not parsed:
        return {"status":"UNAVAILABLE"}
    def ch(hours:int):
        idx=max(0,len(parsed)-1-hours)
        return _pct(parsed[idx]["open_interest_value"],parsed[-1]["open_interest_value"])
    low=min(parsed,key=lambda x:x["open_interest_value"])
    return {
        "status":"COMPLETE",
        "current_open_interest":parsed[-1]["open_interest"],
        "current_open_interest_value":parsed[-1]["open_interest_value"],
        "change_1h_pct":ch(1),
        "change_8h_pct":ch(8),
        "change_24h_pct":ch(24),
        "current_vs_lowest_72h_pct":_pct(low["open_interest_value"],parsed[-1]["open_interest_value"]),
        "lowest_72h_open_interest_value":low["open_interest_value"],
        "lowest_72h_timestamp":low["timestamp"],
    }


def _ratio(rows: Any) -> dict[str, Any]:
    if not isinstance(rows,list) or not rows or not isinstance(rows[-1],Mapping):
        return {"status":"UNAVAILABLE"}
    raw=rows[-1]
    previous=rows[-2] if len(rows)>=2 and isinstance(rows[-2],Mapping) else {}
    latest_ratio=_float(raw.get("longShortRatio"))
    previous_ratio=_float(previous.get("longShortRatio"))
    long_account=_float(raw.get("longAccount"))
    short_account=_float(raw.get("shortAccount"))
    return {
        "status":"COMPLETE",
        "timestamp":raw.get("timestamp"),
        "previous_timestamp":previous.get("timestamp"),
        "sample_count":sum(
            1 for item in rows[-2:]
            if isinstance(item,Mapping) and _float(item.get("longShortRatio")) is not None
        ),
        "long_short_ratio":latest_ratio,
        "previous_long_short_ratio":previous_ratio,
        "ratio_delta":(
            None
            if latest_ratio is None or previous_ratio is None
            else latest_ratio-previous_ratio
        ),
        "long_pct": None if long_account is None else long_account*100.0,
        "short_pct": None if short_account is None else short_account*100.0,
    }


def _taker_summary(rows: Any) -> dict[str, Any]:
    if not isinstance(rows,list) or not rows:
        return {
            "status":"UNAVAILABLE",
            "sample_count":0,
            "latest_ratio":None,
            "previous_ratio":None,
            "persistence":None,
            "state":"UNAVAILABLE",
        }
    parsed=[]
    for raw in rows[-2:]:
        if not isinstance(raw,Mapping):
            continue
        ratio=_float(raw.get("buySellRatio"))
        if ratio is None:
            continue
        parsed.append({
            "ratio":ratio,
            "timestamp":raw.get("timestamp"),
            "buy_volume":_float(raw.get("buyVol")),
            "sell_volume":_float(raw.get("sellVol")),
        })
    if not parsed:
        return {
            "status":"UNAVAILABLE",
            "sample_count":0,
            "latest_ratio":None,
            "previous_ratio":None,
            "persistence":None,
            "state":"UNAVAILABLE",
        }
    latest=parsed[-1]
    previous=parsed[-2] if len(parsed)>=2 else {}
    sample_count=len(parsed)
    buy_count=sum(1 for item in parsed if item["ratio"]>1.0)
    persistence=buy_count/sample_count if sample_count>=2 else None
    if sample_count>=2 and all(item["ratio"]>1.0 for item in parsed):
        state="PERSISTENT_BUY"
    elif sample_count>=2 and all(item["ratio"]<1.0 for item in parsed):
        state="PERSISTENT_SELL"
    elif latest["ratio"]>1.0:
        state="LATEST_BUY_UNCONFIRMED"
    elif latest["ratio"]<1.0:
        state="LATEST_SELL_UNCONFIRMED"
    else:
        state="NEUTRAL"
    return {
        "status":"COMPLETE" if sample_count>=2 else "PARTIAL",
        "sample_count":sample_count,
        "latest_ratio":latest["ratio"],
        "previous_ratio":previous.get("ratio"),
        "latest_timestamp":latest.get("timestamp"),
        "previous_timestamp":previous.get("timestamp"),
        "latest_buy_volume":latest.get("buy_volume"),
        "latest_sell_volume":latest.get("sell_volume"),
        "persistence":persistence,
        "state":state,
        "persistent_buy":state=="PERSISTENT_BUY",
        "persistent_sell":state=="PERSISTENT_SELL",
    }


def _candidate_symbols(sonar: Mapping[str,Any], micro: Mapping[str,Any], max_symbols:int) -> list[str]:
    micro_index={
        str(_map(r).get("symbol") or "").upper():_map(r)
        for r in micro.get("rows") or [] if str(_map(r).get("symbol") or "")
    }
    ranked=[]
    state_rank={"NORMAL":0,"WATCH":1,"BUILDING":2,"ARMED":3,"IGNITION":4}
    for raw in sonar.get("rows") or []:
        row=_map(raw); symbol=str(row.get("symbol") or "").upper()
        if not symbol or symbol=="BTCUSDT":
            continue
        m=micro_index.get(symbol,{})
        mstate=str(m.get("micro_state") or _map(row.get("features")).get("micro_state") or "")
        active=int(row.get("active_pulse_15m") or 0)
        s_rank=state_rank.get(str(row.get("sonar_state") or "NORMAL"),0)
        m_rank=2 if mstate=="EARLY_ARMED" else 1 if mstate=="BUILDING" else 0
        score=int(row.get("attention_score") or 0)
        rank_delta=int(m.get("rank_delta_1m") or _map(row.get("features")).get("micro_rank_delta_1m") or 0)
        if active<=0 and s_rank<2 and m_rank<=0:
            continue
        ranked.append(((active,max(s_rank,m_rank+1),score,rank_delta,symbol),symbol))
    ranked.sort(reverse=True)
    out=[]
    for _,symbol in ranked:
        if symbol not in out:
            out.append(symbol)
        if len(out)>=max_symbols:
            break
    return out


def _capital_rotation_promoted(
    capital_rotation: Mapping[str, Any],
    *,
    now: datetime,
    max_symbols: int,
) -> dict[str, Any]:
    source_at = _parse(capital_rotation.get("evaluated_at"))
    base = {
        "status": "MISSING",
        "source_model": capital_rotation.get("model"),
        "source_schema_version": capital_rotation.get("schema_version"),
        "source_evaluated_at": capital_rotation.get("evaluated_at"),
        "source_age_seconds": None,
        "eligible_states": sorted(CAPITAL_ROTATION_PROMOTED_STATES),
        "symbols": [],
    }
    if not capital_rotation:
        return base
    if source_at is None:
        base["status"] = "TIMESTAMP_INVALID"
        return base
    if source_at > now:
        base["status"] = "FUTURE_REJECTED"
        return base
    age = max(0.0, (now - source_at).total_seconds())
    base["source_age_seconds"] = age
    if age > CAPITAL_ROTATION_MAX_AGE_SECONDS:
        base["status"] = "STALE_REJECTED"
        return base

    out = []
    for raw in capital_rotation.get("candidates") or []:
        row = _map(raw)
        symbol = str(row.get("symbol") or "").upper().strip()
        state = str(row.get("rotation_state") or "").upper()
        health = str(row.get("health") or "").upper()
        if (
            not symbol
            or symbol == "BTCUSDT"
            or state not in CAPITAL_ROTATION_PROMOTED_STATES
            or health in CAPITAL_ROTATION_BLOCKED_HEALTH
        ):
            continue
        if symbol not in out:
            out.append(symbol)
        if len(out) >= max_symbols:
            break
    base["status"] = "AVAILABLE"
    base["symbols"] = out
    return base


def _admitted_symbols(
    sonar: Mapping[str, Any],
    micro: Mapping[str, Any],
    capital_rotation: Mapping[str, Any],
    *,
    now: datetime,
    max_symbols: int,
) -> dict[str, Any]:
    limit = max(1, min(max_symbols, MAX_SYMBOLS))
    native = _candidate_symbols(sonar, micro, limit)
    rotation = _capital_rotation_promoted(
        capital_rotation,
        now=now,
        max_symbols=limit,
    )
    cr_symbols = list(rotation.get("symbols") or [])
    cr_slots = min(
        len(cr_symbols),
        CAPITAL_ROTATION_MAX_SLOTS,
        max(1, limit // 2),
    )

    selected: list[str] = []
    sources: dict[str, list[str]] = {}

    def add(symbol: str, source: str) -> None:
        if symbol not in sources:
            sources[symbol] = []
        if source not in sources[symbol]:
            sources[symbol].append(source)
        if symbol not in selected and len(selected) < limit:
            selected.append(symbol)

    for symbol in cr_symbols[:cr_slots]:
        add(symbol, "CAPITAL_ROTATION_PROMOTED_PRIOR_CYCLE")
    for symbol in native:
        add(symbol, "MAJOR_MOVER_NATIVE_SONAR_MICRO")
    if len(selected) < limit:
        for symbol in cr_symbols[cr_slots:]:
            add(symbol, "CAPITAL_ROTATION_PROMOTED_PRIOR_CYCLE")
            if len(selected) >= limit:
                break

    # Mark overlaps even if the symbol was already selected by the other source.
    for symbol in selected:
        if symbol in native:
            add(symbol, "MAJOR_MOVER_NATIVE_SONAR_MICRO")
        if symbol in cr_symbols:
            add(symbol, "CAPITAL_ROTATION_PROMOTED_PRIOR_CYCLE")

    return {
        "selected_symbols": selected,
        "selected_symbol_sources": {
            symbol: sources.get(symbol) or []
            for symbol in selected
        },
        "native_symbols": native,
        "capital_rotation": rotation,
        "capital_rotation_reserved_slots": cr_slots,
        "max_symbols": limit,
        "policy": (
            "UP_TO_HALF_SLOTS_CAP3_CAPITAL_ROTATION_PRIOR_CYCLE_"
            "THEN_NATIVE_SONAR_MICRO"
        ),
    }


def _fetch_symbol(symbol:str) -> dict[str,Any]:
    errors=[]
    def get(path,**params):
        try:
            return _http(BINANCE_FUTURES,path,symbol=symbol,**params)
        except Exception as exc:
            errors.append(f"{path}:{type(exc).__name__}")
            return None
    premium=get("/fapi/v1/premiumIndex") or {}
    oi=get("/futures/data/openInterestHist",period="1h",limit=73) or []
    global_ls=get("/futures/data/globalLongShortAccountRatio",period="1h",limit=2) or []
    top_accounts=get("/futures/data/topLongShortAccountRatio",period="1h",limit=2) or []
    top_positions=get("/futures/data/topLongShortPositionRatio",period="1h",limit=2) or []
    taker=get("/futures/data/takerlongshortRatio",period="1h",limit=2) or []
    oi_s=_oi_summary(oi)
    g=_ratio(global_ls); a=_ratio(top_accounts); pos=_ratio(top_positions)
    tak=_taker_summary(taker)
    funding_rate=_float(premium.get("lastFundingRate"))
    available=bool(premium) and oi_s.get("status")=="COMPLETE"
    return {
        "symbol":symbol,
        "derivatives":{
            "availability":"AVAILABLE" if available else "UNAVAILABLE",
            "oi_delta_1h_pct":oi_s.get("change_1h_pct"),
            "oi_delta_8h_pct":oi_s.get("change_8h_pct"),
            "oi_delta_24h_pct":oi_s.get("change_24h_pct"),
            "oi_since_base_pct":oi_s.get("current_vs_lowest_72h_pct"),
            "open_interest_value":oi_s.get("current_open_interest_value"),
            "funding_rate_pct":None if funding_rate is None else funding_rate*100.0,
            "mark_price":_float(premium.get("markPrice")),
            "index_price":_float(premium.get("indexPrice")),
            "global_long_pct":g.get("long_pct"),
            "global_short_pct":g.get("short_pct"),
            "global_long_short_ratio":g.get("long_short_ratio"),
            "global_long_short_ratio_previous":g.get("previous_long_short_ratio"),
            "global_long_short_ratio_delta":g.get("ratio_delta"),
            "top_account_long_pct":a.get("long_pct"),
            "top_account_short_pct":a.get("short_pct"),
            "top_account_long_short_ratio":a.get("long_short_ratio"),
            "top_account_long_short_ratio_previous":a.get("previous_long_short_ratio"),
            "top_account_long_short_ratio_delta":a.get("ratio_delta"),
            "top_position_long_pct":pos.get("long_pct"),
            "top_position_short_pct":pos.get("short_pct"),
            "top_position_long_short_ratio":pos.get("long_short_ratio"),
            "top_position_long_short_ratio_previous":pos.get("previous_long_short_ratio"),
            "top_position_long_short_ratio_delta":pos.get("ratio_delta"),
            "taker_buy_sell_ratio":tak.get("latest_ratio"),
            "taker_buy_sell_ratio_previous":tak.get("previous_ratio"),
            "taker_ratio_persistence":tak.get("persistence"),
            "taker_sequence_state":tak.get("state"),
            "taker_sequence_status":tak.get("status"),
            "taker_sequence_sample_count":tak.get("sample_count"),
            "taker_latest_timestamp":tak.get("latest_timestamp"),
            "taker_previous_timestamp":tak.get("previous_timestamp"),
        },
        "errors":errors,
    }


def _market_reference(runtime_root:Path) -> dict[str,Any]:
    out={"btc_usdt_price":None,"usdt_d_pct":None,"usdt_d_sample_at":None,"source_status":"PARTIAL"}
    try:
        ticker=_http(BINANCE_SPOT,"/api/v3/ticker/price",symbol="BTCUSDT")
        out["btc_usdt_price"]=_float(_map(ticker).get("price"))
    except Exception:
        pass
    ctx=_read(runtime_root/"research/spot_v4_unified_market_context_v1/latest.json")
    contexts=ctx.get("contexts") if isinstance(ctx.get("contexts"),list) else []
    if contexts:
        u=_map(_map(contexts[0]).get("usdt_d"))
        out["usdt_d_pct"]=_float(u.get("usdt_d_pct"))
        out["usdt_d_sample_at"]=u.get("usdt_d_sample_at")
        out["usdt_d_1h_change_pct"]=_float(_map(u.get("usdt_d_frames")).get("1h",{}).get("change_pct"))
        out["usdt_d_1h_trend"]=_map(u.get("usdt_d_frames")).get("1h",{}).get("trend")
    if out["btc_usdt_price"] is not None and out["usdt_d_pct"] is not None:
        out["source_status"]="COMPLETE"
    out["updated_at"]=_iso()
    return out


def main() -> int:
    ap=argparse.ArgumentParser(description=MODEL)
    ap.add_argument("--runtime-root",type=Path,default=DEFAULT_RUNTIME_ROOT)
    ap.add_argument("--state-root",type=Path)
    ap.add_argument("--max-symbols",type=int,default=MAX_SYMBOLS)
    ap.add_argument("--force",action="store_true")
    args=ap.parse_args()
    root=args.runtime_root
    state_root=args.state_root or root/"research/spot_v4_major_mover_context_v1"
    latest=state_root/"latest.json"
    prior=_read(latest)
    prior_at=_parse(prior.get("observed_at"))
    age=(datetime.now(UTC)-prior_at).total_seconds() if prior_at else None
    if not args.force and age is not None and 0 <= age < CACHE_SECONDS:
        print(f"MODEL={MODEL}")
        print(f"STATUS=PASS_CACHED")
        print(f"AGE_SECONDS={age:.1f}")
        print(f"LATEST={latest}")
        return 0

    sonar=_read(root/"research/spot_v4_unified_attention_sonar_v1/latest.json")
    micro=_read(root/"research/spot_v4_micro_sonar_observer_v1/latest.json")
    capital_rotation_path=(
        root/"research/spot_v4_capital_rotation_v1/latest.json"
    )
    capital_rotation=_read(capital_rotation_path)
    if not sonar and not micro:
        print("ERROR=SONAR_AND_MICRO_SOURCE_UNAVAILABLE")
        return 2
    admission=_admitted_symbols(
        sonar,
        micro,
        capital_rotation,
        now=datetime.now(UTC),
        max_symbols=max(1,min(args.max_symbols,MAX_SYMBOLS)),
    )
    symbols=list(admission.get("selected_symbols") or [])
    rows=[]
    with ThreadPoolExecutor(max_workers=min(6,max(1,len(symbols)))) as ex:
        futures={ex.submit(_fetch_symbol,s):s for s in symbols}
        for fut in as_completed(futures):
            rows.append(fut.result())
    rows.sort(key=lambda r:symbols.index(r["symbol"]) if r["symbol"] in symbols else 999)

    catalyst_path=root/"research/spot_v4_major_mover_catalyst_v1/latest.json"
    catalyst_feed=_read(catalyst_path)
    catalyst_index={
        str(_map(x).get("symbol") or "").upper():_map(x)
        for x in catalyst_feed.get("rows") or [] if str(_map(x).get("symbol") or "")
    }
    for row in rows:
        cat=catalyst_index.get(row["symbol"])
        if cat and cat.get("verified") is True:
            row["catalyst"]=dict(cat)

    snapshot={
        "model":MODEL,
        "schema_version":SCHEMA_VERSION,
        "observed_at":_iso(),
        "decision_authority":DECISION_AUTHORITY,
        "execution_effect":EXECUTION_EFFECT,
        "shadow_only":True,
        "automatic_promotion":False,
        "max_symbols":MAX_SYMBOLS,
        "cache_seconds":CACHE_SECONDS,
        "selected_symbols":symbols,
        "selected_symbol_sources":admission.get("selected_symbol_sources") or {},
        "derivatives_admission":{
            "policy":admission.get("policy"),
            "max_symbols":admission.get("max_symbols"),
            "capital_rotation_reserved_slots":admission.get("capital_rotation_reserved_slots"),
            "native_symbols":admission.get("native_symbols") or [],
            "capital_rotation_source_path":str(capital_rotation_path),
            "capital_rotation_status":_map(admission.get("capital_rotation")).get("status"),
            "capital_rotation_source_model":_map(admission.get("capital_rotation")).get("source_model"),
            "capital_rotation_source_schema_version":_map(admission.get("capital_rotation")).get("source_schema_version"),
            "capital_rotation_source_evaluated_at":_map(admission.get("capital_rotation")).get("source_evaluated_at"),
            "capital_rotation_source_age_seconds":_map(admission.get("capital_rotation")).get("source_age_seconds"),
            "capital_rotation_source_max_age_seconds":CAPITAL_ROTATION_MAX_AGE_SECONDS,
            "capital_rotation_eligible_states":_map(admission.get("capital_rotation")).get("eligible_states") or [],
            "capital_rotation_promoted_symbols":_map(admission.get("capital_rotation")).get("symbols") or [],
            "full_universe_derivatives_scan":False,
            "prior_cycle_semantics":True,
        },
        "market_reference":_market_reference(root),
        "catalyst_context":{
            "availability":"AVAILABLE" if catalyst_index else "UNAVAILABLE_EXTERNAL_RESEARCH_REQUIRED",
            "input_path":str(catalyst_path),
            "verified_only":True,
            "automatic_news_inference":False,
        },
        "rows":rows,
    }
    _atomic(latest,snapshot)
    print(f"MODEL={MODEL}")
    print("STATUS=PASS_REFRESHED")
    print("SYMBOLS="+",".join(symbols))
    print(
        "DERIVATIVES_ADMISSION="
        + json.dumps(snapshot.get("derivatives_admission") or {},sort_keys=True)
    )
    print("DERIVATIVES_AVAILABLE="+str(sum(_map(r.get("derivatives")).get("availability")=="AVAILABLE" for r in rows)))
    print("CATALYST_CONTEXT="+snapshot["catalyst_context"]["availability"])
    print("DECISION_AUTHORITY=NONE")
    print("EXECUTION_EFFECT=NONE")
    print(f"LATEST={latest}")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
