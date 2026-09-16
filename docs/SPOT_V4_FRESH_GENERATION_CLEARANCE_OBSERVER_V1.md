# SPOT V4 Fresh Generation Clearance Observer V1

Date: 2026-09-16

## Purpose

Observe the natural lifecycle after a causally verified Planner block caused by `INSIDE_ACTIVE_RESISTANCE`:

```text
CAUSAL RESISTANCE BLOCK
  -> wait for market evidence
  -> exact frozen resistance closes above production ATR buffer
  -> retest accepted / persistent 5m hold
  -> natural fresh generation appears
  -> expose fresh-generation blockers
```

The observer is **not** a signal producer and is **not** rearm authority. It cannot revive the blocked generation, create canonical READY, alter PAPER execution, send Telegram, or change BE/live-order authority.

## Inputs

- `SPOT_V4_PLANNER_CAUSAL_GEOMETRY_AUDIT_V1/latest.json`
- immutable blocker evidence referenced by that audit;
- natural `SPOT_V4_INCREMENTAL_GENERATION_STATE_V1` checkpoints from the PAPER owner;
- Binance Spot closed candles only for a forward blocker that already has a fresh generation.

Official market-data semantics remain `GET /api/v3/klines`. No new exchange endpoint is introduced.

## Forward watermark

Runtime deployment must create:

```text
research/spot_v4_fresh_generation_clearance_observer_v1/forward_not_before.txt
```

Only blockers with `signal_decision_at >= forward_not_before` are official forward-cohort rows. Older blockers are labeled `PRE_CUTOVER_REFERENCE` and cause no market fetch in the deployed observer.

This prevents the already-known SYN example from becoming deployment-selection evidence.

## States

```text
PRE_CUTOVER_REFERENCE
WAIT_CHECKPOINT
WAIT_FRESH_GENERATION
FRESH_GENERATION_PRE_CLEARANCE
FRESH_GENERATION_AFTER_BREAK_WAIT_ACCEPTANCE
FRESH_GENERATION_AFTER_CLEARANCE
MARKET_EVIDENCE_ERROR
INTEGRITY_FAIL
```

`FRESH_GENERATION_AFTER_CLEARANCE` is observational only. It means:

1. natural fresh-generation trigger is newer than the blocker decision;
2. the exact frozen resistance was broken by a closed candle above `zone_top + SNR_BREAK_BUFFER_ATR_MULT * ATR`;
3. before the fresh-generation trigger, either a 5m retest closed above the former resistance or the configured persistent 5m hold count was satisfied.

It does **not** mean READY.

## Generation provenance

Fresh structure is not reconstructed by this observer. It comes directly from the natural incremental-generation checkpoint:

```text
fresh_structure_source=NATURAL_INCREMENTAL_GENERATION_CHECKPOINT
historical_structure_reconstruction=false
```

The observer only reconstructs the causal post-block market interval needed to verify clearance of the exact frozen zone.

## Safety

```text
execution_effect=NONE
production_mutation=false
strategy_mutation=false
ready_mutation=false
paper_execution_mutation=false
telegram_mutation=false
live_order_change=false
selection_uses_outcome=false
historical_backfill=false
historical_structure_reconstruction=false
canonical_ready_eligible=false
ready_allowed=false
be_authority=NO_CHANGE
old_generation_revival=false
automatic_promotion=false
```

## Pre-deploy reference finding

A read-only probe using an intentionally earlier forensic watermark reproduced the existing natural SYN lifecycle:

```text
SYNUSDT
block decision       = 2026-09-15T12:56:02.189239Z
frozen zone top      = 0.08177310
closed-candle break  = 2026-09-15T13:14:59.999Z
accepted retest      = 2026-09-15T13:24:59.999Z
fresh generation     = 2026-09-16T07:34:59.999Z
state                = FRESH_GENERATION_AFTER_CLEARANCE
room blockers        = []
```

The fresh generation remained blocked by trigger confirmation, support revalidation/maturity, risk geometry, stop safety, and anti-chase. This is the intended behavior: resistance clearance permits independent re-evaluation but does not grant READY.

At the same probe point:

```text
ARMBUSDT   WAIT_FRESH_GENERATION
DELLBUSDT  WAIT_FRESH_GENERATION
CRDOBUSDT  WAIT_FRESH_GENERATION
```

These are reference observations only and will be excluded by the deployment watermark.

## Scheduler V1.5

`research/spot_v4_p3_p4_shadow_intake_run_v1_5.sh` preserves the existing sequence and appends the observer after the causal geometry audit:

```text
Planner Refresh V1.2
-> Timing Refresh V1.1
-> P4 Bridge V1.2
-> Planner Causal Geometry Audit V1
-> Fresh Generation Clearance Observer V1
```

A missing/empty forward watermark fails the wrapper closed before the new observer runs.

## Pre-merge validation

Focused observer + P4/Rearm regression:

```text
31 passed
0 failed
```

Production-watermark behavior probe at `2026-09-16T09:35:48Z`:

```text
integrity=PASS
route_count=4
forward_route_count=0
forward_fresh_generation_count=0
forward_clearance_count=0
state_counts={PRE_CUTOVER_REFERENCE: 4}
ready_allowed=false
live_order_change=false
be_authority=NO_CHANGE
```

A separate read-only forensic probe with an intentionally earlier watermark produced exactly one natural clearance case (`SYNUSDT`) and three `WAIT_FRESH_GENERATION` rows. That probe is not eligible for the post-deployment forward cohort.
