# SPOT V4 — Final Entry Policy Research V1 (Phase 5)

Status: **PHASE 5 IMPLEMENTATION / RESEARCH-ONLY**

## Objective

Phase 5 consumes the completed Phase-4 lifecycle contract:

```text
Unified Opportunity
  ↓
Unified Market Context
  ↓
Unified Invalidation
  ↓
Generation / Requalification
  ↓
FINAL ENTRY POLICY RESEARCH V1
```

It converts lifecycle state into an explicit entry-policy candidate without
changing canonical entry, READY, Paper, Telegram, BE, or LIVE behavior.

## Activation boundary

Phase 5 must not retrospectively turn an already-running Phase-4 generation
into a new entry candidate.

On first activation it freezes an activation watermark. Any generation whose
`started_at` is earlier than that watermark is:

```text
OBSERVE_PRE_ACTIVATION_GENERATION
```

Only a generation opened naturally after the watermark may become:

```text
ENTRYABLE_RESEARCH_CANDIDATE
```

## Entryable contract

A post-activation generation is an entryable research candidate only when:

- Phase-4 lifecycle is `GENERATION_ACTIVE_RESEARCH`;
- 15m thesis is alive;
- Phase-3 geometry is complete;
- Phase-3 disposition is `GENERATION_ANCHOR_ACCEPTABLE_CANDIDATE`;
- Phase-3 micro guard is `CLEAR`;
- Phase-4 anti-chase is not waiting for a rebase;
- frozen generation origin and 5m/15m anchors are internally valid.

The candidate entry reference is the **frozen generation origin**, not a later
moving market reference.

The candidate invalidation is the **frozen 5m generation anchor**.

## Micro invalidation

Phase 5 does not auto-widen a micro stop to the 15m thesis anchor.

If Phase 3 reports micro geometry / deeper-anchor candidate:

```text
WAIT_RETEST
```

This keeps the Phase-4 invariant:

```text
STOP_WIDENING = FORBIDDEN
```

## Wait states

```text
WAIT_INTEGRITY
WAIT_GEOMETRY
WAIT_RETEST
WAIT_REQUALIFICATION
WAIT_REBASE
WAIT_THESIS_RESET
OBSERVE_PRE_ACTIVATION_GENERATION
ENTRYABLE_RESEARCH_CANDIDATE
```

## Deferred authority

Phase 5 intentionally does not decide:

- final market/strategy qualification — Phase 6;
- target ladder / exit management — Phase 7;
- canonical READY mutation — Phase 8.

```text
DECISION_AUTHORITY = NONE
EXECUTION_EFFECT   = NONE
SHADOW_ONLY        = YES
```

## Scheduler

No new timer.

The existing Strategy Matrix five-minute owner extends the same-cycle chain:

```text
Phase 1 → Phase 2 → Phase 3 → Phase 4 → Phase 5
```

Phase 5 runs only if Phase 4 returns PASS. Failure remains fail-open relative
to the existing research scheduler.

## Binance boundary

Phase 5 performs no exchange fetch. It inherits the causal market-data boundary
already verified by Phase 3/4. Exchange filters such as PRICE_FILTER, LOT_SIZE,
and NOTIONAL remain BE/execution concerns and are not used to mutate the BS
research entry candidate.

## Safety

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
```

## Acceptance

Phase 5 is complete only when targeted Phase 1–5 regression passes, runtime
source/blob parity passes, the existing scheduler remains healthy, a natural
scheduler cycle reaches Phase 5 successfully, Phase-4 opportunity identity is
preserved 1:1, no execution-effect event exists, Git closeout is merged, and
the VPS receipt is frozen.
