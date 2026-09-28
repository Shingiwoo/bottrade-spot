# Spot V4 R5 Rebuild Forward Promotion Cohort V1

Date: 2026-09-28

Status: **ACTIVE_FORWARD_COHORT_EMPTY_WAIT_SAMPLE**

## Purpose

R5 rebuilds Strategy promotion evidence from the corrected R1→R4.1 identity chain. It replaces the old contaminated promotion sample with a strictly forward, outcome-independent cohort while preserving TP-depth, Profile, and multi-horizon evidence in the same dataset.

## Accepted implementation

```text
PR #467
deploy SHA = 6a1578225d958dfda52c4d19678d2ee87c23f823
script SHA256 = 7fb0df7c0d1a8a4728fff1d4becab358cf12ae81457df184640abdccdaf4beee
runtime hash parity = PASS
combined tests = 96 / 96 PASS
first-cycle runtime = 136 ms
```

## Cohort membership contract

Membership is sourced only from immutable R4.1 registration files, not from outcome rows.

Required:

```text
R4.1 model/status/hash valid
r4_promotion_cohort_eligible = true
r5_cohort_eligible = true
decision_at >= R4.1 cutover
r5_cohort_reason = POST_R4_1_ACTIVATION_EXACT_EVALUATION_PLAN
valid corrected owner_cell / Lane / Strategy
exact signal / plan / origin / opportunity / generation-instance /
market-context / entry-plan identity
```

R5 freezes an immutable member first. Only after membership exists may it join the mutable R4.1 evaluation row.

```text
OUTCOME_FEEDBACK_TO_MEMBERSHIP=false
HISTORICAL_BACKFILL=false
```

## Cutover

```text
cohort cutover = 2026-09-28T03:27:42.367754Z
source = R4.1 activated_at
```

The cutover is persisted in R5 state and redeployment cannot silently reset it.

## Review matrix

R5 maintains stable counters for all 14 intended Strategy cells:

```text
FAST: BREAKOUT / PULLBACK / MOMENTUM / REVERSAL_EXHAUSTION
MEDIUM: BREAKOUT / PULLBACK / MOMENTUM / TREND_FOLLOWING / REVERSAL_EXHAUSTION
SWING: BREAKOUT / PULLBACK / MOMENTUM / TREND_FOLLOWING / REVERSAL_RECLAIM
```

Frozen gate:

```text
minimum decisive exact-plan outcomes / cell = 30
minimum TP1_FIRST rate = 65%
Strategy semantic eligibility required
automatic promotion = false
```

Only synchronized exact first-edge outcomes are decisive. WAIT_A2_SOURCE_LAG and WAIT_R4_SOURCE_LAG are non-decisive; parity FAIL is an integrity error.

## Unified evaluation

R5 does not create separate target or Profile market-path jobs. For each member it consumes the R4.1 unified row and summarizes:

```text
TP1_FIRST / STOP_FIRST
highest_tp_hit / target_leader
TP1..TP10 cumulative reach
TP2+ conversion from TP1
Profile statistics when profile_evaluation_eligible=true
1h / 3h / 6h / 12h / 24h / 48h / 72h / 5d / 7d
mature-horizon median MFE / MAE / close return
```

Profile summaries are observational only and carry no promotion authority.

## Binance / runtime load

Official Binance Spot kline documentation was checked again on 2026-09-28. The upstream A2/R4 evidence source remains compatible with open-time identified klines, 1m interval, explicit close time, max limit 1000 and request weight 2.

R5 itself performs:

```text
market_data_fetch = false
network_fetch = false
```

Scheduler:

```text
2,17,32,47 minutes each hour
flock protected
runs after R4.1 00,15,30,45 cadence
```

## First runtime cycle

```text
source R4.1 registrations = 1
source R5-eligible registrations = 0
member_count = 0
decisive_count = 0
integrity_error_count = 0
cycle_error_count = 0
cells_passing_gate = 0
```

This is expected. The only existing exact row, ACMUSDT, is pre-R4.1 validation-only and is deliberately excluded.

## Safety

```text
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
AUTOMATIC_PROMOTION=false
HISTORICAL_BACKFILL=false
OUTCOME_FEEDBACK_TO_MEMBERSHIP=false
OUTCOME_FEEDBACK_TO_STRATEGY=false
OUTCOME_FEEDBACK_TO_PROFILE=false
PRODUCTION_MUTATION=false
STRATEGY_MUTATION=false
PROFILE_MUTATION=false
TARGET_MUTATION=false
READY_MUTATION=false
PAPER_MUTATION=false
TELEGRAM_MUTATION=false
BE_MUTATION=false
LIVE_ORDER_CHANGE=false
SERVICE_RESTART=false
```

## Next step

```text
R6_STRATEGY_PROMOTION_REVIEW_V2
WAIT_R5_FORWARD_COHORT_MIN_30_DECISIVE_PER_CELL_THEN_RUN_R6
```

R6 must not lower the sample threshold, count historical rows, treat source lag as failure, or auto-promote a cell.
