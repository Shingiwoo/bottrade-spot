# SPOT V4 P3 staged profit-lock shadow V1

Status: research-only. Execution effect: NONE.

## Why P3 exists

P2 V2 preserved canonical TP1 for all 15 READY controls and showed material
post-TP1 extension: 7/8 TP1 winners reached TP2+, 5/8 reached TP3+, and 3/8
reached TP6.  P3 asks whether a deterministic partial-exit + staged-lock runner
can retain more of that extension without weakening entry safety or mutating
canonical TP1.

## Frozen management contract

For historical comparison only:

- canonical STOP_FIRST: runner never activates;
- canonical TP1_FIRST: 50% exits at canonical TP1, 50% becomes runner;
- TP1 arms break-even only from the next 5M bar;
- lock never decreases;
- an already-active lock has priority if the same 5M bar also reaches a new
  target; the new target is not credited and ambiguity is recorded;
- a gap below an active lock uses the bar open as the conservative exit proxy;
- if no lock fires before the fixed replay horizon, the runner is marked to the
  final available close;
- P2 target ladders are consumed as persisted evidence and are not rebuilt;
- P1 ranking score/tier are not inputs.

Synthetic lifecycle fixtures must also obey valid OHLC containment
(`low <= open/close <= high`).  A prior test helper used a constant synthetic
open that could fall below the bar low after a continuation move, accidentally
exercising the conservative gap-through path.  Fixtures now default the open to
the supplied close unless a gap is explicitly under test.  A dedicated
valid-OHLC gap-through test preserves the intended behavior: when a bar opens
below an already-active lock, the shadow exit uses the bar open rather than
assuming a fill at the skipped lock price.

The three frozen research policies are:

1. `PREVIOUS_MILESTONE_LOCK`: TP1 -> BE; TP2 -> TP1; TP3 -> TP2; etc.
2. `HALF_REACHED_R_LOCK`: TP1 -> BE; later milestones lock 50% of reached R.
3. `QUARTER_REACHED_R_LOCK`: TP1 -> BE; later milestones lock 25% of reached R.

The historical cohort is not allowed to select one policy for production.  If
historical evidence is positive, all three policies remain frozen for a new
forward shadow cohort.

## Reference benchmark

`FULL_EXIT_AT_CANONICAL_TP1_OR_STOP_REFERENCE_ONLY` is a research benchmark,
not a claim about current Spot production allocation.  Net-return calculations
use normalized notional and a configurable fee rate (default `0.001`).

## Historical continuation gate

P3 may recommend `FORWARD_SHADOW_ALL_FROZEN_POLICIES` only when:

- at least 10 canonical resolved generations are scored;
- at least 5 are TP1 winners;
- every resolved row is scored for every frozen policy;
- frame errors are zero;
- at least one frozen policy has positive aggregate net-return delta versus the
  full-TP1-or-stop reference.

That recommendation is not production promotion.  It only authorizes a future
pre-entry-frozen shadow comparison.  Final promotion remains subject to the
forward-only gate already defined in Spot V4 lifecycle research (minimum 50
forward trades, net win rate >=65%, profit factor >=2, hypothetical net PnL >
actual/reference), plus separate executor review.

## Safety invariants

P3 must not change READY, risk cap, room, SMC, chase, target construction,
Telegram, paper executor, runtime state, or the ongoing v3.3.35 acceptance.
