# Fair Admission Acceptance Evaluator V1 — Merged-Source Run 2026-09-18

## Provenance

```text
SOURCE_PR              = 120
SOURCE_MERGE_SHA       = a60b4c75443d7fcced895713cc18279f0a365538
SOURCE_SHA256          = 23ad61f0974169995b32c0a68c2fea7743c5bbe7824237e96d471f62ffa7cd4a
REPORT_PATH            = /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_fair_admission_acceptance_evaluator_v1/latest.json
REPORT_SHA256          = 41b7c7609a4d7241185470d9e31da537d2987838315f2b7406ffbd4becd54720
OBSERVED_AT            = 2026-09-17T22:38:24.065176Z
COHORT_NOT_BEFORE      = 2026-09-17T02:26:01.912299Z
```

The evaluator was executed once from exact merged `main` source. It wrote only the research report above and did not mutate the scheduler, paper owner, Fair Admission selector state, READY, Telegram, live execution, or BE authority.

## Join / replay integrity

```text
FAIR_CYCLE_COUNT                   = 242
POST_CUT_SCHEDULER_CYCLE_COUNT     = 169
PAIRED_CYCLE_COUNT                 = 169
PAIR_RATE                          = 1.000000
MEDIAN_PAIR_SKEW_SECONDS           = 13.195941
CURRENT_POLICY_EXACT_MATCH_RATE    = 1.000000
CURRENT_POLICY_JACCARD_MEDIAN      = 1.000000
SAME_BUDGET_VIOLATION_COUNT        = 0
```

## Crypto-only integrity

```text
CRYPTO_ONLY_INTEGRITY                    = FAIL
EXCLUDED_SYMBOLS                         = RDDTBUSDT
EXCLUDED_CANDIDATE_CYCLE_COUNT           = 68
EXCLUDED_CURRENT_SELECTED_CYCLE_COUNT    = 0
EXCLUDED_FAIR_SELECTED_CYCLE_COUNT       = 7
SAFETY_INTEGRITY                         = FAIL
```

`RDDTB` is part of the canonical exact Binance bStocks deny-set. The evaluator intentionally retains this failure rather than advancing the evidence cutoff to remove it.

## Same-budget fair allocation

```text
MEDIAN_FAIRNESS_SLOTS                  = 23
MEDIAN_PRIORITY_SLOTS                  = 37
MEDIAN_PROJECTED_FULL_COVERAGE_MINUTES = 75
PROJECTED_WITHIN_TARGET_RATE           = 1.000000
CURRENT_SELECTED_RETENTION_RATE        = 0.650789
WATCH_RANK2_RETENTION_RATE             = 0.650789
```

## Descriptive mover coverage

These are symbol-level point-in-time selection observations, not independent trades.

```text
+4%  observable N=70
     current before = 0
     fair before    = 66
     fair-only      = 66
     current-only   = 0

+12% observable N=31
     current before = 27
     fair before    = 31
     fair-only      = 4
     current-only   = 0

+20% observable N=9
     current before = 8
     fair before    = 9
     fair-only      = 1
     current-only   = 0
```

The +4% cohort is strongly affected by left-censoring: symbols already above +4% on their first paired post-cut observation are excluded from the pre-threshold cohort.

## Decision

```text
PROMOTION_ALLOWED   = false
AUTOMATIC_PROMOTION = false
PROMOTION_STATE     = HOLD_HUMAN_REVIEW
```

Fair Admission is not eligible for scheduler promotion while crypto-only integrity is failing. The next bounded repair is the scheduler/Fair-Admission crypto-only admission boundary; this is independent from the fair-slot allocation policy itself.
