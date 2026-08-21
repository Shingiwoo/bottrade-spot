# SPOT V4 Incremental Generation State V1 — Phase B

## Purpose

Phase A validated the checkpoint contract without touching the active RC1.1
runtime. Phase B moves to bounded real market data and asks one exact question:

> Can a later-cut generation replay resume from an earlier causal checkpoint and
> produce the same qualification result as a full replay while avoiding already
> finalized historical generation work?

Model:

```text
SPOT_V4_INCREMENTAL_GENERATION_PARITY_V1
```

Execution effect:

```text
RESEARCH_SHADOW_ONLY
```

Full replay remains source of truth. Incremental replay is never allowed to own
READY, paper freeze, settlement, Telegram, scheduler state, FAIR state, or live
orders in Phase B.

## Phase A result

Validated on VPS:

```text
TARGETED_TESTS = 45 PASS
FULL_REGRESSION = 991 PASS
INCREMENTAL_GENERATION_STATE_PHASE_A = PASS
ACTIVE_RUNTIME_MUTATED = NO
```

## Phase B design correction: terminal projection persistence

While implementing exact real-data parity, a missing checkpoint field was found.

Phase A persisted:

```text
prior_after
latest_stage
finalized prefix
pending tail
```

That is sufficient to continue generation-rearm math, but not sufficient to
reproduce the exact output projection when the later cut contains no new
generation after the finalized prefix.

The parity contract also contains:

```text
latest_feed
strategy_ready
qualified
rearm_state
accepted_at
generation_id
plan_snapshot_id
```

Therefore schema `1.1.0` persists the exact `terminal_projection` of the
finalized prefix. This is a research-contract hardening, not a strategy change.

If a checkpoint has a finalized prefix but lacks the terminal projection, it is
invalid and must fall back to full replay.

## Causal cut contract

For each selected symbol:

```text
later_cut = explicit/current read-only cut
earlier_cut = later_cut - bounded lag

fetch frames once through later_cut
       |
       +--> slice closed frames <= earlier_cut
       |      |
       |      +--> FULL replay
       |      +--> build checkpoint
       |
       +--> slice closed frames <= later_cut
              |
              +--> FULL replay = source of truth
              +--> INCREMENTAL replay from checkpoint
              +--> exact parity compare
```

The earlier checkpoint never sees candles after the earlier cut.

## Symbol selection

Phase B selection uses immutable discovery time only:

```text
first_discovered_at
```

It does not rank symbols using future return, TP/SL outcome, later mover class,
or later READY result. The cohort is only a bounded engineering parity cohort,
not a trading-quality estimate.

## Prefix and pending-tail semantics

Detected structural generations are fingerprinted using point-in-time geometry.
A finalized historical prefix may be skipped only when the later detector output
starts with the exact same prefix.

The unresolved newest generation is never finalized:

```text
finalized prefix -> skipped
pending tail     -> rechecked
new generation  -> evaluated
```

If the pending tail or historical prefix changes, the plan falls back to full
replay. No best-effort state recovery is allowed.

## What counts as finalizable

Accepted/evaluated generations are finalizable because their acceptance and
evaluation timestamp are already fixed.

A generation with no persistent acceptance is finalizable only when a later
generation exists and closes its acceptance interval. The newest no-acceptance
generation remains pending.

## Exact parity fields

Phase B requires equality for:

```text
latest_stage
latest_feed
prior_after
strategy_ready
qualified
rearm_state
accepted_at
generation_id
plan_snapshot_id
```

Target:

```text
FULL_VS_INCREMENTAL_PARITY = 100%
PARITY_MISMATCH_COUNT = 0
```

A fallback-to-full symbol may still pass parity, but Phase B is not accepted
unless at least one symbol actually uses incremental replay and at least one
finalized generation is skipped.

## Work-elimination telemetry

The report records:

```text
detected_generation_count
finalized_generation_skipped
pending_generation_rechecked
new_generation_count
evaluated_generation_count
persistent_acceptance_call_count
generation_materialization_count

full_evaluated_generation_count
incremental_evaluated_generation_count
avoided_generation_evaluation_count

full_persistent_acceptance_call_count
incremental_persistent_acceptance_call_count
avoided_persistent_acceptance_call_count
```

This proves whether replay amplification is actually reduced instead of merely
observing a faster or slower market-data cycle.

## Runtime safety

The runner reads:

```text
runtime/state/forward_high_mover_v4.json
runtime/CUTOVER_AT
public Binance market data
```

It writes only the explicit research report path supplied with `--output`.
It does not call the live `run_cycle()` and does not write runtime paper/state,
Telegram, paper freeze, settlement, scheduler, FAIR collector, forward
terminal-impulse shadow, or historical terminal-impulse replay state.

## Policy invariants

Unchanged:

```text
strategy_version = 4.0.0-rc1-paper
room minimum = 4%
freshness policy = unchanged
risk = unchanged
SMC = unchanged
anti-chase = unchanged
max_symbols production = 60
scheduler = unchanged
FAIR = unchanged
live order = disabled
```

The bounded Phase B runner has its own small `--max-symbols` research cap and
does not alter production admission.

## Phase B acceptance

Required:

```text
exact SHA / clean worktree
scoped research diff
py_compile PASS
targeted state + parity tests PASS
full regression PASS
active runtime hashes unchanged
research services unchanged

completed_symbol_count > 0
symbol_error_count = 0
incremental_plan_count > 0
finalized_generation_skipped_count > 0
parity_mismatch_count = 0
parity_rate = 1.0
PHASE_B_GATE_PASS = True
```

If any parity mismatch occurs, stop. Do not deploy incremental ownership.

## Next phase

Only after Phase B passes:

```text
Phase C
full replay remains live output owner
incremental result runs shadow-side
checkpoint stored in isolated research state
100% parity over natural cycles
```

No merge to `main` and no live incremental ownership is authorized by Phase B
alone.
