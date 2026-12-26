#!/usr/bin/env python3
"""Build a start-of-period volume universe (Binance Spot USDT) and download 1y 1h/15m data.

- Ranks coins by quote volume in the FIRST 7 days of the period (2025-12-24..2025-12-31),
  using daily klines [7] quote asset volume.
- Keeps only coins that have full coverage over the 1-year period
  (2025-12-24T16:00Z .. 2026-12-24T16:00Z) and are still listed/trading.
- Downloads 1h and 15m closed klines for the top N (default 20) into ./cache_start/.
Non-production research tool. Work only inside /mnt/spot/research/backtest.
"""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import numpy as np
import requests

BASE = "https://api.binance.com"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache_start")
os.makedirs(OUT, exist_ok=True)

START_MS = 1766592000000  # 2025-12-24T16:00:00Z
END_MS = 1798128000000    # 2026-12-24T16:00:00Z
RANK_DAYS = 7
TOP_N = 20

STABLES = {"USDC", "FDUSD", "TUSD", "USDP", "DAI", "BUSD", "EUR", "AEUR", "USD1", "EURI",
           "PAX", "USDS", "XUSD", "BFUSD", "RLUSD", "U", "USDE", "USDTB", "SUSD", "GUSD"}
TOKENIZED_STOCKS = {"SOXLB", "NVDAB", "ANTB", "SNDKB", "AAPLB", "TSLAB", "MSTRB", "COINB", "HOODB"}

sess = requests.Session()


def get_json(url, params=None, tries=6, timeout=25):
    for i in range(tries):
        try:
            r = sess.get(url, params=params, timeout=timeout)
            if r.status_code == 200:
                return r.json()
            if r.status_code in (418, 429, 500, 502, 503, 504):
                time.sleep(min(30, 1.5 ** (i + 1)))
                continue
            r.raise_for_status()
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(min(20, 1.5 ** (i + 1)))
    raise RuntimeError("request failed")


def tf_ms(tf):
    return {"15m": 900_000, "1h": 3_600_000}[tf]


def has_full_coverage(symbol):
    """Return (ok, start_vol7d, listed_ms, last_ms, err)."""
    try:
        kl = get_json(f"{BASE}/api/v3/klines", {
            "symbol": symbol, "interval": "1d",
            "startTime": START_MS - 2 * 86_400_000,
            "endTime": END_MS + 2 * 86_400_000, "limit": 500,
        })
    except Exception as e:
        return False, 0.0, None, None, str(e)[:80]
    if not kl:
        return False, 0.0, None, None, "no daily klines"
    first = int(kl[0][0])
    last = int(kl[-1][0])
    # must cover the full year (allow first bar at 2025-12-24 00:00 and last >= 2026-12-23)
    if first > 1766534400000:  # 2025-12-24T00:00Z
        return False, 0.0, first, last, "listed late"
    if last < 1797984000000:   # 2026-12-23T00:00Z
        return False, 0.0, first, last, "ends early"
    vol = 0.0
    rank_end = START_MS + RANK_DAYS * 86_400_000
    for r in kl:
        ot = int(r[0])
        if START_MS <= ot < rank_end:
            vol += float(r[7])  # quote asset volume
    if vol <= 0:
        return False, 0.0, first, last, "no start volume"
    return True, vol, first, last, ""


def fetch_klines(symbol, tf, start_ms, end_ms):
    rows = []
    cur = start_ms
    step = tf_ms(tf)
    while cur < end_ms:
        data = get_json(f"{BASE}/api/v3/klines", {
            "symbol": symbol, "interval": tf, "startTime": cur,
            "endTime": end_ms - 1, "limit": 1000,
        })
        if not data:
            break
        rows.extend(data)
        last = int(data[-1][0])
        nxt = last + step
        if nxt <= cur:
            break
        cur = nxt
        if len(data) < 1000:
            break
        time.sleep(0.02)
    now_ms = int(time.time() * 1000)
    dedup = {}
    for r in rows:
        dedup[int(r[0])] = r
    arr = []
    for ot in sorted(dedup):
        r = dedup[ot]
        if int(r[6]) >= now_ms:
            continue
        arr.append((int(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[5]),
                    int(r[6]), float(r[7]), int(r[8]), float(r[9]), float(r[10]), float(r[11])))
    return arr


def save_npz(symbol, tf, arr):
    path = os.path.join(OUT, f"{symbol}_{tf}.npz")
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


def main():
    n_top = int(sys.argv[1]) if len(sys.argv) > 1 else TOP_N
    info = get_json(f"{BASE}/api/v3/exchangeInfo")
    spot = {s["symbol"]: s for s in info["symbols"]
            if s["quoteAsset"] == "USDT" and s["status"] == "TRADING" and s["isSpotTradingAllowed"]}
    cands = []
    for sym, s in spot.items():
        base = s["baseAsset"]
        if base in STABLES or base in TOKENIZED_STOCKS:
            continue
        if base in {"BTC", "ETH"}:
            continue
        if base.endswith(("UP", "DOWN", "BULL", "BEAR")) and base not in {"SUPER", "JUP", "SUN", "PUMP", "PUMPBTC"}:
            continue
        cands.append((sym, base, s))
    print(f"candidates: {len(cands)}", flush=True)

    rows = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(has_full_coverage, sym): (sym, base) for sym, base, _ in cands}
        done = 0
        for fut in as_completed(futs):
            sym, base = futs[fut]
            ok, vol, first, last, err = fut.result()
            done += 1
            if ok:
                rows.append({"symbol": sym, "base": base, "start_quote_volume_7d": vol})
            if done % 50 == 0:
                print(f"scan {done}/{len(futs)} kept={len(rows)}", flush=True)
    rows.sort(key=lambda r: r["start_quote_volume_7d"], reverse=True)
    print("top candidates by start volume:", flush=True)
    for i, r in enumerate(rows[:40], 1):
        print(f"  {i:2d}. {r['symbol']:12s} {r['start_quote_volume_7d']/1e6:12.1f}M", flush=True)
    picked = rows[:n_top]
    meta = {
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "source": BASE,
        "period_start_ms": START_MS,
        "period_end_ms": END_MS,
        "rank_days": RANK_DAYS,
        "rank_basis": "sum quote_volume of first 7 daily candles (2025-12-24T16:00Z..2025-12-31T16:00Z)",
        "filters": "USDT spot TRADING; exclude stables, tokenized stocks, BTC/ETH, leveraged tokens",
        "coins": [],
        "files": {},
    }
    spot_map = {sym: s for sym, base, s in cands}
    for r in picked:
        s = spot_map[r["symbol"]]
        tick = step = None
        for f in s.get("filters", []):
            if f.get("filterType") == "PRICE_FILTER":
                tick = f.get("tickSize")
            if f.get("filterType") == "LOT_SIZE":
                step = f.get("stepSize")
        r["tickSize"] = float(tick) if tick else None
        r["stepSize"] = float(step) if step else None
        meta["coins"].append(r)
    print("selected:", ",".join(c["symbol"] for c in meta["coins"]), flush=True)

    def job(sym, tf):
        arr = fetch_klines(sym, tf, START_MS, END_MS)
        n = save_npz(sym, tf, arr)
        return sym, tf, n
    done = 0
    with ThreadPoolExecutor(max_workers=5) as ex:
        futs = {ex.submit(job, c["symbol"], tf): (c["symbol"], tf)
                for c in meta["coins"] for tf in ("1h", "15m")}
        for fut in as_completed(futs):
            sym, tf = futs[fut]
            try:
                s, t, n = fut.result()
                meta["files"][f"{s}_{t}.npz"] = n
            except Exception as e:
                print("ERR", sym, tf, e, flush=True)
            done += 1
            if done % 10 == 0:
                print(f"download {done}/{len(futs)}", flush=True)
    meta["completed_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    with open(os.path.join(OUT, "metadata.json"), "w") as f:
        json.dump(meta, f, indent=2)
    print("DONE files:", len(meta["files"]), flush=True)
    for c in meta["coins"]:
        a = meta["files"].get(f"{c['symbol']}_1h.npz", 0)
        b = meta["files"].get(f"{c['symbol']}_15m.npz", 0)
        print(f"  {c['symbol']:12s} 1h={a} 15m={b}", flush=True)


if __name__ == "__main__":
    main()
