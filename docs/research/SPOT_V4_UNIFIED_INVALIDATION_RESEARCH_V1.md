# SPOT V4 — Unified Invalidation Research V1 (Phase 3)

Status: **PHASE 3 IMPLEMENTATION / RESEARCH-ONLY**

## Objective

Phase 3 consumes the completed Phase-2 contract:

```text
SPOT_V4_UNIFIED_OPPORTUNITY_V1
        ↓
SPOT_V4_UNIFIED_MARKET_CONTEXT_V1
        ↓
SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1
```

The purpose is to stop treating every stop-like structure as one concept.

Phase 3 materializes two independent research anchors:

```text
5M confirmed structural low
→ GENERATION_INVALIDATION

15M confirmed structural low
→ THESIS_INVALIDATION
```

A generation may become invalid while the persistent opportunity/thesis remains
alive. This model does not change the canonical V4 RC1 SL or READY owner.

## Inputs

- immutable Phase-1 `opportunity_id`;
- Phase-2 market context and exact observation boundary;
- Binance Spot closed 5m and 15m candles at that Phase-2 boundary;
- `CAUSAL_ALTERNATING_CONFIRMED_SWINGS_V1` from the existing SMC module.

The Phase-3 market fetch is anchored to the Phase-2 `observed_at`, not to the
later Phase-3 runtime wall clock.

## Output

For each opportunity:

```text
opportunity_id
market_context_id
invalidation_research_id

entry_reference_observed

generation_invalidation
  scope = GENERATION
  timeframe = 5m
  anchor = latest causal confirmed 5m swing low

thesis_invalidation
  scope = THESIS
  timeframe = 15m
  anchor = latest causal confirmed 15m swing low

micro_invalidation_guard
research_disposition
wait_retest_candidate
deeper_structural_anchor_candidate
```

Neither anchor is a canonical SL.

## Micro-invalidation guard

The forensic cohort showed many entries being stopped before later expansion.
Phase 3 therefore records diagnostic bands:

```text
<=0.50%  CRITICAL_MICRO
<=0.75%  HIGH_MICRO
<=1.00%  ELEVATED_MICRO
<=1.25%  WATCH_MICRO
> 1.25%  CLEAR
```

These are **research telemetry bands**, not fixed production stop minima.

Likewise, `3.0%` is recorded only as a research thesis-risk ceiling for
classifying `WAIT_RETEST_CANDIDATE`. It is not a canonical risk mutation.

## Research dispositions

```text
WAIT_CONTEXT
WAIT_REFERENCE_PRICE
WAIT_STRUCTURE
WAIT_GEOMETRY
ANCHOR_NOT_BELOW_REFERENCE
DEEPER_STRUCTURAL_ANCHOR_CANDIDATE
WAIT_RETEST_CANDIDATE
GENERATION_ANCHOR_ACCEPTABLE_CANDIDATE
```

Interpretation:

- micro 5M invalidation + acceptable deeper 15M geometry:
  `DEEPER_STRUCTURAL_ANCHOR_CANDIDATE`;
- structural thesis risk too wide:
  `WAIT_RETEST_CANDIDATE`;
- normal non-micro geometry:
  `GENERATION_ANCHOR_ACCEPTABLE_CANDIDATE`.

No disposition changes canonical entry/SL/READY.

## Causality

Binance Spot official kline contract supplies 5m/15m candles and close times.
The project client filters bars beyond the requested as-of boundary. Phase 3
adds an explicit cutoff check and rejects any frame whose latest close time is
after the frozen Phase-2 observation boundary.

## Scheduler

No new timer.

The existing five-minute Strategy Matrix research scheduler remains owner:

```text
Strategy Matrix
  ↓
Phase 1 Unified Opportunity
  ↓ same-cycle PASS
Phase 2 Unified Market Context
  ↓ same-cycle PASS
Phase 3 Unified Invalidation Research
```

Every sidecar remains fail-open relative to the existing research scheduler.

## Event ledger

Only material changes emit:

```text
INVALIDATION_GEOMETRY_INITIALIZED
INVALIDATION_GEOMETRY_STATE_CHANGED
```

Reference-price jitter alone is not a state-change event.

## Safety boundary

```text
OPPORTUNITY_MUTATION    = NO
MARKET_CONTEXT_MUTATION = NO
STRATEGY_MUTATION       = NO
ENTRY_MUTATION          = NO
INVALIDATION_MUTATION   = NO
READY_MUTATION          = NO
PAPER_MUTATION          = NO
TELEGRAM_MUTATION       = NO
BE_MUTATION             = NO
LIVE_ORDER_CHANGE       = NO

DECISION_AUTHORITY      = NONE
EXECUTION_EFFECT        = NONE
SHADOW_ONLY             = YES
STOP_WIDENING           = FORBIDDEN
```

## Acceptance

Phase 3 is complete only after:

1. targeted Phase-1/2/3 regression passes;
2. future-bar and stale-upstream failure tests pass;
3. runner lock test passes;
4. live staging smoke produces identity parity with Phase 2;
5. exact reviewed Git SHA is deployed;
6. runtime blob parity passes;
7. the existing 5-minute timer remains healthy;
8. a natural forward cycle creates a complete Phase-3 state;
9. no execution-effect event appears;
10. Git documentation and VPS deployment receipt are finalized.


## 2026-10-28 — ISSUE-HUMA recovery-to-Generation repair

M13 schema 1.6.0 adds the in-place policy
M13_RECOVERY_TO_GENERATION_V1.

The existing RESEARCH_THESIS_RISK_CEILING_PCT=3.0 remains descriptive
research telemetry. It is not deleted and does not become a canonical risk/SL
threshold. The defect was that WAIT_RETEST_CANDIDATE from that research-only
ceiling could remain terminal for M14 even after the existing current
admission evidence had fully recovered.

For base WAIT_RETEST_CANDIDATE only, M13 now changes the effective research
disposition to GENERATION_ANCHOR_ACCEPTABLE_CANDIDATE when all existing
evidence below agrees:

- micro guard is CLEAR;
- S5 execution readiness is causal, gate-pass and in an existing recovery mode
  (NORMAL_RETEST, SHALLOW_ACCEPTANCE, or REACCELERATION);
- current S4 active-resistance gate is causal and pass;
- S6 momentum/flow is closed-bar-only and gate-pass.

The original research result remains available as base_research_disposition;
the detailed decision is recorded under recovery_to_generation_gate.

This does not open a Generation by itself. M14 remains the exact Generation
owner and still requires its existing fresh requalification / anti-chase
conditions. Entry, final qualification, READY and PAPER authorities are
unchanged.

Exact HUMA causal replay on deployed code:

~~~text
UO-ac6a1607c792d13deded
wait boundary 2026-10-27T06:32:50.267374Z

09:25Z  active resistance still blocks -> M14 generation_seq=0
10:10Z  full recovery converged        -> M14 generation_seq=1
          Generation UG-1567e3dcff47cdf54ddd
          origin 0.0264
12:00Z  15M LL reset required          -> M14 generation_seq=0
~~~

No current-price re-anchor, stop widening, Lane override, READY mutation, or
LIVE authority is created by this repair.
