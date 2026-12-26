#!/usr/bin/env python3
"""Simulasi lokal dengan aturan eksekusi takeprofit (parity test).

Aturan yang ditiru (terlihat dari order/trade takeprofit ARB/USDT 1H):
- Backtest mulai dingin di awal jendela (indikator tanpa pemanasan dari luar jendela).
- Sinyal dihitung pada candle closed; order market dieksekusi pada open candle berikutnya.
- Ukuran posisi: qty = round(kas * 0.98 / close_signal, 4).
- Komisi 0.15% per sisi (commission 0.0015 Percent), modal awal $100, hanya long.
- Satu posisi per koin; tidak ada leverage.

Jendela dibatasi 5000 bar (batas riwayat paket Freeroll takeprofit).
"""
import json
import os
import re
from datetime import datetime, timezone

import engine as rb

BASE_DIR = rb.BASE_DIR
RESULTS_DIR = os.path.join(BASE_DIR, "results")
STRATEGY_DIR = os.path.join(BASE_DIR, "strategies")

TF_MS = {"15m": 900_000, "30m": 1_800_000, "45m": 2_700_000, "1h": 3_600_000, "4h": 14_400_000, "1d": 86_400_000}


def to_ms(text):
    for fmt in ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(text, fmt).replace(tzinfo=timezone.utc)
            return int(dt.timestamp() * 1000)
        except ValueError:
            pass
    raise ValueError(f"bad time: {text}")


def iso(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def resolve(path_or_name):
    if os.path.isfile(path_or_name):
        return path_or_name
    cand = os.path.join(STRATEGY_DIR, path_or_name)
    if not cand.endswith(".md"):
        cand += ".md"
    if os.path.isfile(cand):
        return cand
    raise SystemExit(f"FAIL: strategy not found: {path_or_name}")


def _slice(d, from_ms, to_ms):
    mask = (d["open_time"] >= from_ms) & (d["open_time"] < to_ms)
    return {k: v[mask] for k, v in d.items()}


def run_window(strategy_path, symbol, tf, from_ms, to_ms, initial_capital=100.0,
               fee=0.0015, qty_frac=0.98, ctx15_offset=0):
    params, _ = rb.parse_strategy_file(strategy_path)
    logic, name = rb.make_logic(strategy_path, params)
    logic.ctx15_offset = ctx15_offset
    orig_load = rb.load_symbol

    def cold_load(sym, t):
        d = orig_load(sym, t)
        if d is None:
            return None
        return _slice(d, from_ms, to_ms)

    rb.load_symbol = cold_load
    try:
        d = cold_load(symbol, tf)
        if d is None or len(d["open_time"]) < 2:
            raise SystemExit(f"FAIL: no cache bars for {symbol} {tf} in window")
        logic.prepare(symbol, d)
    finally:
        rb.load_symbol = orig_load

    o, c = d["open"], d["close"]
    ot = d["open_time"]
    cash = float(initial_capital)
    pos = None
    pending_qty = None
    pending_exit = False
    trades = []

    for i in range(len(ot)):
        if pending_qty is not None:
            qty = round(pending_qty, 4)
            pending_qty = None
            if qty > 0:
                price = float(o[i])
                cost = qty * price
                fee_pay = cost * fee
                cash -= cost + fee_pay
                pos = {"qty": qty, "entry_price": price, "entry_time": ot[i],
                       "entry_cost": cost, "entry_fee": fee_pay}
        if pending_exit and pos is not None:
            pending_exit = False
            price = float(o[i])
            proceeds = pos["qty"] * price
            fee_pay = proceeds * fee
            cash += proceeds - fee_pay
            pnl = proceeds - fee_pay - pos["entry_cost"] - pos["entry_fee"]
            trades.append({
                "entry_time": iso(pos["entry_time"]), "exit_time": iso(ot[i]),
                "entry": pos["entry_price"], "exit": price, "qty": pos["qty"],
                "pnl": pnl, "pnl_pct": pnl / (pos["entry_cost"] + pos["entry_fee"]) * 100.0,
            })
            pos = None

        sig = logic.step(symbol, i, pos is not None, True)
        if sig and sig[0] == "ENTER" and pos is None:
            pending_qty = (cash * qty_frac) / float(c[i])
        elif sig and sig[0] == "EXIT" and pos is not None:
            pending_exit = True

    open_pos = None
    if pos is not None:
        last_price = float(c[-1])
        open_pos = {"entry_time": iso(pos["entry_time"]), "entry": pos["entry_price"],
                    "mark_price": last_price, "qty": pos["qty"]}
        final_equity = cash + pos["qty"] * last_price
    else:
        final_equity = cash

    wins = [t for t in trades if t["pnl"] > 0]
    losses = [t for t in trades if t["pnl"] <= 0]
    gp = sum(t["pnl"] for t in wins)
    gl = -sum(t["pnl"] for t in losses)
    return {
        "strategy": name,
        "symbol": symbol, "timeframe": tf,
        "from": iso(from_ms), "to": iso(to_ms),
        "bars": int(len(ot)),
        "initial_capital": initial_capital,
        "final_equity": round(final_equity, 2),
        "total_pnl": round(final_equity - initial_capital, 2),
        "total_return_pct": round((final_equity - initial_capital) / initial_capital * 100.0, 2),
        "trades": len(trades), "wins": len(wins), "losses": len(losses),
        "win_rate_pct": round(len(wins) / len(trades) * 100.0, 2) if trades else 0.0,
        "profit_factor": round(gp / gl, 2) if gl else 0.0,
        "avg_win": round(gp / len(wins), 2) if wins else 0.0,
        "avg_loss": round(-gl / len(losses), 2) if losses else 0.0,
        "open_position": open_pos,
        "trade_list": trades,
        "params": {"fee_per_side": fee, "qty_cash_frac": qty_frac, "ctx15_offset": ctx15_offset,
                   "fill": "next bar open", "warmup": "cold at window start"},
    }


def split_windows(from_ms, to_ms, tf, chunk_bars=5000):
    step = chunk_bars * TF_MS[tf]
    if to_ms - from_ms <= step:
        return [(from_ms, to_ms)]
    wins = []
    cur = from_ms
    while cur < to_ms:
        nxt = min(cur + step, to_ms)
        wins.append((cur, nxt))
        cur = nxt
    return wins


def run_windows(strategy_path, symbol, tf, windows, initial_capital=100.0, fee=0.0015,
                qty_frac=0.98, ctx15_offset=0, save=True):
    out_windows = []
    for fm, tm in windows:
        r = run_window(strategy_path, symbol, tf, fm, tm, initial_capital, fee, qty_frac, ctx15_offset)
        out_windows.append(r)
    result = {"symbol": symbol, "timeframe": tf, "strategy": out_windows[0]["strategy"],
              "windows": out_windows}
    if save:
        os.makedirs(RESULTS_DIR, exist_ok=True)
        label = re.sub(r"[^A-Za-z0-9_-]+", "_", symbol)
        path = os.path.join(RESULTS_DIR, f"parity_{label}_{tf}_windows.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2)
        result["saved_to"] = path
    return result
