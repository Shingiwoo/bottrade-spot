#!/usr/bin/env python3
"""Read-only Market Mover Opportunity Journal, R1 research shadow.

Samples existing Web's Binance Spot rolling 1H/4H/24H Top 10.
Freezes macro and BTC regime with observed timestamps, then records forward prices
without using future candles. No account API, order, READY/PAPER or Telegram access.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sqlite3
import statistics
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

MODEL = "SPOT_V4_MARKET_MOVER_OPPORTUNITY_JOURNAL_R1"
WEB = "http://127.0.0.1:8877"
BINANCE = "https://data-api.binance.vision/api/v3/ticker/price"
BASE = Path("/home/coin_screener_v4_0_0_rc1_1/research")
DATA = BASE / "spot_v4_market_mover_opportunity_journal_r1"
MACRO = BASE / "spot_v4_weekly_macro_context_v1"
HORIZONS = (15, 30, 60, 120)
WINDOWS = ("1h", "4h", "24h")
WIB = ZoneInfo("Asia/Jakarta")
TICK_MAX_GAP_MS = 190_000
MAX_FUTURE_LAG_MS = 135_000
MIN_CONFIDENT_EVENTS = 30
MIN_CONFIDENT_DAYS = 5


def now_ms() -> int:
    return int(time.time() * 1000)


def instant(s: str) -> int:
    if not isinstance(s, str):
        raise ValueError("MISSING_TIMESTAMP")
    d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    if not d.tzinfo:
        raise ValueError("NAIVE_TIMESTAMP")
    return int(d.timestamp() * 1000)


def iso(t: int) -> str:
    return datetime.fromtimestamp(t / 1000, timezone.utc).isoformat()


def to_wib(t: int) -> datetime:
    return datetime.fromtimestamp(t / 1000, WIB)


def positive(v) -> float | None:
    try:
        v = float(v)
        return v if 0 < v < float("inf") else None
    except (ValueError, TypeError):
        return None


def http_json(url: str, timeout: int = 12):
    req = Request(url, headers={"User-Agent": "bottrade-spot-r1-mover-journal/1.0"})
    with urlopen(req, timeout=timeout) as r:
        if r.status != 200:
            raise ValueError("HTTP_NOT_200")
        buf = r.read(2_500_001)
    if len(buf) > 2_500_000:
        raise ValueError("SOURCE_RESPONSE_TOO_LARGE")
    return json.loads(buf)


def macro_packet(path: Path, captured_ms: int) -> dict:
    """No lookahead: validity-from is NEVER evidence of publication time."""
    missing = {"status": "UNAVAILABLE", "reason": "NO_CAUSAL_MACRO_AT_SNAPSHOT"}
    try:
        pointer = json.loads((path / "macro_baseline_active.json").read_text())
        if pointer.get("schema") != "SPOT_V4_MACRO_BASELINE_ACTIVE_POINTER_V1":
            raise ValueError("BAD_POINTER")
        activated_ms = instant(pointer["activated_at"])
        target = Path(pointer["baseline_path"]).resolve()
        if target.parent != (path / "baselines").resolve():
            raise ValueError("MACRO_PATH_NOT_ALLOWLISTED")
        if activated_ms > captured_ms:
            raise ValueError("MACRO_ACTIVATED_LATER")
        raw = target.read_bytes()
        if len(raw) > 500000:
            raise ValueError("MACRO_TOO_LARGE")
        baseline = json.loads(raw)
        generated_ms = instant(baseline["generated_at"])
        if generated_ms > captured_ms:
            raise ValueError("MACRO_GENERATED_LATER")
        if baseline.get("baseline_id") != pointer.get("baseline_id"):
            raise ValueError("MACRO_ID_MISMATCH")
        valid_start, valid_end = instant(baseline["valid_from"]), instant(baseline["valid_until"])
        if not valid_start <= captured_ms < valid_end:
            raise ValueError("MACRO_OUTSIDE_WINDOW")
        return {"status": "AS_OF_AVAILABLE", "baseline_id": baseline["baseline_id"],
                "issued_at_ms": generated_ms, "activated_at_ms": activated_ms,
                "macro_confidence": baseline.get("macro_confidence", "UNKNOWN"),
                "weekly_regime": baseline.get("weekly_regime", []),
                "macro_cluster_state": baseline.get("macro_cluster_state"),
                "btc_path": baseline.get("btc_path", {}),
                "major_support": baseline.get("major_support", []),
                "major_resistance": baseline.get("major_resistance", []),
                "high_risk_windows_wib": baseline.get("main_high_risk_windows_wib", []),
                "source_sha256": sha256(raw).hexdigest(),
                "source_kind": "WEEKLY_MACRO_ACTIVE_AT_CAPTURE"}
    except (OSError, KeyError, ValueError, TypeError, json.JSONDecodeError) as exc:
        return {**missing, "reason": type(exc).__name__}


def user_thesis_packet(path: Path, captured_ms: int) -> dict:
    """Optional operator-recorded analyst thesis; NEVER backdate its acceptance."""
    missing = {"status": "UNAVAILABLE", "reason": "NO_USER_THESIS_REGISTERED"}
    try:
        d = json.loads(path.read_text())
        if d.get("schema") != "USER_BTC_MACRO_THESIS_R1":
            raise ValueError("BAD_THESIS_SCHEMA")
        registered = instant(d["registered_at"])
        reported = instant(d["analysis_reported_at"])
        if max(registered, reported) > captured_ms:
            raise ValueError("THESIS_NOT_YET_KNOWN")
        if d.get("bias") not in ("MIXED_DEFENSIVE", "BULL_CONDITIONAL",
                                 "BEAR_CONDITIONAL", "NEUTRAL", "UNKNOWN"):
            raise ValueError("BAD_THESIS_BIAS")
        return {"status": "AS_OF_AVAILABLE", "registered_at_ms": registered,
                "analysis_reported_at_ms": reported, "bias": d["bias"],
                "btc_support": d.get("btc_support", []),
                "btc_resistance": d.get("btc_resistance", []),
                "scenario": d.get("scenario", {}),
                "provenance": str(d.get("provenance", ""))[:250]}
    except (OSError, KeyError, ValueError, TypeError, json.JSONDecodeError) as exc:
        return {**missing, "reason": type(exc).__name__}


def validated_market(web_packet, captured_ms: int):
    m = web_packet.get("market_movers", {})
    fresh = m.get("freshness", {})
    if (m.get("model") != "SPOT_V4_WEB_MARKET_MOVER_STREAM_V1"
        and m.get("source") != "BINANCE_SPOT_ALL_MARKET_ROLLING_WS"):
        raise ValueError("WRONG_MARKET_MOVER_SOURCE")
    if fresh.get("ready") is not True or fresh.get("stale") is True:
        raise ValueError("MARKET_MOVER_STALE")
    if fresh.get("max_event_age_ms") is None or fresh["max_event_age_ms"] > 5000:
        raise ValueError("MARKET_MOVER_EVENT_STALE")
    windows = m.get("windows", {})
    rows = []
    for window in WINDOWS:
        batch = windows.get(window)
        if not isinstance(batch, dict) or batch.get("stale") is True:
            raise ValueError("MARKET_MOVER_WINDOW_UNAVAILABLE_" + window)
        for side in ("gainers", "losers"):
            ranked = batch.get(side)
            if not isinstance(ranked, list):
                raise ValueError("MARKET_MOVER_RANKS_MISSING_" + window)
            for rank, raw in enumerate(ranked[:10], 1):
                sym = raw.get("symbol")
                price = positive(raw.get("price"))
                evt = raw.get("event_time_ms")
                if (not isinstance(sym, str) or not re.fullmatch(r"[A-Z0-9]{3,18}USDT", sym)
                    or sym == "BTCUSDT" or price is None or not isinstance(evt, int)
                    or not 0 <= captured_ms - evt <= 8000):
                    continue
                rows.append({"window": window, "side": side, "rank": rank,
                             "symbol": sym, "price": price,
                             "event_time_ms": evt,
                             "change_1h_pct": raw.get("change_1h_pct"),
                             "change_4h_pct": raw.get("change_4h_pct"),
                             "change_24h_pct": raw.get("change_24h_pct"),
                             "quote_volume_24h": raw.get("quote_volume_24h"),
                             "quote_volume_4h": raw.get("quote_volume_4h"),
                             "state": raw.get(f"{'gainer' if side == 'gainers' else 'loser'}_state_{window}")})
    if not rows:
        raise ValueError("NO_VALID_MARKET_MOVER_ROWS")
    return rows, m.get("source")


def btc_context(packet: dict, captured_ms: int) -> dict:
    try:
        if packet.get("model") != "SPOT_V4_WEB_QUICK_RADAR_V2_SHADOW":
            raise ValueError("UNEXPECTED_MARKET_REGIME_SOURCE")
        if captured_ms - int(packet["as_of_ms"]) > 180000:
            raise ValueError("REGIME_STALE")
        if packet.get("ui", {}).get("can_buy") is not False:
            raise ValueError("NOT_SHADOW")
        m = packet["market_regime"]
        btc = m["btc"]
        if captured_ms - btc["as_of_ms"] > 600000 or not positive(btc["price_usdt"]):
            raise ValueError("BTC_STALE")
        return {"status": "FRESH", "regime": m.get("state"), "confidence": m.get("confidence"),
                "btc_price": btc["price_usdt"], "btc_candle_closed_at_ms": btc["as_of_ms"],
                "btc_15m_pct": m.get("btc_15m_change_pct"), "btc_1h_pct": m.get("btc_1h_change_pct"),
                "btc_buyer_5m_pct": btc.get("buyer_5m_pct"),
                "eth_btc": m.get("eth_btc"), "usdt_d": m.get("usdt_d"),
                "btc_d": m.get("btc_d"), "btc_shock": m.get("btc_shock")}
    except (ValueError, TypeError, KeyError, AttributeError):
        return {"status": "UNAVAILABLE", "reason": "MARKET_REGIME_UNVERIFIED"}


def fetch_quotes(symbols: set[str]) -> dict[str, float]:
    if not symbols:
        return {}
    if len(symbols) > 350 or any(not re.fullmatch(r"[A-Z0-9]{3,18}USDT", s) for s in symbols):
        raise ValueError("INVALID_WATCHLIST")
    out = {}
    names = sorted(symbols)
    for offset in range(0, len(names), 70):
        segment = names[offset:offset + 70]
        url = BINANCE + "?" + urlencode({"symbols": json.dumps(segment, separators=(",", ":"))})
        reply = http_json(url, timeout=10)
        if not isinstance(reply, list):
            raise ValueError("INVALID_BINANCE_TICKER_RESPONSE")
        for row in reply:
            if isinstance(row, dict) and row.get("symbol") in segment:
                price = positive(row.get("price"))
                if price is not None:
                    out[row["symbol"]] = price
    return out


SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS captures(
 id INTEGER PRIMARY KEY, bucket_ms INTEGER UNIQUE NOT NULL, captured_ms INTEGER NOT NULL,
 captured_utc TEXT NOT NULL, local_hour INTEGER NOT NULL, local_day TEXT NOT NULL,
 source TEXT NOT NULL, btc_json TEXT NOT NULL, macro_json TEXT NOT NULL,
 user_thesis_json TEXT NOT NULL, recorded_at_ms INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS rankings(
 capture_id INTEGER NOT NULL REFERENCES captures(id), window TEXT NOT NULL,
 side TEXT NOT NULL, rank INTEGER NOT NULL, symbol TEXT NOT NULL,
 price REAL NOT NULL, event_at_ms INTEGER NOT NULL, features_json TEXT NOT NULL,
 PRIMARY KEY(capture_id,window,side,rank));
CREATE TABLE IF NOT EXISTS discoveries(
 id INTEGER PRIMARY KEY, first_capture_id INTEGER NOT NULL REFERENCES captures(id),
 symbol TEXT NOT NULL, window TEXT NOT NULL, side TEXT NOT NULL, local_day TEXT NOT NULL,
 first_at_ms INTEGER NOT NULL, first_price REAL NOT NULL, first_rank INTEGER NOT NULL,
 bootstrap_censored INTEGER NOT NULL, UNIQUE(symbol,window,side,local_day));
CREATE TABLE IF NOT EXISTS ticks(
 capture_id INTEGER NOT NULL REFERENCES captures(id), symbol TEXT NOT NULL,
 observed_ms INTEGER NOT NULL, price REAL NOT NULL, source TEXT NOT NULL,
 PRIMARY KEY(capture_id,symbol));
CREATE TABLE IF NOT EXISTS outcomes(
 discovery_id INTEGER NOT NULL REFERENCES discoveries(id), horizon_min INTEGER NOT NULL,
 observed_at_ms INTEGER NOT NULL, outcome_status TEXT NOT NULL,
 close_return_pct REAL, mfe_sample_pct REAL, mae_sample_pct REAL,
 btc_return_pct REAL, rs_vs_btc_pp REAL, samples INTEGER NOT NULL,
 coverage_ratio REAL NOT NULL,
 PRIMARY KEY(discovery_id,horizon_min));
CREATE INDEX IF NOT EXISTS discover_time ON discoveries(first_at_ms);
CREATE INDEX IF NOT EXISTS tick_symbol_time ON ticks(symbol,observed_ms);
"""


def db_open(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(path), timeout=20)
    con.execute("PRAGMA journal_mode=WAL")
    con.executescript(SCHEMA)
    return con


def pending_symbols(db, now: int) -> set[str]:
    earliest = now - (max(HORIZONS) + 5) * 60000
    return {s for (s,) in db.execute(
        "SELECT DISTINCT symbol FROM discoveries WHERE first_at_ms>=? AND first_at_ms<=?",
        (earliest, now))}


def discover(db, capture_id, rows, at_ms, bootstrap: bool):
    local = to_wib(at_ms).date().isoformat()
    for x in rows:
        db.execute("""INSERT OR IGNORE INTO discoveries(
          first_capture_id,symbol,window,side,local_day,first_at_ms,first_price,first_rank,bootstrap_censored)
          VALUES(?,?,?,?,?,?,?,?,?)""",
          (capture_id, x["symbol"], x["window"], x["side"], local,
           at_ms, x["price"], x["rank"], int(bootstrap)))


def mature(db, now: int) -> tuple[int, int]:
    ready = db.execute("""
      SELECT d.id,d.symbol,d.first_at_ms,d.first_price,h.horizon,
             d.bootstrap_censored FROM discoveries d CROSS JOIN
        (SELECT 15 AS horizon UNION SELECT 30 UNION SELECT 60 UNION SELECT 120) h
      LEFT JOIN outcomes o ON o.discovery_id=d.id AND o.horizon_min=h.horizon
      WHERE o.discovery_id IS NULL AND d.first_at_ms+h.horizon*60000<=?
      ORDER BY d.id,h.horizon LIMIT 2000""", (now,)).fetchall()
    ok = bad = 0
    for did,sym,first_ms,base,horizon,bootstrap in ready:
        target = first_ms + horizon * 60000
        vals = db.execute("""SELECT observed_ms,price FROM ticks WHERE symbol=?
                           AND observed_ms>=? AND observed_ms<=?
                           ORDER BY observed_ms""",
                          (sym,first_ms,target+MAX_FUTURE_LAG_MS)).fetchall()
        before = [(t,p) for t,p in vals if t <= target]
        next_ticks = [(t,p) for t,p in vals if target <= t <= target+MAX_FUTURE_LAG_MS]
        observed = next_ticks[0] if next_ticks else None
        segment = before + ([observed] if observed and (not before or observed[0] != before[-1][0]) else [])
        if observed is None and now < target + MAX_FUTURE_LAG_MS:
            # Await the late tick for this specific horizon; do not lock an
            # incomplete label before the tolerance deadline has elapsed.
            continue
        if not segment:
            # Past the lateness deadline: never leave missing outcomes pending
            # forever, and never convert missing data into positive outcomes.
            db.execute("""INSERT OR IGNORE INTO outcomes(
                discovery_id,horizon_min,observed_at_ms,outcome_status,
                close_return_pct,mfe_sample_pct,mae_sample_pct,
                btc_return_pct,rs_vs_btc_pp,samples,coverage_ratio)
                VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                (did,horizon,now,"CENSORED_INCOMPLETE",None,None,None,None,None,0,0))
            bad += 1
            continue
        gaps = [segment[0][0] - first_ms]+[b[0]-a[0] for a,b in zip(segment,segment[1:])]
        ratio = min(1.0, len(before)/max(1,horizon))
        coverage = (not bootstrap and observed is not None
                    and len(before) >= int(horizon * .90)
                    and not any(g > TICK_MAX_GAP_MS for g in gaps))
        # BTC reference must be measured contemporaneously; absent BTC marks
        # forward RS unavailable, never inferred from a later close.
        bt0 = db.execute("""SELECT price FROM ticks WHERE symbol='BTCUSDT'
            AND observed_ms>=? AND observed_ms<=? ORDER BY observed_ms LIMIT 1""",
            (first_ms,first_ms+MAX_FUTURE_LAG_MS)).fetchone()
        bt1 = db.execute("""SELECT price FROM ticks WHERE symbol='BTCUSDT'
            AND observed_ms>=? AND observed_ms<=? ORDER BY observed_ms LIMIT 1""",
            (target,target+MAX_FUTURE_LAG_MS)).fetchone()
        btc_ret = 100*(bt1[0]/bt0[0]-1) if bt0 and bt1 else None
        status = "COMPLETE" if coverage and btc_ret is not None else "CENSORED_INCOMPLETE"
        end_price = observed[1] if observed else None
        ret = 100*(end_price/base-1) if end_price else None
        mfe = 100*(max(p for t,p in segment)/base-1)
        mae = 100*(min(p for t,p in segment)/base-1)
        db.execute("""INSERT OR IGNORE INTO outcomes(
            discovery_id,horizon_min,observed_at_ms,outcome_status,close_return_pct,
            mfe_sample_pct,mae_sample_pct,btc_return_pct,rs_vs_btc_pp,samples,coverage_ratio)
            VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
            (did,horizon,now,status,ret,mfe,mae,btc_ret,
             ret-btc_ret if ret is not None and btc_ret is not None else None,
             len(segment),ratio))
        ok += status == "COMPLETE"
        bad += status != "COMPLETE"
    return ok,bad


def classify_candidate(row: dict, btc: dict) -> dict:
    """Causal discovery-only tag. No entry/exit permission or trading signal."""
    def numeric(key):
        try:
            v=float(row.get(key))
            return v if abs(v) < float("inf") else None
        except (TypeError,ValueError):
            return None
    one,four,day=numeric("change_1h_pct"),numeric("change_4h_pct"),numeric("change_24h_pct")
    vol24=numeric("quote_volume_24h")
    vol4=numeric("quote_volume_4h")
    reasons=[]
    if one is None or four is None or day is None or vol24 is None:
        stage="DATA_PARTIAL"
    elif vol24 < 250000 or vol4 is not None and vol4 < 30000:
        stage="WAIT_LIQUIDITY"
    elif four >= 15 or day >= 30:
        stage="POST_EXPANSION_ANTI_CHASE"
    elif row["side"]=="gainers" and row["window"] in ("4h","24h") and (
         -3 <= four <= 8 and -10 <= day <= 18 and one > 0):
        stage="PRE_GAINER_OR_EARLY_ROTATION_WATCH"
    elif row["side"]=="gainers" and row["window"]=="1h" and (
         one >= 1 and four < 12):
        stage="EARLY_MOMENTUM_WATCH"
    else:
        stage="TRACK_ONLY"
    btc_rs=None
    if one is not None and btc.get("status")=="FRESH":
        btc1=btc.get("btc_1h_pct")
        if isinstance(btc1,(int,float)):
            btc_rs=round(one-float(btc1),3)
    if btc.get("btc_shock") is True:
        reasons.append("BTC_SHOCK_WAIT")
    elif btc.get("status")!="FRESH":
        reasons.append("BTC_CONTEXT_UNAVAILABLE")
    if btc_rs is not None and btc_rs <= 0:
        reasons.append("RS_1H_NOT_POSITIVE")
    if stage=="POST_EXPANSION_ANTI_CHASE":
        reasons.append("POST_VERTICAL_NOT_FRESH_ENTRY")
    score=0
    if stage=="PRE_GAINER_OR_EARLY_ROTATION_WATCH":score+=35
    if stage=="EARLY_MOMENTUM_WATCH":score+=25
    if stage=="POST_EXPANSION_ANTI_CHASE":score-=20
    if vol24 is not None and vol24>1000000:score+=12
    if vol4 is not None and vol4>100000:score+=10
    if btc_rs is not None and btc_rs>0:score+=12
    if four is not None and 0<=four<=8:score+=8
    if one is not None and one>0:score+=5
    if btc.get("btc_shock") is True:score-=30
    return {"stage":stage,"discovery_score":max(0,min(100,score)),
            "rs_1h_vs_btc_pp":btc_rs,"flags":reasons,
            "decision_authority":"NONE","can_buy":False}


def current_candidates(db, *, window: str="all") -> dict:
    if window not in (*WINDOWS,"all"):
        raise ValueError("INVALID_WINDOW")
    latest=db.execute("SELECT id,captured_ms,btc_json,macro_json,user_thesis_json FROM captures ORDER BY id DESC LIMIT 1").fetchone()
    if not latest:
        return {"model":MODEL,"status":"NO_CAPTURE_YET","candidates":[],"can_buy":False}
    cid,at,btc,macro,thesis=latest
    btc=json.loads(btc);macro=json.loads(macro);thesis=json.loads(thesis)
    params=(cid,) if window=="all" else (cid,window)
    rows=db.execute("""SELECT r.window,r.side,r.rank,r.symbol,r.price,r.features_json,
                    d.first_at_ms,d.bootstrap_censored FROM rankings r
                    LEFT JOIN discoveries d ON d.symbol=r.symbol AND d.window=r.window
                     AND d.side=r.side AND d.local_day=?
                    WHERE r.capture_id=? """+("" if window=="all" else " AND r.window=? ")+
                    " ORDER BY r.window,r.side,r.rank", (to_wib(at).date().isoformat(),*params)).fetchall()
    candidates=[]
    for w,side,rank,sym,price,raw,first_at,bootstrap in rows:
        if side!="gainers":continue
        feature=json.loads(raw)
        tag=classify_candidate(feature,btc)
        candidates.append({"symbol":sym,"window":w,"rank":rank,"price_at_snapshot":price,
                           "observed_at_ms":at,"first_seen_at_ms":first_at,
                           "bootstrap_censored":bool(bootstrap),
                           "stage":tag["stage"],"discovery_score":tag["discovery_score"],
                           "rs_1h_vs_btc_pp":tag["rs_1h_vs_btc_pp"],"flags":tag["flags"],
                           "can_buy":False})
    candidates.sort(key=lambda x:(-x["discovery_score"],x["window"],x["rank"]))
    return {"model":MODEL,"status":"RESEARCH_SHADOW","observed_at_ms":at,
            "btc_regime":btc.get("regime"),"btc_confidence":btc.get("confidence"),
            "weekly_macro_status":macro.get("status"),
            "weekly_macro_id":macro.get("baseline_id"),
            "user_macro_status":thesis.get("status"),
            "candidates":candidates,"can_buy":False,"decision_authority":"NONE"}



def observe(db, *, market: dict, regime: dict, weekly: dict, thesis: dict,
            quote_prices: dict, captured_ms: int) -> dict:
    """Atomic recorder; all ranking rows are stored before any outcomes."""
    bucket = captured_ms // 60000 * 60000
    rows, source = validated_market(market, captured_ms)
    local = to_wib(captured_ms)
    db.execute("BEGIN IMMEDIATE")
    try:
        prev = db.execute("SELECT COUNT(*) FROM captures").fetchone()[0]
        exists = db.execute("SELECT id FROM captures WHERE bucket_ms=?", (bucket,)).fetchone()
        if exists:
            db.rollback()
            return {"status":"DUPLICATE_MINUTE","captured_ms":captured_ms,"capture_id":exists[0]}
        db.execute("""INSERT INTO captures(bucket_ms,captured_ms,captured_utc,local_hour,
           local_day,source,btc_json,macro_json,user_thesis_json,recorded_at_ms)
           VALUES(?,?,?,?,?,?,?,?,?,?)""",
           (bucket,captured_ms,iso(captured_ms),local.hour,local.date().isoformat(),
            source,json.dumps(regime,sort_keys=True),json.dumps(weekly,sort_keys=True),
            json.dumps(thesis,sort_keys=True),now_ms()))
        capture_id=db.execute("SELECT last_insert_rowid()").fetchone()[0]
        for row in rows:
            db.execute("""INSERT INTO rankings(capture_id,window,side,rank,symbol,price,event_at_ms,features_json)
                         VALUES(?,?,?,?,?,?,?,?)""",
                (capture_id,row["window"],row["side"],row["rank"],row["symbol"],
                row["price"],row["event_time_ms"],json.dumps(row,sort_keys=True)))
        discover(db,capture_id,rows,captured_ms,bootstrap=prev<30)
        for sym,price in quote_prices.items():
            if positive(price) is not None:
                db.execute("""INSERT INTO ticks(capture_id,symbol,observed_ms,price,source)
                    VALUES(?,?,?,?,?)""",(capture_id,sym,captured_ms,price,"BINANCE_SPOT_PUBLIC_PRICE"))
        if regime.get("status")=="FRESH" and positive(regime.get("btc_price")) and "BTCUSDT" not in quote_prices:
            db.execute("""INSERT INTO ticks(capture_id,symbol,observed_ms,price,source)
                    VALUES(?,?,?,?,?)""",(capture_id,"BTCUSDT",captured_ms,
                    regime["btc_price"],"BINANCE_SPOT_CLOSED_5M_NOT_TICK"))
        valid,incomplete=mature(db,captured_ms)
        db.commit()
        return {"status":"CAPTURED","capture_id":capture_id,"captured_at_wib":local.isoformat(),
                "ranking_rows":len(rows),"quote_count":len(quote_prices),
                "mature_complete":valid,"mature_censored":incomplete,
                "weekly_macro_status":weekly.get("status"),
                "btc_context_status":regime.get("status")}
    except BaseException:
        db.rollback()
        raise


def capture(db, *, web=WEB, path=MACRO, thesis_path: Path | None=None, at_ms=None):
    t=now_ms() if at_ms is None else at_ms
    market=http_json(web+"/api/v2/market-movers/live?top_n=10")
    rows,_=validated_market(market,t)
    regime=btc_context(http_json(web+"/api/v2/quick-radar?symbols="),t)
    macro=macro_packet(path,t)
    thesis=user_thesis_packet(thesis_path,t) if thesis_path else {"status":"UNAVAILABLE","reason":"NOT_CONFIGURED"}
    symbols={x["symbol"] for x in rows} | pending_symbols(db,t) | {"BTCUSDT"}
    quotes=fetch_quotes(symbols)
    # Rank prices do not replace independently observed Binance quote for forward
    # outcome; missing quotes cause censoring rather than invented execution price.
    return observe(db,market=market,regime=regime,weekly=macro,thesis=thesis,
                   quote_prices=quotes,captured_ms=t)


def hourly_report(db, *, horizon=60, min_n=MIN_CONFIDENT_EVENTS, min_days=MIN_CONFIDENT_DAYS):
    if horizon not in HORIZONS:
        raise ValueError("INVALID_HORIZON")
    # One discovery per coin/day; avoids 1H+4H+24H repetitions inflating sample.
    seen = set()
    grouped = {}
    cur=db.execute("""SELECT d.id,d.symbol,d.local_day,d.first_at_ms,d.window,d.side,
             c.local_hour,c.btc_json,c.macro_json,c.user_thesis_json,
             o.outcome_status,o.close_return_pct,o.mfe_sample_pct,o.mae_sample_pct,
             o.rs_vs_btc_pp,o.coverage_ratio
       FROM discoveries d JOIN captures c ON c.id=d.first_capture_id
       JOIN outcomes o ON o.discovery_id=d.id AND o.horizon_min=?
       WHERE d.side='gainers' ORDER BY d.local_day,d.symbol,d.first_at_ms""",(horizon,))
    for id,sym,day,t,window,side,hour,btc_s,mac_s,thr_s,status,ret,mfe,mae,rs,cov in cur:
        key=(sym,day)
        if key in seen:continue
        seen.add(key)
        if status!="COMPLETE":continue
        btc=json.loads(btc_s);macro=json.loads(mac_s);thesis=json.loads(thr_s)
        # Attribute the macro only if it was causally available; otherwise use
        # unknown rather than the most recent weekly baseline.
        macro_label=(thesis["bias"] if thesis.get("status")=="AS_OF_AVAILABLE"
                     else "/".join(macro.get("weekly_regime", [])) if macro.get("status")=="AS_OF_AVAILABLE"
                     else "MACRO_UNKNOWN")
        regime=btc.get("regime") if btc.get("status")=="FRESH" else "BTC_UNKNOWN"
        group=grouped.setdefault((hour,regime,macro_label),[])
        group.append((day,ret,mfe,mae,rs))
    output=[]
    for (hour,regime,macro_label),a in sorted(grouped.items()):
        days=len({v[0] for v in a})
        sample=len(a)
        def safeavg(v):return round(statistics.mean(v),3) if v else None
        returns=[v[1] for v in a if v[1] is not None]
        rs=[v[4] for v in a if v[4] is not None]
        wins=sum(v>=2 for v in returns)
        output.append({"wib_hour":f"{hour:02d}:00–{hour:02d}:59",
                       "btc_regime":regime,"macro_at_discovery":macro_label,
                       "events":sample,"distinct_days":days,
                       "sample_status":"VALIDATED" if sample>=min_n and days>=min_days else "INSUFFICIENT_SAMPLE",
                       "return_avg_pct":safeavg(returns),
                       "mfe_sample_avg_pct":safeavg([v[2] for v in a if v[2] is not None]),
                       "mae_sample_avg_pct":safeavg([v[3] for v in a if v[3] is not None]),
                       "hit_2pct_end_rate":round(wins/len(returns),4) if returns else None,
                       "rs_vs_btc_avg_pp":safeavg(rs)})
    return {"model":MODEL,"horizon_minutes":horizon,"timezone":"Asia/Jakarta",
            "status":"OBSERVATIONAL_NOT_TRADING_AUTHORITY",
            "method":"first_coin_per_wib_day; closed future sample; complete-only; stratified BTC & causal macro",
            "sample_requirement":{"min_events":min_n,"min_distinct_days":min_days},
            "recommended_hour":None if not any(x["sample_status"]=="VALIDATED" for x in output) else
               max((x for x in output if x["sample_status"]=="VALIDATED"),
                   key=lambda x:(x["hit_2pct_end_rate"],x["rs_vs_btc_avg_pp"] or 0))["wib_hour"],
            "hours":output,"can_buy":False}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=("capture","report","status","candidates"))
    p.add_argument("--database",default=str(DATA/"journal.sqlite3"))
    p.add_argument("--web-url",default=WEB)
    p.add_argument("--horizon",type=int,default=60)
    p.add_argument("--user-thesis",default="")
    p.add_argument("--window",choices=("all",)+WINDOWS,default="all")
    a=p.parse_args()
    con=db_open(Path(a.database))
    try:
        if a.action=="capture":
            result=capture(con,web=a.web_url,
                           thesis_path=Path(a.user_thesis) if a.user_thesis else None)
        elif a.action=="report":
            result=hourly_report(con,horizon=a.horizon)
        elif a.action=="candidates":
            result=current_candidates(con,window=a.window)
        else:
            result={"model":MODEL,"captures":con.execute("SELECT COUNT(*) FROM captures").fetchone()[0],
                    "discoveries":con.execute("SELECT COUNT(*) FROM discoveries").fetchone()[0],
                    "outcomes_complete":con.execute("SELECT COUNT(*) FROM outcomes WHERE outcome_status='COMPLETE'").fetchone()[0],
                    "last_capture_ms":con.execute("SELECT MAX(captured_ms) FROM captures").fetchone()[0],
                    "can_buy":False}
        print(json.dumps(result,ensure_ascii=False,sort_keys=True))
    finally:
        con.close()


if __name__=="__main__":
    main()
