# Spot V4 R4.1 Target-Depth + Profile Evidence V1

Date: 2026-09-28

Status: **ACTIVE_NATURAL_CYCLE_PASS**

## Purpose

R4.1 extends the exact R1→R4 chain before R5 so one forward cohort can support all later Strategy, TP-depth and Profile evaluation without rebuilding separate market-path datasets.

The unified row contains:

```text
R3 corrected Strategy owner
+ exact R4 first-edge plan identity
+ immutable Canonical READY target ladder
+ causal Profile annotation when aligned
+ TP1..TP10 hit timestamps
+ highest_tp_hit / target_leader
+ highest target return
+ MFE / MAE
+ later structural invalidation
+ exact A2 1h..7d multi-horizon evidence
```

## Accepted implementation

```text
PR #463
deploy SHA = 51ab5c44f633254b1b0a964438d4b0fd4a12bc27
script SHA256 = e7ccace2afd59040bab79fc1cc5bc5759ef9cf5801f9cf59877001c6391abf86
runtime hash parity = PASS
combined regression = 75 / 75 PASS
```

## Efficiency contract

R4.1 performs **no Binance network fetch**. It reuses the already-running A2 Binance Spot closed-1m cache and exact A2 multi-horizon dataset.

```text
market path source = A2_BINANCE_SPOT_1M_CACHE
network_fetch_by_r4_1 = false
single_evidence_path = true
```

This avoids a second market-path collection pass for TP-depth and Profile research.

Official Binance Spot REST documentation was rechecked on 2026-09-28. `GET /api/v3/klines` remains open-time identified, supports `1m`, exposes close time, limit <=1000 and request weight 2. R4.1 itself adds zero request weight because A2 owns the cache refresh.

## Target-depth semantics

R4 first-edge remains unchanged:

```text
TP1_FIRST
STOP_FIRST
AMBIGUOUS
WAIT_MATURITY
```

R4.1 adds observational depth:

```text
target_hits TP1..TP10
highest_tp_hit
target_leader
highest_target_return_pct
time_to_hit_bar_close_min
MFE / MAE
later_invalidation_at
```

The target ladder is copied only from the immutable Canonical READY plan and is never rebuilt or mutated. Lane caps remain FAST<=TP3, MEDIUM<=TP5, SWING<=TP10.

If a new higher target and structural stop are both touched in the same closed 1m candle, R4.1 does not invent order. Previously proven target depth is preserved and the new depth event becomes ambiguous.

## Profile evidence policy

A Profile annotation is evaluation-eligible only when all are true:

```text
status = AVAILABLE_EXACT_IDENTITY
profile_id exists
annotated Strategy == corrected R3 origin Strategy
annotated Lane == corrected R3/canonical Lane
evidence_as_of <= decision_at
used_for_decision = false
```

Misaligned or post-decision Profile annotations remain visible for forensic review but do not count as Profile evidence.

Outcome data never feeds Strategy or Profile identity.

## Multi-horizon reuse

R4.1 exact-joins A2 by:

```text
signal_id
plan_hash
opportunity_id
generation_id
```

The unified row then carries the existing A2 horizon and threshold evidence:

```text
1h / 3h / 6h / 12h / 24h / 48h / 72h / 5d / 7d
MFE / MAE / close-return / coverage
+4 / +10 / +20 / +30 / +50 / +80 / +100 / +150 / +300 / +500 timing
```

This means later Profile or Expected-Move evaluation does not need to replay the same price path again.

## R5 cohort cutover

```text
R4.1 activated_at = 2026-09-28T03:27:42.367754Z
```

Only plans satisfying both:

```text
R4 promotion_cohort_eligible = true
decision_at >= R4.1 activated_at
```

receive `r5_cohort_eligible=true`.

All earlier plans remain validation-only, including ACMUSDT.

## First validation row

```text
symbol = ACMUSDT
signal = BSP-763f4dfd54688048ab485ede
owner = FAST_PULLBACK
origin Strategy = PULLBACK
Profile = PULLBACK_EXPANSION
Profile eligible = true
target ladder = TP1..TP3
highest_tp_hit = 0
target_leader = NONE
first-edge = WAIT_MATURITY
MFE = +3.10344828%
MAE = -1.37931034%
A2 exact join = PASS
R5 cohort eligible = false
cycle errors = 0
```

## Safety

```text
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
NETWORK_FETCH_BY_R4_1=false
HISTORICAL_ROWS_COUNT_AS_FORWARD_PROMOTION_EVIDENCE=false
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

## Next exact task

```text
R5_REBUILD_FORWARD_PROMOTION_COHORT_V1
INITIALIZE_R5_REBUILD_FORWARD_PROMOTION_COHORT_V1_FROM_R4_1_CUTOVER
```

R5 should consume the unified R4.1 rows rather than building separate Strategy-only, TP-only and Profile-only market-path cohorts.

## Natural scheduler verification

The first scheduled 15-minute cycle completed successfully:

```text
observed_at = 2026-09-28T03:30:02.169523Z
status = PASS_R4_1_UNIFIED_EVALUATION
new_registration_count = 0
R4 first-edge parity failures = 0
cycle errors = 0
network fetch by R4.1 = false
```

The scheduled path therefore preserves the immutable R4.1 cutover and reuses the A2 market-path cache without creating duplicate registrations or extra Binance traffic.
## Source-lag parity hardening — 2026-09-28

Before R5 activation, live runtime exposed an asynchronous-source condition:

```text
R4 STOP_FIRST event_at       = 2026-09-28T05:34:59.999000Z
R4.1 A2 cache evaluated thru = 2026-09-28T05:18:59.999000Z
```

The old parity code labeled this as a failure although R4.1 had not yet observed the event candle. PR #466 separates source lag from a true mismatch:

```text
R4 terminal newer than R4.1/A2 coverage -> WAIT_A2_SOURCE_LAG
R4.1 terminal newer than R4 coverage    -> WAIT_R4_SOURCE_LAG
both cover event and disagree           -> FAIL
both terminal and agree                 -> PASS
```

Accepted hotfix:

```text
PR #466
deploy SHA = f6d30935dd4a3277eb81a0b1f505181e4d2d70ae
runtime SHA256 = 94cb5c0027ac75f5bf58dfec62fca434994ce400296aa47604178c4e16c586c4
69 / 69 regression PASS
validation parity = WAIT_A2_SOURCE_LAG
false parity failure = removed
```

Source lag remains non-decisive. It cannot become a win, loss, or promotion sample until both exact evidence planes synchronize.
