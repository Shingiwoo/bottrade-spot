# SPOT V4 — Phase 10C Research Conversion & Forward Evidence V1

**Status:** DEPLOYED / ACCEPTED / COMPLETE  
**Date:** 2026-09-23  
**Model:** `SPOT_V4_RESEARCH_CONVERSION_EVIDENCE_V1`

## Purpose

Phase 10C converts Phase 10B longitudinal continuation records into measurable
forward evidence. It answers, without changing Canonical READY:

- how many Unified BS cycles each research opportunity survives;
- which blocker transitions occur over time;
- how many research opportunities later become Canonical READY;
- how many become HARD-blocked;
- how many leave the current set and later reappear;
- which initial root blockers and which last blockers precede valid READY.

Phase 10C is analytical evidence, not a promotion engine.

## Input

```text
research/spot_v4_research_continuation_lane_v1/latest.json
```

Identity remains:

```text
exact opportunity_id
```

## Output

```text
research/spot_v4_research_conversion_evidence_v1/latest.json
research/spot_v4_research_conversion_evidence_v1/latest_summary.json
```

The full state contains one `evidence_record` per exact opportunity. The summary
contains aggregated evidence only.

## Conversion denominator

Rows already READY when Phase 10B opened are baseline observations and are
excluded from the research-to-READY denominator.

The primary denominator is:

```text
initial_state = RESEARCH_ACTIVE
```

This prevents baseline READY inflation.

## Forward metrics

Phase 10C records:

```text
eligible_research_cohort_count
converted_ready_count
converted_ready_rate_pct
ever_hard_blocked_count
inactive_eligible_count
blocker_changed_record_count
historical_event_counts
root_cohorts
root_transition_counts
last_blocker_before_ready_counts
conversion_cycle_count_stats
conversion_minutes_stats
```

Each initial root blocker gets its own cohort metrics, including current-state
distribution, conversion rate, HARD rate, blocker-change events, leave/reappear
events, current-cycle distribution, and conversion timing when available.

## Exact cycle-to-conversion

Phase 10C is stateful. When it first observes a new post-activation
`CONVERTED_CANONICAL_READY`, it stores the current Phase 10B
`cycle_count` as the exact conversion cycle.

If a conversion already existed before Phase 10C activation, Phase 10C does not
invent a cycle number. It records:

```text
conversion_cycle_source = PREEXISTING_AT_PHASE10C_ACTIVATION
conversion_cycle_count  = null
```

This preserves causal provenance.

## Transition graph

Phase 10C reconstructs longitudinal root transitions from Phase 10B events.

Example:

```text
PHASE3_GEOMETRY_INCOMPLETE
  -> FRESH_5M_REQUALIFICATION_REQUIRED
  -> GEOMETRY_NOT_ENTRYABLE
  -> CANONICAL_READY
```

The graph is descriptive evidence. It does not bypass any gate.

## Evidence status

Only descriptive statuses are emitted:

```text
WAIT_RESEARCH_COHORT
WAIT_CONVERSION_EVIDENCE
ACCUMULATING_FORWARD_EVIDENCE
```

Phase 10C always records:

```text
promotion_decision = NOT_PERFORMED
automatic_promotion = false
```

Promotion remains a separate explicit phase after sufficient forward evidence.

## Runtime architecture

```text
Phase 8 Canonical READY
        ↓
Phase 10A Blocker Taxonomy
        ↓
Phase 10B Research Continuation
        ↓
Phase 10C Conversion Evidence
```

Phase 10C uses the existing Unified BS cycle. No additional timer is permitted.

## Safety invariants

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
automatic_promotion      = false
```

Failure is fail-open with respect to the already-completed canonical pipeline:
loss of Phase 10C evidence may reduce research observability but cannot revoke,
create, or mutate Canonical READY.

## Binance documentation check

Phase 10C performs no Binance market-data or order API call. Current official
Binance Spot documentation was checked before implementation; therefore no
exchange API semantic change is introduced by this phase.

## Pre-deploy acceptance

Required before deployment:

```text
Phase 10C unit tests       = PASS
Phase 10C sidecar tests    = PASS
Phase 10A/10B regression  = PASS
Python compile             = PASS
Frozen Phase 10B dry-run   = PASS
No new timer               = PASS
Canonical mutation         = NO
BE/live-order change       = NO
```

Deployment and natural-cycle acceptance evidence will be appended after exact-SHA
runtime activation.


## Pre-deploy validation — 2026-09-23

Validation was executed on the production host against a temporary staged copy
of the exact PR head, without mutating the active runtime.

```text
PR_HEAD                         = 4719867e1fac96288dd27f159030661286658c0b
PHASE10C_UNIT_ASSERTIONS        = 6/6 PASS
PHASE10C_RUNNER_ASSERTIONS      = 4/4 PASS
PYTHON_VALIDATOR                = 3/3 PASS
FROZEN_PHASE10B_DRY_RUN         = PASS

UPSTREAM_RECORD_COUNT           = 72
CURRENT_CANONICAL_READY         = 4
CURRENT_RESEARCH_ACTIVE         = 66
CURRENT_OBSERVATION_INACTIVE    = 2

RESEARCH_ELIGIBLE_DENOMINATOR   = 68
BASELINE_OBSERVED_READY          = 4
CONVERTED_READY                  = 0
EVER_HARD_BLOCKED                = 0
BLOCKER_CHANGED_RECORDS          = 1

HISTORICAL_OPENED_EVENTS         = 72
HISTORICAL_BLOCKER_CHANGED       = 2
HISTORICAL_LEFT_CURRENT_SET      = 2

INITIAL_ROOT_GEOMETRY            = 32
INITIAL_ROOT_PHASE3_INCOMPLETE   = 14
INITIAL_ROOT_PRE_ACTIVATION      = 4
INITIAL_ROOT_THESIS_INVALIDATED  = 18

EVIDENCE_STATUS                  = WAIT_CONVERSION_EVIDENCE
PROMOTION_DECISION               = NOT_PERFORMED
AUTOMATIC_PROMOTION              = FALSE

READY_MUTATION                   = NO
PAPER_MUTATION                   = NO
TELEGRAM_MUTATION                = NO
BE_MUTATION                      = NO
LIVE_ORDER_CHANGE                = NO
```

Observed longitudinal transitions already include:

```text
PHASE3_GEOMETRY_INCOMPLETE
  -> FRESH_5M_REQUALIFICATION_REQUIRED
  -> GEOMETRY_NOT_ENTRYABLE

GEOMETRY_NOT_ENTRYABLE
  -> OBSERVATION_INACTIVE

THESIS_15M_INVALIDATED
  -> OBSERVATION_INACTIVE
```

No research-to-READY conversion exists yet, therefore the correct current
Phase 10C evidence status is `WAIT_CONVERSION_EVIDENCE`; no promotion conclusion
is drawn from zero conversions.

GitHub-hosted governance workflows may fail before executing repository steps
in the current repository environment. Local governance-equivalent contract
checks and VPS pre-deploy validation remain mandatory before merge.


## Production activation — 2026-09-23

Exact implementation source:

```text
IMPLEMENTATION_PR                 = 243
DEPLOY_SHA                        = 8963aaaa22585eaa76b3426fb32de1955c5daa8a
RUNTIME_MODEL_BLOB                = 507aef8d3ee267a877b8a589c759d7138d95dba2
RUNTIME_RUNNER_BLOB               = 1e0b59606384ed150eb19595d2b919f745157222
RUNTIME_ORCHESTRATOR_BLOB         = 74e64cd5853366e1eb4dbc351520f1e9d4e57191
APP_RUNTIME_BLOB_PARITY           = 3/3 PASS
RUNTIME_COMPILE                   = PASS
```

Natural Unified BS acceptance:

```text
NATURAL_UNIFIED_BS_CYCLE          = PASS
UNIFIED_BS_RESULT                 = success
UNIFIED_BS_EXIT                   = 0
PHASE10C_EVALUATED_AT             = 2026-09-23T03:28:28.217907Z

UPSTREAM_RECORD_COUNT             = 72
CURRENT_CANONICAL_READY           = 4
CURRENT_RESEARCH_ACTIVE           = 66
CURRENT_OBSERVATION_INACTIVE      = 2

RESEARCH_ELIGIBLE_DENOMINATOR     = 68
BASELINE_OBSERVED_READY            = 4
CONVERTED_READY                    = 0
EVER_HARD_BLOCKED                  = 0
BLOCKER_CHANGED_RECORDS            = 1

HISTORICAL_OPENED_EVENTS           = 72
HISTORICAL_BLOCKER_CHANGED_EVENTS  = 2
HISTORICAL_LEFT_CURRENT_SET_EVENTS = 2

INITIAL_ROOT_GEOMETRY_NOT_ENTRYABLE
                                  = 32
INITIAL_ROOT_PHASE3_GEOMETRY_INCOMPLETE
                                  = 14
INITIAL_ROOT_PRE_ACTIVATION_GENERATION_NO_RETROACTIVE_ENTRY
                                  = 4
INITIAL_ROOT_THESIS_15M_INVALIDATED
                                  = 18

EVIDENCE_STATUS                    = WAIT_CONVERSION_EVIDENCE
PROMOTION_DECISION                 = NOT_PERFORMED
AUTOMATIC_PROMOTION                = FALSE
```

Safety and ownership remained unchanged:

```text
CANONICAL_GATE_BYPASSED            = FALSE
DECISION_AUTHORITY                 = NONE
EXECUTION_EFFECT                   = NONE
MARKET_FETCH                       = FALSE
FIXED_TIMEOUT                      = FALSE
SYMBOL_ONLY_JOIN                   = FALSE
READY_MUTATION                     = NO
PAPER_MUTATION                     = NO
TELEGRAM_MUTATION                  = NO
BE_MUTATION                        = NO
LIVE_ORDER_CHANGE                  = NO

UNIFIED_BS_TIMER                   = active
CANONICAL_SIGNAL_DEV_TIMER         = active
BE_ENABLED_TIMERS                  = 0
```

Production state:

```text
/home/coin_screener_v4_0_0_rc1_1/research/
spot_v4_research_conversion_evidence_v1/latest.json

/home/coin_screener_v4_0_0_rc1_1/research/
spot_v4_research_conversion_evidence_v1/latest_summary.json
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_PHASE10C_RESEARCH_CONVERSION-20260923T032940Z/deploy.receipt.txt
```

The correct Phase 10C conclusion at activation is intentionally
`WAIT_CONVERSION_EVIDENCE`: zero post-activation research-to-READY conversions
have occurred yet. This is not a failure and does not justify changing blocker
policy. Phase 10C now continues accumulating forward evidence through the
existing Unified BS timer.

GitHub-hosted governance jobs failed before repository steps became available in
this environment. The required repository governance invariants, documentation
sync contract, exact runtime blob parity, staged tests, frozen dry-run, runtime
smoke, and natural-cycle acceptance were independently verified before merge and
deployment.

```text
FINAL_STATUS = PASS_PHASE10C_RESEARCH_CONVERSION_EVIDENCE_ACTIVATION
```
