# BS S3 — Pine v6 HHLL 5/5 causal research comparator (2026-10-18 WIB)

**Status:** RESEARCH_COMPARATOR_GREEN_ON_SYNTHETIC_FIXTURES / NOT_TV_EXPORT_CERTIFIED / NOT_CANONICAL / NO_DEPLOY.  
**Change ID:** `BS_STRUCTURE_HHLL_S3_GREEN_CAUSAL_COMPARATOR_20261018`.  
**Owner:** existing BS Structure / Entry research only (`DECISION_AUTHORITY=NONE`); NOT a new strategy, scheduler, READY owner, shadow service or exchange order source.  
**Stacked base:** S2 draft PR #1244 head `5e8c3794ddc08c1e35afc9a113ed6b03e84a135b`; **PR S2 is not merged**. New S3 changes are only its two research/test files and this Git documentation/changelog. Current standalone `main` advanced independently for Web P2-A; no runtime files are pulled/promoted.

## 1. Actual S2 RED → S3 isolated research GREEN

The user-authored `hh-script(1).md` (Pine v6) computes HH/LL/HL/LH using five-point `a,b,c,d,e` constraints after pivot confirmation and ZigZag-style `hl/zz` cleanup. The existing BS `screener_v33/smc.py` uses simpler preceding-same-side classification: these are **not equivalent** even if pivot spans are both 5/5.

Replayed fixed closed 15m fixture from S2: e=LOW 2, d=HIGH 15, c=LOW 5, b=HIGH 15, a=LOW 7 (values before candle wick offsets). When b=d, original Pine `_hl` rejects both `b>d` and `b<d`; canonical BS still labels a **HL**. Research-only `compare_hhll()` correctly returns label **None**, with 5th right candle index 63 recorded as `available_at`. A companion test raises b>d and gets **HL**; this is a controlled code-path differential, not exchange fill evidence.

The original S2 xfail against untouched `smc.py` remains intentionally present. The S3 research comparator passes GREEN controls **without modifying or bypassing** existing READY/qualification/SL rules.

## 2. Exact implementation scope

`research/tv_hhll_5x5_pine_state_comparator_v2.py` provides a pure, non-writer diagnostic with:

- Explicit 5 left + 5 right **closed** candle pivot detection; higher-priority HIGH if high/low confirm on the same bar; `pivot_time` is the pivot open timestamp while `available_at` is confirming candle close timestamp. Pine `offset=-5` never shifts evidence availability backward.
- Streaming last previous `hl` and `zz` states, weaker same-direction candidate rejection, inconsistent transition rejection, and preservation of confirmed event history. Prior valid event is not retroactively deleted just because a stronger new pivot arrives.
- Historical `findprevious` b/c/d/e search by **confirmation-bar distance**, bounded to `max_lookback=300` by default, with exact four Pine `_hh/_ll/_hl/_lh` boolean formulas. No baseline BH/HL shortcut is promoted.
- Hard explicit `decision_cutoff` (timezone-aware), required `close_time`, optional `is_closed`, non-monotone/duplicate data rejection, interior unclosed bar rejection, OHLC validation; future candle **prices** are excluded before as-of validation.
- `SAFETY`: all mutation flags false. Neither reads nor mutates existing READY/Signal Dev/PAPER/Telegram/BE/order outputs.

**Limits:** The code translates the **user's Pine expressions and causality policy**; it has **not** been executed in TradingView's Pine runtime. Specifically, equality plateau detection uses an **explicit last-in-plateau tie assumption**, not an independently verified TV-export truth. `ta.valuewhen` and `findprevious` edge behavior when prior values are `na` or raw candidates are rejected still requires exported TradingView comparison; do not certify screenshot/event parity. This is a research comparator, NOT a drop-in replacement for canonical `smc.py`. To avoid spurious claims, results expose `tie_handling=ASSUMED_LAST_IN_PLATEAU_NOT_TV_VERIFIED` and `parity_status=PARTIAL_SOURCE_SEMANTIC_NOT_TV_EXPORT_CERTIFIED`.

## 3. Executed local test receipt (isolated VPS checkout)

Source tested in `/home/sentinelx-bot-worktrees/bs-hhll-s2-pr1244-qa-20261018` (S2 exact checkout with only S3 local research/test files added; no deployment). Pytest interpreter: `/home/sentinelx-bot-worktrees/.venv-pr121/bin/python`; pandas/numpy imported from existing `/home/coin_screener_v4_0_0_rc1_1/.venv/lib/python3.14/site-packages` read-only. No new package install.

```bash
PYTHONPATH=/home/coin_screener_v4_0_0_rc1_1/.venv/lib/python3.14/site-packages:. \
PYTHONDONTWRITEBYTECODE=1 \
/home/sentinelx-bot-worktrees/.venv-pr121/bin/python \
 -m pytest -q -p no:cacheprovider \
 tests/test_bs_hhll_tv5x5_s3_green_20261018.py \
 tests/test_bs_hhll_tv5x5_red_20261018.py
```

**Observed:** `16 passed, 1 xfailed` (S3 13 GREEN plus S2 3 pass / 1 known expected RED). The xfail remains a **real unresolved mismatch in the canonical SMC**; no one should relabel total package parity PASS.

S3 scenarios include equal-separated highs b==d, strictly higher B producing HL, fifth right closed-bar evidence, prefix no-lookahead, unclosed right bar exclusion, 300-bar lookback bound, weaker and stronger successive highs, simultaneous high/low, plateau assumption labeling, invalid/duplicate timestamps, malformed future candle not affecting prior decision, interior unclosed bar fail-closed, and no mutation authority.

TradingView export parity, full candle/replay corpus, fees, confidence intervals, economic outcomes, holdout/forward and real market first-hit are **NOT RUN**. GitHub hosted CI is parked; no paid GitHub Actions invoked.

## 4. Safety and next exact step

- `DIRECTLY_AFFECTED`: `research/tv_hhll_5x5_pine_state_comparator_v2.py`, `tests/test_bs_hhll_tv5x5_s3_green_20261018.py`, this document, `CHANGELOG.md`.
- `EXPLICITLY_UNCHANGED`: existing `screener_v33/smc.py`, `support_resistance.py`, `native_htf_structure_v1.py`, strategy/lane, qualification/READY owner, immutable plans, SL/TP, timers, VPS original runtime, PAPER and BE.
- `ROLLBACK`: drop/revert isolated S3 branch changes; no runtime/state rollback needed.
- `NEXT`: S4 (provisional parent-child Early Structure) only after verifying the Pine tie and state corner cases against an independently saved TradingView Pine export; if the export cannot be acquired, report unresolved comparator parity instead of implying complete certification. Existing PR #560 rejected all-AND gating must NOT be reinstated.

**Outcome:** S3 source-derived comparator and bounded GREEN regression complete; canonical HHLL equivalence and any trade performance improvement **NOT established**.
