# SPOT V4 — Phase 10B Research Continuation Lane V1

**Status:** IMPLEMENTED / DEPLOYMENT PENDING  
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
