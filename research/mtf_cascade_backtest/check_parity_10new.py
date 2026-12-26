#!/usr/bin/env python3
"""Verify the fixed paper MTF plugin matches TakeProfit parity and check results
on the 10 newest paper-feed symbols.

Parity model (verified vs TakeProfit ARB 1H tiny):
- contexts: 15m = open T-15m, 1H = open T-1h
- fill at open of bar T (entry and exit)
- no stop/trailing/cooldown; exit only on broken_ema50_15m == 1
- per-coin wallet $100, all-in 98% cash, qty = round(cash*0.98/close[T], 4)
- fee 0.15%/side + slippage 0.05%/side
"""
from __future__ import annotations

import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

BASE = Path("/mnt/spot/research/backtest")
PAPER = Path("/mnt/spot/research/multi_strategy_paper")
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(PAPER))

from plugins.mtf_3_tier_cascade import MTF3TierCascade  # noqa: E402

SYMBOLS = [
    "ALLOUSDT", "BREVUSDT", "CKBUSDT", "BEAMXUSDT", "IDUSDT",
    "AIGENSYNUSDT", "MOVEUSDT", "2ZUSDT", "ZKCUSDT", "XVGUSDT",
]
CACHE_NEW = BASE / "cache_new10"
FEE = 0.0015
SLIP = 0.0005
START_MS = 1766592000000  # 2025-12-24T16:00:00Z
BINANCE = "https://api.binance.com"


def _get_json(url: str, params: dict, tries: int = 5):
    for i in range(tries):
        try:
            full = url + "?" + urllib.parse.urlencode(params)
            with urllib.request.urlopen(full, timeout=25) as resp:
                return json.load(resp)
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(1.5 ** i)
    raise RuntimeError("request failed")


def fetch_klines(symbol: str, tf: str, start_ms: int, end_ms: int):
    step_ms = {"1h": 3_600_000, "15m": 900_000}[tf]
    rows = {}
    cur = start_ms
    while cur < end_ms:
        data = _get_json(f"{BINANCE}/api/v3/klines", {
            "symbol": symbol, "interval": tf, "startTime": cur,
            "endTime": end_ms, "limit": 1000,
        })
        if not data:
            break
        for r in data:
            rows[int(r[0])] = r
        last = int(data[-1][0])
        nxt = last + step_ms
        if nxt <= cur:
            break
        cur = nxt
        if len(data) < 1000:
            break
    now_ms = int(time.time() * 1000)
    arr = []
    for ot in sorted(rows):
        r = rows[ot]
        if int(r[6]) >= now_ms:
            continue
        arr.append((ot, float(r[1]), float(r[2]), float(r[3]), float(r[4]),
                    float(r[5]), int(r[6])))
    return arr


def save_npz(symbol: str, tf: str, arr):
    path = CACHE_NEW / f"{symbol}_{tf}.npz"
    np.savez_compressed(
        path,
        open_time=np.array([x[0] for x in arr], dtype=np.int64),
        open=np.array([x[1] for x in arr], dtype=np.float64),
        high=np.array([x[2] for x in arr], dtype=np.float64),
        low=np.array([x[3] for x in arr], dtype=np.float64),
        close=np.array([x[4] for x in arr], dtype=np.float64),
        volume=np.array([x[5] for x in arr], dtype=np.float64),
        close_time=np.array([x[6] for x in arr], dtype=np.int64),
    )
    return len(arr)


def _download_job(sym: str, tf: str, start_ms: int, end_ms: int):
    arr = fetch_klines(sym, tf, start_ms, end_ms)
    n = save_npz(sym, tf, arr)
    print(f"  {sym} {tf}: {n} bars", flush=True)
    return n


def download_new10():
    CACHE_NEW.mkdir(parents=True, exist_ok=True)
    end_ms = int(time.time() * 1000)
    tasks = []
    with ThreadPoolExecutor(max_workers=5) as ex:
        for sym in SYMBOLS:
            for tf in ("1h", "15m"):
                out = CACHE_NEW / f"{sym}_{tf}.npz"
                if out.is_file():
                    continue
                tasks.append(ex.submit(_download_job, sym, tf, START_MS, end_ms))
        if tasks:
            for fut in as_completed(tasks):
                fut.result()
    meta_path = CACHE_NEW / "metadata.json"
    if not meta_path.is_file():
        paper_meta = json.load(open(PAPER / "states" / "market_meta.json"))
        ticks = paper_meta["tick_sizes"]
        meta = {
            "created_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "period_start_ms": START_MS,
            "source": BINANCE,
            "coins": [{"symbol": s, "tickSize": ticks.get(s)} for s in SYMBOLS],
        }
        meta_path.write_text(json.dumps(meta, indent=2))


def frame_from_npz(path: Path) -> pd.DataFrame:
    d = np.load(path)
    return pd.DataFrame({
        "open_time": d["open_time"].astype("int64") * 1_000_000,
        "close_time": d["close_time"].astype("int64") * 1_000_000,
        "open": d["open"], "high": d["high"], "low": d["low"],
        "close": d["close"], "volume": d["volume"],
    })


def simulate_plugin(plugin, symbol, bundle, *, init=100.0, fee=FEE, slip=SLIP):
    ex = bundle["exec"]
    n = len(ex["open_time_ms"])
    cash = float(init)
    pos = None
    trades = []
    sym_state = {}
    for i in range(n):
        bundle["next_bar_index"] = i
        if pos is not None:
            sig = plugin.evaluate_exit(symbol, pos, bundle, sym_state)
            if sig is not None:
                px = float(sig.exit_price) * (1.0 - slip)
                proceeds = pos["qty"] * px
                fee_pay = proceeds * fee
                cash += proceeds - fee_pay
                pnl = proceeds - fee_pay - pos["entry_cost"] - pos["entry_fee"]
                trades.append({
                    "entry_time": pos["entry_time"], "exit_time": int(ex["open_time_ms"][i]),
                    "entry": pos["entry_price"], "exit": px, "qty": pos["qty"],
                    "pnl": pnl, "reason": sig.reason,
                })
                pos = None
        else:
            sig = plugin.evaluate_entry(symbol, bundle, sym_state)
            if sig is not None:
                qty = round((cash * 0.98) / float(ex["close"][i]), 4)
                if qty > 0:
                    px = float(sig.entry_price) * (1.0 + slip)
                    cost = qty * px
                    fee_pay = cost * fee
                    cash -= cost + fee_pay
                    pos = {
                        "qty": qty, "entry_price": px, "entry_time": int(ex["open_time_ms"][i]),
                        "entry_cost": cost, "entry_fee": fee_pay,
                        "stop_price": float(sig.stop_price), "init_risk": 1.0,
                        "highest_price": px,
                    }
    open_pos = None
    if pos is not None:
        last = float(ex["close"][-1])
        open_pos = {"entry_time": pos["entry_time"], "qty": pos["qty"], "mark": last}
        final_equity = cash + pos["qty"] * last
    else:
        final_equity = cash
    wins = [t for t in trades if t["pnl"] > 0]
    losses = [t for t in trades if t["pnl"] <= 0]
    gp = sum(t["pnl"] for t in wins)
    gl = -sum(t["pnl"] for t in losses)
    return {
        "symbol": symbol, "trades": len(trades), "wins": len(wins), "losses": len(losses),
        "win_rate_pct": round(len(wins) / len(trades) * 100.0, 2) if trades else 0.0,
        "profit_factor": round(gp / gl, 3) if gl > 0 else (999.0 if gp > 0 else 0.0),
        "final_equity": round(final_equity, 2),
        "return_pct": round((final_equity - init) / init * 100.0, 2),
        "trades_list": trades, "open_position": open_pos,
    }


def iso(ms):
    return datetime.fromtimestamp(int(ms) / 1000, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def verify_arb_parity():
    cache = BASE / "cache"
    tp = json.load(open(BASE / "results" / "tp_arbusdt_1h_tiny.json"))["trades"]
    start_ms = int(datetime(2026, 6, 1, 5, tzinfo=timezone.utc).timestamp() * 1000)
    end_ms = int(datetime(2026, 12, 24, 16, tzinfo=timezone.utc).timestamp() * 1000)
    frames = {}
    for tf in ("1h", "15m"):
        d = np.load(cache / f"ARBUSDT_{tf}.npz")
        mask = (d["open_time"] >= start_ms) & (d["open_time"] < end_ms)
        frames[tf] = pd.DataFrame({
            "open_time": d["open_time"][mask].astype("int64") * 1_000_000,
            "close_time": d["close_time"][mask].astype("int64") * 1_000_000,
            "open": d["open"][mask], "high": d["high"][mask], "low": d["low"][mask],
            "close": d["close"][mask], "volume": d["volume"][mask],
        })
    cfg = {"strategy_id": "MTF_3_TIER_CASCADE", "timeframe": "1h", "fee_pct": FEE,
           "slippage_pct": SLIP, "params": {}}
    plugin = MTF3TierCascade("MTF_3_TIER_CASCADE", cfg)
    bundle = plugin.prepare_symbol("ARBUSDT", frames, 0.0001)
    res = simulate_plugin(plugin, "ARBUSDT", bundle)
    local = res["trades_list"]
    le = {iso(t["entry_time"]) for t in local}
    lx = {iso(t["exit_time"]) for t in local}
    if res["open_position"]:
        le.add(iso(res["open_position"]["entry_time"]))
    tp_cmp = [t for t in tp if t["open_time"] <= "2026-12-24T16:00:00Z"]
    te = {t["open_time"] for t in tp_cmp}
    tx = {t["close_time"] for t in tp_cmp if t["close_time"] <= "2026-12-24T16:00:00Z"}
    return {
        "tp_entries": len(te), "plugin_entry_match": len(le & te),
        "tp_exits": len(tx), "plugin_exit_match": len(lx & tx),
        "plugin_trades": len(local), "plugin_final_equity": res["final_equity"],
    }


def main():
    download_new10()
    print("ARB parity verify:", json.dumps(verify_arb_parity()), flush=True)
    meta = json.load(open(CACHE_NEW / "metadata.json"))
    ticks = {c["symbol"]: c.get("tickSize") for c in meta["coins"]}
    cfg = {"strategy_id": "MTF_3_TIER_CASCADE", "timeframe": "1h",
           "initial_capital": 100.0, "alloc_per_trade": 100.0,
           "max_positions": 1, "fee_pct": FEE, "slippage_pct": SLIP, "params": {}}
    plugin = MTF3TierCascade("MTF_3_TIER_CASCADE", cfg)
    results = []
    for sym in SYMBOLS:
        f1 = CACHE_NEW / f"{sym}_1h.npz"
        f15 = CACHE_NEW / f"{sym}_15m.npz"
        if not f1.is_file() or not f15.is_file():
            print("SKIP", sym, flush=True)
            continue
        frames = {"1h": frame_from_npz(f1), "15m": frame_from_npz(f15)}
        if len(frames["1h"]) < 60:
            print("SKIP", sym, "short", len(frames["1h"]), flush=True)
            continue
        bundle = plugin.prepare_symbol(sym, frames, ticks.get(sym))
        r = simulate_plugin(plugin, sym, bundle)
        results.append(r)

    total_init = 100.0 * len(results)
    total_final = sum(r["final_equity"] for r in results)
    if not results:
        raise SystemExit("no coin data")
    all_trades = [t for r in results for t in r["trades_list"]]
    wins = [t for t in all_trades if t["pnl"] > 0]
    losses = [t for t in all_trades if t["pnl"] <= 0]
    gp = sum(t["pnl"] for t in wins)
    gl = -sum(t["pnl"] for t in losses)
    summary = {
        "symbols": [r["symbol"] for r in results],
        "n_coins": len(results),
        "initial_capital": total_init,
        "final_equity": round(total_final, 2),
        "total_return_pct": round((total_final - total_init) / total_init * 100.0, 2),
        "trades": len(all_trades),
        "win_rate_pct": round(len(wins) / len(all_trades) * 100.0, 2) if all_trades else 0.0,
        "profit_factor": round(gp / gl, 3) if gl > 0 else (999.0 if gp > 0 else 0.0),
        "per_coin": [{k: v for k, v in r.items() if k not in ("trades_list",)} for r in results],
    }
    out = BASE / "results" / "check_parity_10new.json"
    out.write_text(json.dumps(summary, indent=2))
    print(json.dumps({k: v for k, v in summary.items() if k != "per_coin"}, indent=2))
    print("per coin:")
    for r in summary["per_coin"]:
        print(f"  {r['symbol']:14s} trades={r['trades']:4d} wr={r['win_rate_pct']:6.2f}% "
              f"pf={r['profit_factor']:7.3f} ret={r['return_pct']:+9.2f}% "
              f"eq={r['final_equity']:.2f} open={bool(r['open_position'])}")
    print("saved:", out)


if __name__ == "__main__":
    main()
