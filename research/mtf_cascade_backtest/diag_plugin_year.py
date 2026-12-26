#!/usr/bin/env python3
"""DIAGNOSTIC ONLY (no production changes, no fixes applied).

Run the current multi_strategy_paper MTF_3_TIER_CASCADE plugin logic over the
Tahap-2 1-year / 20-coin cache, with the paper runner's wallet rules
(initial 1000, alloc 100, max 10 positions, fee 0.1%/side, entry/exit at close,
stop/trailing/cooldown active, 15m context index as-is in _mtf_common.py).
Compare with the Tahap-2 parity model result (+181.71%).
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

BASE = Path("/mnt/spot/research/backtest")
PAPER = Path("/mnt/spot/research/multi_strategy_paper")
sys.path.insert(0, str(PAPER))
sys.path.insert(0, str(BASE))
from plugins.mtf_3_tier_cascade import MTF3TierCascade  # noqa: E402

CACHE = BASE / "cache_start"
meta = json.load(open(CACHE / "metadata.json"))
symbols = [c["symbol"] for c in meta["coins"]]
ticks = {c["symbol"]: c.get("tickSize") for c in meta["coins"]}


def frame(symbol, tf):
    d = np.load(CACHE / f"{symbol}_{tf}.npz")
    return pd.DataFrame({
        "open_time": d["open_time"].astype("int64") * 1_000_000,   # ns
        "close_time": d["close_time"].astype("int64") * 1_000_000,
        "open": d["open"], "high": d["high"], "low": d["low"],
        "close": d["close"], "volume": d["volume"],
    })


def net_pct(entry, exit, fee=0.001):
    return ((exit / entry) * (1.0 - fee) - 1.0 - fee) * 100.0


def main():
    cfg = {"strategy_id": "MTF_3_TIER_CASCADE", "timeframe": "1h",
           "initial_capital": 1000.0, "alloc_per_trade": 100.0,
           "max_positions": 10, "fee_pct": 0.001}
    plugin = MTF3TierCascade("MTF_3_TIER_CASCADE", cfg)
    wallet = {"initial": 1000.0, "alloc": 100.0, "max_pos": 10, "fee": 0.001,
              "realized": 0.0}
    positions = {}
    sym_state = {}
    trades = []
    bundles = {}
    for sym in symbols:
        frames = {"1h": frame(sym, "1h"), "15m": frame(sym, "15m")}
        bundles[sym] = plugin.prepare_symbol(sym, frames, ticks.get(sym))
    # Use the first 1h frame's timestamps as global clock (all coins share 8760 bars).
    base_b = bundles[symbols[0]]
    n = len(base_b["exec"]["open_time_ms"])
    for i in range(1, n):
        for sym in symbols:
            b = bundles[sym]
            if i >= len(b["exec"]["open_time_ms"]):
                continue
            b["next_bar_index"] = i
            pos = positions.get(sym)
            if pos is not None:
                pos["last_price"] = float(b["exec"]["close"][i])
                sig = plugin.evaluate_exit(sym, pos, b, sym_state)
                if sig is not None:
                    entry = float(pos["entry_price"])
                    exit_px = float(sig.exit_price)
                    npct = net_pct(entry, exit_px, wallet["fee"])
                    pnl = wallet["alloc"] * npct / 100.0
                    wallet["realized"] += pnl
                    trades.append({"symbol": sym, "entry_bar": int(pos["entry_bar"]),
                                   "exit_bar": i, "entry": entry, "exit": exit_px,
                                   "reason": sig.reason, "pnl": pnl, "ret_pct": npct,
                                   "entry_at": str(pos["entry_at"]), "exit_at": str(i)})
                    positions.pop(sym, None)
            else:
                sig = plugin.evaluate_entry(sym, b, sym_state)
                if sig is not None:
                    cash = wallet["initial"] - wallet["alloc"] * len(positions) + wallet["realized"]
                    if len(positions) < wallet["max_pos"] and cash + 1e-9 >= wallet["alloc"]:
                        ep = float(sig.entry_price)
                        positions[sym] = {
                            "symbol": sym, "entry_price": ep,
                            "stop_price": float(sig.stop_price),
                            "init_risk": max(ep - float(sig.stop_price), 1e-12),
                            "highest_price": float(b["exec"]["high"][i]),
                            "entry_bar": i,
                            "entry_at": i,
                        }
    # close open positions at last close (mark to market, no fee)
    for sym, pos in positions.items():
        b = bundles[sym]
        last = float(b["exec"]["close"][-1])
        pnl = wallet["alloc"] * (last / float(pos["entry_price"]) - 1.0)
        wallet["realized"] += pnl
        trades.append({"symbol": sym, "entry_bar": int(pos["entry_bar"]),
                       "exit_bar": n - 1, "entry": float(pos["entry_price"]),
                       "exit": last, "reason": "OPEN_MTM", "pnl": pnl,
                       "ret_pct": (last / float(pos["entry_price"]) - 1.0) * 100.0})
    wins = sum(1 for t in trades if t["pnl"] > 0)
    gp = sum(t["pnl"] for t in trades if t["pnl"] > 0)
    gl = -sum(t["pnl"] for t in trades if t["pnl"] <= 0)
    from collections import Counter
    print("symbols", len(symbols), "bars", n)
    print("trades", len(trades), "wins", wins, "wr%", round(wins / len(trades) * 100, 2))
    print("PF", round(gp / gl, 3) if gl > 0 else None)
    print("net pnl", round(wallet["realized"], 2), "return%", round(wallet["realized"] / 1000 * 100, 2))
    print("exit reasons", Counter(t["reason"] for t in trades))
    print("open at end", list(positions.keys()))
    print("first entry bar", min(t["entry_bar"] for t in trades) if trades else None,
          "last exit bar", max(t["exit_bar"] for t in trades) if trades else None)


if __name__ == "__main__":
    main()
