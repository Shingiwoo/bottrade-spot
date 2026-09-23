# SPOT V4 — Phase 10B Research Continuation Lane V1

**Status:** DEPLOYED / ACCEPTED / COMPLETE  
**Date:** 2026-09-23  
**Model:** `SPOT_V4_RESEARCH_CONTINUATION_LANE_V1`

## Purpose

Phase 10B tracks Phase 10A blocker-taxonomy rows across Unified BS cycles.

It does not recompute trading decisions, fetch market data, create READY plans,
send Telegram messages, or connect BE.

The lane answers:

- which blocked opportunities remain under research;
- whether the root blocker changes;
- whether a research opportunity eventually becomes Canonical READY;
- whether it becomes HARD-blocked;
- whether it temporarily leaves the current opportunity set and later reappears.

## Inputs

Canonical input:

```text
research/spot_v4_blocker_taxonomy_research_v1/latest.json
```

Identity:

```text
exact opportunity_id
```

Symbol-only joins are forbidden.

## States

```text
RESEARCH_ACTIVE
HARD_BLOCKED
CANONICAL_READY
OBSERVATION_INACTIVE
```

`OBSERVATION_INACTIVE` means the exact opportunity ID is absent from the
current taxonomy set. It is not a timeout and it does not delete history.

## Events

Meaningful state transitions only:

```text
OPENED
BLOCKER_CHANGED
CONVERTED_CANONICAL_READY
BECAME_HARD_BLOCKED
LEFT_CURRENT_SET
REAPPEARED
```

An unchanged cycle increments observation count but does not append a new
transition event.

## No global timeout

The continuation lane explicitly records:

```text
fixed_timeout = false
```

An opportunity may leave the current set and later reappear with the same exact
`opportunity_id`. The prior continuation record is resumed.

## Baseline READY handling

Rows already Canonical READY when Phase 10B first activates are counted as:

```text
historical_observed_ready_count
```

They are **not** counted as conversions.

```text
historical_converted_ready_count
```

increments only when a record observed by Phase 10B transitions from a
non-READY state to Canonical READY after activation.

This prevents baseline conversion-rate inflation.

## Runtime architecture

Phase 10B is invoked after the Phase 10A sidecar:

```text
Phase 8 Canonical READY
        ↓
Phase 10A Blocker Taxonomy
        ↓
Phase 10B Research Continuation Lane
```

No new timer is added.

If the continuation observer fails, it is fail-open with:

```text
execution_effect = NONE
```

The upstream Canonical READY result is already complete and must not be changed.

## Safety invariants

Every Phase 10B snapshot preserves:

```text
decision_authority       = NONE
execution_effect         = NONE
canonical_gate_bypassed  = false
market_fetch             = false
fixed_timeout            = false
symbol_only_join         = false
ready_mutation           = false
paper_mutation           = false
telegram_mutation        = false
be_mutation              = false
live_order_change        = false
```

Research continuation never means Canonical READY admission.

## Legacy tracker separation

The disabled legacy
`spot_v4_never_ready_forward_outcome_tracker_v1` is not reactivated.

It uses older semantics including:

```text
legacy PQR / CQMI input
SYMBOL_PLUS_GENERATION_ID identity
fixed 24h outcome horizon
legacy frame-cache/outcome path
```

Phase 10B is a separate canonical-taxonomy-native observer and does not revive
that scheduler.

## Pre-deploy validation

```text
Phase 10B unit tests        = 8/8 PASS
Phase 10B sidecar tests     = 3/3 PASS
Python compile              = PASS
Frozen taxonomy dry-run     = PASS

Frozen cohort:
  current opportunities     = 70
  current READY             = 4
  current RESEARCH_ACTIVE   = 66
  initial observed READY    = 4
  converted READY           = 0

canonical_gate_bypassed     = false
market_fetch                = false
fixed_timeout               = false
symbol_only_join            = false
BE mutation                 = false
live-order change           = false
```

## Forward evidence

After production activation, useful metrics are:

- current RESEARCH_ACTIVE count;
- blocker-change count;
- research → Canonical READY conversion count;
- time/cycle count before conversion;
- HARD-block transitions;
- leave/reappear counts;
- root-code transition distribution.

These metrics are research evidence only. They do not promote strategy logic
without a separate explicit promotion phase.


## Production activation — 2026-09-23

Exact source:

```text
DEPLOY_SHA=f0b1fd94018c0963d35e2170898116ec933d72a2
```

Runtime acceptance:

```text
APP_RUNTIME_BLOB_PARITY         = 3/3 PASS
RUNTIME_COMPILE                 = PASS
NATURAL_UNIFIED_BS_CYCLE        = PASS
UNIFIED_BS_RESULT               = success
UNIFIED_BS_EXIT                 = 0

CURRENT_OPPORTUNITY_COUNT       = 68
RECORD_COUNT                    = 68
NEW_RECORD_COUNT                = 68
CURRENT_CANONICAL_READY         = 4
CURRENT_RESEARCH_ACTIVE         = 64
CURRENT_HARD_BLOCKED            = 0

HISTORICAL_CONVERTED_READY      = 0
HISTORICAL_OBSERVED_READY       = 4
HISTORICAL_EVER_HARD_BLOCKED    = 0
INACTIVE_RECORD_COUNT           = 0

ROOT_GEOMETRY_NOT_ENTRYABLE     = 28
ROOT_THESIS_15M_INVALIDATED     = 18
ROOT_PHASE3_GEOMETRY_INCOMPLETE = 14
ROOT_PRE_ACTIVATION             = 4

CANONICAL_GATE_BYPASSED         = FALSE
DECISION_AUTHORITY              = NONE
EXECUTION_EFFECT                = NONE
MARKET_FETCH                    = FALSE
FIXED_TIMEOUT                   = FALSE
SYMBOL_ONLY_JOIN                = FALSE
READY_MUTATION                  = NO
PAPER_MUTATION                  = NO
TELEGRAM_MUTATION               = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO

UNIFIED_BS_TIMER                = ACTIVE
CANONICAL_SIGNAL_DEV_TIMER      = ACTIVE
BE_ENABLED_TIMERS               = 0

FINAL_STATUS                    = PASS_PHASE10B_RESEARCH_CONTINUATION_ACTIVATION
```

State:

```text
/home/coin_screener_v4_0_0_rc1_1/research/
spot_v4_research_continuation_lane_v1/latest.json
```

Summary:

```text
/home/coin_screener_v4_0_0_rc1_1/research/
spot_v4_research_continuation_lane_v1/latest_summary.json
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_PHASE10B_RESEARCH_CONTINUATION-20260923T024321Z/deploy.receipt.txt
```

Phase 10B is complete. Forward evidence accumulation now proceeds through the
existing Unified BS timer with no additional scheduler.
