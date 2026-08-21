# SPOT V4 Incremental Generation State V1

## Objective

Reduce `LIVE_HOT_PATH_REPLAY_AMPLIFICATION` without changing strategy semantics.

The active V4 live engine currently rebuilds each selected symbol from its scan anchor on every cycle: full-horizon trigger detection is followed by persistent-acceptance lookup, generation materialization, generation evaluation, and generation-rearm evaluation for historical generations that were already resolved on a previous cycle.

Natural post-hotfix evidence on 2026-08-21 still measured a 23.842283 minute cycle. `generation_evaluation` remained the dominant stage at 605,189 ms (42.305%) with 570 evaluation calls. `persistent_acceptance` used 269,266 ms and `generation_materialization` 118,810 ms. The ordered outcome replay bypass was safe but not the primary latency source.

## Research-only contract

Model:

```text
SPOT_V4_INCREMENTAL_GENERATION_STATE_V1
```

Mode:

```text
PARITY_FIRST
```

Execution effect:

```text
RESEARCH_SHADOW_ONLY
```

V1 is not a live owner. Full replay remains source of truth until full-vs-incremental parity is proven.

## Core invariant

A previously finalized generation may be skipped only when all of the following remain identical:

```text
symbol
lineage_id
scan_anchor_at
cutover_at
previous_terminal_at
strategy_version
detector_contract
historical detected-generation prefix
```

Any mismatch invalidates the checkpoint and falls back to full replay.

## Why a simple last-generation watermark is unsafe

`evaluate_fresh_generation_rearm(prior, current)` consumes the prior generation state. Skipping historical generations without restoring the exact required prior semantics can change qualification.

The checkpoint therefore persists the subset of prior fields consumed by generation-rearm logic:

```text
generation_id / spot_v4_generation_id
state / status / execution_state
blocked_at
observed_at
evaluated_at
trigger_at
blockers
safety_blockers
```

Tests compare `generation_rearm_v2.evaluate_fresh_generation_rearm()` using the original prior versus the canonical persisted prior. They must produce identical decisions.

## Pending-tail rule

The newest detected generation is special when persistent acceptance has not yet been confirmed.

If there is no subsequent generation, new candles may still satisfy the persistent-acceptance window. Therefore this unresolved newest generation must not be finalized.

Checkpoint layout:

```text
finalized_generation_ids = [G1, G2, ...]
pending_tail_generation_id = GN | null
prior_after = prior immediately before the pending tail when pending exists
```

On the next cycle:

```text
finalized prefix -> skipped
pending tail     -> rechecked
new generations  -> processed after pending tail
```

A non-finalizable generation is allowed only as the final record. A non-finalizable generation in the middle of the checkpoint input is rejected.

When a previously unresolved generation gains a successor, it is still reprocessed from the checkpoint boundary. The full algorithm can then close its acceptance window at the successor timestamp without losing causality.

## Prefix validation

Each detected generation receives a research fingerprint from point-in-time geometry:

```text
lineage_id
trigger_at
breakout_level
structural_pivot
event / trigger_type
```

The checkpoint stores the exact finalized prefix and a digest. Incremental replay is allowed only if the current detected-generation list starts with the exact same prefix.

Failure examples:

```text
DETECTION_PREFIX_SHRANK
DETECTION_PREFIX_MISMATCH
PENDING_TAIL_MISMATCH
CHECKPOINT_IDENTITY_MISMATCH
CHECKPOINT_DIGEST_MISMATCH
```

All failures select `FULL_REPLAY`.

## State invalidation

Full replay is mandatory after any identity drift, including:

```text
lineage change
scan anchor change
cutover change
previous terminal change
strategy version change
detector contract change
checkpoint model/schema mismatch
checkpoint corruption
historical generation-prefix revision
```

No best-effort recovery is permitted in V1.

## Parity contract

Before incremental execution may become live owner, the full and incremental result projections must be identical for:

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

The parity result includes independent digests and exact mismatched fields.

Required target:

```text
FULL_VS_INCREMENTAL_PARITY = 100%
PARITY_MISMATCH_COUNT = 0
```

across unit fixtures and bounded historical/current symbol replays.

## Required telemetry for live-shadow integration

The next integration stage must expose at least:

```text
detected_generation_count
finalized_generation_skipped
pending_generation_rechecked
new_generation_count
evaluated_generation_count
persistent_acceptance_call_count
full_replay_fallback_count
state_invalidation_count
parity_mismatch_count
```

This allows throughput gains to be attributed to actual avoided replay rather than workload variation.

## Safety invariants

V1 declares:

```text
live_owner=false
full_replay_source_of_truth=true
strategy_qualification_changed=false
risk_policy_changed=false
room_policy_changed=false
smc_policy_changed=false
anti_chase_policy_changed=false
freshness_policy_changed=false
scheduler_policy_changed=false
```

No change is made to:

```text
room minimum = 4%
freshness maximum = 12 minutes
max_symbols = 60
FAIR allocation
Telegram lossless queue
paper freeze / settlement
forward terminal-impulse shadow
historical terminal-impulse replay
live order = disabled
```

## Development gates

Phase A — checkpoint contract:

```text
exact branch/SHA
clean detached worktree
scoped diff
py_compile
targeted checkpoint tests
existing generation-rearm tests
existing live-rearm tests
full regression
active runtime untouched
collectors untouched
```

Phase B — bounded parity runner:

```text
FULL replay remains truth
construct checkpoint at an earlier causal cut
resume at a later causal cut
compare exact parity projection
report skipped/evaluated/acceptance-call counts
no active runtime writes
```

Phase C — live shadow:

```text
full replay remains output owner
incremental result computed in shadow
checkpoint stored under isolated research state
100% parity required
```

Phase D — only after sufficient parity evidence:

```text
incremental may become live owner
full replay remains automatic fallback
natural-cycle throughput remeasured
```

## Current decision

Do not merge to `main` and do not deploy this research checkpoint contract to the active RC1.1 runtime yet. Phase A must pass first, followed by bounded real-data parity evidence.
