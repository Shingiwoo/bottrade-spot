#!/usr/bin/env python3
"""Bangun peringkat dari laporan reports/bt_*_1y.md (format satu strategi per laporan).

Output: reports/bt_final_ranking_6strategies.md (nama sama dengan file lama).
"""
import os
import glob
import re

import engine as rb

OUT_PATH = os.path.join(rb.OUT_DIR, "bt_final_ranking_6strategies.md")


def run():
    files = sorted(glob.glob(os.path.join(rb.OUT_DIR, "bt_*_1y.md")))
    rows = []
    for f in files:
        if "mtf_2strategies" in os.path.basename(f):
            continue
        text = open(f, encoding="utf-8").read()
        if "## Blok 1" not in text or "### Monthly Returns (%)" not in text:
            continue
        m = re.search(r"bt_(.+)_1y\.md", os.path.basename(f))
        strat = m.group(1)
        b1 = text.split("## Blok 1")[1].split("## Blok")[0]
        for line in b1.splitlines():
            mm = re.match(
                r"\|\s*(15M|30M|45M|1H)\s*\|\s*\$?([\d,]+\.\d+)\s*\|\s*\$?(-?[\d,]+\.\d+)\s*\|"
                r"\s*(-?[\d.]+)%\s*\|\s*(\d+)\s*\|\s*([\d.]+)%\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)%\s*\|",
                line)
            if not mm:
                continue
            tf = mm.group(1)
            ms = text.split("### Monthly Returns (%)")[1].split("## Blok")[0]
            prof = 0
            for l in ms.splitlines():
                mr = re.match(
                    r"\|\s*(\d{4}-\d{2})\s*\|\s*(-?[\d.]+)%\s*\|\s*(-?[\d.]+)%\s*\|"
                    r"\s*(-?[\d.]+)%\s*\|\s*(-?[\d.]+)%\s*\|", l)
                if mr and mr.group(1).startswith("2026-"):
                    idx = {"15M": 2, "30M": 3, "45M": 4, "1H": 5}[tf]
                    if float(mr.group(idx)) > 0:
                        prof += 1
            rows.append({
                "strategy": strat, "tf": tf,
                "final": float(mm.group(2).replace(",", "")),
                "netpnl": float(mm.group(3).replace(",", "")),
                "ret": float(mm.group(4)), "trades": int(mm.group(5)),
                "wr": float(mm.group(6)), "pf": float(mm.group(7)),
                "maxdd": float(mm.group(8)), "prof": prof,
            })
    rows.sort(key=lambda r: (-r["final"], -r["pf"], -r["prof"]))
    out = ["# Peringkat Final 6 Strategi (24 Skenario)", "",
           "Urut: Final Capital desc, Profit Factor desc, Profitable Months desc.", "",
           "| Rank | Strategy | TF | Final Capital | Net P&L | Total Return | Trades | Win Rate | Profit Factor | Max DD | Profitable Months (/12) |",
           "|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for i, r in enumerate(rows, 1):
        out.append(
            f"| {i} | {r['strategy']} | {r['tf']} | ${r['final']:,.2f} | ${r['netpnl']:,.2f} | "
            f"{r['ret']:.2f}% | {r['trades']} | {r['wr']:.2f}% | {r['pf']:.2f} | "
            f"{r['maxdd']:.2f}% | {r['prof']}/12 |")
    os.makedirs(rb.OUT_DIR, exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    print(f"rows {len(rows)} -> {OUT_PATH}", flush=True)
    return OUT_PATH
