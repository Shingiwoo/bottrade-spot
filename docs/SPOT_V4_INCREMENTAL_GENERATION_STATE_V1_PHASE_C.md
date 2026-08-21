# SPOT V4 Incremental Generation State V1 — Phase C

## Purpose

Phase B proved 100% bounded real-data parity on 6/6 symbols with zero fallback,
while avoiding 11/13 generation evaluations and 12/16 persistent-acceptance
calls.

Phase C moves that proof into natural RC1.1 cycles without changing ownership.

Model:

```text
SPOT_V4_INCREMENTAL_GENERATION_NATURAL_SHADOW_V1
```

Execution effect:

```text
RESEARCH_SHADOW_ONLY
```

Hard invariant:

```text
OUTPUT_OWNER = FULL_REPLAY
```

Incremental replay is never allowed to create READY, freeze a paper signal,
settle a signal, send Telegram, mutate scheduler/FAIR state, or place an order.

## Design

Phase C does not run a second full replay and does not fetch market data twice.

For each naturally processed symbol:

```text
owner fetch + full replay
        |
        +--> lightweight capture of detections / acceptance / evaluation / decision
        |
        +--> owner result remains canonical
        |
        +--> before owner frames are cleared
                |
                +--> load prior isolated research checkpoint
                |
                +--> valid checkpoint?
                       |
                       +--> YES: incremental tail only
                       |          |
                       |          +--> compare exact parity
                       |
                       +--> NO: no second full replay
                                  |
                                  +--> refresh checkpoint from owner capture
```

The first observed cycle is therefore a checkpoint bootstrap cycle, not a parity
cycle. Later cycles can execute incremental replay if identity and prefix
contracts remain valid.

## Isolated state

Only research state is added:

```text
<runtime>/research/spot_v4_incremental_generation_natural_shadow_v1/
    checkpoints/<SYMBOL>.json
    latest.json
    cycles.jsonl
    mismatches/*.json
```

`cycles.jsonl` is bounded. Mismatch evidence is also bounded.

No Phase-C state is written into the paper ready/freeze ledger, settlements,
Telegram queue, scheduler ledger, FAIR collector, forward terminal-impulse
shadow, or historical replay state.

## Checkpoint identity

Phase C uses checkpoint schema `1.1.0`.

Identity contains symbol, lineage, base discovery anchor, cutover, previous
terminal, strategy version and detector contract. Any mismatch causes:

```text
CHECKPOINT_REFRESH_ONLY
```

The observer does not duplicate full replay on fallback. The already-executed
owner result is used to build a fresh research checkpoint.

## Pending tail

The newest unresolved generation is never finalized.

```text
finalized prefix -> skipped
pending tail     -> rechecked
new generation  -> evaluated
```

Prefix drift or pending-tail drift invalidates the checkpoint.

## Owner parity projection

Phase C compares the same exact fields as Phase B:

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

Natural-cycle parity target:

```text
PARITY_MISMATCH_COUNT = 0
PARITY_RATE = 1.0
```

A single mismatch blocks promotion to incremental ownership.

## Freshness semantics

Phase C reproduces the current owner freshness decision using the same logical
cycle timestamp and unchanged max candidate age. It does not change the existing
12-minute production freshness policy.

The separate fixed-cycle wall-clock issue remains deferred until throughput
architecture is corrected.

## Fail-open research behavior

Any observer setup/capture/checkpoint/persistence failure does not change owner
RC, suppress owner output, block READY, or modify strategy. Research status
records `ERROR_FAIL_OPEN` / `PREP_ERROR_FAIL_OPEN`.

Fail-open applies only to Phase-C observability. The canonical paper owner keeps
its existing strategy/safety behavior.

## Natural-cycle telemetry

Each natural cycle records:

```text
completed_symbol_count
observer_error_count
incremental_plan_count
checkpoint_refresh_count
parity_pass_count
parity_mismatch_count
parity_rate
finalized_generation_skipped_count
pending_generation_rechecked_count
new_generation_count
incremental_evaluated_generation_count
incremental_persistent_acceptance_call_count
incremental_generation_materialization_count
incremental_shadow_elapsed_ms
observer_total_elapsed_ms
```

Per-symbol detail includes checkpoint fallback reason and exact parity mismatch.

## Phase C acceptance

Before deployment:

```text
exact SHA / clean worktree
scoped diff
py_compile PASS
targeted tests PASS
full regression PASS
active RC1 base compatibility explicitly checked
active live engine unchanged
strategy/policy files unchanged
```

Important: the active VPS RC1 base contains validated scheduler / throughput
observability that Phase C must not rewrite. Deployment must not replace
`scripts/spot_v4_paper_rearm_rc1.py`.

Runtime deployment scope is limited to:

```text
screener_v33/spot_v4/incremental_generation_state.py
screener_v33/spot_v4/incremental_generation_shadow.py
scripts/spot_v4_paper_rearm_rc1_1.py
```

The first natural cycle after deployment is expected primarily to bootstrap
checkpoints.

Promotion evidence requires repeated natural cycles with:

```text
observer_error_count = 0
incremental_plan_count > 0
finalized_generation_skipped_count > 0
parity_mismatch_count = 0
parity_rate = 1.0
```

No owner promotion is authorized by one cycle.

## Policy invariants

Unchanged:

```text
strategy_version = 4.0.0-rc1-paper
room minimum = 4%
freshness threshold = unchanged
risk = unchanged
SMC = unchanged
anti-chase = unchanged
max_symbols = 60
scheduler = unchanged
FAIR = unchanged
Telegram delivery = unchanged
paper freeze / settlement = unchanged
live order = disabled
```

## Next gate

Only after repeated natural Phase-C cycles maintain exact parity:

```text
Phase D candidate
incremental becomes generation replay owner
FULL replay becomes automatic fail-safe fallback
```

Phase D requires a separate patch, validation and controlled deployment. Phase C
never switches ownership.
