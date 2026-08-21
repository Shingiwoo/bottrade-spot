# SPOT V4 Live Hot-Path Outcome Replay Bypass V1

## Scope

This hotfix removes historical ordered outcome replay from the active RC1.1 live qualification hot path only. It does **not** change Spot V4 strategy qualification, READY ownership, paper settlement, Telegram delivery semantics, room, risk, SMC, anti-chase, freshness, scheduler allocation, or live-order policy.

Model:

```text
SPOT_V4_LIVE_HOT_PATH_OUTCOME_REPLAY_BYPASS_V1
```

Execution effect:

```text
PERFORMANCE_ONLY
```

## Evidence motivating the hotfix

Natural-cycle throughput observability showed a ~24 minute cycle for 60 selected symbols while the configured cadence is 5 minutes. The dominant stage was `generation_evaluation`, followed by `persistent_acceptance`; frame fetching was not the primary bottleneck.

Source inspection then confirmed that `spot_continuation_rearm_research_v6_r4.evaluate_generation()` computes the point-in-time READY decision first and, for READY generations, subsequently invokes `ordered_replay(...)`. That ordered replay is historical/future outcome evidence and is not part of the READY qualification predicate.

The active paper lifecycle already freezes qualified candidates and settles their outcomes after qualification. Therefore running `ordered_replay(...)` inside every live qualification is redundant hot-path work.

## Contract

Historical and research code remains unchanged. The historical evaluator still performs `ordered_replay(...)` by default.

Only the RC1.1 live wrapper installs `screener_v33.spot_v4.live_hot_path` after loading the existing RC1 engine.

For one sequential live generation evaluation:

```text
original point-in-time evaluator
    ↓
S/R + SMC + support + risk + room + chase + trigger + plan
    ↓
strategy_ready_executable_shadow computed unchanged
    ↓
ordered_replay(...) call intercepted only in live process
    ↓
constant-time DEFERRED marker
    ↓
freeze / settlement lifecycle remains outcome owner
```

READY qualification must therefore remain identical before and after the adapter. Only `ordered_tp1_replay` changes from historical outcome content to:

```text
LIVE_HOT_PATH_OUTCOME_REPLAY_DEFERRED_TO_SETTLEMENT
```

with:

```text
outcome_used_for_qualification=false
```

## Safety invariants

The hotfix explicitly declares:

```text
strategy_qualification_changed=false
risk_policy_changed=false
room_policy_changed=false
smc_policy_changed=false
anti_chase_policy_changed=false
paper_settlement_unchanged=true
ordered_outcome_replay_in_live_qualification=false
```

No change is made to:

```text
room minimum = 4%
freshness maximum age = 12 minutes
max symbols = 60
FAIR collector
forward terminal-impulse shadow
historical terminal-impulse replay
paper freeze state
paper settlements
Telegram lossless queue
live order = disabled
```

## Sequential-evaluator guard

V1 temporarily rebinds the historical `ordered_replay` helper only during one live evaluator call. The current active engine is sequential. A non-blocking lock fails closed with:

```text
LIVE_HOT_PATH_CONCURRENT_EVALUATION_UNSUPPORTED
```

if concurrent generation evaluation is introduced later.

This prevents a future concurrency optimization from silently making the temporary rebind unsafe. A future concurrent implementation must replace this adapter with an explicit evaluator argument or dependency-injection contract before parallel execution is enabled.

## Test requirements

Targeted tests must prove:

1. Historical evaluator still calls `ordered_replay`.
2. Live adapter preserves READY boolean and point-in-time trade-plan fields.
3. Live adapter does not call the original `ordered_replay` for a READY generation.
4. Non-READY generations do not invent an outcome marker.
5. The original helper is restored after normal completion and exceptions.
6. Adapter installation is idempotent.
7. RC1.1 still uses the Telegram lossless queue and approved presentation contract.
8. Strategy/runtime versions remain `4.0.0-rc1-paper` / `4.0.0-rc1.1-paper`.
9. Full repository regression passes with warnings treated according to the existing project gate.

## Deployment gate

Do not copy files to the active runtime until a pinned detached worktree at the exact hotfix SHA passes:

```text
REMOTE_EXACT_SHA
WORKTREE_EXACT_SHA
WORKTREE_CLEAN
HOTFIX_SCOPED_DIFF
PY_COMPILE
TARGETED_TESTS
FULL_REGRESSION
ACTIVE_RUNTIME_COMPATIBILITY
FORWARD_SHADOW_UNTOUCHED
RESEARCH_HEALTH
```

The active runtime may contain observability-only instrumentation not present in the Git branch. Therefore deployment must compare the active RC1.1 wrapper against the branch base before overwriting it. If the active wrapper diverged, the hotfix must be merged with that runtime instrumentation rather than blindly copied.

## Expected performance interpretation

This patch is intentionally narrow. It should reduce `generation_evaluation` time only for generations that previously invoked ordered outcome replay. It does not claim that the 24-minute cycle will immediately reach 5 minutes.

After deployment, one natural cycle must be measured again. Remaining optimization candidates are, in order:

```text
incremental generation watermark/state
persistent-acceptance precomputation
trigger-detection incrementalization
bounded concurrency only after replay amplification is removed
```

No strategy threshold should be loosened to compensate for throughput latency.
