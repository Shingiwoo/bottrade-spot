#!/usr/bin/env python3
"""Tahap 1 parity verifier: ARBUSDT 1H, TakeProfit tiny vs local rules.

Verified TakeProfit execution semantics (from orders + trade log):
- TP window: 5000 last 1H candles ending 2026-12-26T12:00Z -> start 2026-06-01T05:00Z.
- Context for a signal on 1H bar with open_time T:
    15m = candle with open_time T - 15m
    1H  = candle with open_time T - 1h
- Signal uses bar T OHLC/indicators; order fills at OPEN of bar T (same bar),
  qty = round(cash*0.98/close[T], 4).
- TP Var state does not persist across bars: stop/trailing and cooldown are inactive.
  Exit only on broken_ema50_15m == 1.0, filled at open of the same bar.
Local data ends 2026-12-24T16:00Z, so TP trade #57 exit (2026-12-24T18:00Z) is out of range.
"""
import json
import os
import sys
from datetime import datetime, timezone

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)
import engine as rb  # noqa: E402
import parity_year as py  # noqa: E402

SYM = "ARBUSDT"
STRAT = os.path.join(BASE_DIR, "strategies", "MTF-3-Tier-Cascade.md")
TP_FILE = os.path.join(BASE_DIR, "results", "tp_arbusdt_1h_tiny.json")
WIN_START = "2026-06-01T05:00:00Z"
LOCAL_END = "2026-12-24T16:00:00Z"


def iso(ms):
    return datetime.fromtimestamp(int(ms) / 1000, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def to_ms(s):
    return int(datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp() * 1000)


def main():
    meta = json.load(open(os.path.join(BASE_DIR, "cache", "metadata.json")))
    sym_meta = next(c for c in meta["coins"] if c["symbol"] == SYM)
    # use original cache with its own metadata
    rb.CACHE_DIR = os.path.join(BASE_DIR, "cache")
    params, _ = rb.parse_strategy_file(STRAT)
    logic, _ = rb.make_logic(STRAT, params)
    logic.ctx15_rule = "prev_open"
    logic.ctx1h_rule = "prev"
    fm, tm = to_ms(WIN_START), to_ms(LOCAL_END)
    orig_load = rb.load_symbol

    def cold(sym, tf):
        d = orig_load(sym, tf)
        if d is None:
            return None
        m = (d["open_time"] >= fm) & (d["open_time"] < tm)
        return {k: v[m] for k, v in d.items()}

    rb.load_symbol = cold
    try:
        d = cold(SYM, "1h")
        logic.prepare(SYM, d)
    finally:
        rb.load_symbol = orig_load
    ind = logic.data[SYM]
    nxt = py.next_br50_array(ind)
    res = py.simulate_coin(SYM, ind, nxt, params, fee=0.0015, slippage=0.0, with_curve=False)
    local_trades = res["_trades_full"]
    open_entry_time = res["open_position"]["entry_time"] if res.get("open_position") else None

    tp = json.load(open(TP_FILE))["trades"]
    tp_cmp = [t for t in tp if t["open_time"] <= LOCAL_END]
    tp_exit_cmp = [t for t in tp if t["close_time"] <= LOCAL_END]

    le = {(t["entry_time"]) for t in local_trades}
    if open_entry_time:
        le.add(open_entry_time)
    lx = {(t["exit_time"]) for t in local_trades}
    te = {t["open_time"] for t in tp_cmp}
    tx = {t["close_time"] for t in tp_exit_cmp}
    entry_match = sorted(le & te)
    exit_match = sorted(lx & tx)
    first_entry_diff = None
    for a, b in zip(sorted(le), sorted(te)):
        if a != b:
            first_entry_diff = {"local": a, "take_profit": b}
            break
    first_exit_diff = None
    for a, b in zip(sorted(lx), sorted(tx)):
        if a != b:
            first_exit_diff = {"local": a, "take_profit": b}
            break

    # indicator values at first signal bars
    bars = {}
    for ts in ("2026-06-11T18:00:00Z", "2026-06-12T06:00:00Z", "2026-07-03T05:00:00Z"):
        i = int(np.searchsorted(ind["open_time"], to_ms(ts)))
        bars[ts] = {
            "close": round(float(ind["close"][i]), 6),
            "ema21_15m": round(float(ind["ema21_15"][i]), 6),
            "ema50_15m": round(float(ind["ema50_15"][i]), 6),
            "bull_1h": float(ind["bull_1h"][i]),
            "s1_15m": None if not np.isfinite(ind["s1_15"][i]) else round(float(ind["s1_15"][i]), 6),
            "atr": round(float(ind["atr"][i]), 6),
            "broken_ema50_15m": float(ind["broken_ema50"][i]),
        }

    # Literal task rule check: contexts T-15m / T-1h, fill at open T+1h (next open)
    logic2, _ = rb.make_logic(STRAT, params)
    logic2.ctx15_rule = "prev_open"
    logic2.ctx1h_rule = "prev"
    rb.load_symbol = cold
    try:
        d2 = cold(SYM, "1h")
        logic2.prepare(SYM, d2)
    finally:
        rb.load_symbol = orig_load
    ind2 = logic2.data[SYM]
    n = len(ind2["open_time"])
    # next-open simulator with no stop/cool (parity semantics for exits otherwise)
    o, c, ot = ind2["open"], ind2["close"], ind2["open_time"]
    cash = 100.0
    pos = None
    pend = None
    pend_exit = False
    lit_trades = []
    for i in range(n):
        if pend is not None:
            qty, _signal_time, signal_close = pend
            pend = None
            qty = round(qty, 4)
            if qty > 0:
                px = float(o[i])
                cost = qty * px
                fee = cost * 0.0015
                cash -= cost + fee
                pos = {"qty": qty, "entry_price": px, "entry_time": ot[i],
                       "entry_cost": cost, "entry_fee": fee}
        if pend_exit and pos is not None:
            pend_exit = False
            px = float(o[i])
            proceeds = pos["qty"] * px
            fee = proceeds * 0.0015
            cash += proceeds - fee
            pnl = proceeds - fee - pos["entry_cost"] - pos["entry_fee"]
            lit_trades.append({"entry_time": iso(pos["entry_time"]), "exit_time": iso(ot[i]),
                               "pnl": pnl})
            pos = None
        if pos is not None:
            if ind2["broken_ema50"][i] == 1.0:
                pend_exit = True
        else:
            ok, imp = py.entry_ok(ind2, i, params)
            if ok:
                pend = ((cash * 0.98) / float(c[i]), ot[i], float(c[i]))
    lit_entries = {t["entry_time"] for t in lit_trades}
    lit_exits = {t["exit_time"] for t in lit_trades}
    lit_entry_match = len(lit_entries & te)
    lit_exit_match = len(lit_exits & tx)

    out = {
        "window_start_assumed": WIN_START,
        "local_data_end": LOCAL_END,
        "tp_trades_total": len(tp),
        "tp_trades_in_range": len(tp_cmp),
        "local_trades": len(local_trades),
        "entry_match": len(entry_match),
        "entry_total_tp": len(te),
        "entry_match_pct": round(len(entry_match) / len(te) * 100.0, 2),
        "exit_match": len(exit_match),
        "exit_total_tp_in_range": len(tx),
        "exit_match_pct": round(len(exit_match) / len(tx) * 100.0, 2),
        "tp_only_entries": sorted(te - le),
        "local_only_entries": sorted(le - te),
        "tp_only_exits_in_range": sorted(tx - lx),
        "local_only_exits": sorted(lx - tx),
        "first_entry_diff": first_entry_diff,
        "first_exit_diff": first_exit_diff,
        "bar_values": bars,
        "literal_rule_next_open": {
            "entry_match": lit_entry_match, "exit_match": lit_exit_match,
            "trades": len(lit_trades),
            "note": "contexts T-15m/T-1h, fill open of T+1h",
        },
        "local_final_equity": res["final_equity"],
        "tp_final_capital": 302.7651981668247,
    }
    out_path = os.path.join(BASE_DIR, "results", "tahap1_parity.json")
    json.dump(out, open(out_path, "w"), indent=2)
    print(json.dumps({k: v for k, v in out.items() if k != "bar_values"}, indent=2))
    print("bar values:", json.dumps(bars, indent=2))
    print("Saved:", out_path)


if __name__ == "__main__":
    main()
