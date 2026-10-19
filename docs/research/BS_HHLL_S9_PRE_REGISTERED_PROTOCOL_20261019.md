# S9 Pre-registration — Outcome-Blind FAST Holdout (2026-10-19 WIB)

**Change ID:** `BS_HHLL_S9_OUTCOME_BLIND_BASELINE_HOLDOUT_20261019`.  
**Purpose:** An *independent-of-S8-four-case, baseline-only* historical observational cohort, **not** an independent proof that the S2–S7 proposed challenger improves profit or READY recall.  
**Freeze order:** The outcome-blind manifest was committed **before any post-READY market candles were queried for this cohort**. Manifest first commit: `b2eed30338e46322aa1798a41ecff07c32d5a8a8`. Do not change sampled IDs based on observed results. Keep any later amendments separate and labeled.

## Sample selection (pre-registered)

- Source: original immutable `CANONICAL_READY` registry at VPS `research/spot_v4_canonical_bs_plan_ready_v1/latest.json`, snapshot SHA-256 `480edfcd75406b6181a1b27dd18cf96c6077f6775f2a0b021b89f8efb99cf2df`.
- Eligibility fixed **UTC 2026-10-12 00:00:00 inclusive → 2026-10-16 00:00:00 exclusive**, original `FAST LONG`, `immutable=true`, `CANONICAL_READY`, matching exact signal/generation/opportunity IDs and hash, frozen STOP widening forbidden, positive entry/SL/TP1 geometry and source macro label. Exclude all four S8 examples by exact IDs.
- Source population `111` qualifying records (after excluding 4), including repeat coin names. Select **30** unique symbols and distinct generations by SHA-256(`BS_S9_FREEZE_PRE_OUTCOME_20261019_V1|signal_id|generation_id`); round-robin strata `UTC day × original entry_mode × original macro_regime`, order sorted lexicographically by hash (strata round-robin and one symbol max). No look at market outcomes when choosing rows.
- Frozen cohort: 30 coins, modes 16 NORMAL_RETEST / 9 REACCELERATION / 5 SHALLOW_ACCEPTANCE; macro 13 BTC_NEUTRAL_USDTD_RISING, 13 BTC_NEUTRAL_USDTD_FALLING, 4 BTC_STRONG_USDTD_FALLING; dates UTC Oct12 9 / Oct13 10 / Oct14 5 / Oct15 6.
- Manifest `research/fixtures/bs_s9_preregistered_holdout_20261019.json` includes exactly 30 source IDs, plan hashes, prices, anchor provenance, strata labels, sampling seed, horizon/fee assumptions. **Manifest has no outcome/forward candle values**; do not overwrite it.

## Outcome test protocol — locked before market retrieval

Public Binance Spot `GET /api/v3/klines` through `https://data-api.binance.vision`, unauthenticated, **5m fully closed** bars starting at the first aligned candle whose open time is **strictly later than exact READY timestamp**. Fixed post-READY horizon **24 hours**. All bars must have unique consecutive opens; malformed/missing bars → `DATA_UNAVAILABLE` rather than `NEITHER`. Include no bar open at or before READY (no intrabar hindsight).
- Classify **conditional first hit**: `SL_FIRST`, `TP1_FIRST`, `AMBIGUOUS_BOTH_SAME_5M`, or `NEITHER_IN_24H`; if any 5m bar hits both, retrieve corresponding **one-minute** children to resolve ordering; if both still hit within one 1m bar → AMBIGUOUS, never choose a favorable order.
- Separately log **entry-price reachability**, defined strictly as `low <= reference_entry <= high` in a fully closed post-READY bar no later than the first observed barrier touch; not equivalent to a real filled order or market order. If barrier touched before a plausible entry test, flag `BARRIER_BEFORE_ENTRY_REACHABILITY`. This is a proxy only: OHLC cannot prove entry occurred before a barrier in a shared bar.
- Record price excursion up to first barrier / horizon, MFE and MAE relative to original entry reference. All first-hit conclusions refer to signal-level *hypothetical* paths, not realized returns.
- Two arithmetic scenarios only for theoretical stress comparisons: round-trip fee **10 bps per side** and slippage **5 bps per side**, total **30 bps** *illustrative* cost. **No fee schedule or actual execution is verified.** No net PnL/expectancy assertions from this stress unless fill/reachability and minute ordering are actually defensible; present only conditional gross price-distance and cost burden ranges.
- Baseline outcome summaries should be stratified by original entry mode, macro regime, and day, with missing/censored statuses explicit, **not** recombined into a historical production win rate. No hard numerical improvement/noninferiority threshold was prespecified because there is no real challenger execution/event replay and the sample is small.

## What cannot be proved by this cohort

The universe here is **only already-issued READY records**. It lacks all non-READY Opportunities, WAIT/SKIP histories, selection propensity, unissued profitable leaders, exact BS original event-source and zone receipt envelopes, and fill/fee records. It therefore **cannot compute READY recall, missed winners, WAIT latency, economic drawdown, net expectancy, or the causal gain of S2–S7 candidate structure changes**. No challenger entry/SL/TP rules are fixed or run, and **no model tuning / optimizing after seeing outcomes** is allowed. Three original BS macro labels do not imply full market regimes or S6 coin geometry truth. Any result is baseline-only observational, not deployment GO evidence.

**Required GO prerequisites (not waived):** complete original source/event envelopes at each T0; independent Pine HHLL/SNR/TL event parity; challenger decisions preregistered without outcomes; full READY and non-READY Universe; paper/forward evidence with feasible fill, fees/slippage and immutable history; recall/false-positive and missed winner impact; approved release review. **Current gate = NO_GO_FOR_CANONICAL_PROMOTION** irrespective of observed first-hit rate. No changes to ACTIVE READY, production SL/TP, PAPER, Telegram, BE, LIVE, services, timers or macro owners.

**Planned next step in S9 after this freeze commit:** query public 5m candles only and append a *separate* outcome receipt, tests and S9 report; never rewrite this manifest.
