# Spot V4 — PR-C Trigger Multiplicity Evaluation & Economic Outcome Repair

Status: **EVALUATION COMPLETE / ECONOMIC OUTCOME REPAIR IMPLEMENTED / NO PROMOTION**
Date: **2026-10-03**

## Objective

Evaluate repeated READY trigger multiplicity as confirmation evidence without
treating nested trigger events as independent trades.

Required comparison from the backlog:

```text
x1 vs x2 vs x3 vs x4+
entry displacement
MFE / MAE
time-to-TP1
invalidation
remaining move
market regime
strategy
profile
```

Safety boundary remains:

```text
automatic BUY              = NO
automatic leverage change  = NO
automatic strategy promote = NO
Canonical READY mutation   = NO
BE / LIVE mutation         = NO
```

## Source of truth

```text
Git baseline before PR-C:
5185c2fa2fda5b96bd899b8ea65a521775c5e287

Runtime:
 /home/coin_screener_v4_0_0_rc1_1

Signal Dev:
 research/spot_v4_signal_dev_paper_v1/signals
 research/spot_v4_signal_dev_paper_v1/triggers
 research/spot_v4_signal_dev_paper_v1/trigger_evaluation/latest.json

Trigger evaluation activation:
2026-09-24T07:04:46.865736Z
```

## Finding 1 — existing xN headline rates were not economic TP1 rates

Before PR-C the evaluator called only these states decisive:

```text
CLOSED_TP1
CLOSED_INVALID
```

But a third economically closed state was treated as WAIT:

```text
CLOSED_PRE_TP1_FAILURE
```

Current event-level evidence before the repair:

| Trigger | Samples | TP1 | INVALID | PRE_TP1_FAILURE previously WAIT | old TP1/decisive | economic TP1 rate |
|---|---:|---:|---:|---:|---:|---:|
| x2 | 54 | 28 | 8 | 18 | 77.78% | **51.85%** |
| x3 | 16 | 8 | 2 | 6 | 80.00% | **50.00%** |
| x4 | 11 | 7 | 1 | 3 | 87.50% | **63.64%** |

Across all 87 post-activation trigger events:

```text
legacy decisive TP1/INVALID = 56
PRE_TP1_FAILURE             = 31
economic decisive           = 87
WAIT after economic repair  = 0
economic TP1 rate           = 51.724138%
```

Therefore the previous 77–87% headline values were materially inflated for
economic-performance interpretation.

## Finding 2 — x2/x3/x4 event buckets are nested

The event buckets are not independent cohorts.

A position that reaches x4 has already emitted x2 and x3 trigger events. A
simple comparison of x2, x3 and x4 event hit rates therefore mixes repeated
observations of the same economic owner and creates survivorship /
conditional-selection risk.

The event-level rates remain useful as telemetry, but they must not be called
independent WR.

## Owner-level exact multiplicity comparison

A read-only post-activation audit grouped each economic PAPER owner exactly once
by its final multiplicity:

```text
x1     = initial READY only, zero repeat triggers
x2     = exactly one repeat trigger
x3     = exactly two repeat triggers
x4+    = three or more repeat triggers
```

| Exact multiplicity | Owners | Economic terminal | TP1 | PRE_TP1_FAILURE | INVALID | Economic TP1 rate | Mean MFE | Mean MAE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| x1 | 425 | 424 | 97 | 232 | 95 | **22.88%** | +4.591% | -2.265% |
| x2 | 35 | 35 | 19 | 12 | 4 | **54.29%** | +6.234% | -2.457% |
| x3 | 5 | 5 | 1 | 3 | 1 | **20.00%** | +4.598% | -2.409% |
| x4+ | 10 | 10 | 6 | 3 | 1 | **60.00%** | +4.494% | -3.279% |

One x1 position was still OPEN at the audit snapshot.

The pattern is **not monotonic**. In particular, x3 collapses to 20% with only
five owners. Repetition count therefore cannot currently be used as a linear
confidence score.

## Timing and entry displacement

For each repeated-trigger owner the latest trigger was compared with the
original owner entry:

| Exact multiplicity | Mean last-trigger displacement vs owner entry | Mean remaining move to TP1 | Median TP1 after latest trigger | Mean owner MFE already consumed at trigger | Mean owner MAE at trigger |
|---|---:|---:|---:|---:|---:|
| x2 | +0.973% | +3.300% | 45.20 min | +1.183% | -0.447% |
| x3 | +0.785% | +3.538% | 364.21 min | +0.985% | -0.687% |
| x4+ | -0.398% | +5.190% | 25.17 min | +0.822% | -0.414% |

This is important: x4+ is not simply "more confirmation at a higher price".
Some later triggers occur after a pullback below the original entry reference.
Multiplicity can therefore represent persistence/requalification behavior,
not one homogeneous continuation signal.

Median time from original admission to TP1:

```text
x1  = 166.71 min
x2  = 186.21 min
x3  = 527.21 min
x4+ = 150.21 min
```

Again, the relationship is not monotonic.

## Lane concentration

Owner-level exact cohorts:

```text
x1  FAST 341 / MEDIUM 64 / SWING 20
x2  FAST 34 / SWING 1
x3  FAST 5
x4+ FAST 9 / MEDIUM 1
```

Repeated-trigger evidence is therefore overwhelmingly FAST. It cannot be
generalized to MEDIUM/SWING without additional evidence.

## Market regime

The owner immutable market context is available and shows both
BTC_NEUTRAL_USDTD_RISING and BTC_NEUTRAL_USDTD_FALLING regimes in repeated
cohorts, but small-N prevents reliable multiplicity-by-regime conclusions:

```text
x2:
  BTC_NEUTRAL_USDTD_RISING  = 21
  BTC_NEUTRAL_USDTD_FALLING = 11
  other                     = 3

x3:
  rising  = 2
  falling = 2
  other   = 1

x4+:
  rising  = 6
  falling = 4
```

No regime-specific promotion is justified.

## Strategy and profile limitation

The current post-activation canonical plan explicitly carries unpromoted
strategy/profile contracts. Runtime fields `strategy_id` and `profile_id`
are null for this cohort.

Therefore the requested strategy/profile comparison is **not supported by the
current source data** and is not silently inferred.

All audited post-activation PAPER rows use the current fail-closed exit profile
`FULL_TP1_V1`; that is an exit policy, not a strategy/rise-profile label.

## Repair implemented

Trigger Evaluation schema advances:

```text
1.1.0 -> 1.2.0
```

New additive evidence fields:

```text
pre_tp1_failure_count
excluded_duplicate_owner_count
economic_decisive_count
economic_failure_count
economic_tp1_rate_pct
mean_trigger_to_close_minutes_economic_decisive
legacy_decisive_semantics = TP1_OR_INVALID_ONLY_COMPATIBILITY
```

Outcome mapping now distinguishes:

```text
CLOSED_TP1                            -> TP1
CLOSED_INVALID                        -> INVALID
CLOSED_PRE_TP1_FAILURE                -> PRE_TP1_FAILURE
CLOSED_DUPLICATE_OWNER_RECONCILIATION -> EXCLUDED_DUPLICATE_OWNER
open / non-economic-terminal          -> WAIT
```

Compatibility fields `decisive_count` and `tp1_rate_decisive_pct` remain
available, but are explicitly legacy TP1-or-INVALID semantics. Promotion review
must use the economic fields.

Duplicate-owner reconciliation is excluded rather than treated as a strategy
loss because it is ownership hygiene, not an independent economic trade.

## Validation

Exact branch source:

```text
PY_COMPILE = PASS
FOCUSED_PRE_TP1_ECONOMIC_TEST = PASS
TRIGGER_EVAL_SCHEMA = 1.2.0
```

Full current cohort projected through exact patched code in an isolated temp
state, without mutating production:

```text
SAMPLE_COUNT        = 87
LEGACY_DECISIVE     = 56
ECONOMIC_DECISIVE   = 87
PRE_TP1_FAILURE     = 31
WAIT                = 0
ECONOMIC_TP1_RATE   = 51.724138%

x2 economic rate    = 51.851852%
x3 economic rate    = 50.000000%
x4 economic rate    = 63.636364%

FULL_COHORT_PATCHED_PROJECTION = PASS
```

## Research disposition

Repeated READY triggers are useful as:

```text
opportunity persistence evidence = KEEP_RESEARCH
requalification context          = KEEP_RESEARCH
continuation observation         = KEEP_RESEARCH
```

Not justified:

```text
automatic BUY                     = REJECT
automatic leverage increase       = REJECT
linear confidence modifier by xN  = REJECT
automatic strategy promotion      = REJECT
automatic re-entry                = REJECT
independent WR interpretation     = REJECT
```

Future evaluation should use exact owner multiplicity, causal trigger
displacement, remaining room, market regime, and non-null strategy/profile when
those contracts are actually promoted and populated.

## Safety

```text
CANONICAL READY MUTATION = NO
PAPER SIGNAL MUTATION    = NO
ENTRY PLAN MUTATION      = NO
TARGET MUTATION          = NO
TELEGRAM MUTATION        = NO
BE MUTATION              = NO
LIVE ORDER CHANGE        = NO
NEW SCHEDULER            = NO
```

## Final status

```text
TRIGGER EVIDENCE INTEGRITY REPAIR = IMPLEMENTED
OWNER-LEVEL x1/x2/x3/x4+ REVIEW   = COMPLETE
MULTIPLICITY PROMOTION            = REJECTED
RESEARCH VALUE                    = KEEP

FINAL_STATUS = PASS_PR_C_TRIGGER_MULTIPLICITY_EVALUATION_NO_PROMOTION
```


## Runtime deployment closeout

PR #721 merged as exact SHA:

```text
27ce13ece189ab9161f49d6185425f2761fc381f
```

Controlled source cutover:

```text
DEPLOY_SHA          = 27ce13ece189ab9161f49d6185425f2761fc381f
RUNTIME_BASE_PARITY = PASS
SOURCE_HASH_PARITY  = PASS
PY_COMPILE          = PASS
RUNTIME_HASH_PARITY = PASS
SERVICE_RESTART     = NO
```

Active runtime script hash:

```text
866ef2feda0883194e84e48570d22ffc54e54fbcaa95e9249d6e96d4ee255bda
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/
SPOT_V4_PR_C_TRIGGER_MULTIPLICITY-27ce13ec-20261003T102334Z/deploy.receipt.txt
```

A natural Signal Dev cycle ran after the cutover and produced V1.2 evidence
without manual evaluator execution:

```text
evaluated_at          = 2026-10-03T10:23:48.457211Z
schema                = 1.2.0
sample_count          = 87
legacy_decisive       = 56
economic_decisive     = 87
pre_tp1_failure       = 31
economic_failure      = 42
wait                   = 0
economic_tp1_rate     = 51.724138%

x2 economic TP1       = 51.851852%
x3 economic TP1       = 50.000000%
x4 economic TP1       = 63.636364%

decision_authority    = NONE
execution_effect      = NONE
automatic_promotion   = false
be_mutation           = false
live_order_change     = false
```

```text
FINAL_STATUS = PASS_PR_C_NATURAL_RUNTIME_VALIDATION
```

No Canonical READY, PAPER signal state, entry plan, target plan, Telegram, BE,
or LIVE-order behavior changed in this deployment.
