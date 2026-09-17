# SPOT V4 Fair Admission Acceptance Evaluator V1

## Status

```text
MODEL                   = SPOT_V4_FAIR_ADMISSION_ACCEPTANCE_EVALUATOR_V1
STATUS                  = RESEARCH EVALUATOR / HOLD HUMAN REVIEW
EXECUTION_EFFECT        = NONE
PROMOTION_ALLOWED       = false
AUTOMATIC_PROMOTION     = false
SCHEDULER_MUTATION      = false
STRATEGY_MUTATION       = false
READY_MUTATION          = false
LIVE_ORDER_MUTATION     = false
BE_AUTHORITY_CHANGE     = false
```

## Purpose

B2 proved two different failure classes: `AVAUSDT` / `MARSCOINUSDT` were starved by the current bounded scheduler, while `SAGAUSDT` was selected normally but formed no new detector generation. The existing `SPOT_V4_FAIR_ADMISSION_SCHEDULER_SHADOW_V1` already demonstrates same-budget fair-only selections for AVA and MARSCOIN. V1 evaluates the accumulated point-in-time shadow evidence before any scheduler successor can be considered.

The evaluator does **not** select trades and does not alter the shadow selector. It reads already-recorded selector decisions and joins them to the point-in-time RC1 scheduler ledger.

## Current-universe evidence boundary

Historical Fair Admission evidence predates the complete crypto-only boundary and contains Binance bStocks. V1 therefore does not evaluate the entire historical journal as current-policy evidence. The default lower bound is the first fully clean Crypto-Only V4 autonomous owner cycle documented by the deployed continuity repair:

```text
COHORT_NOT_BEFORE = 2026-09-17T02:26:01.912299Z
```

The exact canonical classifier is reused:

```text
screener_v33.config.is_excluded_spot_symbol()
```

No suffix heuristic is allowed. Any excluded symbol found in a paired post-cutover scheduler candidate/current selection/fair selection is an explicit integrity failure. Excluded symbols are never included in mover-effectiveness metrics.

## Pairing contract

Fair cycles are joined to the nearest RC1 scheduler point-in-time cycle within 180 seconds. Current-policy simulation must reproduce the actual selected set on the crypto-native population. The evaluator records pairing rate, median timestamp skew, exact current-policy match rate and Jaccard parity.

The evidence unit is:

```text
SYMBOL_LEVEL_POINT_IN_TIME_SELECTION_NOT_INDEPENDENT_TRADES
```

Overlapping cycles are repeated scheduler observations, not independent trade samples.

## Outcome boundary

`peak_move_pct` from the scheduler ledger may be used only after current/fair selection has already been recorded. It is used to identify when an observable symbol first crosses +4%, +12%, or +20% for retrospective coverage analysis.

```text
OUTCOME_USED_FOR_SELECTION  = false
OUTCOME_USED_FOR_EVALUATION = true
```

A symbol already above a threshold on its first paired observation is left-censored and excluded from the pre-threshold cohort for that threshold.

## Metrics

For each +4/+12/+20 observable cohort V1 reports:

- current selected before threshold;
- fair selected before threshold;
- fair-only rescue;
- current-only loss;
- median selection lead time.

It also reports:

- current-selected retention under the same 60-symbol fair budget;
- watch-rank-2 retention;
- fairness/priority slot medians;
- projected full-coverage horizon;
- crypto-only integrity;
- no-market-request/no-READY/no-execution invariants.

No metric automatically authorizes scheduler promotion.

## Pre-merge dry-run evidence

Focused evaluator + existing Fair Admission regression:

```text
14 passed
```

Post-Crypto-Only-V4 paired dry-run:

```text
fair_cycle_count                     = 242
scheduler_cycle_count                = 169
paired_cycle_count                   = 169
pair_rate_vs_scheduler               = 1.000000
median_pair_skew_seconds              = 13.195941
current_policy_exact_match_rate       = 1.000000
same_budget_violation_count           = 0
```

Same-budget fair allocation characteristics:

```text
median_fairness_slots                 = 23
median_priority_slots                 = 37
median_projected_full_coverage_min    = 75
projected_within_target_rate          = 1.000000
current_selected_retention_rate       = 0.650789
watch_rank2_retention_rate            = 0.650789
```

Descriptive observable mover cohorts:

```text
+4%:  N=70   current_before=0   fair_before=66  fair_only_rescue=66
+12%: N=31   current_before=27  fair_before=31  fair_only_rescue=4
+20%: N=9    current_before=8   fair_before=9   fair_only_rescue=1
```

These counts are descriptive symbol-level point-in-time observations, not independent trade performance. The +4 cohort is especially sensitive to left-censoring because many symbols are already above +4% when first observed after the current-policy cutoff.

## Integrity failure found

The canonical classifier found one excluded symbol in the post-cutover paired evidence:

```text
EXCLUDED_SYMBOL                       = RDDTBUSDT
excluded_candidate_cycle_count        = 68
excluded_current_selected_cycle_count = 0
excluded_fair_selected_cycle_count    = 7
crypto_only_integrity                 = FAIL
safety_integrity                      = FAIL
```

This is a valid acceptance failure. `RDDTB` was added to Binance Spot bStocks on 2026-09-16 and is present in the current exact 77-asset deny-set. The evaluator must not move the evidence cutoff forward merely to hide the leak.

Therefore:

```text
PROMOTION_STATE = HOLD_HUMAN_REVIEW
```

A separate bounded repair must close the crypto-only admission gap in the RC1 scheduler candidate pool and Fair Admission shadow before a clean forward acceptance cohort can be collected.

## Safety

V1 performs no additional Binance market-data request. It does not mutate the current scheduler, Fair Admission state, Strategy Matrix, P3/P4, READY, Telegram, paper execution, live orders, or BE authority.

## Merged-source run closeout — 2026-09-18

PR #120 merged as `a60b4c75443d7fcced895713cc18279f0a365538`. The exact merged source was executed once against live point-in-time journals. Report SHA256: `41b7c7609a4d7241185470d9e31da537d2987838315f2b7406ffbd4becd54720`.

The run confirmed 169/169 post-cut scheduler cycles paired, 100% current-policy replay match, and zero same-budget violations. It also confirmed the blocking integrity finding: `RDDTBUSDT` occurred in 68 candidate cycles and 7 fair-selected cycles, so `CRYPTO_ONLY_INTEGRITY=FAIL` and `PROMOTION_STATE=HOLD_HUMAN_REVIEW`. See `SPOT_V4_FAIR_ADMISSION_ACCEPTANCE_EVALUATOR_V1_RUN_20260918.md`.
