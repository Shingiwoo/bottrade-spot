#!/usr/bin/env python3
"""Probe parity: local simulation with explicit context alignment vs TakeProfit trades."""
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as rb

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STRAT = os.path.join(BASE_DIR, "strategies", "MTF-3-Tier-Cascade.md")
SYM = "ARBUSDT"
TF = "1h"
TP_FILE = os.path.join(BASE_DIR, "results", "tp_arbusdt_1h_tiny.json")


def to_ms(s):
    return int(datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp() * 1000)


def iso(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def slice_data(d, from_ms, to_ms):
    mask = (d["open_time"] >= from_ms) & (d["open_time"] < to_ms)
    return {k: v[mask] for k, v in d.items()}


def run(from_s, to_s, ctx15_rule="prev_open", ctx1h_rule="prev", fee=0.0015, init=100.0,
        slippage=0.0, start_offset_min=0, fill_mode="next_open", high_zero=False,
        exit_delay=False, epx_mode="close", risk_mode="close"):
    params, _ = rb.parse_strategy_file(STRAT)
    logic, _ = rb.make_logic(STRAT, params)
    logic.ctx15_rule = ctx15_rule
    logic.ctx1h_rule = ctx1h_rule
    fm, tm = to_ms(from_s), to_ms(to_s)
    orig_load = rb.load_symbol

    def patched(sym, tf):
        d = orig_load(sym, tf)
        if d is None:
            return None
        return slice_data(d, fm, tm)

    rb.load_symbol = patched
    try:
        d = rb.load_symbol(SYM, TF)
        if d is None or len(d["open_time"]) < 2:
            raise SystemExit("no data")
        logic.prepare(SYM, d)
    finally:
        rb.load_symbol = orig_load
    o, h, l, c = d["open"], d["high"], d["low"], d["close"]
    ot = d["open_time"]
    cash = init
    pos = None
    pending_qty = None
    pending_exit = False
    trades = []
    for i in range(len(ot)):
        if pending_qty is not None:
            qty = round(pending_qty, 4)
            pending_qty = None
            if qty > 0:
                price = float(o[i]) * (1.0 + slippage)
                cost = qty * price
                fee_pay = cost * fee
                cash -= cost + fee_pay
                pos = {"qty": qty, "entry_price": price, "entry_time": ot[i],
                       "entry_cost": cost, "entry_fee": fee_pay}
        if pending_exit and pos is not None:
            pending_exit = False
            price = float(o[i]) * (1.0 - slippage)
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

        sig = logic.step(SYM, i, pos is not None, True)
        if sig and sig[0] == "ENTER" and pos is None:
            st = logic.state[SYM]
            if high_zero:
                st["highest"] = 0.0
            if fill_mode == "same_open":
                fill_px = float(o[i])
                if epx_mode == "open":
                    st["stop_px"] = st["stop_px"]
                    st["entry_px"] = fill_px
                    if risk_mode == "epx":
                        st["init_risk"] = max(fill_px - st["stop_px"], 1e-12)
                elif risk_mode == "epx":
                    st["init_risk"] = max(st["entry_px"] - st["stop_px"], 1e-12)
                qty = round((cash * 0.98) / float(c[i]), 4)
                if qty > 0:
                    price = fill_px * (1.0 + slippage)
                    cost = qty * price
                    fee_pay = cost * fee
                    cash -= cost + fee_pay
                    pos = {"qty": qty, "entry_price": price, "entry_time": ot[i],
                           "entry_cost": cost, "entry_fee": fee_pay}
            else:
                pending_qty = (cash * 0.98) / float(c[i])
        elif sig and sig[0] == "EXIT" and pos is not None:
            if fill_mode == "same_open" and not exit_delay:
                price = float(o[i]) * (1.0 - slippage)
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
            else:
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
        "bars": int(len(ot)),
        "first_bar": iso(int(ot[0])),
        "last_bar": iso(int(ot[-1])),
        "final_equity": round(final_equity, 2),
        "total_return_pct": round((final_equity - init) / init * 100.0, 2),
        "trades": len(trades), "wins": len(wins), "losses": len(losses),
        "win_rate_pct": round(len(wins) / len(trades) * 100.0, 2) if trades else 0.0,
        "profit_factor": round(gp / gl, 2) if gl else 0.0,
        "open_position": open_pos,
        "trade_list": trades,
        "ctx15_rule": ctx15_rule,
    }


def load_tp():
    tp = json.load(open(TP_FILE))
    return tp["trades"]


def compare(tp_trades, local_trades, local_end="2026-12-24T16:00:00Z"):
    tp = [t for t in tp_trades if t["open_time"] <= local_end]
    loc = [t for t in local_trades if t["entry_time"] <= local_end]
    tp_entry = {t["open_time"] for t in tp}
    tp_exit = {t["close_time"] for t in tp}
    loc_entry = {t["entry_time"] for t in loc}
    loc_exit = {t["exit_time"] for t in loc}
    both_entry = tp_entry & loc_entry
    both_exit = tp_exit & loc_exit
    return {
        "tp_trades": len(tp), "local_trades": len(loc),
        "entry_match": len(both_entry),
        "exit_match": len(both_exit),
        "entry_pct": round(len(both_entry) / max(1, len(tp)) * 100.0, 1),
        "exit_pct": round(len(both_exit) / max(1, len(tp)) * 100.0, 1),
        "tp_only_entry": sorted(tp_entry - loc_entry)[:10],
        "loc_only_entry": sorted(loc_entry - tp_entry)[:10],
    }


if __name__ == "__main__":
    tp = load_tp()
    from_s = sys.argv[1] if len(sys.argv) > 1 else "2026-06-01T05:00:00Z"
    rule = sys.argv[2] if len(sys.argv) > 2 else "prev_open"
    rule1 = sys.argv[3] if len(sys.argv) > 3 else "prev"
    to_s = sys.argv[4] if len(sys.argv) > 4 else "2026-12-24T16:00:00Z"
    fmode = sys.argv[5] if len(sys.argv) > 5 else "next_open"
    flags = sys.argv[6].split(",") if len(sys.argv) > 6 else []
    hz = "highzero" in flags
    ed = "exitdelay" in flags
    epx = "open" if "epxopen" in flags else "close"
    riskm = "epx" if "riskepx" in flags else "close"
    r = run(from_s, to_s, ctx15_rule=rule, ctx1h_rule=rule1, fill_mode=fmode, high_zero=hz,
            exit_delay=ed, epx_mode=epx, risk_mode=riskm)
    print(f"local from={r['first_bar']} bars={r['bars']} trades={r['trades']} WR={r['win_rate_pct']}% "
          f"final=${r['final_equity']} ret={r['total_return_pct']}% PF={r['profit_factor']} open={bool(r['open_position'])}")
    print(json.dumps(compare(tp, r["trade_list"]), indent=2))
    print("first 15 local trades:")
    for t in r["trade_list"][:15]:
        print(" ", t["entry_time"], "->", t["exit_time"], f"{t['pnl_pct']:.2f}%")
