# Spot V4 P4 Observability + Acceptance V1 Deployment Record

Date: 2026-09-11

Status: DEPLOYED RESEARCH-ONLY / WAIT_SAMPLE

This document records the exact deployment evidence for `SPOT_V4_P4_FUNNEL_OBSERVABILITY_V1` and `SPOT_V4_P4_ACCEPTANCE_EVALUATOR_V1` after PR #28. It is an operational evidence record only and does not grant canonical READY or execution authority.

## Git provenance

```text
PR=28
GIT_MERGE_SHA=2d56a01995ca044d7170eb3176cb3be2d0ee94be
DOC_SYNC_RUN=165
TARGETED_CI_RUN=7

FUNNEL_GIT_BLOB=e7c9fbc8b9a2d1edff4d170368f3baa2643e0c0b
ACCEPT_GIT_BLOB=31f863e913dc6008bf60dad307211848953b2464
```

## Runtime provenance

```text
DEPLOYED_AT_UTC=20260911T095356Z

FUNNEL_RUNTIME_BLOB=e7c9fbc8b9a2d1edff4d170368f3baa2643e0c0b
FUNNEL_RUNTIME_SHA256=d46071ef1c7555ced27c0ff5c33df9b8d9004231bd8bc2dd7e1962ff5aa86933

ACCEPT_RUNTIME_BLOB=31f863e913dc6008bf60dad307211848953b2464
ACCEPT_RUNTIME_SHA256=8d7b0997db9146f4dc4ab4194fb99b1981910b3881d1c2db1770108f461d678e

GIT_RUNTIME_BLOB_PARITY=PASS
COMPILE=PASS
TARGETED_CI=PASS
DOCUMENTATION_SYNC=PASS
LIVE_READ_ONLY_PROBE=PASS
ONESHOT_FUNNEL_INTEGRITY=PASS
ONESHOT_ACCEPTANCE_INTEGRITY=PASS
```

## Autonomous ordering evidence

The first autonomous post-deploy cycle preserved the intended read-only ordering after natural P4:

```text
AUTONOMOUS_P4_OBSERVED_AT=2026-09-11T09:51:31.798806Z
AUTONOMOUS_FUNNEL_OBSERVED_AT=2026-09-11T09:51:40.124714Z
AUTONOMOUS_ACCEPTANCE_OBSERVED_AT=2026-09-11T09:51:55.477890Z
AUTONOMOUS_CYCLE=PASS
```

Scheduler cardinality and preservation:

```text
FUNNEL_SCHEDULER_COUNT=1
ACCEPT_SCHEDULER_COUNT=1
EXISTING_CRON_PRESERVED=PASS
```

No existing P2, P3, SWING timing, P4 intake, Entry Timing, or Entry Planner scheduler was replaced by this deployment.

## Deployment-time funnel snapshot

```text
CURRENT_P2_ROUTE=2
CURRENT_P2_BLOCKED=2
CURRENT_P3_PASS=0
CURRENT_P4_REVIEWABLE=0
CURRENT_TIMING_PAIR_COMPLETE=3
ACCEPTANCE_STATUS=WAIT_SAMPLE
```

The observed P4 reviewable count of zero is not interpreted as an implementation failure. At deployment time, the two natural routes were blocked upstream by P2 arbitration. The funnel observer exists specifically to make this distinction auditable while natural forward evidence continues accumulating.

## Acceptance semantics

The acceptance evaluator remains descriptive and non-authoritative.

```text
DESCRIPTIVE_MINIMUM_REVIEWABLE=10
DESCRIPTIVE_MINIMUM_UNIQUE_SYMBOLS=5
DESCRIPTIVE_MINIMUM_COMPLETE_TIMING_PAIRS=10
AUTOMATIC_PROMOTION=false
READY_ALLOWED=false
DECISION_EFFECT=NONE
```

Reaching descriptive minimums may move the research state to `REVIEW`, but cannot by itself promote a timing/planner policy. `PROMOTION_CANDIDATE` requires a separate explicit approved promotion-policy artifact.

## Safety invariants

```text
COHORT_RESET=NO
WATERMARK_RESET=NO
HISTORICAL_BACKFILL=NO
PRODUCTION_MUTATION=NO
STRATEGY_MUTATION=NO
READY_MUTATION=NO
PAPER_EXECUTION_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_CHANGE=NO
```

The observers read existing research artifacts only. They do not relax P2 arbitration, P3 provenance requirements, P4 eligibility, Entry Timing, Entry Planner, canonical READY, Telegram, PAPER execution, or Live-order safety.

## Runtime receipt

The retained runtime receipt is:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_p4_funnel_observability_v1/deploy.receipt.20260911T095356Z.txt
```

Final deployment status:

```text
FINAL_STATUS=DEPLOYED_P4_OBSERVABILITY_ACCEPTANCE_V1_WAIT_SAMPLE
```

Natural P4 forward evidence remains the source of truth for subsequent review. No synthetic or historical sample is introduced by this deployment.
