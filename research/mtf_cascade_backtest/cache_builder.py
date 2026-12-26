#!/usr/bin/env python3
"""Download top-20 Binance Spot USDT pairs, 365d klines for 15m/30m/45m/1h.
Cache to ./cache as .npz + metadata.json.
Non-production research tool.
"""
import json, os, sys, time, math
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
import numpy as np

BASE = "https://api.binance.com"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache")
TFS = ["15m", "30m", "45m", "1h"]
DAYS = 365
STABLES = {"USDC","FDUSD","TUSD","USDP","DAI","BUSD","EUR","AEUR","USD1","EURI","PAX","USDS","XUSD","BFUSD","RLUSD","U"}
TOKENIZED_STOCKS = {"SOXLB","NVDAB","ANTB","SNDKB","AAPLB","TSLAB","MSTRB","COINB","HOODB"}

os.makedirs(OUT, exist_ok=True)
sess = requests.Session()

def get_json(url, params=None, tries=5):
    for i in range(tries):
        try:
            r = sess.get(url, params=params, timeout=20)
            if r.status_code == 200:
                return r.json()
            if r.status_code in (418, 429):
                time.sleep(2 ** i)
                continue
            r.raise_for_status()
        except Exception as e:
            if i == tries - 1:
                raise
            time.sleep(1.5 ** i)
    raise RuntimeError("request failed")

def tf_ms(tf):
    n = int(tf[:-1]); u = tf[-1]
    return n * {"m":60_000,"h":3_600_000,"d":86_400_000}[u]

def select_top20():
    info = get_json(f"{BASE}/api/v3/exchangeInfo")
    spot = {s["symbol"]: s for s in info["symbols"] if s["quoteAsset"]=="USDT" and s["status"]=="TRADING" and s["isSpotTradingAllowed"]}
    tick = get_json(f"{BASE}/api/v3/ticker/24hr")
    rows = []
    for t in tick:
        sym = t["symbol"]
        if sym not in spot: continue
        base = spot[sym]["baseAsset"]
        if base in STABLES: continue
        if base in TOKENIZED_STOCKS: continue
        if base in {"BTC", "ETH"}: continue
        if base.endswith(("UP","DOWN","BULL","BEAR")) and base not in {"SUPER","JUP","SUN","PUMP","PUMPBTC"}: continue
        try: qv = float(t["quoteVolume"])
        except: continue
        rows.append((qv, sym, base))
    rows.sort(reverse=True)
    # pick top 20 unique bases
    picked = []
    seen = set()
    for qv, sym, base in rows:
        if base in seen: continue
        seen.add(base)
        picked.append({"symbol": sym, "base": base, "quoteVolume24h": qv})
        if len(picked) == 20: break
    out = []
    for p in picked:
        s = spot[p["symbol"]]
        tick_size = None
        step_size = None
        for f in s.get("filters", []):
            if f.get("filterType") == "PRICE_FILTER":
                tick_size = f.get("tickSize")
            if f.get("filterType") == "LOT_SIZE":
                step_size = f.get("stepSize")
        p["tickSize"] = float(tick_size) if tick_size else None
        p["stepSize"] = float(step_size) if step_size else None
        out.append(p)
    return out

def fetch_klines(symbol, tf, start_ms, end_ms):
    rows = []
    cur = start_ms
    step = tf_ms(tf)
    while cur < end_ms:
        data = get_json(f"{BASE}/api/v3/klines", {"symbol": symbol, "interval": tf, "startTime": cur, "endTime": end_ms, "limit": 1000})
        if not data:
            break
        rows.extend(data)
        last = data[-1][0]
        nxt = last + step
        if nxt <= cur:
            break
        cur = nxt
        if len(data) < 1000:
            # reached end of available
            break
        time.sleep(0.04)
    # dedupe & only closed: close_time < now
    now_ms = int(time.time() * 1000)
    dedup = {}
    for r in rows:
        dedup[int(r[0])] = r
    arr = []
    for ot in sorted(dedup):
        r = dedup[ot]
        close_time = int(r[6])
        if close_time >= now_ms:
            continue
        arr.append((
            int(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[5]),
            int(r[6]), float(r[7]), int(r[8]), float(r[9]), float(r[10]), float(r[11])
        ))
    return arr

def save_npz(symbol, tf, arr):
    path = os.path.join(OUT, f"{symbol}_{tf}.npz")
    if arr:
        a = np.array(arr, dtype=object)
        np.savez_compressed(
            path,
            open_time=np.array([x[0] for x in arr], dtype=np.int64),
            open=np.array([x[1] for x in arr], dtype=np.float64),
            high=np.array([x[2] for x in arr], dtype=np.float64),
            low=np.array([x[3] for x in arr], dtype=np.float64),
            close=np.array([x[4] for x in arr], dtype=np.float64),
            volume=np.array([x[5] for x in arr], dtype=np.float64),
            close_time=np.array([x[6] for x in arr], dtype=np.int64),
            quote_volume=np.array([x[7] for x in arr], dtype=np.float64),
            trades=np.array([x[8] for x in arr], dtype=np.int64),
            taker_buy_base=np.array([x[9] for x in arr], dtype=np.float64),
            taker_buy_quote=np.array([x[10] for x in arr], dtype=np.float64),
        )
    return len(arr)

def agg_45m(arr15):
    # aggregate closed 15m bars into 45m bars, aligned to UTC 00:00
    out = []
    cur = []
    for r in arr15:
        ot = r[0]
        if ot % (45 * 60 * 1000) != 0 and not cur:
            continue
        cur.append(r)
        if len(cur) == 3:
            out.append((
                cur[0][0], cur[0][1], max(x[2] for x in cur), min(x[3] for x in cur),
                cur[-1][4], sum(x[5] for x in cur), cur[-1][6], sum(x[7] for x in cur),
                sum(x[8] for x in cur), sum(x[9] for x in cur), sum(x[10] for x in cur), 0.0
            ))
            cur = []
    return out

def job(sym, tf, start_ms, end_ms):
    if tf == "45m":
        return sym, tf, 0, True
    arr = fetch_klines(sym, tf, start_ms, end_ms)
    if tf == "15m":
        pass
    n = save_npz(sym, tf, arr)
    return sym, tf, n, False

def main():
    end_ms = int(time.time() * 1000)
    start_ms = end_ms - DAYS * 86_400_000
    meta_path = os.path.join(OUT, "metadata.json")
    coins = select_top20()
    meta = {
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "source": BASE,
        "days": DAYS,
        "timeframes": TFS,
        "start_ms": start_ms,
        "end_ms": end_ms,
        "coins": coins,
        "files": {},
    }
    with open(meta_path, "w") as f:
        json.dump(meta, f, indent=2)
    print(f"selected {len(coins)} coins: " + ",".join(c["symbol"] for c in coins), flush=True)
    tasks = []
    with ThreadPoolExecutor(max_workers=5) as ex:
        for c in coins:
            for tf in TFS:
                tasks.append(ex.submit(job, c["symbol"], tf, start_ms, end_ms))
        done = 0
        for fut in as_completed(tasks):
            try:
                sym, tf, n, skip = fut.result()
                if not skip:
                    meta["files"][f"{sym}_{tf}.npz"] = n
                done += 1
                if done % 10 == 0:
                    print(f"progress {done}/{len(tasks)}", flush=True)
            except Exception as e:
                print("ERR", fut, e, flush=True)
    # derive 45m from 15m
    for c in coins:
        p15 = os.path.join(OUT, f"{c['symbol']}_15m.npz")
        if os.path.exists(p15):
            z = np.load(p15)
            arr15 = [(int(z['open_time'][i]), float(z['open'][i]), float(z['high'][i]), float(z['low'][i]), float(z['close'][i]), float(z['volume'][i]), int(z['close_time'][i]), float(z['quote_volume'][i]), int(z['trades'][i]), float(z['taker_buy_base'][i]), float(z['taker_buy_quote'][i]), 0.0) for i in range(len(z['open_time']))]
            arr45 = agg_45m(arr15)
            n45 = save_npz(c['symbol'], '45m', arr45)
            meta['files'][f"{c['symbol']}_45m.npz"] = n45
    meta["completed_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    meta["file_count"] = len(meta["files"])
    meta["total_bars"] = int(sum(meta["files"].values()))
    with open(meta_path, "w") as f:
        json.dump(meta, f, indent=2)
    print(f"DONE files={meta['file_count']} bars={meta['total_bars']}", flush=True)

if __name__ == "__main__":
    main()
