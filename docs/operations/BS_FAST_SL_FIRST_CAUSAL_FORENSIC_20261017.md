# BS FAST structural invalidation — 4-signal stop-first forensic (2026-10-17)

**Scope:** existing `FINAL_QUALIFICATION` / structural invalidation and immutable `CANONICAL_READY` plan producer in `Shingiwoo/bottrade-spot`. **Status: DIAGNOSED / CAUSAL REPAIR NOT DEPLOYED / LIVE BS UNCHANGED.** This document records a bounded read-only diagnosis; do not treat historical candle inspection as a production patch, PAPER fill, or proof of realized PnL. This is not a request to extend the architecture, create a new scheduler, or change WebAnalisa/BE.

## 1. Sources / reproducibility

- Operator-supplied TradingView GMXUSDT 15m, AMPUSDT 15m, EDUUSDT 5m screenshots; user observation: only GMX hit favorable target before stop; some stop levels above broader LL.
- Original exact immutable BS plans read read-only from `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_canonical_bs_plan_ready_v1/latest.json` / `ready_feed.json`, matched by `signal_id`. No files or ledgers modified.
- Historical **Binance Spot** unauthenticated `GET https://data-api.binance.vision/api/v3/klines` for same symbol 5m, `startTime`, `endTime`, `limit=1000`; see Binance Spot public market-data REST documentation. Examined 5m bar HIGH/LOW from each `ready_at` through **2026-10-17 11:00 UTC (18:00 WIB)**. A level touched equals `low <= stop` or `high >= TP1`. Simulated **from READY**, NOT verified traded/fill entry; no slippage, execution, fees, bid/ask, same-candle sequencing (none of the first-hit pairs tied at 5m). If actual entry was later/unfilled, economic outcome differs.
- SOP V2.1 canonical: validate market regime, technical structure, entry quality, remaining room, structural invalidation and risk. V2.2 experimental shadow recheck does not promote canonical rules.
- Git `screener_v33/spot_v4/final_qualification_research_v1.py`, specifically `_support_safe_invalidation()`: `unsafe` only tests selected price against *nearest* SNR support's `structural_invalid_long`; the `if not unsafe` branch returns **existing selected anchor unchanged** and labels `SAFE_OUTSIDE_BUFFERED_ZONE`. When unsafe, it chooses a buffered nearest-SNR replacement; this neither ensures below **every relevant lower structural swing** nor guarantees subsequent SL cannot occur. Earlier `unified_invalidation_research_v1.py` builds 5m/15m geometry. Exact runtime `SOURCE_GIT_SHA` manifest may lag Git main; do not claim live source parity or deploy this note.

## 2. Immutable READY plan and historical market first-hit

| Coin | READY (WIB) | Entry reference | Selected invalidation | 5m generation candidate | 15m thesis candidate | TP1 | First touched level (WIB) | Subsequent observation |
|---|---|---:|---:|---:|---:|---:|---|---|
| GMXUSDT | Oct 15 19:42:59 | 8.22 | 8.15004 | HL 8.17 | LL 8.13 | 8.55 | TP1, Oct 16 06:25 | TP2 later, selected SL not touched through cutoff |
| GTCUSDT | Oct 16 02:33:34 | 0.19712 | 0.19483469 | LL 0.19553 | HL 0.19553 | 0.20501 | SL, Oct 16 09:50 | TP1 and higher targets only **after** original SL |
| AMPUSDT | Oct 16 05:21:42 | 0.000673 | **0.000655** | **LL 0.000655** | HL 0.000655 | 0.000709 | SL, Oct 16 07:40 | TP1–TP3 later, not profitable if original stop is respected |
| EDUUSDT | Oct 16 05:47:48 | 0.0754 | **0.0743** | **HL 0.0743** | **HL 0.0736** | 0.0785 | SL, Oct 16 07:10 | TP1 only later; wider lower-timeframe stop alone not enough |

All are FAST LONG `NORMAL_RETEST` and `FULL_TP1_V1` in original BS plan. All four remain in immutable READY registry and feed but were rejected by Signal Dev admission `SONAR_DECISION_MISSING`; **zero evidence of actual PAPER fill or executed position**. This first-hit proxy is **conditional**, not actual profit accounting.

**Proven mechanism:**
1. AMP: execution stop exactly equals 5m LL `0.000655` (no extra room below pivot). `support_safe_status=SAFE_OUTSIDE_BUFFERED_ZONE`, despite `nearest_support` SNR safe threshold around `0.000667069`. The nearest-zone test says the old pivot is below support, not that it has volatility buffer below *its own LL*.
2. EDU: execution stop exactly equals 5m HL `0.0743`, while the causal **15m HL is lower** at `0.0736`. `support_safe_status=SAFE_OUTSIDE_BUFFERED_ZONE` because nearest-zone SNR threshold `0.0749682` sits above the selected 5m stop. 5m micro invalidation can be legitimately different from a 15m setup/thesis invalidation, but it must be **explicitly classified** as an early-exit risk, not labeled universally support-safe.
3. GTC: already uses buffered SNR boundary `0.19483469` under both observed 5m/15m swing candidates `0.19553`, yet is SL-first. A generic buffer enlargement does not establish correct structure or desired expectancy.
4. GMX: selected 5m stop `8.15004` is *above* 15m thesis LL `8.13`, yet TP1-first. An unconditional rule `stop must be below all 15m LL` would exclude a legitimately favorable case in this tiny sample. Need behavior/entry-mode-specific structural scope and tested tradeoff.

## 3. No-lookahead, exploratory stop counterfactual (NOT new policy)

Computed only using the last **14 closed** candle true-ranges in Binance Spot history **at READY**; tested `pivot - 0.25 * simple-ATR14` for long, with **unchanged historical TP1**. These are diagnostics, **not optimized stops, fills, or trade recommendations**.

| Coin | Original first-hit | Below 5m swing by 0.25 ATR5 | Below 15m thesis by 0.25 ATR15 | TP1 R:R with 15m hypothesis |
|---|---|---|---|---:|
| GMX | TP-first | TP-first | TP-first | 3.17 |
| GTC | SL-first | SL-first | SL-first | 3.59 |
| AMP | SL-first | SL-first | SL-first | 1.86 |
| EDU | SL-first | SL-first | TP-first | **1.58** |

The EDU hypothetical 15m stop survives, **but lowering it reduces TP1 R:R to approximately 1.58** on the original TP1 geometry (versus 2.82 initially). It would not pass a hypothetical minimum 2.0 TP1 R:R rule, illustrating why auto-widening the stop after signal generation is NOT a valid cure. AMP also loses minimum 2.0 under this 15m ATR variation. Verify canonical gate thresholds and expected-move semantics before using any revised policy.

## 4. Required existing-component repair (OPEN, not implemented)

In existing Phase6/structural invalidation selection (no new owner/scheduler):
- Distinguish **pivot-touch stop** from **buffered stop**. When selected pivot == stop, record explicit `UNBUFFERED_SWING_TOUCH`; do NOT imply that `SAFE_OUTSIDE_BUFFERED_ZONE` validates the pivot itself. Confirm tick size / ATR buffer and exact closed candle cutoffs before adjusting boundary.
- Record both **execution structure 5m** and **thesis structure 15m**, their identities, and their causal relationship. For a smaller execution stop above a structurally important lower 15m HL/LL, qualify a narrowly-defined **micro-only invalidation** and its probability of normal retest; otherwise `WAIT/SKIP` rather than falsely label comprehensive structure-safe.
- Before any production acceptance or repricing, recompute **risk %, realistic TP1 R:R, target room/expected remaining move, anti-chase and liquidity** with the proposed price at contemporaneous READY. Respect `stop_widening=FORBIDDEN` on issued immutable plans. Never mutate historical registry or invent later fills.
- Verify precise Binance Spot symbol tick size, 5m/15m candle closure and same-candle hit ambiguity; do not use later market outcome to choose a historically 'best' threshold.
- Add causal regression fixtures for **GMX (positive)** and **GTC/AMP/EDU (negative)** plus multiple independent candidates, 15m vs 5m scope ambiguity and a synthetic no-geometry/missing-data **fail-closed** test. Required tests should prove a precise structural invariant without sacrificing GMX automatically, then run holdout/forward analysis of changes in TP-first/STOP-first/READY recall and expectancy.
- Any runtime change is an **R2 shared decision/writer patch**, requiring exact Git source SHA, focused tests, coherent writer-state checkpoint and independently demonstrated restore, affected timer drain, rollback and natural cycle acceptance. No code/config/systemd change was made in this forensic session.

## 5. Current disposition

`DIAGNOSIS_CONFIRMED=YES`: original four plans recovered; historical 5m first-hit check confirms **1 TP-first / 3 SL-first**; narrow near-support code branch and inconsistent protection scope identified. `ROOT_POLICY_REPLACEMENT_VERIFIED=NO`: no unique safe universal SL formula is proven. `CODE_PATCH=NOT_DONE`; `DEPLOY=NOT_DONE`; `READ_ONLY=YES`. Keep running BS service/READY unchanged pending tested causal repair; this document is **not** an authorization to loosen existing decision gates or rewrite past signals.
