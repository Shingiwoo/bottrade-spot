#!/usr/bin/env python3
"""Backtest 1 tahun: MTF-3-Tier-Trend-v2 & MTF-3-Tier-Cascade (2 strategi x 4 TF).

Non-production. Memakai ./cache dan logika MTFLogic di engine.py
(anti-repaint: konteks 1H/15m pada candle closed [1]).
Menulis laporan matriks 4 blok ke ./reports/bt_mtf_2strategies_1y.md.
"""
import importlib.util
import json
import os
import time
from datetime import datetime, timezone

import numpy as np

import engine as rb

BASE_DIR = rb.BASE_DIR
OUT_PATH = os.path.join(rb.OUT_DIR, "bt_mtf_2strategies_1y.md")
META = json.load(open(os.path.join(rb.CACHE_DIR, "metadata.json")))
SYMBOLS = [c["symbol"] for c in META["coins"]]
TFS = rb.TIMEFRAMES
STRATS = [
    ("MTF-3-Tier-Trend-v2", os.path.join(BASE_DIR, "strategies", "MTF-3-Tier-Trend-v2.md"), "trend_v2_file"),
    ("MTF-3-Tier-Cascade", os.path.join(BASE_DIR, "strategies", "MTF-3-Tier-Cascade.md"), "cascade_file"),
]


def build_combined_report(results, metrics, params_by, titles):
    lines = []
    A = lines.append
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    A(f"# Backtest Report — MTF-3-Tier-Trend-v2 & MTF-3-Tier-Cascade (2 Strategi × 4 Timeframe)")
    A("")
    A(f"- Generated: {now}")
    A(f"- Data cache: `{rb.CACHE_DIR}` — {len(SYMBOLS)} coins, {META.get('days')} days, closed candles")
    A(f"- Period: {rb.fmt_ts_short(META['start_ms'])} to {rb.fmt_ts_short(META['end_ms'])} (UTC)")
    A(f"- Coins: {', '.join(SYMBOLS)}")
    A("- Simulation: Shared wallet $1,000.00; fixed $100.00 per entry (entry cost/fee included); "
      f"max 1 position/coin; max {rb.MAX_POS} positions; cost 0.30% round-trip "
      "(0.20% Binance fee + 0.10% slippage = 0.15% per side); closed candles only.")
    A("- Anti-repainting: konteks multi-timeframe 1H dan 15m selalu dibaca pada candle CLOSED `[1]` "
      "(bukan candle berjalan); indikator timeframe eksekusi dibaca pada candle closed `[0]`.")
    for name, path, _mode in STRATS:
        A(f"- {name} (`{path}` — \"{titles[name]}\"): "
          + ", ".join(f"`{k}={v}`" for k, v in sorted(params_by[name].items())))
    A("")

    keys = [(name, tf) for name, _p, _m in STRATS for tf in TFS]

    A("## Blok 1 — Ringkasan Performa")
    A("")
    A("| Skenario | TF | Final Equity | Net PnL | Total Return | Trades | Win Rate | Profit Factor | Max DD |")
    A("|---|---|---:|---:|---:|---:|---:|---:|---:|")
    for name, tf in keys:
        m = metrics[(name, tf)]
        A(f"| {name} | {rb.TF_LABEL[tf]} | {rb.fmt_money(m['final_equity'])} | {rb.fmt_money(m['net_pnl'])} | "
          f"{rb.fmt_pct(m['total_return_pct'])} | {m['trades']} | {rb.fmt_pct(m['win_rate'])} | "
          f"{rb.fmt_num(m['profit_factor'])} | {rb.fmt_pct(m['max_dd_pct'])} |")
    best_key = max(keys, key=lambda k: metrics[k]["total_return_pct"])
    A("")
    A(f"**Best scenario by total return:** {best_key[0]} {rb.TF_LABEL[best_key[1]]} "
      f"({rb.fmt_pct(metrics[best_key]['total_return_pct'])}, final equity {rb.fmt_money(metrics[best_key]['final_equity'])}).")
    A("")

    A("## Blok 2 — Analisis Transaksi")
    A("")
    A("| Skenario | TF | Trades | Wins | Losses | Win Rate | Gross Profit | Gross Loss | Profit Factor | Avg Win | Avg Loss | Expectancy | Largest Win | Largest Loss | Avg Hold (bars) | Fees | Max Pos |")
    A("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for name, tf in keys:
        m = metrics[(name, tf)]
        A(f"| {name} | {rb.TF_LABEL[tf]} | {m['trades']} | {m['wins']} | {m['losses']} | {rb.fmt_pct(m['win_rate'])} | "
          f"{rb.fmt_money(m['gross_profit'])} | {rb.fmt_money(m['gross_loss'])} | {rb.fmt_num(m['profit_factor'])} | "
          f"{rb.fmt_money(m['avg_win'])} | {rb.fmt_money(m['avg_loss'])} | {rb.fmt_money(m['expectancy'])} | "
          f"{rb.fmt_money(m['largest_win'])} | {rb.fmt_money(m['largest_loss'])} | {rb.fmt_num(m['avg_hold_bars'],1)} | "
          f"{rb.fmt_money(m['total_fees'])} | {m['max_concurrent']} |")
    A("")
    trades = sorted(results[best_key]["trades"], key=lambda t: t["pnl"], reverse=True)
    A(f"### Top 5 & Bottom 5 Trades — {best_key[0]} {rb.TF_LABEL[best_key[1]]}")
    A("")
    A("| Side | Symbol | Entry Time | Exit Time | Entry | Exit | PnL | PnL % | Hold | Exit Reason |")
    A("|---|---|---|---|---:|---:|---:|---:|---:|---|")
    for label, subset in (("Best", trades[:5]), ("Worst", list(reversed(trades[-5:])))):
        for t in subset:
            A(f"| {label} | {t['symbol']} | {rb.fmt_ts(t['entry_time'])} | {rb.fmt_ts(t['exit_time'])} | "
              f"{t['entry_price']:.6g} | {t['exit_price']:.6g} | {rb.fmt_money(t['pnl'])} | "
              f"{rb.fmt_pct(t['pnl_pct'])} | {t['hold_bars']} | {t['exit_reason']} |")
    A("")

    A("## Blok 3 — Risiko, Drawdown & Konsistensi Bulanan")
    A("")
    A("| Skenario | TF | Final Equity | Total Return | Max DD % | Max DD $ | DD Peak | DD Trough | Positive Months | Negative Months | Best Month | Worst Month | Avg Month |")
    A("|---|---|---:|---:|---:|---:|---|---|---:|---:|---:|---:|---:|")
    for name, tf in keys:
        m = metrics[(name, tf)]
        A(f"| {name} | {rb.TF_LABEL[tf]} | {rb.fmt_money(m['final_equity'])} | {rb.fmt_pct(m['total_return_pct'])} | "
          f"{rb.fmt_pct(m['max_dd_pct'])} | {rb.fmt_money(m['max_dd_usd'])} | {rb.fmt_ts_short(m['dd_peak_ts'])} | "
          f"{rb.fmt_ts_short(m['dd_trough_ts'])} | {m['pos_months']} | {m['neg_months']} | "
          f"{rb.fmt_pct(m['best_month'])} | {rb.fmt_pct(m['worst_month'])} | {rb.fmt_pct(m['avg_month'])} |")
    for name, _p, _m in STRATS:
        all_months = sorted(set().union(*[set(metrics[(name, tf)]["monthly"].keys()) for tf in TFS]))
        A("")
        A(f"### Monthly Returns (%) — {name}")
        A("")
        A("| Month | " + " | ".join(rb.TF_LABEL[tf] for tf in TFS) + " |")
        A("|---|" + "---:|" * len(TFS))
        for mo in all_months:
            vals = []
            for tf in TFS:
                v = metrics[(name, tf)]["monthly"].get(mo)
                vals.append(rb.fmt_pct(v) if v is not None else "-")
            A(f"| {mo} | " + " | ".join(vals) + " |")
    A("")

    A("## Blok 4 — Peringkat Timeframe & Rincian 20 Koin")
    A("")
    A("### Peringkat 8 Skenario")
    A("")
    A("| Rank | Skenario | TF | Total Return | Final Equity | Trades | Win Rate | Profit Factor | Max DD |")
    A("|---:|---|---|---:|---:|---:|---:|---:|---:|")
    ranked = sorted(keys, key=lambda k: metrics[k]["total_return_pct"], reverse=True)
    for rank, key in enumerate(ranked, 1):
        name, tf = key
        m = metrics[key]
        A(f"| {rank} | {name} | {rb.TF_LABEL[tf]} | {rb.fmt_pct(m['total_return_pct'])} | "
          f"{rb.fmt_money(m['final_equity'])} | {m['trades']} | {rb.fmt_pct(m['win_rate'])} | "
          f"{rb.fmt_num(m['profit_factor'])} | {rb.fmt_pct(m['max_dd_pct'])} |")
    for name, _p, _m in STRATS:
        pc = {tf: rb.per_coin_stats(results[(name, tf)]["trades"], SYMBOLS) for tf in TFS}
        for metric_name, label in (("trades", "Trades"), ("win_rate", "Win Rate (%)"),
                                   ("net_pnl", "Net PnL ($)"), ("avg_hold", "Avg Hold (bars)")):
            A("")
            A(f"### Rincian 20 Koin — {name} — {label}")
            A("")
            A("| Symbol | " + " | ".join(rb.TF_LABEL[tf] for tf in TFS) + " |")
            A("|---|" + "---:|" * len(TFS))
            for sym in SYMBOLS:
                vals = []
                for tf in TFS:
                    v = pc[tf][sym][metric_name]
                    if metric_name == "trades":
                        vals.append(str(v))
                    elif metric_name in ("win_rate", "net_pnl"):
                        vals.append(rb.fmt_pct(v) if metric_name == "win_rate" else rb.fmt_money(v))
                    else:
                        vals.append(rb.fmt_num(v, 1))
                A(f"| {sym} | " + " | ".join(vals) + " |")
    A("")
    return "\n".join(lines) + "\n"


def main():
    results = {}
    metrics = {}
    params_by = {}
    titles = {}
    for name, path, mode in STRATS:
        params, title = rb.parse_strategy_file(path)
        params_by[name] = params
        titles[name] = title
        for tf in TFS:
            t0 = time.time()
            logic = rb.MTFLogic(params, mode)
            res = rb.simulate(logic, SYMBOLS, tf)
            m = rb.compute_metrics(res, tf)
            results[(name, tf)] = res
            metrics[(name, tf)] = m
            print(f"PASS {name} {rb.TF_LABEL[tf]}: trades={m['trades']} "
                  f"ret={m['total_return_pct']:.2f}% dd={m['max_dd_pct']:.2f}% "
                  f"pf={m['profit_factor']:.2f} ({time.time()-t0:.1f}s)", flush=True)

    report = build_combined_report(results, metrics, params_by, titles)
    os.makedirs(rb.OUT_DIR, exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(report)
    print("REPORT", OUT_PATH, flush=True)

    print("\nMAIN TABLE (2 strategi x 4 timeframe)")
    for name, _p, _m in STRATS:
        for tf in TFS:
            m = metrics[(name, tf)]
            months_total = len(m["monthly"])
            print(f"{name} | {rb.TF_LABEL[tf]} | trades={m['trades']} | WR={m['win_rate']:.2f}% | "
                  f"PF={m['profit_factor']:.2f} | DD={m['max_dd_pct']:.2f}% | "
                  f"NetPnL=${m['net_pnl']:,.2f} | Final=${m['final_equity']:,.2f} | "
                  f"ProfMonths={m['pos_months']}/{months_total}")


if __name__ == "__main__":
    main()
