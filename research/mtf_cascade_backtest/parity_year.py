#!/usr/bin/env python3
"""Tahap 2/3: 1-year multi-coin backtest using the Tahap-1 parity model.

Parity model (verified against TakeProfit, ARBUSDT 1H, history_depth=tiny):
- 15m context: open_time = T - 15m  (Tahap 2)  OR  T + 45m (Tahap 3, freshest closed)
- 1H context : open_time = T - 1h
- Signal and execution use bar T OHLC/indicators; order fills at open of bar T.
- TakeProfit's Var state does not persist across bars, so stop/trailing and cooldown
  are inactive; exits happen only when broken_ema50_15m == 1 (same-bar open fill).
- One position per coin, all-in 98% of cash: qty = round(cash*0.98/close[T], 4).
- Fee 0.15% per side + slippage 0.05% per side.
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)
import engine as rb  # noqa: E402

TF15_MS = 900_000
TF1H_MS = 3_600_000


def iso(ms):
    return datetime.fromtimestamp(int(ms) / 1000, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def to_ms(s):
    return int(datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp() * 1000)


def load_universe(cache_dir):
    global rb
    rb.CACHE_DIR = cache_dir
    meta = json.load(open(os.path.join(cache_dir, "metadata.json")))
    symbols = [c["symbol"] for c in meta["coins"]]
    return meta, symbols


def prepare_coin(symbol, strategy_path, params, ctx15_rule, ctx1h_rule):
    logic, _ = rb.make_logic(strategy_path, params)
    logic.ctx15_rule = ctx15_rule
    logic.ctx1h_rule = ctx1h_rule
    d = rb.load_symbol(symbol, "1h")
    if d is None or len(d["open_time"]) < 60:
        return None
    logic.prepare(symbol, d)
    return logic.data[symbol]


def next_br50_array(ind):
    n = len(ind["open_time"])
    nxt = np.full(n, -1, dtype=np.int64)
    nxt_br = -1
    # nxt[i] = smallest j > i with broken_ema50[j] == 1
    for i in range(n - 1, -1, -1):
        nxt[i] = nxt_br
        if ind["broken_ema50"][i] == 1.0:
            nxt_br = i
    return nxt


def entry_ok(ind, i, params):
    if i < 2:
        return False, None
    atr, ema9, ema21, ema50 = ind["atr"], ind["ema9"], ind["ema21"], ind["ema50"]
    rsi, vol_sma, dc = ind["rsi"], ind["vol_sma"], ind["dc_high20"]
    need = (atr[i], ema9[i], ema21[i], ema21[i - 1], ema50[i], rsi[i],
            vol_sma[i], dc[i - 1], dc[i - 2])
    if not all(np.isfinite(x) for x in need):
        return False, None
    o, h, l, c, v = ind["open"], ind["high"], ind["low"], ind["close"], ind["volume"]
    bull_1h = float(ind["bull_1h"][i])
    bull15 = float(ind["bull_15m"][i])
    early15 = float(ind["early_15m"][i])
    s1_15 = float(ind["s1_15"][i])

    htf_aligned = (bull_1h == 1.0) and (bull15 == 1.0)
    touched_ema = (l[i] <= ema21[i]) or (l[i - 1] <= ema21[i - 1])
    bull_reclaim = (c[i] > ema9[i]) and (c[i] > ema21[i]) and (c[i] > o[i])
    ltf_trend = (ema21[i] > ema50[i]) and (rsi[i] >= 45.0) and (rsi[i] <= 66.0)
    pullback = htf_aligned and ltf_trend and touched_ema and bull_reclaim

    c_range = h[i] - l[i]
    c_body = c[i] - o[i]
    strong = (c_range > 0.0) and (c_body > 0.0) and (rb.safe_div(c_body, c_range, 0.0) >= 0.55)
    vol_spike = v[i] >= (vol_sma[i] * params.get("vol_pump_mult", 2.0))
    breakout_20 = (c[i] > dc[i - 1]) and (c[i - 1] <= dc[i - 2])
    impulse = (bull_1h >= 0.5) and (early15 == 1.0) and breakout_20 and vol_spike and strong
    if not (pullback or impulse):
        return False, None

    entry = float(c[i])
    atr_stop = entry - params.get("atr_sl_mult", 1.6) * float(atr[i])
    raw_sl = atr_stop
    if np.isfinite(s1_15) and s1_15 < entry and not impulse:
        raw_sl = max(atr_stop, s1_15 - 0.2 * float(atr[i]))
    stop = max(raw_sl, entry * (1.0 - params.get("max_sl_pct", 1.8) / 100.0))
    risk_dist = entry - stop
    sl_pct = rb.safe_div(risk_dist, entry, 0.0) * 100.0
    if not (sl_pct >= params.get("min_sl_pct", 0.4) and risk_dist > 0.0):
        return False, None
    return True, impulse


def simulate_coin(symbol, ind, nxt_br, params, fee=0.0015, slippage=0.0005,
                  init=100.0, skip_keys=None, with_curve=False, keys_guard=None):
    o, c, ot = ind["open"], ind["close"], ind["open_time"]
    n = len(ot)
    cash = float(init)
    pos = None
    trades = []
    curve = np.zeros(n, dtype=float) if with_curve else None
    for i in range(n):
        if pos is not None:
            if ind["broken_ema50"][i] == 1.0:
                px = float(o[i]) * (1.0 - slippage)
                proceeds = pos["qty"] * px
                fee_pay = proceeds * fee
                cash += proceeds - fee_pay
                pnl = proceeds - fee_pay - pos["entry_cost"] - pos["entry_fee"]
                trades.append({
                    "symbol": symbol, "entry_time": iso(pos["entry_time"]),
                    "exit_time": iso(ot[i]), "entry": pos["entry_price"], "exit": px,
                    "qty": pos["qty"], "pnl": pnl,
                    "pnl_pct": pnl / (pos["entry_cost"] + pos["entry_fee"]) * 100.0,
                })
                pos = None
        else:
            ok, imp = entry_ok(ind, i, params)
            if ok:
                key = (symbol, iso(ot[i]))
                if skip_keys is not None and key in skip_keys:
                    pass
                else:
                    entry_ref = float(c[i])
                    qty = round((cash * 0.98) / entry_ref, 4)
                    if qty > 0.0:
                        px = float(o[i]) * (1.0 + slippage)
                        cost = qty * px
                        fee_pay = cost * fee
                        cash -= cost + fee_pay
                        pos = {"qty": qty, "entry_price": px, "entry_time": ot[i],
                               "entry_cost": cost, "entry_fee": fee_pay}
        if with_curve:
            eq = cash + (pos["qty"] * float(c[i]) if pos is not None else 0.0)
            curve[i] = eq
    open_pos = None
    if pos is not None:
        last = float(c[-1])
        open_pos = {"entry_time": iso(pos["entry_time"]), "qty": pos["qty"],
                    "mark_price": last, "entry": pos["entry_price"]}
        final_equity = cash + pos["qty"] * last
    else:
        final_equity = cash
    wins = [t for t in trades if t["pnl"] > 0]
    losses = [t for t in trades if t["pnl"] <= 0]
    gp = sum(t["pnl"] for t in wins)
    gl = -sum(t["pnl"] for t in losses)
    res = {
        "symbol": symbol,
        "trades": len(trades), "wins": len(wins), "losses": len(losses),
        "win_rate_pct": round(len(wins) / len(trades) * 100.0, 2) if trades else 0.0,
        "profit_factor": round(gp / gl, 3) if gl > 0 else (999.0 if gp > 0 else 0.0),
        "final_equity": round(final_equity, 2),
        "return_pct": round((final_equity - init) / init * 100.0, 2),
        "open_position": open_pos,
        "trade_list": trades if not with_curve else None,
        "_trades_full": trades,
    }
    if with_curve:
        res["curve"] = curve
        res["open_time"] = ot
    return res


def portfolio_metrics(results, fee=0.0015, slippage=0.0005):
    # Align equity curves on union of timestamps (forward fill).
    all_times = sorted(set().union(*[set(r["open_time"].tolist()) for r in results]))
    t0 = all_times[0]
    t1 = all_times[-1]
    ncoins = len(results)
    # restrict to common calendar range and forward-fill each coin
    eq = np.zeros(len(all_times), dtype=float)
    for r in results:
        ot = r["open_time"]
        cv = r["curve"]
        idx = np.searchsorted(all_times, ot)
        # build per-time map via searchsorted of all_times into ot (forward fill)
        pos = np.searchsorted(ot, np.array(all_times), side="right") - 1
        vals = np.where(pos >= 0, cv[np.clip(pos, 0, len(cv) - 1)], 0.0)
        eq += vals
    init_total = 100.0 * ncoins
    final_total = float(eq[-1])
    peak = np.maximum.accumulate(eq)
    dd = (eq - peak) / peak * 100.0
    max_dd = float(dd.min()) if len(dd) else 0.0
    # trades pooled
    trades = []
    for r in results:
        trades.extend(r["_trades_full"])
    wins = [t for t in trades if t["pnl"] > 0]
    losses = [t for t in trades if t["pnl"] <= 0]
    gp = sum(t["pnl"] for t in wins)
    gl = -sum(t["pnl"] for t in losses)
    pf = round(gp / gl, 3) if gl > 0 else (999.0 if gp > 0 else 0.0)
    # monthly returns from eq at calendar month ends
    monthly = {}
    times_dt = [datetime.fromtimestamp(int(t) / 1000, timezone.utc) for t in all_times]
    month_last = {}
    for idx, d in enumerate(times_dt):
        month_last[(d.year, d.month)] = idx
    prev = 0.0
    for ym in sorted(month_last):
        idx = month_last[ym]
        cur = float(eq[idx])
        if prev > 0:
            monthly[f"{ym[0]}-{ym[1]:02d}"] = round((cur - prev) / prev * 100.0, 2)
        prev = cur
    return {
        "n_coins": ncoins,
        "initial_capital_total": init_total,
        "final_equity_total": round(final_total, 2),
        "total_return_pct": round((final_total - init_total) / init_total * 100.0, 2),
        "trades": len(trades),
        "win_rate_pct": round(len(wins) / len(trades) * 100.0, 2) if trades else 0.0,
        "profit_factor": pf,
        "max_dd_pct": round(max_dd, 2),
        "monthly_return_pct": monthly,
        "equity_curve": eq,
        "times": all_times,
    }


def random_control(coins, target_counts, n_runs=300, seed=20261226,
                   fee=0.0015, slippage=0.0005, init=100.0):
    rng = np.random.default_rng(seed)
    rets = []
    pf_list = []
    for run in range(n_runs):
        total_final = 0.0
        gp = 0.0
        gl = 0.0
        for sym, ind, nxt_br in coins:
            o, c, ot = ind["open"], ind["close"], ind["open_time"]
            n = len(ot)
            target = target_counts.get(sym, 0)
            cash = float(init)
            trades = 0
            free = 2
            while trades < target and free < n - 1:
                i = int(rng.integers(free, n - 1))
                j = int(nxt_br[i])
                qty = round((cash * 0.98) / float(c[i]), 4)
                if qty <= 0:
                    break
                px = float(o[i]) * (1.0 + slippage)
                cost = qty * px
                fee_pay = cost * fee
                cash -= cost + fee_pay
                if j >= 0:
                    ex = float(o[j]) * (1.0 - slippage)
                    proceeds = qty * ex
                    efee = proceeds * fee
                    cash += proceeds - efee
                    pnl = proceeds - efee - cost - fee_pay
                    if pnl > 0:
                        gp += pnl
                    else:
                        gl += -pnl
                    free = j + 1
                else:
                    # still open at end: mark at last close (no exit fee)
                    cash += qty * float(c[-1])
                    pnl = qty * float(c[-1]) - cost - fee_pay
                    if pnl > 0:
                        gp += pnl
                    else:
                        gl += -pnl
                    free = n - 1
                trades += 1
            total_final += cash
        rets.append((total_final - init * len(coins)) / (init * len(coins)) * 100.0)
        pf_list.append(gp / gl if gl > 0 else 999.0)
    rets = np.array(rets)
    return {
        "runs": n_runs,
        "return_mean_pct": round(float(rets.mean()), 2),
        "return_median_pct": round(float(np.median(rets)), 2),
        "return_p5_pct": round(float(np.percentile(rets, 5)), 2),
        "return_p95_pct": round(float(np.percentile(rets, 95)), 2),
        "return_max_pct": round(float(rets.max()), 2),
        "pf_median": round(float(np.median(pf_list)), 2),
        "pf_p95": round(float(np.percentile(pf_list, 95)), 2),
        "all_returns_pct": [round(float(x), 2) for x in rets],
    }


def run_tahap(cache_dir, strategy_path, ctx15_rule, n_runs=300, fee=0.0015,
              slippage=0.0005, label=""):
    meta, symbols = load_universe(cache_dir)
    params, _ = rb.parse_strategy_file(strategy_path)
    prepared = []
    for sym in symbols:
        ind = prepare_coin(sym, strategy_path, params, ctx15_rule, "prev")
        if ind is None:
            print(f"SKIP {sym}: no data", flush=True)
            continue
        prepared.append((sym, ind, next_br50_array(ind)))
    print(f"[{label}] prepared {len(prepared)} coins", flush=True)

    results = []
    target_counts = {}
    for sym, ind, nxt_br in prepared:
        r = simulate_coin(sym, ind, nxt_br, params, fee=fee, slippage=slippage,
                          with_curve=True)
        results.append(r)
        target_counts[sym] = r["trades"]
    port = portfolio_metrics(results, fee=fee, slippage=slippage)

    # per coin summary incl buy&hold
    per_coin = []
    coin_by_sym = {s: (ind, nb) for s, ind, nb in prepared}
    for r in results:
        ind, nb = coin_by_sym[r["symbol"]]
        o, c = ind["open"], ind["close"]
        bh_raw = (float(c[-1]) / float(o[0]) - 1.0) * 100.0
        bh_net = ((float(c[-1]) * (1 - slippage) * (1 - fee)) /
                  (float(o[0]) * (1 + slippage) * (1 + fee)) - 1.0) * 100.0
        peak = np.maximum.accumulate(r["curve"])
        dd = (r["curve"] - peak) / peak * 100.0
        per_coin.append({
            "symbol": r["symbol"], "trades": r["trades"], "wins": r["wins"],
            "losses": r["losses"], "win_rate_pct": r["win_rate_pct"],
            "profit_factor": r["profit_factor"], "return_pct": r["return_pct"],
            "max_dd_pct": round(float(dd.min()), 2),
            "final_equity": r["final_equity"],
            "buy_hold_pct": round(bh_raw, 2), "buy_hold_net_pct": round(bh_net, 2),
            "open_position": r["open_position"],
        })

    # buy & hold portfolio equal-weight
    bh_raw_port = float(np.mean([p["buy_hold_pct"] for p in per_coin])) if per_coin else 0.0
    bh_net_port = float(np.mean([p["buy_hold_net_pct"] for p in per_coin])) if per_coin else 0.0

    # without top 5 trades (by net pnl), exact rerun skipping those entry bars
    pooled = []
    for r in results:
        for t in r["_trades_full"]:
            pooled.append(t)
    pooled.sort(key=lambda t: t["pnl"], reverse=True)
    top5 = pooled[:5]
    total_pnl = sum(t["pnl"] for t in pooled)
    top5_pnl = sum(t["pnl"] for t in top5)
    remaining = pooled[5:]
    gp_r = sum(t["pnl"] for t in remaining if t["pnl"] > 0)
    gl_r = -sum(t["pnl"] for t in remaining if t["pnl"] <= 0)
    no5_tradelist = {
        "basis": "pooled trade net PnL sum, top 5 highest-PnL trades removed from trade list",
        "trades": len(remaining),
        "win_rate_pct": round(sum(1 for t in remaining if t["pnl"] > 0) / len(remaining) * 100.0, 2) if remaining else 0.0,
        "profit_factor": round(gp_r / gl_r, 3) if gl_r > 0 else (999.0 if gp_r > 0 else 0.0),
        "top5_pnl_total": round(top5_pnl, 2),
        "net_pnl_without_top5": round(total_pnl - top5_pnl, 2),
        "return_pct_on_initial_capital": round((total_pnl - top5_pnl) / (100.0 * len(results)) * 100.0, 2),
    }
    skip_keys = {(t["symbol"], t["entry_time"]) for t in top5}
    res_no5 = []
    for sym, ind, nxt_br in prepared:
        r = simulate_coin(sym, ind, nxt_br, params, fee=fee, slippage=slippage,
                          skip_keys=skip_keys, with_curve=True)
        res_no5.append(r)
    port_no5 = portfolio_metrics(res_no5, fee=fee, slippage=slippage)

    # random control
    rc = random_control(prepared, target_counts, n_runs=n_runs, fee=fee, slippage=slippage)
    rand_arr = np.array(rc["all_returns_pct"])
    pct_below = float((rand_arr < port["total_return_pct"]).mean() * 100.0)
    better_than_95 = port["total_return_pct"] > rc["return_p95_pct"]

    return {
        "label": label,
        "ctx15_rule": ctx15_rule,
        "ctx1h_rule": "prev",
        "fee_per_side": fee,
        "slippage_per_side": slippage,
        "meta": meta,
        "portfolio": {k: v for k, v in port.items() if k not in ("equity_curve", "times")},
        "portfolio_no_top5": {k: v for k, v in port_no5.items() if k not in ("equity_curve", "times")},
        "no_top5_tradelist": no5_tradelist,
        "per_coin": sorted(per_coin, key=lambda x: x["return_pct"], reverse=True),
        "buy_hold_portfolio_pct": round(bh_raw_port, 2),
        "buy_hold_net_portfolio_pct": round(bh_net_port, 2),
        "top5_trades": top5,
        "random_control": rc,
        "random_percentile_of_actual_return": round(pct_below, 2),
        "better_than_95pct_random": bool(better_than_95),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=os.path.join(BASE_DIR, "cache_start"))
    ap.add_argument("--strategy", default=os.path.join(BASE_DIR, "strategies", "MTF-3-Tier-Cascade.md"))
    ap.add_argument("--ctx15", default="prev_open", choices=["prev_open", "fresh"])
    ap.add_argument("--runs", type=int, default=300)
    ap.add_argument("--fee", type=float, default=0.0015)
    ap.add_argument("--slippage", type=float, default=0.0005)
    ap.add_argument("--label", default="")
    ap.add_argument("--out-json", default="")
    ap.add_argument("--bcrypt", action="store_true")
    args = ap.parse_args()
    res = run_tahap(args.cache, args.strategy, args.ctx15, n_runs=args.runs,
                    fee=args.fee, slippage=args.slippage, label=args.label)
    if args.out_json:
        os.makedirs(os.path.dirname(os.path.abspath(args.out_json)), exist_ok=True)
        with open(args.out_json, "w", encoding="utf-8") as f:
            json.dump(res, f, indent=2)
    p = res["portfolio"]
    print(f"=== {res['label'] or res['ctx15_rule']} ===")
    print(f"coins={p['n_coins']} trades={p['trades']} WR={p['win_rate_pct']}% PF={p['profit_factor']} "
          f"return={p['total_return_pct']}% maxDD={p['max_dd_pct']}%")
    print(f"no-top5: trades={res['portfolio_no_top5']['trades']} PF={res['portfolio_no_top5']['profit_factor']} "
          f"return={res['portfolio_no_top5']['total_return_pct']}%")
    print(f"buy&hold raw={res['buy_hold_portfolio_pct']}% net={res['buy_hold_net_portfolio_pct']}%")
    rc = res["random_control"]
    print(f"random({rc['runs']}): mean={rc['return_mean_pct']}% median={rc['return_median_pct']}% "
          f"p95={rc['return_p95_pct']}% | actual percentile={res['random_percentile_of_actual_return']}% "
          f"better95={res['better_than_95pct_random']}")
    med_coin = float(np.median([c["return_pct"] for c in res["per_coin"]]))
    print(f"median per-coin return={med_coin}%")
    print("PASS factors: PF>=1.2:", p["profit_factor"] >= 1.2,
          "| median coin>0:", med_coin > 0,
          "| >95% random:", res["better_than_95pct_random"])


if __name__ == "__main__":
    main()
