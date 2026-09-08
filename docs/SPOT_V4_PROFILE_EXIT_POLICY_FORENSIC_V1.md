# SPOT V4 — PROFILE EXIT POLICY FORENSIC V1

Date: 2026-09-08

## Classification

- `RESEARCH_ONLY`
- `RETROSPECTIVE_FIRST`
- `NO_READY_MUTATION`
- `NO_PAPER_MUTATION`
- `NO_TELEGRAM_MUTATION`
- `NO_LIVE_ORDER_CHANGE`
- `NO_MARKET_INTELLIGENCE_RESTART`

## Baseline provenance

This research branch is based on the validated Entry Planner V1.1 lineage rather than the stale mutable VPS checkout.

- baseline branch: `fix/spot-v4-entry-planner-v11-terminal-freshness-v1`
- baseline branch head at research fork: `012f5d45acff0fd1cd4beeedf507299b7f9c4bc7`
- Entry Planner V1.1 source pin: `420e2ab3b5a4e8470e60057292f314bc14490d87`
- scheduler pin: `9349d01f554cee0e44e0827b625966bf24b2a0c7`
- runtime provenance manifest commit: `0819c828bb5d9fe9f0a63e18157d5aa9e8ca1371`
- provenance verdict: `PASS_AUDITABLE_RUNTIME_PROVENANCE`

The existing Strategy Matrix, Entry Planner V1/V1.1, Macro Scalp, READY, paper signal, Telegram lifecycle, and live-order block are not modified by this research.

## Objective

Determine whether Spot V4 should continue using one universal exit policy or whether different market-path characters justify different exit policies.

The research explicitly separates:

1. entry/direction failure (`STOP_FIRST` / direct failure), and
2. post-TP1 trade-management opportunity (`TP1_FIRST`).

Direct failures are retained in the denominator and metrics but are not used to infer that a runner should exist.

## Management-independent movement labels

Movement labels are reconstructed from raw 5-minute price path and the frozen point-in-time target ladder. They are **not** inferred from the result of an older trade-management policy.

- `DIRECT_FAILURE`
- `TP1_ONLY_NO_FOLLOW_THROUGH`
- `SHORT_CONTINUATION`
- `MULTI_STAGE_RUNNER`
- `SWING_DELAYED_RUNNER`
- `MAJOR_EXPANSION`

This prevents the circular error `old runner stopped -> market was TP1-only`.

## Policies replayed

- `A_FULL_TP1` = 100 / 0 / 0
- `B_60_20_20` = 60 / 20 / 20 — universal baseline comparator
- `C_50_20_30` = 50 / 20 / 30
- `D_40_30_30` = 40 / 30 / 30
- `E_30_30_40` = 30 / 30 / 40
- `F_20_20_60` = 20 / 20 / 60
- `G_ADAPTIVE_TP_LADDER` = equal-weight liquidation across the frozen valid TP ladder, maximum TP10

For fixed policies B–F:

- TP1 closes the first tranche;
- TP2 closes the second tranche;
- original structural stop remains active until TP2;
- break-even becomes active only on the bar after TP2 is confirmed;
- TP3+ can tighten the runner to the previous milestone, active only on the next bar;
- an already-active stop/lock wins over a new target touched on the same bar;
- same-bar ambiguity is counted rather than resolved with invented ordering.

## Raw path and causal fields

Historical movement labels may use the mature future path because they are descriptive research labels.

The causal policy selector is restricted to data known at or before TP1:

- frozen target profile;
- frozen target depth;
- time to TP1;
- pre-TP1 MAE normalized to R.

The first implementation intentionally keeps the causal feature surface small. Volume persistence, relative strength, BTC/USDT.D context, next resistance, remaining room, BOS/EMA/reclaim persistence, and momentum decay may be added only when an exact point-in-time join is proven.

## Overfit control

The causal selector uses chronological train/test separation plus hierarchical fallback and shrinkage:

`full causal key -> profile/depth/speed -> profile/depth -> profile -> global`

Sparse groups are shrunk toward the training-global policy mean. There is no hard `N=30 -> personalized` cliff.

## Oracle benchmarks

Two hindsight-only research ceilings are emitted:

1. `oracle_profile_policy`: one best policy per mature movement label;
2. `oracle_trade_policy`: best policy for each mature trade.

Both are explicitly production-ineligible. Their purpose is to measure whether profile-specific exit complexity has enough theoretical edge to justify a causal classifier.

## Temporal OOS causal test

TP1-achieved rows are sorted chronologically.

- first 70%: training only;
- last 30%: holdout evaluation;
- holdout decisions use only the causal key;
- holdout outcomes are never used to select their own policy.

## Mandatory metrics

Per policy and per movement profile:

- normalized net PnL per fixed $100 notional;
- expectancy;
- profit factor;
- win rate;
- fixed-notional sequential maximum drawdown;
- MFE capture;
- giveback;
- profit-retention ratio;
- TP1-to-loss conversion;
- TP2+ continuation rate;
- runner contribution versus full TP1;
- holding time;
- capital-recycling efficiency proxy;
- downside-tail return;
- exit efficiency.

The first forensic does **not** claim to reproduce the separate $600 portfolio allocator replay. Portfolio-level `$300/$140` recycling must be run as a second-stage allocator replay after the policy edge is established on normalized trades.

## Promotion rule

This research does not promote any policy.

At most it can recommend `CONTINUE_TO_FORWARD_PROFILE_EXIT_SHADOW_DESIGN` when:

- TP1-achieved sample is at least 30;
- hindsight profile oracle has meaningful uplift over the universal 60/20/20 baseline;
- chronological causal holdout also beats the same baseline;
- frame errors are understood/cleared before any follow-up shadow activation.

## Safety boundary

This task must not:

- mutate canonical strategy thresholds;
- mutate Entry Planner V1/V1.1;
- mutate READY;
- alter active paper settlements;
- alter Telegram signal lifecycle;
- restart paused Market Intelligence;
- touch `bottradefuture`;
- enable Binance live orders.
