# SPOT V4 — Unified Generation / Requalification / Anti-Chase V1 (Phase 4)

Status: **PHASE 4 IMPLEMENTATION / RESEARCH-ONLY**

## Objective

Phase 4 consumes the completed Unified Opportunity and Phase-3 invalidation contracts:

```text
SPOT_V4_UNIFIED_OPPORTUNITY_V1
        ↓
SPOT_V4_UNIFIED_MARKET_CONTEXT_V1
        ↓
SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1
        ↓
SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1
```

The purpose is to separate persistent opportunity identity from one execution
generation.

A 5m generation can become invalid while the 15m thesis remains alive:

```text
5M generation anchor broken
        ↓
GENERATION_INVALIDATED
        ↓
opportunity_id remains stable
        ↓
WAIT_REQUALIFICATION
```

A 15m thesis break is tracked separately:

```text
15M frozen thesis anchor broken
        ↓
THESIS_INVALIDATED_RESEARCH
        ↓
current thesis is dead
        ↓
persistent opportunity identity is retained for possible future thesis reset
```

No Phase-4 state changes canonical V4 entry, SL, READY, Paper, Telegram, BE, or
LIVE behavior.

## Immutable generation anchors

When a research generation opens, Phase 4 freezes:

- generation origin reference;
- 5m generation anchor;
- 15m thesis anchor;
- generation sequence and parent generation id.

Later Phase-3 snapshots may observe new structural anchors, but Phase 4 does
not widen or trail the already frozen generation/thesis anchors.

```text
STOP_WIDENING = FORBIDDEN
```

## Fresh requalification

After a generation invalidates while the thesis remains alive, a new research
generation is not opened immediately.

Fresh causal requalification requires a new post-invalidation 5m sequence:

```text
new confirmed 5M LOW
        ↓
later confirmed 5M HH
        ↓
fresh generation candidate
```

This is intentionally stronger than simply observing price recovery.

If Phase 3 says the structural thesis geometry is too wide, Phase 4 keeps:

```text
WAIT_RETEST_CANDIDATE
```

rather than widening the stop.

## Thesis reset

After a 15m thesis invalidation, the opportunity identity remains persistent,
but the thesis is not automatically restored.

A thesis reset requires new causal 15m structure after the invalidation
boundary:

```text
new confirmed 15M LOW
        ↓
later confirmed 15M HH
        ↓
thesis reset candidate
```

A fresh 5m requalification is still required before a new research generation
can open.

## Anti-chase

Phase 4 records re-entry premium relative to the prior generation origin.

The forensic value `3.0%` is used only as a research watch threshold:

```text
REENTRY_PREMIUM_WATCH_PCT = 3.0
CANONICAL_THRESHOLD = false
```

If a re-entry candidate is at least 3% above the prior generation origin and no
fresh post-invalidation 15m low→HH base exists:

```text
WAIT_REBASE_CANDIDATE
```

If a fresh 15m base exists:

```text
REBASED_AFTER_EXPANSION
```

and the fresh generation may proceed if all other research conditions are
satisfied.

This does not create a production anti-chase rule.

## Phase-1 provenance telemetry

Phase 4 also preserves descriptive upstream telemetry when available:

- Pure-BS current/peak move;
- upstream generation id and trigger time;
- Fresh Rotation 24h change;
- Fresh Rotation room to 30d high.

These fields are telemetry only. They do not decide the lifecycle state.

## Lifecycle states

```text
WAIT_GEOMETRY
WAIT_RETEST_CANDIDATE
GENERATION_ACTIVE_RESEARCH
WAIT_REQUALIFICATION
WAIT_REBASE_CANDIDATE
THESIS_INVALIDATED_RESEARCH
WAIT_INTEGRITY
```

## Events

Only material lifecycle changes emit:

```text
GENERATION_LIFECYCLE_INITIALIZED
GENERATION_INVALIDATED
THESIS_INVALIDATED
FRESH_GENERATION_OPENED
ANTI_CHASE_WAIT_REBASE
GENERATION_LIFECYCLE_STATE_CHANGED
```

Numeric price jitter alone does not emit an event.

## Causality

Phase 4 performs no new exchange market-data fetch. It consumes the exact
Phase-3 causal snapshot, whose market-data boundary is frozen to the Phase-2
observation time.

Official Binance Spot `GET /api/v3/klines` continues to provide 5m/15m
intervals, close time, and UTC `startTime/endTime`. Phase 3 already rejects
any future bar. Phase 4 inherits that verified boundary and rejects stale or
identity-mismatched upstream state.

## Scheduler

No new timer.

The existing five-minute Strategy Matrix research owner remains the only
scheduler:

```text
Strategy Matrix
  ↓
Phase 1 Unified Opportunity
  ↓ same-cycle PASS
Phase 2 Unified Market Context
  ↓ same-cycle PASS
Phase 3 Unified Invalidation
  ↓ same-cycle PASS
Phase 4 Unified Generation/Requalification
```

Every sidecar remains fail-open relative to the existing research scheduler.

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

Phase 4 is complete only after:

1. targeted Phase-1/2/3/4 regression passes;
2. generation break vs thesis break tests pass;
3. fresh 5m requalification test passes;
4. anti-chase wait-rebase and post-rebase tests pass;
5. upstream stale/parity failure tests pass;
6. runner exclusive-lock test passes;
7. staging smoke preserves opportunity identity;
8. exact reviewed Git SHA is deployed;
9. runtime blob parity passes;
10. existing timer remains enabled/active;
11. natural scheduler cycle reaches Phase 4 successfully;
12. no execution-effect event appears;
13. Git closeout documentation and VPS receipt are finalized.
