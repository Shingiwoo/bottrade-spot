#!/usr/bin/env python3
"""Aplikasi backtest 20 koin — satu pintu untuk cache, engine, laporan, analisis.

Contoh:
  python3 backtest.py run --strategy MTF-3-Tier-Cascade
  python3 backtest.py run --strategy MTF-3-Tier-Cascade --timeframes 1h --symbols SOLUSDT,ARBUSDT
  python3 backtest.py run-all
  python3 backtest.py mtf
  python3 backtest.py per-coin --strategy MTF-3-Tier-Cascade
  python3 backtest.py ranking
  python3 backtest.py build-cache

Python dengan numpy: /opt/bottrade-spot/releases/e82dba912c4107e4db8b9bac3881c5035c913a5d/venv/bin/python
"""
import argparse
import importlib.util
import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

import engine  # noqa: E402


def resolve_strategy(name):
    if os.path.isfile(name):
        return os.path.abspath(name)
    candidates = [
        os.path.join(BASE_DIR, "strategies", name),
        os.path.join(BASE_DIR, "strategies", name + ".md"),
        os.path.join("/root/strategy", name),
        os.path.join("/root/strategy", name + ".md"),
    ]
    for cand in candidates:
        if os.path.isfile(cand):
            return cand
    raise SystemExit(f"FAIL: strategy not found: {name}")


def cmd_run(args):
    path = resolve_strategy(args.strategy)
    argv = ["run_bt_single", "--strategy", path]
    if args.symbols:
        argv += ["--symbols", args.symbols]
    if args.timeframes:
        argv += ["--timeframes", args.timeframes]
    saved = sys.argv
    sys.argv = argv
    try:
        engine.main()
    finally:
        sys.argv = saved


def cmd_run_all(args):
    strat_dir = os.path.join(BASE_DIR, "strategies")
    files = sorted(f for f in os.listdir(strat_dir) if f.endswith(".md"))
    for f in files:
        if args.timeframes:
            print(f"SKIP {f} (--timeframes only with 'run')", flush=True)
            continue
        print(f"=== {f} ===", flush=True)
        argv = ["run_bt_single", "--strategy", os.path.join(strat_dir, f)]
        saved = sys.argv
        sys.argv = argv
        try:
            engine.main()
        finally:
            sys.argv = saved


def _load_module(name, filename):
    spec = importlib.util.spec_from_file_location(name, os.path.join(BASE_DIR, filename))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def cmd_mtf(_args):
    mod = _load_module("mtf_report", "mtf_report.py")
    mod.main()


def cmd_per_coin(args):
    mod = _load_module("per_coin", "per_coin.py")
    path = resolve_strategy(args.strategy)
    tfs = [s.strip() for s in args.timeframes.split(",") if s.strip()] if args.timeframes else None
    mod.run(path, tfs)


def cmd_ranking(_args):
    mod = _load_module("ranking", "ranking.py")
    mod.run()


def cmd_build_cache(_args):
    mod = _load_module("cache_builder", "cache_builder.py")
    mod.main()


def cmd_parity(args):
    mod = _load_module("parity", "parity.py")
    path = resolve_strategy(args.strategy)
    if args.windows:
        points = [mod.to_ms(s.strip()) for s in args.windows.split(",") if s.strip()]
        windows = [(points[i], points[i + 1]) for i in range(len(points) - 1)]
    else:
        fm, tm = mod.to_ms(args.date_from), mod.to_ms(args.date_to)
        windows = mod.split_windows(fm, tm, args.timeframe, args.chunk_bars)
    res = mod.run_windows(path, args.symbol, args.timeframe, windows,
                          initial_capital=args.initial_capital, fee=args.fee,
                          qty_frac=args.qty_cash_frac, ctx15_offset=args.ctx15_offset)
    print("\nWindow | bars | trades | WR% | final$ | return% | PF | open")
    for w in res["windows"]:
        print(f"{w['from']} -> {w['to']} | {w['bars']} | {w['trades']} | {w['win_rate_pct']:.2f} | "
              f"{w['final_equity']:.2f} | {w['total_return_pct']:.2f} | {w['profit_factor']:.2f} | "
              f"{'yes' if w['open_position'] else 'no'}")
    print("SAVED", res["saved_to"])


def main():
    ap = argparse.ArgumentParser(description="Backtest 20 koin (satu pintu).")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_run = sub.add_parser("run", help="Backtest satu strategi (4 TF default).")
    p_run.add_argument("--strategy", required=True, help="Nama di ./strategies atau path .md")
    p_run.add_argument("--timeframes", default=None, help="Subset TF, contoh: 1h atau 15m,1h")
    p_run.add_argument("--symbols", default=None, help="Subset simbol, dipisah koma")
    p_run.set_defaults(func=cmd_run)

    p_all = sub.add_parser("run-all", help="Backtest semua strategi di ./strategies.")
    p_all.add_argument("--timeframes", default=None, help="Tidak dipakai di run-all")
    p_all.set_defaults(func=cmd_run_all)

    p_mtf = sub.add_parser("mtf", help="Laporan gabungan 2 strategi MTF x 4 TF.")
    p_mtf.set_defaults(func=cmd_mtf)

    p_pc = sub.add_parser("per-coin", help="Analisis per koin satu strategi -> results/*.json.")
    p_pc.add_argument("--strategy", default="MTF-3-Tier-Cascade")
    p_pc.add_argument("--timeframes", default=None)
    p_pc.set_defaults(func=cmd_per_coin)

    p_rank = sub.add_parser("ranking", help="Peringkat dari reports/bt_*_1y.md.")
    p_rank.set_defaults(func=cmd_ranking)

    p_cache = sub.add_parser("build-cache", help="Unduh ulang 20 koin x 4 TF (365 hari).")
    p_cache.set_defaults(func=cmd_build_cache)

    p_par = sub.add_parser("parity", help="Simulasi lokal dengan aturan takeprofit, per jendela <=5000 bar.")
    p_par.add_argument("--strategy", default="MTF-3-Tier-Cascade")
    p_par.add_argument("--symbol", default="ARBUSDT")
    p_par.add_argument("--timeframe", default="1h")
    p_par.add_argument("--windows", default=None, help="Titik batas dipisah koma: from,t1,t2,...")
    p_par.add_argument("--date-from", dest="date_from", default="2025-12-24")
    p_par.add_argument("--date-to", dest="date_to", default="2026-12-24")
    p_par.add_argument("--chunk-bars", type=int, default=5000)
    p_par.add_argument("--initial-capital", type=float, default=100.0)
    p_par.add_argument("--fee", type=float, default=0.0015, help="Komisi per sisi (fraksi)")
    p_par.add_argument("--qty-cash-frac", type=float, default=0.98)
    p_par.add_argument("--ctx15-offset", type=int, default=0)
    p_par.set_defaults(func=cmd_parity)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
