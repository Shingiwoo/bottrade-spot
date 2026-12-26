#!/usr/bin/env python3
"""Analisis per-koin untuk satu strategi (4 TF x 20 koin, cache ./cache).

Output: results/<nama_strategi>_per_coin.json dan tabel ringkas di layar.
"""
import json
import os
import re
import time

import engine as rb

BASE_DIR = rb.BASE_DIR
RESULTS_DIR = os.path.join(BASE_DIR, "results")
TFS = rb.TIMEFRAMES


def run(strategy_path, timeframes=None):
    params, title = rb.parse_strategy_file(strategy_path)
    logic, name = rb.make_logic(strategy_path, params)
    tfs = timeframes or TFS
    meta = json.load(open(os.path.join(rb.CACHE_DIR, "metadata.json")))
    symbols = [c["symbol"] for c in meta["coins"]]

    out = {"strategy": name, "strategy_path": strategy_path, "title": title,
           "params": params, "tfs": {}, "coins": []}
    per_coin_tf = {}
    for tf in tfs:
        t0 = time.time()
        res = rb.simulate(logic, symbols, tf)
        m = rb.compute_metrics(res, tf)
        out["tfs"][tf] = {
            "trades": m["trades"], "win_rate": m["win_rate"], "net_pnl": m["net_pnl"],
            "final_equity": m["final_equity"], "profit_factor": m["profit_factor"],
            "max_dd_pct": m["max_dd_pct"],
        }
        per_coin_tf[tf] = res["trades"]
        print(f"{tf}: trades={m['trades']} WR={m['win_rate']:.2f}% PF={m['profit_factor']:.2f} "
              f"PnL=${m['net_pnl']:.2f} DD={m['max_dd_pct']:.2f}% ({time.time()-t0:.1f}s)", flush=True)

    for sym in symbols:
        all_t = []
        per_tf = {}
        for tf in tfs:
            ts = [t for t in per_coin_tf[tf] if t["symbol"] == sym]
            all_t.extend(ts)
            w = sum(1 for t in ts if t["pnl"] > 0)
            per_tf[tf] = {
                "trades": len(ts), "wins": w,
                "win_rate": (w / len(ts) * 100.0) if ts else 0.0,
                "net_pnl": sum(t["pnl"] for t in ts),
                "best": max([t["pnl"] for t in ts], default=0.0),
            }
        n = len(all_t)
        wins = [t for t in all_t if t["pnl"] > 0]
        losses = [t for t in all_t if t["pnl"] <= 0]
        gp = sum(t["pnl"] for t in wins)
        gl = -sum(t["pnl"] for t in losses)
        pnl = sum(t["pnl"] for t in all_t)
        out["coins"].append({
            "symbol": sym, "trades": n, "wins": len(wins),
            "win_rate": (len(wins) / n * 100.0) if n else 0.0,
            "net_pnl": pnl, "gross_profit": gp, "gross_loss": gl,
            "profit_factor": (gp / gl) if gl > 0 else (999.0 if gp > 0 else 0.0),
            "avg_win": (gp / len(wins)) if wins else 0.0,
            "avg_loss": (-gl / len(losses)) if losses else 0.0,
            "expectancy": (pnl / n) if n else 0.0,
            "avg_pct": (sum(t["pnl_pct"] for t in all_t) / n) if n else 0.0,
            "avg_hold": (sum(t["hold_bars"] for t in all_t) / n) if n else 0.0,
            "best_trade": max([t["pnl"] for t in all_t], default=0.0),
            "worst_trade": min([t["pnl"] for t in all_t], default=0.0),
            "per_tf": per_tf,
        })

    os.makedirs(RESULTS_DIR, exist_ok=True)
    stem = re.sub(r"[^A-Za-z0-9_-]+", "_", os.path.splitext(os.path.basename(strategy_path))[0])
    out_path = os.path.join(RESULTS_DIR, f"{stem}_per_coin.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print("RESULT", out_path, flush=True)

    rows_sorted = sorted(out["coins"], key=lambda r: r["expectancy"], reverse=True)
    print("\nSYMBOL | trades | WR% | PnL$ | PF | exp$ | avgPct | avgWin$ | avgLoss$ | best$ | worst$ | bestTF")
    for r in rows_sorted:
        btf = max(tfs, key=lambda tf: r["per_tf"][tf]["net_pnl"])
        print(f"{r['symbol']:<9}| {r['trades']:>4} | {r['win_rate']:>5.1f} | {r['net_pnl']:>8.2f} | "
              f"{r['profit_factor']:.2f} | {r['expectancy']:>6.2f} | {r['avg_pct']:>6.2f} | "
              f"{r['avg_win']:>6.2f} | {r['avg_loss']:>7.2f} | {r['best_trade']:>6.2f} | "
              f"{r['worst_trade']:>6.2f} | {btf}")
    return out_path
